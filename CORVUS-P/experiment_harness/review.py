"""File-based human review workflow for the automated ground-truth experiment.

Only explicit human reviewer decisions are stored.  The harness never creates
an AI reviewer, invents a reviewer id, or marks a human decision on its own.
Every decision is immutable: a second decision by the same reviewer/role for
the same scenario is stored under a new serial number instead of overwriting
the previous file.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Union

from .config import atomic_write_json, ensure_experiment_layout, utc_now_iso

REVIEW_LABELS = ("CONFIRMED", "REJECTED", "INCONCLUSIVE", "ABSTAIN")
REVIEW_ROLES = ("reviewer_a", "reviewer_b", "adjudicator")
ADJUDICATION_PENDING = "ADJUDICATION_PENDING"

# Obvious non-human/AI reviewer identifiers are refused.  This cannot prove a
# human is behind an id; it only blocks accidental automated labelling.
_NON_HUMAN_ID_RE = re.compile(
    r"^\s*(ai|bot|model|automated|auto|fake|dummy|llm|chatgpt|gpt|claude|gemini|qwen|deepseek)(?:[-_ .].*)?$",
    re.IGNORECASE,
)


class ReviewError(ValueError):
    """Raised for invalid, automated, or conflicting human review actions."""


def validate_reviewer_id(reviewer_id: str) -> str:
    rid = str(reviewer_id or "").strip()
    if len(rid) < 2 or len(rid) > 120:
        raise ReviewError("reviewer_id must be an explicit human identifier (2-120 characters)")
    if _NON_HUMAN_ID_RE.match(rid):
        raise ReviewError(f"reviewer_id {rid!r} looks automated/AI; human reviewers only")
    return rid


def _safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(value or "unknown"))[:120] or "unknown"


def _decision_dir(root: Union[str, Path]) -> Path:
    return Path(root) / "reviews" / "decisions"


def _adjudication_dir(root: Union[str, Path]) -> Path:
    return Path(root) / "reviews" / "adjudications"


def _case_path(root: Union[str, Path], scenario_id: str) -> Path:
    return Path(root) / "reviews" / "cases" / f"{_safe(scenario_id)}.json"


def _queue_path(root: Union[str, Path]) -> Path:
    return Path(root) / "reviews" / "sampling_queue.json"


def _read_decisions(root: Union[str, Path], scenario_id: Optional[str] = None) -> List[Dict[str, Any]]:
    base = _decision_dir(root)
    decisions: List[Dict[str, Any]] = []
    if not base.is_dir():
        return decisions
    paths: Iterable[Path]
    if scenario_id:
        folder = base / _safe(scenario_id)
        paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    else:
        paths = sorted(base.rglob("*.json"))
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            decisions.append(data)
    return decisions


def _read_adjudications(root: Union[str, Path], scenario_id: Optional[str] = None) -> List[Dict[str, Any]]:
    base = _adjudication_dir(root)
    records: List[Dict[str, Any]] = []
    if not base.is_dir():
        return records
    if scenario_id:
        folder = base / _safe(scenario_id)
        paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    else:
        paths = sorted(base.rglob("*.json"))
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            records.append(data)
    return records


def _latest_by_reviewer(decisions: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    latest: Dict[str, Dict[str, Any]] = {}
    for item in sorted(decisions, key=lambda d: str(d.get("submitted_at") or "")):
        role = item.get("role")
        reviewer = item.get("reviewer_id")
        if role in ("reviewer_a", "reviewer_b") and reviewer:
            latest[f"{role}:{reviewer}"] = item
    return latest


def _role_decisions(decisions: Iterable[Dict[str, Any]], role: str) -> List[Dict[str, Any]]:
    return [d for d in decisions if d.get("role") == role]


def _immutable_write(folder: Path, base_name: str, payload: Dict[str, Any]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    candidate = folder / f"{base_name}.json"
    serial = 1
    while candidate.exists():
        candidate = folder / f"{base_name}.{serial}.json"
        serial += 1
    atomic_write_json(candidate, payload)
    return candidate


def build_blinded_case(
    scenario: Dict[str, Any],
    oracle_result: Optional[Dict[str, Any]],
    evidence_entries: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build a case file for independent review.

    The blinded case intentionally omits oracle label/status/reason and all
    scanner/CORVUS results so reviewer A/B judge the scenario and raw evidence
    without being anchored by the oracle or scanner verdict.  The oracle
    result and scanner outcomes remain linked separately in the experiment
    state for the audit trail and adjudication.
    """
    sid = scenario["scenario_id"]
    safe_evidence = []
    for entry in evidence_entries:
        if entry.get("scenario_id") != sid:
            continue
        safe_evidence.append(
            {
                "evidence_id": entry.get("evidence_id"),
                "evidence_type": entry.get("evidence_type"),
                "capture_status": entry.get("capture_status"),
                "sha256": entry.get("sha256"),
                "file_path": entry.get("file_path"),
                "normalized_path": entry.get("normalized_path"),
                "capture_method": entry.get("capture_method"),
                "reason": entry.get("reason"),
            }
        )
    return {
        "schema": "corvus-automated-ground-truth-blinded-case/1.0",
        "scenario_id": sid,
        "application": scenario.get("application"),
        "vulnerability_category": scenario.get("vulnerability_category"),
        "target_endpoint": scenario.get("target_endpoint"),
        "http_method": scenario.get("http_method"),
        "parameter": scenario.get("parameter"),
        "initial_application_state": scenario.get("initial_application_state"),
        "expected_state": scenario.get("expected_state"),
        "expected_design": scenario.get("expected_design"),
        "oracle_type": scenario.get("oracle_type"),
        "required_evidence": scenario.get("required_evidence") or [],
        "evidence": safe_evidence,
        "blinding": {
            "oracle_label_hidden": True,
            "scanner_results_hidden": True,
            "corvus_results_hidden": True,
            "random_forest_hidden": True,
        },
        "oracle_result_present_for_audit": oracle_result is not None,
    }


