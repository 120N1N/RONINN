"""Tests for the Evidence-Based Ground Truth Establishment engine."""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path

import pytest

from backend.core.evidence_collection import EvidenceCollectionEngine, extract_scanner_record
from backend.core.evidence_completeness import EVIDENCE_REQUIREMENTS, assess_completeness
from backend.core.evidence_review import (
    IndependenceError,
    ReviewError,
    adjudicate,
    get_review_state,
    submit_review,
)
from backend.core.evidence_storage import EvidenceIntegrityError, EvidenceStore, sha256_bytes
from backend.db import database, models


def _ensure_tables():
    # Importing ``database`` before ``models`` can run create_all against an empty
    # metadata registry; make sure the evidence-engine schema exists for direct
    # SessionLocal() tests too.
    database.Base.metadata.create_all(bind=database.engine)


def _finding(fid="COR-TEST-1", **over):
    base = {
        "id": fid,
        "type": "security_headers",
        "name": "Missing Security Headers",
        "source": "vulncore",
        "endpoint": "https://example.test/",
        "severity": "Medium",
        "raw": {"module": "headers", "missing": ["x-frame-options"]},
    }
    base.update(over)
    return base


def _user(db, prefix="ev"):
    name = f"{prefix}-{uuid.uuid4().hex[:8]}"
    u = models.User(username=name, email=f"{name}@example.test", hashed_password="x", role="analyst")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _scan(db, user, findings, target="https://example.test"):
    s = models.Scan(id=str(uuid.uuid4()), target=target, mode="core", status="COMPLETED", user_id=user.id, findings=findings)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def test_store_is_content_addressed_immutable_and_separate_from_normalized(tmp_path):
    store = EvidenceStore(tmp_path)
    data = b"Authorization: Bearer super-secret-token\nbody"
    digest, size, path = store.put_raw(data)
    assert digest == sha256_bytes(data)
    assert size == len(data)
    assert path.read_bytes() == data
    # Re-putting the same bytes is idempotent and never rewrites content.
    digest2, _, path2 = store.put_raw(data)
    assert (digest2, path2) == (digest, path)
    with pytest.raises(EvidenceIntegrityError):
        store.put_raw(b"different bytes", expected_sha256=digest)
    with pytest.raises(EvidenceIntegrityError):
        store.put_raw(data, expected_sha256="0" * 64)
    norm = store.put_normalized(digest, {"preview": "redacted"})
    assert norm.parent.name == "normalized"
    assert norm != path
    assert store.read_raw(digest) == data
    assert store.verify_all()["ok"] is True


def test_extract_scanner_record_reads_exact_line_from_saved_tool_log(tmp_path):
    scan_dir = tmp_path / "tools_output" / "scan-1"
    scan_dir.mkdir(parents=True)
    (scan_dir / "loxs.txt").write_text("[VULN] SQL Injection https://t/?id=1 (param=id; payload=\"'\")\n", encoding="utf-8")
    f = _finding(fid="COR-LOX", type="sql_injection", source="loxs",
                 raw_scanner_reference={"tool": "loxs", "line_index": 0})
    src = extract_scanner_record(f, "scan-1", scan_dir, "loxs")
    assert src.status == "COMPLETE"
    assert b"[VULN] SQL Injection" in src.content
    assert src.source_sha256 == hashlib.sha256((scan_dir / "loxs.txt").read_bytes()).hexdigest()


def test_passive_collection_preserves_raw_without_secrets_leaking_to_normalized(tmp_path):
    out_root = tmp_path / "runtime"
    scan_dir = out_root / "tools_output" / "scan-passive"
    scan_dir.mkdir(parents=True)
    (scan_dir / "vulncore.txt").write_text("headers check log\n", encoding="utf-8")
    finding = _finding(
        fid="COR-PASSIVE",
        raw_request="GET / HTTP/1.1\r\nAuthorization: Bearer topsecret123\r\nCookie: sid=abc123\r\n\r\n",
        raw_response_headers="HTTP/1.1 200 OK\r\nSet-Cookie: sid=abc123; Path=/\r\nServer: Demo/1.0\r\n\r\n",
        raw_response_body="<html>ok</html>",
        set_cookie="sid=abc123; Path=/",
    )
    engine = EvidenceCollectionEngine(store=EvidenceStore(tmp_path / "store"), output_root=out_root / "tools_output")
    # output_root is joined with scan id, so arrange directory accordingly.
    # Recreate at the path the engine actually uses.
    actual_scan_dir = (out_root / "tools_output") / "scan-passive"
    assert actual_scan_dir == scan_dir
    result = engine.collect_for_finding(finding, scan_id="scan-passive", persist=False)
    assert result["policy"] == "PASSIVE_COLLECTION"
    assert result["network_requests"] == 0
    by_type = {r["evidence_type"]: r for r in result["records"]}
    assert by_type["http_request"]["status"] == "COMPLETE"
    assert by_type["http_response_headers"]["status"] == "COMPLETE"
    assert by_type["http_response_body"]["status"] == "COMPLETE"
    assert by_type["tool_output_log"]["status"] == "COMPLETE"
    assert by_type["scanner_finding_record"]["status"] == "COMPLETE"
    # Raw is exact, and its digest verifies.
    assert Path(by_type["http_request"]["raw_path"]).read_bytes() == finding["raw_request"].encode("utf-8")
    assert by_type["http_request"]["raw_sha256"] == hashlib.sha256(finding["raw_request"].encode()).hexdigest()
    # Derived preview in normalized copy is redacted; the raw object is not.
    assert "topsecret123" not in json.dumps(by_type["http_request"]["normalized"])
    assert "topsecret123" in Path(by_type["http_request"]["raw_path"]).read_text(encoding="utf-8")


