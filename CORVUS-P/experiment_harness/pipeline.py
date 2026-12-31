"""One-command orchestration pipeline for the automated ground-truth experiment."""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .allowlist import LabAllowlist, TargetRejected
from .config import (
    DEFAULT_CATALOG_PATH,
    HARNESS_VERSION,
    app_base_url,
    atomic_write_json,
    atomic_write_text,
    ensure_experiment_layout,
    experiment_root,
    utc_now_iso,
)
from .corvus_adapter import CorvusRunner
from .dataset_exporter import export_dataset
from .evaluation_engine import evaluate_experiment, render_evaluation_markdown, write_evaluation
from .evidence_capture import EvidenceCapture
from .evidence_integrity import sha256_file, verify_evidence_scenario_links
from .lab import (
    LabCommandError,
    LabManager,
    LabUnavailable,
    check_http_health,
    compose_availability,
    preflight_environment,
    wait_for_health,
    write_environment_manifest,
)
from .oracle import IndependentOracle
from .review import build_sampling_queue, collect_reviews, ensure_review_cases
from .scanners import BaselineRunner
from .scenario_catalog import filter_scenarios, load_catalog
from .state import ExperimentLock, ExperimentState

MUTATING_MODES = ("preflight", "lab", "oracle", "capture", "baseline", "corvus", "evaluate", "export", "full")


def normalize_apps(apps: Any) -> List[str]:
    if apps is None:
        return ["both"]
    if isinstance(apps, str):
        parts = [p.strip().lower() for p in apps.split(",") if p.strip()]
    else:
        parts = [str(p).strip().lower() for p in apps]
    if not parts or "both" in parts:
        return ["both"]
    out: List[str] = []
    for part in parts:
        if part not in ("juice-shop", "dvwa"):
            raise ValueError(f"unsupported app: {part}")
        if part not in out:
            out.append(part)
    return out


def requested_app_names(selected: Sequence[Dict[str, Any]]) -> List[str]:
    names: List[str] = []
    for scenario in selected:
        app = scenario.get("application")
        if app and app not in names:
            names.append(app)
    return names


