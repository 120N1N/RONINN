from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey, Boolean, Float
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime
import uuid

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    photo_url = Column(String, nullable=True)
    hashed_password = Column(String)
    # Role is used to gate access to unredacted raw evidence. Existing installs
    # receive this column through the evidence-engine Alembic migration.
    role = Column(String(32), nullable=False, default="analyst", server_default="analyst")
    scans = relationship("Scan", back_populates="owner")

class Scan(Base):
    __tablename__ = "scans"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    target = Column(String)
    target_hash = Column(String, index=True, nullable=True)
    mode = Column(String)
    config_snapshot = Column(JSON, nullable=True)
    status = Column(String, default="PENDING")
    progress = Column(Integer, default=0)
    current_step = Column(String, default="INITIALIZING")
    findings = Column(JSON, default=[])
    tool_outputs = Column(MutableDict.as_mutable(JSON), default=dict)
    recon = Column(JSON, default={})
    ai_summary = Column(JSON, nullable=True)
    logs = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_scan_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    parent_scan_id = Column(String, ForeignKey("scans.id"), nullable=True)
    user_id = Column(String, ForeignKey("users.id"))
    owner = relationship("User", back_populates="scans")

class VulnerabilityFingerprint(Base):
    __tablename__ = "vulnerability_fingerprints"
    id = Column(Integer, primary_key=True, autoincrement=True)
    fingerprint = Column(String(64), unique=True, index=True) # SHA256 of endpoint+vuln_type+parameter
    first_seen_scan_id = Column(String, ForeignKey("scans.id"))
    last_seen_scan_id = Column(String, ForeignKey("scans.id"))

class LLMApiKey(Base):
    __tablename__ = "llm_api_keys"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    provider = Column(String(50), nullable=False)
    name = Column(String(100), nullable=True)
    api_key = Column(String, nullable=False) # stored encrypted
    model = Column(String(100), nullable=True) # stored chosen model
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner = relationship("User")

class PreprocessedDataset(Base):
    __tablename__ = "preprocessed_datasets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    rows = Column(Integer)
    features = Column(Integer)
    file_path = Column(String(512))
    created_at = Column(DateTime, default=datetime.utcnow)
    owner = relationship("User")

class TrainedModel(Base):
    __tablename__ = "trained_models"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    dataset_id = Column(Integer, ForeignKey("preprocessed_datasets.id"), nullable=False)
    name = Column(String(255))
    params = Column(JSON)
    metrics = Column(JSON)
    model_path = Column(String(512))
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner = relationship("User")
    dataset = relationship("PreprocessedDataset")

class UserApiConfig(Base):
    """User-managed generic HTTP API endpoint (not tied to specific LLM providers)."""
    __tablename__ = "user_api_configs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    url = Column(String(1024), nullable=False)
    api_key = Column(String, nullable=True)  # stored encrypted
    auth_header = Column(String(120), default="Authorization")
    auth_prefix = Column(String(40), default="Bearer ")
    headers = Column(JSON, default=dict)
    model = Column(String(200), nullable=True)
    body_template = Column(JSON, nullable=True)
    response_path = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner = relationship("User")


class McpServerConfig(Base):
    """User-managed MCP server (e.g. Burp Suite MCP Server extension)."""
    __tablename__ = "mcp_server_configs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    url = Column(String(1024), nullable=False)
    headers = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner = relationship("User")


class DeepValidateLog(Base):
    __tablename__ = "deep_validate_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    target = Column(String(255), nullable=True) # Domain or IP
    endpoint = Column(String(512), nullable=False)
    status = Column(String(50), nullable=False) # e.g., 'success', 'timeout', 'rejected_private_ip'
    timestamp = Column(DateTime, default=datetime.utcnow)
    owner = relationship("User")


# ---------------------------------------------------------------------------
# Evidence-Based Ground Truth Establishment (evidence engine)
# ---------------------------------------------------------------------------

