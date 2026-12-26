from typing import Any, Dict, List, Optional
import time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core import auth
from backend.core.custom_api import call_user_api, validate_user_api_url
from backend.core.mcp_client import MCPClient, MCPError, format_tool_result
from backend.db import models
from backend.db.database import get_db
from backend.utils.encryption import decrypt_api_key, encrypt_api_key

router = APIRouter()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class UserApiPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    url: str = Field(..., min_length=4, max_length=1024)
    api_key: Optional[str] = None
    auth_header: Optional[str] = "Authorization"
    auth_prefix: Optional[str] = "Bearer "
    headers: Optional[Dict[str, Any]] = None
    model: Optional[str] = None
    body_template: Optional[Dict[str, Any]] = None
    response_path: Optional[str] = None
    is_active: Optional[bool] = True


class McpServerPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    url: str = Field(..., min_length=4, max_length=1024)
    headers: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = True


class McpCallPayload(BaseModel):
    tool: str = Field(..., min_length=1)
    arguments: Optional[Dict[str, Any]] = None


def _mask_key(plain: str) -> str:
    if not plain:
        return ""
    if len(plain) <= 8:
        return "*" * len(plain)
    return f"{plain[:3]}...{plain[-4:]}"


def _serialize_api(cfg: models.UserApiConfig) -> dict:
    masked = ""
    if cfg.api_key:
        try:
            masked = _mask_key(decrypt_api_key(cfg.api_key))
        except Exception:
            masked = "****"
    return {
        "id": cfg.id,
        "name": cfg.name,
        "url": cfg.url,
        "masked_key": masked,
        "has_key": bool(cfg.api_key),
        "auth_header": cfg.auth_header or "Authorization",
        "auth_prefix": cfg.auth_prefix if cfg.auth_prefix is not None else "Bearer ",
        "headers": cfg.headers or {},
        "model": cfg.model,
        "body_template": cfg.body_template,
        "response_path": cfg.response_path,
        "is_active": bool(cfg.is_active),
        "created_at": cfg.created_at.isoformat() if cfg.created_at else None,
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


def _serialize_mcp(cfg: models.McpServerConfig) -> dict:
    return {
        "id": cfg.id,
        "name": cfg.name,
        "url": cfg.url,
        "headers": cfg.headers or {},
        "is_active": bool(cfg.is_active),
        "created_at": cfg.created_at.isoformat() if cfg.created_at else None,
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


def _get_owned_api(db: Session, cfg_id: int, user: models.User) -> models.UserApiConfig:
    cfg = db.query(models.UserApiConfig).filter(
        models.UserApiConfig.id == cfg_id,
        models.UserApiConfig.user_id == user.id,
    ).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="API configuration not found")
    return cfg


def _get_owned_mcp(db: Session, cfg_id: int, user: models.User) -> models.McpServerConfig:
    cfg = db.query(models.McpServerConfig).filter(
        models.McpServerConfig.id == cfg_id,
        models.McpServerConfig.user_id == user.id,
    ).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="MCP server not found")
    return cfg


def _clean_headers(headers: Optional[Dict[str, Any]]) -> Dict[str, str]:
    if not headers:
        return {}
    if not isinstance(headers, dict):
        raise HTTPException(status_code=400, detail="Headers harus berupa objek JSON")
    return {str(k).strip(): "" if v is None else str(v) for k, v in headers.items() if str(k).strip()}


