"""Independent reviewer workflow and ground-truth labels.

Ground-truth labels are restricted to ``CONFIRMED``, ``REJECTED``, ``LIKELY``
and ``INCONCLUSIVE``.  The deterministic scanner validator and Random Forest
advisory output are stored elsewhere and are never treated as reviewer labels.

Rules implemented here:
* reviewer decisions are independent per authenticated reviewer;
* one reviewer alone results in ``SINGLE_REVIEW_PENDING_SECOND_REVIEW`` and no
  ground-truth label;
* a reviewer cannot adjudicate their own decision;
* superseding a decision keeps the prior version (no destructive update);
* disagreements remain explicit until an independent adjudicator resolves them.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

GROUND_TRUTH_LABELS = ("CONFIRMED", "REJECTED", "LIKELY", "INCONCLUSIVE")
REVIEW_STATUSES = {
    "NO_REVIEW": "NO_REVIEW",
    "SINGLE": "SINGLE_REVIEW_PENDING_SECOND_REVIEW",
    "AGREEMENT": "TWO_REVIEWERS_AGREEMENT",
    "DISAGREEMENT": "TWO_REVIEWERS_DISAGREEMENT_PENDING_ADJUDICATION",
    "ADJUDICATED": "ADJUDICATED",
}


class ReviewError(ValueError):
    pass


class IndependenceError(ReviewError):
    pass


def normalize_ground_truth_label(label: Any) -> str:
    value = str(label or "").strip().upper()
    if value not in GROUND_TRUTH_LABELS:
        raise ReviewError(
            f"invalid ground-truth label {label!r}; allowed: {', '.join(GROUND_TRUTH_LABELS)}"
        )
    return value


def _decision_dict(d: Any) -> Dict[str, Any]:
    return {
        "id": d.id,
        "finding_id": d.finding_id,
        "scan_id": d.scan_id,
        "reviewer_id": d.reviewer_id,
        "reviewer_role": d.reviewer_role,
        "decision": d.decision,
        "confidence": d.confidence,
        "rationale": d.rationale,
        "evidence_refs": d.evidence_refs or [],
        "version": d.version,
        "superseded_by": d.superseded_by,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


def _audit(db: Session, action: str, finding_id: str, scan_id: Optional[str], actor_id: Optional[str],
           details: Optional[dict] = None) -> None:
    from backend.db import models
    db.add(models.EvidenceAuditLog(
        finding_id=finding_id, scan_id=scan_id, actor_id=actor_id, action=action, details=details or {},
    ))
    db.commit()


def _latest_active_decisions(db: Session, finding_id: str, scan_id: Optional[str] = None) -> List[Any]:
    from backend.db import models
    q = db.query(models.ReviewerDecision).filter(
        models.ReviewerDecision.finding_id == finding_id,
        models.ReviewerDecision.superseded_by.is_(None),
    )
    if scan_id:
        q = q.filter(models.ReviewerDecision.scan_id == scan_id)
    rows = q.order_by(models.ReviewerDecision.created_at.asc()).all()
    # Keep the latest active decision per reviewer (two reviewers max).
    latest: Dict[str, Any] = {}
    for row in rows:
        latest[row.reviewer_id] = row
    return list(latest.values())


def assign_reviewer(
    db: Session,
    *,
    finding_id: str,
    reviewer_id: str,
    scan_id: Optional[str] = None,
    role: Optional[str] = None,
    assigned_by: Optional[str] = None,
) -> Any:
    from backend.db import models
    if not reviewer_id:
        raise ReviewError("reviewer_id is required")
    existing = db.query(models.ReviewerAssignment).filter(
        models.ReviewerAssignment.finding_id == finding_id,
        models.ReviewerAssignment.reviewer_id == reviewer_id,
    ).all()
    if existing and any(scan_id is None or e.scan_id == scan_id for e in existing):
        return next((e for e in existing if scan_id is None or e.scan_id == scan_id))
    active = _latest_active_decisions(db, finding_id, scan_id)
    other_reviewers = {d.reviewer_id for d in active if d.reviewer_id != reviewer_id}
    if role is None:
        role = "REVIEWER_B" if other_reviewers else "REVIEWER_A"
    role = role.upper()
    if role in ("REVIEWER_B", "ADJUDICATOR"):
        if reviewer_id in other_reviewers:
            raise IndependenceError("reviewer is already assigned to this finding")
        if role == "REVIEWER_B" and any(d.reviewer_role == "REVIEWER_A" for d in active):
            a_id = next(d.reviewer_id for d in active if d.reviewer_role == "REVIEWER_A")
            if a_id == reviewer_id:
                raise IndependenceError("Reviewer B must be independent from Reviewer A")
    assigns = db.query(models.ReviewerAssignment).filter(
        models.ReviewerAssignment.finding_id == finding_id,
        models.ReviewerAssignment.reviewer_role == role,
    )
    if scan_id:
        assigns = assigns.filter(models.ReviewerAssignment.scan_id == scan_id)
    if assigns.first() is not None and role in ("REVIEWER_A", "REVIEWER_B"):
        existing_a = assigns.first()
        if existing_a.reviewer_id != reviewer_id:
            raise IndependenceError(f"{role} is already assigned to another reviewer")
        return existing_a
    obj = models.ReviewerAssignment(
        finding_id=finding_id, scan_id=scan_id, reviewer_id=reviewer_id,
        reviewer_role=role, status="ASSIGNED", assigned_by=assigned_by or reviewer_id,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    _audit(db, "REVIEWER_ASSIGNED", finding_id, scan_id, assigned_by or reviewer_id,
           {"reviewer_id": reviewer_id, "role": role, "assignment_id": obj.id})
    return obj


def submit_review(
    db: Session,
    *,
    finding_id: str,
    reviewer_id: str,
    decision: str,
    rationale: str,
    scan_id: Optional[str] = None,
    confidence: Optional[float] = None,
    evidence_refs: Optional[List[str]] = None,
    assignment_id: Optional[str] = None,
) -> Dict[str, Any]:
    from backend.db import models
    label = normalize_ground_truth_label(decision)
    if not reviewer_id:
        raise ReviewError("authenticated reviewer is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ReviewError("rationale is required for every reviewer decision")
    if confidence is not None:
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            raise ReviewError("confidence must be numeric")
        if not 0.0 <= confidence <= 1.0:
            raise ReviewError("confidence must be between 0.0 and 1.0")

    active = _latest_active_decisions(db, finding_id, scan_id)
    mine = next((d for d in active if d.reviewer_id == reviewer_id), None)
    others = [d for d in active if d.reviewer_id != reviewer_id]

    existing_assignments = db.query(models.ReviewerAssignment).filter(
        models.ReviewerAssignment.finding_id == finding_id,
        models.ReviewerAssignment.reviewer_id == reviewer_id,
    )
    if scan_id:
        existing_assignments = existing_assignments.filter(models.ReviewerAssignment.scan_id == scan_id)
    assignment = None
    if assignment_id:
        assignment = db.query(models.ReviewerAssignment).filter(models.ReviewerAssignment.id == assignment_id).first()
        if assignment is None or assignment.finding_id != finding_id or assignment.reviewer_id != reviewer_id:
            raise ReviewError("assignment does not belong to this reviewer/finding")
    elif mine is not None:
        role_existing = mine.reviewer_role
        assignment = existing_assignments.filter(models.ReviewerAssignment.reviewer_role == role_existing).first()
    else:
        if len(others) >= 2:
            raise IndependenceError("two independent reviewer decisions already exist; use adjudication")
        if others:
            other = others[0]
            if other.reviewer_id == reviewer_id:
                raise IndependenceError("reviewer must be independent")
            role = "REVIEWER_B" if other.reviewer_role == "REVIEWER_A" else "REVIEWER_A"
        else:
            role = "REVIEWER_A"
        # Enforce distinct assignment if a role slot is already occupied.
        slot = existing_assignments.filter(models.ReviewerAssignment.reviewer_role == role).first()
        if slot is not None and slot.reviewer_id != reviewer_id:
            raise IndependenceError(f"{role} slot is already assigned to another reviewer")
        assignment = slot or assign_reviewer(
            db, finding_id=finding_id, reviewer_id=reviewer_id, scan_id=scan_id,
            role=role, assigned_by=reviewer_id,
        )

    role = (assignment.reviewer_role if assignment is not None else (mine.reviewer_role if mine else "REVIEWER_A"))
    previous_versions = db.query(models.ReviewerDecision).filter(
        models.ReviewerDecision.finding_id == finding_id,
        models.ReviewerDecision.reviewer_id == reviewer_id,
    )
    version = previous_versions.count() + 1

    row = models.ReviewerDecision(
        assignment_id=assignment.id if assignment is not None else None,
        finding_id=finding_id, scan_id=scan_id, reviewer_id=reviewer_id,
        reviewer_role=role, decision=label,
        confidence=confidence, rationale=rationale.strip(),
        evidence_refs=[str(e) for e in (evidence_refs or [])], version=version,
    )
    db.add(row)
    db.flush()
    if mine is not None:
        mine.superseded_by = row.id
    if assignment is not None:
        assignment.status = "COMPLETED"
        assignment.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    _audit(db, "REVIEW_SUBMITTED", finding_id, scan_id, reviewer_id,
           {"decision_id": row.id, "reviewer_role": role, "decision": label, "version": version,
            "evidence_refs": row.evidence_refs, "supersedes": mine.id if mine else None})
    state = get_review_state(db, finding_id, scan_id)
    return {"decision": _decision_dict(row), "review_state": state}


def adjudicate(
    db: Session,
    *,
    finding_id: str,
    adjudicator_id: str,
    final_label: str,
    rationale: str,
    scan_id: Optional[str] = None,
) -> Dict[str, Any]:
    from backend.db import models
    label = normalize_ground_truth_label(final_label)
    if not adjudicator_id:
        raise ReviewError("authenticated adjudicator is required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ReviewError("rationale is required for adjudication")
    state = get_review_state(db, finding_id, scan_id)
    decisions = state["decisions"]
    if len(decisions) < 2:
        raise ReviewError("adjudication requires two independent reviewer decisions")
    reviewer_ids = {d["reviewer_id"] for d in decisions}
    if adjudicator_id in reviewer_ids:
        raise IndependenceError("adjudicator must be independent from both reviewers")
    a = next((d for d in decisions if d["reviewer_role"] == "REVIEWER_A"), decisions[0])
    b = next((d for d in decisions if d["reviewer_role"] == "REVIEWER_B" and d["reviewer_id"] != a["reviewer_id"]),
             next((d for d in decisions if d["reviewer_id"] != a["reviewer_id"]), None))
    if b is None:
        raise ReviewError("adjudication requires two distinct reviewers")
    prev = db.query(models.AdjudicationRecord).filter(
        models.AdjudicationRecord.finding_id == finding_id,
    )
    if scan_id:
        prev = prev.filter(models.AdjudicationRecord.scan_id == scan_id)
    version = prev.count() + 1
    row = models.AdjudicationRecord(
        finding_id=finding_id, scan_id=scan_id, adjudicator_id=adjudicator_id,
        final_label=label, rationale=rationale.strip(),
        reviewer_a_decision_id=a["id"], reviewer_b_decision_id=b["id"],
        disagreement=(a["decision"] != b["decision"]), version=version,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _audit(db, "ADJUDICATION_RECORDED", finding_id, scan_id, adjudicator_id,
           {"adjudication_id": row.id, "final_label": label, "version": version,
            "reviewer_a_decision_id": a["id"], "reviewer_b_decision_id": b["id"]})
    return {"adjudication_id": row.id, "final_label": label, "review_state": get_review_state(db, finding_id, scan_id)}


def get_review_state(db: Session, finding_id: str, scan_id: Optional[str] = None) -> Dict[str, Any]:
    from backend.db import models
    decisions = _latest_active_decisions(db, finding_id, scan_id)
    assignments_q = db.query(models.ReviewerAssignment).filter(models.ReviewerAssignment.finding_id == finding_id)
    if scan_id:
        assignments_q = assignments_q.filter(models.ReviewerAssignment.scan_id == scan_id)
    assignments = assignments_q.order_by(models.ReviewerAssignment.assigned_at.asc()).all()
    adj_q = db.query(models.AdjudicationRecord).filter(models.AdjudicationRecord.finding_id == finding_id)
    if scan_id:
        adj_q = adj_q.filter(models.AdjudicationRecord.scan_id == scan_id)
    adjudications = adj_q.order_by(models.AdjudicationRecord.version.desc()).all()
    latest_adj = adjudications[0] if adjudications else None

    labels = [d.decision for d in decisions]
    distinct_reviewers = len({d.reviewer_id for d in decisions})
    if distinct_reviewers == 0:
        status = REVIEW_STATUSES["NO_REVIEW"]
    elif distinct_reviewers == 1:
        status = REVIEW_STATUSES["SINGLE"]
    elif len(set(labels)) == 1:
        status = REVIEW_STATUSES["AGREEMENT"]
    else:
        status = REVIEW_STATUSES["DISAGREEMENT"]
    if latest_adj is not None and distinct_reviewers >= 2:
        status = REVIEW_STATUSES["ADJUDICATED"]

    ground_truth_label = None
    if status == REVIEW_STATUSES["ADJUDICATED"] and latest_adj is not None:
        ground_truth_label = latest_adj.final_label
    elif status == REVIEW_STATUSES["AGREEMENT"] and len(set(labels)) == 1:
        ground_truth_label = labels[0]

    return {
        "finding_id": finding_id,
        "scan_id": scan_id,
        "status": status,
        "reviewer_count": distinct_reviewers,
        "decisions": [_decision_dict(d) for d in decisions],
        "assignments": [
            {
                "id": a.id, "reviewer_id": a.reviewer_id, "reviewer_role": a.reviewer_role,
                "status": a.status, "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in assignments
        ],
        "adjudication": (
            {
                "id": latest_adj.id, "adjudicator_id": latest_adj.adjudicator_id,
                "final_label": latest_adj.final_label, "rationale": latest_adj.rationale,
                "disagreement": latest_adj.disagreement, "version": latest_adj.version,
                "created_at": latest_adj.created_at.isoformat() if latest_adj.created_at else None,
            } if latest_adj is not None else None
        ),
        "agreement": (len(set(labels)) == 1 and distinct_reviewers >= 2),
        "disagreement": (len(set(labels)) > 1 and distinct_reviewers >= 2),
        "ground_truth_label": ground_truth_label,
        "ground_truth_ready": ground_truth_label is not None,
        "allowed_ground_truth_labels": list(GROUND_TRUTH_LABELS),
        "notes": [
            "One reviewer never establishes ground truth.",
            "Scanner validation and RF advisory are not reviewer decisions.",
        ],
    }