class EvidenceCollectionRun(Base):
    """One immutable-evidence collection pass for a scan/finding set.

    Collection is deliberately separate from validation.  ``collection_policy``
    defaults to PASSIVE_COLLECTION (no network requests); active collection is
    rejected by the engine unless an explicit authorized scope is supplied.
    """
    __tablename__ = "evidence_collection_runs"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    target = Column(String(512), nullable=True)
    policy = Column(String(64), nullable=False, default="PASSIVE_COLLECTION")
    status = Column(String(32), nullable=False, default="COMPLETED")
    collector = Column(String(120), nullable=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    network_requests = Column(Integer, nullable=False, default=0)
    summary = Column(JSON, default=dict)
    error = Column(String(1024), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    records = relationship("EvidenceRecord", back_populates="run")


class EvidenceRecord(Base):
    """Immutable raw evidence record with SHA-256 content addressing.

    ``raw_content`` is intentionally NOT stored in the database.  The original
    bytes live in the immutable content-addressed store at ``raw_path`` and are
    verified against ``raw_sha256`` on every read.  ``normalized`` holds a
    derived, non-authoritative copy used by the viewer.
    """
    __tablename__ = "evidence_records"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    finding_id = Column(String(128), nullable=False, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    run_id = Column(String, ForeignKey("evidence_collection_runs.id"), nullable=True, index=True)
    source_tool = Column(String(80), nullable=True)
    source_type = Column(String(64), nullable=False, default="scanner")
    evidence_type = Column(String(64), nullable=False)
    status = Column(String(40), nullable=False, default="NOT_CAPTURED_BY_SOURCE")
    raw_path = Column(String(1024), nullable=True)
    raw_sha256 = Column(String(64), nullable=True, index=True)
    raw_size = Column(Integer, nullable=True)
    normalized = Column(JSON, default=dict)
    extra_metadata = Column("metadata", JSON, default=dict)
    provenance = Column(JSON, default=dict)
    captured_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, default=datetime.utcnow)
    immutable = Column(Boolean, nullable=False, default=True)
    version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("EvidenceCollectionRun", back_populates="records")
    metadata_rows = relationship("EvidenceMetadata", back_populates="evidence", cascade="all, delete-orphan")
    relationships = relationship("EvidenceRelationship", back_populates="evidence", cascade="all, delete-orphan")


class EvidenceMetadata(Base):
    __tablename__ = "evidence_metadata"
    id = Column(Integer, primary_key=True, autoincrement=True)
    evidence_id = Column(String, ForeignKey("evidence_records.id"), nullable=False, index=True)
    key = Column(String(128), nullable=False)
    value = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    evidence = relationship("EvidenceRecord", back_populates="metadata_rows")


class EvidenceRelationship(Base):
    __tablename__ = "evidence_relationships"
    id = Column(Integer, primary_key=True, autoincrement=True)
    evidence_id = Column(String, ForeignKey("evidence_records.id"), nullable=False, index=True)
    related_type = Column(String(64), nullable=False)
    related_id = Column(String(256), nullable=False, index=True)
    relation = Column(String(64), nullable=False, default="DERIVED_FROM")
    extra_metadata = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    evidence = relationship("EvidenceRecord", back_populates="relationships")


class EvidenceCompletenessResult(Base):
    __tablename__ = "evidence_completeness_results"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    finding_id = Column(String(128), nullable=False, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    run_id = Column(String, ForeignKey("evidence_collection_runs.id"), nullable=True, index=True)
    category = Column(String(64), nullable=False)
    status = Column(String(40), nullable=False)
    score = Column(Float, nullable=False, default=0.0)
    required = Column(JSON, default=list)
    present = Column(JSON, default=list)
    missing = Column(JSON, default=list)
    notes = Column(JSON, default=list)
    version = Column(Integer, nullable=False, default=1)
    assessed_at = Column(DateTime, default=datetime.utcnow)


class ReviewerAssignment(Base):
    __tablename__ = "reviewer_assignments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    finding_id = Column(String(128), nullable=False, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    reviewer_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    reviewer_role = Column(String(32), nullable=False, default="REVIEWER_A")
    status = Column(String(32), nullable=False, default="ASSIGNED")
    assigned_by = Column(String, ForeignKey("users.id"), nullable=True)
    assigned_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class ReviewerDecision(Base):
    __tablename__ = "reviewer_decisions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    assignment_id = Column(String, ForeignKey("reviewer_assignments.id"), nullable=True, index=True)
    finding_id = Column(String(128), nullable=False, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    reviewer_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    reviewer_role = Column(String(32), nullable=False, default="REVIEWER_A")
    decision = Column(String(32), nullable=False)
    confidence = Column(Float, nullable=True)
    rationale = Column(String(4000), nullable=True)
    evidence_refs = Column(JSON, default=list)
    version = Column(Integer, nullable=False, default=1)
    superseded_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AdjudicationRecord(Base):
    __tablename__ = "adjudication_records"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    finding_id = Column(String(128), nullable=False, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    adjudicator_id = Column(String, ForeignKey("users.id"), nullable=False)
    final_label = Column(String(32), nullable=False)
    rationale = Column(String(4000), nullable=True)
    reviewer_a_decision_id = Column(String, ForeignKey("reviewer_decisions.id"), nullable=True)
    reviewer_b_decision_id = Column(String, ForeignKey("reviewer_decisions.id"), nullable=True)
    disagreement = Column(Boolean, nullable=False, default=False)
    version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class EvidenceAuditLog(Base):
    __tablename__ = "evidence_audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    evidence_id = Column(String, ForeignKey("evidence_records.id"), nullable=True, index=True)
    finding_id = Column(String(128), nullable=True, index=True)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=True, index=True)
    actor_id = Column(String, ForeignKey("users.id"), nullable=True)
    action = Column(String(64), nullable=False)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
