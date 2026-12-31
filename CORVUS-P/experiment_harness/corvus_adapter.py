"""CORVUS adapter for the automated ground-truth experiment.

The adapter runs the real ``Orchestrator.run_scan`` pipeline in an isolated
subprocess worker with a controlled SQLite database, blank LLM keys, and an
explicit exact-origin lab allowlist.  Tests may inject ``worker_runner`` to
exercise the adapter without launching the full pipeline.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

from .config import HARNESS_VERSION, REPO_ROOT, atomic_write_json, ensure_experiment_layout, utc_now_iso
from .evidence_capture import EvidenceCapture

BLANKED_ENV_KEYS = (
    "QWEN_API_KEY", "RIVER_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "GROQ_API_KEY",
    "CLOUDFLARE_TUNNEL_TOKEN",
)
WORKER_JWT_SECRET = "experiment-corvus-worker-jwt-secret-only-not-production"


def _origin(url: str) -> str:
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    port = parsed.port or (443 if scheme == "https" else 80)
    return f"{scheme}://{(parsed.hostname or '').lower()}:{port}"


class CorvusRunner:
    def __init__(
        self,
        root: Path,
        allowlist,
        capture: EvidenceCapture,
        *,
        python_executable: Optional[str] = None,
        worker_runner: Optional[Callable[..., Dict[str, Any]]] = None,
        timeout: int = 420,
    ):
        self.root = ensure_experiment_layout(root)
        self.allowlist = allowlist
        self.capture = capture
        self.python_executable = python_executable or sys.executable
        self._worker_runner = worker_runner
        self.timeout = timeout

    def _worker_env(self, base_url: str, db_path: Path) -> Dict[str, str]:
        env = dict(os.environ)
        for key in BLANKED_ENV_KEYS:
            env[key] = ""
        env.update(
            {
                "APP_ENV": "test",
                "DATABASE_URL": "sqlite:///" + db_path.as_posix(),
                "JWT_SECRET": WORKER_JWT_SECRET,
                "CORVUS_ALLOWED_LAB_TARGETS": _origin(base_url),
                "PYTHONPATH": str(REPO_ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""),
                "PYTHONIOENCODING": "utf-8",
            }
        )
        return env

    def _default_worker(self, *, target: str, mode: str, run_id: str, output_path: Path, db_path: Path, env: Dict[str, str]) -> Dict[str, Any]:
        command = [
            self.python_executable, "-m", "experiment_harness.corvus_worker",
            "--target", target, "--mode", mode, "--output", str(output_path),
        ]
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command, capture_output=True, text=True, timeout=self.timeout,
                check=False, shell=False, cwd=str(REPO_ROOT), env=env,
            )
            stdout, stderr, exit_code = proc.stdout or "", proc.stderr or "", proc.returncode
            timeout_error = None
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            exit_code = None
            timeout_error = f"worker timeout after {self.timeout}s"
        duration = round(time.perf_counter() - started, 4)
        result: Dict[str, Any] = {}
        if output_path.is_file():
            try:
                result = json.loads(output_path.read_text(encoding="utf-8"))
            except Exception as exc:
                timeout_error = timeout_error or f"worker output unreadable: {type(exc).__name__}: {exc}"
        result.setdefault("status", "FAILED")
        if timeout_error:
            result["status"] = "FAILED"
            result["error"] = timeout_error
        result["_process"] = {"stdout": stdout, "stderr": stderr, "exit_code": exit_code, "duration_seconds": duration}
        return result

    def run_app(self, app: str, base_url: str, *, mode: str = "quick", run_id: Optional[str] = None) -> Dict[str, Any]:
        self.allowlist.check_url(base_url)
        if mode not in ("quick", "standard", "deep", "full"):
            raise ValueError(f"unsupported CORVUS mode: {mode}")
        run_id = run_id or f"CORVUS-{app}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
        started_at = utc_now_iso()
        db_path = self.root / "state" / "corvus_worker" / f"{run_id}.sqlite"
        output_path = self.root / "logs" / "corvus" / f"{run_id}.worker.json"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        env = self._worker_env(base_url, db_path)
        started = time.perf_counter()
        if self._worker_runner is not None:
            raw = self._worker_runner(
                target=base_url, mode=mode, run_id=run_id,
                output_path=output_path, db_path=db_path, env=env,
            )
            if not isinstance(raw, dict):
                raise TypeError("worker_runner must return a result dict")
            raw = dict(raw)
        else:
            raw = self._default_worker(
                target=base_url, mode=mode, run_id=run_id,
                output_path=output_path, db_path=db_path, env=env,
            )
        process = raw.pop("_process", None) or {}
        duration = round(time.perf_counter() - started, 4)
        stdout = process.get("stdout")
        stderr = process.get("stderr")
        exit_code = process.get("exit_code")
        evidence_ids: List[str] = []
        if stdout is not None or stderr is not None:
            captured = self.capture.capture_scanner_output(
                run_id=run_id, tool_name="corvus_worker",
                stdout=stdout, stderr=stderr, exit_code=exit_code,
                command=["corvus_worker", "--target", base_url, "--mode", mode],
                tool_version=f"corvus-worker/{HARNESS_VERSION}",
                executed_at=started_at, duration_seconds=duration,
                extra_metadata={"application": app, "target": base_url},
            )
            evidence_ids = captured.get("evidence_ids", [])
        status = str(raw.get("status") or "FAILED")
        if status not in ("COMPLETED", "FAILED", "BLOCKED"):
            status = "FAILED"
        findings = raw.get("findings")
        if not isinstance(findings, list):
            findings = []
        normalized_findings: List[Dict[str, Any]] = []
        for finding in findings:
            if isinstance(finding, dict):
                copy = dict(finding)
                copy["application"] = app
                normalized_findings.append(copy)
        validation_counts = Counter(
            str(f.get("validation_status") or "UNVALIDATED") for f in normalized_findings
        )
        tool_outputs = raw.get("tool_outputs") if isinstance(raw.get("tool_outputs"), dict) else {}
        result = {
            "schema": "corvus-automated-ground-truth-corvus-run/1.0",
            "harness_version": HARNESS_VERSION,
            "run_id": run_id,
            "application": app,
            "target": base_url,
            "mode": mode,
            "status": status,
            "started_at": started_at,
            "finished_at": utc_now_iso(),
            "duration_seconds": duration,
            "worker_exit_code": exit_code,
            "worker_error": raw.get("error"),
            "worker_output_path": output_path.resolve().relative_to(self.root.resolve()).as_posix() if output_path.is_file() else None,
            "worker_evidence_ids": evidence_ids,
            "finding_count": len(normalized_findings),
            "validation_status_counts": dict(validation_counts),
            "findings": normalized_findings,
            "tool_output_keys": sorted(str(k) for k in tool_outputs.keys()),
            "scanner_reconciliation": tool_outputs.get("scanner_reconciliation"),
            "llm_credentials_blanked": True,
        }
        result_path = self.root / "scanner_results" / "corvus" / f"{run_id}.json"
        atomic_write_json(result_path, result)
        result["result_path"] = result_path.resolve().relative_to(self.root.resolve()).as_posix()
        return result
