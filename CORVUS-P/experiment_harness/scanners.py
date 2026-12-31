"""Baseline external-scanner runner for the automated ground-truth experiment.

Only allowlisted local-lab targets are scanned.  Commands are bounded and
non-destructive (low rate, no DoS/fuzzing template classes, no credential
attacks).  If a scanner binary is missing, that scanner is recorded as
``NOT_AVAILABLE`` with no stdout, finding, or evidence file fabricated.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from .allowlist import LabAllowlist, TargetRejected
from .config import HARNESS_VERSION, LAB_DIR, atomic_write_json, ensure_experiment_layout, utc_now_iso
from .evidence_capture import EvidenceCapture

try:
    from backend.utils.parser import Parser
except Exception:  # pragma: no cover
    Parser = None  # type: ignore

BASELINE_TOOLS = ("nuclei", "dalfox", "ffuf", "sqlmap", "loxs")


class BaselineRunner:
    def __init__(
        self,
        root: Path,
        allowlist: LabAllowlist,
        capture: EvidenceCapture,
        *,
        which: Optional[Callable[[str], Optional[str]]] = None,
        executor: Optional[Callable[..., Any]] = None,
        tool_timeout: int = 120,
        wordlist: Optional[Path] = None,
    ):
        self.root = ensure_experiment_layout(root)
        self.allowlist = allowlist
        self.capture = capture
        self._which = which or shutil.which
        self._executor = executor or subprocess.run
        self.tool_timeout = tool_timeout
        self.wordlist = Path(wordlist) if wordlist else LAB_DIR / "wordlists" / "baseline_paths.txt"

    def _tool_version(self, binary: str) -> Optional[str]:
        try:
            proc = self._executor([binary, "--version"], capture_output=True, text=True, timeout=10, check=False, shell=False)
            text = (getattr(proc, "stdout", "") or getattr(proc, "stderr", "") or "").strip()
            return text.splitlines()[0] if text else None
        except Exception:
            return None

    def build_command(self, tool: str, base_url: str, output_dir: Path) -> List[str]:
        """Return a bounded, non-destructive command for a baseline tool."""
        binary = self._which(tool) or tool
        if tool == "nuclei":
            return [
                binary, "-u", base_url, "-jsonl", "-silent",
                "-severity", "low,medium,high,critical",
                "-etags", "dos,fuzz,headless,intrusive,brute-force",
                "-timeout", "5", "-retries", "0", "-rate-limit", "20",
                "-max-host-error", "3", "-disable-update-check",
            ]
        if tool == "dalfox":
            return [
                binary, "url", base_url, "--silent", "--worker", "1",
                "--delay", "100", "--timeout", "10", "--retries", "0",
            ]
        if tool == "ffuf":
            out = output_dir / "ffuf.json"
            return [
                binary, "-u", base_url.rstrip("/") + "/FUZZ", "-w", str(self.wordlist),
                "-mc", "200,204,301,302,307,401,403", "-rate", "20", "-t", "2",
                "-timeout", "5", "-noninteractive", "-s", "-of", "json", "-o", str(out),
            ]
        if tool == "sqlmap":
            out = output_dir / "sqlmap"
            return [
                binary, "-u", base_url, "--batch", "--level=1", "--risk=1",
                "--timeout=5", "--retries=0", "--threads=1", "--smart",
                "--disable-coloring", "--output-dir", str(out),
            ]
        if tool == "loxs":
            return [binary, "-u", base_url]
        raise ValueError(f"unknown baseline tool: {tool}")

    def _parse(self, tool: str, output: str, base_url: str, output_dir: Path) -> List[Dict[str, Any]]:
        if Parser is None:
            return []
        if tool == "nuclei":
            return Parser.parse_nuclei(output or "")
        if tool == "dalfox":
            return Parser.parse_dalfox(output or "")
        if tool == "ffuf":
            ffuf_file = output_dir / "ffuf.json"
            if ffuf_file.is_file():
                return Parser.parse_ffuf_json(str(ffuf_file))
            return Parser.parse_ffuf_json(output or "")
        if tool == "sqlmap":
            return Parser.parse_sqlmap(output or "", endpoint=base_url)
        if tool == "loxs":
            return Parser.parse_loxs(output or "", base_url=base_url)
        return []

    def _run_tool(self, tool: str, app: str, base_url: str, run_id: str, output_dir: Path) -> Dict[str, Any]:
        started_at = utc_now_iso()
        binary = self._which(tool)
        if not binary:
            return {
                "tool": tool,
                "status": "NOT_AVAILABLE",
                "reason": f"scanner binary '{tool}' not found on PATH",
                "command": None,
                "executed": False,
                "findings": [],
                "evidence_ids": [],
            }
        command = self.build_command(tool, base_url, output_dir)
        version = self._tool_version(binary)
        started = time.perf_counter()
        try:
            proc = self._executor(
                command, capture_output=True, text=True, timeout=self.tool_timeout,
                check=False, shell=False, cwd=str(output_dir),
            )
            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
            exit_code = proc.returncode
            error = None
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            exit_code = None
            error = f"timeout after {self.tool_timeout}s"
        except Exception as exc:
            stdout = ""
            stderr = ""
            exit_code = None
            error = f"{type(exc).__name__}: {exc}"
        duration = round(time.perf_counter() - started, 4)

        # ffuf writes its JSON result to a file; treat that actual file content as tool output.
        if tool == "ffuf":
            ffuf_file = output_dir / "ffuf.json"
            if ffuf_file.is_file():
                try:
                    file_text = ffuf_file.read_text(encoding="utf-8", errors="replace")
                    if not stdout.strip():
                        stdout = file_text
                except Exception:
                    pass

        capture_result = self.capture.capture_scanner_output(
            run_id=run_id,
            tool_name=tool,
            stdout=stdout if (stdout or exit_code is not None) else None,
            stderr=stderr if (stderr or exit_code is not None) else None,
            exit_code=exit_code,
            command=command,
            tool_version=version,
            executed_at=started_at,
            duration_seconds=duration,
            extra_metadata={"application": app, "target": base_url, "error": error},
        )
        findings = self._parse(tool, stdout, base_url, output_dir) if error is None else []
        for finding in findings:
            finding.setdefault("application", app)
            finding.setdefault("source", tool)
        return {
            "tool": tool,
            "status": "COMPLETED" if error is None and exit_code == 0 else ("FAILED" if error or exit_code not in (0, 1) else "COMPLETED_WITH_FINDINGS_OR_WARNINGS"),
            "reason": error,
            "command": command,
            "tool_version": version,
            "executed": True,
            "exit_code": exit_code,
            "duration_seconds": duration,
            "stdout_sha256": capture_result.get("records", [{}])[0].get("sha256") if capture_result.get("records") else None,
            "evidence_ids": capture_result.get("evidence_ids", []),
            "finding_count": len(findings),
            "findings": findings,
            "started_at": started_at,
        }

    def run_app(self, app: str, base_url: str, *, run_id: Optional[str] = None) -> Dict[str, Any]:
        self.allowlist.check_url(base_url)
        run_id = run_id or f"BASE-{app}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
        output_dir = self.root / "logs" / "baseline" / run_id
        output_dir.mkdir(parents=True, exist_ok=True)
        started_at = utc_now_iso()
        tool_results: List[Dict[str, Any]] = []
        for tool in BASELINE_TOOLS:
            tool_results.append(self._run_tool(tool, app, base_url, run_id, output_dir))
        all_findings: List[Dict[str, Any]] = []
        for tr in tool_results:
            for finding in tr.get("findings", []):
                copy = dict(finding)
                copy["application"] = app
                copy["baseline_tool"] = tr["tool"]
                all_findings.append(copy)
        executed = [t for t in tool_results if t.get("executed")]
        unavailable = [t["tool"] for t in tool_results if t["status"] == "NOT_AVAILABLE"]
        failed = [t["tool"] for t in tool_results if t["status"] == "FAILED"]
        if not executed:
            status = "NOT_AVAILABLE"
        elif unavailable or failed:
            status = "PARTIAL"
        else:
            status = "COMPLETED"
        result = {
            "schema": "corvus-automated-ground-truth-baseline-run/1.0",
            "harness_version": HARNESS_VERSION,
            "run_id": run_id,
            "application": app,
            "target": base_url,
            "status": status,
            "started_at": started_at,
            "finished_at": utc_now_iso(),
            "scanner_tools": list(BASELINE_TOOLS),
            "executed_tool_count": len(executed),
            "unavailable_tools": unavailable,
            "failed_tools": failed,
            "tool_results": tool_results,
            "finding_count": len(all_findings),
            "findings": all_findings,
        }
        result_path = self.root / "scanner_results" / "baseline" / f"{run_id}.json"
        atomic_write_json(result_path, result)
        result["result_path"] = result_path.resolve().relative_to(self.root.resolve()).as_posix()
        return result
