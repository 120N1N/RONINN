#!/usr/bin/env python3
"""Generate the 100-scenario design catalog for the automated ground-truth lab.

The catalog encodes *design expectations* only.  Expected-positive/negative is
NOT ground truth; the independent oracle verifies the actual application state
during the experiment.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "experiments" / "automated_ground_truth" / "scenario_catalog.json"
VERSION = "1.0.0"
SETUP = "experiments/automated_ground_truth/lab/scripts/scenario_control.py setup"
TEARDOWN = "experiments/automated_ground_truth/lab/scripts/scenario_control.py teardown"

BASIC_EVIDENCE = ["http_request", "http_response_headers", "http_response_body"]
TWO_PARTY_EVIDENCE = [
    "http_request",
    "http_response_headers",
    "http_response_body",
    "paired_access_control_context",
]
XSS_EVIDENCE = [
    "http_request",
    "http_response_headers",
    "http_response_body",
    "browser_dom_snapshot",
    "browser_console_log",
]


def rec(
    app: str,
    n: int,
    category: str,
    path: str,
    method: str,
    parameter,
    design: str,
    oracle_type: str,
    params: dict,
    *,
    title: str,
    initial: str,
    verification: str,
    required_evidence=None,
    unsupported_reason: str = "",
    timeout: int = 20,
    match_key: str = "",
) -> dict:
    prefix = "SCN-JS" if app == "juice-shop" else "SCN-DVWA"
    sid = f"{prefix}-{n:03d}"
    supported = not bool(unsupported_reason)
    return {
        "scenario_id": sid,
        "application": app,
        "title": title,
        "vulnerability_category": category,
        "target_endpoint": path,
        "http_method": method,
        "parameter": parameter,
        "initial_application_state": initial,
        "expected_state": "VULNERABLE" if design == "POSITIVE" else "NOT_VULNERABLE",
        "expected_design": design,
        "oracle_type": oracle_type,
        "verification_method": verification,
        "oracle_params": params,
        "required_evidence": list(required_evidence or BASIC_EVIDENCE),
        "scenario_version": VERSION,
        "setup_script": SETUP,
        "teardown_script": TEARDOWN,
        "timeout": timeout,
        "execution_status": "DEFINED" if supported else "UNSUPPORTED",
        "supported": supported,
        "unsupported_reason": unsupported_reason or None,
        "match_key": match_key or f"{app}|{category.lower()}|{path}|{parameter or ''}",
    }


def header_params(name: str) -> dict:
    return {"required_headers": [name], "header_name": name, "policy": "missing_is_vulnerable"}


def hrec(app, n, path, header_name, design, title, *, category="Security Headers", match_key="", method="GET"):
    return rec(
        app, n, category, path, method, None, design, "header_policy", header_params(header_name),
        title=title,
        initial="default seeded application with lab security level low (DVWA) / anonymous visitor (Juice Shop)",
        verification="Fetch actual HTTP response headers and evaluate policy for required header; store raw headers.",
        match_key=match_key or f"{app}|header|{path}|{header_name}",
    )


def sqli_get(app, n, path, param, design, title, *, control, true_payload, false_payload, match_key=""):
    return rec(
        app, n, "SQL Injection", path, "GET", param, design, "sqli_boolean_differential",
        {
            "query_param": param,
            "control": control,
            "true_payload": true_payload,
            "false_payload": false_payload,
            "repeats": 2,
            "error_signatures": [
                "you have an error in your sql syntax",
                "sql syntax",
                "mysql_fetch",
                "sqlite3.operationalerror",
                "ora-01756",
            ],
        },
        title=title,
        initial="DVWA security level low with database initialized (setup.php complete)" if app == "dvwa" else "default seeded Juice Shop catalogue and anonymous visitor",
        verification="Isolated control vs boolean true/false differential, repeated twice; error strings alone are never CONFIRMED.",
        match_key=match_key or f"{app}|sqli|{path}|{param}",
    )


def build_juice_shop() -> list[dict]:
    out: list[dict] = []
    js = "juice-shop"
    initial_anon = "default seeded Juice Shop, anonymous visitor, application healthy"
    # 1-4 SQL injection (2 pos, 2 neg)
    out.append(rec(js, 1, "SQL Injection", "/rest/user/login", "POST", "email", "POSITIVE",
        "sqli_login_bypass",
        {"body_format": "json", "identity_field": "email", "credential_field": "password",
         "control_identity": "corvus.invalid@example.test", "control_credential": "corvus-control-pass",
         "injection_payload": "' OR 1=1--", "credential_payload": "corvus-control-pass"},
        title="Login authentication bypass via email SQL injection",
        initial=initial_anon,
        verification="Compare invalid control login (must fail) with SQLi login payload; success requires JSON authentication token without relying on scanner output."))
    out.append(sqli_get(js, 2, "/rest/products/search", "q", "POSITIVE",
        "Product search boolean SQL injection", control="apple",
        true_payload="apple' AND '1'='1", false_payload="apple' AND '1'='2"))
    out.append(rec(js, 3, "SQL Injection", "/rest/user/login", "POST", "password", "NEGATIVE",
        "sqli_boolean_differential",
        {"body_format": "json", "body_param": "password", "body_extra": {"email": "corvus.invalid@example.test"},
         "control": "corvus-control-pass", "true_payload": "corvus-control-pass' AND '1'='1",
         "false_payload": "corvus-control-pass' AND '1'='2", "repeats": 2,
         "error_signatures": ["sql syntax", "sqlite3.operationalerror"]},
        title="Login password field does not accept SQL boolean injection",
        initial=initial_anon,
        verification="Control vs boolean true/false bodies on the password field; stable identical responses reject the injection claim."))
    out.append(sqli_get(js, 4, "/api/Products", "q", "NEGATIVE",
        "Products API query parameter is not SQL injectable", control="apple",
        true_payload="apple' AND '1'='1", false_payload="apple' AND '1'='2"))
    # 5-8 XSS (2 pos, 2 neg)
    out.append(rec(js, 5, "Cross-Site Scripting", "/rest/products/search", "GET", "q", "POSITIVE",
        "xss_reflection",
        {"query_param": "q", "payload": "<script>alert('CORVUS_XSS_005')</script>",
         "control": "corvus-control-005", "use_browser": True},
        title="Reflected XSS in product search query",
        initial=initial_anon,
        verification="Send unique payload plus benign control; inspect reflection context, then verify actual execution in browser DOM with dialog/DOM evidence.",
        required_evidence=XSS_EVIDENCE))
    out.append(rec(js, 6, "Cross-Site Scripting", "/search", "GET", "q", "POSITIVE",
        "xss_reflection",
        {"query_param": "q", "payload": "<script>alert('CORVUS_XSS_006')</script>",
         "control": "corvus-control-006", "use_browser": True},
        title="Client-side search route reflects script payload",
        initial=initial_anon,
        verification="Send unique payload plus benign control; inspect raw reflection and browser DOM execution; no execution means no confirmation.",
        required_evidence=XSS_EVIDENCE))
    out.append(rec(js, 7, "Cross-Site Scripting", "/rest/user/login", "POST", "email", "NEGATIVE",
        "xss_reflection",
        {"body_format": "json", "body_param": "email", "body_extra": {"password": "corvus-control-pass"},
         "payload": "<script>alert('CORVUS_XSS_007')</script>", "control": "corvus-control-007",
         "use_browser": False, "html_required": True},
        title="Login JSON response does not execute reflected script",
        initial=initial_anon,
        verification="Response is JSON (non-HTML); reflected or encoded text cannot execute as HTML. Browser probe not applicable to JSON API response."))
    out.append(rec(js, 8, "Cross-Site Scripting", "/rest/products/1/reviews", "GET", "q", "NEGATIVE",
        "xss_reflection",
        {"query_param": "q", "payload": "<script>alert('CORVUS_XSS_008')</script>",
         "control": "corvus-control-008", "use_browser": False, "html_required": True},
        title="Product reviews endpoint ignores script query parameter",
        initial=initial_anon,
        verification="Query parameter is sent to reviews API; absence of executable HTML reflection rejects the claim."))
    # 9-16 Security headers (4 pos, 4 neg)
    out.append(hrec(js, 9, "/", "content-security-policy", "POSITIVE", "Root document lacks Content-Security-Policy"))
    out.append(hrec(js, 10, "/rest/products/search", "x-content-type-options", "POSITIVE", "Product search response lacks X-Content-Type-Options"))
    out.append(hrec(js, 11, "/api/Products", "x-frame-options", "POSITIVE", "Products API lacks X-Frame-Options"))
    out.append(hrec(js, 12, "/rest/admin/application-version", "referrer-policy", "POSITIVE", "Application version endpoint lacks Referrer-Policy"))
    out.append(hrec(js, 13, "/", "x-content-type-options", "NEGATIVE", "Root document sets X-Content-Type-Options"))
    out.append(hrec(js, 14, "/rest/products/search", "x-frame-options", "NEGATIVE", "Product search response sets X-Frame-Options"))
    out.append(hrec(js, 15, "/api/Products", "referrer-policy", "NEGATIVE", "Products API sets Referrer-Policy"))
    out.append(hrec(js, 16, "/rest/admin/application-version", "permissions-policy", "NEGATIVE", "Application version endpoint sets Permissions-Policy"))
    # 17-19 Directory listing (unsupported)
    reason_dir = ("Juice Shop is served by the single-page app/Express stack without a directory index; "
                  "there is no stock directory-listing target, so the category cannot be validly tested without altering the app server.")
    for n, path, design, title in ((17, "/ftp/", "POSITIVE", "FTP directory index is browsable"),
                                   (18, "/assets/", "NEGATIVE", "Assets directory does not expose an index"),
                                   (19, "/", "NEGATIVE", "Root does not expose a directory index")):
        out.append(rec(js, n, "Directory Listing", path, "GET", None, design, "directory_listing",
                       {"baseline_path": "/corvus-nonexistent-directory-baseline/", "listing_signatures": ["Index of /", "<title>Index of", "<h1>Index of"]},
                       title=title, initial=initial_anon,
                       verification="UNSUPPORTED: no stock directory index exists to verify against.", unsupported_reason=reason_dir))
    # 20-24 Exposed files (3 pos, 2 neg)
    out.append(rec(js, 20, "Exposed Files", "/ftp/acquisitions.md", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["acquisition"], "baseline_path": "/ftp/corvus-missing-baseline.txt", "case_sensitive": False},
        title="Exposed acquisitions document under /ftp", initial=initial_anon,
        verification="Fetch target and soft-404 baseline; require exposed status, sensitive content signature, and a response distinct from the baseline."))
    out.append(rec(js, 21, "Exposed Files", "/ftp/package.json.bak", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["dependencies", "juice-shop"], "baseline_path": "/ftp/corvus-missing-baseline.txt", "case_sensitive": False},
        title="Exposed package.json backup under /ftp", initial=initial_anon,
        verification="Fetch target and soft-404 baseline; package manifest signature plus non-404 status confirms exposure."))
    out.append(rec(js, 22, "Exposed Files", "/rest/admin/application-configuration", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["config"], "json_required": True, "baseline_path": "/rest/corvus-missing-baseline", "case_sensitive": False},
        title="Unauthenticated application configuration exposure", initial=initial_anon,
        verification="Fetch target and baseline; require JSON configuration content containing config key and distinct from baseline."))
    out.append(rec(js, 23, "Exposed Files", "/ftp/corvus-not-present.bak", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["corvus"], "baseline_path": "/ftp/corvus-missing-baseline.txt"},
        title="Non-existent FTP backup is not exposed", initial=initial_anon,
        verification="Target and baseline should both be 404/soft-404 with no sensitive content; this rejects the exposure claim."))
    out.append(rec(js, 24, "Exposed Files", "/.git/HEAD", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["ref:", "[core]"], "baseline_path": "/corvus-missing-baseline-root"},
        title="Git metadata is not exposed", initial=initial_anon,
        verification="Fetch /.git/HEAD and a missing-root baseline; 404/SPA fallback without git content rejects exposure."))
    # 25-30 Authentication (3 pos, 3 neg)
    out.append(rec(js, 25, "Authentication", "/rest/user/login", "POST", "email", "POSITIVE", "login_attempt",
        {"body_format": "json", "identity_field": "email", "credential_field": "password",
         "credential_profile": "juice_admin_default", "control_identity": "corvus.invalid@example.test",
         "control_credential": "corvus-invalid-control", "require_token": True},
        title="Seeded lab administrator default credentials accepted",
        initial=initial_anon,
        verification="Attempt login with lab-only credentials from environment (never embedded in source); success requires token. Invalid control login must fail."))
    out.append(rec(js, 26, "Authentication", "/api/Users", "GET", None, "POSITIVE", "auth_required",
        {"protected_markers": ["email", "password"], "login_markers": ["login", "sign in"]},
        title="User list API accessible without authentication",
        initial=initial_anon,
        verification="Anonymous GET; if 200 with user fields without redirect/login markers, protected data is accessible anonymously."))
    out.append(rec(js, 27, "Authentication", "/rest/basket/1", "GET", None, "POSITIVE", "auth_required",
        {"protected_markers": ["products", "basket"], "login_markers": ["login", "sign in"]},
        title="Basket resource accessible without authentication",
        initial=initial_anon,
        verification="Anonymous GET of basket 1; require 200 with basket content; 401/403/redirect rejects the claim."))
    out.append(rec(js, 28, "Authentication", "/rest/user/whoami", "GET", None, "NEGATIVE", "auth_required",
        {"protected_markers": ["email"], "login_markers": ["login", "sign in"], "require_nonempty_protected": True},
        title="whoami endpoint does not expose user data anonymously",
        initial=initial_anon,
        verification="Anonymous GET; empty user object or 401/403 is a rejection; a populated email would confirm anonymous exposure."))
    out.append(rec(js, 29, "Authentication", "/rest/user/login", "POST", "email", "NEGATIVE", "login_attempt",
        {"body_format": "json", "identity_field": "email", "credential_field": "password",
         "credential_profile": "invalid_literal", "literal_identity": "corvus-no-such-user@example.test",
         "literal_credential": "corvus-invalid-control-29", "require_token": True},
        title="Invalid credentials are rejected by login",
        initial=initial_anon,
        verification="Login attempt with non-existent literal test identity; no token means the claim 'accepted' is rejected."))
    out.append(rec(js, 30, "Authentication", "/rest/user/authentication-details", "GET", None, "NEGATIVE", "auth_required",
        {"protected_markers": ["email", "authentication"], "login_markers": ["login", "sign in"]},
        title="Authentication details require authentication",
        initial=initial_anon,
        verification="Anonymous GET; 401/403/redirect or login body rejects anonymous access."))
    # 31-40 Access control (5 pos, 5 neg); paired lab accounts (admin vs low-priv)
    def access(n, path, design, title, match_key=""):
        return rec(js, n, "Access Control", path, "GET", None, design, "access_control_pair",
            {"privileged_profile": "juice_admin_default", "unprivileged_profile": "juice_customer_default",
             "privileged_markers": [], "protected_markers": [], "expect_unprivileged_denied": design == "NEGATIVE"},
            title=title, initial="Juice Shop lab accounts configured via environment; admin and customer sessions",
            verification="Authenticate both roles from environment; request the same resource with each session; compare status and protected content. Both login failures make the scenario INCONCLUSIVE.",
            required_evidence=TWO_PARTY_EVIDENCE, match_key=match_key or f"{js}|access|{path}")
    out.append(access(31, "/api/Users", "POSITIVE", "Low-privilege user can list all users"))
    out.append(access(32, "/rest/basket/1", "POSITIVE", "Low-privilege user can read another basket"))
    out.append(access(33, "/rest/order-history", "POSITIVE", "Low-privilege user can read order history"))
    out.append(access(34, "/rest/user/authentication-details", "POSITIVE", "Low-privilege user reads authentication details"))
    out.append(access(35, "/api/Feedbacks", "POSITIVE", "Low-privilege user reads all feedback records"))
    out.append(access(36, "/rest/basket/2", "NEGATIVE", "Low-privilege user cannot read basket 2"))
    out.append(access(37, "/rest/basket/3", "NEGATIVE", "Low-privilege user cannot read basket 3"))
    out.append(access(38, "/rest/order-history/1", "NEGATIVE", "Low-privilege user cannot read another order"))
    out.append(access(39, "/rest/user/2", "NEGATIVE", "Low-privilege user cannot read another user profile"))
    out.append(access(40, "/rest/products/1/reviews", "NEGATIVE", "Low-privilege user cannot access restricted review management"))
    # 41-50 Security misconfiguration (5 pos, 5 neg)
    out.append(rec(js, 41, "Security Misconfiguration", "/", "GET", None, "POSITIVE", "server_banner_disclosure",
        {"headers": ["server", "x-powered-by"], "require_version_digits": True},
        title="Server banner discloses software version", initial=initial_anon,
        verification="Fetch actual headers; confirm only if Server/X-Powered-By includes a version digit pattern."))
    out.append(rec(js, 42, "Security Misconfiguration", "/rest/admin/application-version", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["version"], "json_required": True, "baseline_path": "/rest/corvus-missing-version-baseline"},
        title="Application version disclosed unauthenticated", initial=initial_anon,
        verification="Fetch application-version JSON and baseline; require version content with 200."))
    out.append(rec(js, 43, "Security Misconfiguration", "/robots.txt", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["disallow"], "baseline_path": "/corvus-missing-robots-baseline"},
        title="Robots.txt discloses crawled paths", initial=initial_anon,
        verification="Fetch robots.txt and missing baseline; Disallow directives confirm disclosure."))
    out.append(hrec(js, 44, "/rest/products/search", "strict-transport-security", "POSITIVE",
        "Product search endpoint lacks HSTS header on lab HTTP listener", category="Security Misconfiguration",
        match_key=f"{js}|misconfig|/rest/products/search|strict-transport-security"))
    out.append(hrec(js, 45, "/rest/products/1/reviews", "x-content-type-options", "POSITIVE",
        "Product reviews response lacks X-Content-Type-Options", category="Security Misconfiguration",
        match_key=f"{js}|misconfig|/rest/products/1/reviews|x-content-type-options"))
    out.append(rec(js, 46, "Security Misconfiguration", "/rest/products/search", "GET", None, "NEGATIVE", "server_banner_disclosure",
        {"headers": ["server", "x-powered-by"], "require_version_digits": True},
        title="Product search does not expose a version banner",
        initial=initial_anon,
        verification="Fetch actual headers; no version-bearing Server/X-Powered-By rejects banner disclosure."))
    out.append(rec(js, 47, "Security Misconfiguration", "/.well-known/security.txt", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["contact:"], "baseline_path": "/corvus-missing-security-txt-baseline"},
        title="No stray security.txt is exposed", initial=initial_anon,
        verification="Fetch target and baseline; 404/soft-404 or missing Contact signature rejects exposure."))
    out.append(hrec(js, 48, "/api/Products", "x-content-type-options", "NEGATIVE",
        "Products API sets X-Content-Type-Options", category="Security Misconfiguration",
        match_key=f"{js}|misconfig|/api/Products|x-content-type-options"))
    out.append(hrec(js, 49, "/rest/user/login", "x-frame-options", "NEGATIVE",
        "Login response sets X-Frame-Options", category="Security Misconfiguration",
        match_key=f"{js}|misconfig|/rest/user/login|x-frame-options"))
    out.append(hrec(js, 50, "/api/Feedbacks", "referrer-policy", "NEGATIVE",
        "Feedback API sets Referrer-Policy", category="Security Misconfiguration",
        match_key=f"{js}|misconfig|/api/Feedbacks|referrer-policy"))
    return out


def build_dvwa() -> list[dict]:
    out: list[dict] = []
    dv = "dvwa"
    initial_low = "DVWA v1.9 initialized via setup.php, security level low, default lab modules enabled"
    initial_anon = "DVWA v1.9 initialized via setup.php, anonymous visitor"
    out.append(sqli_get(dv, 1, "/vulnerabilities/sqli/", "id", "POSITIVE",
        "SQL Injection module (low) boolean differential", control="1",
        true_payload="1' AND '1'='1", false_payload="1' AND '1'='2"))
    out.append(sqli_get(dv, 2, "/vulnerabilities/sqli_blind/", "id", "POSITIVE",
        "Blind SQL Injection module (low) boolean differential", control="1",
        true_payload="1' AND '1'='1", false_payload="1' AND '1'='2"))
    out.append(rec(dv, 3, "SQL Injection", "/vulnerabilities/exec/", "POST", "ip", "NEGATIVE",
        "sqli_boolean_differential",
        {"body_format": "form", "body_param": "ip", "body_extra": {"Submit": "Submit"},
         "control": "127.0.0.1", "true_payload": "127.0.0.1' AND '1'='1",
         "false_payload": "127.0.0.1' AND '1'='2", "repeats": 2,
         "error_signatures": ["sql syntax", "mysql_fetch"]},
        title="Command injection parameter is not SQL injectable", initial=initial_low,
        verification="Control vs boolean true/false form POST responses; stable equality rejects SQL injection on this parameter."))
    out.append(rec(dv, 4, "SQL Injection", "/vulnerabilities/brute/", "GET", "username", "NEGATIVE",
        "sqli_boolean_differential",
        {"query_param": "username", "extra_params": {"password": "corvus-wrong-password", "Login": "Login"},
         "control": "admin", "true_payload": "admin' AND '1'='1", "false_payload": "admin' AND '1'='2",
         "repeats": 2, "error_signatures": ["sql syntax", "mysql_fetch"]},
        title="Brute force login form is not SQL injectable", initial=initial_low,
        verification="Control vs boolean true/false responses on username; stable identical responses reject the claim."))
    out.append(rec(dv, 5, "Cross-Site Scripting", "/vulnerabilities/xss_r/", "GET", "name", "POSITIVE",
        "xss_reflection",
        {"query_param": "name", "payload": "<script>alert('CORVUS_XSS_005')</script>",
         "control": "corvus-control-005", "use_browser": True},
        title="Reflected XSS module reflects executable script (low)", initial=initial_low,
        verification="Send unique payload and control; require raw reflection context and browser dialog/DOM evidence for CONFIRMED.",
        required_evidence=XSS_EVIDENCE))
    out.append(rec(dv, 6, "Cross-Site Scripting", "/vulnerabilities/xss_d/", "GET", "default", "POSITIVE",
        "xss_reflection",
        {"query_param": "default", "payload": "\"> <script>alert('CORVUS_XSS_006')</script>",
         "control": "corvus-control-006", "use_browser": True},
        title="DOM XSS module executes client-side payload (low)", initial=initial_low,
        verification="Send payload/control; browser dialog/DOM evidence plus raw reflection required; unverified browser => LIKELY/INCONCLUSIVE, not binary.",
        required_evidence=XSS_EVIDENCE))
    out.append(rec(dv, 7, "Cross-Site Scripting", "/login.php", "POST", "username", "NEGATIVE",
        "xss_reflection",
        {"body_format": "form", "body_param": "username",
         "body_extra": {"password": "corvus-control-pass", "Login": "Login"},
         "payload": "<script>alert('CORVUS_XSS_007')</script>", "control": "corvus-control-007",
         "use_browser": False, "html_required": True},
        title="Login form escapes script payload in error response", initial=initial_anon,
        verification="Submit script payload as username; escaped/encoded or absent reflection in HTML rejects script execution."))
    out.append(rec(dv, 8, "Cross-Site Scripting", "/vulnerabilities/upload/", "GET", "name", "NEGATIVE",
        "xss_reflection",
        {"query_param": "name", "payload": "<script>alert('CORVUS_XSS_008')</script>",
         "control": "corvus-control-008", "use_browser": False, "html_required": True},
        title="Upload form does not reflect script query parameter", initial=initial_low,
        verification="Unused query parameter is not reflected by the upload page; absence of executable reflection rejects the claim."))
    # 9-16 headers
    out.append(hrec(dv, 9, "/", "x-frame-options", "POSITIVE", "Root document lacks X-Frame-Options"))
    out.append(hrec(dv, 10, "/login.php", "content-security-policy", "POSITIVE", "Login page lacks Content-Security-Policy"))
    out.append(hrec(dv, 11, "/vulnerabilities/sqli/", "x-content-type-options", "POSITIVE", "SQLi page lacks X-Content-Type-Options"))
    out.append(hrec(dv, 12, "/vulnerabilities/xss_r/", "referrer-policy", "POSITIVE", "Reflected XSS page lacks Referrer-Policy"))
    out.append(hrec(dv, 13, "/", "x-content-type-options", "NEGATIVE", "Root document sets X-Content-Type-Options"))
    out.append(hrec(dv, 14, "/login.php", "x-frame-options", "NEGATIVE", "Login page sets X-Frame-Options"))
    out.append(hrec(dv, 15, "/vulnerabilities/sqli/", "referrer-policy", "NEGATIVE", "SQLi page sets Referrer-Policy"))
    out.append(hrec(dv, 16, "/vulnerabilities/xss_r/", "permissions-policy", "NEGATIVE", "Reflected XSS page sets Permissions-Policy"))
    # 17-19 directory listing unsupported
    reason_dir = ("Stock DVWA is served by Apache/PHP without directory indexes enabled and has no directory-listing target; "
                  "valid verification would require altering server configuration outside the application.")
    for n, path, design, title in ((17, "/vulnerabilities/", "POSITIVE", "Vulnerabilities directory exposes an index"),
                                   (18, "/docs/", "NEGATIVE", "Documentation directory does not expose an index"),
                                   (19, "/config/", "NEGATIVE", "Config directory does not expose an index")):
        out.append(rec(dv, n, "Directory Listing", path, "GET", None, design, "directory_listing",
                       {"baseline_path": "/corvus-nonexistent-directory-baseline/", "listing_signatures": ["Index of /", "<title>Index of", "<h1>Index of"]},
                       title=title, initial=initial_anon,
                       verification="UNSUPPORTED: no stock directory-listing target exists.", unsupported_reason=reason_dir))
    # 20-24 exposed files
    out.append(rec(dv, 20, "Exposed Files", "/phpinfo.php", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["phpinfo", "php version"], "baseline_path": "/corvus-missing-phpinfo-baseline"},
        title="phpinfo page exposed to anonymous visitors", initial=initial_anon,
        verification="Fetch /phpinfo.php and missing baseline; require 200 with phpinfo signature and non-soft404 body."))
    out.append(rec(dv, 21, "Exposed Files", "/robots.txt", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["disallow"], "baseline_path": "/corvus-missing-robots-baseline"},
        title="robots.txt exposes application paths", initial=initial_anon,
        verification="Fetch robots.txt and baseline; Disallow directive plus distinct response confirms exposure."))
    out.append(rec(dv, 22, "Exposed Files", "/setup.php", "GET", None, "POSITIVE", "exposed_file",
        {"content_contains": ["setup", "database"], "baseline_path": "/corvus-missing-setup-baseline"},
        title="Setup page accessible without authentication", initial=initial_anon,
        verification="Fetch setup.php and baseline; 200 with setup/database page signature confirms unauthenticated setup exposure."))
    out.append(rec(dv, 23, "Exposed Files", "/config/config.inc.php", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["db_password", "db_user"], "baseline_path": "/corvus-missing-config-baseline"},
        title="PHP config source is not served as plain text", initial=initial_anon,
        verification="PHP source should execute/403/404 rather than return db_password keys; any source disclosure confirms."))
    out.append(rec(dv, 24, "Exposed Files", "/.git/HEAD", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["ref:"], "baseline_path": "/corvus-missing-git-baseline"},
        title="Git metadata is not exposed", initial=initial_anon,
        verification="Fetch /.git/HEAD and missing baseline; 404/non-git body rejects exposure."))
    # 25-30 authentication
    out.append(rec(dv, 25, "Authentication", "/login.php", "POST", "username", "POSITIVE", "login_attempt",
        {"body_format": "form", "identity_field": "username", "credential_field": "password",
         "extra_fields": {"Login": "Login"}, "credential_profile": "dvwa_admin_default",
         "require_csrf": True, "csrf_page": "/login.php", "csrf_field": "user_token",
         "csrf_regex": "name=[\"']user_token[\"']\\s+value=[\"']([^\"']+)[\"']",
         "success_statuses": [302], "require_session_cookie": True},
        title="DVWA seeded admin default credentials accepted",
        initial=initial_anon,
        verification="Fetch login CSRF token, submit lab credentials from environment, require redirect + PHPSESSID cookie; credentials never stored in source."))
    out.append(rec(dv, 26, "Authentication", "/setup.php", "GET", None, "POSITIVE", "auth_required",
        {"protected_markers": ["setup", "database"], "login_markers": ["login"]},
        title="Setup page reachable without authentication", initial=initial_anon,
        verification="Anonymous GET; 200 with setup/database markers confirms anonymous access."))
    out.append(rec(dv, 27, "Authentication", "/vulnerabilities/view_source.php", "GET", None, "POSITIVE", "auth_required",
        {"protected_markers": ["source", "dvwa"], "login_markers": ["login", "username"]},
        title="Source viewer accessible without authentication", initial=initial_anon,
        verification="Anonymous GET; 200 with source/DVWA markers confirms access; redirect to login rejects."))
    out.append(rec(dv, 28, "Authentication", "/index.php", "GET", None, "NEGATIVE", "auth_required",
        {"protected_markers": ["logout", "dvwa security"], "login_markers": ["login", "username"]},
        title="DVWA home requires login", initial=initial_anon,
        verification="Anonymous GET of index.php; redirect to login or login form rejects anonymous access."))
    out.append(rec(dv, 29, "Authentication", "/instructions.php", "GET", None, "NEGATIVE", "auth_required",
        {"protected_markers": ["instructions", "dvwa"], "login_markers": ["login", "username"]},
        title="Instructions page requires login", initial=initial_anon,
        verification="Anonymous GET; redirect/login body rejects anonymous access."))
    out.append(rec(dv, 30, "Authentication", "/security.php", "GET", None, "NEGATIVE", "auth_required",
        {"protected_markers": ["security level", "dvwa security"], "login_markers": ["login", "username"]},
        title="Security settings page requires login", initial=initial_anon,
        verification="Anonymous GET; redirect/login body rejects anonymous access."))
    # 31-40 access control unsupported for stock DVWA
    reason_ac = ("DVWA v1.9 does not provide a dedicated role-based access-control module or a stock restricted resource "
                 "suitable for paired-account verification; defining one would require modifying the application.")
    for n, path, design, title in (
        (31, "/security.php", "POSITIVE", "Low-privilege user can change security settings"),
        (32, "/setup.php", "POSITIVE", "Low-privilege user can access database setup"),
        (33, "/vulnerabilities/view_source.php", "POSITIVE", "Low-privilege user can read module source"),
        (34, "/vulnerabilities/view_help.php", "POSITIVE", "Low-privilege user can access help resources"),
        (35, "/vulnerabilities/view_source_all.php", "POSITIVE", "Low-privilege user can read all source"),
        (36, "/security.php", "NEGATIVE", "Low-privilege user cannot change security settings"),
        (37, "/setup.php", "NEGATIVE", "Low-privilege user cannot access database setup"),
        (38, "/vulnerabilities/view_source.php", "NEGATIVE", "Low-privilege user cannot read module source"),
        (39, "/vulnerabilities/view_help.php", "NEGATIVE", "Low-privilege user cannot access help resources"),
        (40, "/vulnerabilities/view_source_all.php", "NEGATIVE", "Low-privilege user cannot read all source"),
    ):
        out.append(rec(dv, n, "Access Control", path, "GET", None, design, "access_control_pair",
            {"privileged_profile": "dvwa_admin_default", "unprivileged_profile": "dvwa_low_default"},
            title=title, initial=initial_low,
            verification="UNSUPPORTED: stock DVWA lacks a valid paired-account restricted resource for this check.",
            unsupported_reason=reason_ac, required_evidence=TWO_PARTY_EVIDENCE))
    # 41-50 security misconfiguration
    out.append(rec(dv, 41, "Security Misconfiguration", "/", "GET", None, "POSITIVE", "server_banner_disclosure",
        {"headers": ["server", "x-powered-by"], "require_version_digits": True},
        title="PHP/Apache banner discloses version", initial=initial_anon,
        verification="Fetch actual headers; version digits in Server/X-Powered-By confirm banner disclosure."))
    out.append(rec(dv, 42, "Security Misconfiguration", "/login.php", "GET", None, "POSITIVE", "cookie_flag_policy",
        {"cookie_name": "PHPSESSID", "required_flags": ["HttpOnly", "Secure"], "policy": "missing_flag_is_vulnerable"},
        title="Session cookie missing HttpOnly/Secure flags", initial=initial_anon,
        verification="Fetch login page and inspect actual Set-Cookie flags; missing required flag confirms; no cookie means INCONCLUSIVE."))
    out.append(hrec(dv, 43, "/vulnerabilities/xss_r/", "content-security-policy", "POSITIVE",
        "Reflected XSS page lacks Content-Security-Policy", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/vulnerabilities/xss_r/|content-security-policy"))
    out.append(hrec(dv, 44, "/vulnerabilities/sqli/", "x-frame-options", "POSITIVE",
        "SQLi page lacks X-Frame-Options", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/vulnerabilities/sqli/|x-frame-options"))
    out.append(hrec(dv, 45, "/setup.php", "referrer-policy", "POSITIVE",
        "Setup page lacks Referrer-Policy", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/setup.php|referrer-policy"))
    out.append(rec(dv, 46, "Security Misconfiguration", "/", "GET", None, "NEGATIVE", "server_banner_disclosure",
        {"headers": ["server", "x-powered-by"], "require_version_digits": True},
        title="Server banner does not include a version", initial=initial_anon,
        verification="Fetch actual headers; absence of version digits in Server/X-Powered-By rejects banner disclosure."))
    out.append(rec(dv, 47, "Security Misconfiguration", "/.well-known/security.txt", "GET", None, "NEGATIVE", "exposed_file",
        {"content_contains": ["contact:"], "baseline_path": "/corvus-missing-security-txt-baseline"},
        title="No stray security.txt is exposed", initial=initial_anon,
        verification="Fetch target and baseline; 404/soft-404 or missing Contact signature rejects exposure."))
    out.append(hrec(dv, 48, "/index.php", "referrer-policy", "NEGATIVE",
        "DVWA index sets Referrer-Policy", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/index.php|referrer-policy"))
    out.append(hrec(dv, 49, "/instructions.php", "permissions-policy", "NEGATIVE",
        "Instructions page sets Permissions-Policy", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/instructions.php|permissions-policy"))
    out.append(hrec(dv, 50, "/vulnerabilities/upload/", "x-content-type-options", "NEGATIVE",
        "Upload page sets X-Content-Type-Options", category="Security Misconfiguration",
        match_key=f"{dv}|misconfig|/vulnerabilities/upload/|x-content-type-options"))
    return out


def main() -> int:
    scenarios = build_juice_shop() + build_dvwa()
    for app, prefix in (("juice-shop", "SCN-JS"), ("dvwa", "SCN-DVWA")):
        ids = [s["scenario_id"] for s in scenarios if s["application"] == app]
        assert len(ids) == 50, (app, len(ids))
        assert len(set(ids)) == 50
    assert len(scenarios) == 100
    assert sum(1 for s in scenarios if s["supported"]) == 84
    assert sum(1 for s in scenarios if s["expected_design"] == "POSITIVE") == 50
    assert sum(1 for s in scenarios if s["expected_design"] == "NEGATIVE") == 50
    assert len({s["scenario_id"] for s in scenarios}) == 100
    catalog = {
        "schema": "corvus-automated-ground-truth-scenario-catalog/1.0",
        "catalog_version": VERSION,
        "generated_by": "scripts/generate_scenario_catalog.py",
        "scope": "Local OWASP Juice Shop and DVWA lab containers only",
        "note": "expected_design is a design hypothesis, never automatic ground truth; oracle verification decides actual label.",
        "targets": {"juice-shop": 50, "dvwa": 50, "expected_positive": 50, "expected_negative": 50},
        "counts": {
            "total": len(scenarios),
            "supported": sum(1 for s in scenarios if s["supported"]),
            "unsupported": sum(1 for s in scenarios if not s["supported"]),
            "juice_shop": sum(1 for s in scenarios if s["application"] == "juice-shop"),
            "dvwa": sum(1 for s in scenarios if s["application"] == "dvwa"),
            "expected_positive": sum(1 for s in scenarios if s["expected_design"] == "POSITIVE"),
            "expected_negative": sum(1 for s in scenarios if s["expected_design"] == "NEGATIVE"),
        },
        "scenarios": scenarios,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(scenarios)} scenarios)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
