"""Versioned dataset exporter for the automated ground-truth experiment.

The exported dataset is separate from historical v7 data and from the Phase 10
HTTP validation experiment.  Historical findings are never read or merged.
Missing oracle/scanner/review data is represented as null/NOT_AVAILABLE, never
as fabricated rows or labels.
"""
from __future__ import annotations

import csv
import io
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Union

from .config import (
    HARNESS_VERSION,
    atomic_write_json,
    atomic_write_text,
    ensure_experiment_layout,
    utc_now_iso,
    write_jsonl,
)
from .evaluation_engine import canonicalize_oracle_results, match_findings_by_scenario
from .evidence_integrity import sha256_bytes, sha256_file

DATASET_SCHEMA = "corvus-automated-ground-truth-dataset/1.0"
DATASET_MANIFEST_SCHEMA = "corvus-automated-ground-truth-dataset-manifest/1.0"
DEFAULT_DATASET_VERSION = "1.0.0"
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")


class DatasetExportError(ValueError):
    pass


def _safe_version(version: Optional[str]) -> str:
    value = str(version or DEFAULT_DATASET_VERSION).strip()
    if not _VERSION_RE.match(value):
        raise DatasetExportError(f"invalid dataset version: {version!r}")
    return value


def _choose_version_dir(dataset_root: Path, version: str, overwrite: bool) -> tuple[str, Path]:
    candidate = version
    target = dataset_root / candidate
    if overwrite:
        return candidate, target
    serial = 2
    while target.exists():
        candidate = f"{version}-r{serial}"
        target = dataset_root / candidate
        serial += 1
    return candidate, target


