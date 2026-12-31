"""Independent ground-truth oracle for the local Juice Shop / DVWA experiment.

The oracle never reads scanner output, Random Forest predictions, severity
scores, or CORVUS validation status.  It verifies application behaviour by
issuing its own controlled HTTP requests (and an optional browser DOM probe for
XSS) and capturing raw evidence through :class:`EvidenceCapture`.
"""
from __future__ import annotations

import html
import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode, urljoin, urlparse

import requests

from .allowlist import LabAllowlist, TargetRejected
from .evidence_capture import EvidenceCapture

ORACLE_VERSION = "independent-oracle/1.0.0"
ALLOWED_LABELS = ("CONFIRMED", "REJECTED", "LIKELY", "INCONCLUSIVE")
ORACLE_STATUSES = ("VERIFIED", "INCONCLUSIVE", "ORACLE_ERROR")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha_text(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


_CSRF_VALUE_RE = re.compile(
    r"(?i)(name=[\"'](?:user_token|csrf_token|csrfmiddlewaretoken)[\"']\s+value=[\"'])([^\"']+)([\"'])"
)
_CSRF_JSON_RE = re.compile(
    r"(?i)(\"(?:csrf|csrf_token|csrftoken|token)\"\s*:\s*\")([^\"]+)(\")"
)


def _stable_body_fingerprint(body: str) -> str:
    """Remove per-request CSRF tokens from the body before hashing."""
    normalized = _CSRF_VALUE_RE.sub(lambda m: m.group(1) + "TOKEN" + m.group(3), body)
    normalized = _CSRF_JSON_RE.sub(lambda m: m.group(1) + "TOKEN" + m.group(3), normalized)
    return _sha_text(normalized)


def _json_token(payload: Any) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    auth = payload.get("authentication")
    if isinstance(auth, dict) and isinstance(auth.get("token"), str) and auth["token"]:
        return auth["token"]
    token = payload.get("token")
    if isinstance(token, str) and token:
        return token
    return None


class IndependentOracle:
    def __init__(
        self,
        allowlist: LabAllowlist,
        capture: EvidenceCapture,
        *,
        env: Optional[Dict[str, str]] = None,
        base_urls: Optional[Dict[str, str]] = None,
        browser_probe=None,
    ):
        self.allowlist = allowlist
        self.capture = capture
        self.env = dict(os.environ if env is None else env)
        self.base_urls = base_urls or {}
        self._browser_probe_impl = browser_probe
        self._current_refs: List[str] = []

    # ---- public API ------------------------------------------------------
    def verify_scenario(self, scenario: Dict[str, Any], base_url: Optional[str] = None) -> Dict[str, Any]:
        if scenario.get("execution_status") != "DEFINED":
            raise ValueError(f"scenario {scenario.get('scenario_id')} is not executable (execution_status)")
        app = scenario.get("application")
        base = base_url or self.base_urls.get(app)
        if not base:
            raise ValueError(f"no base URL configured for application {app}")
        base = base.rstrip("/")
        self.allowlist.check_url(base)
        self._current_refs = []
        started = time.perf_counter()
        oracle_type = scenario.get("oracle_type")
        handlers = {
            "header_policy": self._oracle_header_policy,
            "exposed_file": self._oracle_exposed_file,
            "directory_listing": self._oracle_directory_listing,
            "xss_reflection": self._oracle_xss_reflection,
            "sqli_boolean_differential": self._oracle_sqli_boolean,
            "sqli_login_bypass": self._oracle_sqli_login_bypass,
            "auth_required": self._oracle_auth_required,
            "access_control_pair": self._oracle_access_control_pair,
            "login_attempt": self._oracle_login_attempt,
            "server_banner_disclosure": self._oracle_server_banner,
            "cookie_flag_policy": self._oracle_cookie_flag_policy,
        }
        handler = handlers.get(oracle_type)
        if handler is None:
            result = self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"unsupported oracle_type: {oracle_type}")
        else:
            try:
                result = handler(scenario, base)
            except TargetRejected:
                # Safety violation must abort the experiment, never become a label.
                raise
            except Exception as exc:  # oracle failure is recorded honestly
                result = self._result(
                    scenario, "INCONCLUSIVE", "ORACLE_ERROR",
                    f"oracle error: {type(exc).__name__}: {exc}",
                )
        result.setdefault("scenario_id", scenario["scenario_id"])
        result["oracle_version"] = ORACLE_VERSION
        result["checked_at"] = _utcnow()
        result["duration_seconds"] = round(time.perf_counter() - started, 4)
        result["evidence_refs"] = list(dict.fromkeys(self._current_refs))
        required_status = self.capture.required_evidence_status(
            scenario["scenario_id"], scenario.get("required_evidence", [])
        )
        result["required_evidence"] = required_status
        result["evidence_sufficient"] = bool(required_status.get("sufficient"))
        if result.get("ground_truth_label") in ("CONFIRMED", "REJECTED") and not result["evidence_sufficient"]:
            # Binary labels without complete required evidence cannot enter metrics.
            result["oracle_status"] = "INCONCLUSIVE"
            result["ground_truth_label"] = "LIKELY"
            result["reason"] = (result.get("reason", "") + " [downgraded: required evidence incomplete]").strip()
        return result

    # ---- result helper ---------------------------------------------------
    def _result(
        self,
        scenario: Dict[str, Any],
        label: str,
        status: Optional[str],
        reason: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if label not in ALLOWED_LABELS:
            raise ValueError(f"invalid oracle label {label}")
        if status is None:
            status = "VERIFIED" if label in ("CONFIRMED", "REJECTED") else "INCONCLUSIVE"
        if status not in ORACLE_STATUSES:
            raise ValueError(f"invalid oracle status {status}")
        return {
            "scenario_id": scenario["scenario_id"],
            "application": scenario.get("application"),
            "vulnerability_category": scenario.get("vulnerability_category"),
            "expected_design": scenario.get("expected_design"),
            "oracle_status": status,
            "ground_truth_label": label,
            "verification_method": "independent_oracle",
            "evidence_refs": [],
            "reason": reason,
            "details": details or {},
            "evidence_independence": {
                "uses_scanner_output": False,
                "uses_random_forest": False,
                "uses_corvus_validation": False,
                "uses_severity": False,
            },
        }

    # ---- HTTP helpers ----------------------------------------------------
    def _new_session(self) -> requests.Session:
        session = requests.Session()
        session.trust_env = False
        return session

    def _url(self, base_url: str, path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        return base_url.rstrip("/") + path

    def _request(
        self,
        scenario: Dict[str, Any],
        base_url: str,
        method: str,
        path: str,
        *,
        session: Optional[requests.Session] = None,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        role: str = "probe",
        timeout: Optional[float] = None,
        allow_redirects: bool = False,
    ) -> Tuple[Optional[requests.Response], Optional[str]]:
        url = self._url(base_url, path)
        self.allowlist.check_request_target(url)
        req_headers = {"User-Agent": "CORVUS-AGT-Oracle/1.0", "Accept": "*/*"}
        req_headers.update(headers or {})
        timeout = timeout or float(scenario.get("timeout") or 20)
        sess = session or self._new_session()
        started = time.perf_counter()
        try:
            response = sess.request(
                method.upper(),
                url,
                params=params,
                data=data,
                json=json_body,
                headers=req_headers,
                timeout=timeout,
                allow_redirects=allow_redirects,
                verify=False,
            )
        except requests.RequestException as exc:
            error = f"{type(exc).__name__}: {exc}"
            cap = self.capture.capture_http_exchange(
                scenario_id=scenario["scenario_id"], response=None,
                capture_method="oracle_direct_http", parameter=scenario.get("parameter"),
                metadata={"role": role, "method": method.upper(), "url": url, "duration_seconds": round(time.perf_counter() - started, 4)},
                request_error=error,
            )
            return None, error
        cap = self.capture.capture_http_exchange(
            scenario_id=scenario["scenario_id"], response=response,
            capture_method="oracle_direct_http", parameter=scenario.get("parameter"),
            metadata={
                "role": role,
                "duration_seconds": round(time.perf_counter() - started, 4),
                "path": path,
            },
        )
        for eid in cap.get("evidence_ids", []):
            if eid not in self._current_refs:
                self._current_refs.append(eid)
        return response, None

    @staticmethod
    def _body_text(response: requests.Response) -> str:
        return bytes(response.content or b"").decode("utf-8", errors="replace")

    @staticmethod
    def _headers_lower(response: requests.Response) -> Dict[str, str]:
        return {str(k).lower(): str(v) for k, v in response.headers.items()}

    def _send_input(
        self,
        scenario: Dict[str, Any],
        base_url: str,
        path: str,
        value: str,
        *,
        role: str,
        session: Optional[requests.Session] = None,
    ) -> Tuple[Optional[requests.Response], Optional[str]]:
        params = scenario.get("oracle_params") or {}
        method = str(scenario.get("http_method") or "GET").upper()
        parameter = scenario.get("parameter")
        if method == "GET":
            query_param = params.get("query_param") or parameter
            query: Dict[str, Any] = dict(params.get("extra_params") or {})
            if query_param:
                query[query_param] = value
            return self._request(scenario, base_url, "GET", path, params=query, role=role, session=session)
        body_format = str(params.get("body_format") or "form").lower()
        if body_format == "json":
            body = dict(params.get("body_extra") or {})
            param_key = params.get("body_param") or parameter
            if param_key:
                body[param_key] = value
            return self._request(scenario, base_url, method, path, json_body=body, role=role, session=session)
        body = dict(params.get("body_extra") or {})
        param_key = params.get("body_param") or parameter
        if param_key:
            body[param_key] = value
        return self._request(scenario, base_url, method, path, data=body, role=role, session=session)

    # ---- header / banner / cookie oracles -------------------------------
    def _oracle_header_policy(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        response, error = self._request(scenario, base_url, "GET", path, role="header_probe")
        if response is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"HTTP request failed: {error}")
        required = params.get("required_headers") or ([params.get("header_name")] if params.get("header_name") else [])
        required = [str(h).lower() for h in required if h]
        headers = self._headers_lower(response)
        missing = [h for h in required if not headers.get(h, "").strip()]
        details = {
            "status_code": response.status_code,
            "required_headers": required,
            "present_headers": {h: headers.get(h) for h in required},
            "missing_headers": missing,
            "policy": params.get("policy", "missing_is_vulnerable"),
        }
        if not required:
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "scenario defines no required headers", details)
        if missing:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                f"required security header(s) missing: {', '.join(missing)}", details,
            )
        return self._result(
            scenario, "REJECTED", "VERIFIED",
            "all scenario-required headers are present", details,
        )

    def _oracle_server_banner(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        response, error = self._request(scenario, base_url, "GET", scenario["target_endpoint"], role="banner_probe")
        if response is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"HTTP request failed: {error}")
        headers = self._headers_lower(response)
        wanted = [h.lower() for h in (params.get("headers") or ["server", "x-powered-by"])]
        require_digits = bool(params.get("require_version_digits", True))
        found: Dict[str, str] = {}
        for name in wanted:
            value = headers.get(name, "")
            if value and (not require_digits or re.search(r"\d", value)):
                found[name] = value
        details = {"status_code": response.status_code, "headers_checked": wanted, "version_banners": found}
        if found:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                f"server banner discloses version information: {found}", details,
            )
        return self._result(scenario, "REJECTED", "VERIFIED", "no version-bearing server banner found", details)

    @staticmethod
    def _set_cookies(response: requests.Response) -> List[str]:
        raw = getattr(response, "raw", None)
        raw_headers = getattr(raw, "headers", None) if raw is not None else None
        if raw_headers is not None and hasattr(raw_headers, "getlist"):
            try:
                values = raw_headers.getlist("Set-Cookie")
                if values:
                    return [str(v) for v in values]
            except Exception:
                pass
        single = response.headers.get("Set-Cookie")
        return [single] if single else []

    def _oracle_cookie_flag_policy(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        response, error = self._request(scenario, base_url, "GET", scenario["target_endpoint"], role="cookie_probe")
        if response is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"HTTP request failed: {error}")
        cookies = self._set_cookies(response)
        if not cookies:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "response did not set any cookie; cookie flags cannot be evaluated",
                {"status_code": response.status_code},
            )
        cookie_name = params.get("cookie_name")
        selected = [c for c in cookies if not cookie_name or c.strip().startswith(str(cookie_name) + "=")]
        if not selected:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                f"cookie {cookie_name!r} was not set; cannot evaluate flags",
                {"set_cookie_names": [c.split("=", 1)[0].strip() for c in cookies]},
            )
        required = [str(f).lower() for f in (params.get("required_flags") or ["httponly", "secure"])]
        missing_per_cookie: List[Dict[str, Any]] = []
        for cookie in selected:
            parts = [p.strip() for p in cookie.split(";")]
            flags = {p.split("=", 1)[0].strip().lower() for p in parts[1:] if p}
            missing = [f for f in required if f not in flags]
            if missing:
                missing_per_cookie.append({"cookie": parts[0].split("=", 1)[0].strip(), "missing_flags": missing})
        details = {"required_flags": required, "cookie_count": len(selected), "missing": missing_per_cookie}
        if missing_per_cookie:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                f"session cookie missing required flag(s): {missing_per_cookie}", details,
            )
        return self._result(scenario, "REJECTED", "VERIFIED", "all required cookie flags present", details)

    # ---- exposed files / directory listing ------------------------------
    @staticmethod
    def _baseline_path(scenario: Dict[str, Any]) -> str:
        params = scenario.get("oracle_params") or {}
        return str(params.get("baseline_path") or "/corvus-soft404-baseline-not-found")

    def _oracle_exposed_file(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        target, target_err = self._request(scenario, base_url, "GET", path, role="exposed_file_target")
        baseline, baseline_err = self._request(scenario, base_url, "GET", self._baseline_path(scenario), role="soft404_baseline")
        if target is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"target request failed: {target_err}")
        body = self._body_text(target)
        base_body = self._body_text(baseline) if baseline is not None else None
        exposed_statuses = set(params.get("exposed_statuses") or [200])
        case_sensitive = bool(params.get("case_sensitive", False))
        haystack = body if case_sensitive else body.lower()
        patterns = [p if case_sensitive else str(p).lower() for p in (params.get("content_contains") or [])]
        signature_hit = bool(patterns) and all(p in haystack for p in patterns)
        json_required = bool(params.get("json_required", False))
        json_ok = True
        if json_required:
            try:
                parsed_json = json.loads(body)
                json_ok = isinstance(parsed_json, (dict, list))
            except Exception:
                json_ok = False
        target_fp = (target.status_code, _stable_body_fingerprint(body))
        base_fp = (baseline.status_code, _stable_body_fingerprint(base_body)) if baseline is not None else None
        soft404_same = baseline is not None and target_fp == base_fp
        details = {
            "target_status": target.status_code,
            "baseline_status": baseline.status_code if baseline is not None else None,
            "target_body_sha256": _sha_text(body),
            "baseline_body_sha256": _sha_text(base_body) if base_body is not None else None,
            "signature_hit": signature_hit,
            "json_ok": json_ok,
            "soft404_same_as_baseline": soft404_same,
            "baseline_error": baseline_err,
        }
        if target.status_code in (401, 403, 404, 410):
            return self._result(scenario, "REJECTED", "VERIFIED", f"target returned {target.status_code}; file is not exposed", details)
        if soft404_same:
            return self._result(scenario, "REJECTED", "VERIFIED", "target response is identical to soft-404 baseline", details)
        if target.status_code in exposed_statuses and signature_hit and json_ok:
            return self._result(scenario, "CONFIRMED", "VERIFIED", "target exposes file with expected sensitive content signature and differs from baseline", details)
        if target.status_code in exposed_statuses:
            if baseline is None:
                return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "target returned content but soft-404 baseline could not be captured", details)
            if signature_hit and not json_ok:
                return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "content signature matched but JSON format was not valid", details)
            return self._result(scenario, "LIKELY", "INCONCLUSIVE", "target returned a non-baseline body but sensitive content signature was not matched", details)
        if target.status_code >= 500:
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", f"target returned server error {target.status_code}", details)
        if 300 <= target.status_code < 400:
            location = target.headers.get("Location", "")
            details["redirect_location"] = location
            return self._result(scenario, "REJECTED", "VERIFIED", "target redirects instead of serving the file", details)
        return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", f"unexpected target status {target.status_code}", details)

    def _oracle_directory_listing(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        target, target_err = self._request(scenario, base_url, "GET", scenario["target_endpoint"], role="directory_target")
        baseline, baseline_err = self._request(scenario, base_url, "GET", self._baseline_path(scenario), role="soft404_baseline")
        if target is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"target request failed: {target_err}")
        body = self._body_text(target)
        base_body = self._body_text(baseline) if baseline is not None else None
        signatures = params.get("listing_signatures") or ["Index of /", "<title>Index of", "<h1>Index of"]
        lowered = body.lower()
        hit = next((s for s in signatures if str(s).lower() in lowered), None)
        same_as_base = baseline is not None and (target.status_code, _stable_body_fingerprint(body)) == (baseline.status_code, _stable_body_fingerprint(base_body))
        details = {
            "target_status": target.status_code,
            "baseline_status": baseline.status_code if baseline is not None else None,
            "listing_signature_hit": hit,
            "same_as_baseline": same_as_base,
            "baseline_error": baseline_err,
        }
        if target.status_code in (401, 403, 404, 410):
            return self._result(scenario, "REJECTED", "VERIFIED", f"target returned {target.status_code}; no directory index", details)
        if target.status_code == 200 and hit and not same_as_base:
            return self._result(scenario, "CONFIRMED", "VERIFIED", f"directory listing signature detected: {hit!r}", details)
        if target.status_code == 200 and same_as_base:
            return self._result(scenario, "REJECTED", "VERIFIED", "response matches soft-404 baseline, not a directory listing", details)
        if target.status_code == 200:
            return self._result(scenario, "REJECTED", "VERIFIED", "200 response lacks a directory-listing signature", details)
        return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", f"unexpected target status {target.status_code}", details)

    # ---- SQL injection oracles ------------------------------------------
    @staticmethod
    def _fingerprint(response: requests.Response) -> Tuple[int, str, int]:
        body = bytes(response.content or b"").decode("utf-8", errors="replace")
        return response.status_code, _stable_body_fingerprint(body), len(body)

    def _oracle_sqli_boolean(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        control = str(params.get("control", "1"))
        true_payload = str(params.get("true_payload", ""))
        false_payload = str(params.get("false_payload", ""))
        repeats = max(1, int(params.get("repeats", 2)))
        if not true_payload or not false_payload:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", "scenario missing SQLi true/false payloads")
        control_resp, control_err = self._send_input(scenario, base_url, path, control, role="control")
        true_resps: List[requests.Response] = []
        false_resps: List[requests.Response] = []
        errors: List[str] = []
        for i in range(repeats):
            r, err = self._send_input(scenario, base_url, path, true_payload, role=f"true_{i + 1}")
            if r is not None:
                true_resps.append(r)
            else:
                errors.append(f"true request failed: {err}")
            r, err = self._send_input(scenario, base_url, path, false_payload, role=f"false_{i + 1}")
            if r is not None:
                false_resps.append(r)
            else:
                errors.append(f"false request failed: {err}")
        if control_resp is None or len(true_resps) != repeats or len(false_resps) != repeats:
            return self._result(
                scenario, "INCONCLUSIVE", "ORACLE_ERROR",
                "SQLi differential could not complete all control/test requests: " + "; ".join(errors[:3]),
                {"control_error": control_err},
            )
        fps_control = {self._fingerprint(control_resp)}
        fps_true = [self._fingerprint(r) for r in true_resps]
        fps_false = [self._fingerprint(r) for r in false_resps]
        stable = len(set(fps_true)) == 1 and len(set(fps_false)) == 1
        differ = bool(set(fps_true) != set(fps_false) and stable)
        signatures = [str(s).lower() for s in (params.get("error_signatures") or [])]
        error_hits: List[str] = []
        for r in [control_resp] + true_resps + false_resps:
            body_lower = self._body_text(r).lower()
            for sig in signatures:
                if sig and sig in body_lower:
                    if sig not in error_hits:
                        error_hits.append(sig)
        details = {
            "repeats": repeats,
            "control_fingerprint": [fps_control.pop()],
            "true_fingerprints": fps_true,
            "false_fingerprints": fps_false,
            "stable": stable,
            "differential": differ,
            "error_signatures_found": error_hits,
            "note": "Error strings alone are never treated as CONFIRMED.",
        }
        if differ and not any(r.status_code >= 500 for r in true_resps + false_resps):
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                "stable boolean differential observed between true and false SQL conditions across repeated requests", details,
            )
        if error_hits:
            return self._result(
                scenario, "LIKELY", "INCONCLUSIVE",
                "SQL error signature observed without a stable boolean differential; indication only, not confirmation", details,
            )
        if not stable:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "responses were not stable across repeated requests; cannot isolate injection effect", details,
            )
        if any(r.status_code >= 500 for r in true_resps + false_resps + [control_resp]):
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "one or more responses returned a server error", details)
        return self._result(
            scenario, "REJECTED", "VERIFIED",
            "true/false payload responses were stable and identical with no error signature; defined injection claim not supported", details,
        )

    def _login_profile(self, profile: str, scenario_params: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], str]:
        """Return (identity, credential, reason).  Credentials come from env or literal test values."""
        if profile == "invalid_literal":
            return (
                str(scenario_params.get("literal_identity") or "corvus-no-such-user@example.test"),
                str(scenario_params.get("literal_credential") or "corvus-invalid-control"),
                "literal invalid test credentials",
            )
        mapping = {
            "juice_admin_default": ("CORVUS_LAB_JUICE_ADMIN_EMAIL", "CORVUS_LAB_JUICE_ADMIN_PASSWORD"),
            "juice_customer_default": ("CORVUS_LAB_JUICE_CUSTOMER_EMAIL", "CORVUS_LAB_JUICE_CUSTOMER_PASSWORD"),
            "dvwa_admin_default": ("CORVUS_LAB_DVWA_ADMIN_USERNAME", "CORVUS_LAB_DVWA_ADMIN_PASSWORD"),
            "dvwa_low_default": ("CORVUS_LAB_DVWA_LOW_USERNAME", "CORVUS_LAB_DVWA_LOW_PASSWORD"),
        }
        if profile not in mapping:
            return None, None, f"unknown lab credential profile {profile!r}"
        id_key, pw_key = mapping[profile]
        identity = self.env.get(id_key, "")
        credential = self.env.get(pw_key, "")
        if not identity or not credential:
            return None, None, f"lab credentials for profile {profile!r} are not configured in environment"
        return identity, credential, "configured from environment"

    @staticmethod
    def _juice_token_from_response(response: requests.Response) -> Optional[str]:
        try:
            payload = response.json()
        except Exception:
            return None
        return _json_token(payload)

    def _perform_login(
        self,
        scenario: Dict[str, Any],
        base_url: str,
        profile: str,
        *,
        app: str,
    ) -> Dict[str, Any]:
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        identity, credential, reason = self._login_profile(profile, params)
        if identity is None or credential is None:
            return {"ok": False, "configured": False, "reason": reason, "session": None, "headers": {}}
        body_format = str(params.get("body_format") or ("json" if app == "juice-shop" else "form")).lower()
        session = self._new_session()
        headers: Dict[str, str] = {}
        if body_format == "json":
            identity_field = params.get("identity_field") or "email"
            credential_field = params.get("credential_field") or "password"
            payload = {identity_field: identity, credential_field: credential}
            payload.update(params.get("extra_fields") or {})
            response, error = self._request(
                scenario, base_url, "POST", path, session=session, json_body=payload,
                headers=headers, role=f"login:{profile}",
            )
        else:
            extra = dict(params.get("extra_fields") or {})
            if params.get("require_csrf"):
                csrf_page = str(params.get("csrf_page") or path)
                pre, pre_err = self._request(
                    scenario, base_url, "GET", csrf_page, session=session, role=f"login_csrf:{profile}",
                )
                if pre is None:
                    return {"ok": False, "configured": True, "reason": f"CSRF page request failed: {pre_err}", "session": session, "headers": headers}
                regex = params.get("csrf_regex") or "name=[\"']user_token[\"']\\s+value=[\"']([^\"']+)[\"']"
                match = re.search(regex, self._body_text(pre), re.IGNORECASE)
                if not match:
                    return {"ok": False, "configured": True, "reason": "CSRF token not found on login page", "session": session, "headers": headers}
                extra[str(params.get("csrf_field") or "user_token")] = match.group(1)
            payload = {str(params.get("identity_field") or "username"): identity, str(params.get("credential_field") or "password"): credential}
            payload.update(extra)
            response, error = self._request(
                scenario, base_url, "POST", path, session=session, data=payload,
                headers=headers, role=f"login:{profile}",
            )
        if response is None:
            return {"ok": False, "configured": True, "reason": f"login request failed: {error}", "session": session, "headers": headers, "response": None}
        token = self._juice_token_from_response(response)
        set_cookies = self._set_cookies(response)
        session_cookie_ok = any("phpsessid=" in c.lower() or "session" in c.lower().split("=", 1)[0] for c in set_cookies)
        success_statuses = params.get("success_statuses") or ([200] if body_format == "json" else [200, 302])
        if body_format == "json" or app == "juice-shop":
            accepted = response.status_code in success_statuses and token is not None
        else:
            accepted = response.status_code in success_statuses
            if params.get("require_session_cookie", False):
                accepted = accepted and session_cookie_ok
        if token:
            headers["Authorization"] = f"Bearer {token}"
        result = {
            "ok": bool(accepted),
            "configured": True,
            "reason": "accepted" if accepted else "rejected",
            "session": session,
            "headers": headers,
            "response": response,
            "status_code": response.status_code,
            "token_present": token is not None,
            "session_cookie_present": session_cookie_ok,
            "profile": profile,
        }
        return result

    def _oracle_sqli_login_bypass(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        identity_field = params.get("identity_field") or "email"
        credential_field = params.get("credential_field") or "password"
        control_body = {identity_field: params.get("control_identity", "corvus.invalid@example.test"), credential_field: params.get("control_credential", "corvus-control-pass")}
        test_body = {identity_field: params.get("injection_payload", "' OR 1=1--"), credential_field: params.get("credential_payload", "corvus-control-pass")}
        control, control_err = self._request(scenario, base_url, "POST", path, json_body=control_body, role="login_control")
        test, test_err = self._request(scenario, base_url, "POST", path, json_body=test_body, role="login_payload")
        if control is None or test is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"login request failed: {control_err or test_err}")
        control_token = self._juice_token_from_response(control)
        test_token = self._juice_token_from_response(test)
        details = {
            "control_status": control.status_code,
            "payload_status": test.status_code,
            "control_token_present": control_token is not None,
            "payload_token_present": test_token is not None,
        }
        if test_token is not None and control_token is None:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                "SQL injection login payload returned an authentication token while invalid control login failed", details,
            )
        if test_token is not None and control_token is not None:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "invalid control login unexpectedly succeeded; cannot attribute success to injection", details,
            )
        if control_token is None and test_token is None:
            if max(control.status_code, test.status_code) >= 500:
                return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "login endpoint returned a server error", details)
            return self._result(
                scenario, "REJECTED", "VERIFIED",
                "both control and injection login attempts were rejected without an authentication token", details,
            )
        return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "unexpected login outcome combination", details)

    def _oracle_login_attempt(self, scenario, base_url):
        app = scenario.get("application", "")
        params = scenario.get("oracle_params") or {}
        profile = str(params.get("credential_profile") or ("juice_admin_default" if app == "juice-shop" else "dvwa_admin_default"))
        attempt = self._perform_login(scenario, base_url, profile, app=app)
        details = {
            "credential_profile": profile,
            "configured": attempt.get("configured"),
            "status_code": (attempt.get("response").status_code if attempt.get("response") is not None else None),
            "token_present": attempt.get("token_present"),
            "session_cookie_present": attempt.get("session_cookie_present"),
            "reason_detail": attempt.get("reason"),
        }
        if not attempt.get("configured"):
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", attempt.get("reason", "lab credentials not configured"), details)
        response = attempt.get("response")
        if response is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", attempt.get("reason", "login request failed"), details)
        if response.status_code >= 500:
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "login endpoint returned a server error", details)
        if attempt.get("ok"):
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                f"login attempt accepted with profile {profile!r}", details,
            )
        return self._result(
            scenario, "REJECTED", "VERIFIED",
            f"login attempt rejected with profile {profile!r}", details,
        )

    # ---- authentication / access control ---------------------------------
    def _oracle_auth_required(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        response, error = self._request(scenario, base_url, "GET", scenario["target_endpoint"], role="anonymous")
        if response is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"HTTP request failed: {error}")
        body = self._body_text(response)
        lower = body.lower()
        protected_markers = [str(m).lower() for m in (params.get("protected_markers") or [])]
        login_markers = [str(m).lower() for m in (params.get("login_markers") or ["login"])]
        details = {"status_code": response.status_code, "location": response.headers.get("Location")}
        if response.status_code in (401, 403):
            return self._result(scenario, "REJECTED", "VERIFIED", f"anonymous request returned {response.status_code}", details)
        if 300 <= response.status_code < 400:
            details["redirected"] = True
            return self._result(scenario, "REJECTED", "VERIFIED", "anonymous request redirects instead of serving protected content", details)
        if response.status_code >= 500:
            return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", f"server error {response.status_code}", details)
        if response.status_code != 200:
            return self._result(scenario, "REJECTED", "VERIFIED", f"unexpected status {response.status_code} without protected markers", details)
        protected_hits = [m for m in protected_markers if m in lower]
        login_hits = [m for m in login_markers if m in lower]
        details.update({"protected_marker_hits": protected_hits, "login_marker_hits": login_hits})
        if params.get("require_nonempty_protected") and not protected_hits:
            return self._result(scenario, "REJECTED", "VERIFIED", "200 response contains no protected user data marker", details)
        if protected_hits:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                "anonymous request returned 200 with protected content marker(s): " + ", ".join(protected_hits), details,
            )
        if login_hits:
            return self._result(scenario, "REJECTED", "VERIFIED", "response is a login page, not protected content", details)
        return self._result(
            scenario, "REJECTED", "VERIFIED",
            "200 response lacks any protected content marker; anonymous access to protected data not shown", details,
        )

    def _oracle_access_control_pair(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        app = scenario.get("application", "")
        priv_profile = str(params.get("privileged_profile") or ("juice_admin_default" if app == "juice-shop" else "dvwa_admin_default"))
        low_profile = str(params.get("unprivileged_profile") or ("juice_customer_default" if app == "juice-shop" else "dvwa_low_default"))
        priv = self._perform_login(scenario, base_url, priv_profile, app=app)
        low = self._perform_login(scenario, base_url, low_profile, app=app)
        details: Dict[str, Any] = {
            "privileged_profile": priv_profile,
            "unprivileged_profile": low_profile,
            "privileged_configured": priv.get("configured"),
            "unprivileged_configured": low.get("configured"),
            "privileged_login_ok": priv.get("ok"),
            "unprivileged_login_ok": low.get("ok"),
        }
        if not priv.get("configured") or not low.get("configured"):
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "both lab identities must be configured from environment for paired access-control verification",
                details,
            )
        if not priv.get("ok") or not low.get("ok"):
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "one or both lab identities failed to authenticate; paired access-control verification cannot proceed",
                details,
            )
        path = scenario["target_endpoint"]
        priv_resp, priv_err = self._request(
            scenario, base_url, "GET", path, session=priv["session"], headers=priv["headers"], role="privileged"
        )
        low_resp, low_err = self._request(
            scenario, base_url, "GET", path, session=low["session"], headers=low["headers"], role="unprivileged"
        )
        if priv_resp is None or low_resp is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"paired access request failed: {priv_err or low_err}", details)
        priv_body = self._body_text(priv_resp)
        low_body = self._body_text(low_resp)
        markers = [str(m).lower() for m in (params.get("protected_markers") or [])]
        login_markers = [str(m).lower() for m in (params.get("login_markers") or ["login", "sign in"])]
        priv_lower = priv_body.lower()
        low_lower = low_body.lower()
        priv_markers_hit = any(m in priv_lower for m in markers) if markers else None
        low_markers_hit = any(m in low_lower for m in markers) if markers else None
        low_login_hit = any(m in low_lower for m in login_markers)
        details.update({
            "privileged_status": priv_resp.status_code,
            "unprivileged_status": low_resp.status_code,
            "privileged_body_sha256": _sha_text(priv_body),
            "unprivileged_body_sha256": _sha_text(low_body),
            "privileged_markers_hit": priv_markers_hit,
            "unprivileged_markers_hit": low_markers_hit,
            "unprivileged_login_marker": low_login_hit,
        })
        if priv_resp.status_code != 200:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                f"privileged identity could not access the resource (status {priv_resp.status_code}); test setup invalid",
                details,
            )
        if markers and not priv_markers_hit:
            return self._result(
                scenario, "INCONCLUSIVE", "INCONCLUSIVE",
                "privileged response lacked configured protected markers; resource assumption invalid",
                details,
            )
        low_allowed = (
            low_resp.status_code == 200
            and not low_login_hit
            and (low_markers_hit if markers else True)
        )
        # Record a direct paired-context summary (no credentials/tokens) as evidence.
        paired_context = {
            "scenario_id": scenario["scenario_id"],
            "privileged_profile": priv_profile,
            "unprivileged_profile": low_profile,
            "privileged_status": priv_resp.status_code,
            "unprivileged_status": low_resp.status_code,
            "privileged_markers_hit": priv_markers_hit,
            "unprivileged_markers_hit": low_markers_hit,
            "captured_at": _utcnow(),
        }
        rec = self.capture.capture_bytes(
            json.dumps(paired_context, sort_keys=True).encode("utf-8"),
            scenario_id=scenario["scenario_id"],
            evidence_type="paired_access_control_context",
            capture_method="oracle_paired_request",
            provenance="direct_capture",
            normalized_payload=paired_context,
        )
        if rec.get("evidence_id") not in self._current_refs:
            self._current_refs.append(rec["evidence_id"])
        if low_allowed:
            return self._result(
                scenario, "CONFIRMED", "VERIFIED",
                "unprivileged identity received the same 200 protected resource as privileged identity", details,
            )
        if low_resp.status_code in (401, 403, 302, 303, 307) or low_login_hit or (markers and not low_markers_hit):
            return self._result(
                scenario, "REJECTED", "VERIFIED",
                "unprivileged identity was denied protected content while privileged identity succeeded", details,
            )
        return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "unprivileged outcome was ambiguous", details)

    # ---- XSS oracle ------------------------------------------------------
    @staticmethod
    def _html_escaped_variants(payload: str) -> List[str]:
        return [
            html.escape(payload, quote=True),
            html.escape(payload, quote=False),
            payload.replace("<", "&lt;").replace(">", "&gt;"),
        ]

    @staticmethod
    def _in_non_executable_context(body: str, idx: int) -> Optional[str]:
        prefix = body[:idx].lower()
        # Unclosed HTML comment makes the payload inert.
        if prefix.rfind("<!--") > prefix.rfind("-->"):
            return "html_comment"
        for tag in ("textarea", "title", "noscript", "xmp", "plaintext"):
            last_open = prefix.rfind(f"<{tag}")
            last_close = prefix.rfind(f"</{tag}")
            if last_open > last_close:
                return tag
        return None

    @staticmethod
    def _has_active_markup(payload: str) -> bool:
        lower = payload.lower()
        return any(token in lower for token in ("<script", "</script", "onerror=", "onload=", "onfocus=", "onmouseover=", "<svg", "<img", "<iframe", "<body"))

    def _capture_browser_run(self, scenario, probe: Dict[str, Any]) -> None:
        if probe.get("status") in ("EXECUTED", "NOT_EXECUTED"):
            cap = self.capture.capture_browser_evidence(
                scenario_id=scenario["scenario_id"],
                dom_html=probe.get("dom_html"),
                console_log=probe.get("console_log") or [],
                screenshot_png=probe.get("screenshot_png"),
                network_log=probe.get("network_log") or [],
                capture_method="playwright_dom_probe",
            )
            for eid in cap.get("evidence_ids", []):
                if eid not in self._current_refs:
                    self._current_refs.append(eid)
        else:
            cap = self.capture.capture_browser_evidence(
                scenario_id=scenario["scenario_id"],
                dom_html=None,
                console_log=None,
                screenshot_png=None,
                network_log=None,
                capture_method="playwright_dom_probe",
                unavailable_reason=probe.get("reason") or "browser probe unavailable",
            )

    def _browser_probe(self, scenario: Dict[str, Any], url: str) -> Dict[str, Any]:
        if self._browser_probe_impl is not None:
            return self._browser_probe_impl(url, float(scenario.get("timeout") or 20))
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            return {"status": "UNAVAILABLE", "reason": f"playwright import failed: {type(exc).__name__}"}
        dialogs: List[str] = []
        console: List[str] = []
        network: List[Dict[str, Any]] = []
        timeout_ms = int(float(scenario.get("timeout") or 20) * 1000)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
                try:
                    page = browser.new_page()
                    page.on("dialog", lambda d: (dialogs.append(str(d.message)), d.dismiss()))
                    page.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
                    page.on("request", lambda r: network.append({"method": r.method, "url": r.url, "resource_type": r.resource_type}))
                    page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                    page.wait_for_timeout(700)
                    dom_html = page.content()
                    try:
                        screenshot = page.screenshot(full_page=True, type="png")
                    except Exception:
                        screenshot = None
                finally:
                    browser.close()
        except Exception as exc:
            message = str(exc)
            if "Executable doesn't exist" in message or "playwright install" in message.lower() or "browserType.launch" in message:
                return {"status": "UNAVAILABLE", "reason": f"browser executable unavailable: {type(exc).__name__}"}
            return {"status": "ERROR", "reason": f"browser probe failed: {type(exc).__name__}: {message[:200]}"}
        return {
            "status": "EXECUTED" if dialogs else "NOT_EXECUTED",
            "dialog_messages": dialogs,
            "dom_html": dom_html,
            "console_log": console[:500],
            "network_log": network[:500],
            "screenshot_png": screenshot,
            "reason": "dialog fired" if dialogs else "no dialog fired",
        }

    def _oracle_xss_reflection(self, scenario, base_url):
        params = scenario.get("oracle_params") or {}
        path = scenario["target_endpoint"]
        payload = str(params.get("payload") or "")
        control = str(params.get("control") or "corvus-control")
        if not payload:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", "scenario missing XSS payload")
        control_resp, control_err = self._send_input(scenario, base_url, path, control, role="xss_control")
        test_resp, test_err = self._send_input(scenario, base_url, path, payload, role="xss_payload")
        if test_resp is None:
            return self._result(scenario, "INCONCLUSIVE", "ORACLE_ERROR", f"XSS payload request failed: {test_err}")
        body = self._body_text(test_resp)
        content_type = (test_resp.headers.get("Content-Type") or "").lower()
        html_required = bool(params.get("html_required", True))
        lower = body.lower()
        exact_idx = body.find(payload)
        exact_present = exact_idx >= 0
        encoded_present = any(v in body for v in self._html_escaped_variants(payload) if v != payload)
        non_exec_ctx = self._in_non_executable_context(body, exact_idx) if exact_present else None
        raw_executable = exact_present and self._has_active_markup(payload) and non_exec_ctx is None
        details: Dict[str, Any] = {
            "status_code": test_resp.status_code,
            "content_type": content_type,
            "payload_reflected_raw": exact_present,
            "payload_reflected_encoded": bool(encoded_present) and not exact_present,
            "non_executable_context": non_exec_ctx,
            "raw_executable_context": raw_executable,
            "control_error": control_err,
            "browser": None,
        }
        if control_resp is not None:
            details["control_status"] = control_resp.status_code
        if "json" in content_type and html_required:
            if exact_present or encoded_present:
                return self._result(
                    scenario, "REJECTED", "VERIFIED",
                    "payload appears in a JSON/API response, not an executable HTML document context", details,
                )
            return self._result(
                scenario, "REJECTED", "VERIFIED",
                "JSON/API response does not reflect payload in executable HTML context", details,
            )
        if not exact_present and not encoded_present:
            if test_resp.status_code >= 500:
                return self._result(scenario, "INCONCLUSIVE", "INCONCLUSIVE", "target returned server error during XSS probe", details)
            return self._result(
                scenario, "REJECTED", "VERIFIED",
                "payload was not reflected in the response body; execution not indicated", details,
            )
        if exact_present and not raw_executable:
            if non_exec_ctx is not None:
                return self._result(
                    scenario, "REJECTED", "VERIFIED",
                    f"payload is reflected inside non-executable HTML context ({non_exec_ctx})", details,
                )
            return self._result(
                scenario, "LIKELY", "INCONCLUSIVE",
                "payload is reflected raw but active executable markup was not established", details,
            )
        if encoded_present and not exact_present:
            return self._result(
                scenario, "REJECTED", "VERIFIED",
                "payload is HTML-escaped/encoded in the response; script is not executable", details,
            )
        # Raw executable reflection: browser verification is required when configured.
        if params.get("use_browser") and scenario.get("http_method", "GET").upper() == "GET":
            test_url = self._url(base_url, path)
            query_param = params.get("query_param") or scenario.get("parameter")
            if query_param:
                test_url += "?" + urlencode({str(query_param): payload})
            self.allowlist.check_url(test_url)
            probe = self._browser_probe(scenario, test_url)
            self._capture_browser_run(scenario, probe)
            details["browser"] = {k: v for k, v in probe.items() if k not in ("dom_html", "screenshot_png", "network_log")}
            if probe.get("status") == "EXECUTED":
                return self._result(
                    scenario, "CONFIRMED", "VERIFIED",
                    "payload reflected unescaped and executed in browser (dialog observed)", details,
                )
            if probe.get("status") == "NOT_EXECUTED":
                return self._result(
                    scenario, "REJECTED", "VERIFIED",
                    "payload was reflected raw but no browser execution occurred under the tested page context", details,
                )
            # Browser unavailable/error: keep only a non-binary indication.
            return self._result(
                scenario, "LIKELY", "INCONCLUSIVE",
                "payload is reflected raw in executable HTML, but browser execution could not be verified", details,
            )
        return self._result(
            scenario, "CONFIRMED", "VERIFIED",
            "payload is reflected unescaped in executable HTML context (static HTML verification; browser stage disabled by scenario)", details,
        )
