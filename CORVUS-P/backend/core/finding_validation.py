"""Evidence-based finding validation engine for CORVUS.

This module is intentionally deterministic and performs **no network I/O**.
It only inspects fields that are already present on a finding (for example
``response_headers``, ``set_cookie``, ``raw_response``, ``baseline``,
``dom_validation`` or structured test proofs).  It never invents a request,
response, header, body, baseline, or pieces of evidence.

Validation status is deliberately separate from severity:

* ``CONFIRMED``  - raw/reproducible evidence directly satisfies the claim.
* ``LIKELY``     - strong partial evidence, but one piece (e.g. DOM execution
                   or a baseline) is still missing.
* ``INCONCLUSIVE`` - evidence is missing/insufficient; this is the default for
                   any claim that only rests on a tool assertion or prose.
* ``REJECTED``   - existing evidence contradicts the claim (header/flag is
                   present, payload is escaped, response matches a soft-404
                   baseline, access was denied, etc.).

Random Forest output is reported only as advisory metadata and never changes
``validation_status``.
"""
from __future__ import annotations

import copy
import hashlib
import html
import json
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit

from backend.utils.redaction import redact_evidence_fields

VALIDATION_STATUSES = ("CONFIRMED", "LIKELY", "INCONCLUSIVE", "REJECTED")
CONFIRMED = "CONFIRMED"
LIKELY = "LIKELY"
INCONCLUSIVE = "INCONCLUSIVE"
REJECTED = "REJECTED"

_HEADER_CLAIMS = (
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "X-XSS-Protection",
)
_DEFAULT_SECURITY_HEADERS = (
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
)
_SENSITIVE_BODY_SIGNATURES = (
    "db_password", "app_key", "aws_access_key", "secret_key", "database_url",
    "password=", "root:x:0:0", "ref:", "[core]", "php version", "phpinfo()",
    "index of /", "directory listing for", "<title>index of",
)
_RF_DOMAIN_NOTE = (
    "Random Forest dilatih pada DiverseVul (kode sumber statis C/C++); "
    "bukan ground truth untuk temuan HTTP."
)


# ---------------------------------------------------------------------------
# Basic helpers (no network)
# ---------------------------------------------------------------------------

def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return " ".join(str(v) for v in value)
    if isinstance(value, dict):
        try:
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        except Exception:
            return str(value)
    return str(value)


def _first(finding: Dict[str, Any], keys: Iterable[str], default: Any = None) -> Any:
    for key in keys:
        value = finding.get(key)
        if value not in (None, ""):
            return value
    return default


def _norm_endpoint(endpoint: str, keep_query: bool = True) -> str:
    raw = str(endpoint or "").strip()
    if not raw:
        return ""
    try:
        parts = urlsplit(raw if "://" in raw else "//" + raw)
        path = parts.path.rstrip("/").lower() or "/"
        query = parts.query if keep_query else ""
        return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, query, ""))
    except Exception:
        return raw.rstrip("/").lower()


def _host_of(endpoint: str) -> str:
    try:
        parts = urlsplit(str(endpoint or ""))
        return (parts.hostname or "").lower()
    except Exception:
        return ""


