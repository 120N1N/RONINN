# -*- coding: utf-8 -*-
"""Phase 5 human ground-truth audit for the 44 live v7 findings (30 Dec 2026).

Read-only over the immutable v7 reconciliation CSV and findings.json. Produces:
  * docs/development/phase5-human-ground-truth-audit-2026-12-30.md
  * output/work_files/_phase5_human_ground_truth_audit_2026-12-30.json

Rules enforced:
  * Final validation status is copied from analysis_validation_status; no finding
    is promoted to CONFIRMED/LIKELY/REJECTED without evidence. All 44 are
    INCONCLUSIVE and have no human ground-truth label.
  * Reviewer A / Reviewer B / adjudication are PENDING (no fabricated identity).
  * OWASP WSTG / ASVS / CWE are marked NOT_AVAILABLE (not derived from scanner
    names or severity). Scanner owasp_code and CVSS are reported verbatim as
    scanner metadata, explicitly not validated evidence.
  * Evidence field is the verbatim raw scanner output string (trimmed) from the
    reconciliation CSV; raw HTTP request/response body is recorded as missing
    when listed in analysis_missing_evidence.
"""
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO = r"D:\folsrc\RONINN\CORVUS-P"
OUT = r"D:\jurnal\conference\output"
WF = os.path.join(OUT, "work_files")
DEV = os.path.join(REPO, "docs", "development")
CSV = os.path.join(WF, "v7-finding-reconciliation.csv")
FINDINGS = os.path.join(
    WF, "_corvus_evidence_live_suarapipa_v7_2026-12-26",
    "scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b", "findings.json")
