"""Standalone CORVUS scan worker used by the automated experiment adapter.

The worker is launched as a subprocess with an isolated SQLite database and
blank LLM credentials so live keys in the repository ``.env`` cannot be used.
It reuses the existing ``Orchestrator.run_scan`` pipeline unchanged and writes
the resulting scan record to a JSON file for the adapter.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Safety: never allow live LLM credentials or a non-SQLite database in worker.
for _key in (
    "QWEN_API_KEY", "RIVER_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "GROQ_API_KEY",
    "CLOUDFLARE_TUNNEL_TOKEN",
):
    os.environ[_key] = ""
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "experiment-worker-only-jwt-secret-not-for-production")
_db_url = os.environ.get("DATABASE_URL", "")
if not _db_url.startswith("sqlite"):
    raise SystemExit("corvus_worker requires an isolated sqlite DATABASE_URL")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_worker(target: str, mode: str, output_path: str, scan_id: str) -> int:
    started = time.perf_counter()
    payload = {
        "schema": "corvus-automated-ground-truth-corvus-worker/1.0",
        "scan_id": scan_id,
        "target": target,
        "mode": mode,
        "started_at": _utcnow(),
        "status": "FAILED",
        "findings": [],
        "logs": [],
        "tool_outputs": {},
        "error": None,
    }
    try:
        from backend.db.database import Base, SessionLocal, engine
        from backend.db import models

        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            user = db.query(models.User).filter(models.User.username == "experiment-worker").first()
            if user is None:
                user = models.User(
                    id=str(uuid.uuid4()),
                    username="experiment-worker",
                    email="experiment-worker@localhost.invalid",
                    first_name="Experiment",
                    last_name="Worker",
                    hashed_password="!experiment-worker-no-login!",
                    role="analyst",
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            scan = models.Scan(
                id=scan_id,
                target=target,
                mode=mode,
                status="PENDING",
                progress=0,
                findings=[],
                tool_outputs={},
                logs=[],
                user_id=user.id,
                config_snapshot={
                    "experiment": "automated-ground-truth",
                    "isolated_worker": True,
                    "llm_credentials_blanked": True,
                },
            )
            db.add(scan)
            db.commit()
            db.refresh(scan)

            from backend.core.orchestrator import Orchestrator

            Orchestrator().run_scan(scan_id=scan_id, target=target, mode=mode)
            db.expire_all()
            scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
            if scan is None:
                raise RuntimeError("scan record disappeared after run_scan")
            payload.update(
                {
                    "status": scan.status or "FAILED",
                    "findings": list(scan.findings or []),
                    "logs": list(scan.logs or [])[-300:],
                    "tool_outputs": dict(scan.tool_outputs or {}),
                    "progress": scan.progress,
                    "current_step": scan.current_step,
                    "duration_seconds": round(time.perf_counter() - started, 4),
                    "finished_at": _utcnow(),
                    "finding_count": len(scan.findings or []),
                }
            )
        finally:
            db.close()
    except Exception as exc:
        payload["status"] = "FAILED"
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["duration_seconds"] = round(time.perf_counter() - started, 4)
        payload["finished_at"] = _utcnow()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    os.replace(tmp, out)
    return 0 if payload.get("status") == "COMPLETED" else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Isolated CORVUS experiment worker")
    parser.add_argument("--target", required=True)
    parser.add_argument("--mode", default="quick", choices=["quick", "standard", "deep", "full"])
    parser.add_argument("--output", required=True)
    parser.add_argument("--scan-id", default=str(uuid.uuid4()))
    args = parser.parse_args(argv)
    return run_worker(args.target, args.mode, args.output, args.scan_id)


if __name__ == "__main__":
    sys.exit(main())
