"""Read-only triage helper for the archived live v7 manual verification CSV.

This module never writes to the source CSV and never fills manual label
columns. It maps each CSV row to the evidence-based validation engine, which
only sees the archived text evidence (no network requests), then renders a
separate triage report.
"""
from __future__ import annotations

import csv
import hashlib
import os
from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.core.finding_validation import (
    VALIDATION_STATUSES,
    correlate_findings,
    summarize_validation,
    validate_findings,
)

MANUAL_COLUMNS = ("manual_label", "manual_notes", "reviewer", "reviewed_at")
ORIGINAL_COLUMNS = [
    "finding_id", "finding_name", "endpoint_url", "source", "severity", "category",
    "owasp_code", "evidence", "llm_status", "llm_verdict", "llm_confidence",
    "manual_label", "manual_notes", "reviewer", "reviewed_at",
]
TRIAGE_COLUMNS = [
    "validation_status", "validation_confidence_pct", "validation_category",
    "validation_reason", "missing_evidence", "validation_rules",
    "scope_warning", "correlation_key", "correlation_group",
    "related_finding_ids", "validation_source",
]

_TYPE_BY_NAME = {
    "exposed directory or file": "directory_discovery",
    "sql injection": "sql_injection",
    "sql injection (sql_injection)": "sql_injection",
    "missing security headers": "missing_security_headers",
    "clickjacking vulnerability": "clickjacking",
    "unrestricted request baseline (no aggressive throttling)": "rate_limiting",
    "insecure cookie attributes": "cookie_security",
    "potential xxe vulnerability": "xxe_potential",
    "missing strict-transport-security (hsts)": "missing_hsts_header",
    "sensitive cookie missing 'secure' flag": "cookie_missing_secure",
    "reflected input parameter (potential xss)": "reflected_xss_potential",
    "predictable sequential resource identifier": "predictable_resource_id",
    "detailed technology version disclosure in server": "technology_version_disclosure",
    "session cookie missing 'httponly' flag": "cookie_missing_httponly",
    "missing subresource integrity (sri) on external scripts": "missing_subresource_integrity",
}


def infer_type_from_name(name: str) -> str:
    raw = str(name or "").strip()
    mapped = _TYPE_BY_NAME.get(raw.lower())
    if mapped:
        return mapped
    return raw.lower().replace(" ", "_").replace("(", "").replace(")", "")