def _sampling_score(scenario_id: str, seed: str) -> float:
    digest = hashlib.sha256(f"{seed}:{scenario_id}".encode("utf-8")).hexdigest()
    return int(digest[:12], 16) / float(16 ** 12)


def build_sampling_queue(
    root: Union[str, Path],
    scenarios: Sequence[Dict[str, Any]],
    oracle_results: Sequence[Dict[str, Any]],
    *,
    sample_fraction: float = 0.1,
    seed: str = "corvus-agt-review-v1",
    evidence_entries: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Create a deterministic audit/sampling queue.

    * every non-binary/inconclusive/oracle-error oracle result is queued;
    * every conflict between reviewer A and B is queued;
    * binary CONFIRMED/REJECTED results still enter a deterministic sample so
      all automated oracle decisions have an auditable trail.
    """
    root_p = ensure_experiment_layout(root)
    result_by_sid = {r.get("scenario_id"): r for r in oracle_results if r.get("scenario_id")}
    evidence = list(evidence_entries or [])
    queue: List[Dict[str, Any]] = []
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        result = result_by_sid.get(sid)
        label = (result or {}).get("ground_truth_label")
        oracle_status = (result or {}).get("oracle_status")
        reasons: List[str] = []
        if result is None:
            reasons.append("ORACLE_NOT_RUN")
        elif oracle_status == "ORACLE_ERROR":
            reasons.append("ORACLE_ERROR")
        elif label in ("LIKELY", "INCONCLUSIVE") or oracle_status == "INCONCLUSIVE":
            reasons.append("ORACLE_NON_BINARY")
        state = compute_review_state(root_p, sid)
        if state.get("conflict"):
            reasons.append("REVIEWER_CONFLICT")
        if result is not None and label in ("CONFIRMED", "REJECTED") and oracle_status == "VERIFIED":
            if _sampling_score(sid, seed) < max(0.0, min(1.0, float(sample_fraction))):
                reasons.append("DETERMINISTIC_AUDIT_SAMPLE")
        if not reasons:
            continue
        queue.append(
            {
                "scenario_id": sid,
                "application": scenario.get("application"),
                "vulnerability_category": scenario.get("vulnerability_category"),
                "reasons": reasons,
                "oracle_label": label,
                "oracle_status": oracle_status,
                "review_state": state.get("status"),
                "required_human_reviewers": ["reviewer_a", "reviewer_b"],
            }
        )
    queue.sort(key=lambda q: (q["application"] or "", q["scenario_id"]))
    payload = {
        "schema": "corvus-automated-ground-truth-review-queue/1.0",
        "generated_at": utc_now_iso(),
        "seed": seed,
        "sample_fraction": max(0.0, min(1.0, float(sample_fraction))),
        "count": len(queue),
        "items": queue,
        "note": (
            "Queue entries are pending until explicit human reviewer decisions are submitted. "
            "The harness never auto-fills reviewer decisions and never uses AI reviewers."
        ),
    }
    atomic_write_json(_queue_path(root_p), payload)
    return payload


def ensure_review_cases(
    root: Union[str, Path],
    scenarios: Sequence[Dict[str, Any]],
    oracle_results: Sequence[Dict[str, Any]],
    *,
    evidence_entries: Optional[Sequence[Dict[str, Any]]] = None,
) -> int:
    """Write blinded case files for every scenario (existing cases preserved)."""
    root_p = ensure_experiment_layout(root)
    result_by_sid = {r.get("scenario_id"): r for r in oracle_results if r.get("scenario_id")}
    evidence = list(evidence_entries or [])
    created = 0
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        case_path = _case_path(root_p, sid)
        if case_path.exists():
            continue
        payload = build_blinded_case(scenario, result_by_sid.get(sid), evidence)
        atomic_write_json(case_path, payload)
        created += 1
    return created


def submit_review(
    root: Union[str, Path],
    *,
    scenario_id: str,
    reviewer_id: str,
    role: str,
    decision: str,
    rationale: str = "",
    evidence_refs: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    if role not in ("reviewer_a", "reviewer_b"):
        raise ReviewError("submit_review accepts only reviewer_a or reviewer_b; adjudication uses submit_adjudication")
    rid = validate_reviewer_id(reviewer_id)
    label = str(decision or "").strip().upper()
    if label not in REVIEW_LABELS:
        raise ReviewError(f"invalid review decision {decision!r}")
    if not str(scenario_id or "").strip():
        raise ReviewError("scenario_id is required")
    root_p = ensure_experiment_layout(root)
    payload = {
        "schema": "corvus-automated-ground-truth-review-decision/1.0",
        "scenario_id": scenario_id,
        "reviewer_id": rid,
        "role": role,
        "decision": label,
        "rationale": str(rationale or ""),
        "evidence_refs": list(evidence_refs or []),
        "submitted_at": utc_now_iso(),
        "human_attestation": True,
        "immutable": True,
    }
    folder = _decision_dir(root_p) / _safe(scenario_id)
    path = _immutable_write(folder, f"{_safe(role)}__{_safe(rid)}", payload)
    payload["decision_file"] = path.resolve().relative_to(root_p.resolve()).as_posix()
    return payload


def submit_adjudication(
    root: Union[str, Path],
    *,
    scenario_id: str,
    adjudicator_id: str,
    decision: str,
    rationale: str = "",
    evidence_refs: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Resolve a reviewer A/B conflict with a distinct human adjudicator."""
    aid = validate_reviewer_id(adjudicator_id)
    label = str(decision or "").strip().upper()
    if label not in REVIEW_LABELS:
        raise ReviewError(f"invalid adjudication decision {decision!r}")
    root_p = ensure_experiment_layout(root)
    decisions = _read_decisions(root_p, scenario_id)
    a = _role_decisions(decisions, "reviewer_a")
    b = _role_decisions(decisions, "reviewer_b")
    if not a or not b:
        raise ReviewError("adjudication requires both reviewer_a and reviewer_b decisions")
    a_latest = sorted(a, key=lambda d: str(d.get("submitted_at") or ""))[-1]
    b_latest = sorted(b, key=lambda d: str(d.get("submitted_at") or ""))[-1]
    if a_latest.get("decision") == b_latest.get("decision"):
        raise ReviewError("no conflict to adjudicate: reviewer A and B decisions agree")
    if aid in {a_latest.get("reviewer_id"), b_latest.get("reviewer_id")}:
        raise ReviewError("adjudicator must be distinct from reviewer A and reviewer B")
    payload = {
        "schema": "corvus-automated-ground-truth-adjudication/1.0",
        "scenario_id": scenario_id,
        "adjudicator_id": aid,
        "role": "adjudicator",
        "decision": label,
        "rationale": str(rationale or ""),
        "evidence_refs": list(evidence_refs or []),
        "submitted_at": utc_now_iso(),
        "human_attestation": True,
        "immutable": True,
        "resolves_conflict": {
            "reviewer_a": a_latest.get("reviewer_id"),
            "reviewer_b": b_latest.get("reviewer_id"),
        },
    }
    folder = _adjudication_dir(root_p) / _safe(scenario_id)
    path = _immutable_write(folder, f"adjudicator__{_safe(aid)}", payload)
    payload["adjudication_file"] = path.resolve().relative_to(root_p.resolve()).as_posix()
    return payload


def compute_review_state(root: Union[str, Path], scenario_id: str) -> Dict[str, Any]:
    root_p = Path(root)
    decisions = _read_decisions(root_p, scenario_id)
    a_list = _role_decisions(decisions, "reviewer_a")
    b_list = _role_decisions(decisions, "reviewer_b")
    a_latest = sorted(a_list, key=lambda d: str(d.get("submitted_at") or ""))[-1] if a_list else None
    b_latest = sorted(b_list, key=lambda d: str(d.get("submitted_at") or ""))[-1] if b_list else None
    a_dec = a_latest.get("decision") if a_latest else None
    b_dec = b_latest.get("decision") if b_latest else None
    conflict = bool(a_dec and b_dec and a_dec != b_dec)
    adjudications = _read_adjudications(root_p, scenario_id)
    adj_latest = sorted(adjudications, key=lambda d: str(d.get("submitted_at") or ""))[-1] if adjudications else None
    final_label: Optional[str] = None
    status = "PENDING"
    if a_dec and b_dec and a_dec == b_dec:
        final_label = a_dec
        status = "RESOLVED"
    elif conflict:
        status = ADJUDICATION_PENDING
        if adj_latest and adj_latest.get("decision"):
            # Only accept an adjudication whose adjudicator is distinct.
            adjudicator = adj_latest.get("adjudicator_id")
            if adjudicator and adjudicator not in {a_latest.get("reviewer_id"), b_latest.get("reviewer_id")}:
                final_label = adj_latest.get("decision")
                status = "RESOLVED"
    elif a_dec or b_dec:
        status = "AWAITING_SECOND_REVIEWER"
    return {
        "scenario_id": scenario_id,
        "status": status,
        "conflict": conflict,
        "adjudication_pending": bool(conflict and not final_label),
        "final_label": final_label,
        "reviewers": {
            "reviewer_a": {
                "reviewer_id": a_latest.get("reviewer_id") if a_latest else None,
                "decision": a_dec,
                "submitted_at": a_latest.get("submitted_at") if a_latest else None,
            },
            "reviewer_b": {
                "reviewer_id": b_latest.get("reviewer_id") if b_latest else None,
                "decision": b_dec,
                "submitted_at": b_latest.get("submitted_at") if b_latest else None,
            },
            "adjudicator": {
                "adjudicator_id": adj_latest.get("adjudicator_id") if adj_latest else None,
                "decision": adj_latest.get("decision") if adj_latest else None,
                "submitted_at": adj_latest.get("submitted_at") if adj_latest else None,
            },
        },
        "decision_files": [
            d.get("decision_file") for d in (a_latest, b_latest) if d and d.get("decision_file")
        ],
        "adjudication_file": adj_latest.get("adjudication_file") if adj_latest else None,
    }


def collect_reviews(
    root: Union[str, Path],
    scenario_ids: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Return review states, decisions, and agreement statistics."""
    root_p = Path(root)
    decisions = _read_decisions(root_p)
    sids = sorted(set(scenario_ids or []) | {str(d.get("scenario_id")) for d in decisions if d.get("scenario_id")})
    states = {sid: compute_review_state(root_p, sid) for sid in sids}
    queue: Dict[str, Any] = {"count": 0, "items": []}
    q_path = _queue_path(root_p)
    if q_path.is_file():
        try:
            q = json.loads(q_path.read_text(encoding="utf-8"))
            queue = {"count": q.get("count", len(q.get("items", []))), "items": q.get("items", [])}
        except Exception:
            pass
    both = 0
    agree = 0
    conflicts = 0
    pending = 0
    resolved = 0
    labels_a: List[str] = []
    labels_b: List[str] = []
    for state in states.values():
        st = state["status"]
        if st == "RESOLVED":
            resolved += 1
        if st == ADJUDICATION_PENDING:
            pending += 1
        if state["conflict"]:
            conflicts += 1
        ra = state["reviewers"]["reviewer_a"]["decision"]
        rb = state["reviewers"]["reviewer_b"]["decision"]
        if ra and rb:
            both += 1
            labels_a.append(ra)
            labels_b.append(rb)
            if ra == rb:
                agree += 1
    return {
        "schema": "corvus-automated-ground-truth-review-summary/1.0",
        "generated_at": utc_now_iso(),
        "decision_count": len(decisions),
        "scenario_count": len(states),
        "both_reviewers_completed": both,
        "agreement_count": agree,
        "conflict_count": conflicts,
        "adjudication_pending_count": pending,
        "resolved_count": resolved,
        "states": states,
        "sampling_queue": queue,
        "note": "Only explicit human decisions are counted; no AI or synthetic reviewers are used.",
    }
