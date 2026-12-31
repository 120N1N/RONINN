"""Immutable, content-addressed storage for raw evidence.

Raw evidence is written once under its SHA-256 digest.  Existing objects are
never overwritten: if a caller supplies different bytes for an existing hash
(which should be cryptographically impossible) an ``EvidenceIntegrityError`` is
raised.  Normalized copies are kept in a separate directory so synchronising a
derived view can never mutate the raw artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union


class EvidenceIntegrityError(RuntimeError):
    """Raised when stored raw evidence fails its SHA-256 integrity check."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


class EvidenceStore:
    """Filesystem-backed immutable raw store + separate normalized store."""

    def __init__(self, root: Optional[Union[str, Path]] = None):
        env_root = os.getenv("CORVUS_EVIDENCE_DIR")
        # Deterministic default next to the repository's runtime artifacts.
        default_root = Path(__file__).resolve().parents[2] / "evidence_store"
        self.root = Path(root or env_root or default_root).resolve()
        self.raw_root = self.root / "raw"
        self.normalized_root = self.root / "normalized"

    def path_for(self, sha256: str) -> Path:
        digest = str(sha256).lower()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid SHA-256 digest")
        return self.raw_root / digest[:2] / digest[2:4] / f"{digest}.bin"

    def put_raw(self, content: Union[bytes, str], *, expected_sha256: Optional[str] = None) -> Tuple[str, int, Path]:
        """Store bytes immutably.  Returns (sha256, size, path)."""
        data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        digest = sha256_bytes(data)
        if expected_sha256 and digest.lower() != str(expected_sha256).lower():
            raise EvidenceIntegrityError(
                f"raw content hash mismatch: expected {expected_sha256}, got {digest}"
            )
        target = self.path_for(digest)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            existing = target.read_bytes()
            if sha256_bytes(existing) != digest:
                raise EvidenceIntegrityError(f"existing immutable object {digest} is corrupted")
            return digest, len(data), target
        # Atomic create; never replace an existing object.
        fd, tmp_name = tempfile.mkstemp(prefix=".raw-", dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            try:
                os.chmod(tmp_name, 0o444)
            except OSError:
                pass
            try:
                # os.link fails if target already exists, preserving immutability.
                os.link(tmp_name, target)
            except FileExistsError:
                pass
            except OSError:
                if not target.exists():
                    os.replace(tmp_name, target)
            try:
                os.chmod(target, 0o444)
            except OSError:
                pass
        finally:
            try:
                if os.path.exists(tmp_name):
                    os.chmod(tmp_name, 0o666)
                    os.unlink(tmp_name)
            except OSError:
                pass
        if target.exists() and sha256_bytes(target.read_bytes()) != digest:
            raise EvidenceIntegrityError(f"immutable object {digest} verification failed")
        return digest, len(data), target

    def read_raw(self, sha256: str, verify: bool = True) -> bytes:
        target = self.path_for(sha256)
        if not target.is_file():
            raise FileNotFoundError(f"raw evidence object not found: {sha256}")
        data = target.read_bytes()
        if verify and sha256_bytes(data) != str(sha256).lower():
            raise EvidenceIntegrityError(f"raw evidence {sha256} failed integrity verification")
        return data

    def put_normalized(self, sha256: str, payload: Any) -> Path:
        """Write a derived normalized copy; separate from raw storage."""
        self.normalized_root.mkdir(parents=True, exist_ok=True)
        target = self.normalized_root / f"{str(sha256).lower()}.json"
        text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        if target.exists():
            return target
        fd, tmp_name = tempfile.mkstemp(prefix=".norm-", dir=str(self.normalized_root))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp_name, target)
        finally:
            try:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
            except OSError:
                pass
        return target

    def verify_all(self) -> Dict[str, Any]:
        """Verify every raw object in the store (used by tests/audits)."""
        checked = 0
        errors = []
        if self.raw_root.is_dir():
            for path in self.raw_root.rglob("*.bin"):
                checked += 1
                expected = path.stem
                actual = sha256_bytes(path.read_bytes())
                if actual != expected:
                    errors.append({"path": str(path), "expected": expected, "actual": actual})
        return {"checked": checked, "errors": errors, "ok": not errors, "verified_at": datetime.now(timezone.utc).isoformat()}