def test_missing_http_evidence_is_explicit_not_fabricated(tmp_path):
    finding = _finding(fid="COR-MISSING", raw={"module": "headers"})
    engine = EvidenceCollectionEngine(store=EvidenceStore(tmp_path / "store"), output_root=tmp_path / "tools")
    result = engine.collect_for_finding(finding, scan_id="scan-missing", persist=False)
    by_type = {r["evidence_type"]: r for r in result["records"]}
    for etype in ("http_request", "http_response_headers", "http_response_body", "tool_output_log"):
        rec = by_type[etype]
        assert rec["status"] == "NOT_CAPTURED_BY_SOURCE"
        assert rec["raw_path"] is None
        assert rec["raw_sha256"] is None
    assert by_type["scanner_finding_record"]["status"] == "COMPLETE"
    # completeness of header claim is NOT_CAPTURED when raw headers absent
    comp = assess_completeness(finding, evidence_records=result["records"])
    assert comp["status"] == "NOT_CAPTURED_BY_SOURCE"
    assert comp["complete"] is False


def test_active_collection_refused_without_authorized_scope():
    engine = EvidenceCollectionEngine(store=EvidenceStore.__new__(EvidenceStore))
    with pytest.raises(PermissionError):
        engine.collect_for_finding(_finding(), policy="ACTIVE_COLLECTION", authorized_scope=None, persist=False)
    with pytest.raises(PermissionError):
        engine.collect_for_finding(_finding(endpoint="https://evil.test/"), policy="ACTIVE_COLLECTION",
                                   authorized_scope=["example.test"], persist=False)


def test_completeness_registry_is_per_category_not_global():
    assert "raw_response_headers" in [x[0] for x in EVIDENCE_REQUIREMENTS["security_headers"]["required"]]
    assert "soft_404_baseline" in [x[0] for x in EVIDENCE_REQUIREMENTS["directory_discovery"]["required"]]
    assert "differential_proof" in [x[0] for x in EVIDENCE_REQUIREMENTS["sql_injection"]["required"]]
    assert "paired_access_control_test" in [x[0] for x in EVIDENCE_REQUIREMENTS["idor"]["required"]]
    assert EVIDENCE_REQUIREMENTS["security_headers"]["required"] != EVIDENCE_REQUIREMENTS["directory_discovery"]["required"]

    header_only = _finding(fid="COR-H", raw_response_headers="Server: Apache/2.4\n")
    comp = assess_completeness(header_only)
    assert comp["status"] == "COMPLETE"
    assert comp["category"] == "security_headers"

    dir_partial = _finding(
        fid="COR-D", type="directory_discovery", source="ffuf",
        raw_request="GET /admin HTTP/1.1\r\nHost: example.test\r\n\r\n",
        raw_response_headers="HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\n",
        raw_response_body="<html>admin</html>",
    )
    comp2 = assess_completeness(dir_partial)
    assert comp2["status"] == "PARTIAL"
    assert comp2["missing"] == ["soft_404_baseline"]
    assert comp2["score"] == 0.75

    sqli_full = _finding(
        fid="COR-S", type="sql_injection", source="sqlmap", raw_request="GET /?id=1' HTTP/1.1\r\n\r\n",
        raw_response_headers="HTTP/1.1 500\r\n\r\n", raw_response_body="SQL syntax error",
        differential={"true": "id=1", "false": "id=1'"},
    )
    assert assess_completeness(sqli_full)["status"] == "COMPLETE"


