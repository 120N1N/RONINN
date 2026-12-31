"""Category-specific evidence completeness assessment.

Completeness answers *which raw evidence items were captured for this
vulnerability category*, not whether the claim is true.  Validity/ground truth
is handled by separate modules (``finding_validation`` for the deterministic
validator, ``evidence_review`` for independent human review).  A complete
evidence set can still refute a finding; an incomplete set must never be
reported as confirmed.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from backend.core.finding_validation import normalize_category

COMPLETENESS_SCHEMA_VERSION = 1

# Requirement registry.  Each item is (evidence_item, description).  The same
# raw item can be required by several categories, but categories differ in
# their required sets (e.g. directory discovery needs a soft-404 baseline while
# security-header claims only need the raw response headers).
EVIDENCE_REQUIREMENTS: Dict[str, Dict[str, Any]] = {
    "directory_discovery": {
        "label": "Directory / sensitive-file discovery",
        "required": [
            ("raw_request", "Raw HTTP request sent for the discovered path"),
            ("raw_response_headers", "Raw response headers for the discovered path"),
            ("raw_response_body", "Raw response body for the discovered path"),
            ("soft_404_baseline", "Negative-control / soft-404 baseline response"),
        ],
    },
    "sql_injection": {
        "label": "SQL injection",
        "required": [
            ("raw_request", "Raw request containing the injected parameter/payload"),
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body / error or boolean differential evidence"),
            ("differential_proof", "Paired true/false test or DBMS error differential"),
        ],
    },
    "xss": {
        "label": "Cross-site scripting",
        "required": [
            ("raw_request", "Raw request containing the XSS payload"),
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body / rendered HTML"),
            ("payload", "Exact payload used"),
            ("reflection_context", "Reflection or DOM execution context"),
        ],
    },
    "security_headers": {
        "label": "Security headers / clickjacking / HSTS",
        "required": [
            ("raw_response_headers", "Raw response headers sufficient to inspect the claimed header"),
        ],
    },
    "cookie": {
        "label": "Cookie attributes",
        "required": [
            ("raw_response_headers", "Raw response headers containing Set-Cookie"),
            ("raw_set_cookie_header", "Set-Cookie header from a response that establishes the cookie"),
        ],
    },
    "tech_disclosure": {
        "label": "Technology / version disclosure",
        "required": [
            ("raw_response_headers", "Raw response headers containing Server/X-Powered-By or equivalent banner"),
        ],
    },
    "info_disclosure": {
        "label": "Information disclosure / sensitive file",
        "required": [
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body containing the disclosed information"),
            ("soft_404_baseline", "Soft-404 / negative-control baseline"),
        ],
    },
    "admin_exposure": {
        "label": "Exposed administrative interface",
        "required": [
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body showing the admin/login content"),
            ("soft_404_baseline", "Soft-404 / negative-control baseline"),
        ],
    },
    "sri": {
        "label": "Subresource integrity",
        "required": [
            ("raw_response_body", "Raw HTML containing the external script tags"),
        ],
    },
    "cors": {
        "label": "CORS misconfiguration",
        "required": [
            ("raw_request", "Raw request with Origin header"),
            ("raw_response_headers", "Raw response headers including Access-Control-* headers"),
        ],
    },
    "xxe": {
        "label": "XML external entity",
        "required": [
            ("raw_request", "Raw XML request containing the external-entity payload"),
            ("raw_response_body", "Raw response body showing entity resolution or OOB callback evidence"),
            ("differential_proof", "Baseline comparison / callback proof"),
        ],
    },
    "idor": {
        "label": "IDOR / broken object-level authorization",
        "required": [
            ("raw_request", "Raw request for the object being accessed"),
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body returned to the tested identity"),
            ("paired_access_control_test", "Paired owner/non-owner or authorized/unauthorized comparison"),
        ],
    },
    "rate_limit": {
        "label": "Rate limiting / brute-force protection",
        "required": [
            ("raw_request", "Raw request(s) sent to the rate-limited endpoint"),
            ("raw_response_headers", "Raw response headers (status / Retry-After / throttling)"),
            ("differential_proof", "Repeated-request series or baseline comparison"),
        ],
    },
    "open_redirect": {
        "label": "Open redirect",
        "required": [
            ("raw_request", "Raw request containing the redirect parameter"),
            ("raw_response_headers", "Raw response headers showing Location"),
            ("raw_response_body", "Raw response body / redirect landing page"),
        ],
    },
    "ssti": {
        "label": "Server-side template injection",
        "required": [
            ("raw_request", "Raw request containing the template payload"),
            ("raw_response_body", "Raw response body showing evaluated result"),
            ("differential_proof", "Baseline comparison of evaluated vs literal input"),
        ],
    },
    "generic": {
        "label": "Generic / uncategorised finding",
        "required": [
            ("raw_request", "Raw request"),
            ("raw_response_headers", "Raw response headers"),
            ("raw_response_body", "Raw response body"),
            ("soft_404_baseline", "Soft-404 / negative-control baseline"),
        ],
    },
}

# Aliases for finding types that normalize_category collapses to a broader
# validation category.  Example: ``missing_hsts_header`` -> security_headers
# (its category requirement is identical, so no separate entry is needed).
RECORD_TYPE_TO_ITEM = {
    "http_request": "raw_request",
    "raw_request": "raw_request",
    "http_response_headers": "raw_response_headers",
    "raw_response_headers": "raw_response_headers",
    "set_cookie_header": "raw_set_cookie_header",
    "raw_set_cookie_header": "raw_set_cookie_header",
    "http_response_body": "raw_response_body",
    "raw_response_body": "raw_response_body",
    "soft_404_baseline": "soft_404_baseline",
    "baseline": "soft_404_baseline",
    "differential_proof": "differential_proof",
    "reflection_context": "reflection_context",
    "payload": "payload",
    "paired_access_control_test": "paired_access_control_test",
}


def requirements_for(category: str) -> List[Dict[str, str]]:
    cat = category if category in EVIDENCE_REQUIREMENTS else "generic"
    return [{"item": item, "description": desc} for item, desc in EVIDENCE_REQUIREMENTS[cat]["required"]]


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _present_from_finding(finding: Dict[str, Any]) -> Dict[str, bool]:
    """Observe only fields already present on the finding; never infer proof."""
    f = finding or {}
    headers_text = " ".join(
        str(f.get(k) or "") for k in ("raw_response_headers", "response_headers", "raw_headers", "http_response_headers")
    )
    body = next((f.get(k) for k in ("raw_response_body", "response_body", "raw_response", "raw_html", "body", "response") if _nonempty(f.get(k))), None)
    request = next((f.get(k) for k in ("raw_request", "request_raw", "request") if _nonempty(f.get(k))), None)
    set_cookie = f.get("set_cookie") or f.get("raw_set_cookie_header")
    if not set_cookie and headers_text:
        for line in headers_text.replace("\r\n", "\n").split("\n"):
            if line.strip().lower().startswith("set-cookie:"):
                set_cookie = line.split(":", 1)[1].strip()
                break
    baseline = next((f.get(k) for k in ("soft_404_baseline", "baseline", "control_baseline") if _nonempty(f.get(k))), None)
    payload = f.get("payload") or f.get("poc")
    differential = next(
        (f.get(k) for k in ("differential", "sqli_evidence", "differential_proof", "rate_limit_test", "xxe_proof") if _nonempty(f.get(k))),
        None,
    )
    # dom_validation with state=none/score=0 proves no reflection; it must not
    # count as captured reflection context.
    reflection = next(
        (f.get(k) for k in ("reflection_context", "xss_evidence") if _nonempty(f.get(k))),
        None,
    )
    paired = next(
        (f.get(k) for k in ("access_control_test", "idor_proof", "authorization_test", "paired_access_control_test") if _nonempty(f.get(k))),
        None,
    )
    return {
        "raw_request": _nonempty(request),
        "raw_response_headers": _nonempty(headers_text.strip()),
        "raw_response_body": _nonempty(body),
        "raw_set_cookie_header": _nonempty(set_cookie),
        "soft_404_baseline": _nonempty(baseline),
        "differential_proof": _nonempty(differential),
        "payload": _nonempty(payload),
        "reflection_context": _nonempty(reflection),
        "paired_access_control_test": _nonempty(paired),
    }


def _present_from_records(records: Iterable[Any]) -> Dict[str, bool]:
    present: Dict[str, bool] = {}
    for rec in records or []:
        if isinstance(rec, dict):
            etype = rec.get("evidence_type") or rec.get("type")
            status = rec.get("status")
        else:
            etype = getattr(rec, "evidence_type", None)
            status = getattr(rec, "status", None)
        item = RECORD_TYPE_TO_ITEM.get(str(etype or ""))
        if item and status in ("COMPLETE", "PARTIAL", None):
            present[item] = True
    return present


def assess_completeness(
    finding: Dict[str, Any],
    *,
    evidence_records: Optional[Iterable[Any]] = None,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """Assess completeness for one finding against its category registry.

    ``evidence_records`` may be ORM objects or dicts returned by the API.  Only
    records with status COMPLETE/PARTIAL count as present.  This function does
    not import or call the validation engine's validators and never promotes a
    finding to confirmed/rejected.
    """
    f = finding or {}
    cat = category or normalize_category(f)
    reg_cat = cat if cat in EVIDENCE_REQUIREMENTS else "generic"
    required = requirements_for(reg_cat)
    present_map = _present_from_finding(f)
    for key, value in _present_from_records(evidence_records or []).items():
        present_map[key] = present_map.get(key, False) or value

    present: List[str] = []
    missing: List[str] = []
    rows: List[Dict[str, Any]] = []
    for req in required:
        item = req["item"]
        ok = bool(present_map.get(item))
        (present if ok else missing).append(item)
        rows.append({**req, "present": ok, "status": "CAPTURED" if ok else "NOT_CAPTURED_BY_SOURCE"})

    total = len(required) or 1
    score = round(len(present) / total, 4)
    if not missing:
        status = "COMPLETE"
    elif present:
        status = "PARTIAL"
    else:
        status = "NOT_CAPTURED_BY_SOURCE"

    return {
        "schema": "evidence-completeness/1.0",
        "finding_id": f.get("id") or f.get("finding_id"),
        "category": cat,
        "registry_category": reg_cat,
        "label": EVIDENCE_REQUIREMENTS[reg_cat]["label"],
        "status": status,
        "complete": status == "COMPLETE",
        "score": score,
        "present": present,
        "missing": missing,
        "required": rows,
        "notes": [
            "Completeness is not validity: this result only reports captured evidence items.",
            "Missing items are marked NOT_CAPTURED_BY_SOURCE, never fabricated.",
        ],
    }