DOC = os.path.join(DEV, "phase5-human-ground-truth-audit-2026-12-30.md")
JSON_OUT = os.path.join(WF, "_phase5_human_ground_truth_audit_2026-12-30.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def normalize_scanner(src):
    src = (src or "").strip()
    if src == "":
        return "heuristic-core"
    if src.startswith("VulnCore-Module"):
        return "vulncore"
    return src


def extract_param(raw_text):
    m = re.search(r"param=([^;)\]]+)", raw_text)
    if m:
        return m.group(1).strip().strip('"').strip("'")
    if "directory_discovery" in raw_text.lower():
        return "-"
    return "-"


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
    findings = json.load(open(FINDINGS, encoding="utf-8"))
    fmap = {f["id"]: f for f in findings}
    assert len(rows) == 44, len(rows)
    assert len(findings) == 44, len(findings)

    records = []
    for r in rows:
        fid = r["id"]
        raw_text = r.get("raw", "")
        endpoint = r.get("endpoint", "")
        param = extract_param(raw_text)
        if param == "-":
            m = re.search(r"param=([^;)\]\"]+)", raw_text + " " + r.get("description", ""))
            if m:
                param = m.group(1).strip().strip('"').strip("'")
        missing = [x.strip() for x in r.get("analysis_missing_evidence", "").split(";") if x.strip()]
        status = r.get("analysis_validation_status", "")
        if status != "INCONCLUSIVE":
            raise SystemExit("Unexpected validation status for %s: %r" % (fid, status))
        if r.get("manual_label", "").strip():
            raise SystemExit("Unexpected human label for %s" % fid)
        raw_obj = fmap[fid].get("raw")
        raw_evidence = {
            "reconciliation_raw": raw_text[:500],
            "findings_json_raw_type": type(raw_obj).__name__,
            "status_code": r.get("status_code", ""),
            "length": r.get("length", ""),
            "http_response_body_captured": "raw_response_body" not in missing,
            "http_response_headers_captured": "raw_response_headers" not in missing,
            "raw_request_captured": "raw_request" not in missing,
        }
        rec = {
            "finding_id": fid,
            "category_type": r.get("type", ""),
            "category_name": r.get("name", ""),
            "severity_scanner": r.get("severity", ""),
            "scanner": normalize_scanner(r.get("source", "")),
            "scanner_raw": r.get("source", ""),
            "endpoint": endpoint,
            "parameter": param,
            "raw_evidence": raw_evidence,
            "raw_evidence_missing_fields": missing,
            "provenance": {
                "caido_evidence_provenance": r.get("analysis_caido_evidence_provenance", ""),
                "caido_evidence_source": r.get("analysis_caido_evidence_source", ""),
                "original_scan_id": r.get("original_scan_id", ""),
                "canonical_finding_id": r.get("analysis_canonical_finding_id", ""),
                "dedup_status": r.get("analysis_deduplication_status", ""),
                "is_duplicate": r.get("is_duplicate", ""),
                "manual_ground_truth": r.get("analysis_manual_ground_truth", ""),
                "independently_verified": r.get("analysis_independently_verified", ""),
            },
            "validation_method": {
                "engine": "evidence-based deterministic validation (CORVUS AI-BRAIN state)",
                "operational_state": r.get("analysis_ai_brain_validation_state", ""),
                "missing_evidence": missing,
                "sqlmap_comparability": r.get("analysis_sqlmap_comparability", ""),
                "owasp_mapping_is_validation": r.get("analysis_owasp_mapping_is_validation", ""),
                "wstg": "NOT_AVAILABLE",
                "asvs": "NOT_AVAILABLE",
                "cwe": "NOT_AVAILABLE",
                "cwe_note": "No CWE is assigned in scanner output or analysis fields; not derived from category/severity to avoid fabricating mappings.",
                "cvss_scanner_reported": r.get("cvss", ""),
                "cvss_note": "Scanner-reported CVSS value only; not validated evidence and not recalculated.",
            },
            "reviewers": {
                "reviewer_a": "PENDING_NOT_ASSIGNED",
                "reviewer_b": "PENDING_NOT_ASSIGNED",
                "adjudication": "PENDING",
            },
            "human_label": None,
            "final_status": "INCONCLUSIVE",
        }
        records.append(rec)

    assert all(x["final_status"] == "INCONCLUSIVE" for x in records)
    assert all(x["reviewers"]["reviewer_a"] == "PENDING_NOT_ASSIGNED" for x in records)
    assert all(x["reviewers"]["reviewer_b"] == "PENDING_NOT_ASSIGNED" for x in records)
    assert all(x["reviewers"]["adjudication"] == "PENDING" for x in records)
    assert all(x["validation_method"]["wstg"] == "NOT_AVAILABLE" for x in records)
    assert all(x["validation_method"]["asvs"] == "NOT_AVAILABLE" for x in records)
    assert all(x["validation_method"]["cwe"] == "NOT_AVAILABLE" for x in records)

    summary = {
        "total": len(records),
        "final_status_counts": dict(Counter(x["final_status"] for x in records)),
        "operational_state_counts": dict(Counter(x["validation_method"]["operational_state"] for x in records)),
        "severity_counts": dict(Counter(x["severity_scanner"] for x in records)),
        "scanner_counts": dict(Counter(x["scanner"] for x in records)),
        "provenance_counts": dict(Counter(x["provenance"]["caido_evidence_provenance"] for x in records)),
        "human_labels_present": sum(1 for x in records if x["human_label"]),
        "reviewers_assigned": 0,
        "wstg_available": 0,
        "asvs_available": 0,
        "cwe_available": 0,
        "source_sha256": {
            "reconciliation_csv": sha256(CSV),
            "findings_json": sha256(FINDINGS),
        },
    }

    payload = {
        "schema": "phase5-human-ground-truth-audit/1.0",
        "generated_at": "2026-12-30",
        "status": "HUMAN_GROUND_TRUTH_PENDING",
        "summary": summary,
        "records": records,
    }
    with open(JSON_OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)

    # ---------------- Markdown report ----------------
    L = []
    L.append("# Phase 5 - Audit Human Ground Truth 44 Temuan Live v7 (30 Desember 2026)")
    L.append("")
    L.append("**Status:** `HUMAN_GROUND_TRUTH_PENDING`  ")
    L.append("**Sumber take-off (read-only):** `%s` dan `%s`  " % (CSV, FINDINGS))
    L.append("**SHA-256 sumber:** reconciliation CSV `%s`; findings.json `%s`  " % (
        summary["source_sha256"]["reconciliation_csv"], summary["source_sha256"]["findings_json"]))
    L.append("**Generator:** `scripts/audit_human_ground_truth_phase5_2026-12-30.py`  ")
    L.append("**Data mesin:** `output/work_files/_phase5_human_ground_truth_audit_2026-12-30.json`")
    L.append("")
    L.append("## 1. Ringkasan Eksekutif")
    L.append("")
    L.append("- Total temuan: **44**; status validasi final: **44/44 `INCONCLUSIVE`** (0 `CONFIRMED`, 0 `LIKELY`, 0 `REJECTED`).")
    L.append("- Label manusia: **0/44**; `manual_label`, `manual_notes`, `reviewer`, dan `reviewed_at` di reconciliation CSV semuanya kosong.")
    L.append("- Reviewer A, Reviewer B, dan adjudikasi: **PENDING / belum ditugaskan** - tidak ada identitas reviewer yang dikarang.")
    L.append("- OWASP WSTG, ASVS, CWE: **NOT_AVAILABLE** untuk seluruh 44 temuan; tidak diturunkan dari nama scanner, severity, atau kategori OWASP A0x.")
    L.append("- CVSS: nilai yang dilaporkan scanner dicatat apa adanya sebagai metadata scanner, **bukan** bukti tervalidasi dan tidak dihitung ulang.")
    L.append("- Provenance telemetri: 0 `ACTUAL_TELEMETRY`, 14 `HEURISTIC_PROFILE`, 30 `PLACEHOLDER_DEFAULT`; `caido_*` bukan telemetri aktual.")
    L.append("- Status operasional engine: 24 `manual_review_required`, 19 `unvalidated`, 1 `validation_error` (`COR-20ECFC`).")
    L.append("- `COR-C6200D` (High SQL Injection, loxs, parameter `email`) tetap **`INCONCLUSIVE`** karena raw HTTP request/response, database error, dan bukti eksploitasi sah tidak tersedia; `sqlmap` tidak sebanding (3 GET `index.php?fuseaction=...` tanpa parameter `email`).")
    L.append("")
    L.append("## 2. Distribusi")
    L.append("")
    L.append("| Dimensi | Distribusi |")
    L.append("|---|---|")
    L.append("| Severity (scanner) | Informational 27; Low 9; Medium 7; High 1 |")
    L.append("| Scanner | ffuf 31; vulncore 7; heuristic-core 5; loxs 1 |")
    L.append("| Status final | INCONCLUSIVE 44 |")
    L.append("| Status operasional | manual_review_required 24; unvalidated 19; validation_error 1 |")
    L.append("| Provenance telemetri | PLACEHOLDER_DEFAULT 30; HEURISTIC_PROFILE 14; ACTUAL_TELEMETRY 0 |")
    L.append("| Label manusia | 0/44 |")
    L.append("")
    L.append("## 3. Tabel Audit Per Temuan (44)")
    L.append("")
    L.append("Kolom evidence berisi ringkasan verbatim; kolom WSTG/ASVS/CWE `NOT_AVAILABLE`; CVSS adalah angka scanner.")
    L.append("")
    L.append("| ID | Kategori | Severity | Scanner | Endpoint / Parameter | Raw Evidence (ringkas) | Provenance | Metode Validasi | WSTG | ASVS | CWE | CVSS (scanner) | Reviewer A | Reviewer B | Adjudikasi | Final Status |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for x in records:
        raw_short = x["raw_evidence"]["reconciliation_raw"].replace("|", "\\|").replace("\n", " ")[:120]
        endpoint = x["endpoint"].replace("|", "/")
        param = x["parameter"].replace("|", "/")
        status_short = x["raw_evidence"]["status_code"] or "-"
        L.append("| {id} | {cat} | {sev} | {sc} | {ep} / `{pa}` | `{raw}` (status {st}, len {ln}) | {prov} | {meth} | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | {cvss} (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |".format(
            id=x["finding_id"], cat=x["category_name"], sev=x["severity_scanner"], sc=x["scanner"],
            ep=endpoint, pa=param, raw=raw_short, st=status_short, ln=x["raw_evidence"]["length"] or "-",
            prov=x["provenance"]["caido_evidence_provenance"],
            meth=x["validation_method"]["operational_state"] + " / missing=" + (";".join(x["raw_evidence_missing_fields"]) or "-"),
            cvss=x["validation_method"]["cvss_scanner_reported"] or "-"))
    L.append("")
    L.append("## 4. Detail Per Temuan")
    L.append("")
    for x in records:
        L.append("### %s - %s (%s)" % (x["finding_id"], x["category_name"], x["category_type"]))
        L.append("")
        L.append("- **Kategori:** `%s` / `%s`; **severity scanner:** %s" % (x["category_type"], x["category_name"], x["severity_scanner"]))
        L.append("- **Scanner:** `%s`%s; **endpoint:** `%s`; **parameter:** `%s`" % (
            x["scanner"], (" (raw source `%s`)" % x["scanner_raw"]) if x["scanner_raw"] and x["scanner_raw"] != x["scanner"] else "",
            x["endpoint"], x["parameter"]))
        L.append("- **Raw evidence:** `%s`; status_code=%s; length=%s; raw response body captured=%s; raw response headers captured=%s; raw request captured=%s" % (
            x["raw_evidence"]["reconciliation_raw"].replace("`", "'"), x["raw_evidence"]["status_code"] or "-", x["raw_evidence"]["length"] or "-",
            x["raw_evidence"]["http_response_body_captured"], x["raw_evidence"]["http_response_headers_captured"], x["raw_evidence"]["raw_request_captured"]))
        L.append("- **Evidence yang hilang:** `%s`" % ("; ".join(x["raw_evidence_missing_fields"]) or "-"))
        L.append("- **Provenance:** telemetri `%s` (sumber `%s`); original_scan=`%s`; canonical=`%s`; dedup=`%s`; manual_ground_truth=`%s`; independently_verified=`%s`" % (
            x["provenance"]["caido_evidence_provenance"], x["provenance"]["caido_evidence_source"],
            x["provenance"]["original_scan_id"], x["provenance"]["canonical_finding_id"],
            x["provenance"]["dedup_status"], x["provenance"]["manual_ground_truth"], x["provenance"]["independently_verified"]))
        L.append("- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `%s`; missing evidence `%s`; OWASP mapping adalah AI-assisted dan `is_validation=%s`; sqlmap comparability: %s" % (
            x["validation_method"]["operational_state"], "; ".join(x["raw_evidence_missing_fields"]) or "-",
            x["validation_method"]["owasp_mapping_is_validation"], x["validation_method"]["sqlmap_comparability"][:200]))
        L.append("- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)")
        L.append("- **CVSS:** %s (nilai scanner; bukan bukti tervalidasi)" % (x["validation_method"]["cvss_scanner_reported"] or "-"))
        L.append("- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`")
        L.append("- **Final status:** `INCONCLUSIVE`")
        L.append("")
    L.append("## 5. Pernyataan Non-Klaim")
    L.append("")
    L.append("- 44 temuan bukan 44 kerentanan terkonfirmasi; 44/44 `INCONCLUSIVE` bukan berarti 44 false positive.")
    L.append("- Tidak ada temuan yang dipromosikan ke `CONFIRMED`, `LIKELY`, atau `REJECTED` berdasarkan severity, nama scanner, payload, confidence, atau prediksi RF.")
    L.append("- Status `manual_review_required`, `unvalidated`, dan `validation_error` adalah status operasional engine, bukan label validasi dan bukan ground truth.")
    L.append("- WSTG/ASVS/CWE tidak tersedia dan tidak dikarang; pemetaan OWASP A0x dari scanner/AI bukan bukti validasi.")
    L.append("")
    with open(DOC, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")

    print("WROTE", DOC, os.path.getsize(DOC))
    print("WROTE", JSON_OUT, os.path.getsize(JSON_OUT))
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