def test_reviewer_workflow_independence_versioning_and_adjudication():
    _ensure_tables()
    db = database.SessionLocal()
    try:
        a, b, c = _user(db, "rev-a"), _user(db, "rev-b"), _user(db, "rev-c")
        fid = f"COR-REV-{uuid.uuid4().hex[:8]}"
        scan = _scan(db, a, [_finding(fid=fid)])
        assert get_review_state(db, fid, scan.id)["status"] == "NO_REVIEW"
        with pytest.raises(ReviewError):
            submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=a.id, decision="TRUE_POSITIVE", rationale="x")
        with pytest.raises(ReviewError):
            submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=a.id, decision="CONFIRMED", rationale="")

        first = submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=a.id, decision="CONFIRMED",
                              rationale="raw headers/screenshot", confidence=0.9, evidence_refs=["ev-1"])
        state = get_review_state(db, fid, scan.id)
        assert state["status"] == "SINGLE_REVIEW_PENDING_SECOND_REVIEW"
        assert state["ground_truth_label"] is None
        assert state["reviewer_count"] == 1

        # Same reviewer updates own decision: new version, still single reviewer.
        first2 = submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=a.id, decision="LIKELY",
                               rationale="weaker proof than thought")
        assert first2["decision"]["version"] == 2
        state = get_review_state(db, fid, scan.id)
        assert state["status"] == "SINGLE_REVIEW_PENDING_SECOND_REVIEW"
        assert len(state["decisions"]) == 1 and state["decisions"][0]["decision"] == "LIKELY"
        old = db.query(models.ReviewerDecision).filter(models.ReviewerDecision.id == first["decision"]["id"]).first()
        assert old is not None and old.superseded_by == first2["decision"]["id"]

        second = submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=b.id, decision="INCONCLUSIVE",
                               rationale="raw response missing")
        state = get_review_state(db, fid, scan.id)
        assert state["status"] == "TWO_REVIEWERS_DISAGREEMENT_PENDING_ADJUDICATION"
        assert state["ground_truth_label"] is None
        assert state["reviewer_count"] == 2
        # Reviewer cannot adjudicate own case.
        with pytest.raises(IndependenceError):
            adjudicate(db, finding_id=fid, scan_id=scan.id, adjudicator_id=a.id,
                       final_label="INCONCLUSIVE", rationale="self adjudication")
        # Third reviewer cannot replace an existing second review silently.
        with pytest.raises(IndependenceError):
            submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=c.id, decision="REJECTED", rationale="third")
        adj = adjudicate(db, finding_id=fid, scan_id=scan.id, adjudicator_id=c.id,
                         final_label="INCONCLUSIVE", rationale="two reviewers disagree; missing raw response")
        state = get_review_state(db, fid, scan.id)
        assert state["status"] == "ADJUDICATED"
        assert state["ground_truth_label"] == "INCONCLUSIVE"
        assert state["ground_truth_ready"] is True
        assert adj["adjudication_id"]
    finally:
        db.close()


