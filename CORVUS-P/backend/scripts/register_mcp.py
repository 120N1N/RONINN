"""Auto-register a default Burp Suite MCP server for the admin user.

Run inside the API container (called by setup.sh):

    BURP_MCP_CANDIDATES="http://host.docker.internal:9876/sse,http://host.docker.internal:9876/mcp" \
        python -m backend.scripts.register_mcp

It probes each candidate URL with the real MCP client (initialize + tools/list),
picks the first working one, then upserts a McpServerConfig row for the admin user.
"""
import os
import sys

from backend.core.mcp_client import MCPClient
from backend.db import models
from backend.db.database import SessionLocal


def probe(url: str, timeout: int = 8):
    client = MCPClient(url, timeout=timeout)
    try:
        client.connect()
        tools = client.list_tools()
        return True, client.transport, tools, None
    except Exception as exc:  # noqa: BLE001
        return False, None, [], str(exc)[:300]
    finally:
        client.close()


def main() -> int:
    raw = os.getenv("BURP_MCP_CANDIDATES", "").strip()
    if not raw:
        print("[!] BURP_MCP_CANDIDATES kosong; skip auto-register MCP.")
        return 0
    candidates = [u.strip() for u in raw.split(",") if u.strip()]
    name = os.getenv("BURP_MCP_NAME", "Burp Suite MCP").strip() or "Burp Suite MCP"
    username = os.getenv("BURP_MCP_USER", "admin").strip() or "admin"

    chosen = None
    chosen_transport = None
    chosen_tools = []
    errors = []
    for url in candidates:
        ok, transport, tools, err = probe(url)
        if ok:
            chosen = url
            chosen_transport = transport
            chosen_tools = tools
            break
        errors.append(f"{url} -> {err}")

    if not chosen:
        print("[!] Tidak dapat terhubung ke MCP server dari kandidat URL berikut:")
        for line in errors:
            print(f"    - {line}")
        print("    Pastikan Burp MCP bind address = 0.0.0.0 dan port 9876 diizinkan firewall.")
        return 1

    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.username == username).first()
        if not user:
            user = db.query(models.User).order_by(models.User.username.asc()).first()
        if not user:
            print("[!] Belum ada user di database; skip auto-register MCP.")
            return 1

        cfg = (
            db.query(models.McpServerConfig)
            .filter(
                models.McpServerConfig.user_id == user.id,
                models.McpServerConfig.name == name,
            )
            .first()
        )
        if cfg:
            cfg.url = chosen
            cfg.is_active = True
        else:
            cfg = models.McpServerConfig(
                user_id=user.id,
                name=name,
                url=chosen,
                headers={},
                is_active=True,
            )
            db.add(cfg)
        db.commit()
        db.refresh(cfg)
        tool_names = ", ".join(t.get("name", "?") for t in chosen_tools[:12])
        print(f"[+] MCP server terdaftar untuk user '{user.username}': {chosen} (transport={chosen_transport})")
        print(f"    {len(chosen_tools)} tool(s): {tool_names}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
