"""SHA-256 evidence integrity, manifest creation, and scenario linkage.

All hashes in this module are computed from the actual bytes of files.  A
manifest never accepts a caller-supplied hash without checking the file.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

from .config import atomic_write_json


class EvidenceIntegrityError(RuntimeError):
    """Raised when an evidence file is missing, unreadable, or hash-mismatched."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def sha256_file(path: Union[str, Path]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def normalize_rel_path(root: Union[str, Path], file_path: Union[str, Path]) -> str:
    root_p = Path(root).resolve()
    p = Path(file_path)
    if not p.is_absolute():
        p = root_p / p
    p = p.resolve()
    try:
        return p.relative_to(root_p).as_posix()
    except ValueError:
        raise EvidenceIntegrityError(f"evidence file {p} is outside experiment root {root_p}")


def create_evidence_manifest(
    root: Union[str, Path],
    entries: Iterable[Dict[str, Any]],
    manifest_path: Union[str, Path],
    *,
    manifest_version: str = "1.0.0",
) -> Dict[str, Any]:
    """Create a manifest whose hashes are recomputed from real files.

    Entries with ``capture_status != CAPTURED`` must not have a file path and
    must not receive a fabricated hash.  Captured entries must point to an
    existing file inside ``root``.
    """
    root_p = Path(root).resolve()
    manifest_path = Path(manifest_path)
    if not manifest_path.is_absolute():
        manifest_path = root_p / manifest_path
    output: List[Dict[str, Any]] = []
    for entry in entries:
        item = dict(entry)
        status = str(item.get("capture_status") or "")
        if status == "CAPTURED":
            file_path = item.get("file_path")
            if not file_path:
                raise EvidenceIntegrityError("CAPTURED evidence requires file_path")
            abs_path = Path(file_path)
            if not abs_path.is_absolute():
                abs_path = root_p / abs_path
            if not abs_path.is_file():
                raise EvidenceIntegrityError(f"captured evidence file does not exist: {abs_path}")
            rel = normalize_rel_path(root_p, abs_path)
            actual = sha256_file(abs_path)
            supplied = item.get("sha256")
            if supplied and str(supplied).lower() != actual:
                raise EvidenceIntegrityError(
                    f"supplied sha256 differs from actual file hash for {rel}"
                )
            item["file_path"] = rel
            item["sha256"] = actual
            item["size_bytes"] = abs_path.stat().st_size
            item["immutable"] = True
        else:
            if item.get("sha256"):
                raise EvidenceIntegrityError("non-captured evidence must not carry a sha256")
            item.pop("sha256", None)
            item.pop("file_path", None)
            item["immutable"] = bool(item.get("immutable", False))
        output.append(item)
    manifest = {
        "schema": "corvus-automated-ground-truth-evidence-manifest/1.0",
        "manifest_version": manifest_version,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root_p),
        "entry_count": len(output),
        "entries": output,
    }
    atomic_write_json(manifest_path, manifest)
    return verify_evidence_manifest(root_p, manifest_path)


def verify_evidence_manifest(
    root: Union[str, Path],
    manifest_path: Union[str, Path],
) -> Dict[str, Any]:
    root_p = Path(root).resolve()
    manifest_path = Path(manifest_path)
    if not manifest_path.is_absolute():
        manifest_path = root_p / manifest_path
    if not manifest_path.is_file():
        return {
            "status": "NOT_AVAILABLE",
            "manifest_path": str(manifest_path),
            "checked": 0,
            "verified": 0,
            "changed": [],
            "missing": [],
            "errors": ["manifest file not found"],
        }
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "status": "ERROR",
            "manifest_path": str(manifest_path),
            "checked": 0,
            "verified": 0,
            "changed": [],
            "missing": [],
            "errors": [f"manifest unreadable: {exc}"],
        }
    changed: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    errors: List[str] = []
    checked = 0
    verified = 0
    for entry in manifest.get("entries", []):
        if entry.get("capture_status") != "CAPTURED":
            if entry.get("sha256") or entry.get("file_path"):
                errors.append(f"non-captured evidence has hash/path: {entry.get('evidence_id')}")
            continue
        checked += 1
        rel = entry.get("file_path")
        expected = str(entry.get("sha256") or "").lower()
        if not rel or not expected:
            errors.append(f"captured evidence missing path/hash: {entry.get('evidence_id')}")
            continue
        abs_path = root_p / rel
        if not abs_path.is_file():
            missing.append(
                {
                    "evidence_id": entry.get("evidence_id"),
                    "scenario_id": entry.get("scenario_id"),
                    "file_path": rel,
                    "expected_sha256": expected,
                }
            )
            continue
        actual = sha256_file(abs_path)
        if actual != expected:
            changed.append(
                {
                    "evidence_id": entry.get("evidence_id"),
                    "scenario_id": entry.get("scenario_id"),
                    "file_path": rel,
                    "expected_sha256": expected,
                    "actual_sha256": actual,
                }
            )
        else:
            verified += 1
    if changed or missing or errors:
        status = "MISMATCH" if changed else ("MISSING_FILES" if missing else "ERROR")
    else:
        status = "VERIFIED"
    return {
        "status": status,
        "manifest_path": str(manifest_path),
        "checked": checked,
        "verified": verified,
        "changed": changed,
        "missing": missing,
        "errors": errors,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


def verify_evidence_scenario_links(
    entries: Iterable[Dict[str, Any]],
    scenario_ids: Iterable[str],
) -> Dict[str, Any]:
    """Verify that captured evidence records reference known scenarios.

    Run-level scanner evidence may have ``scope`` set instead of a scenario id;
    all other entries must reference a scenario in the catalog.
    """
    known = set(scenario_ids)
    errors: List[str] = []
    linked = 0
    run_scoped = 0
    for entry in entries:
        sid = entry.get("scenario_id")
        if sid is None:
            if entry.get("scope") and str(entry.get("scope")).startswith("run:"):
                run_scoped += 1
                continue
            errors.append(f"evidence {entry.get('evidence_id')} has no scenario_id or run scope")
            continue
        if sid not in known:
            errors.append(f"evidence {entry.get('evidence_id')} references unknown scenario {sid}")
            continue
        if entry.get("capture_status") == "CAPTURED" and not entry.get("related_oracle_result"):
            # relation may be attached later by the oracle; linkage is still valid
            pass
        linked += 1
    return {
        "status": "VERIFIED" if not errors else "INVALID",
        "linked": linked,
        "run_scoped": run_scoped,
        "errors": errors,
    }
