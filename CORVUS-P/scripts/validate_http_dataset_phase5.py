# -*- coding: utf-8 -*-
"""Phase 5 validator for the 17-field human-labeled HTTP dataset schema.

Usage:
    python scripts/validate_http_dataset_phase5.py [--dataset PATH] [--json]

Read-only. If the dataset file is absent or has zero data rows, reports
NOT_AVAILABLE with metrics=null. Never invents labels or metrics.
Exit code 0 when schema is valid (including NOT_AVAILABLE), 2 on validation error.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = REPO / "experiments" / "http_validation" / "human_labeled_http_findings.csv"

FIELDS = [
    "record_id", "finding_id", "source_dataset", "source_reference", "source_license",
    "vulnerability_type", "endpoint_context", "request_evidence", "response_evidence",
    "evidence_reference", "validation_method", "reviewer_a_label", "reviewer_b_label",
    "adjudication_label", "split_group", "dataset_version", "provenance_status",
]
SOURCE_DATASETS = ("HISTORICAL_REAL_EVIDENCE", "PUBLIC_LICENSED_DATASET",
                   "AUTHORIZED_LAB_BENCHMARK", "SYNTHETIC")
LABELS = ("TRUE_POSITIVE", "FALSE_POSITIVE", "UNCERTAIN", "EXCLUDED")
PROVENANCE = ("VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "SYNTHETIC_NOT_GROUND_TRUTH")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def validate(path: Path):
    result = {
        "schema": "phase5-http-dataset-validator/1.0",
        "dataset_path": str(path),
        "dataset_exists": path.is_file(),
        "status": "NOT_AVAILABLE",
        "metrics": None,
        "row_count": 0,
        "errors": [],
        "warnings": [],
        "dataset_sha256": None,
        "category_counts": {},
    }
    if not path.is_file():
        result["warnings"].append("Dataset file does not exist; Phase 10 remains NOT_AVAILABLE.")
        return result, 0

    raw = path.read_bytes()
    result["dataset_sha256"] = hashlib.sha256(raw).hexdigest().upper()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    header = reader.fieldnames or []
    if header != FIELDS:
        missing = [f for f in FIELDS if f not in header]
        extra = [f for f in header if f not in FIELDS]
        result["errors"].append("Header mismatch: missing=%s extra=%s" % (missing, extra))
        result["status"] = "VALIDATION_ERROR"
        return result, 2
    rows = list(reader)
    result["row_count"] = len(rows)
    if not rows:
        result["warnings"].append("Template contains header only and 0 data rows; dataset NOT_AVAILABLE.")
        return result, 0

    seen_ids = set()
    seen_finding_split = {}
    seen_evidence_split = {}
    cats = Counter()
    for i, r in enumerate(rows, start=2):
        ctx = "row %d (%s)" % (i, r.get("record_id", ""))
        if not r["record_id"] or r["record_id"] in seen_ids:
            result["errors"].append(ctx + ": missing or duplicate record_id")
        seen_ids.add(r["record_id"])
        if r["source_dataset"] not in SOURCE_DATASETS:
            result["errors"].append(ctx + ": invalid source_dataset %r" % r["source_dataset"])
        if r["source_dataset"] == "SYNTHETIC":
            if r["provenance_status"] != "SYNTHETIC_NOT_GROUND_TRUTH":
                result["errors"].append(ctx + ": SYNTHETIC row must have provenance_status=SYNTHETIC_NOT_GROUND_TRUTH")
            result["errors"].append(ctx + ": SYNTHETIC rows must not be part of real-world ground truth dataset")
        if r["provenance_status"] not in PROVENANCE:
            result["errors"].append(ctx + ": invalid provenance_status %r" % r["provenance_status"])
        if r["source_dataset"] != "SYNTHETIC":
            for req in ("source_reference", "source_license", "request_evidence", "response_evidence", "evidence_reference"):
                if not r[req].strip():
                    result["errors"].append(ctx + ": missing required %s" % req)
            if r["source_license"].strip().upper() in ("UNKNOWN", "N/A", "-"):
                result["errors"].append(ctx + ": source_license cannot be UNKNOWN for real-world ground truth")
        for who in ("reviewer_a_label", "reviewer_b_label", "adjudication_label"):
            if r[who] not in LABELS:
                result["errors"].append(ctx + ": invalid %s %r" % (who, r[who]))
        if not r["split_group"].strip() or not r["dataset_version"].strip():
            result["errors"].append(ctx + ": split_group and dataset_version required")
        key = r["split_group"]
        first = seen_finding_split.setdefault(r["finding_id"], key)
        if first != key:
            result["errors"].append(ctx + ": finding_id appears in >1 split_group (leakage risk)")
        ev_key = hashlib.sha256((r["request_evidence"] + "|" + r["response_evidence"]).encode("utf-8")).hexdigest()
        first_ev = seen_evidence_split.setdefault(ev_key, key)
        if first_ev != key:
            result["errors"].append(ctx + ": identical evidence appears in >1 split_group (leakage risk)")
        cats[r["source_dataset"]] += 1

    result["category_counts"] = dict(cats)
    if result["errors"]:
        result["status"] = "VALIDATION_ERROR"
        return result, 2
    result["status"] = "READY"
    return result, 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", default=str(DEFAULT_DATASET))
    ap.add_argument("--json", action="store_true", help="print only JSON")
    args = ap.parse_args()
    result, rc = validate(Path(args.dataset))
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("STATUS=%s ROWS=%d ERRORS=%d" % (result["status"], result["row_count"], len(result["errors"])))
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
