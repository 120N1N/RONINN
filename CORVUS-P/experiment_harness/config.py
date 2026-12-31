"""Paths and small shared helpers for the automated ground-truth harness."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional, Union

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPERIMENT_ROOT = REPO_ROOT / "experiments" / "automated_ground_truth" / "CORVUS_EXPERIMENT"
DEFAULT_CATALOG_PATH = REPO_ROOT / "experiments" / "automated_ground_truth" / "scenario_catalog.json"
LAB_DIR = REPO_ROOT / "experiments" / "automated_ground_truth" / "lab"
LAB_COMPOSE_FILE = LAB_DIR / "docker-compose.yml"

APP_BASE_URL_ENV = {
    "juice-shop": "CORVUS_LAB_URL_JUICE_SHOP",
    "dvwa": "CORVUS_LAB_URL_DVWA",
}
DEFAULT_APP_BASE_URLS = {
    "juice-shop": "http://127.0.0.1:3000",
    "dvwa": "http://127.0.0.1:8081",
}

LAYOUT_DIRS = (
    "manifest",
    "scenarios",
    "ground_truth",
    "ground_truth/attempts",
    "evidence",
    "evidence/raw",
    "evidence/normalized",
    "scanner_results",
    "scanner_results/baseline",
    "scanner_results/corvus",
    "reviews",
    "reviews/decisions",
    "reviews/adjudications",
    "evaluation",
    "reports",
    "dataset",
    "state",
    "state/history",
    "logs",
)

HARNESS_VERSION = "automated-ground-truth-harness/1.0.0"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def experiment_root(path: Optional[Union[str, Path]] = None) -> Path:
    """Resolve the experiment directory.

    ``--root`` takes precedence, then ``CORVUS_EXPERIMENT_DIR``, then the
    repository default.  It is always kept separate from historical v7 data.
    """
    if path:
        return Path(path).expanduser().resolve()
    env = os.getenv("CORVUS_EXPERIMENT_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return DEFAULT_EXPERIMENT_ROOT.resolve()


def ensure_experiment_layout(root: Union[str, Path]) -> Path:
    root = Path(root)
    for rel in LAYOUT_DIRS:
        (root / rel).mkdir(parents=True, exist_ok=True)
    return root


def app_base_url(app: str, override: Optional[str] = None) -> str:
    if override:
        return override.rstrip("/")
    env_key = APP_BASE_URL_ENV.get(app)
    if env_key and os.getenv(env_key):
        return os.getenv(env_key, "").rstrip("/")
    return DEFAULT_APP_BASE_URLS[app]


def json_dumps(value: Any, *, indent: int = 2, sort_keys: bool = False) -> str:
    return json.dumps(value, ensure_ascii=False, indent=indent, sort_keys=sort_keys, default=str)


def atomic_write_text(path: Union[str, Path], text: str) -> Path:
    """Write a mutable derived file atomically (never used for raw evidence)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    return path


def atomic_write_json(path: Union[str, Path], value: Any, *, indent: int = 2) -> Path:
    return atomic_write_text(path, json.dumps(value, ensure_ascii=False, indent=indent, default=str) + "\n")


def write_jsonl(path: Union[str, Path], rows: Iterable[Any]) -> Path:
    lines = [json.dumps(row, ensure_ascii=False, default=str, sort_keys=True) for row in rows]
    return atomic_write_text(path, "\n".join(lines) + ("\n" if lines else ""))