def _run_findings(run: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not isinstance(run, dict):
        return []
    if isinstance(run.get("findings"), list):
        return [f for f in run["findings"] if isinstance(f, dict)]
    if isinstance(run.get("results"), list):
        return [f for f in run["results"] if isinstance(f, dict)]
    return []


def _finding_id(finding: Dict[str, Any]) -> str:
    for key in ("id", "finding_id", "fingerprint"):
        if finding.get(key):
            return str(finding[key])
    import hashlib

    blob = json.dumps(finding, sort_keys=True, ensure_ascii=False, default=str)
    return "F-" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def _corvus_statuses(findings: Sequence[Dict[str, Any]]) -> List[str]:
    from .evaluation_engine import _finding_validation_status

    return [_finding_validation_status(f) for f in findings]


def _corvus_decision(findings: Sequence[Dict[str, Any]]) -> tuple[Optional[bool], str]:
    from .evaluation_engine import _corvus_decision as decide

    prediction, decision, _ = decide(findings)
    return prediction, decision


def _review_state_for(reviews: Optional[Dict[str, Any]], sid: str) -> Dict[str, Any]:
    if not isinstance(reviews, dict):
        return {}
    states = reviews.get("states")
    if isinstance(states, dict):
        return states.get(sid) or {}
    return {}


def build_dataset_rows(
    scenarios: Sequence[Dict[str, Any]],
    oracle_results: Sequence[Dict[str, Any]],
    baseline_runs: Optional[Dict[str, Dict[str, Any]]],
    corvus_runs: Optional[Dict[str, Dict[str, Any]]],
    *,
    evidence_entries: Optional[Sequence[Dict[str, Any]]] = None,
    reviews: Optional[Dict[str, Any]] = None,
    dataset_version: str = DEFAULT_DATASET_VERSION,
) -> List[Dict[str, Any]]:
    scenarios = list(scenarios)
    canonical = canonicalize_oracle_results(oracle_results)["canonical"]
    entries = list(evidence_entries or [])
    evidence_by_sid: Dict[str, List[Dict[str, Any]]] = {}
    for entry in entries:
        sid = entry.get("scenario_id")
        if sid:
            evidence_by_sid.setdefault(str(sid), []).append(entry)

    baseline_by_sid: Optional[Dict[str, List[Dict[str, Any]]]] = None
    corvus_by_sid: Optional[Dict[str, List[Dict[str, Any]]]] = None

    def _combined(runs: Optional[Dict[str, Dict[str, Any]]]) -> tuple[Dict[str, List[Dict[str, Any]]], Dict[str, str]]:
        if not runs:
            return {}, {}
        combined: List[Dict[str, Any]] = []
        run_ids: Dict[str, str] = {}
        for app, run in runs.items():
            findings = _run_findings(run)
            if isinstance(run, dict) and run.get("run_id"):
                run_ids[str(app)] = str(run["run_id"])
            for f in findings:
                copy = dict(f)
                copy.setdefault("application", app)
                combined.append(copy)
        return match_findings_by_scenario(scenarios, combined), run_ids

    if baseline_runs:
        baseline_by_sid, baseline_run_ids = _combined(baseline_runs)
    else:
        baseline_by_sid, baseline_run_ids = {}, {}
    if corvus_runs:
        corvus_by_sid, corvus_run_ids = _combined(corvus_runs)
    else:
        corvus_by_sid, corvus_run_ids = {}, {}

    rows: List[Dict[str, Any]] = []
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        app = scenario.get("application")
        result = canonical.get(sid)
        findings_b = baseline_by_sid.get(sid) if baseline_by_sid else []
        findings_c = corvus_by_sid.get(sid) if corvus_by_sid else []
        has_baseline_run = app in baseline_run_ids
        has_corvus_run = app in corvus_run_ids
        baseline_detected: Optional[bool] = bool(findings_b) if has_baseline_run else None
        corvus_detected: Optional[bool] = bool(findings_c) if has_corvus_run else None
        corvus_decision: Optional[str] = None
        corvus_pred: Optional[bool] = None
        statuses: List[str] = []
        if has_corvus_run:
            corvus_pred, corvus_decision = _corvus_decision(findings_c)
            statuses = _corvus_statuses(findings_c)
        ev = evidence_by_sid.get(sid, [])
        ev_counts = Counter(str(e.get("capture_status") or "UNKNOWN") for e in ev)
        req = (result or {}).get("required_evidence") or {}
        evidence_sufficient = bool((result or {}).get("evidence_sufficient")) if result else None
        review = _review_state_for(reviews, sid)
        reviewers = review.get("reviewers") or {}
        final_label = review.get("final_label")
        oracle_label = (result or {}).get("ground_truth_label")
        oracle_status = (result or {}).get("oracle_status")
        row = {
            "dataset_version": dataset_version,
            "scenario_id": sid,
            "scenario_version": scenario.get("scenario_version"),
            "application": app,
            "vulnerability_category": scenario.get("vulnerability_category"),
            "target_endpoint": scenario.get("target_endpoint"),
            "http_method": scenario.get("http_method"),
            "parameter": scenario.get("parameter"),
            "expected_design": scenario.get("expected_design"),
            "execution_status": scenario.get("execution_status"),
            "oracle_status": oracle_status,
            "oracle_label": oracle_label,
            "oracle_reason": (result or {}).get("reason") if result else None,
            "evidence_sufficient": evidence_sufficient,
            "required_evidence_missing_json": json.dumps(req.get("missing", []), ensure_ascii=False) if result else None,
            "evidence_refs_json": json.dumps((result or {}).get("evidence_refs", []), ensure_ascii=False) if result else None,
            "evidence_entry_count": len(ev),
            "evidence_capture_status_counts_json": json.dumps(dict(ev_counts), sort_keys=True),
            "baseline_run_id": baseline_run_ids.get(str(app)) if has_baseline_run else None,
            "baseline_detected": baseline_detected,
            "baseline_finding_count": len(findings_b) if has_baseline_run else None,
            "baseline_finding_ids_json": json.dumps([_finding_id(f) for f in findings_b], ensure_ascii=False) if has_baseline_run else None,
            "corvus_run_id": corvus_run_ids.get(str(app)) if has_corvus_run else None,
            "corvus_detected": corvus_detected,
            "corvus_validation_statuses_json": json.dumps(statuses, ensure_ascii=False) if has_corvus_run else None,
            "corvus_decision": corvus_decision,
            "corvus_validation_prediction": corvus_pred,
            "corvus_finding_count": len(findings_c) if has_corvus_run else None,
            "corvus_finding_ids_json": json.dumps([_finding_id(f) for f in findings_c], ensure_ascii=False) if has_corvus_run else None,
            "review_status": review.get("status") if review else None,
            "reviewer_a_decision": (reviewers.get("reviewer_a") or {}).get("decision"),
            "reviewer_b_decision": (reviewers.get("reviewer_b") or {}).get("decision"),
            "adjudicator_decision": (reviewers.get("adjudicator") or {}).get("decision"),
            "adjudication_pending": review.get("adjudication_pending") if review else None,
            "final_human_label": final_label,
            "dataset_record_status": "AVAILABLE" if result is not None else "NOT_AVAILABLE",
        }
        rows.append(row)
    return rows


def _csv_text(rows: Sequence[Dict[str, Any]]) -> str:
    if not rows:
        return ""
    fieldnames = list(rows[0].keys())
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        clean = {}
        for key in fieldnames:
            value = row.get(key)
            if value is None:
                clean[key] = ""
            elif isinstance(value, bool):
                clean[key] = "true" if value else "false"
            elif isinstance(value, (list, dict)):
                clean[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
            else:
                clean[key] = value
        writer.writerow(clean)
    return buf.getvalue()


def _file_entry(path: Path, root: Path) -> Dict[str, Any]:
    return {
        "path": path.resolve().relative_to(root.resolve()).as_posix(),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
    }


def export_dataset(
    root: Union[str, Path],
    *,
    scenarios: Sequence[Dict[str, Any]],
    oracle_results: Sequence[Dict[str, Any]],
    baseline_runs: Optional[Dict[str, Dict[str, Any]]] = None,
    corvus_runs: Optional[Dict[str, Dict[str, Any]]] = None,
    evidence_entries: Optional[Sequence[Dict[str, Any]]] = None,
    reviews: Optional[Dict[str, Any]] = None,
    environment_manifest: Optional[Dict[str, Any]] = None,
    catalog_sha256: Optional[str] = None,
    experiment_run_id: Optional[str] = None,
    version: Optional[str] = None,
    overwrite: bool = False,
) -> Dict[str, Any]:
    root_p = ensure_experiment_layout(root)
    base_version = _safe_version(version)
    dataset_version, out_dir = _choose_version_dir(root_p / "dataset", base_version, overwrite)
    out_dir.mkdir(parents=True, exist_ok=True)

    canonical_info = canonicalize_oracle_results(oracle_results)
    rows = build_dataset_rows(
        scenarios,
        oracle_results,
        baseline_runs,
        corvus_runs,
        evidence_entries=evidence_entries,
        reviews=reviews,
        dataset_version=dataset_version,
    )
    files: List[Path] = []
    catalog_payload = {
        "schema": "corvus-automated-ground-truth-dataset-scenarios/1.0",
        "dataset_version": dataset_version,
        "generated_at": utc_now_iso(),
        "scenario_count": len(scenarios),
        "scenarios": list(scenarios),
    }
    p = out_dir / "scenarios.json"
    atomic_write_json(p, catalog_payload)
    files.append(p)
    p = out_dir / "scenarios.jsonl"
    write_jsonl(p, scenarios)
    files.append(p)
    p = out_dir / "oracle_results.json"
    atomic_write_json(
        p,
        {
            "schema": "corvus-automated-ground-truth-dataset-oracle/1.0",
            "dataset_version": dataset_version,
            "duplicate_rows_collapsed": canonical_info["duplicate_rows_collapsed"],
            "excluded_conflicts": canonical_info["excluded_conflicts"],
            "results": list(canonical_info["canonical"].values()),
        },
    )
    files.append(p)
    p = out_dir / "ground_truth.jsonl"
    write_jsonl(p, rows)
    files.append(p)
    p = out_dir / "scanner_results_baseline.jsonl"
    write_jsonl(
        p,
        [
            {
                "dataset_version": dataset_version,
                "application": app,
                "run_id": (run or {}).get("run_id"),
                "status": (run or {}).get("status"),
                "finding_count": len(_run_findings(run)),
                "findings": _run_findings(run),
            }
            for app, run in (baseline_runs or {}).items()
        ],
    )
    files.append(p)
    p = out_dir / "scanner_results_corvus.jsonl"
    write_jsonl(
        p,
        [
            {
                "dataset_version": dataset_version,
                "application": app,
                "run_id": (run or {}).get("run_id"),
                "status": (run or {}).get("status"),
                "finding_count": len(_run_findings(run)),
                "findings": _run_findings(run),
            }
            for app, run in (corvus_runs or {}).items()
        ],
    )
    files.append(p)
    p = out_dir / "reviews.jsonl"
    review_states = (reviews or {}).get("states") if isinstance(reviews, dict) else None
    write_jsonl(
        p,
        [
            {"dataset_version": dataset_version, "scenario_id": sid, **state}
            for sid, state in sorted((review_states or {}).items())
        ],
    )
    files.append(p)
    p = out_dir / "dataset.csv"
    atomic_write_text(p, _csv_text(rows))
    files.append(p)
    p = out_dir / "dataset.jsonl"
    write_jsonl(p, rows)
    files.append(p)
    p = out_dir / "dataset.json"
    atomic_write_json(
        p,
        {
            "schema": DATASET_SCHEMA,
            "dataset_version": dataset_version,
            "generated_at": utc_now_iso(),
            "row_count": len(rows),
            "rows": rows,
        },
    )
    files.append(p)

    oracle_present = sum(1 for r in rows if r.get("dataset_record_status") == "AVAILABLE")
    if oracle_present == 0:
        data_status = "EMPTY"
    elif oracle_present < len(rows):
        data_status = "PARTIAL"
    else:
        data_status = "AVAILABLE"

    evidence_manifest_path = root_p / "manifest" / "evidence_manifest.json"
    evidence_manifest_sha = sha256_file(evidence_manifest_path) if evidence_manifest_path.is_file() else None
    env_manifest_path = root_p / "manifest" / "environment_manifest.json"
    if environment_manifest is not None:
        atomic_write_json(env_manifest_path, environment_manifest)
    env_manifest_sha = sha256_file(env_manifest_path) if env_manifest_path.is_file() else None

    file_entries = [_file_entry(path, root_p) for path in files]
    manifest = {
        "schema": DATASET_MANIFEST_SCHEMA,
        "generated_at": utc_now_iso(),
        "harness_version": HARNESS_VERSION,
        "dataset_version": dataset_version,
        "dataset_directory": out_dir.resolve().relative_to(root_p.resolve()).as_posix(),
        "status": data_status,
        "row_count": len(rows),
        "scenario_count": len(scenarios),
        "oracle_result_count": len(canonical_info["canonical"]),
        "oracle_available_row_count": oracle_present,
        "oracle_not_available_row_count": len(rows) - oracle_present,
        "baseline_run_count": len(baseline_runs or {}),
        "corvus_run_count": len(corvus_runs or {}),
        "review_decision_count": (reviews or {}).get("decision_count", 0) if isinstance(reviews, dict) else 0,
        "duplicate_rows_collapsed": canonical_info["duplicate_rows_collapsed"],
        "experiment_run_id": experiment_run_id,
        "catalog_sha256": catalog_sha256,
        "evidence_manifest": {
            "path": "manifest/evidence_manifest.json" if evidence_manifest_path.is_file() else None,
            "sha256": evidence_manifest_sha,
        },
        "environment_manifest": {
            "path": "manifest/environment_manifest.json" if env_manifest_path.is_file() else None,
            "sha256": env_manifest_sha,
        },
        "files": file_entries,
        "separate_from_historical": {
            "historical_v7_included": False,
            "phase10_http_experiment_included": False,
            "note": "Historical 44 findings and Phase 10 HTTP validation artifacts are never merged into this dataset.",
        },
        "format_notes": {
            "csv_null_encoding": "empty cell; use JSON/JSONL for exact null vs empty-string distinction",
            "jsonl_encoding": "one scenario row per line; list fields are JSON strings for CSV parity",
        },
    }
    manifest_path = root_p / "manifest" / "dataset_manifest.json"
    atomic_write_json(manifest_path, manifest)
    # A stable pointer to the most recent export, in addition to the versioned manifest.
    atomic_write_text(root_p / "dataset" / "latest_version.txt", dataset_version + "\n")
    return manifest


def load_dataset_rows(dataset_dir: Union[str, Path]) -> List[Dict[str, Any]]:
    path = Path(dataset_dir) / "dataset.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("rows") or [])