# ---------------------------------------------------------------------------
# User custom API keys / endpoints
# ---------------------------------------------------------------------------
@router.get("/api-keys")
def list_api_keys(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    configs = (
        db.query(models.UserApiConfig)
        .filter(models.UserApiConfig.user_id == current_user.id)
        .order_by(models.UserApiConfig.id.asc())
        .all()
    )
    return [_serialize_api(c) for c in configs]


@router.post("/api-keys")
def create_api_key(payload: UserApiPayload, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    try:
        url = validate_user_api_url(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    cfg = models.UserApiConfig(
        user_id=current_user.id,
        name=payload.name.strip(),
        url=url,
        api_key=encrypt_api_key(payload.api_key.strip()) if payload.api_key and payload.api_key.strip() else None,
        auth_header=(payload.auth_header or "Authorization").strip() or "Authorization",
        auth_prefix=payload.auth_prefix if payload.auth_prefix is not None else "Bearer ",
        headers=_clean_headers(payload.headers),
        model=(payload.model or "").strip() or None,
        body_template=payload.body_template or None,
        response_path=(payload.response_path or "").strip() or None,
        is_active=bool(payload.is_active) if payload.is_active is not None else True,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return _serialize_api(cfg)


@router.put("/api-keys/{cfg_id}")
def update_api_key(cfg_id: int, payload: UserApiPayload, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_api(db, cfg_id, current_user)
    try:
        url = validate_user_api_url(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    cfg.name = payload.name.strip()
    cfg.url = url
    if payload.api_key is not None and payload.api_key.strip():
        cfg.api_key = encrypt_api_key(payload.api_key.strip())
    cfg.auth_header = (payload.auth_header or "Authorization").strip() or "Authorization"
    cfg.auth_prefix = payload.auth_prefix if payload.auth_prefix is not None else "Bearer "
    cfg.headers = _clean_headers(payload.headers)
    cfg.model = (payload.model or "").strip() or None
    cfg.body_template = payload.body_template or None
    cfg.response_path = (payload.response_path or "").strip() or None
    if payload.is_active is not None:
        cfg.is_active = bool(payload.is_active)
    db.commit()
    db.refresh(cfg)
    return _serialize_api(cfg)


@router.delete("/api-keys/{cfg_id}")
def delete_api_key(cfg_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_api(db, cfg_id, current_user)
    db.delete(cfg)
    db.commit()
    return {"status": "deleted"}


@router.post("/api-keys/{cfg_id}/test")
def test_api_key(cfg_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_api(db, cfg_id, current_user)
    started = time.time()
    resp = call_user_api(cfg, [{"role": "user", "content": "Reply with the single word OK."}])
    return {
        "ok": bool(resp.get("ok")),
        "status_code": resp.get("status_code"),
        "latency_ms": resp.get("latency_ms", int((time.time() - started) * 1000)),
        "model_used": resp.get("model_used"),
        "reply": (resp.get("result") or "")[:2000],
        "error": None if resp.get("ok") else resp.get("result"),
    }


@router.post("/api-keys/test")
def test_api_key_unsaved(payload: UserApiPayload, current_user: models.User = Depends(auth.get_current_user)):
    """Test connection with form values before saving."""
    try:
        url = validate_user_api_url(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    temp = models.UserApiConfig(
        user_id=current_user.id,
        name=payload.name or "test",
        url=url,
        api_key=encrypt_api_key(payload.api_key.strip()) if payload.api_key and payload.api_key.strip() else None,
        auth_header=(payload.auth_header or "Authorization").strip() or "Authorization",
        auth_prefix=payload.auth_prefix if payload.auth_prefix is not None else "Bearer ",
        headers=_clean_headers(payload.headers),
        model=(payload.model or "").strip() or None,
        body_template=payload.body_template or None,
        response_path=(payload.response_path or "").strip() or None,
    )
    resp = call_user_api(temp, [{"role": "user", "content": "Reply with the single word OK."}])
    return {
        "ok": bool(resp.get("ok")),
        "status_code": resp.get("status_code"),
        "latency_ms": resp.get("latency_ms"),
        "model_used": resp.get("model_used"),
        "reply": (resp.get("result") or "")[:2000],
        "error": None if resp.get("ok") else resp.get("result"),
    }


# ---------------------------------------------------------------------------
# MCP servers (Burp Suite MCP Server extension, etc.)
# ---------------------------------------------------------------------------
def _validate_mcp_url(url: str) -> str:
    url = (url or "").strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="URL MCP harus http:// atau https://")
    return url


@router.get("/mcp/servers")
def list_mcp_servers(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    servers = (
        db.query(models.McpServerConfig)
        .filter(models.McpServerConfig.user_id == current_user.id)
        .order_by(models.McpServerConfig.id.asc())
        .all()
    )
    return [_serialize_mcp(s) for s in servers]


@router.post("/mcp/servers")
def create_mcp_server(payload: McpServerPayload, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = models.McpServerConfig(
        user_id=current_user.id,
        name=payload.name.strip(),
        url=_validate_mcp_url(payload.url),
        headers=_clean_headers(payload.headers),
        is_active=bool(payload.is_active) if payload.is_active is not None else True,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return _serialize_mcp(cfg)


@router.put("/mcp/servers/{cfg_id}")
def update_mcp_server(cfg_id: int, payload: McpServerPayload, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_mcp(db, cfg_id, current_user)
    cfg.name = payload.name.strip()
    cfg.url = _validate_mcp_url(payload.url)
    cfg.headers = _clean_headers(payload.headers)
    if payload.is_active is not None:
        cfg.is_active = bool(payload.is_active)
    db.commit()
    db.refresh(cfg)
    return _serialize_mcp(cfg)


@router.delete("/mcp/servers/{cfg_id}")
def delete_mcp_server(cfg_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_mcp(db, cfg_id, current_user)
    db.delete(cfg)
    db.commit()
    return {"status": "deleted"}


def _mcp_probe(url: str, headers: Dict[str, str]) -> dict:
    client = MCPClient(url, headers=headers)
    try:
        client.connect()
        tools = client.list_tools()
        return {
            "ok": True,
            "transport": client.transport,
            "server_info": client.server_info,
            "tools": [
                {
                    "name": t.get("name"),
                    "description": t.get("description"),
                    "inputSchema": t.get("inputSchema") or t.get("input_schema") or {},
                }
                for t in tools
            ],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:600], "tools": []}
    finally:
        client.close()


@router.post("/mcp/servers/{cfg_id}/test")
def test_mcp_server(cfg_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_mcp(db, cfg_id, current_user)
    return _mcp_probe(cfg.url, cfg.headers or {})


@router.post("/mcp/servers/test")
def test_mcp_server_unsaved(payload: McpServerPayload, current_user: models.User = Depends(auth.get_current_user)):
    return _mcp_probe(_validate_mcp_url(payload.url), _clean_headers(payload.headers))


@router.post("/mcp/servers/{cfg_id}/call")
def call_mcp_tool(cfg_id: int, payload: McpCallPayload, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    cfg = _get_owned_mcp(db, cfg_id, current_user)
    client = MCPClient(cfg.url, headers=cfg.headers or {})
    try:
        client.connect()
        result = client.call_tool(payload.tool, payload.arguments or {})
        return {
            "ok": not bool(result.get("isError")),
            "is_error": bool(result.get("isError")),
            "transport": client.transport,
            "text": format_tool_result(result)[:100000],
            "raw": result,
        }
    except MCPError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"MCP call failed: {str(exc)[:300]}")
    finally:
        client.close()
