"""Execution lock and resumable checkpoint state for one experiment root.

Raw evidence is immutable; this module only manages mutable orchestration
state.  Previous attempt files are never overwritten.  A second experiment on
the same dataset root is refused by an atomic lock file.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from .config import HARNESS_VERSION, atomic_write_json, ensure_experiment_layout, utc_now_iso


class ExecutionLockError(RuntimeError):
    """Raised when another experiment already holds the dataset execution lock."""


class ExperimentLock:
    """Cross-platform exclusive lock based on atomic file creation."""

    def __init__(self, state_dir: Path):
        self.lock_path = Path(state_dir) / "experiment.lock"
        self.owner = uuid.uuid4().hex
        self._acquired = False

    def acquire(self) -> "ExperimentLock":
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                holder = self.lock_path.read_text(encoding="utf-8")
            except OSError:
                holder = "(unreadable lock file)"
            raise ExecutionLockError(
                f"experiment lock already held at {self.lock_path}: {holder.strip()}"
            )
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "owner": self.owner,
                        "pid": os.getpid(),
                        "acquired_at": utc_now_iso(),
                    }
                )
            )
        self._acquired = True
        return self

    def release(self) -> None:
        if not self._acquired:
            return
        try:
            try:
                current = json.loads(self.lock_path.read_text(encoding="utf-8"))
            except Exception:
                current = {}
            if current.get("owner") == self.owner:
                self.lock_path.unlink(missing_ok=True)
        finally:
            self._acquired = False

    def __enter__(self) -> "ExperimentLock":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def _new_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"RUN-{stamp}-{uuid.uuid4().hex[:8]}"


class ExperimentState:
    """Persistent checkpoint for the automated experiment."""

    SCHEMA = "corvus-automated-ground-truth-state/1.0"

    def __init__(self, root: Path, *, fresh: bool = False, run_id: Optional[str] = None):
        self.root = ensure_experiment_layout(root)
        self.state_path = self.root / "state" / "experiment_state.json"
        ensure_experiment_layout(self.root)
        if self.state_path.exists() and not fresh:
            self.data = json.loads(self.state_path.read_text(encoding="utf-8"))
            self._validate()
        else:
            if self.state_path.exists() and fresh:
                history = self.root / "state" / "history"
                history.mkdir(parents=True, exist_ok=True)
                old_run = "unknown"
                try:
                    old_run = json.loads(self.state_path.read_text(encoding="utf-8")).get("experiment_run_id", "unknown")
                except Exception:
                    pass
                archive = history / f"experiment_state_{old_run}_{uuid.uuid4().hex[:6]}.json"
                archive.write_text(self.state_path.read_text(encoding="utf-8"), encoding="utf-8")
            self.data = {
                "schema": self.SCHEMA,
                "harness_version": HARNESS_VERSION,
                "experiment_run_id": run_id or _new_run_id(),
                "created_at": utc_now_iso(),
                "updated_at": utc_now_iso(),
                "phases": {},
                "oracle_scenarios": {},
                "evidence_phase": {},
                "baseline_runs": {},
                "corvus_runs": {},
                "environment": None,
                "evaluation": None,
                "export": None,
                "catalog_path": None,
                "catalog_sha256": None,
                "scenario_filter": {},
                "history": [],
            }
            self.save()

    def _validate(self) -> None:
        if not isinstance(self.data, dict) or self.data.get("schema") != self.SCHEMA:
            raise ValueError("unsupported or corrupted experiment state schema")
        self.data.setdefault("phases", {})
        self.data.setdefault("oracle_scenarios", {})
        self.data.setdefault("baseline_runs", {})
        self.data.setdefault("corvus_runs", {})
        self.data.setdefault("history", [])

    @property
    def run_id(self) -> str:
        return self.data["experiment_run_id"]

    def save(self) -> None:
        self.data["updated_at"] = utc_now_iso()
        atomic_write_json(self.state_path, self.data)

    def set_phase(self, phase: str, status: str, detail: Optional[Dict[str, Any]] = None) -> None:
        entry = {
            "status": status,
            "updated_at": utc_now_iso(),
            "detail": detail or {},
        }
        self.data["phases"][phase] = entry
        self.save()

    def phase_status(self, phase: str) -> Optional[str]:
        return (self.data["phases"].get(phase) or {}).get("status")

    def add_history_event(self, kind: str, payload: Dict[str, Any]) -> None:
        self.data.setdefault("history", []).append(
            {"kind": kind, "at": utc_now_iso(), "payload": payload}
        )
        self.save()

    # ---- oracle scenario checkpoints -----------------------------------
    def scenario_done(self, scenario_id: str) -> bool:
        entry = self.data["oracle_scenarios"].get(scenario_id) or {}
        return entry.get("status") == "COMPLETED"

    def scenario_entry(self, scenario_id: str) -> Optional[Dict[str, Any]]:
        return self.data["oracle_scenarios"].get(scenario_id)

    def attempt_path(self, scenario_id: str, attempt_id: Optional[str] = None) -> Path:
        attempt = attempt_id or self.run_id
        return self.root / "ground_truth" / "attempts" / attempt / f"{scenario_id}.json"

    def record_scenario_attempt(
        self,
        scenario_id: str,
        result: Dict[str, Any],
        *,
        attempt_id: Optional[str] = None,
    ) -> Path:
        """Persist one scenario attempt without overwriting an existing attempt.

        If the same attempt id already exists for the scenario, a suffix is
        added so the old file stays byte-for-byte intact.
        """
        path = self.attempt_path(scenario_id, attempt_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            serial = 1
            while True:
                candidate = path.with_name(f"{scenario_id}.attempt{serial}.json")
                if not candidate.exists():
                    path = candidate
                    break
                serial += 1
        payload = dict(result)
        payload.setdefault("scenario_id", scenario_id)
        payload.setdefault("experiment_run_id", self.run_id)
        payload.setdefault("recorded_at", utc_now_iso())
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        rel = str(path.relative_to(self.root)).replace("\\", "/")
        entry = {
            "status": "COMPLETED" if payload.get("oracle_status") != "ORACLE_ERROR" else "ORACLE_ERROR",
            "ground_truth_label": payload.get("ground_truth_label"),
            "oracle_status": payload.get("oracle_status"),
            "result_path": rel,
            "attempt_id": path.parent.name,
            "updated_at": utc_now_iso(),
        }
        self.data["oracle_scenarios"][scenario_id] = entry
        self.save()
        return path

    def set_scenario_unavailable(self, scenario_id: str, reason: str, status: str = "SKIPPED") -> None:
        self.data["oracle_scenarios"][scenario_id] = {
            "status": status,
            "reason": reason,
            "updated_at": utc_now_iso(),
        }
        self.save()

    def load_scenario_results(self) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for sid in sorted(self.data["oracle_scenarios"]):
            entry = self.data["oracle_scenarios"][sid]
            rel = entry.get("result_path")
            if not rel:
                continue
            path = self.root / rel
            if path.is_file():
                try:
                    results.append(json.loads(path.read_text(encoding="utf-8")))
                except Exception:
                    continue
        return results

    # ---- scanner results ------------------------------------------------
    def record_baseline_run(self, app: str, result: Dict[str, Any]) -> None:
        self.data["baseline_runs"][app] = {
            "run_id": result.get("run_id"),
            "status": result.get("status"),
            "result_path": result.get("result_path"),
            "updated_at": utc_now_iso(),
        }
        self.save()

    def record_corvus_run(self, app: str, result: Dict[str, Any]) -> None:
        self.data["corvus_runs"][app] = {
            "run_id": result.get("run_id"),
            "status": result.get("status"),
            "result_path": result.get("result_path"),
            "updated_at": utc_now_iso(),
        }
        self.save()

    def load_run_result(self, kind: str, app: str) -> Optional[Dict[str, Any]]:
        bucket = self.data["baseline_runs" if kind == "baseline" else "corvus_runs"]
        entry = bucket.get(app) or {}
        rel = entry.get("result_path")
        if not rel:
            return None
        path = self.root / rel
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None


def run_resumable(
    item_ids: Iterable[str],
    state: ExperimentState,
    execute: Callable[[str], Dict[str, Any]],
    *,
    on_skip: Optional[Callable[[str], None]] = None,
) -> Dict[str, int]:
    """Execute only items not already completed in the checkpoint.

    ``execute`` returns the oracle result dict; it is stored as a new attempt
    file and recorded in the state.  Existing attempts are never reopened or
    overwritten.  Returns summary counters.
    """
    stats = {"executed": 0, "skipped": 0, "failed": 0}
    for item_id in item_ids:
        if state.scenario_done(item_id):
            stats["skipped"] += 1
            if on_skip:
                on_skip(item_id)
            continue
        try:
            result = execute(item_id)
        except Exception as exc:  # caller decides whether TargetRejected is fatal
            result = {
                "scenario_id": item_id,
                "oracle_status": "ORACLE_ERROR",
                "ground_truth_label": "INCONCLUSIVE",
                "verification_method": "independent_oracle",
                "evidence_refs": [],
                "reason": f"oracle exception: {type(exc).__name__}: {exc}",
            }
            state.record_scenario_attempt(item_id, result)
            stats["failed"] += 1
            continue
        state.record_scenario_attempt(item_id, result)
        stats["executed"] += 1
    return stats
