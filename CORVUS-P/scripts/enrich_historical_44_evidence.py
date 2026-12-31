#!/usr/bin/env python3
"""Read-only historical enrichment for the 44 live v7 findings.

The original findings.json and external recovery package are never modified.
The script writes new, in-repo audit artifacts:

  * docs/development/historical_44_findings_evidence_enrichment.json
  * docs/development/historical_44_findings_evidence_matrix.csv
  * docs/development/historical-44-findings-evidence-audit.md

Rules:
  * collection/completeness is not validity;
  * missing raw HTTP artifacts are explicitly NOT_CAPTURED_BY_SOURCE;
  * the existing single-reviewer owner labels are preserved as context only;
  * no independent second reviewer or adjudication is fabricated;
  * every finding remains INCONCLUSIVE unless raw evidence + independent
    review establish otherwise. With the current archive, all 44 remain
    INCONCLUSIVE.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.evidence_collection import (  # noqa: E402
    EvidenceCollectionEngine,
    extract_http_evidence,
    extract_scanner_record,
    extract_tool_output_log,
    scanner_key,
)
from backend.core.evidence_completeness import assess_completeness  # noqa: E402

DEFAULT_FINDINGS = Path(
    r"D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26"
    r"\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\findings.json"
)
DEFAULT_SCAN_ID = "f4c63427-0bd9-492e-a0d2-102a1aab4d5b"
DEFAULT_LABELS = ROOT / "docs" / "development" / "phase5-human-ground-truth-labels-2026-12-31.json"
DEFAULT_OUT_JSON = ROOT / "docs" / "development" / "historical_44_findings_evidence_enrichment.json"
DEFAULT_OUT_CSV = ROOT / "docs" / "development" / "historical_44_findings_evidence_matrix.csv"
DEFAULT_OUT_MD = ROOT / "docs" / "development" / "historical-44-findings-evidence-audit.md"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def enrich(findings_path: Path, labels_path: Path, output_root: Path) -> Dict[str, Any]:
    findings = json.loads(findings_path.read_text(encoding="utf-8"))
    labels_doc = json.loads(labels_path.read_text(encoding="utf-8")) if labels_path.is_file() else {}
    labels = {x["finding_id"]: x for x in labels_doc.get("labels", [])}
    output_dir = output_root / "tools_output" / _safe_label(DEFAULT_SCAN_ID)
    rows: List[Dict[str, Any]] = []
    for f in findings:
        fid = str(f.get("id"))
        tool = scanner_key(f)
        scan_record = extract_scanner_record(f, DEFAULT_SCAN_ID, output_dir, tool)
        tool_log = extract_tool_output_log(DEFAULT_SCAN_ID, output_dir, tool)
        http_records = extract_http_evidence(f, tool)
        evidence = {
            "scanner_finding_record": scan_record,
            "tool_output_log": tool_log,
            **{r.evidence_type: r for r in http_records},
        }
        completeness = assess_completeness(f, evidence_records=[
            {"evidence_type": k, "status": v.status} for k, v in evidence.items()
        ])
        raw_summary = "; ".join(f"{k}={v.status}" for k, v in evidence.items())
        missing = [k for k, v in evidence.items() if v.status != "COMPLETE"]
        owner = labels.get(fid)
        independent_evidence = "NONE"
        if owner:
            independent_evidence = (
                "SINGLE_REVIEWER_LABEL_ONLY (AUTHOR-PROVIDED; Reviewer B PENDING_NOT_ASSIGNED; "
                "adjudication PENDING)"
            )
        row = {
            "finding_id": fid,
            "vulnerability_type": f.get("type"),
            "vulnerability_name": f.get("name"),
            "scanner": f.get("source") or tool,
            "endpoint": f.get("endpoint") or f.get("location"),
            "severity_scanner": f.get("severity"),
            "raw_evidence": raw_summary,
            "raw_evidence_missing": missing,
            "tool_output_log_status": tool_log.status,
            "http_request_captured": evidence["http_request"].status == "COMPLETE",
            "http_response_headers_captured": evidence["http_response_headers"].status == "COMPLETE",
            "http_response_body_captured": evidence["http_response_body"].status == "COMPLETE",
            "completeness_status": completeness["status"],
            "completeness_score": completeness["score"],
            "completeness_missing": completeness["missing"],
            "completeness_category": completeness["category"],
            "independent_evidence": independent_evidence,
            "existing_single_reviewer_label": owner.get("reviewer_decision") if owner else None,
            "existing_single_reviewer_notes": owner.get("reviewer_notes") if owner else None,
            "ground_truth_label": "INCONCLUSIVE",
            "ground_truth_status": "NOT_ESTABLISHED",
            "ground_truth_reason": (
                "Raw HTTP request/response not captured; independent second review and adjudication not available."
                if missing else "Independent review not complete."
            ),
            "validation_status_engine": f.get("validation_status") or "INCONCLUSIVE",
            "audit_flags": (
                ["COR-C6200D: SQLi claimed by Loxs signature only; missing raw HTTP; BLOCKED in official audit; NOT ground truth"]
                if fid == "COR-C6200D" else []
            ),
        }
        rows.append(row)

    counts = {
        "total": len(rows),
        "ground_truth_INCONCLUSIVE": sum(1 for r in rows if r["ground_truth_label"] == "INCONCLUSIVE"),
        "ground_truth_CONFIRMED": sum(1 for r in rows if r["ground_truth_label"] == "CONFIRMED"),
        "completeness": dict(Counter(r["completeness_status"] for r in rows)),
        "raw_http_request_captured": sum(1 for r in rows if r["http_request_captured"]),
        "raw_http_response_headers_captured": sum(1 for r in rows if r["http_response_headers_captured"]),
        "raw_http_response_body_captured": sum(1 for r in rows if r["http_response_body_captured"]),
        "existing_single_reviewer_labels": len(labels),
    }
    payload = {
        "schema": "historical-44-evidence-enrichment/1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_findings": str(findings_path),
        "source_findings_sha256": sha256_file(findings_path),
        "source_scan_id": DEFAULT_SCAN_ID,
        "existing_labels_source": str(labels_path),
        "existing_labels_sha256": sha256_file(labels_path) if labels_path.is_file() else None,
        "existing_labels_are_ground_truth": False,
        "notes": [
            "Collection/completeness is not validity.",
            "All 44 findings remain INCONCLUSIVE: raw HTTP evidence is missing and no independent two-reviewer ground truth exists.",
            "The 17 AUTHOR-PROVIDED single-reviewer labels are preserved only as context; they are not adjudicated ground truth.",
            "COR-C6200D remains BLOCKED/INCONCLUSIVE; a Loxs signature line is not raw SQL injection proof.",
            "Original historical artifacts were not modified.",
        ],
        "counts": counts,
        "rows": rows,
    }
    return payload


def _safe_label(value: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in value)


def write_outputs(payload: Dict[str, Any], out_json: Path, out_csv: Path, out_md: Path) -> None:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cols = [
        "finding_id", "vulnerability_type", "vulnerability_name", "scanner", "endpoint",
        "severity_scanner", "raw_evidence", "completeness_status", "completeness_score",
        "independent_evidence", "existing_single_reviewer_label", "ground_truth_label",
        "ground_truth_status", "audit_flags",
    ]
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for row in payload["rows"]:
            out = dict(row)
            out["audit_flags"] = " | ".join(row.get("audit_flags") or [])
            w.writerow(out)

    c = payload["counts"]
    lines = [
        "# Historical 44 Findings Evidence Audit",
        "",
        f"**Source scan:** `{payload['source_scan_id']}`  ",
        f"**Findings source SHA-256:** `{payload['source_findings_sha256']}`  ",
        f"**Generated:** {payload['generated_at']}  ",
        "**Mode:** read-only historical enrichment; 0 network requests; original artifacts unmodified.",
        "",
        "## 1. Ringkasan eksekutif",
        "",
        "| Metrik | Nilai |",
        "|---|---:|",
        f"| Total findings | {c['total']} |",
        f"| Ground truth `CONFIRMED` | {c['ground_truth_CONFIRMED']} |",
        f"| Ground truth `INCONCLUSIVE` | {c['ground_truth_INCONCLUSIVE']} |",
        f"| Completeness `NOT_CAPTURED_BY_SOURCE` | {c['completeness'].get('NOT_CAPTURED_BY_SOURCE', 0)} |",
        f"| Raw HTTP request captured | {c['raw_http_request_captured']} |",
        f"| Raw HTTP response headers captured | {c['raw_http_response_headers_captured']} |",
        f"| Raw HTTP response body captured | {c['raw_http_response_body_captured']} |",
        f"| Existing single-reviewer labels (context only) | {c['existing_single_reviewer_labels']} |",
        "",
        "## 2. Batas dan non-klaim",
        "",
        "- **Collection/completeness bukan validity.** Tabel ini mencatat apakah bukti mentah tersedia; ia tidak membuktikan atau menolak kerentanan.",
        "- **44 findings tetap `INCONCLUSIVE`.** Tidak ada raw HTTP request/response atau bukti diferensial di arsip v7; scanner record saja tidak cukup untuk ground truth.",
        "- **Label single-reviewer tidak diangkat menjadi ground truth.** 17 label `AUTHOR-PROVIDED` (10 TP / 7 FP) tetap tersimpan sebagai konteks; Reviewer B, adjudikasi, dan kesepakatan belum ada.",
        "- **COR-C6200D** (SQL injection, Loxs) tetap `INCONCLUSIVE` dan tercatat `BLOCKED` pada audit resmi; signature Loxs bukan bukti raw SQLi.",
        "- **Recovery 17 finding `suarapipa.com` tidak dicampur.** Paket recovery eksternal tetap immutable dan bukan bagian dari populasi 44 ini.",
        "- Raw tool logs (`ffuf.txt`, `loxs.txt`, `sqlmap.txt`) disalin hanya sebagai bukti status ekstraksi; file asli tidak diubah.",
        "",
        "## 3. Tabel Finding / Vulnerability / Raw Evidence / Completeness / Independent Evidence / Ground Truth",
        "",
        "| Finding | Vulnerability | Raw Evidence | Completeness | Independent Evidence | Ground Truth |",
        "|---|---|---|---|---|---|",
    ]
    for r in payload["rows"]:
        flags = "<br>".join(r.get("audit_flags") or [])
        raw = r["raw_evidence"].replace("|", "/")
        if flags:
            raw += "<br>" + flags
        lines.append(
            f"| `{r['finding_id']}` | {r['vulnerability_type']} ({r['scanner']}) | {raw} | "
            f"{r['completeness_status']} ({r['completeness_score']}) | {r['independent_evidence']} | "
            f"`{r['ground_truth_label']}` |"
        )
    lines += [
        "",
        "## 4. Ringkasan per scanner",
        "",
        "| Scanner | Findings | Raw HTTP request | Raw HTTP response headers | Raw HTTP response body |",
        "|---|---:|---:|---:|---:|",
    ]
    scanner_groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in payload["rows"]:
        scanner_groups.setdefault(str(r.get("scanner") or "-"), []).append(r)
    for scanner, group in sorted(scanner_groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lines.append(
            f"| {scanner} | {len(group)} | {sum(1 for x in group if x['http_request_captured'])} | "
            f"{sum(1 for x in group if x['http_response_headers_captured'])} | "
            f"{sum(1 for x in group if x['http_response_body_captured'])} |"
        )
    lines += [
        "",
        "## 5. Audit khusus `COR-C6200D`",
        "",
        "| Field | Nilai |",
        "|---|---|",
    ]
    c_row = next((r for r in payload["rows"] if r["finding_id"] == "COR-C6200D"), None)
    if c_row:
        lines += [
            f"| Finding | `{c_row['finding_id']}` |",
            f"| Vulnerability | {c_row['vulnerability_type']} ({c_row['vulnerability_name']}) |",
            f"| Scanner | {c_row['scanner']} |",
            f"| Endpoint | {c_row['endpoint']} |",
            f"| Raw evidence | {c_row['raw_evidence']} |",
            f"| Completeness | {c_row['completeness_status']} ({c_row['completeness_score']}) |",
            f"| Independent evidence | {c_row['independent_evidence']} |",
            f"| Ground truth | `{c_row['ground_truth_label']}` |",
        ]
    lines += [
        "",
        "Catatan: `COR-C6200D` adalah satu-satunya finding `sql_injection` pada arsip v7. "
        "Satu-satunya artefak adalah baris ringkasan Loxs di `loxs.txt` "
        "(`[VULN] SQL Injection https://suarapipa.com (param=email; payload=\"'\")`). "
        "Tidak ada raw HTTP request, raw response header/body, atau bukti diferensial; "
        "`sqlmap.txt` historis berakhir dengan `all tested parameters do not appear to be injectable`. "
        "Karena itu finding tetap `INCONCLUSIVE` dan berstatus `BLOCKED` pada audit resmi; "
        "signature Loxs tidak boleh dipromosikan menjadi ground truth.",
        "",
        "## 6. Status readiness",
        "",
        "| Gerbang | Status |",
        "|---|---|",
        "| `EVIDENCE_COLLECTION_COMPLETE` | **NO** — historical raw HTTP request/response tidak tersedia untuk 44 findings |",
        "| `EVIDENCE_COMPLETENESS_ASSESSED` | **YES** — 44/44 dinilai dengan registry per kategori |",
        "| `HUMAN_GROUND_TRUTH_COMPLETE` | **NO** — hanya 17 label single-reviewer; Reviewer B dan adjudikasi pending; 27 unlabeled |",
        "| `HTTP_DATASET_READY` | **NO** — belum ada dataset HTTP berlabel ganda yang tervalidasi |",
        "| `FALSE_POSITIVE_EVALUATION_READY` | **NO** — ground truth independen dan bukti belum cukup |",
        "",
        "## 7. Artefak",
        "",
        f"- `{out_json.relative_to(ROOT).as_posix()}` — payload lengkap 44 baris.",
        f"- `{out_csv.relative_to(ROOT).as_posix()}` — matriks CSV untuk review.",
        f"- `{out_md.relative_to(ROOT).as_posix()}` — dokumen ini.",
        "",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--findings", default=str(DEFAULT_FINDINGS))
    ap.add_argument("--labels", default=str(DEFAULT_LABELS))
    ap.add_argument("--out-json", default=str(DEFAULT_OUT_JSON))
    ap.add_argument("--out-csv", default=str(DEFAULT_OUT_CSV))
    ap.add_argument("--out-md", default=str(DEFAULT_OUT_MD))
    args = ap.parse_args()
    findings_path = Path(args.findings)
    if not findings_path.is_file():
        print(f"ERROR: findings file not found: {findings_path}", file=sys.stderr)
        return 2
    payload = enrich(findings_path, Path(args.labels), ROOT)
    write_outputs(payload, Path(args.out_json), Path(args.out_csv), Path(args.out_md))
    print(json.dumps(payload["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
