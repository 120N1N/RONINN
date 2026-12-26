"""
Generic user-managed HTTP API client.

Users configure their own endpoint URL, API key, auth header/prefix, extra
headers, model name, optional request body template and optional response path.
No provider-specific logic is hardcoded: any HTTP JSON API can be used.
"""
import ipaddress
import json
import logging
import re
import socket
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from backend.config import settings
from backend.utils.encryption import decrypt_api_key

logger = logging.getLogger("corvus.custom_api")

DEFAULT_BODY_TEMPLATE = {"model": "{{model}}", "messages": "{{messages}}"}

# Common response shapes, tried in order when no explicit response_path is set.
AUTO_RESPONSE_PATHS = [
    "choices.0.message.content",
    "choices.0.message.reasoning_content",
    "choices.0.text",
    "candidates.0.content.parts.0.text",
    "content.0.text",
    "content",
    "message.content",
    "output_text",
    "result",
    "response",
    "data",
    "text",
    "output",
]

_PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def validate_user_api_url(url: str) -> str:
    """Validate a user supplied endpoint URL.

    Blocks non-http(s) schemes and cloud metadata / link-local addresses.
    Private/loopback addresses are allowed only when ALLOW_PRIVATE_USER_API
    is enabled (needed for local LLM servers such as Ollama / LM Studio).
    """
    if not url or not isinstance(url, str):
        raise ValueError("URL wajib diisi.")
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("URL harus menggunakan http:// atau https://")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Hostname URL tidak valid.")

    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError(f"Hostname tidak dapat di-resolve: {hostname}")

    for info in infos:
        raw_ip = info[4][0]
        try:
            ip = ipaddress.ip_address(raw_ip.split("%")[0])
        except ValueError:
            continue
        # Cloud metadata / link-local is never allowed.
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise ValueError(f"Endpoint ditolak: alamat link-local/metadata ({ip}) tidak diizinkan.")
        if not settings.ALLOW_PRIVATE_USER_API and (ip.is_private or ip.is_loopback or ip.is_reserved):
            raise ValueError(f"Endpoint ditolak: alamat privat/loopback ({ip}) tidak diizinkan.")
    return url


def _render_template(template: Any, ctx: Dict[str, Any]) -> Any:
    if isinstance(template, dict):
        out = {}
        for key, value in template.items():
            rendered = _render_template(value, ctx)
            # Drop optional placeholders that resolved to None (e.g. no model configured)
            if rendered is None:
                continue
            out[key] = rendered
        return out
    if isinstance(template, list):
        return [_render_template(item, ctx) for item in template]
    if isinstance(template, str):
        full = _PLACEHOLDER_RE.fullmatch(template.strip())
        if full and template.strip() == template:
            return ctx.get(full.group(1))
        return _PLACEHOLDER_RE.sub(lambda m: "" if ctx.get(m.group(1)) is None else str(ctx.get(m.group(1))), template)
    return template


def build_request_body(config, messages: List[dict]) -> Dict[str, Any]:
    template = config.body_template if isinstance(config.body_template, dict) and config.body_template else DEFAULT_BODY_TEMPLATE
    last_user = ""
    for msg in reversed(messages or []):
        if msg.get("role") == "user":
            last_user = msg.get("content", "")
            break
    system_parts = [m.get("content", "") for m in (messages or []) if m.get("role") == "system"]
    ctx = {
        "messages": messages,
        "model": config.model or None,
        "prompt": last_user,
        "system": "\n".join(system_parts) if system_parts else None,
    }
    body = _render_template(json.loads(json.dumps(template)), ctx)
    if not isinstance(body, dict):
        body = {"payload": body}
    return body


