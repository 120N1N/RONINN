"""Raw scanner -> normalized finding reconciliation (Phase 7).

Every adapter output must be traceable:
- ``raw_scanner_reference`` (where the record came from)
- ``adapter_version`` and ``parsing_status``
- ``evidence_provenance``
- whether the record was forwarded as a canonical finding, merged as a
  within-scan duplicate, or dropped with an explicit exclusion reason.

The reconciler is pure/offline: it never performs network I/O and never
mutates historical artifacts. It only annotates the in-memory findings of the
current scan and returns a JSON-serializable reconciliation report that the
orchestrator stores in ``scan.tool_outputs['scanner_reconciliation']``.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.utils.normalizer import Normalizer

SCHEMA_VERSION = 1

ADAPTER_VERSIONS = {
    "ffuf": "ffuf-json-adapter/1.1",
    "loxs": "loxs-text-adapter/1.1",
    "sqlmap": "sqlmap-text-adapter/1.0",
    "dalfox": "dalfox-json-text-adapter/1.0",
    "nuclei": "nuclei-jsonl-adapter/1.0",
    "vulncore": "vulncore-adapter/1.0",
    "heuristic-core": "heuristic-core/1.0",
    "jssecret": "jssecret-adapter/1.0",
    "ssrf-validator": "ssrf-validator/1.0",
    "dos-validator": "dos-validator/1.0",
}
DEFAULT_ADAPTER_VERSION = "generic-adapter/1.0"


def adapter_key_for(finding: Dict[str, Any]) -> str:
    """Map a finding's source field(s) to a canonical adapter key.

    ``source`` (the original reporting tool) takes precedence over
    ``tools_detected`` because ``Normalizer.deduplicate`` merges cross-tool
    consensus tokens into the canonical finding after deduplication.
    """
    def _match(text: str) -> Optional[str]:
        if not text:
            return None
        if "vulncore" in text:
            return "vulncore"
        if "heuristic" in text:
            return "heuristic-core"
        if "ssrf" in text:
            return "ssrf-validator"
        if "dos" in text:
            return "dos-validator"
        if "jssecret" in text:
            return "jssecret"
        for key in ("ffuf", "loxs", "sqlmap", "dalfox", "nuclei"):
            if key in text:
                return key
        return None

    ftype = str(finding.get("type") or finding.get("name") or "").lower()
    if "sensitive_data_exposure_external_js" in ftype or ftype == "exposed_source_map":
        return "jssecret"

    source = str(finding.get("source") or "").strip().lower()
    matched = _match(source)
    if matched:
        return matched

    raw_parts: List[str] = []
    for key in ("source", "tools_detected", "tools"):
        val = finding.get(key)
        if isinstance(val, (list, tuple, set)):
            raw_parts.extend(str(v) for v in val)
        elif val:
            raw_parts.append(str(val))
    src = " ".join(raw_parts).strip().lower()
    matched = _match(src)
    if matched:
        return matched
    if not src:
        return "heuristic-core"
    return src.split()[0][:40] or "generic"


def _raw_digest(raw: Any) -> Optional[str]:
    if raw in (None, "", {}, []):
        return None
    try:
        if isinstance(raw, str):
            payload = raw
        else:
            payload = json.dumps(raw, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8", "ignore")).hexdigest()[:16]
    except Exception:
        return None


def _record_reference(finding: Dict[str, Any], idx: int, adapter: str) -> Dict[str, Any]:
    existing = finding.get("raw_scanner_reference")
    ref = dict(existing) if isinstance(existing, dict) else {}
    ref.setdefault("tool", adapter)
    ref["raw_record_index"] = idx
    ref["raw_sha256_prefix"] = _raw_digest(finding.get("raw"))
    ref["raw_retained"] = finding.get("raw") not in (None, "", {}, [])
    return ref


def reconcile_findings(
    raw_findings: List[Dict[str, Any]],
    normalized_findings: List[Dict[str, Any]],
    target: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Annotate normalized findings and build a raw-vs-normalized report.

    ``normalized_findings`` must be the output list of
    ``Normalizer.deduplicate`` for the same ``raw_findings`` so that canonical
    objects can be matched by the normalizer fingerprint.
    """
    raw_list = [f for f in (raw_findings or []) if isinstance(f, dict)]
    norm_list = [f for f in (normalized_findings or []) if isinstance(f, dict)]

    canonical_by_hash: Dict[str, Dict[str, Any]] = {}
    for f in norm_list:
        try:
            h = Normalizer.generate_finding_hash(f)
        except Exception:
            h = ""
        if h and h not in canonical_by_hash:
            canonical_by_hash[h] = f

    records: List[Dict[str, Any]] = []
    adapter_stats: Dict[str, Dict[str, Any]] = {}
    final_refs: Dict[int, List[Dict[str, Any]]] = {}
    first_record_for_hash: Dict[str, int] = {}

    for idx, raw in enumerate(raw_list):
        try:
            h = Normalizer.generate_finding_hash(raw)
        except Exception:
            h = ""
        canonical = canonical_by_hash.get(h) if h else None
        adapter = adapter_key_for(raw)
        version = str(raw.get("adapter_version") or ADAPTER_VERSIONS.get(adapter, DEFAULT_ADAPTER_VERSION))
        parsing_status = str(raw.get("parsing_status") or "PARSED")
        reference = _record_reference(raw, idx, adapter)
        provenance = (
            (canonical or {}).get("evidence_provenance")
            or raw.get("evidence_provenance")
            or "UNKNOWN"
        )

        if canonical is None:
            normalization_status = "DROPPED"
            exclusion_reason = "NOT_IN_FINAL_OUTPUT"
        elif h in first_record_for_hash:
            normalization_status = "MERGED_AS_DUPLICATE"
            exclusion_reason = "WITHIN_SCAN_DUPLICATE_MERGED"
        else:
            normalization_status = "FORWARDED_CANONICAL"
            exclusion_reason = None
            first_record_for_hash[h] = idx

        record = {
            "raw_record_index": idx,
            "tool": adapter,
            "adapter_version": version,
            "parsing_status": parsing_status,
            "evidence_provenance": provenance,
            "raw_scanner_reference": reference,
            "normalized_finding_id": canonical.get("id") if canonical is not None else None,
            "normalization_status": normalization_status,
            "exclusion_reason": exclusion_reason,
            "endpoint": str(raw.get("endpoint") or raw.get("location") or raw.get("url") or ""),
            "type": raw.get("type") or raw.get("name"),
        }
        records.append(record)

        stats = adapter_stats.setdefault(adapter, {
            "adapter_version": version,
            "raw_records": 0,
            "forwarded_canonical": 0,
            "merged_as_duplicate": 0,
            "dropped": 0,
            "parsing_statuses": {},
        })
        stats["raw_records"] += 1
        stats["parsing_statuses"][parsing_status] = stats["parsing_statuses"].get(parsing_status, 0) + 1
        if normalization_status == "FORWARDED_CANONICAL":
            stats["forwarded_canonical"] += 1
        elif normalization_status == "MERGED_AS_DUPLICATE":
            stats["merged_as_duplicate"] += 1
        else:
            stats["dropped"] += 1
        if canonical is not None:
            final_refs.setdefault(id(canonical), []).append(record)

    # Enrich canonical findings with adapter metadata + reconciliation provenance.
    for f in norm_list:
        refs = final_refs.get(id(f), [])
        first = refs[0] if refs else None
        adapter = first["tool"] if first else adapter_key_for(f)
        version = str(
            f.get("adapter_version")
            or (first["adapter_version"] if first else ADAPTER_VERSIONS.get(adapter, DEFAULT_ADAPTER_VERSION))
        )
        f.setdefault("source_tool", adapter)
        f["adapter_version"] = version
        f.setdefault("parsing_status", first["parsing_status"] if first else "PARSED")
        existing_ref = f.get("raw_scanner_reference")
        merged_refs = []
        for r in refs:
            merged_refs.append({
                "raw_record_index": r["raw_record_index"],
                "normalization_status": r["normalization_status"],
                "raw_sha256_prefix": r["raw_scanner_reference"].get("raw_sha256_prefix"),
            })
        ref_block = dict(existing_ref) if isinstance(existing_ref, dict) else {}
        ref_block.update({
            "tool": adapter,
            "adapter_version": version,
            "records": merged_refs,
            "record_count": len(merged_refs),
            "duplicate_record_indices": [
                r["raw_record_index"] for r in refs
                if r["normalization_status"] == "MERGED_AS_DUPLICATE"
            ],
        })
        f["raw_scanner_reference"] = ref_block
        f["reconciliation_status"] = (
            "CANONICAL_WITH_MERGED_DUPLICATES" if len(refs) > 1 else "FORWARDED_CANONICAL"
        )
        f["normalization_status"] = "FORWARDED_CANONICAL"
        if len(refs) > 1:
            f["merged_raw_record_indices"] = [r["raw_record_index"] for r in refs[1:]]

    forwarded = sum(1 for r in records if r["normalization_status"] == "FORWARDED_CANONICAL")
    merged = sum(1 for r in records if r["normalization_status"] == "MERGED_AS_DUPLICATE")
    dropped = sum(1 for r in records if r["normalization_status"] == "DROPPED")
    total_raw = len(raw_list)
    total_norm = len(norm_list)

    report = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.utcnow().isoformat(),
        "target": target,
        "raw_records_total": total_raw,
        "normalized_findings_total": total_norm,
        "forwarded_canonical": forwarded,
        "merged_as_duplicate": merged,
        "dropped": dropped,
        "reconciliation_ok": (
            forwarded == total_norm
            and (forwarded + merged + dropped) == total_raw
            and dropped == 0
        ),
        "adapters": adapter_stats,
        "records": records,
    }
    return norm_list, report