def file_sha256(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest().upper()


def load_csv_rows(csv_path: str) -> List[Dict[str, str]]:
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def row_to_finding(row: Dict[str, str]) -> Dict[str, Any]:
    endpoint = row.get("endpoint_url", "")
    evidence = row.get("evidence", "")
    return {
        "id": row.get("finding_id", ""),
        "name": row.get("finding_name", ""),
        "finding_name": row.get("finding_name", ""),
        "type": infer_type_from_name(row.get("finding_name", "")),
        "source": row.get("source", ""),
        "severity": row.get("severity", ""),
        "category": row.get("category", ""),
        "owasp_code": row.get("owasp_code", ""),
        "endpoint": endpoint,
        "location": endpoint,
        "evidence": evidence,
        "description": evidence,
        # Historical LLM output is carried as evidence-only metadata; it is
        # not treated as raw HTTP evidence nor as a manual label.
        "llm_status_archive": row.get("llm_status", ""),
        "llm_verdict_archive": row.get("llm_verdict", ""),
        "llm_confidence_archive": row.get("llm_confidence", ""),
    }


def triage_rows(rows: List[Dict[str, str]], target: str = "https://suarapipa.com") -> Dict[str, Any]:
    findings = [row_to_finding(row) for row in rows]
    validated = correlate_findings(validate_findings(findings, target=target))
    summary = summarize_validation(validated)
    triaged_rows: List[Dict[str, str]] = []
    for original, finding in zip(rows, validated):
        out = {col: original.get(col, "") for col in ORIGINAL_COLUMNS}
        out.update({
            "validation_status": finding.get("validation_status", ""),
            "validation_confidence_pct": str(finding.get("validation_confidence_pct", "")),
            "validation_category": finding.get("validation_category", ""),
            "validation_reason": finding.get("validation_reason", ""),
            "missing_evidence": "; ".join(finding.get("missing_evidence") or []),
            "validation_rules": "; ".join(finding.get("validation_rules") or []),
            "scope_warning": finding.get("scope_warning", ""),
            "correlation_key": finding.get("correlation_key", ""),
            "correlation_group": finding.get("correlation_group", ""),
            "related_finding_ids": "; ".join(finding.get("related_finding_ids") or []),
            "validation_source": finding.get("validation_source", ""),
        })
        triaged_rows.append(out)
    return {
        "validated": validated,
        "rows": triaged_rows,
        "summary": summary,
        "source_rows": len(rows),
    }


def _markdown_escape(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_report(result: Dict[str, Any], source_path: str, source_sha256: str,
                  target: str = "https://suarapipa.com") -> str:
    rows = result["rows"]
    summary = result["summary"]
    counts = summary["counts"]
    generated = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    lines: List[str] = []
    lines.append("# Laporan Triage Validasi Temuan Live v7")
    lines.append("")
    lines.append(f"Tanggal dibuat: {generated}. Sumber: `{source_path}` "
                 f"(SHA-256 `{source_sha256}`), dibaca **read-only**.")
    lines.append("")
    lines.append("> **Bukan ground truth manual.** Laporan ini adalah triage otomatis berbasis bukti "
                 "yang tersedia di CSV arsip. Kolom `manual_label`, `manual_notes`, `reviewer`, dan "
                 "`reviewed_at` pada CSV sumber tidak diisi dan tidak diubah. Tidak ada request jaringan "
                 "yang dilakukan. Status `INCONCLUSIVE` berarti bukti belum cukup, bukan label FP.")
    lines.append("")
    lines.append("## 1. Ringkasan status validasi")
    lines.append("")
    lines.append(f"Total temuan: **{summary['total']}** (baris sumber: {result['source_rows']}). Target acuan peringatan cakupan: `{target}`.")
    lines.append("")
    lines.append("| Status | Jumlah | Arti |")
    lines.append("|---|---:|---|")
    meanings = {
        "CONFIRMED": "Bukti mentah/reproduksi langsung memenuhi klaim",
        "LIKELY": "Bukti kuat sebagian, satu komponen belum lengkap",
        "INCONCLUSIVE": "Bukti tidak cukup; perlu verifikasi manual",
        "REJECTED": "Bukti yang ada menentang klaim",
    }
    for status in VALIDATION_STATUSES:
        lines.append(f"| `{status}` | {counts.get(status, 0)} | {meanings[status]} |")
    lines.append("")
    lines.append("## 2. Distribusi per kategori validasi")
    lines.append("")
    lines.append("| Kategori | CONFIRMED | LIKELY | INCONCLUSIVE | REJECTED | Total |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for category in sorted(summary["by_category"]):
        c = summary["by_category"][category]
        lines.append(f"| `{category}` | {c['CONFIRMED']} | {c['LIKELY']} | {c['INCONCLUSIVE']} | {c['REJECTED']} | {sum(c.values())} |")
    lines.append("")
    lines.append("## 3. Distribusi per severity")
    lines.append("")
    lines.append("| Severity | CONFIRMED | LIKELY | INCONCLUSIVE | REJECTED | Total |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for sev in sorted(summary["by_severity"]):
        c = summary["by_severity"][sev]
        lines.append(f"| {sev} | {c['CONFIRMED']} | {c['LIKELY']} | {c['INCONCLUSIVE']} | {c['REJECTED']} | {sum(c.values())} |")
    lines.append("")
    lines.append("Status validasi tidak sama dengan severity: temuan High tetap High meskipun statusnya "
                 "`INCONCLUSIVE`, dan temuan Low dapat berstatus `CONFIRMED` bila buktinya lengkap.")
    lines.append("")

    # Priorities: High/Medium first, with evidence gaps.
    priority_order = {"HIGH": 0, "CRITICAL": 0, "MEDIUM": 1, "LOW": 2, "INFORMATIONAL": 3, "INFO": 3}
    ordered = sorted(rows, key=lambda r: (priority_order.get(str(r.get("severity", "")).upper(), 9),
                                          str(r.get("finding_id", ""))))
    lines.append("## 4. Daftar prioritas verifikasi manual")
    lines.append("")
    lines.append("Urutan ini saran triage, bukan label. Semua baris berstatus `INCONCLUSIVE` menurut bukti arsip.")
    lines.append("")
    lines.append("| # | Finding ID | Nama | Source | Severity | Status | Alasan | Bukti hilang | Cakupan |")
    lines.append("|---:|---|---|---|---|---|---|---|---|")
    for idx, row in enumerate(ordered, 1):
        scope = "DI LUAR TARGET" if row.get("scope_warning") else "-"
        lines.append(
            f"| {idx} | `{_markdown_escape(row.get('finding_id'))}` | {_markdown_escape(row.get('finding_name'))} "
            f"| {_markdown_escape(row.get('source'))} | {_markdown_escape(row.get('severity'))} "
            f"| `{_markdown_escape(row.get('validation_status'))}` | {_markdown_escape(row.get('validation_reason'))} "
            f"| {_markdown_escape(row.get('missing_evidence'))} | {scope} |"
        )
    lines.append("")
    lines.append("## 5. Temuan dengan peringatan cakupan")
    lines.append("")
    scope_rows = [r for r in rows if r.get("scope_warning")]
    if scope_rows:
        for row in scope_rows:
            lines.append(f"- `{row.get('finding_id')}` ({_markdown_escape(row.get('finding_name'))}): "
                         f"{_markdown_escape(row.get('scope_warning'))} Endpoint: `{_markdown_escape(row.get('endpoint_url'))}`")
    else:
        lines.append("- Tidak ada.")
    lines.append("")
    lines.append("## 6. Korelasi temuan terkait")
    lines.append("")
    group_sizes: Dict[str, List[Dict[str, str]]] = {}
    for row in rows:
        key = row.get("correlation_key") or ""
        group_sizes.setdefault(key, []).append(row)
    multi = {k: v for k, v in group_sizes.items() if len(v) > 1}
    if multi:
        for key in sorted(multi):
            members = multi[key]
            ids = ", ".join(f"`{m.get('finding_id')}`" for m in members)
            lines.append(f"- `{key}` ({len(members)} temuan): {ids}")
    else:
        lines.append("- Tidak ada pengelompokan lebih dari satu temuan.")
    lines.append("")
    lines.append("## 7. Bukti yang perlu dikumpulkan reviewer manusia")
    lines.append("")
    lines.append("1. **SQL Injection `COR-C6200D`**: reproduksi non-destruktif pada parameter `email` (form/endpoint yang benar), simpan request/response normal vs kutip tunggal, bandingkan status/body/waktu; konfirmasi dengan SQLMap bila sesuai cakupan.")
    lines.append("2. **Security headers/HSTS/clickjacking**: simpan dump header respons mentah (`curl -sSI`/Burp) untuk `https://suarapipa.com`; catat header yang benar-benar absen.")
    lines.append("3. **Cookie `PHPSESSID`**: simpan header `Set-Cookie` mentah dari respons yang menetapkan cookie; periksa flag `Secure`, `HttpOnly`, `SameSite` dari atribut setelah titik-koma.")
    lines.append("4. **FFuf 31 jalur**: bandingkan tiap kandidat dengan baseline path acak (status, length, hash body, redirect) dan simpan body/header untuk kandidat 200; jangan menganggap 401/403/301 sebagai eksposur.")
    lines.append("5. **Reflected XSS `COR-84FC60`**: endpoint berada di `fonts.googleapis.com` (di luar target); verifikasi cakupan izin sebelum menguji, dan simpan konteks refleksi/DOM untuk payload XSS yang sebenarnya, bukan sekadar canary alfanumerik.")
    lines.append("6. **IDOR `COR-6B1448`**: endpoint berada di host lain `smpbptahfidzattaubah.sch.id`; pola ID sekuensial bukan bukti IDOR. Diperlukan uji dua identitas/akses tanpa otorisasi bila host tersebut memang dalam cakupan.")
    lines.append("7. **XXE `COR-577351`, rate limit `COR-EE9CEC`, SRI `COR-E3FF05`, version disclosure `COR-598504`**: bersifat heuristik dan membutuhkan bukti tambahan (endpoint XML, uji endpoint sensitif, HTML mentah, header mentah).")
    lines.append("")
    lines.append("## 8. Batasan")
    lines.append("")
    lines.append("- CSV arsip hanya memuat ringkasan bukti; tidak ada body, header, `Set-Cookie`, baseline, atau request/response mentah. Karena itu tidak ada temuan yang dapat di-`CONFIRMED` atau di-`REJECTED` hanya dari CSV ini.")
    lines.append("- Status `INCONCLUSIVE` bukan berarti false positive dan tidak boleh dihitung sebagai FP dalam metrik presisi/recall.")
    lines.append("- Hitungan status pada laporan ini dihasilkan engine deterministik `backend/core/finding_validation.py`; tidak ada LLM atau model RF yang dipakai untuk menentukan status.")
    lines.append("- Untuk menjadi ground truth, reviewer manusia harus mengisi salinan baru CSV dengan bukti yang dilihat, langkah reproduksi, reviewer, dan tanggal.")
    lines.append("")
    return "\n".join(lines)


def triage_csv(csv_path: str, out_dir: Optional[str] = None,
               target: str = "https://suarapipa.com") -> Dict[str, Any]:
    """Triage a verification CSV without modifying it.

    When ``out_dir`` is given, write a new triage CSV and Markdown report there.
    """
    sha_before = file_sha256(csv_path)
    rows = load_csv_rows(csv_path)
    result = triage_rows(rows, target=target)
    sha_after = file_sha256(csv_path)
    if sha_before != sha_after:
        raise RuntimeError("Source CSV berubah selama triage; proses dibatalkan.")
    report = render_report(result, csv_path, sha_before, target=target)
    result["source_sha256"] = sha_before
    result["report_markdown"] = report
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        csv_out = os.path.join(out_dir, "finding-validation-triage-2026-12-30.csv")
        report_out = os.path.join(out_dir, "finding-validation-triage-report.md")
        with open(csv_out, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=ORIGINAL_COLUMNS + TRIAGE_COLUMNS)
            writer.writeheader()
            writer.writerows(result["rows"])
        with open(report_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(report)
        result["csv_out"] = csv_out
        result["report_out"] = report_out
    return result