def _to_int(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def _to_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Category normalisation
# ---------------------------------------------------------------------------

def normalize_category(finding: Dict[str, Any]) -> str:
    """Map a finding (any scanner dialect) to a validation category."""
    text = " ".join(
        _text(finding.get(key)).lower().replace("_", " ").replace("-", " ")
        for key in ("type", "name", "finding_name", "subtype", "category")
    )
    source = _text(finding.get("source")).lower()

    if "xxe" in text or "external entity" in text or "xml external" in text:
        return "xxe"
    if ("sql_injection" in text or "sql injection" in text or "sqli" in text
            or ("sql" in text and ("injection" in text or "injectable" in text))):
        return "sql_injection"
    if ("xss" in text or "cross-site scripting" in text or "cross site scripting" in text
            or "reflected input" in text or "reflected parameter" in text):
        return "xss"
    if ("idor" in text or "bola" in text or "predictable" in text
            or "broken access" in text or "access control" in text
            or "sequential resource" in text or "insecure direct object" in text):
        return "idor"
    if "subresource integrity" in text or re.search(r"\bsri\b", text):
        return "sri"
    if "cookie" in text:
        return "cookie"
    if ("rate limit" in text or "unrestricted request" in text
            or "throttl" in text or "brute force" in text or "bruteforce" in text):
        return "rate_limit"
    if "cors" in text or "access-control-allow-origin" in text:
        return "cors"
    if ("directory discovery" in text or "exposed directory" in text
            or "directory listing" in text or "directory file" in text
            or source == "ffuf" or "ffuf" in text):
        return "directory_discovery"
    if ("admin panel" in text or "admin interface" in text
            or "exposed admin" in text or "administrative interface" in text):
        return "admin_exposure"
    if ("missing hsts" in text or "strict-transport-security" in text
            or "clickjacking" in text or "x-frame-options" in text
            or "security header" in text or "missing header" in text):
        return "security_headers"
    if ("technology version" in text or "version disclosure" in text
            or "server banner" in text or "banner disclosure" in text):
        return "tech_disclosure"
    if ("information disclosure" in text or "sensitive file" in text
            or "source map" in text or "exposed git" in text or "phpinfo" in text):
        return "info_disclosure"
    if "open redirect" in text:
        return "open_redirect"
    if "vulnerable javascript library" in text or "vulnerable component" in text:
        return "vulnerable_component"
    if "ssti" in text or "template injection" in text:
        return "ssti"
    if "stack trace" in text or "verbose_error" in text:
        return "verbose_error"
    return "generic"


# ---------------------------------------------------------------------------
# Evidence extraction
# ---------------------------------------------------------------------------

def _parse_header_lines(raw: str) -> Dict[str, str]:
    headers: Dict[str, str] = {}
    if not isinstance(raw, str) or not raw.strip():
        return headers
    for line in raw.replace("\r\n", "\n").split("\n"):
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if not key or " " in key:
            continue
        if key.lower() in headers:
            headers[key.lower()] = headers[key.lower()] + ", " + value.strip()
        else:
            headers[key.lower()] = value.strip()
    return headers


def _collect_headers(finding: Dict[str, Any]) -> Dict[str, str]:
    headers: Dict[str, str] = {}
    for key in ("response_headers", "http_response_headers", "raw_headers", "raw_response_headers"):
        value = finding.get(key)
        if isinstance(value, dict):
            for k, v in value.items():
                headers[str(k).strip().lower()] = _text(v)
        elif isinstance(value, str) and value.strip():
            if value.strip().startswith("{"):
                try:
                    parsed = json.loads(value)
                    if isinstance(parsed, dict):
                        for k, v in parsed.items():
                            headers[str(k).strip().lower()] = _text(v)
                        continue
                except (ValueError, TypeError):
                    pass
            headers.update(_parse_header_lines(value))

    raw = finding.get("raw")
    if isinstance(raw, dict):
        for key in ("headers", "response_headers"):
            nested = raw.get(key)
            if isinstance(nested, dict):
                for k, v in nested.items():
                    headers.setdefault(str(k).strip().lower(), _text(v))
    return headers


def _collect_set_cookie(finding: Dict[str, Any], headers: Dict[str, str]) -> str:
    parts: List[str] = []
    for key in ("set_cookie", "set_cookie_header", "raw_set_cookie"):
        value = finding.get(key)
        if isinstance(value, (list, tuple)):
            parts.extend(_text(v) for v in value if v)
        elif value:
            parts.append(_text(value))
    if headers.get("set-cookie"):
        parts.append(headers["set-cookie"])
    for key in ("raw_headers", "raw_response_headers"):
        raw = finding.get(key)
        if isinstance(raw, str):
            for line in raw.replace("\r\n", "\n").split("\n"):
                if line.lower().startswith("set-cookie:"):
                    parts.append(line.split(":", 1)[1].strip())
    # Deduplicate while preserving original order/content.
    unique: List[str] = []
    for part in parts:
        part = part.strip()
        if part and part not in unique:
            unique.append(part)
    return "\n".join(unique)


def _raw_body(finding: Dict[str, Any]) -> Optional[str]:
    for key in ("raw_response_body", "response_body", "raw_response", "raw_html",
                "body_excerpt", "response_excerpt", "response_snippet"):
        value = finding.get(key)
        if isinstance(value, str) and value.strip():
            return value
    raw = finding.get("raw")
    if isinstance(raw, dict):
        for key in ("response", "body", "response_body", "raw_response"):
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value
    return None


def _raw_request(finding: Dict[str, Any]) -> Optional[str]:
    for key in ("raw_request", "request_raw", "request"):
        value = finding.get(key)
        if isinstance(value, str) and value.strip():
            return value
        if isinstance(value, dict) and value:
            return _text(value)
    raw = finding.get("raw")
    if isinstance(raw, dict) and raw.get("request"):
        return _text(raw.get("request"))
    return None


def _raw_tool_output(finding: Dict[str, Any]) -> Optional[str]:
    raw = finding.get("raw")
    if isinstance(raw, str) and raw.strip():
        return raw
    if isinstance(raw, dict):
        for key in ("raw_output", "output", "stdout", "console", "response"):
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value
    for key in ("tool_output", "scanner_output", "sqlmap_output"):
        value = finding.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _observation(finding: Dict[str, Any]) -> Dict[str, Any]:
    """Extract only factual status/length/redirect values already present."""
    raw = finding.get("raw") if isinstance(finding.get("raw"), dict) else {}
    evidence_text = " ".join(
        _text(finding.get(k)) for k in ("evidence", "description", "reason", "summary")
    )

    status = _to_int(_first(finding, ("http_status", "status_code", "response_status", "status")))
    if status is None:
        status = _to_int(raw.get("status") or raw.get("status_code"))
    if status is None:
        match = re.search(r"\bHTTP\s+(\d{3})\b", evidence_text, re.IGNORECASE)
        if match:
            status = int(match.group(1))

    length = _to_int(_first(finding, ("length", "content_length", "response_length", "body_length")))
    if length is None:
        length = _to_int(raw.get("length") or raw.get("content_length"))
    if length is None:
        match = re.search(r"\blength\s+(\d+)\b", evidence_text, re.IGNORECASE)
        if match:
            length = int(match.group(1))

    redirect = _first(finding, ("redirect", "redirect_location", "redirect_to", "location"))
    if not redirect:
        redirect = raw.get("redirectlocation") or raw.get("redirect_location") or raw.get("redirect")
    if not redirect:
        match = re.search(r"\bredirect\s+(https?://[^\s;]+|/[^\s;]*)", evidence_text, re.IGNORECASE)
        if match:
            redirect = match.group(1)

    return {
        "status": status,
        "length": length,
        "redirect": _text(redirect) if redirect else None,
    }


def _baseline(finding: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    raw = _first(finding, ("baseline", "soft_404_baseline", "baseline_404", "not_found_baseline"))
    base: Dict[str, Any] = {}
    if isinstance(raw, dict):
        base = {
            "status": _to_int(_first(raw, ("status", "status_code", "http_status", "code"))),
            "length": _to_int(_first(raw, ("length", "content_length", "body_length", "size"))),
            "body_hash": _first(raw, ("body_hash", "hash", "content_hash", "sha256", "md5")),
            "redirect": _first(raw, ("redirect", "redirect_location", "location")),
        }
    # Flat baseline_* keys (useful for archived triage rows).
    flat_status = _to_int(_first(finding, ("baseline_status", "baseline_status_code", "soft_404_status")))
    flat_length = _to_int(_first(finding, ("baseline_length", "baseline_content_length", "soft_404_length")))
    flat_hash = _first(finding, ("baseline_hash", "baseline_body_hash", "soft_404_hash"))
    flat_redirect = _first(finding, ("baseline_redirect", "soft_404_redirect"))
    if base.get("status") is None and flat_status is not None:
        base["status"] = flat_status
    if base.get("length") is None and flat_length is not None:
        base["length"] = flat_length
    if not base.get("body_hash") and flat_hash:
        base["body_hash"] = flat_hash
    if not base.get("redirect") and flat_redirect:
        base["redirect"] = flat_redirect
    base = {k: v for k, v in base.items() if v not in (None, "")}
    return base or None


def _body_hash(body: Optional[str]) -> Optional[str]:
    if not body:
        return None
    return hashlib.sha256(body.encode("utf-8", errors="ignore")).hexdigest()


def _matches_baseline(obs: Dict[str, Any], baseline: Optional[Dict[str, Any]]) -> bool:
    if not baseline or obs.get("status") is None or baseline.get("status") is None:
        return False
    if int(obs["status"]) != int(baseline["status"]):
        return False
    if baseline.get("redirect") and obs.get("redirect"):
        return str(baseline["redirect"]).rstrip("/") == str(obs["redirect"]).rstrip("/")
    if baseline.get("length") is not None and obs.get("length") is not None:
        return int(obs["length"]) == int(baseline["length"])
    if baseline.get("body_hash") and obs.get("body_hash"):
        return str(baseline["body_hash"]).lower() == str(obs["body_hash"]).lower()
    return False


def collect_evidence(finding: Dict[str, Any]) -> Dict[str, Any]:
    """Return factual evidence flags and a list of missing raw evidence items."""
    obs = _observation(finding)
    headers = _collect_headers(finding)
    set_cookie = _collect_set_cookie(finding, headers)
    body = _raw_body(finding)
    if not obs.get("body_hash") and body:
        obs["body_hash"] = _body_hash(body)
    if not obs.get("body_hash"):
        obs["body_hash"] = _first(finding, ("body_hash", "response_hash", "content_hash"))
    baseline = _baseline(finding)
    request = _raw_request(finding)
    tool_output = _raw_tool_output(finding)
    dom = _first(finding, ("dom_validation", "dom_validation_result"))
    proof = _first(finding, ("access_control_test", "idor_proof", "authorization_test",
                             "xxe_proof", "xml_test", "rate_limit_test", "throttling_test",
                             "differential", "sqli_evidence", "ssti_proof", "refuted"))

    missing: List[str] = []
    if not request:
        missing.append("raw_request")
    if not body:
        missing.append("raw_response_body")
    if not headers:
        missing.append("raw_response_headers")
    if not baseline:
        missing.append("soft_404_baseline")

    return {
        "category": normalize_category(finding),
        "status": obs.get("status"),
        "length": obs.get("length"),
        "redirect": obs.get("redirect"),
        "body_hash": obs.get("body_hash"),
        "headers": headers,
        "set_cookie": set_cookie,
        "body": body,
        "baseline": baseline,
        "raw_request": request,
        "raw_tool_output": tool_output,
        "dom": dom if isinstance(dom, dict) else None,
        "proof": proof if isinstance(proof, dict) else None,
        "missing": missing,
    }


# ---------------------------------------------------------------------------
# Validators per category
# ---------------------------------------------------------------------------

def _result(status: str, confidence: float, reason: str, rules: List[str],
            missing: List[str], observed: Dict[str, Any]) -> Tuple[str, float, str, List[str], List[str], Dict[str, Any]]:
    return status, round(max(0.0, min(1.0, confidence)), 2), reason, rules, missing, observed


def _base_observed(ev: Dict[str, Any]) -> Dict[str, Any]:
    observed = {
        "http_status": ev.get("status"),
        "content_length": ev.get("length"),
        "redirect": ev.get("redirect"),
        "raw_request_present": bool(ev.get("raw_request")),
        "raw_response_body_present": bool(ev.get("body")),
        "raw_response_headers_present": bool(ev.get("headers")),
        "set_cookie_present": bool(ev.get("set_cookie")),
        "soft_404_baseline_present": bool(ev.get("baseline")),
    }
    if ev.get("dom"):
        observed["dom_state"] = ev["dom"].get("state")
        observed["dom_score"] = ev["dom"].get("score")
    return observed


def _validate_directory(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    obs = ev
    status = obs.get("status")
    endpoint = _text(_first(finding, ("endpoint", "location", "url")))
    missing = list(obs["missing"])
    observed = _base_observed(ev)

    if obs.get("baseline") and _matches_baseline(obs, obs["baseline"]):
        return _result(
            REJECTED, 0.92,
            "Respons cocok dengan baseline soft-404 (status/length/hash/redirect sama); bukan bukti eksposur.",
            ["soft_404_baseline_match"], [], observed,
        )
    if status in (401, 403):
        return _result(
            INCONCLUSIVE, 0.25,
            f"HTTP {status}: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik.",
            ["directory_auth_or_forbidden"], [m for m in missing if m in ("soft_404_baseline", "raw_response_body", "raw_response_headers")], observed,
        )
    if status in (301, 302, 303, 307, 308):
        redirect = obs.get("redirect") or ""
        redirect_path = ""
        try:
            redirect_path = urlsplit(redirect).path.rstrip("/").lower()
        except Exception:
            redirect_path = ""
        endpoint_path = ""
        try:
            endpoint_path = urlsplit(str(endpoint)).path.rstrip("/").lower()
        except Exception:
            endpoint_path = ""
        normal_slash = bool(redirect) and (
            redirect.rstrip("/").lower() == str(endpoint).rstrip("/").lower()
            or (bool(redirect_path) and redirect_path == endpoint_path)
        )
        if normal_slash:
            reason = "Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos."
            rules = ["redirect_trailing_slash"]
        else:
            reason = f"HTTP {status} mengalihkan ke '{redirect or 'tujuan tidak tersimpan'}'; redirect bukan bukti eksposur dan tujuan belum diverifikasi."
            rules = ["redirect_not_exposure_proof"]
        return _result(
            INCONCLUSIVE, 0.35 if normal_slash else 0.30, reason, rules,
            [m for m in missing if m in ("soft_404_baseline", "raw_response_body", "raw_response_headers")], observed,
        )
    if status in (200, 204):
        body = obs.get("body")
        if body:
            lower = body.lower()
            signature = next((sig for sig in _SENSITIVE_BODY_SIGNATURES if sig in lower), None)
            path_lower = str(endpoint).lower()
            if ".env" in path_lower:
                env_hits = [s for s in ("db_password", "app_key", "aws_access_key", "secret_key", "database_url", "app_env", "app_debug") if s in lower]
                signature = env_hits[0] if env_hits else signature
            if signature:
                if obs.get("baseline"):
                    return _result(
                        LIKELY, 0.86,
                        f"Body mentah HTTP {status} memuat signature eksposur '{signature}' dan berbeda dari baseline soft-404; verifikasi manual isi penuh tetap disarankan.",
                        ["raw_body_signature", "baseline_differs"], [m for m in missing if m == "raw_response_headers"], observed,
                    )
                return _result(
                    LIKELY, 0.80,
                    f"Body mentah HTTP {status} memuat signature eksposur '{signature}', tetapi baseline soft-404 belum tersedia.",
                    ["raw_body_signature"], [m for m in missing if m in ("soft_404_baseline", "raw_response_headers")], observed,
                )
            return _result(
                INCONCLUSIVE, 0.42,
                f"HTTP {status} dengan body mentah, tetapi tidak ada signature eksposur; baseline soft-404 belum tersedia." if not obs.get("baseline") else f"HTTP {status} dengan body mentah tanpa signature eksposur; tidak cocok dengan baseline.",
                ["body_without_exposure_signature"], [m for m in missing if m in ("soft_404_baseline", "raw_response_headers")], observed,
            )
        return _result(
            INCONCLUSIVE, 0.32,
            f"HTTP {status} tanpa body mentah; tidak dapat dibedakan dari soft-404 atau halaman generik.",
            ["http_200_without_body"], [m for m in missing if m in ("soft_404_baseline", "raw_response_body", "raw_response_headers")], observed,
        )
    if status is None:
        return _result(INCONCLUSIVE, 0.15, "Tidak ada status HTTP atau bukti respons yang tersimpan.", ["no_http_observation"], missing, observed)
    return _result(
        INCONCLUSIVE, 0.20, f"HTTP {status} bukan bukti eksposur; bukti mentah tidak lengkap.",
        ["status_not_proof"], missing, observed,
    )


def _validate_sql_injection(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    missing = list(ev["missing"])
    observed = _base_observed(ev)
    raw_output = ev.get("raw_tool_output")
    proof = ev.get("proof") or {}
    refuted = finding.get("refuted")

    if refuted is True or proof.get("tested_not_injectable") is True or proof.get("not_injectable") is True:
        return _result(
            REJECTED, 0.82,
            "Pengujian diferensial pada parameter yang sama menyatakan tidak injectable; klaim SQLi tertolak untuk cakupan uji tersebut.",
            ["differential_refutes_sqli"], [], observed,
        )
    if raw_output:
        lower = raw_output.lower()
        sqlmap_confirmed = "is vulnerable" in lower or ("parameter:" in lower and "type:" in lower)
        if sqlmap_confirmed:
            param = _first(finding, ("parameter", "param")) or ""
            has_param = bool(param) or "parameter:" in lower
            if has_param:
                return _result(
                    CONFIRMED, 0.94,
                    "Output mentah SQLMap menyatakan parameter vulnerable (Parameter/Type atau 'is vulnerable'); ini bukti tool terkonfirmasi, tetap perlu reproduksi manual sebelum pelaporan.",
                    ["sqlmap_confirmed_output"], [], observed,
                )
            return _result(
                LIKELY, 0.80, "Output SQLMap menyatakan vulnerable tetapi parameter tidak teridentifikasi.",
                ["sqlmap_confirmed_without_parameter"], ["parameter"], observed,
            )
    diff = proof
    if diff:
        signals = [k for k in ("boolean_based", "boolean_difference", "db_error_signature",
                               "time_delay", "error_based", "union_based", "tool_confirmed")
                   if diff.get(k) not in (None, False, "", 0)]
        if signals:
            if ev.get("body") or ev.get("raw_request") or diff.get("response_diff"):
                return _result(
                    LIKELY, 0.76,
                    f"Ada indikator diferensial SQLi ({', '.join(signals)}), tetapi belum ada output tool terkonfirmasi/reproduksi berpasangan penuh.",
                    ["sqli_differential_indicator"], [m for m in missing if m in ("raw_request", "raw_response_body")], observed,
                )
            return _result(
                INCONCLUSIVE, 0.45,
                f"Indikator diferensial SQLi ({', '.join(signals)}) tanpa respons pembanding mentah.",
                ["sqli_indicator_without_raw_response"], [m for m in missing if m in ("raw_request", "raw_response_body")], observed,
            )
    if ev.get("status") or ev.get("body"):
        return _result(
            INCONCLUSIVE, 0.30,
            "Status/body HTTP ada, tetapi tidak ada bukti diferensial SQLi, output SQLMap terkonfirmasi, atau request/response berpasangan.",
            ["sqli_assertion_only"], [m for m in missing if m in ("raw_request", "raw_response_body")] + ["differential_proof"], observed,
        )
    return _result(
        INCONCLUSIVE, 0.22,
        "Klaim SQL Injection hanya berupa satu baris output tool tanpa request/response, status, atau bukti diferensial.",
        ["sqli_assertion_only"], missing + ["differential_proof"], observed,
    )


def _header_claims(finding: Dict[str, Any], category: str, ev: Dict[str, Any]) -> List[str]:
    text = " ".join(_text(finding.get(k)) for k in ("type", "name", "finding_name", "description", "evidence")).lower()
    claims = [h for h in _HEADER_CLAIMS if h.lower() in text]
    if claims:
        return claims
    typ = _text(finding.get("type")).lower()
    if "hsts" in typ or "strict_transport" in typ:
        return ["Strict-Transport-Security"]
    endpoint = _text(_first(finding, ("endpoint", "location", "url")))
    if _host_of(endpoint) and str(endpoint).lower().startswith("https://"):
        return list(_DEFAULT_SECURITY_HEADERS) + ["Strict-Transport-Security"]
    return list(_DEFAULT_SECURITY_HEADERS)


def _validate_security_headers(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    headers = ev.get("headers") or {}
    observed = _base_observed(ev)
    missing = ["raw_response_headers"] if not headers else []
    text = " ".join(_text(finding.get(k)) for k in ("type", "name", "finding_name", "description", "evidence")).lower()

    if not headers:
        return _result(
            INCONCLUSIVE, 0.25,
            "Klaim header keamanan/hilangnya header tidak disertai dump header respons mentah; deskripsi scanner saja tidak cukup.",
            ["missing_raw_headers"], missing, observed,
        )

    headline = " ".join(
        _text(finding.get(k)) for k in ("type", "name", "finding_name")
    ).lower().replace("_", " ").replace("-", " ")
    if "clickjacking" in headline or "clickjacking" in text or "frame options" in headline:
        xfo = headers.get("x-frame-options", "").upper()
        csp = headers.get("content-security-policy", "").lower()
        protected = ("DENY" in xfo) or ("SAMEORIGIN" in xfo) or ("frame-ancestors" in csp)
        if protected:
            return _result(
                REJECTED, 0.90,
                "Header mentah menunjukkan X-Frame-Options (DENY/SAMEORIGIN) atau CSP frame-ancestors aktif; klaim clickjacking tertolak.",
                ["frame_protection_present"], [], observed,
            )
        return _result(
            CONFIRMED, 0.90,
            "Header mentah tersedia dan tidak memuat X-Frame-Options (DENY/SAMEORIGIN) maupun CSP frame-ancestors.",
            ["raw_headers_confirm_missing_frame_protection"], [], observed,
        )

    claims = _header_claims(finding, "security_headers", ev)
    present = [h for h in claims if h.lower() in headers]
    absent = [h for h in claims if h.lower() not in headers]
    observed["headers_present"] = present
    observed["headers_missing"] = absent
    if not absent:
        return _result(
            REJECTED, 0.90,
            f"Header mentah memuat semua header yang diklaim hilang: {', '.join(present)}.",
            ["claimed_headers_present"], [], observed,
        )
    return _result(
        CONFIRMED, 0.90,
        f"Header mentah tersedia dan mengonfirmasi header tidak ada: {', '.join(absent)}. Header yang ada: {', '.join(present) or '-'}.",
        ["raw_headers_confirm_missing"], [], observed,
    )


def _validate_cors(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    headers = ev.get("headers") or {}
    observed = _base_observed(ev)
    if not headers:
        return _result(INCONCLUSIVE, 0.25, "Klaim CORS tanpa header respons mentah.", ["missing_raw_headers"], ["raw_response_headers"], observed)
    acao = (headers.get("access-control-allow-origin") or "").strip()
    acac = (headers.get("access-control-allow-credentials") or "").strip().lower()
    origin_probe = _text(finding.get("request_origin") or "https://evil.com").lower()
    observed["access_control_allow_origin"] = acao
    observed["access_control_allow_credentials"] = acac
    if not acao:
        return _result(REJECTED, 0.85, "Header mentah tidak memuat Access-Control-Allow-Origin; klaim CORS permissive tertolak.", ["acao_absent"], [], observed)
    if acao == "*" or acao.lower() == origin_probe:
        if acao == "*" and acac != "true":
            return _result(INCONCLUSIVE, 0.55, "ACAO wildcard tanpa credentials; perlu bukti data sensitif/endpoint terautentikasi.", ["wildcard_without_credentials"], ["affected_endpoint_proof"], observed)
        return _result(CONFIRMED, 0.90, f"Header mentah merefleksikan origin tidak tepercaya ('{acao}', credentials='{acac}').", ["raw_cors_header"], [], observed)
    return _result(REJECTED, 0.85, f"Header mentah membatasi Access-Control-Allow-Origin ke '{acao}', bukan origin penyerang.", ["acao_restricted"], [], observed)


_COOKIE_STOPWORDS = {
    "cookie", "cookies", "secure", "httponly", "samesite", "attributes",
    "attribute", "security", "session", "header", "flag", "flags", "missing",
    "insecure", "sensitive", "the", "and", "for", "with", "tanpa", "tidak",
}


def _cookie_name(finding: Dict[str, Any], raw_cookie: str) -> Optional[str]:
    text = " ".join(_text(finding.get(k)) for k in ("name", "description", "evidence", "parameter"))
    for pattern in (r"cookie[^\w]{0,4}['\"]([A-Za-z0-9_\-]+)['\"]", r"'([A-Za-z0-9_\-]{2,})'"):
        for match in re.finditer(pattern, text, re.IGNORECASE):
            candidate = match.group(1)
            if candidate.lower() not in _COOKIE_STOPWORDS:
                return candidate
    if raw_cookie:
        first = raw_cookie.split("=", 1)[0].strip()
        if first and " " not in first and ";" not in first:
            return first
    for match in re.finditer(r"cookie[:\s]+([A-Za-z0-9_\-]+)", text, re.IGNORECASE):
        candidate = match.group(1)
        if candidate.lower() not in _COOKIE_STOPWORDS:
            return candidate
    return None


def _cookie_segments(raw_cookie: str) -> List[str]:
    if not raw_cookie:
        return []
    # Set-Cookie can contain a comma inside Expires; split at ", name=" boundaries.
    parts = re.split(r",\s*(?=[A-Za-z0-9_\-]+=)", raw_cookie.replace("\r\n", "\n"))
    segments: List[str] = []
    for part in parts:
        for line in part.split("\n"):
            if "=" in line and line.strip():
                segments.append(line.strip())
    return segments


def _validate_cookie(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    raw_cookie = ev.get("set_cookie") or ""
    observed = _base_observed(ev)
    if not raw_cookie:
        return _result(
            INCONCLUSIVE, 0.25,
            "Klaim atribut cookie tidak disertai nilai header Set-Cookie mentah.",
            ["missing_set_cookie"], ["raw_set_cookie_header"], observed,
        )
    text = " ".join(_text(finding.get(k)) for k in ("type", "name", "finding_name", "description", "evidence")).lower()
    typ = _text(finding.get("type")).lower()
    claimed = set()
    if "httponly" in text or "http-only" in text or "httponly" in typ:
        claimed.add("httponly")
    if "secure" in text and ("cookie" in text or "cookie" in typ):
        claimed.add("secure")
    if not claimed:
        claimed = {"secure", "httponly"}

    name = _cookie_name(finding, raw_cookie)
    segments = _cookie_segments(raw_cookie)
    target_segment = None
    if name:
        for segment in segments:
            if segment.split("=", 1)[0].strip().lower() == name.lower():
                target_segment = segment
                break
    if target_segment is None:
        target_segment = segments[0] if segments else raw_cookie
    observed["cookie_name"] = name or target_segment.split("=", 1)[0].strip()
    attrs = set()
    for attr in target_segment.split(";")[1:]:
        key = attr.strip().split("=", 1)[0].strip().lower()
        if key:
            attrs.add(key)
    observed["cookie_attributes_present"] = sorted(attrs)
    missing_flags = sorted(flag for flag in claimed if flag not in attrs)
    if missing_flags:
        return _result(
            CONFIRMED, 0.92,
            f"Set-Cookie mentah untuk '{observed['cookie_name']}' tidak memuat flag: {', '.join(missing_flags)}.",
            ["raw_set_cookie_missing_flags"], [], observed,
        )
    return _result(
        REJECTED, 0.90,
        f"Set-Cookie mentah memuat semua flag yang diklaim hilang ({', '.join(sorted(claimed))}).",
        ["raw_set_cookie_flags_present"], [], observed,
    )


def _payload_of(finding: Dict[str, Any]) -> Optional[str]:
    payload = _first(finding, ("payload", "poc", "attack_payload", "test_payload"))
    if payload:
        return _text(payload)
    evidence = _text(finding.get("evidence"))
    match = re.search(r"payload\s*=\s*[\"']([^\"']*)[\"']", evidence, re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def _validate_xss(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    payload = _payload_of(finding)
    if not payload:
        return _result(
            INCONCLUSIVE, 0.22,
            "Klaim XSS tidak menyertakan payload uji dan konteks refleksi.",
            ["missing_payload_context"], [m for m in ev["missing"] if m in ("raw_response_body",)] + ["payload", "reflection_context"], observed,
        )
    observed["payload_present"] = True
    dom = ev.get("dom") or {}
    state = _text(dom.get("state")).lower()
    score = _to_float(dom.get("score"))
    context = _text(_first(finding, ("reflection_context", "context", "output_context"))).lower()

    if state:
        observed["dom_state"] = state
        observed["dom_score"] = score
        if state == "unescaped" or (score is not None and score >= 0.99):
            return _result(
                CONFIRMED, 0.92,
                "Validasi DOM melaporkan payload terefleksi utuh/tereksekusi (unescaped).",
                ["dom_unescaped"], [], observed,
            )
        if state == "escaped" or (score is not None and 0.45 <= score < 0.9):
            return _result(
                REJECTED, 0.88,
                "Validasi DOM melaporkan payload ter-escape/aman (escaped); klaim XSS tidak terpenuhi.",
                ["dom_escaped"], [], observed,
            )
        if state == "none" and not ev.get("body"):
            return _result(
                INCONCLUSIVE, 0.35,
                "Probe DOM tidak menemukan refleksi (state=none), tetapi tidak ada body mentah untuk memastikan konteks; bukan bukti eksekusi.",
                ["dom_none_without_body"], [m for m in ev["missing"] if m == "raw_response_body"], observed,
            )

    if context in ("escaped", "encoded", "html_escaped", "attribute_escaped", "safe"):
        return _result(
            REJECTED, 0.88,
            f"Konteks refleksi dilaporkan '{context}'; payload ter-escape/ter-encode sehingga bukan XSS.",
            ["context_escaped"], [], observed,
        )

    body = ev.get("body")
    if body:
        lower_body = body.lower()
        lower_payload = payload.lower()
        idx = lower_body.find(lower_payload)
        if idx != -1:
            # Alphanumeric canaries (e.g. "crvcanary...") do not prove XSS even
            # when they appear in the body; executable metacharacters are needed.
            has_meta = any(ch in payload for ch in ("<", ">", '"', "'", "`"))
            if not has_meta:
                return _result(
                    INCONCLUSIVE, 0.40,
                    "Payload canary alfanumerik terefleksi mentah, tetapi tidak memuat karakter yang membuktikan konteks eksekusi XSS.",
                    ["canary_reflection_only"], ["executable_payload_proof", "dom_validation"], observed,
                )
            window_start = max(0, idx - 80)
            window = body[window_start: idx + len(payload) + 80]
            in_script = bool(re.search(r"<script[^>]*>[^<]*$", body[:idx], re.IGNORECASE))
            observed["reflection_context_observed"] = "script" if in_script else "html_or_attribute"
            if in_script or re.search(r"<script|onerror\s*=|onload\s*=|javascript:", payload, re.IGNORECASE):
                return _result(
                    LIKELY, 0.84,
                    "Payload berkarakter HTML aktif muncul mentah di body respons pada konteks yang berpotensi executable; eksekusi DOM belum terbukti.",
                    ["raw_body_unescaped_reflection"], ["dom_execution_proof"], observed,
                )
            return _result(
                LIKELY, 0.78,
                "Payload muncul mentah di body respons; konteks eksekusi (atribut/script) perlu verifikasi DOM/manual.",
                ["raw_body_unescaped_reflection"], ["dom_execution_proof"], observed,
            )
        escaped_variants = [
            html.escape(payload), payload.replace("<", "&lt;").replace(">", "&gt;"),
            payload.replace("<", "\\u003c").replace(">", "\\u003e"), quote(payload, safe=""),
        ]
        escaped_hit = next((v for v in escaped_variants if v and v.lower() in lower_body), None)
        if escaped_hit and any(ch in payload for ch in ("<", ">", '"', "'")):
            return _result(
                REJECTED, 0.86,
                "Body respons memuat payload dalam bentuk ter-escape/ter-encode; refleksi tidak dapat mengeksekusi skrip.",
                ["payload_escaped_in_body"], [], observed,
            )
        if finding.get("response_complete") is True:
            return _result(
                REJECTED, 0.84,
                "Payload tidak ditemukan pada body respons lengkap; klaim refleksi tertolak.",
                ["payload_not_reflected"], [], observed,
            )
        return _result(
            INCONCLUSIVE, 0.38,
            "Payload tidak ditemukan pada cuplikan body respons; kelengkapan respons belum dapat dipastikan.",
            ["payload_not_in_excerpt"], ["complete_response_body"], observed,
        )

    if context in ("script", "html", "attribute", "executable"):
        return _result(
            LIKELY, 0.70,
            f"Konteks '{context}' dan payload dilaporkan, tetapi body/DOM mentah tidak tersedia.",
            ["declared_context_only"], [m for m in ev["missing"] if m == "raw_response_body"], observed,
        )
    return _result(
        INCONCLUSIVE, 0.30,
        "Klaim XSS memiliki payload, tetapi tidak ada body mentah, konteks refleksi, atau hasil DOM yang membuktikan eksekusi.",
        ["missing_reflection_context"], [m for m in ev["missing"] if m == "raw_response_body"] + ["reflection_context"], observed,
    )


def _validate_idor(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    proof = ev.get("proof") if normalize_category(finding) == "idor" else None
    if not isinstance(proof, dict) or not proof:
        return _result(
            INCONCLUSIVE, 0.20,
            "Klaim IDOR/BOLA/enumerasi hanya berdasarkan pola URL/identifier; tidak ada bukti akses tanpa otorisasi (dua identitas, akses objek pengguna lain, atau data terekspos).",
            ["missing_unauthorized_access_proof"], ["unauthorized_access_proof", "baseline_authorized_response"], observed,
        )
    if proof.get("access_denied") is True or proof.get("unauthorized_blocked") is True:
        return _result(
            REJECTED, 0.85,
            "Uji kontrol akses menunjukkan permintaan tanpa otorisasi ditolak; klaim IDOR tertolak untuk uji tersebut.",
            ["access_denied"], [], observed,
        )
    unauth = any(bool(proof.get(k)) for k in ("unauthenticated_access", "unauthorized_access",
                                               "other_user_resource", "cross_tenant_access"))
    exposed = any(bool(proof.get(k)) for k in ("data_exposed", "response_diff", "sensitive_data",
                                               "different_object_content", "two_identities"))
    if unauth and exposed:
        return _result(
            CONFIRMED, 0.90,
            "Bukti uji kontrol akses menunjukkan akses tanpa otorisasi ke objek/data pengguna lain.",
            ["unauthorized_access_with_data_exposure"], [], observed,
        )
    if unauth:
        return _result(
            LIKELY, 0.72,
            "Ada bukti akses tanpa otorisasi, tetapi bukti data objek pengguna lain belum lengkap.",
            ["unauthorized_access_only"], ["data_exposure_proof"], observed,
        )
    return _result(
        INCONCLUSIVE, 0.35,
        "Bukti kontrol akses ada tetapi tidak menunjukkan akses tanpa otorisasi.",
        ["access_test_incomplete"], ["unauthorized_access_proof"], observed,
    )


def _validate_xxe(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    proof = ev.get("proof") if normalize_category(finding) == "xxe" else None
    if not isinstance(proof, dict) or not proof:
        return _result(
            INCONCLUSIVE, 0.18,
            "Klaim XXE hanya berupa potensi karena target memiliki form/upload; tidak ada endpoint XML, payload, atau bukti pemrosesan entity.",
            ["xxe_form_heuristic_only"], ["xml_endpoint_proof", "xxe_payload", "oob_or_error_evidence"], observed,
        )
    if proof.get("xml_rejected") is True or proof.get("dtd_disabled") is True:
        return _result(REJECTED, 0.82, "Target menolak XML/DTD pada uji terkait.", ["xml_or_dtd_rejected"], [], observed)
    if any(bool(proof.get(k)) for k in ("callback_received", "external_entity_expanded", "file_read", "oob_callback")):
        return _result(CONFIRMED, 0.90, "Bukti ekspansi entity eksternal/file/OOB diterima.", ["xxe_expansion_confirmed"], [], observed)
    if proof.get("xml_accepted") is True and any(bool(proof.get(k)) for k in ("error_differential", "response_diff")):
        return _result(LIKELY, 0.70, "XML diterima dan ada diferensial respons, tetapi ekspansi entity belum terbukti.", ["xml_accepted_with_differential"], ["oob_or_file_proof"], observed)
    return _result(INCONCLUSIVE, 0.35, "Uji XXE ada tetapi tidak menunjukkan ekspansi entity atau penolakan.", ["xxe_test_inconclusive"], ["oob_or_error_evidence"], observed)


def _validate_rate_limit(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    proof = ev.get("proof") if normalize_category(finding) == "rate_limit" else None
    if not isinstance(proof, dict) or not proof:
        return _result(
            INCONCLUSIVE, 0.25,
            "Klaim rate limiting tidak disertai bukti respons mentah/uji beban pada endpoint sensitif.",
            ["rate_limit_assertion_only"], ["raw_rate_limit_responses", "sensitive_endpoint_baseline"], observed,
        )
    if proof.get("throttle_enforced") is True or (_to_int(proof.get("status_429_count")) or 0) > 0:
        return _result(REJECTED, 0.82, "Uji menunjukkan throttling/HTTP 429 diterapkan; klaim tidak ada rate limiting tertolak.", ["rate_limit_enforced"], [], observed)
    count = _to_int(proof.get("request_count")) or 0
    sensitive = bool(proof.get("endpoint_sensitive"))
    if sensitive and count >= 20:
        return _result(LIKELY, 0.72, f"{count} permintaan ke endpoint sensitif tanpa 429; perlu konfirmasi endpoint dan pengaturan produksi.", ["sensitive_endpoint_no_throttle"], ["raw_rate_limit_responses"], observed)
    return _result(
        INCONCLUSIVE, 0.35,
        f"Uji {count or 'sedikit'} permintaan ke endpoint publik tanpa 429 bukan bukti kelemahan (dapat by design); butuh endpoint sensitif dan bukti mentah.",
        ["public_endpoint_baseline_only"], ["sensitive_endpoint_baseline", "raw_rate_limit_responses"], observed,
    )


def _validate_tech_disclosure(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    headers = ev.get("headers") or {}
    observed = _base_observed(ev)
    if not headers:
        return _result(INCONCLUSIVE, 0.22, "Klaim kebocoran versi/banner tidak disertai header respons mentah.", ["missing_raw_headers"], ["raw_response_headers"], observed)
    text = " ".join(_text(finding.get(k)) for k in ("description", "evidence"))
    server_header = headers.get("server") or headers.get("x-powered-by") or ""
    observed["server_header"] = server_header
    version_match = re.search(r"['\"]?([A-Za-z][A-Za-z0-9_.\-]*/\d[^\s'\"]*)", text)
    claimed_banner = version_match.group(1) if version_match else None
    if not claimed_banner:
        return _result(INCONCLUSIVE, 0.35, "Header mentah tersedia, tetapi banner versi yang diklaim tidak dapat diparifikasi dari deskripsi.", ["banner_claim_unclear"], ["claimed_banner"], observed)
    if claimed_banner.lower() in server_header.lower():
        return _result(CONFIRMED, 0.88, f"Header mentah '{server_header}' memuat banner/versi yang diklaim '{claimed_banner}'.", ["raw_banner_confirmed"], [], observed)
    if not server_header:
        return _result(REJECTED, 0.84, "Header mentah tidak memuat Server/X-Powered-By; klaim kebocoran banner tertolak.", ["banner_absent"], [], observed)
    return _result(INCONCLUSIVE, 0.42, f"Header mentah '{server_header}' tidak cocok dengan banner yang diklaim '{claimed_banner}'.", ["banner_mismatch"], ["claimed_banner"], observed)


def _validate_sri(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    body = ev.get("body")
    observed = _base_observed(ev)
    if not body:
        return _result(INCONCLUSIVE, 0.22, "Klaim SRI tidak disertai HTML mentah yang memuat tag script eksternal.", ["missing_raw_html"], ["raw_response_body"], observed)
    scripts = re.findall(r"<script\b[^>]*>", body, re.IGNORECASE)
    external = [s for s in scripts if re.search(r"\bsrc\s*=\s*['\"]?(?:https?:)?//", s, re.IGNORECASE)]
    observed["external_script_count"] = len(external)
    if not external:
        return _result(INCONCLUSIVE, 0.38, "Tidak ada script eksternal pada HTML mentah; klaim SRI tidak dapat diverifikasi.", ["no_external_scripts_in_html"], ["raw_response_body"], observed)
    without_integrity = [s for s in external if not re.search(r"\bintegrity\s*=", s, re.IGNORECASE)]
    observed["external_scripts_without_integrity"] = len(without_integrity)
    if without_integrity:
        return _result(CONFIRMED, 0.88, f"HTML mentah memuat {len(without_integrity)} script eksternal tanpa atribut integrity.", ["raw_html_external_script_without_integrity"], [], observed)
    return _result(REJECTED, 0.86, "Semua script eksternal pada HTML mentah memiliki atribut integrity; klaim SRI tertolak.", ["external_scripts_have_integrity"], [], observed)


def _validate_info_disclosure(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    body = ev.get("body")
    status = ev.get("status")
    observed = _base_observed(ev)
    if not body:
        if status in (401, 403):
            return _result(INCONCLUSIVE, 0.25, f"HTTP {status}: akses ditolak; bukan bukti kebocoran informasi.", ["auth_or_forbidden"], [m for m in ev["missing"] if m in ("raw_response_body", "soft_404_baseline")], observed)
        return _result(INCONCLUSIVE, 0.28, "Klaim information disclosure tidak disertai body respons mentah.", ["missing_raw_body"], ["raw_response_body"], observed)
    lower = body.lower()
    signature = next((sig for sig in _SENSITIVE_BODY_SIGNATURES if sig in lower), None)
    if signature:
        return _result(LIKELY, 0.82, f"Body mentah memuat signature informasi sensitif '{signature}'; verifikasi isi penuh tetap diperlukan.", ["raw_body_signature"], [m for m in ev["missing"] if m == "soft_404_baseline"], observed)
    return _result(INCONCLUSIVE, 0.40, "Body mentah tersedia, tetapi tidak memuat signature informasi sensitif yang diklaim.", ["body_without_signature"], ["sensitive_content_proof"], observed)


def _validate_admin_exposure(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    body = ev.get("body")
    status = ev.get("status")
    observed = _base_observed(ev)
    if ev.get("baseline") and _matches_baseline(ev, ev["baseline"]):
        return _result(REJECTED, 0.90, "Respons cocok dengan baseline soft-404; bukan panel admin.", ["soft_404_baseline_match"], [], observed)
    if status != 200:
        return _result(INCONCLUSIVE, 0.25, f"HTTP {status or 'tidak diketahui'}: bukan bukti panel admin terekspos.", ["status_not_200"], [m for m in ev["missing"] if m == "raw_response_body"], observed)
    if not body:
        return _result(INCONCLUSIVE, 0.30, "HTTP 200 tanpa body mentah; tidak dapat dibedakan dari halaman generik/soft-404.", ["http_200_without_body"], ["raw_response_body", "soft_404_baseline"], observed)
    lower = body.lower()
    has_password = "type=\"password\"" in lower or "type='password'" in lower or "type=password" in lower
    has_form = "<form" in lower or "<input" in lower
    if has_password and has_form:
        return _result(LIKELY, 0.82, "Body mentah memuat form login/password; panel admin kemungkinan terekspos, perlu verifikasi manual.", ["raw_login_form"], ["soft_404_baseline"], observed)
    return _result(INCONCLUSIVE, 0.40, "Body mentah tidak memuat form login yang membuktikan panel admin.", ["no_login_form"], ["login_form_proof"], observed)


def _validate_ssti(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    proof = ev.get("proof")
    if isinstance(proof, dict) and (proof.get("evaluated_result") or proof.get("evaluated") is True):
        if ev.get("body") or proof.get("baseline_compared") is True:
            return _result(LIKELY, 0.82, "Hasil evaluasi ekspresi template berbeda dari baseline; perlu verifikasi manual.", ["ssti_differential"], [m for m in ev["missing"] if m == "raw_response_body"], observed)
    return _result(INCONCLUSIVE, 0.30, "Klaim SSTI tanpa bukti evaluasi ekspresi yang dapat direproduksi.", ["ssti_assertion_only"], ["ssti_proof", "baseline_comparison"], observed)


def _validate_generic(finding: Dict[str, Any], ev: Dict[str, Any]) -> Tuple:
    observed = _base_observed(ev)
    if finding.get("refuted") is True:
        return _result(REJECTED, 0.85, "Data uji menyatakan temuan tertolak.", ["explicit_refutation"], [], observed)
    if ev.get("body") and (ev.get("raw_request") or ev.get("headers")):
        return _result(LIKELY, 0.65, "Ada request/response mentah, tetapi aturan validasi spesifik kategori belum tersedia; perlu verifikasi manual.", ["generic_raw_evidence"], ["category_specific_proof"], observed)
    if ev.get("body"):
        return _result(INCONCLUSIVE, 0.40, "Hanya body mentah parsial tanpa bukti pendukung yang cukup.", ["generic_partial_evidence"], ["raw_request"], observed)
    return _result(INCONCLUSIVE, 0.22, "Tidak ada bukti mentah yang cukup untuk memvalidasi klaim.", ["no_raw_evidence"], list(ev["missing"]), observed)


_VALIDATORS = {
    "directory_discovery": _validate_directory,
    "sql_injection": _validate_sql_injection,
    "security_headers": _validate_security_headers,
    "cors": _validate_cors,
    "cookie": _validate_cookie,
    "xss": _validate_xss,
    "idor": _validate_idor,
    "xxe": _validate_xxe,
    "rate_limit": _validate_rate_limit,
    "tech_disclosure": _validate_tech_disclosure,
    "sri": _validate_sri,
    "info_disclosure": _validate_info_disclosure,
    "admin_exposure": _validate_admin_exposure,
    "ssti": _validate_ssti,
    "generic": _validate_generic,
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_finding(finding: Dict[str, Any], target: Optional[str] = None) -> Dict[str, Any]:
    """Validate one finding and return a deep-copied finding + validation fields.

    The input dictionary is never mutated. Historical fields (manual labels,
    LLM/AI-BRAIN verdicts, RF output, source, severity) are preserved verbatim.
    """
    source = finding if isinstance(finding, dict) else {}
    result = copy.deepcopy(source)
    category = normalize_category(source)
    ev = collect_evidence(source)

    validator = _VALIDATORS.get(category, _validate_generic)
    if category in ("idor", "xxe", "rate_limit", "ssti"):
        # Validators that need a structured proof consume ev['proof'].
        status, confidence, reason, rules, missing, observed = validator(source, ev)
    else:
        status, confidence, reason, rules, missing, observed = validator(source, ev)

    # De-duplicate missing evidence in order.
    seen = set()
    missing_unique = []
    for item in missing:
        if item and item not in seen:
            seen.add(item)
            missing_unique.append(item)

    result["validation_status"] = status
    result["validation_confidence"] = confidence
    result["validation_confidence_pct"] = int(round(confidence * 100))
    result["validation_category"] = category
    result["validation_reason"] = reason
    result["validation_rules"] = rules
    result["missing_evidence"] = missing_unique
    result["observed_evidence"] = observed
    result["validation_source"] = "evidence_engine_v1"
    result["validation_is_evidence_based"] = True
    # Severity stays untouched; expose a label only for clarity.
    result["severity_label"] = _text(source.get("severity")).upper() or "UNKNOWN"

    endpoint = _text(_first(source, ("endpoint", "location", "url")))
    host = _host_of(endpoint)
    target_host = _host_of(target or "")
    if host and target_host and host != target_host and not host.endswith("." + target_host):
        result["scope_status"] = "OUT_OF_SCOPE"
        result["scope_warning"] = (
            f"Endpoint host '{host}' berada di luar host target '{target_host}'; "
            "periksa relevansi cakupan sebelum verifikasi/pelaporan."
        )
        # A third-party host must never be reported as a validated target finding.
        if result.get("validation_status") in ("CONFIRMED", "LIKELY"):
            result["validation_status"] = "INCONCLUSIVE"
            result["validation_confidence"] = min(float(result.get("validation_confidence") or 0.0), 0.25)
            result["validation_confidence_pct"] = int(round(result["validation_confidence"] * 100))
            result["validation_reason"] = (
                "Endpoint berada di luar cakupan target; temuan tidak dapat "
                "dinyatakan terkonfirmasi sebagai temuan target. " + str(result.get("validation_reason") or "")
            ).strip()
            missing = list(result.get("missing_evidence") or [])
            if "evidence_within_target_scope" not in missing:
                missing.append("evidence_within_target_scope")
            result["missing_evidence"] = missing
            rules = list(result.get("validation_rules") or [])
            if "scope_out_of_target" not in rules:
                rules.append("scope_out_of_target")
            result["validation_rules"] = rules
    elif host and target_host:
        result["scope_status"] = "IN_SCOPE"
        if source.get("scope_warning"):
            result["scope_warning"] = source["scope_warning"]
    elif source.get("scope_warning"):
        result["scope_warning"] = source["scope_warning"]

    rf = source.get("rf_validation") if isinstance(source.get("rf_validation"), dict) else {}
    if rf or source.get("confidence_score") is not None or source.get("p_rf") is not None:
        result["rf_advisory"] = {
            "present": True,
            "advisory_only": True,
            "advisory_status": "ADVISORY_ONLY",
            "used_for_validation": False,
            "ground_truth_for_http": False,
            "domain_note": _RF_DOMAIN_NOTE,
            "advisory_label": rf.get("advisory_label"),
            "predicted_class": rf.get("predicted_class"),
            "raw_model_prediction": rf.get("raw_model_prediction"),
            "model_confidence": rf.get(
                "model_confidence",
                rf.get("model_probability", rf.get("p_rf", source.get("p_rf"))),
            ),
            "confidence_pct": rf.get("confidence_pct", source.get("confidence_score")),
            "p_rf": rf.get("p_rf", source.get("p_rf")),
            "evidence_validation_status": result.get("validation_status"),
        }
    # Evidence redaction happens after validation so structural evidence (header
    # presence, soft-404 body signatures, reflection) is evaluated on the raw
    # data but persisted findings never keep credentials/tokens in clear text.
    redact_evidence_fields(result)
    return result


def _correlation_key(finding: Dict[str, Any], ev: Dict[str, Any], category: str) -> str:
    endpoint = _text(_first(finding, ("endpoint", "location", "url")))
    host = _host_of(endpoint)
    norm_no_query = _norm_endpoint(endpoint, keep_query=False)

    if category == "cookie":
        name = _cookie_name(finding, ev.get("set_cookie") or "")
        if not name and ev.get("set_cookie"):
            name = ev["set_cookie"].split("=", 1)[0].strip()
        if name:
            return f"cookie_flags:{name.lower()}"
        return f"cookie_flags:{norm_no_query}"
    if category == "security_headers":
        # Missing headers, HSTS and clickjacking on the same host are related
        # remediation findings; keep them in one correlation group.
        return f"security_headers:{host or norm_no_query}"
    if category in ("xss", "sql_injection"):
        param = _text(_first(finding, ("parameter", "param")))
        if not param:
            try:
                query = urlsplit(endpoint).query
                keys = list(parse_qs(query).keys())
                param = keys[0] if len(keys) == 1 else ""
            except Exception:
                param = ""
        return f"{category}:{norm_no_query}:{param.lower()}"
    if category == "directory_discovery":
        return f"directory_discovery:{norm_no_query}"
    if category == "admin_exposure":
        return f"admin_exposure:{host or norm_no_query}"
    return f"{category}:{norm_no_query}"


def correlate_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Annotate validated findings with deterministic correlation groups.

    Correlation groups related findings (e.g. three cookie flag findings for
    the same cookie or missing headers on the same host). It does **not** merge
    or delete findings; dedup of exact duplicates remains the Normalizer's job.
    """
    validated = [validate_finding(f) if "validation_status" not in f else copy.deepcopy(f) for f in (findings or [])]
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for item in validated:
        ev = collect_evidence(item)
        category = item.get("validation_category") or normalize_category(item)
        key = _correlation_key(item, ev, category)
        item["correlation_key"] = key
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:8].upper()
        item["correlation_group"] = f"VG-{digest}"
        groups.setdefault(key, []).append(item)
    for key, members in groups.items():
        ids = [str(m.get("id")) for m in members if m.get("id")]
        for member in members:
            member["related_finding_ids"] = [fid for fid in ids if fid != str(member.get("id"))]
            member["correlation_group_size"] = len(members)
    return validated


def validate_findings(findings: List[Dict[str, Any]], target: Optional[str] = None) -> List[Dict[str, Any]]:
    return [validate_finding(f, target=target) for f in (findings or [])]


def summarize_validation(findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    counts = {status: 0 for status in VALIDATION_STATUSES}
    by_category: Dict[str, Dict[str, int]] = {}
    by_severity: Dict[str, Dict[str, int]] = {}
    for item in findings or []:
        status = item.get("validation_status")
        if status not in counts:
            continue
        counts[status] += 1
        category = item.get("validation_category") or normalize_category(item)
        sev = _text(item.get("severity")).upper() or "UNKNOWN"
        by_category.setdefault(category, {s: 0 for s in VALIDATION_STATUSES})[status] += 1
        by_severity.setdefault(sev, {s: 0 for s in VALIDATION_STATUSES})[status] += 1
    return {
        "total": sum(counts.values()),
        "counts": counts,
        "by_category": by_category,
        "by_severity": by_severity,
    }
