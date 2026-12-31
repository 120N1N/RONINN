"""Redaction utilities for evidence collected by CORVUS (Phase 4).

Raw HTTP requests/responses often contain credentials (Authorization headers,
session cookies, API keys, form passwords). Evidence must stay usable for
validation (status codes, header presence, payload reflection, soft-404 body
signatures) without persisting secrets. These helpers redact secret *values*
while preserving structural evidence such as header names, cookie names, and
Set-Cookie flags (HttpOnly/Secure/SameSite).
"""
from __future__ import annotations

import re
from typing import Any

REDACTED = "[REDACTED]"

# Evidence fields that may carry raw request/response text.
EVIDENCE_FIELDS = (
    "raw_request",
    "raw_response",
    "raw_response_body",
    "raw_response_headers",
    "response_headers",
    "request_headers",
    "raw_tool_output",
    "set_cookie",
    "evidence",
    "raw",
    "body",
    "headers",
)

_SENSITIVE_HEADER_NAMES = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "x-api-key",
    "x-auth-token",
    "api-key",
    "x-access-token",
    "x-session-token",
}

_SENSITIVE_JSON_KEYS = {
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
    "sessionid",
    "session",
    "authorization",
    "credential",
    "credentials",
    "private_key",
    "client_secret",
}

_BEARER_RE = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-~+/=]+")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b")
_API_KEY_RES = (
    re.compile(r"\b(?:sk|pk|rk|ghp|gho|ghu|ghs|xox[baprs])[-_][A-Za-z0-9_\-]{8,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{12,}\b"),
)
_HEX_SECRET_RE = re.compile(r"\b[A-Fa-f0-9]{32,}\b")
_HDR_LINE_RE = re.compile(
    r"(?im)^(\s*(?:authorization|proxy-authorization|cookie|x-api-key|x-auth-token|"
    r"api-key|x-access-token|x-session-token)\s*:\s*)(.+)$"
)
_SET_COOKIE_LINE_RE = re.compile(r"(?im)^(\s*set-cookie\s*:\s*)([^=\s;]+)=([^;\r\n]*)(.*)$")
_QUERY_SECRET_RE = re.compile(
    r"(?i)([?&](?:password|passwd|pwd|secret|token|api_key|apikey|access_token|"
    r"refresh_token|sessionid|session|auth)=)([^&\s#\"']+)"
)
_FORM_SECRET_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|secret|token|api_key|apikey|access_token|"
    r"refresh_token|sessionid|session|auth)\s*=\s*([^&\s;\"'<>]+)"
)
_JSON_SECRET_RE = re.compile(
    r'(?i)("(?:password|passwd|pwd|secret|token|api_key|apikey|access_token|'
    r'refresh_token|sessionid|session|authorization|credential|private_key|'
    r'client_secret)"\s*:\s*")([^"]*)(")'
)


def _redact_set_cookie_value(value: str) -> str:
    """Redact only the cookie value, keeping name and security flags visible."""
    if not isinstance(value, str) or "=" not in value:
        return REDACTED
    # Works for one header value: "name=value; HttpOnly; Secure; SameSite=Lax"
    name, rest = value.split("=", 1)
    if ";" in rest:
        _old_value, flags = rest.split(";", 1)
        return f"{name.strip()}={REDACTED};{flags}"
    return f"{name.strip()}={REDACTED}"


def redact_text(text: Any) -> Any:
    """Redact credentials/secrets from a text blob while keeping structure."""
    if not isinstance(text, str) or not text:
        return text
    out = _BEARER_RE.sub(lambda m: f"{m.group(1)} {REDACTED}", text)
    out = _JWT_RE.sub(REDACTED, out)
    for rx in _API_KEY_RES:
        out = rx.sub(REDACTED, out)
    out = _HEX_SECRET_RE.sub(REDACTED, out)
    # Set-Cookie line first (keeps cookie name + flags), then generic headers.
    out = _SET_COOKIE_LINE_RE.sub(
        lambda m: f"{m.group(1)}{m.group(2)}={REDACTED}{m.group(4)}", out
    )
    out = _HDR_LINE_RE.sub(lambda m: m.group(1) + REDACTED, out)
    out = _QUERY_SECRET_RE.sub(lambda m: m.group(1) + REDACTED, out)
    out = _FORM_SECRET_RE.sub(lambda m: m.group(1) + "=" + REDACTED, out)
    out = _JSON_SECRET_RE.sub(lambda m: m.group(1) + REDACTED + m.group(3), out)
    return out


def redact_value(value: Any) -> Any:
    """Recursively redact a JSON-like evidence value."""
    if isinstance(value, dict):
        redacted = {}
        for key, val in value.items():
            key_l = str(key).strip().lower()
            if key_l in ("set-cookie", "set_cookie"):
                if isinstance(val, list):
                    redacted[key] = [_redact_set_cookie_value(str(v)) for v in val]
                elif isinstance(val, str):
                    redacted[key] = _redact_set_cookie_value(val)
                else:
                    redacted[key] = REDACTED
            elif key_l in _SENSITIVE_HEADER_NAMES or key_l in _SENSITIVE_JSON_KEYS:
                redacted[key] = REDACTED
            else:
                redacted[key] = redact_value(val)
        return redacted
    if isinstance(value, list):
        return [redact_value(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact_value(v) for v in value)
    if isinstance(value, str):
        return redact_text(value)
    return value


def redact_evidence_fields(container: dict) -> dict:
    """Redact known evidence fields of a finding in place without adding keys.

    Input mutation is intentional here because the caller works on a cloned
    finding produced by the validation engine, never on raw historical data.
    """
    if not isinstance(container, dict):
        return container
    for key in EVIDENCE_FIELDS:
        value = container.get(key)
        if value in (None, "", {}, []):
            continue
        if key == "set_cookie":
            if isinstance(value, list):
                container[key] = [_redact_set_cookie_value(str(v)) for v in value]
            elif isinstance(value, str):
                container[key] = _redact_set_cookie_value(value)
            else:
                container[key] = REDACTED
        else:
            container[key] = redact_value(value)
    return container


def contains_unredacted_secret(container: Any) -> bool:
    """Best-effort detector used by tests/QA to assert stored evidence is redacted."""
    if isinstance(container, dict):
        for key, val in container.items():
            key_l = str(key).strip().lower()
            if key_l in _SENSITIVE_HEADER_NAMES or key_l in _SENSITIVE_JSON_KEYS:
                if is_redacted_marker(val) or val in (None, "", [], {}):
                    continue
                return True
            if contains_unredacted_secret(val):
                return True
        return False
    if isinstance(container, (list, tuple)):
        return any(contains_unredacted_secret(v) for v in container)
    if isinstance(container, str):
        if REDACTED in container:
            return False
        if _BEARER_RE.search(container) or _JWT_RE.search(container):
            return True
        if any(rx.search(container) for rx in _API_KEY_RES):
            return True
        if _QUERY_SECRET_RE.search(container) or _JSON_SECRET_RE.search(container):
            return True
    return False


def is_redacted_marker(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip() == REDACTED
    if isinstance(value, (list, tuple)):
        return bool(value) and all(is_redacted_marker(v) for v in value)
    return value is None or value == "" or value == {} or value == []
