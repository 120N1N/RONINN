"""REST API for evidence records, completeness, review and adjudication."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core import auth
from backend.core.evidence_collection import EvidenceCollectionEngine
from backend.core.evidence_completeness import assess_completeness
from backend.core.evidence_review import (
    IndependenceError,
    ReviewError,
    adjudicate,
    assign_reviewer,
    get_review_state,
    submit_review,
)
from backend.core.evidence_storage import EvidenceIntegrityError, EvidenceStore
from backend.db import database, models
from backend.utils.redaction import redact_text, redact_value

router = APIRouter()
RAW_EVIDENCE_ROLES = {"admin", "reviewer"}


class EvidenceCollectRequest(BaseModel):
    policy: str = "PASSIVE_COLLECTION"
    authorized_scope: Optional[List[str]] = None


class ReviewerAssignRequest(BaseModel):
    reviewer_username: str
    role: Optional[str] = None


class ReviewRequest(BaseModel):
    decision: str
    rationale: str = Field(min_length=1, max_length=4000)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    evidence_refs: List[str] = Field(default_factory=list)
    assignment_id: Optional[str] = None


class AdjudicationRequest(BaseModel):
    final_label: str
    rationale: str = Field(min_length=1, max_length=4000)


def _role(user: models.User) -> str:
    return str(getattr(user, "role", None) or "analyst").lower()


def _can_access_scan(user: models.User, scan: models.Scan) -> bool:
    # Reviewers need read access to the evidence of scans they review; raw
    # content still requires the reviewer/admin role gate on the raw endpoints.
    return _role(user) in ("admin", "reviewer") or scan.user_id == user.id


def _get_scan(db: Session, scan_id: str, user: models.User) -> models.Scan:
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
    if scan is None or not _can_access_scan(user, scan):
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan


def _find_finding(db: Session, finding_id: str, user: models.User, scan_id: Optional[str] = None):
    if scan_id:
        scan = _get_scan(db, scan_id, user)
        finding = next((f for f in (scan.findings or []) if isinstance(f, dict) and str(f.get("id")) == str(finding_id)), None)
        if finding is None:
            raise HTTPException(status_code=404, detail="Finding not found")
        return scan, finding
    q = db.query(models.Scan)
    if _role(user) != "admin":
        q = q.filter(models.Scan.user_id == user.id)
    for scan in q.order_by(models.Scan.created_at.desc()).all():
        finding = next((f for f in (scan.findings or []) if isinstance(f, dict) and str(f.get("id")) == str(finding_id)), None)
        if finding is not None:
            return scan, finding
    raise HTTPException(status_code=404, detail="Finding not found")


def _get_record(db: Session, evidence_id: str, user: models.User) -> models.EvidenceRecord:
    rec = db.query(models.EvidenceRecord).filter(models.EvidenceRecord.id == evidence_id).first()
    if rec is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    if rec.scan_id:
        scan = db.query(models.Scan).filter(models.Scan.id == rec.scan_id).first()
        if scan is not None and not _can_access_scan(user, scan):
            raise HTTPException(status_code=404, detail="Evidence not found")
    return rec


def _raw_bytes(rec: models.EvidenceRecord) -> bytes:
    if not rec.raw_sha256:
        return b""
    try:
        return EvidenceStore().read_raw(rec.raw_sha256, verify=True)
    except FileNotFoundError:
        raise HTTPException(status_code=410, detail="Raw evidence object is missing from immutable storage")
    except EvidenceIntegrityError:
        raise HTTPException(status_code=500, detail="Raw evidence failed SHA-256 integrity verification")


def _record_public(db: Session, rec: models.EvidenceRecord, user: models.User, include_raw: bool = False) -> Dict[str, Any]:
    raw_allowed = _role(user) in RAW_EVIDENCE_ROLES
    data: Dict[str, Any] = {
        "id": rec.id,
        "finding_id": rec.finding_id,
        "scan_id": rec.scan_id,
        "run_id": rec.run_id,
        "source_tool": rec.source_tool,
        "source_type": rec.source_type,
        "evidence_type": rec.evidence_type,
        "status": rec.status,
        "sha256": rec.raw_sha256,
        "raw_sha256": rec.raw_sha256,
        "raw_size": rec.raw_size,
        "integrity": {"algorithm": "SHA-256", "stored_sha256": rec.raw_sha256, "immutable": bool(rec.immutable)},
        "metadata": redact_value(rec.extra_metadata or {}),
        "provenance": redact_value(rec.provenance or {}),
        "normalized": redact_value(rec.normalized or {}),
        "relationships": [
            {"related_type": r.related_type, "related_id": r.related_id, "relation": r.relation}
            for r in (rec.relationships or [])
        ],
        "captured_at": rec.captured_at.isoformat() if rec.captured_at else None,
        "collected_at": rec.collected_at.isoformat() if rec.collected_at else None,
        "version": rec.version,
        "raw_available": bool(rec.raw_sha256),
        "raw_access": "UNREDACTED_ALLOWED" if raw_allowed else "REDACTED_ONLY",
    }
    if rec.raw_sha256:
        # Presentation-layer preview is always redacted.
        preview_bytes = _raw_bytes(rec)[:4000]
        data["raw_preview_redacted"] = redact_text(preview_bytes.decode("utf-8", errors="replace"))
        data["redaction_applied"] = True
        if include_raw:
            if not raw_allowed:
                raise HTTPException(
                    status_code=403,
                    detail="Unredacted raw evidence requires reviewer or admin role",
                )
            data["raw_content"] = _raw_bytes(rec).decode("utf-8", errors="replace")
            data["redaction_applied"] = False
            data["raw_redacted"] = False
            data["raw_original_intact"] = True
    else:
        data["raw_preview_redacted"] = None
        data["raw_content"] = None
        data["redaction_applied"] = True
    return data


def _completeness_payload(db: Session, scan: models.Scan, finding: Dict[str, Any]) -> Dict[str, Any]:
    records = db.query(models.EvidenceRecord).filter(
        models.EvidenceRecord.finding_id == str(finding.get("id")),
        models.EvidenceRecord.scan_id == scan.id,
    ).all()
    latest = db.query(models.EvidenceCompletenessResult).filter(
        models.EvidenceCompletenessResult.finding_id == str(finding.get("id")),
        models.EvidenceCompletenessResult.scan_id == scan.id,
    ).order_by(models.EvidenceCompletenessResult.version.desc()).first()
    assessment = assess_completeness(finding, evidence_records=records)
    assessment["finding_id"] = str(finding.get("id"))
    assessment["scan_id"] = scan.id
    assessment["record_count"] = len(records)
    assessment["records"] = [
        {
            "id": r.id, "evidence_type": r.evidence_type, "status": r.status,
            "source_tool": r.source_tool, "sha256": r.raw_sha256,
        }
        for r in records
    ]
    if latest is not None:
        assessment["persisted_version"] = latest.version
        assessment["persisted_status"] = latest.status
    return assessment


def _evidence_payload(db: Session, scan: models.Scan, finding: Dict[str, Any], user: models.User) -> Dict[str, Any]:
    records = db.query(models.EvidenceRecord).filter(
        models.EvidenceRecord.finding_id == str(finding.get("id")),
        models.EvidenceRecord.scan_id == scan.id,
    ).order_by(models.EvidenceRecord.evidence_type.asc(), models.EvidenceRecord.version.desc()).all()
    latest_by_type: Dict[str, models.EvidenceRecord] = {}
    for rec in records:
        latest_by_type.setdefault(rec.evidence_type, rec)
    latest_records = list(latest_by_type.values())
    return {
        "scan_id": scan.id,
        "finding_id": str(finding.get("id")),
        "finding_endpoint": finding.get("endpoint") or finding.get("location"),
        "category": finding.get("type"),
        "records": [_record_public(db, r, user, include_raw=False) for r in latest_records],
        "record_count": len(latest_records),
        "all_versions_count": len(records),
        "completeness": _completeness_payload(db, scan, finding),
        "review": get_review_state(db, str(finding.get("id")), scan.id),
        "ground_truth_note": (
            "Raw evidence collection and completeness are not validity or ground truth. "
            "Reviewer decisions require independent reviewers."
        ),
    }


@router.get("/scans/{scan_id}/findings/{finding_id}/evidence")
def get_finding_evidence(scan_id: str, finding_id: str, db: Session = Depends(database.get_db),
                         current_user: models.User = Depends(auth.get_current_user)):
    scan = _get_scan(db, scan_id, current_user)
    _, finding = _find_finding(db, finding_id, current_user, scan_id)
    return _evidence_payload(db, scan, finding, current_user)


@router.get("/findings/{finding_id}/evidence")
def get_finding_evidence_without_scan(finding_id: str, scan_id: Optional[str] = Query(default=None),
                                      db: Session = Depends(database.get_db),
                                      current_user: models.User = Depends(auth.get_current_user)):
    scan, finding = _find_finding(db, finding_id, current_user, scan_id)
    return _evidence_payload(db, scan, finding, current_user)


@router.post("/scans/{scan_id}/findings/{finding_id}/evidence/collect")
def collect_finding_evidence(scan_id: str, finding_id: str, payload: EvidenceCollectRequest,
                             db: Session = Depends(database.get_db),
                             current_user: models.User = Depends(auth.get_current_user)):
    scan = _get_scan(db, scan_id, current_user)
    _, finding = _find_finding(db, finding_id, current_user, scan_id)
    engine = EvidenceCollectionEngine(db=db)
    try:
        result = engine.collect_for_finding(
            finding, scan_id=scan.id, scan=scan, user_id=current_user.id,
            policy=payload.policy, authorized_scope=payload.authorized_scope,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"collection": result, "evidence": _evidence_payload(db, scan, finding, current_user)}


@router.post("/findings/{finding_id}/evidence/collect")
def collect_finding_evidence_without_scan(finding_id: str, payload: EvidenceCollectRequest,
                                          scan_id: Optional[str] = Query(default=None),
                                          db: Session = Depends(database.get_db),
                                          current_user: models.User = Depends(auth.get_current_user)):
    scan, finding = _find_finding(db, finding_id, current_user, scan_id)
    engine = EvidenceCollectionEngine(db=db)
    try:
        result = engine.collect_for_finding(
            finding, scan_id=scan.id, scan=scan, user_id=current_user.id,
            policy=payload.policy, authorized_scope=payload.authorized_scope,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"collection": result, "evidence": _evidence_payload(db, scan, finding, current_user)}


@router.get("/scans/{scan_id}/findings/{finding_id}/evidence/completeness")
def get_finding_completeness(scan_id: str, finding_id: str, db: Session = Depends(database.get_db),
                             current_user: models.User = Depends(auth.get_current_user)):
    scan = _get_scan(db, scan_id, current_user)
    _, finding = _find_finding(db, finding_id, current_user, scan_id)
    return _completeness_payload(db, scan, finding)


@router.get("/findings/{finding_id}/evidence/completeness")
def get_finding_completeness_without_scan(finding_id: str, scan_id: Optional[str] = Query(default=None),
                                          db: Session = Depends(database.get_db),
                                          current_user: models.User = Depends(auth.get_current_user)):
    scan, finding = _find_finding(db, finding_id, current_user, scan_id)
    return _completeness_payload(db, scan, finding)


@router.get("/scans/{scan_id}/evidence/completeness")
def get_scan_completeness(scan_id: str, db: Session = Depends(database.get_db),
                          current_user: models.User = Depends(auth.get_current_user)):
    scan = _get_scan(db, scan_id, current_user)
    rows = [_completeness_payload(db, scan, f) for f in (scan.findings or []) if isinstance(f, dict)]
    counts: Dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return {
        "scan_id": scan.id,
        "findings_total": len(rows),
        "status_counts": counts,
        "notes": ["Completeness only; not validity and not ground truth."],
        "findings": rows,
    }


@router.get("/evidence/collection-runs/{run_id}")
def get_collection_run(run_id: str, db: Session = Depends(database.get_db),
                       current_user: models.User = Depends(auth.get_current_user)):
    run = db.query(models.EvidenceCollectionRun).filter(models.EvidenceCollectionRun.id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Collection run not found")
    if run.scan_id:
        scan = db.query(models.Scan).filter(models.Scan.id == run.scan_id).first()
        if scan is not None and not _can_access_scan(current_user, scan):
            raise HTTPException(status_code=404, detail="Collection run not found")
    elif _role(current_user) != "admin" and run.created_by != current_user.id:
        raise HTTPException(status_code=404, detail="Collection run not found")
    return {
        "id": run.id, "scan_id": run.scan_id, "target": run.target, "policy": run.policy,
        "status": run.status, "collector": run.collector, "network_requests": run.network_requests,
        "summary": redact_value(run.summary or {}), "error": run.error,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "created_by": run.created_by,
    }


@router.get("/evidence/{evidence_id}")
def get_evidence(evidence_id: str, include_raw: bool = Query(default=False),
                 db: Session = Depends(database.get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    rec = _get_record(db, evidence_id, current_user)
    return _record_public(db, rec, current_user, include_raw=include_raw)


@router.get("/evidence/{evidence_id}/raw")
def get_evidence_raw(evidence_id: str, db: Session = Depends(database.get_db),
                     current_user: models.User = Depends(auth.get_current_user)):
    rec = _get_record(db, evidence_id, current_user)
    if _role(current_user) not in RAW_EVIDENCE_ROLES:
        raise HTTPException(status_code=403, detail="Unredacted raw evidence requires reviewer or admin role")
    if not rec.raw_sha256:
        raise HTTPException(status_code=404, detail=f"Raw evidence not captured: {rec.status}")
    content = _raw_bytes(rec).decode("utf-8", errors="replace")
    return {
        "id": rec.id, "finding_id": rec.finding_id, "scan_id": rec.scan_id,
        "status": rec.status, "sha256": rec.raw_sha256,
        "raw_content": content, "redaction_applied": False, "raw_original_intact": True,
    }


@router.get("/findings/{finding_id}/review")
def get_finding_review(finding_id: str, scan_id: Optional[str] = Query(default=None),
                       db: Session = Depends(database.get_db),
                       current_user: models.User = Depends(auth.get_current_user)):
    scan, _ = _find_finding(db, finding_id, current_user, scan_id)
    return get_review_state(db, finding_id, scan.id)


@router.post("/scans/{scan_id}/findings/{finding_id}/review/assign")
def assign_finding_reviewer(scan_id: str, finding_id: str, payload: ReviewerAssignRequest,
                            db: Session = Depends(database.get_db),
                            current_user: models.User = Depends(auth.get_current_user)):
    scan = _get_scan(db, scan_id, current_user)
    _find_finding(db, finding_id, current_user, scan_id)
    target = db.query(models.User).filter(models.User.username == payload.reviewer_username).first()
    if target is None:
        raise HTTPException(status_code=404, detail="Reviewer user not found")
    try:
        assignment = assign_reviewer(
            db, finding_id=finding_id, reviewer_id=target.id, scan_id=scan.id,
            role=payload.role, assigned_by=current_user.id,
        )
    except ReviewError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {
        "id": assignment.id, "finding_id": assignment.finding_id, "scan_id": assignment.scan_id,
        "reviewer_id": assignment.reviewer_id, "reviewer_role": assignment.reviewer_role,
        "status": assignment.status,
        "review_state": get_review_state(db, finding_id, scan.id),
    }


@router.post("/findings/{finding_id}/review")
def submit_finding_review(finding_id: str, payload: ReviewRequest,
                          scan_id: Optional[str] = Query(default=None),
                          db: Session = Depends(database.get_db),
                          current_user: models.User = Depends(auth.get_current_user)):
    scan, _ = _find_finding(db, finding_id, current_user, scan_id)
    try:
        return submit_review(
            db, finding_id=finding_id, reviewer_id=current_user.id, decision=payload.decision,
            rationale=payload.rationale, scan_id=scan.id, confidence=payload.confidence,
            evidence_refs=payload.evidence_refs, assignment_id=payload.assignment_id,
        )
    except IndependenceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/findings/{finding_id}/adjudication")
def adjudicate_finding(finding_id: str, payload: AdjudicationRequest,
                       scan_id: Optional[str] = Query(default=None),
                       db: Session = Depends(database.get_db),
                       current_user: models.User = Depends(auth.get_current_user)):
    scan, _ = _find_finding(db, finding_id, current_user, scan_id)
    try:
        return adjudicate(
            db, finding_id=finding_id, adjudicator_id=current_user.id,
            final_label=payload.final_label, rationale=payload.rationale, scan_id=scan.id,
        )
    except IndependenceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
