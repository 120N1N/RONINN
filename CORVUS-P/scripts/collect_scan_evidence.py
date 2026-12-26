#!/usr/bin/env python3
"""Export read-only evidence bundle for one or more CORVUS scans.

The collector never modifies the database or tools_output. It writes:
  - scan.json        : all scan columns (JSON columns parsed)
  - findings.json    : normalized findings array
  - logs.txt         : one log line per row
  - tools_output/    : copy of tools_output/<scan_id> (optional)
  - manifest.json    : collection metadata, summary, SHA-256 of every file

Examples:
  python scripts/collect_scan_evidence.py --scan-id <uuid> --out evidence
  python scripts/collect_scan_evidence.py --sqlite CORVUSTEST/corvus_red.db --limit 3
  # inside the Docker api container (PostgreSQL DATABASE_URL already set):
  python scripts/collect_scan_evidence.py --latest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
JSON_COLUMNS = ("config_snapshot", "findings", "tool_outputs", "recon", "ai_summary", "logs")
SCAN_FIELDS = (
    "id",
    "target",
    "target_hash",
    "mode",
    "status",
    "progress",
    "current_step",
    "findings",
    "tool_outputs",
    "recon",
    "ai_summary",
    "logs",
    "created_at",
    "last_scan_at",
    "finished_at",
    "duration_seconds",
    "parent_scan_id",
    "config_snapshot",
)


def redact_db_url(url: str) -> str:
    return re.sub(r"(://[^:/@]+):[^@/]+@", r"\1:***@", url or "")


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _maybe_json(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in "[{":
            try:
                return json.loads(stripped)
            except json.JSONDecodeError:
                return value
    return value


def _sqlite_path_from_url(db_url: str) -> str:
    prefix = "sqlite:///"
    if not db_url.startswith(prefix):
        raise ValueError(f"Unsupported sqlite URL: {db_url}")
    return db_url[len(prefix):]


def fetch_scans(
    db_url: Optional[str] = None,
    sqlite_path: Optional[str] = None,
    scan_id: Optional[str] = None,
    limit: int = 1,
) -> List[Dict[str, Any]]:
    """Fetch scan rows read-only. Supports SQLite file paths and SQLAlchemy URLs."""
    if sqlite_path is None and db_url:
        if db_url.startswith("sqlite:///"):
            sqlite_path = _sqlite_path_from_url(db_url)
        elif db_url.startswith("sqlite:"):
            sqlite_path = db_url.split("sqlite:", 1)[1].lstrip("/")
    if sqlite_path:
        path = Path(sqlite_path)
        if not path.is_file():
            raise FileNotFoundError(f"SQLite DB not found: {path}")
        uri = "file:" + path.resolve().as_posix() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            if scan_id:
                rows = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM scans ORDER BY created_at DESC LIMIT ?", (int(limit),)
                ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    if not db_url:
        raise ValueError("No database configured; pass --sqlite PATH or --db-url URL")
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:  # pragma: no cover - project deps include SQLAlchemy
        raise RuntimeError("SQLAlchemy is required for non-SQLite databases") from exc
    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            if scan_id:
                result = conn.execute(text("SELECT * FROM scans WHERE id = :sid"), {"sid": scan_id})
            else:
                result = conn.execute(
                    text("SELECT * FROM scans ORDER BY created_at DESC LIMIT :lim"), {"lim": int(limit)}
                )
            return [dict(row._mapping) for row in result]
    finally:
        engine.dispose()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_output_dir(out_root: Path, scan_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", str(scan_id))
    candidate = out_root / f"scan_{safe}"
    if candidate.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidate = out_root / f"scan_{safe}_{stamp}"
    return candidate


def collect_evidence(
    out_root: Path,
    db_url: Optional[str] = None,
    sqlite_path: Optional[str] = None,
    scan_id: Optional[str] = None,
    limit: int = 1,
    tools_output_root: Optional[Path] = None,
    copy_tool_files: bool = True,
) -> List[Dict[str, Any]]:
    tools_output_root = Path(tools_output_root) if tools_output_root else ROOT / "tools_output"
    rows = fetch_scans(db_url=db_url, sqlite_path=sqlite_path, scan_id=scan_id, limit=limit)
    if not rows:
        target = f"scan_id={scan_id}" if scan_id else "latest scans"
        raise LookupError(f"No scans found for {target}")

    manifests: List[Dict[str, Any]] = []
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    for row in rows:
        sid = str(row.get("id"))
        run_dir = _resolve_output_dir(out_root, sid)
        run_dir.mkdir(parents=True, exist_ok=False)

        normalized: Dict[str, Any] = {}
        for key, value in row.items():
            normalized[key] = _maybe_json(value) if key in JSON_COLUMNS else value
        normalized = json.loads(json.dumps(normalized, default=_json_default))

        (run_dir / "scan.json").write_text(
            json.dumps(normalized, indent=2, ensure_ascii=False, default=_json_default) + "\n",
            encoding="utf-8",
        )
        findings = normalized.get("findings") or []
        (run_dir / "findings.json").write_text(
            json.dumps(findings, indent=2, ensure_ascii=False, default=_json_default) + "\n",
            encoding="utf-8",
        )
        logs = normalized.get("logs") or []
        if not isinstance(logs, list):
            logs = [logs]
        (run_dir / "logs.txt").write_text(
            "\n".join(str(line) for line in logs) + ("\n" if logs else ""), encoding="utf-8"
        )

        copied_tool_files: List[str] = []
        source_tools = tools_output_root / sid
        if copy_tool_files and source_tools.is_dir():
            dest_tools = run_dir / "tools_output"
            shutil.copytree(source_tools, dest_tools)
            copied_tool_files = sorted(
                str(p.relative_to(run_dir)).replace("\\", "/")
                for p in dest_tools.rglob("*")
                if p.is_file()
            )

        files = []
        manifest_path = run_dir / "manifest.json"
        for path in sorted(run_dir.rglob("*")):
            if not path.is_file() or path == manifest_path:
                continue
            files.append({
                "path": str(path.relative_to(run_dir)).replace("\\", "/"),
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            })

        manifest = {
            "collected_at_utc": datetime.now(timezone.utc).isoformat(),
            "scan_id": sid,
            "source": {
                "database": redact_db_url(db_url) if db_url else (
                    f"sqlite:{Path(sqlite_path).resolve()}" if sqlite_path else "sqlite"
                ),
                "tools_output_dir": str(source_tools) if source_tools.is_dir() else None,
                "read_only": True,
            },
            "scan_summary": {
                "target": normalized.get("target"),
                "mode": normalized.get("mode"),
                "status": normalized.get("status"),
                "progress": normalized.get("progress"),
                "created_at": normalized.get("created_at"),
                "finished_at": normalized.get("finished_at"),
                "duration_seconds": normalized.get("duration_seconds"),
                "findings_count": len(findings) if isinstance(findings, list) else None,
                "logs_count": len(logs),
                "tool_outputs": normalized.get("tool_outputs"),
            },
            "copied_tool_files": copied_tool_files,
            "files": files + [{
                "path": "manifest.json",
                "bytes": None,
                "sha256": None,
            }],
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifests.append({"run_dir": str(run_dir), "manifest": manifest})
    return manifests


def _resolve_cli_db(args) -> Tuple[Optional[str], Optional[str]]:
    if args.sqlite:
        return None, args.sqlite
    if args.db_url:
        return args.db_url, None
    env_url = os.environ.get("DATABASE_URL")
    if env_url:
        return env_url, None
    env_file = Path(args.env_file)
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.strip()
            if line.startswith("DATABASE_URL="):
                return line.split("=", 1)[1].strip().strip('"').strip("'"), None
    return None, None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--scan-id", default=None, help="collect one specific scan id")
    group.add_argument("--latest", action="store_true", help="collect the latest scan(s) (default)")
    parser.add_argument("--limit", type=int, default=1, help="number of latest scans to collect")
    parser.add_argument("--db-url", default=None, help="SQLAlchemy database URL")
    parser.add_argument("--sqlite", default=None, help="path to a SQLite database file (read-only)")
    parser.add_argument("--env-file", default=str(ROOT / ".env"))
    parser.add_argument("--tools-output", default=str(ROOT / "tools_output"))
    parser.add_argument("--out", type=Path, default=ROOT / "evidence")
    parser.add_argument("--no-tool-files", action="store_true")
    args = parser.parse_args(argv)

    db_url, sqlite_path = _resolve_cli_db(args)
    if not db_url and not sqlite_path:
        print(
            "ERROR: database tidak diketahui. Pakai --sqlite PATH atau --db-url URL "
            "(atau set DATABASE_URL / isi .env).",
            file=sys.stderr,
        )
        return 2
    try:
        results = collect_evidence(
            out_root=args.out,
            db_url=db_url,
            sqlite_path=sqlite_path,
            scan_id=args.scan_id,
            limit=args.limit,
            tools_output_root=Path(args.tools_output),
            copy_tool_files=not args.no_tool_files,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if db_url and not sqlite_path:
            print(
                "Petunjuk: di host Windows tanpa PostgreSQL aktif, pakai "
                "--sqlite CORVUSTEST/corvus_red.db; atau jalankan skrip di dalam container api.",
                file=sys.stderr,
            )
        return 1

    for item in results:
        m = item["manifest"]
        s = m["scan_summary"]
        print(f"Evidence : {item['run_dir']}")
        print(
            f"Scan     : {m['scan_id']} | status={s['status']} | mode={s['mode']} | "
            f"target={s['target']}"
        )
        print(
            f"Summary  : findings={s['findings_count']} logs={s['logs_count']} "
            f"duration_seconds={s['duration_seconds']}"
        )
        print(f"Files    : {len(m['files'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
