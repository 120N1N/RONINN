"""Evidence Collection Engine for CORVUS.

This module collects *raw evidence* from what already exists (historical scan
findings and scanner output files) and stores it immutably.  It is deliberately
independent from:

* ``finding_validation.py`` (deterministic validity/verdict engine), and
* ``evidence_review.py`` (independent human ground-truth workflow).

Default policy is ``PASSIVE_COLLECTION``: no network requests are made.
``ACTIVE_COLLECTION`` is refused unless the caller supplies an explicit
``authorized_scope`` and an active-capture adapter is explicitly requested; the
engine never silently probes a target.

Every raw record gets a SHA-256 digest and provenance.  Evidence which the
source never produced is recorded with status ``NOT_CAPTURED_BY_SOURCE``; no
request, response, header, or body is ever fabricated.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from backend.core.evidence_completeness import assess_completeness
from backend.core.evidence_storage import EvidenceStore, sha256_bytes
from backend.utils.redaction import redact_text

COLLECTION_POLICIES = ("PASSIVE_COLLECTION", "ACTIVE_COLLECTION")
EVIDENCE_STATUSES = ("COMPLETE", "PARTIAL", "NOT_CAPTURED_BY_SOURCE", "COLLECTION_FAILED", "NOT_APPLICABLE")
ENGINE_VERSION = "evidence-collection-engine/1.0"

# Fields that may contain raw HTTP artifacts on a finding.  Values are stored
# byte-for-byte as strings; a dict value is serialized and the serialization
# method is recorded in provenance.
_HTTP_FIELDS = {
    "http_request": ("raw_request", "request_raw", "request"),
    "http_response_headers": ("raw_response_headers", "response_headers", "raw_headers", "http_response_headers"),
    "http_response_body": ("raw_response_body", "response_body", "raw_response", "raw_html", "body", "response"),
    "set_cookie_header": ("raw_set_cookie_header", "set_cookie"),
    "soft_404_baseline": ("soft_404_baseline", "baseline", "control_baseline"),
    "differential_proof": ("differential", "sqli_evidence", "differential_proof", "rate_limit_test", "xxe_proof"),
    # A DOM probe with state "none" (no reflection/execution) is not a
    # reflection artifact; only an explicit captured context/evidence counts.
    "reflection_context": ("reflection_context", "xss_evidence"),
    "paired_access_control_test": ("access_control_test", "idor_proof", "authorization_test", "paired_access_control_test"),
    "payload": ("payload", "poc"),
}

_CORE_TYPES = (
    "scanner_finding_record",
    "tool_output_log",
    "http_request",
    "http_response_headers",
    "http_response_body",
)

_SCANNER_TOOL_FILES = {
    "nuclei": ("nuclei.txt", "nuclei.json"),
    "dalfox": ("dalfox.txt",),
    "ffuf": ("ffuf.txt", "ffuf.json"),
    "sqlmap": ("sqlmap.txt",),
    "loxs": ("loxs.txt",),
}


def _utcnow() -> datetime:
    return datetime.utcnow()


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def _json_text(value: Any) -> Tuple[str, str]:
    if isinstance(value, str):
        return value, "verbatim_string"
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")), "json_reserialized"


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return value not in ({}, [])


def scanner_key(finding: Dict[str, Any]) -> str:
    src = " ".join(
        str(finding.get(k) or "")
        for k in ("source", "source_tool", "tools_detected")
    ).lower()
    ftype = str(finding.get("type") or "").lower()
    if "vulncore" in src or ftype in ("missing_hsts_header", "missing_subresource_integrity", "predictable_resource_id",
                                       "reflected_xss_potential", "technology_version_disclosure",
                                       "cookie_missing_secure", "cookie_missing_httponly"):
        return "vulncore"
    if "heuristic" in src:
        return "heuristic-core"
    for key in ("ffuf", "sqlmap", "dalfox", "nuclei", "loxs"):
        if key in src:
            return key
    if not src.strip():
        return "heuristic-core"
    return src.strip().split()[0][:40] or "generic"


def _safe_component(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(value or "unknown"))[:128] or "unknown"


def _find_existing_path(base: Path, candidates: Iterable[str]) -> Optional[Path]:
    for name in candidates:
        candidate = base / name
        if candidate.is_file():
            return candidate
    # sqlmap writes per-target files under sqlmap/targetN/...; the Executor still
    # saves the console output as sqlmap.txt, so no deeper probing is needed.
    return None


@dataclass
class ExtractedSource:
    evidence_type: str
    source_type: str
    status: str
    content: Optional[bytes] = None
    source_path: Optional[str] = None
    source_sha256: Optional[str] = None
    provenance: Dict[str, Any] = field(default_factory=dict)
    normalized: Dict[str, Any] = field(default_factory=dict)
    captured_at: Optional[datetime] = None


def _timestamp_from_finding(finding: Dict[str, Any], scan: Optional[Any] = None) -> Tuple[Optional[datetime], str]:
    for key in ("captured_at", "timestamp", "observed_at", "reviewed_at"):
        val = finding.get(key)
        if isinstance(val, datetime):
            return val, f"finding.{key}"
        if isinstance(val, str) and val.strip():
            try:
                return datetime.fromisoformat(val.replace("Z", "+00:00")).replace(tzinfo=None), f"finding.{key}"
            except ValueError:
                pass
    if scan is not None:
        val = getattr(scan, "finished_at", None) or getattr(scan, "created_at", None)
        if isinstance(val, datetime):
            return val, "scan.finished_at/created_at"
    return None, "NOT_AVAILABLE"


def extract_scanner_record(
    finding: Dict[str, Any],
    scan_id: Optional[str],
    output_dir: Path,
    tool: str,
) -> ExtractedSource:
    """Extract the raw scanner record for this finding.

    Preference order:
      1. exact line/item from the saved scanner output file (when the parser
         left a line/result index in ``raw_scanner_reference``);
      2. the finding's ``raw`` field (the parser's retained record);
      3. explicit ``NOT_CAPTURED_BY_SOURCE``.
    """
    ref = finding.get("raw_scanner_reference") if isinstance(finding.get("raw_scanner_reference"), dict) else {}
    candidate_files = _SCANNER_TOOL_FILES.get(tool, (f"{_safe_component(tool)}.txt",))
    out_path = _find_existing_path(output_dir, candidate_files)

    # ffuf parser stores result_index; ffuf.json contains the original JSON.
    if tool == "ffuf" and out_path is not None and out_path.suffix.lower() == ".json":
        try:
            raw_bytes = out_path.read_bytes()
            data = json.loads(raw_bytes.decode("utf-8", errors="replace"))
            results = data.get("results") if isinstance(data, dict) else None
            idx = ref.get("result_index")
            if isinstance(results, list) and isinstance(idx, int) and 0 <= idx < len(results):
                text = json.dumps(results[idx], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                return ExtractedSource(
                    evidence_type="scanner_finding_record",
                    source_type=tool,
                    status="COMPLETE",
                    content=text.encode("utf-8"),
                    source_path=str(out_path),
                    source_sha256=sha256_bytes(raw_bytes),
                    provenance={
                        "tool": tool,
                        "extraction": "ffuf.json results[result_index] (JSON re-serialized from original item)",
                        "result_index": idx,
                        "source_file_sha256": sha256_bytes(raw_bytes),
                    },
                )
        except Exception as exc:  # malformed scanner file is an explicit failure
            return ExtractedSource(
                evidence_type="scanner_finding_record", source_type=tool, status="COLLECTION_FAILED",
                source_path=str(out_path), provenance={"tool": tool, "error": str(exc), "extraction": "ffuf.json results[result_index]"},
            )

    if out_path is not None and out_path.suffix.lower() in (".txt", ".log"):
        try:
            raw_bytes = out_path.read_bytes()
            lines = raw_bytes.splitlines(keepends=True)
            idx = ref.get("line_index")
            if isinstance(idx, int) and 0 <= idx < len(lines):
                line = lines[idx]
                return ExtractedSource(
                    evidence_type="scanner_finding_record",
                    source_type=tool,
                    status="COMPLETE",
                    content=line,
                    source_path=str(out_path),
                    source_sha256=sha256_bytes(raw_bytes),
                    provenance={
                        "tool": tool,
                        "extraction": "exact line from saved scanner output",
                        "line_index": idx,
                        "source_file_sha256": sha256_bytes(raw_bytes),
                    },
                )
            # No line index: a single-line output can be matched unambiguously.
            nonempty = [ln for ln in lines if ln.strip()]
            if len(nonempty) == 1 and tool in ("sqlmap", "dalfox", "loxs"):
                return ExtractedSource(
                    evidence_type="scanner_finding_record", source_type=tool, status="COMPLETE",
                    content=nonempty[0], source_path=str(out_path), source_sha256=sha256_bytes(raw_bytes),
                    provenance={"tool": tool, "extraction": "single non-empty line from saved scanner output", "line_index": 0,
                                "source_file_sha256": sha256_bytes(raw_bytes)},
                )
        except Exception as exc:
            return ExtractedSource(
                evidence_type="scanner_finding_record", source_type=tool, status="COLLECTION_FAILED",
                source_path=str(out_path), provenance={"tool": tool, "error": str(exc)},
            )

    raw_value = finding.get("raw")
    if _nonempty(raw_value):
        text, method = _json_text(raw_value)
        return ExtractedSource(
            evidence_type="scanner_finding_record",
            source_type=tool,
            status="COMPLETE",
            content=text.encode("utf-8"),
            provenance={
                "tool": tool,
                "extraction": f"finding.raw ({method})",
                "parser_adapter": finding.get("adapter_version"),
                "raw_scanner_reference": ref or None,
                "note": "Parser-retained scanner record; not an HTTP request/response capture.",
            },
        )

    return ExtractedSource(
        evidence_type="scanner_finding_record", source_type=tool, status="NOT_CAPTURED_BY_SOURCE",
        provenance={"tool": tool, "reason": "No saved scanner line/item and finding.raw is empty"},
    )


def extract_tool_output_log(
    scan_id: Optional[str],
    output_dir: Path,
    tool: str,
) -> ExtractedSource:
    candidates = _SCANNER_TOOL_FILES.get(tool, (f"{_safe_component(tool)}.txt",))
    # Prefer the stdout/stderr log over a JSON report when both exist.
    log_names = [c for c in candidates if c.endswith(".txt")] or list(candidates)
    path = _find_existing_path(output_dir, log_names)
    if path is None:
        return ExtractedSource(
            evidence_type="tool_output_log", source_type=tool, status="NOT_CAPTURED_BY_SOURCE",
            provenance={"tool": tool, "searched_dir": str(output_dir), "searched_files": log_names,
                        "reason": "Scanner execution log was not present in tools_output"},
        )
    try:
        data = path.read_bytes()
        return ExtractedSource(
            evidence_type="tool_output_log", source_type=tool, status="COMPLETE", content=data,
            source_path=str(path), source_sha256=sha256_bytes(data),
            provenance={"tool": tool, "extraction": "entire saved scanner execution log", "source_file": str(path),
                        "source_file_sha256": sha256_bytes(data)},
        )
    except Exception as exc:
        return ExtractedSource(
            evidence_type="tool_output_log", source_type=tool, status="COLLECTION_FAILED",
            source_path=str(path), provenance={"tool": tool, "error": str(exc)},
        )


def extract_http_evidence(finding: Dict[str, Any], tool: str) -> List[ExtractedSource]:
    """Extract raw HTTP artifacts only when the finding already carries them."""
    out: List[ExtractedSource] = []
    # Some scanner JSON records (notably Nuclei) may embed raw request/response.
    embedded = finding.get("raw") if isinstance(finding.get("raw"), dict) else {}
    embedded_request = embedded.get("request") or embedded.get("raw_request")
    embedded_response = embedded.get("response") or embedded.get("raw_response")
    for etype, keys in _HTTP_FIELDS.items():
        value = next((finding.get(k) for k in keys if _nonempty(finding.get(k))), None)
        method = f"finding.{etype}"
        if value is None and etype == "http_request" and _nonempty(embedded_request):
            value, method = embedded_request, "finding.raw.request"
        if value is None and etype in ("http_response_headers", "http_response_body") and _nonempty(embedded_response):
            value, method = embedded_response, "finding.raw.response"
        if value is None:
            if etype in _CORE_TYPES or etype in (
                "set_cookie_header", "soft_404_baseline", "differential_proof",
                "reflection_context", "paired_access_control_test", "payload",
            ):
                # Only materialize optional missing items if relevant to the
                # category or explicitly expected; core HTTP types always get
                # an explicit missing record.
                out.append(ExtractedSource(
                    evidence_type=etype, source_type=tool, status="NOT_CAPTURED_BY_SOURCE",
                    provenance={
                        "tool": tool,
                        "reason": "Source scanner / CORVUS adapter did not persist this raw HTTP artifact",
                        "searched_fields": list(keys),
                    },
                ))
            continue
        text, ser_method = _json_text(value)
        # Set-Cookie can be a single header value without the header name.
        if etype == "set_cookie_header" and not re.match(r"(?i)^\s*set-cookie\s*:", text):
            text = "Set-Cookie: " + text
            ser_method += "+set_cookie_header_prefix"
        out.append(ExtractedSource(
            evidence_type=etype,
            source_type=tool,
            status="COMPLETE",
            content=text.encode("utf-8"),
            provenance={
                "tool": tool,
                "extraction": method,
                "serialization": ser_method,
                "note": "Stored byte-for-byte as present on the finding; raw is never redacted in storage.",
            },
        ))
    return out


def _redacted_preview(data: Optional[bytes], limit: int = 800) -> Optional[str]:
    if data is None:
        return None
    text = data.decode("utf-8", errors="replace")
    return redact_text(text[:limit])


class EvidenceCollectionEngine:
    """Collects raw evidence and persists immutable records + relationships."""

    def __init__(
        self,
        db: Optional[Session] = None,
        store: Optional[EvidenceStore] = None,
        output_root: Optional[os.PathLike | str] = None,
    ):
        self.db = db
        self.store = store or EvidenceStore()
        self.output_root = Path(output_root or os.getenv("CORVUS_TOOLS_OUTPUT_DIR") or "tools_output")

    # -- public API ---------------------------------------------------------
    def collect_for_finding(
        self,
        finding: Dict[str, Any],
        *,
        scan_id: Optional[str] = None,
        scan: Optional[Any] = None,
        run_id: Optional[str] = None,
        user_id: Optional[str] = None,
        policy: str = "PASSIVE_COLLECTION",
        authorized_scope: Optional[Iterable[str]] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        self._check_policy(finding, policy, authorized_scope)
        if not isinstance(finding, dict):
            raise TypeError("finding must be a dict")
        if not scan_id and scan is not None:
            scan_id = getattr(scan, "id", None)
        finding_id = str(finding.get("id") or finding.get("finding_id") or "")
        if not finding_id:
            raise ValueError("finding must have an id")

        tool = scanner_key(finding)
        output_dir = self.output_root / _safe_component(scan_id) if scan_id else self.output_root / "_no_scan"
        captured_at, ts_basis = _timestamp_from_finding(finding, scan)

        sources: List[ExtractedSource] = [extract_scanner_record(finding, scan_id, output_dir, tool)]
        sources.append(extract_tool_output_log(scan_id, output_dir, tool))
        sources.extend(extract_http_evidence(finding, tool))

        result_records: List[Dict[str, Any]] = []
        for src in sources:
            record = self._build_record(
                src, finding=finding, finding_id=finding_id, scan_id=scan_id, run_id=run_id,
                tool=tool, captured_at=src.captured_at or captured_at, timestamp_basis=ts_basis,
            )
            record["raw_path"] = None
            if src.content is not None:
                digest, size, path = self.store.put_raw(src.content)
                record["raw_sha256"] = digest
                record["raw_size"] = size
                record["raw_path"] = str(path)
                record["normalized"]["raw_preview_redacted"] = _redacted_preview(src.content)
                record["normalized"]["raw_sha256"] = digest
                record["normalized"]["raw_size"] = size
            result_records.append(record)

        persisted: List[Any] = []
        if persist and self.db is not None:
            persisted = [self._persist_record(rec, finding_id, scan_id, run_id, tool) for rec in result_records]
            result_records = [self._record_to_dict(r) for r in persisted]
            self._persist_completeness(finding, finding_id, scan_id, run_id, persisted)

        summary = self._summarize(result_records)
        summary.update({
            "engine": ENGINE_VERSION,
            "finding_id": finding_id,
            "scan_id": scan_id,
            "run_id": run_id,
            "tool": tool,
            "policy": policy,
            "network_requests": 0,
            "collection_complete": all(s != "COLLECTION_FAILED" for s in summary["status_counts"]),
        })
        return summary

    def collect_scan(
        self,
        scan: Any,
        *,
        policy: str = "PASSIVE_COLLECTION",
        authorized_scope: Optional[Iterable[str]] = None,
        user_id: Optional[str] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        findings = list(getattr(scan, "findings", None) or [])
        scan_id = getattr(scan, "id", None)
        target = getattr(scan, "target", None)
        run = None
        run_id = None
        if persist and self.db is not None:
            from backend.db import models
            run = models.EvidenceCollectionRun(
                scan_id=scan_id, target=target, policy=policy, status="RUNNING",
                collector=ENGINE_VERSION, created_by=user_id, network_requests=0,
            )
            self.db.add(run)
            self.db.commit()
            self.db.refresh(run)
            run_id = run.id
            self._audit("COLLECT_START", finding_id=None, scan_id=scan_id, actor_id=user_id,
                        details={"policy": policy, "run_id": run_id, "finding_count": len(findings)})

        per_finding = []
        errors = []
        try:
            for finding in findings:
                try:
                    per_finding.append(self.collect_for_finding(
                        finding, scan_id=scan_id, scan=scan, run_id=run_id, user_id=user_id,
                        policy=policy, authorized_scope=authorized_scope, persist=persist,
                    ))
                except Exception as exc:
                    errors.append({"finding_id": finding.get("id"), "error": str(exc)})
        finally:
            if run is not None:
                status = "COMPLETED" if not errors else "COMPLETED_WITH_ERRORS"
                run.status = status
                run.completed_at = _utcnow()
                run.summary = {
                    "findings_total": len(findings),
                    "findings_processed": len(per_finding),
                    "errors": errors[:50],
                    "status_counts": self._merge_counts(per_finding),
                    "engine": ENGINE_VERSION,
                    "policy": policy,
                    "network_requests": 0,
                }
                self.db.commit()
                self._audit("COLLECT_COMPLETED" if not errors else "COLLECT_COMPLETED_WITH_ERRORS",
                            finding_id=None, scan_id=scan_id, actor_id=user_id,
                            details={"run_id": run_id, "processed": len(per_finding), "errors": len(errors)})

        return {
            "run_id": run_id,
            "scan_id": scan_id,
            "target": target,
            "policy": policy,
            "engine": ENGINE_VERSION,
            "network_requests": 0,
            "findings_total": len(findings),
            "findings_processed": len(per_finding),
            "errors": errors,
            "status_counts": self._merge_counts(per_finding),
            "per_finding": per_finding,
        }

    # -- policy -------------------------------------------------------------
    @staticmethod
    def _check_policy(finding: Dict[str, Any], policy: str, authorized_scope: Optional[Iterable[str]]) -> None:
        if policy not in COLLECTION_POLICIES:
            raise ValueError(f"unsupported collection policy: {policy}")
        if policy == "ACTIVE_COLLECTION":
            scope = [str(s).strip().lower() for s in (authorized_scope or []) if str(s).strip()]
            if not scope:
                raise PermissionError(
                    "ACTIVE_COLLECTION requires an explicit written authorized_scope; "
                    "use PASSIVE_COLLECTION when authorization is not available"
                )
            target = str(finding.get("endpoint") or finding.get("location") or "")
            host = (urlsplit(target).hostname or "").lower() if "://" in target else target.lower()
            if host and not any(host == s or host.endswith("." + s) for s in scope):
                raise PermissionError(f"target host {host!r} is outside authorized_scope")
            # This engine intentionally has no generic active probing adapter.
            # Active capture must go through an explicit lab/authorized runner.
            raise PermissionError(
                "ACTIVE_COLLECTION is not performed by the offline collection engine; "
                "supply captured raw evidence from an authorized lab runner"
            )

    # -- record construction ------------------------------------------------
    def _build_record(
        self,
        src: ExtractedSource,
        *,
        finding: Dict[str, Any],
        finding_id: str,
        scan_id: Optional[str],
        run_id: Optional[str],
        tool: str,
        captured_at: Optional[datetime],
        timestamp_basis: str,
    ) -> Dict[str, Any]:
        sha = src.source_sha256 or (sha256_bytes(src.content) if src.content is not None else None)
        meta = {
            "finding_id": finding_id,
            "scan_id": scan_id,
            "category": finding.get("type") or finding.get("name"),
            "endpoint": finding.get("endpoint") or finding.get("location"),
            "scanner": tool,
            "source_tool": finding.get("source"),
            "evidence_status": src.status,
            "hash_algorithm": "SHA-256",
            "raw_sha256": sha,
            "raw_size": len(src.content) if src.content is not None else None,
            "collector": ENGINE_VERSION,
            "collection_policy": "PASSIVE_COLLECTION",
            "redaction": "Presentation layer only; raw object is stored unmodified and access-controlled.",
        }
        provenance = {
            "schema": "evidence-provenance/1.0",
            "source_type": src.source_type,
            "source_tool": tool,
            "source_path": src.source_path,
            "source_file_sha256": src.source_sha256,
            "extraction": src.provenance,
            "finding_id": finding_id,
            "scan_id": scan_id,
            "run_id": run_id,
            "collected_at": _utcnow().isoformat(),
            "captured_at": _iso(captured_at),
            "timestamp_basis": timestamp_basis,
            "immutable": True,
        }
        normalized = {
            "schema": "evidence-normalized/1.0",
            "evidence_type": src.evidence_type,
            "status": src.status,
            "source_tool": tool,
            "finding_id": finding_id,
            "scan_id": scan_id,
            "sha256": sha,
            "redaction_applied": True,
            **src.normalized,
        }
        return {
            "id": None,
            "finding_id": finding_id,
            "scan_id": scan_id,
            "run_id": run_id,
            "source_tool": tool,
            "source_type": src.source_type,
            "evidence_type": src.evidence_type,
            "status": src.status,
            "raw_path": None,
            "raw_sha256": sha if src.content is not None else None,
            "raw_size": len(src.content) if src.content is not None else None,
            "normalized": normalized,
            "extra_metadata": meta,
            "provenance": provenance,
            "captured_at": captured_at,
            "collected_at": _utcnow(),
            "immutable": True,
            "version": 1,
        }

    def _record_to_dict(self, rec: Any) -> Dict[str, Any]:
        return {
            "id": rec.id,
            "finding_id": rec.finding_id,
            "scan_id": rec.scan_id,
            "run_id": rec.run_id,
            "source_tool": rec.source_tool,
            "source_type": rec.source_type,
            "evidence_type": rec.evidence_type,
            "status": rec.status,
            "raw_path": rec.raw_path,
            "raw_sha256": rec.raw_sha256,
            "raw_size": rec.raw_size,
            "normalized": rec.normalized or {},
            "metadata": rec.extra_metadata or {},
            "provenance": rec.provenance or {},
            "captured_at": _iso(rec.captured_at),
            "collected_at": _iso(rec.collected_at),
            "immutable": rec.immutable,
            "version": rec.version,
        }

    # -- persistence --------------------------------------------------------
    def _persist_record(
        self,
        rec: Dict[str, Any],
        finding_id: str,
        scan_id: Optional[str],
        run_id: Optional[str],
        tool: str,
    ) -> Any:
        from backend.db import models
        q = self.db.query(models.EvidenceRecord).filter(
            models.EvidenceRecord.finding_id == finding_id,
            models.EvidenceRecord.evidence_type == rec["evidence_type"],
            models.EvidenceRecord.source_tool == tool,
        )
        if scan_id:
            q = q.filter(models.EvidenceRecord.scan_id == scan_id)
        else:
            q = q.filter(models.EvidenceRecord.scan_id.is_(None))
        existing = q.order_by(models.EvidenceRecord.version.desc()).all()
        if rec["raw_sha256"]:
            same = next((r for r in existing if r.raw_sha256 == rec["raw_sha256"]), None)
            if same is not None:
                return same
        version = (max((r.version or 0 for r in existing), default=0) + 1)
        obj = models.EvidenceRecord(
            finding_id=finding_id, scan_id=scan_id, run_id=run_id, source_tool=tool,
            source_type=rec["source_type"], evidence_type=rec["evidence_type"], status=rec["status"],
            raw_path=rec["raw_path"], raw_sha256=rec["raw_sha256"], raw_size=rec["raw_size"],
            normalized=rec["normalized"], extra_metadata=rec["extra_metadata"], provenance=rec["provenance"],
            captured_at=rec["captured_at"], collected_at=rec["collected_at"], immutable=True, version=version,
        )
        self.db.add(obj)
        self.db.flush()
        for key, value in (rec["extra_metadata"] or {}).items():
            self.db.add(models.EvidenceMetadata(evidence_id=obj.id, key=str(key), value=value))
        rels = [
            ("finding", finding_id, "EVIDENCE_FOR_FINDING"),
            ("collection_run", run_id, "COLLECTED_IN_RUN") if run_id else None,
            ("scan", scan_id, "BELONGS_TO_SCAN") if scan_id else None,
            ("tool", tool, "PRODUCED_BY_TOOL"),
            ("source_file", rec["provenance"].get("source_path"), "EXTRACTED_FROM") if rec["provenance"].get("source_path") else None,
        ]
        for rel in rels:
            if not rel:
                continue
            self.db.add(models.EvidenceRelationship(
                evidence_id=obj.id, related_type=rel[0], related_id=str(rel[1]), relation=rel[2],
                extra_metadata={"finding_id": finding_id, "scan_id": scan_id},
            ))
        self.db.commit()
        self.db.refresh(obj)
        self._audit("EVIDENCE_RECORD_CREATED", finding_id=finding_id, scan_id=scan_id, evidence_id=obj.id,
                    details={"evidence_type": obj.evidence_type, "status": obj.status, "sha256": obj.raw_sha256,
                             "version": obj.version, "immutable": True})
        return obj

    def _persist_completeness(self, finding: Dict[str, Any], finding_id: str, scan_id: Optional[str],
                              run_id: Optional[str], records: List[Any]) -> Any:
        from backend.db import models
        assessment = assess_completeness(finding, evidence_records=records)
        prev = self.db.query(models.EvidenceCompletenessResult).filter(
            models.EvidenceCompletenessResult.finding_id == finding_id,
            models.EvidenceCompletenessResult.scan_id == scan_id,
        ).order_by(models.EvidenceCompletenessResult.version.desc()).first() if scan_id else None
        row = models.EvidenceCompletenessResult(
            finding_id=finding_id, scan_id=scan_id, run_id=run_id, category=assessment["category"],
            status=assessment["status"], score=assessment["score"], required=assessment["required"],
            present=assessment["present"], missing=assessment["missing"], notes=assessment["notes"],
            version=((prev.version if prev else 0) + 1),
        )
        self.db.add(row)
        self.db.commit()
        return row

    # -- audit/summary ------------------------------------------------------
    def _audit(self, action: str, *, finding_id: Optional[str], scan_id: Optional[str],
               actor_id: Optional[str] = None, evidence_id: Optional[str] = None, details: Optional[dict] = None) -> None:
        if self.db is None:
            return
        from backend.db import models
        self.db.add(models.EvidenceAuditLog(
            evidence_id=evidence_id, finding_id=finding_id, scan_id=scan_id,
            actor_id=actor_id, action=action, details=details or {},
        ))
        self.db.commit()

    @staticmethod
    def _summarize(records: List[Dict[str, Any]]) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        by_type: Dict[str, Dict[str, int]] = {}
        for rec in records:
            st = rec.get("status") or "UNKNOWN"
            counts[st] = counts.get(st, 0) + 1
            by_type.setdefault(rec.get("evidence_type") or "unknown", {})
            by_type[rec["evidence_type"]][st] = by_type[rec["evidence_type"]].get(st, 0) + 1
        return {"records_total": len(records), "status_counts": counts, "by_evidence_type": by_type,
                "records": records}

    @staticmethod
    def _merge_counts(per_finding: List[Dict[str, Any]]) -> Dict[str, int]:
        merged: Dict[str, int] = {}
        for item in per_finding:
            for k, v in (item.get("status_counts") or {}).items():
                merged[k] = merged.get(k, 0) + v
        return merged