def test_api_auth_redaction_role_gate_and_collection(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from backend.app import app

    _ensure_tables()
    db = database.SessionLocal()
    client = TestClient(app)
    try:
        # Create users directly (password hash from auth).
        from backend.core.auth import create_access_token, get_password_hash
        suffix = uuid.uuid4().hex[:8]
        names = [f"api-a-{suffix}", f"api-b-{suffix}", f"api-admin-{suffix}"]
        users = []
        for i, name in enumerate(names):
            u = models.User(username=name, email=f"{name}@example.test",
                            hashed_password=get_password_hash("password123"),
                            role="reviewer" if i == 2 else "analyst")
            db.add(u); db.commit(); db.refresh(u); users.append(u)
        fid = f"COR-API-{suffix}"
        finding = _finding(
            fid=fid,
            raw_request="GET / HTTP/1.1\r\nCookie: sid=SUPERSECRET\r\nAuthorization: Bearer ABCDEF123456\r\n\r\n",
            raw_response_headers="HTTP/1.1 200 OK\r\nSet-Cookie: sid=SUPERSECRET; Path=/\r\n\r\n",
            raw_response_body="<html>body</html>",
        )
        scan = _scan(db, users[0], [finding])
        token_a = create_access_token({"sub": users[0].username})
        token_b = create_access_token({"sub": users[1].username})
        token_admin = create_access_token({"sub": users[2].username})
        headers = lambda t: {"Authorization": f"Bearer {t}"}

        r = client.get(f"/api/scans/{scan.id}/findings/{fid}/evidence", headers=headers(token_a))
        assert r.status_code == 200
        assert r.json()["record_count"] == 0
        # Completeness is already assessed from the finding's own observed fields.
        assert r.json()["completeness"]["status"] == "COMPLETE"

        r = client.post(f"/api/scans/{scan.id}/findings/{fid}/evidence/collect",
                        json={"policy": "PASSIVE_COLLECTION"}, headers=headers(token_a))
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["collection"]["network_requests"] == 0
        assert body["evidence"]["record_count"] >= 5
        assert body["evidence"]["completeness"]["status"] == "COMPLETE"
        records = body["evidence"]["records"]
        assert any(x["evidence_type"] == "http_request" and x["status"] == "COMPLETE" for x in records)
        # Default API response is redacted.
        raw_preview = next(x for x in records if x["evidence_type"] == "http_request")["raw_preview_redacted"]
        assert "SUPERSECRET" not in raw_preview and "ABCDEF123456" not in raw_preview

        # Active collection without written scope is refused; no network request.
        r = client.post(f"/api/scans/{scan.id}/findings/{fid}/evidence/collect",
                        json={"policy": "ACTIVE_COLLECTION"}, headers=headers(token_a))
        assert r.status_code == 403

        rid = next(x["id"] for x in records if x["evidence_type"] == "http_request")
        # Analyst cannot retrieve unredacted raw evidence.
        r = client.get(f"/api/evidence/{rid}?include_raw=true", headers=headers(token_a))
        assert r.status_code == 403
        r = client.get(f"/api/evidence/{rid}/raw", headers=headers(token_a))
        assert r.status_code == 403
        # Reviewer role can retrieve original raw evidence.
        r = client.get(f"/api/evidence/{rid}/raw", headers=headers(token_admin))
        assert r.status_code == 200
        assert "SUPERSECRET" in r.json()["raw_content"]
        assert r.json()["sha256"] == hashlib.sha256(finding["raw_request"].encode()).hexdigest()

        # Other user cannot see this scan's evidence.
        r = client.get(f"/api/scans/{scan.id}/findings/{fid}/evidence", headers=headers(token_b))
        assert r.status_code == 404

        # Two independent API reviewers produce agreement ground truth.
        r = client.post(f"/api/findings/{fid}/review", json={"decision": "CONFIRMED", "rationale": "A proof"},
                        headers=headers(token_a))
        assert r.status_code == 200, r.text
        assert r.json()["review_state"]["status"] == "SINGLE_REVIEW_PENDING_SECOND_REVIEW"
        r = client.get(f"/api/findings/{fid}/review", headers=headers(token_a))
        assert r.status_code == 200
        token_c = create_access_token({"sub": users[1].username})
        # Second independent reviewer; ensure same scanner access for user B by admin visibility? owner only.
        # Use direct DB review for user B to keep ownership model explicit, then verify API read as owner A.
        res_b = submit_review(db, finding_id=fid, scan_id=scan.id, reviewer_id=users[1].id,
                              decision="CONFIRMED", rationale="B independent proof")
        r = client.get(f"/api/findings/{fid}/review", headers=headers(token_a))
        assert r.status_code == 200
        assert r.json()["status"] == "TWO_REVIEWERS_AGREEMENT"
        assert r.json()["ground_truth_label"] == "CONFIRMED"
        assert res_b["decision"]["reviewer_role"] == "REVIEWER_B"
        # Ground truth only accepts the four labels.
        r = client.post(f"/api/findings/{fid}/review", json={"decision": "TRUE_POSITIVE", "rationale": "bad"},
                        headers=headers(token_a))
        assert r.status_code == 400
    finally:
        db.close()


def test_historical_44_enrichment_is_conservative_and_keeps_cor_c6200d_inconclusive():
    payload = json.loads(Path("docs/development/historical_44_findings_evidence_enrichment.json").read_text(encoding="utf-8"))
    rows = payload["rows"]
    assert len(rows) == 44
    assert payload["counts"]["ground_truth_INCONCLUSIVE"] == 44
    assert payload["counts"]["ground_truth_CONFIRMED"] == 0
    assert all(r["ground_truth_label"] == "INCONCLUSIVE" for r in rows)
    assert payload["counts"]["raw_http_request_captured"] == 0
    assert payload["counts"]["existing_single_reviewer_labels"] == 17
    c = next(r for r in rows if r["finding_id"] == "COR-C6200D")
    assert c["ground_truth_label"] == "INCONCLUSIVE"
    assert c["completeness_status"] == "NOT_CAPTURED_BY_SOURCE"
    assert any("COR-C6200D" in flag for flag in c["audit_flags"])
    assert payload["existing_labels_are_ground_truth"] is False
