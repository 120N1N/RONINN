from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey, Boolean, Float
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
    tool_outputs = Column(JSON, default={})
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