def _extract_by_path(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return None
        elif isinstance(current, dict):
            if part not in current:
                return None
            current = current[part]
        else:
            return None
    return current


def _content_to_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        # OpenAI-style content parts: [{"type": "text", "text": "..."}]
        parts = []
        for item in value:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if isinstance(item.get("text"), str):
                    parts.append(item["text"])
                elif isinstance(item.get("content"), str):
                    parts.append(item["content"])
        return "\n".join(p for p in parts if p) or None
    if isinstance(value, dict):
        for key in ("text", "content", "result", "output_text", "message"):
            if key in value:
                text = _content_to_text(value[key])
                if text:
                    return text
    return None


def extract_response_text(data: Any, response_path: Optional[str] = None) -> Optional[str]:
    if response_path:
        return _content_to_text(_extract_by_path(data, response_path))
    for path in AUTO_RESPONSE_PATHS:
        text = _content_to_text(_extract_by_path(data, path))
        if text:
            return text
    return None


def _extract_tokens(data: Any) -> int:
    if isinstance(data, dict):
        usage = data.get("usage") or data.get("usageMetadata") or {}
        if isinstance(usage, dict):
            for key in ("total_tokens", "totalTokenCount", "output_tokens", "completion_tokens"):
                val = usage.get(key)
                if isinstance(val, (int, float)):
                    return int(val)
    return 0


def build_headers(config) -> Dict[str, str]:
    headers: Dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json"}
    extra = config.headers if isinstance(config.headers, dict) else {}
    for k, v in extra.items():
        if isinstance(k, str) and k.strip():
            headers[k.strip()] = "" if v is None else str(v)
    if config.api_key:
        try:
            plain_key = decrypt_api_key(config.api_key)
        except Exception:
            plain_key = ""
        if plain_key:
            header_name = (config.auth_header or "Authorization").strip() or "Authorization"
            prefix = config.auth_prefix if config.auth_prefix is not None else "Bearer "
            headers[header_name] = f"{prefix}{plain_key}"
    return headers


def call_user_api(config, messages: List[dict], timeout: Optional[int] = None) -> Dict[str, Any]:
    """Call a user-managed HTTP API. Never raises; returns dict with 'result'."""
    started = time.time()
    model_label = f"custom:{config.name}"
    try:
        url = validate_user_api_url(config.url)
    except ValueError as exc:
        return {"result": f"Error: {exc}", "model_used": model_label, "tokens_used": 0, "ok": False}

    headers = build_headers(config)
    body = build_request_body(config, messages)
    timeout = timeout or settings.USER_API_TIMEOUT

    try:
        # Redirects are disabled to avoid SSRF pivoting through a user endpoint.
        with httpx.Client(timeout=timeout, follow_redirects=False, verify=True) as client:
            res = client.post(url, headers=headers, json=body)
        latency_ms = int((time.time() - started) * 1000)
        if res.status_code >= 400:
            snippet = (res.text or "")[:400]
            return {
                "result": f"Error: HTTP {res.status_code} from {config.name}: {snippet}",
                "model_used": model_label,
                "tokens_used": 0,
                "status_code": res.status_code,
                "latency_ms": latency_ms,
                "ok": False,
            }
        try:
            data = res.json()
        except ValueError:
            text = (res.text or "")[: settings.USER_API_MAX_RESPONSE_CHARS]
            return {
                "result": text,
                "model_used": model_label,
                "tokens_used": 0,
                "status_code": res.status_code,
                "latency_ms": latency_ms,
                "ok": bool(text.strip()),
            }
        text = extract_response_text(data, config.response_path)
        if not text:
            return {
                "result": f"Error: Response dari {config.name} tidak mengandung teks yang bisa dibaca. Cek 'Response Path'. Raw: {json.dumps(data)[:300]}",
                "model_used": model_label,
                "tokens_used": 0,
                "status_code": res.status_code,
                "latency_ms": latency_ms,
                "ok": False,
            }
        return {
            "result": text[: settings.USER_API_MAX_RESPONSE_CHARS],
            "model_used": model_label,
            "tokens_used": _extract_tokens(data),
            "status_code": res.status_code,
            "latency_ms": latency_ms,
            "ok": True,
        }
    except httpx.TimeoutException:
        return {"result": f"Error: Request ke {config.name} timeout setelah {timeout}s.", "model_used": model_label, "tokens_used": 0, "ok": False}
    except httpx.RequestError as exc:
        return {"result": f"Error: Gagal terhubung ke {config.name}: {str(exc)[:250]}", "model_used": model_label, "tokens_used": 0, "ok": False}
    except Exception as exc:
        logger.exception("Unexpected error calling user API")
        return {"result": f"Error: {str(exc)[:250]}", "model_used": model_label, "tokens_used": 0, "ok": False}


def get_active_user_api(db, user_id: Optional[str]):
    """Return the user's active API config (first by id), or None."""
    if db is None or not user_id:
        return None
    try:
        from backend.db import models

        return (
            db.query(models.UserApiConfig)
            .filter(models.UserApiConfig.user_id == user_id, models.UserApiConfig.is_active == True)  # noqa: E712
            .order_by(models.UserApiConfig.updated_at.desc(), models.UserApiConfig.id.desc())
            .first()
        )
    except Exception as exc:
        logger.warning(f"Could not load user API config: {exc}")
        return None


def call_llm_for_user(db, user_id: Optional[str], messages: List[dict], target_ai: str = "auto") -> Dict[str, Any]:
    """Use the user's active custom API first; fall back to server-wide providers."""
    from backend.core import llm_providers

    config = get_active_user_api(db, user_id)
    if config is not None:
        resp = call_user_api(config, messages)
        if resp.get("ok") or not str(resp.get("result", "")).startswith("Error"):
            return resp
        logger.warning(f"User API '{config.name}' failed, falling back to server providers: {resp.get('result')}")
    return llm_providers.call_llm(messages, target_ai=target_ai)