def _resolve_base_urls(apps: Sequence[str], overrides: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    urls: Dict[str, str] = {}
    for app in apps:
        urls[app] = app_base_url(app, (overrides or {}).get(app))
    return urls


def _allowlist_with(urls: Dict[str, str]) -> LabAllowlist:
    from urllib.parse import urlparse

    origins: List[str] = []
    for url in urls.values():
        parsed = urlparse(url)
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        origins.append(f"{parsed.scheme.lower()}://{(parsed.hostname or '').lower()}:{port}")
    return LabAllowlist.from_env(extra_origins=origins)


def _health_summary(urls: Dict[str, str], allowlist: LabAllowlist) -> Dict[str, Any]:
    apps = {app: check_http_health(url, allowlist) for app, url in urls.items()}
    return {
        "status": "HEALTHY" if apps and all(v.get("healthy") for v in apps.values()) else "UNHEALTHY",
        "apps": apps,
        "checked_at": utc_now_iso(),
    }


class ExperimentPipeline:
    def __init__(
        self,
        *,
        root: Optional[Path] = None,
        catalog_path: Optional[Path] = None,
        apps: Any = None,
        scenario_count: int = 100,
        fresh: bool = False,
        base_urls: Optional[Dict[str, str]] = None,
        corvus_mode: str = "quick",
        dataset_version: Optional[str] = None,
        overwrite_dataset: bool = False,
        review_sample_fraction: float = 0.1,
    ):
        self.root = experiment_root(root)
        self.catalog_path = Path(catalog_path).resolve() if catalog_path else DEFAULT_CATALOG_PATH.resolve()
        self.apps = normalize_apps(apps)
        self.scenario_count = int(scenario_count)
        self.fresh = bool(fresh)
        self.base_url_overrides = {k: v.rstrip("/") for k, v in (base_urls or {}).items()}
        self.corvus_mode = corvus_mode
        self.dataset_version = dataset_version
        self.overwrite_dataset = overwrite_dataset
        self.review_sample_fraction = review_sample_fraction
        self.catalog: Optional[Dict[str, Any]] = None
        self.selected: List[Dict[str, Any]] = []
        self.state: Optional[ExperimentState] = None
        self._lock: Optional[ExperimentLock] = None

    # ---- setup -----------------------------------------------------------
    def _load_selection(self) -> None:
        self.catalog = load_catalog(self.catalog_path, validate_counts=False)
        self.selected = filter_scenarios(
            self.catalog, apps=self.apps, scenario_count=self.scenario_count
        )
        if not self.selected:
            raise ValueError("scenario filter selected no scenarios")

    def _urls(self) -> Dict[str, str]:
        return _resolve_base_urls(requested_app_names(self.selected), self.base_url_overrides)

    def _capture(self) -> EvidenceCapture:
        return EvidenceCapture(self.root)

    def _phase_detail(self) -> Dict[str, Any]:
        assert self.state is not None
        return self.state.data

    # ---- preflight -------------------------------------------------------
    def run_preflight(self) -> Dict[str, Any]:
        env = preflight_environment()
        write_environment_manifest(self.root, env)
        self.state.data["environment"] = env
        self.state.data["catalog_path"] = str(self.catalog_path)
        self.state.data["catalog_sha256"] = sha256_file(self.catalog_path)
        self.state.data["scenario_filter"] = {
            "apps": self.apps,
            "scenario_count": self.scenario_count,
            "selected_count": len(self.selected),
        }
        self.state.save()
        self.state.set_phase(
            "preflight", "COMPLETED",
            {"environment_status": env["status"], "blockers": env["blockers"], "secrets_recorded": False},
        )
        return {"status": "COMPLETED", "environment_status": env["status"], "blockers": env["blockers"]}

    # ---- lab -------------------------------------------------------------
    def run_lab(self) -> Dict[str, Any]:
        docker = compose_availability()
        if not docker.get("available"):
            detail = {"status": "BLOCKED", "reason": docker.get("reason"), "docker": docker}
            self.state.set_phase("lab", "BLOCKED", detail)
            return detail
        urls = self._urls()
        allowlist = _allowlist_with(urls)
        manager = LabManager()
        try:
            config = manager.config_check()
            if config.get("status") != "VALID":
                detail = {"status": "FAILED", "stage": "config", "config": config}
                self.state.set_phase("lab", "FAILED", detail)
                return detail
            up = manager.up(wait=True)
            health = wait_for_health(urls, allowlist, attempts=30, delay=2.0)
            status = "COMPLETED" if health.get("status") == "HEALTHY" else "FAILED"
            detail = {"status": status, "docker": docker, "config": config, "up": up, "health": health}
            self.state.set_phase("lab", status, detail)
            return detail
        except LabUnavailable as exc:
            detail = {"status": "BLOCKED", "reason": str(exc), "docker": docker}
            self.state.set_phase("lab", "BLOCKED", detail)
            return detail
        except LabCommandError as exc:
            detail = {"status": "FAILED", "reason": str(exc), "docker": docker}
            self.state.set_phase("lab", "FAILED", detail)
            return detail

    # ---- oracle ----------------------------------------------------------
    def _oracle_blocked(self, health: Dict[str, Any], phase: str = "oracle") -> Dict[str, Any]:
        detail = {
            "status": "BLOCKED",
            "reason": "local lab health check failed; oracle/scanners are not run against an unhealthy or unreachable lab",
            "health": health,
        }
        self.state.set_phase(phase, "BLOCKED", detail)
        return detail

    def run_oracle(self) -> Dict[str, Any]:
        urls = self._urls()
        allowlist = _allowlist_with(urls)
        health = _health_summary(urls, allowlist)
        if health["status"] != "HEALTHY":
            return self._oracle_blocked(health)
        capture = self._capture()
        oracle = IndependentOracle(allowlist, capture, base_urls=urls)
        stats = {"executed": 0, "skipped": 0, "oracle_error": 0, "unsupported": 0, "labels": Counter(), "statuses": Counter()}
        try:
            for scenario in self.selected:
                sid = scenario["scenario_id"]
                if scenario.get("execution_status") != "DEFINED":
                    if not self.state.data["oracle_scenarios"].get(sid):
                        self.state.set_scenario_unavailable(
                            sid, scenario.get("unsupported_reason") or "unsupported scenario", status="UNSUPPORTED"
                        )
                    stats["unsupported"] += 1
                    continue
                if self.state.scenario_done(sid):
                    stats["skipped"] += 1
                    continue
                try:
                    result = oracle.verify_scenario(scenario, urls.get(scenario["application"]))
                except TargetRejected:
                    raise
                except Exception as exc:
                    result = {
                        "scenario_id": sid,
                        "application": scenario.get("application"),
                        "vulnerability_category": scenario.get("vulnerability_category"),
                        "oracle_status": "ORACLE_ERROR",
                        "ground_truth_label": "INCONCLUSIVE",
                        "verification_method": "independent_oracle",
                        "evidence_refs": [],
                        "reason": f"oracle exception: {type(exc).__name__}: {exc}",
                        "details": {},
                        "evidence_independence": {
                            "uses_scanner_output": False,
                            "uses_random_forest": False,
                            "uses_corvus_validation": False,
                            "uses_severity": False,
                        },
                        "evidence_sufficient": False,
                    }
                path = self.state.record_scenario_attempt(sid, result)
                rel = path.resolve().relative_to(self.root.resolve()).as_posix()
                capture.link_oracle_result(sid, rel, result.get("ground_truth_label"))
                stats["executed"] += 1
                stats["labels"][str(result.get("ground_truth_label"))] += 1
                stats["statuses"][str(result.get("oracle_status"))] += 1
                if result.get("oracle_status") == "ORACLE_ERROR":
                    stats["oracle_error"] += 1
                self.state.add_history_event("oracle_scenario", {"scenario_id": sid, "label": result.get("ground_truth_label"), "oracle_status": result.get("oracle_status")})
        except TargetRejected as exc:
            detail = {"status": "FAILED", "reason": f"safety allowlist violation: {exc}", "stats": _jsonable(stats)}
            self.state.set_phase("oracle", "FAILED", detail)
            raise
        status = "COMPLETED"
        if stats["executed"] > 0 and stats["oracle_error"] == stats["executed"]:
            status = "FAILED"
        elif stats["oracle_error"] > 0:
            status = "PARTIAL"
        detail = {"status": status, "stats": _jsonable(stats), "apps": requested_app_names(self.selected)}
        self.state.set_phase("oracle", status, detail)
        return detail

    # ---- evidence capture verification -----------------------------------
    def run_capture(self) -> Dict[str, Any]:
        capture = self._capture()
        results = self.state.load_scenario_results()
        linked = 0
        for sid, entry in self.state.data.get("oracle_scenarios", {}).items():
            rel = entry.get("result_path")
            if rel:
                result = next((r for r in results if r.get("scenario_id") == sid), None)
                if result is not None:
                    linked += capture.link_oracle_result(sid, rel, result.get("ground_truth_label"))
        verification = capture.verify()
        store = capture.verify_store()
        links = verify_evidence_scenario_links(capture.entries, [s["scenario_id"] for s in self.selected])
        summary = {
            "schema": "corvus-automated-ground-truth-evidence-verification/1.0",
            "generated_at": utc_now_iso(),
            "manifest_verification": verification,
            "store_verification": store,
            "scenario_links": links,
            "status_counts": capture.status_counts(),
            "oracle_evidence_links_updated": linked,
        }
        atomic_write_json(self.root / "manifest" / "evidence_verification.json", summary)
        # Review cases and sampling queue are prepared from the captured evidence.
        reviews = self._prepare_reviews()
        summary["sampling_queue_count"] = reviews.get("sampling_queue", {}).get("count", 0)
        if verification.get("status") == "NOT_AVAILABLE":
            status = "NOT_AVAILABLE"
        elif verification.get("status") == "VERIFIED" and links.get("status") == "VERIFIED":
            status = "COMPLETED"
        else:
            status = "FAILED"
        detail = {"status": status, "verification": verification, "store": store, "links": links, "status_counts": summary["status_counts"]}
        self.state.set_phase("capture", status, detail)
        return detail

    def _prepare_reviews(self) -> Dict[str, Any]:
        capture = self._capture()
        results = self.state.load_scenario_results()
        ensure_review_cases(self.root, self.selected, results, evidence_entries=capture.entries)
        build_sampling_queue(
            self.root, self.selected, results,
            sample_fraction=self.review_sample_fraction,
            evidence_entries=capture.entries,
        )
        return collect_reviews(self.root, [s["scenario_id"] for s in self.selected])

    # ---- baseline --------------------------------------------------------
    def _load_runs(self, kind: str) -> Dict[str, Dict[str, Any]]:
        runs: Dict[str, Dict[str, Any]] = {}
        for app in requested_app_names(self.selected):
            run = self.state.load_run_result(kind, app)
            if run is not None:
                runs[app] = run
        return runs

    def run_baseline(self) -> Dict[str, Any]:
        urls = self._urls()
        allowlist = _allowlist_with(urls)
        health = _health_summary(urls, allowlist)
        if health["status"] != "HEALTHY":
            return self._oracle_blocked(health, phase="baseline")
        capture = self._capture()
        runner = BaselineRunner(self.root, allowlist, capture)
        app_results: Dict[str, Any] = {}
        statuses: List[str] = []
        for app in requested_app_names(self.selected):
            result = runner.run_app(app, urls[app])
            self.state.record_baseline_run(app, result)
            app_results[app] = {"run_id": result.get("run_id"), "status": result.get("status"), "finding_count": result.get("finding_count"), "unavailable_tools": result.get("unavailable_tools"), "failed_tools": result.get("failed_tools")}
            statuses.append(str(result.get("status")))
            self.state.add_history_event("baseline_run", app_results[app])
        if not statuses or all(s == "NOT_AVAILABLE" for s in statuses):
            phase_status = "NOT_AVAILABLE"
        elif all(s == "COMPLETED" for s in statuses):
            phase_status = "COMPLETED"
        elif any(s == "FAILED" for s in statuses) and all(s == "FAILED" for s in statuses):
            phase_status = "FAILED"
        else:
            phase_status = "PARTIAL"
        detail = {"status": phase_status, "apps": app_results}
        self.state.set_phase("baseline", phase_status, detail)
        return detail

    # ---- corvus ----------------------------------------------------------
    def run_corvus(self) -> Dict[str, Any]:
        urls = self._urls()
        allowlist = _allowlist_with(urls)
        health = _health_summary(urls, allowlist)
        if health["status"] != "HEALTHY":
            return self._oracle_blocked(health, phase="corvus")
        capture = self._capture()
        runner = CorvusRunner(self.root, allowlist, capture)
        app_results: Dict[str, Any] = {}
        statuses: List[str] = []
        for app in requested_app_names(self.selected):
            try:
                result = runner.run_app(app, urls[app], mode=self.corvus_mode)
            except TargetRejected as exc:
                detail = {"status": "FAILED", "reason": f"safety allowlist violation: {exc}"}
                self.state.set_phase("corvus", "FAILED", detail)
                raise
            self.state.record_corvus_run(app, result)
            app_results[app] = {"run_id": result.get("run_id"), "status": result.get("status"), "finding_count": result.get("finding_count"), "validation_status_counts": result.get("validation_status_counts"), "worker_error": result.get("worker_error")}
            statuses.append(str(result.get("status")))
            self.state.add_history_event("corvus_run", app_results[app])
        if statuses and all(s == "COMPLETED" for s in statuses):
            phase_status = "COMPLETED"
        elif statuses and all(s == "FAILED" for s in statuses):
            phase_status = "FAILED"
        elif any(s == "COMPLETED" for s in statuses):
            phase_status = "PARTIAL"
        else:
            phase_status = "FAILED"
        detail = {"status": phase_status, "apps": app_results}
        self.state.set_phase("corvus", phase_status, detail)
        return detail

    # ---- evaluate --------------------------------------------------------
    def run_evaluate(self) -> Dict[str, Any]:
        capture = self._capture()
        reviews = self._prepare_reviews()
        results = self.state.load_scenario_results()
        evaluation = evaluate_experiment(
            self.selected,
            results,
            self._load_runs("baseline"),
            self._load_runs("corvus"),
            manifest_entries=capture.entries,
            experiment_root=self.root,
            reviews=reviews,
        )
        path = write_evaluation(self.root, evaluation)
        report_path = self.root / "evaluation" / "evaluation_report.md"
        atomic_write_text(report_path, render_evaluation_markdown(evaluation))
        self.state.data["evaluation"] = {
            "status": evaluation["status"],
            "evaluation_path": path.resolve().relative_to(self.root.resolve()).as_posix(),
            "report_path": report_path.resolve().relative_to(self.root.resolve()).as_posix(),
            "generated_at": evaluation["generated_at"],
            "eligible_binary_scenarios": evaluation["sections"]["A_dataset_coverage"]["eligible_binary_scenarios"],
        }
        self.state.save()
        phase_status = "NOT_AVAILABLE" if evaluation["status"] == "NOT_AVAILABLE" else "COMPLETED"
        detail = {"status": phase_status, "evaluation_status": evaluation["status"], "evaluation_path": self.state.data["evaluation"]["evaluation_path"]}
        self.state.set_phase("evaluate", phase_status, detail)
        return detail

    # ---- export ----------------------------------------------------------
    def run_export(self) -> Dict[str, Any]:
        capture = self._capture()
        reviews = self._prepare_reviews()
        results = self.state.load_scenario_results()
        environment = self.state.data.get("environment")
        if environment is None:
            env_path = self.root / "manifest" / "environment_manifest.json"
            if env_path.is_file():
                try:
                    environment = json.loads(env_path.read_text(encoding="utf-8"))
                except Exception:
                    environment = None
        manifest = export_dataset(
            self.root,
            scenarios=self.selected,
            oracle_results=results,
            baseline_runs=self._load_runs("baseline"),
            corvus_runs=self._load_runs("corvus"),
            evidence_entries=capture.entries,
            reviews=reviews,
            environment_manifest=environment,
            catalog_sha256=sha256_file(self.catalog_path),
            experiment_run_id=self.state.run_id,
            version=self.dataset_version,
            overwrite=self.overwrite_dataset,
        )
        self.state.data["export"] = {
            "dataset_version": manifest["dataset_version"],
            "dataset_directory": manifest["dataset_directory"],
            "status": manifest["status"],
            "row_count": manifest["row_count"],
            "oracle_available_row_count": manifest["oracle_available_row_count"],
            "generated_at": manifest["generated_at"],
        }
        self.state.save()
        detail = {"status": "COMPLETED", "dataset_status": manifest["status"], "dataset_version": manifest["dataset_version"], "dataset_directory": manifest["dataset_directory"], "row_count": manifest["row_count"]}
        self.state.set_phase("export", "COMPLETED", detail)
        return detail

    # ---- report ----------------------------------------------------------
    def _write_final_report(self) -> Dict[str, Any]:
        data = self.state.data
        phases = data.get("phases", {})
        formula = {
            "schema": "corvus-automated-ground-truth-run-report/1.0",
            "generated_at": utc_now_iso(),
            "harness_version": HARNESS_VERSION,
            "experiment_run_id": self.state.run_id,
            "root": str(self.root),
            "apps": self.apps,
            "scenario_count": self.scenario_count,
            "selected_scenarios": len(self.selected),
            "phases": {k: v.get("status") for k, v in phases.items()},
            "environment_status": (data.get("environment") or {}).get("status"),
            "environment_blockers": (data.get("environment") or {}).get("blockers", []),
            "oracle_scenarios_recorded": len(data.get("oracle_scenarios", {})),
            "evaluation": data.get("evaluation"),
            "export": data.get("export"),
            "note": "Statuses reflect actual execution in this environment; BLOCKED/NOT_AVAILABLE are never replaced with fabricated success.",
        }
        atomic_write_json(self.root / "reports" / "run_summary.json", formula)
        lines = [
            "# Automated Ground-Truth Experiment Run Report",
            "",
            f"- Generated: {formula['generated_at']}",
            f"- Experiment run: `{formula['experiment_run_id']}`",
            f"- Harness: `{HARNESS_VERSION}`",
            f"- Apps: {', '.join(self.apps)}",
            f"- Scenario count requested: {self.scenario_count} (selected: {len(self.selected)})",
            f"- Environment status: `{formula['environment_status']}`",
            f"- Environment blockers: {', '.join(formula['environment_blockers']) or 'none'}",
            "",
            "## Phase statuses",
        ]
        for name, status in formula["phases"].items():
            lines.append(f"- `{name}`: `{status}`")
        lines.extend([
            "",
            "## Evaluation and export",
            f"- Evaluation: `{json.dumps(formula['evaluation'])}`",
            f"- Export: `{json.dumps(formula['export'])}`",
            "",
            "## Honest limitations",
            "- BLOCKED phases mean the environment lacked the prerequisite (for example Docker or scanner binaries).",
            "- NOT_AVAILABLE metrics mean no eligible data exists; values are null, not zero.",
            "- No ground-truth labels, evidence hashes, or scanner results are fabricated by this report.",
            "",
        ])
        atomic_write_text(self.root / "reports" / "final_report.md", "\n".join(lines))
        return formula

    # ---- execution -------------------------------------------------------
    def _run_mode(self, mode: str) -> Dict[str, Any]:
        if mode == "preflight":
            return self.run_preflight()
        if mode == "lab":
            return self.run_lab()
        if mode == "oracle":
            return self.run_oracle()
        if mode == "capture":
            return self.run_capture()
        if mode == "baseline":
            return self.run_baseline()
        if mode == "corvus":
            return self.run_corvus()
        if mode == "evaluate":
            return self.run_evaluate()
        if mode == "export":
            return self.run_export()
        if mode == "full":
            out: Dict[str, Any] = {}
            for phase in ("preflight", "lab", "oracle", "capture", "baseline", "corvus", "evaluate", "export"):
                out[phase] = self._run_mode(phase)
            return out
        raise ValueError(f"unsupported mode: {mode}")

    def run(self, mode: str = "full") -> Dict[str, Any]:
        if mode not in MUTATING_MODES:
            raise ValueError(f"unsupported mode: {mode}")
        ensure_experiment_layout(self.root)
        self._lock = ExperimentLock(self.root / "state")
        self._lock.acquire()
        try:
            self._load_selection()
            self.state = ExperimentState(self.root, fresh=self.fresh)
            self.state.data.setdefault("catalog_path", str(self.catalog_path))
            if not self.state.data.get("catalog_sha256"):
                self.state.data["catalog_sha256"] = sha256_file(self.catalog_path)
            self.state.data["scenario_filter"] = {
                "apps": self.apps,
                "scenario_count": self.scenario_count,
                "selected_count": len(self.selected),
            }
            self.state.save()
            result = self._run_mode(mode)
            summary = self._write_final_report()
            return {
                "status": "COMPLETED",
                "mode": mode,
                "experiment_run_id": self.state.run_id,
                "root": str(self.root),
                "apps": self.apps,
                "selected_scenarios": len(self.selected),
                "result": result,
                "summary": summary,
            }
        finally:
            self._lock.release()
            self._lock = None


def _jsonable(value: Any) -> Any:
    if isinstance(value, Counter):
        return dict(value)
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def run_pipeline(mode: str = "full", **kwargs: Any) -> Dict[str, Any]:
    return ExperimentPipeline(**kwargs).run(mode)
