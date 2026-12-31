#!/usr/bin/env python3
"""Read-only forensic reconciliation of the archived live v7 scan.

Reads the archived v7 findings and supporting tool artifacts, never modifies
them, and writes:
  - output/work_files/v7-finding-reconciliation.csv (44 rows, original values
    preserved, analysis columns appended)
  - output/work_files/v7-ffuf-path-reconciliation.csv (33 paths -> 31 findings)

No network requests are made and no manual ground-truth labels are created.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("DATABASE_URL", "sqlite:///./corvus_red.db")

from backend.core.ai_verdict import classify_validation_state  # noqa: E402
from backend.core.finding_validation import validate_finding  # noqa: E402
from backend.utils.normalizer import Normalizer  # noqa: E402

DEFAULT_ARCHIVE = r"D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26"
DEFAULT_SCAN = "scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b"
DEFAULT_PRIOR = r"D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_20261226T094943Z\scan_57a83320-32a6-4375-9338-8aad5a2a303c"
DEFAULT_OWASP_MAP = r"D:\jurnal\conference\output\work_files\_owasp_mapping_v7_2026-12-30.csv"
DEFAULT_VERIFY_CSV = os.path.join(ROOT, "docs", "verifikasi_manual_temuan_live_v7_2026-12-26.csv")
TARGET = "https://suarapipa.com"


def sha256(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest().upper()


def _cell(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if value is None:
        return ""
    return str(value)


def _load_json(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_csv(path: str):
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _profile_for(caido_profile: dict, endpoint: str):
    profile = caido_profile.get(endpoint)
    if not profile and endpoint:
        clean = endpoint.split("?")[0].rstrip("/")
        for key, value in caido_profile.items():
            if key.split("?")[0].rstrip("/") == clean:
                return value
    return profile


def build_reconciliation(archive: str, scan_dir: str, prior_dir: str,
                         owasp_map_path: str, verify_csv: str, out_dir: str) -> dict:
    base = os.path.join(archive, scan_dir)
    findings_path = os.path.join(base, "findings.json")
    findings = _load_json(findings_path)
    scan = _load_json(os.path.join(base, "scan.json"))
    ffuf = _load_json(os.path.join(base, "tools_output", "ffuf.json"))
    caido_profile = _load_json(os.path.join(base, "tools_output", "caido_profile.json"))
    loxs_txt = open(os.path.join(base, "tools_output", "loxs.txt"), encoding="utf-8", errors="replace").read()
    sqlmap_txt = open(os.path.join(base, "tools_output", "sqlmap.txt"), encoding="utf-8", errors="replace").read()

    prior_findings = _load_json(os.path.join(prior_dir, "findings.json"))
    prior_by_hash = {}
    for pf in prior_findings:
        prior_by_hash.setdefault(Normalizer.generate_finding_hash(pf), []).append(pf)

    owasp_by_id = {r["finding_id"]: r for r in _load_csv(owasp_map_path)} if os.path.exists(owasp_map_path) else {}
    verify_by_id = {r["finding_id"]: r for r in _load_csv(verify_csv)} if os.path.exists(verify_csv) else {}

    # Recompute RF inference for root-cause verification.
    rf_probs = None
    rf_preds = None
    rf_model_names = []
    try:
        import joblib
        import pandas as pd
        from backend.core.confidence import extract_finding_features
        model_path = os.path.join(ROOT, "models", "rf_ds5_est100.pkl")
        model = joblib.load(model_path)
        rf_model_names = list(getattr(model, "feature_names_in_", []))
        rows = [extract_finding_features(f, rf_model_names) for f in findings]
        frame = pd.DataFrame(rows, columns=rf_model_names)
        rf_probs = [float(x) for x in model.predict_proba(frame)[:, 1]]
        rf_preds = [int(x) for x in model.predict(frame)]
    except Exception as exc:  # pragma: no cover - audit script still works without sklearn
        rf_error = f"RF recompute unavailable: {exc}"

    # Original key order from findings.json, then verification-sheet manual columns.
    original_keys = []
    for f in findings:
        for key in f:
            if key not in original_keys:
                original_keys.append(key)
    manual_cols = ["manual_label", "manual_notes", "reviewer", "reviewed_at"]
    analysis_cols = [
        "analysis_validation_status", "analysis_validation_confidence_pct",
        "analysis_missing_evidence", "analysis_scope_status", "analysis_scope_warning",
        "analysis_ai_brain_validation_state",
        "analysis_manual_ground_truth", "analysis_independently_verified",
        "analysis_caido_evidence_provenance", "analysis_caido_evidence_source",
        "analysis_caido_profile_source",
        "analysis_is_duplicate_legacy", "analysis_duplicate_candidate",
        "analysis_duplicate_group_id", "analysis_canonical_finding_id",
        "analysis_canonical_scan_id", "analysis_deduplication_status",
        "analysis_raw_dedup_absorbed",
        "analysis_rf_legacy_predicted_class", "analysis_rf_model_predict_class",
        "analysis_rf_p_rf_recomputed", "analysis_rf_composite_confidence_pct",
        "analysis_rf_composite_ceiling_pct", "analysis_rf_predicted_class_reason",
        "analysis_owasp_scanner_code", "analysis_owasp_ai_assisted_category",
        "analysis_owasp_ai_assisted_confidence", "analysis_owasp_mapping_is_validation",
        "analysis_owasp_mapping_source", "analysis_sqlmap_comparability",
    ]

    rows_out = []
    ffuf_exact = {}
    ffuf_normalized = {}
    for f in findings:
        endpoint = f.get("endpoint") or f.get("location") or ""
        if f.get("source") == "ffuf":
            ffuf_exact[endpoint] = f
            ffuf_normalized.setdefault(endpoint.rstrip("/").lower(), f)

        validated = validate_finding(f, target=TARGET)
        vstate = classify_validation_state(f)
        prior_matches = prior_by_hash.get(Normalizer.generate_finding_hash(f), [])
        canonical_prior_id = prior_matches[0].get("id") if prior_matches else ""
        canonical_scan_id = prior_matches[0].get("original_scan_id") if prior_matches else ""

        profile = _profile_for(caido_profile, endpoint)
        if profile:
            psource = str(profile.get("source") or "unknown").lower()
            if psource == "heuristic":
                provenance, esource = "HEURISTIC_PROFILE", "caido_profile:heuristic"
            elif psource in ("caido", "caido_cli", "caido-cli", "actual", "http_telemetry"):
                provenance, esource = "ACTUAL_TELEMETRY", f"caido_profile:{psource}"
            else:
                provenance, esource = "UNKNOWN", f"caido_profile:{psource}"
        else:
            has_caido = any(k.startswith("caido_") for k in f)
            placeholder_sig = (
                f.get("caido_response_size_mean") == 1000.0
                and f.get("caido_response_size_std") == 100.0
                and f.get("caido_status_codes_seen") == [200]
            )
            if has_caido and placeholder_sig:
                provenance, esource, psource = "PLACEHOLDER_DEFAULT", "placeholder_default", "placeholder_default"
            elif has_caido:
                provenance, esource, psource = "UNKNOWN", "unknown", "missing"
            else:
                provenance, esource, psource = "UNKNOWN", "no_caido_fields", "missing"

        raw_absorbed = {
            "COR-486FB8": "ffuf /cgi-bin (301) absorbed by legacy hash collision",
            "COR-284BB3": "ffuf /phpmyadmin (301) absorbed by legacy hash collision",
            "COR-B6B5FE": "VulnCore A05 missing_security_headers merged with heuristic-core missing_security_headers (source=None kept, tools_detected=vulncore-module-a05:2021)",
        }.get(f.get("id"), "")
        verify_row = verify_by_id.get(f.get("id"), {})
        manual_filled = any(str(verify_row.get(c) or "").strip() for c in ("manual_label", "manual_notes", "reviewer", "reviewed_at"))
        manual_state = "HAS_MANUAL_LABEL" if manual_filled else "UNVERIFIED_NO_MANUAL_LABEL"

        rf = f.get("rf_validation") or {}
        legacy_pred = rf.get("predicted_class") or ""
        if f.get("id") == "COR-C6200D":
            sqlmap_note = (
                "NOT_COMPARABLE: loxs finding is https://suarapipa.com param=email "
                "(form/body-style adapter check); sqlmap.txt tested 3 GET endpoints "
                "index.php?fuseaction=... and no email parameter. Zero SQLMap findings "
                "does not prove the loxs finding false."
            )
        else:
            sqlmap_note = ""

        row = {k: _cell(f.get(k)) for k in original_keys}
        for c in manual_cols:
            row[c] = verify_row.get(c, "")
        row.update({
            "analysis_validation_status": validated.get("validation_status", ""),
            "analysis_validation_confidence_pct": validated.get("validation_confidence_pct", ""),
            "analysis_missing_evidence": "; ".join(validated.get("missing_evidence") or []),
            "analysis_scope_status": validated.get("scope_status", ""),
            "analysis_scope_warning": validated.get("scope_warning", ""),
            "analysis_ai_brain_validation_state": vstate,
            "analysis_manual_ground_truth": manual_state,
            "analysis_independently_verified": "NO",
            "analysis_caido_evidence_provenance": provenance,
            "analysis_caido_evidence_source": esource,
            "analysis_caido_profile_source": psource,
            "analysis_is_duplicate_legacy": str(bool(f.get("is_duplicate"))).lower(),
            "analysis_duplicate_candidate": str(bool(prior_matches)).lower(),
            "analysis_duplicate_group_id": "",
            "analysis_canonical_finding_id": canonical_prior_id,
            "analysis_canonical_scan_id": canonical_scan_id,
            "analysis_deduplication_status": "CROSS_SCAN_FINGERPRINT_CANDIDATE" if prior_matches else "UNIQUE",
            "analysis_raw_dedup_absorbed": raw_absorbed,
            "analysis_rf_legacy_predicted_class": legacy_pred,
            "analysis_rf_model_predict_class": (
                "class_1_valid" if rf_preds and rf_preds[len(rows_out)] == 1 else "class_0_not_valid"
            ) if rf_preds else "",
            "analysis_rf_p_rf_recomputed": round(rf_probs[len(rows_out)], 4) if rf_probs else "",
            "analysis_rf_composite_confidence_pct": f.get("confidence_score", ""),
            "analysis_rf_composite_ceiling_pct": 66.0,
            "analysis_rf_predicted_class_reason": (
                "Legacy predicted_class is composite confidence threshold >=0.70, "
                "not model.predict. With s_tool=0.2 and v_dom=0.5 the composite "
                "ceiling is 0.5*1.0+0.3*0.2+0.2*0.5=0.66 < 0.70, so every finding "
                "is structurally labelled False Positive."
            ),
            "analysis_owasp_scanner_code": f.get("owasp_code", ""),
            "analysis_owasp_ai_assisted_category": owasp_by_id.get(f.get("id"), {}).get("owasp_category", ""),
            "analysis_owasp_ai_assisted_confidence": owasp_by_id.get(f.get("id"), {}).get("confidence", ""),
            "analysis_owasp_mapping_is_validation": "false",
            "analysis_owasp_mapping_source": "AI-assisted classification (docs/validasi_owasp_top10_v7_2026-12-30.md), not validation",
            "analysis_sqlmap_comparability": sqlmap_note,
        })
        rows_out.append(row)

    out_dir_abs = os.path.join(ROOT, out_dir) if not os.path.isabs(out_dir) else out_dir
    os.makedirs(out_dir_abs, exist_ok=True)
    csv_out = os.path.join(out_dir_abs, "v7-finding-reconciliation.csv")
    fieldnames = original_keys + manual_cols + analysis_cols
    with open(csv_out, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_out)

    # FFuf 33 paths -> 31 findings reconciliation.
    ffuf_rows = []
    for result in ffuf.get("results", []):
        url = result.get("url", "")
        norm = url.rstrip("/").lower()
        matched = ffuf_exact.get(url)
        if matched:
            disposition = "MAPPED_TO_FINDING"
            reason = "Exact endpoint URL present in findings.json."
            finding_id = matched.get("id", "")
            matched_endpoint = matched.get("endpoint", "")
        else:
            collision = ffuf_normalized.get(norm)
            if collision:
                disposition = "COLLAPSED_DUPLICATE"
                finding_id = collision.get("id", "")
                matched_endpoint = collision.get("endpoint", "")
                if url.endswith("cgi-bin") and norm.endswith("cgi-bin"):
                    reason = (
                        "Raw ffuf path /cgi-bin (301 -> /cgi-bin/) collapsed by Normalizer hash "
                        "(rstrip('/').lower()) with /cgi-bin/ (403); canonical COR-486FB8."
                    )
                elif url.endswith("phpmyadmin") and norm.endswith("phpmyadmin"):
                    reason = (
                        "Raw ffuf path /phpmyadmin (301 -> /phpmyadmin/) collapsed by Normalizer hash "
                        "(lower()) with /phpMyAdmin (301); canonical COR-284BB3."
                    )
                else:
                    reason = "Collapsed by Normalizer duplicate hash."
            else:
                disposition = "NO_CANONICAL_MATCH"
                finding_id = ""
                matched_endpoint = ""
                reason = "No surviving finding matches this ffuf endpoint."
        ffuf_rows.append({
            "position": result.get("position", ""),
            "url": url,
            "status": result.get("status", ""),
            "length": result.get("length", ""),
            "words": result.get("words", ""),
            "lines": result.get("lines", ""),
            "content_type": result.get("content-type", ""),
            "redirectlocation": result.get("redirectlocation", ""),
            "disposition": disposition,
            "finding_id": finding_id,
            "finding_endpoint": matched_endpoint,
            "reason": reason,
        })

    ffuf_csv = os.path.join(out_dir_abs, "v7-ffuf-path-reconciliation.csv")
    with open(ffuf_csv, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "position", "url", "status", "length", "words", "lines", "content_type",
            "redirectlocation", "disposition", "finding_id", "finding_endpoint", "reason",
        ])
        writer.writeheader()
        writer.writerows(ffuf_rows)

    summary = {
        "source_files": {
            "findings.json": {"sha256": sha256(findings_path), "bytes": os.path.getsize(findings_path)},
            "scan.json": {"sha256": sha256(os.path.join(base, "scan.json"))},
            "tools_output/ffuf.json": {"sha256": sha256(os.path.join(base, "tools_output", "ffuf.json"))},
            "tools_output/loxs.txt": {"sha256": sha256(os.path.join(base, "tools_output", "loxs.txt"))},
            "tools_output/sqlmap.txt": {"sha256": sha256(os.path.join(base, "tools_output", "sqlmap.txt"))},
            "tools_output/caido_profile.json": {"sha256": sha256(os.path.join(base, "tools_output", "caido_profile.json"))},
            "prior_scan_findings.json": {"sha256": sha256(os.path.join(prior_dir, "findings.json"))},
        },
        "findings": len(rows_out),
        "ffuf_paths": len(ffuf_rows),
        "ffuf_dispositions": dict(Counter(r["disposition"] for r in ffuf_rows)),
        "caido_provenance": dict(Counter(r["analysis_caido_evidence_provenance"] for r in rows_out)),
        "validation_status": dict(Counter(r["analysis_validation_status"] for r in rows_out)),
        "ai_validation_state": dict(Counter(r["analysis_ai_brain_validation_state"] for r in rows_out)),
        "scope_status": dict(Counter(r["analysis_scope_status"] for r in rows_out)),
        "out_of_scope_ids": [r["id"] for r in rows_out if r["analysis_scope_status"] == "OUT_OF_SCOPE"],
        "manual_ground_truth": dict(Counter(r["analysis_manual_ground_truth"] for r in rows_out)),
        "legacy_is_duplicate": dict(Counter(r["analysis_is_duplicate_legacy"] for r in rows_out)),
        "duplicate_candidate": dict(Counter(r["analysis_duplicate_candidate"] for r in rows_out)),
        "rf_legacy_predicted_class": dict(Counter(r["analysis_rf_legacy_predicted_class"] for r in rows_out)),
        "rf_model_predict_class": dict(Counter(r["analysis_rf_model_predict_class"] for r in rows_out)),
        "rf_model_features": rf_model_names,
        "archive_log_rf_processed": 47,
        "ffuf_results": len(ffuf.get("results", [])),
        "ffuf_findings": sum(1 for f in findings if f.get("source") == "ffuf"),
        "csv_out": csv_out,
        "ffuf_csv": ffuf_csv,
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only v7 forensic reconciliation")
    parser.add_argument("--archive", default=DEFAULT_ARCHIVE)
    parser.add_argument("--scan", default=DEFAULT_SCAN)
    parser.add_argument("--prior", default=DEFAULT_PRIOR)
    parser.add_argument("--owasp-map", default=DEFAULT_OWASP_MAP)
    parser.add_argument("--verify-csv", default=DEFAULT_VERIFY_CSV)
    parser.add_argument("--out-dir", default=os.path.join("output", "work_files"))
    args = parser.parse_args()
    summary = build_reconciliation(args.archive, args.scan, args.prior, args.owasp_map,
                                   args.verify_csv, args.out_dir)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
