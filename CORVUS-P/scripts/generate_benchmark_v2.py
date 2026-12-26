#!/usr/bin/env python3
"""Reproducible SYNTHETIC benchmark generator (CORVUS benchmark v2).

Important provenance note
-------------------------
This script does NOT regenerate the legacy file
``docs/100_sampel_verifikasi_manual_bab4.csv``. That legacy artifact was
produced by a different process (unknown provenance) and its row values cannot
be reproduced by the project's legacy generator
(``scripts/generate_bab4_dataset.py``) nor by this script.

Benchmark v2 is a new, explicitly synthetic dataset with a documented seed,
catalog, threshold, manifest, and SHA-256 fingerprint. It is intended for
reproducible pipeline/evaluation experiments, never as field measurements.

Usage:
    python scripts/generate_benchmark_v2.py --seed 42
    python scripts/generate_benchmark_v2.py --seed 7 --n-valid 30 --n-benign 70 --out datasets/benchmark_v2/custom.csv
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

BENCHMARK_NAME = "corvus-synthetic-benchmark-v2"
SCHEMA_VERSION = 2
COLUMNS = [
    "id",
    "scanner_tool",
    "vulnerability_name",
    "owasp_category",
    "severity",
    "rf_confidence_score",
    "ai_prediction",
    "ground_truth",
    "evaluation_matrix",
]
PRED_VALID = "Lolos (Valid)"
PRED_NOISE = "Dibuang (Noise)"
GT_VALID = "Valid (True)"
GT_BENIGN = "False Alarm (Benign)"
MATRIX_TP = "TP (True Positive)"
MATRIX_TN = "TN (True Negative)"
MATRIX_FP = "FP (False Positive)"
MATRIX_FN = "FN (False Negative)"

# (vulnerability_name, owasp_category, severity, scanner_tool)
VALID_CATALOG = [
    ("SQL Injection (Union Based)", "A03: Injection", "HIGH", "SQLMap"),
    ("Reflected XSS in query parameter", "A03: Injection", "HIGH", "Dalfox"),
    ("Broken Access Control (IDOR)", "A01: Broken Access Control", "HIGH", "FFuf"),
    ("SQL Injection (Error Based)", "A03: Injection", "CRITICAL", "SQLMap"),
    ("DOM-based XSS", "A03: Injection", "MEDIUM", "Dalfox"),
    ("Directory Listing Exposed", "A05: Security Misconfiguration", "MEDIUM", "FFuf"),
    ("API Key Exposed in JavaScript", "A05: Security Misconfiguration", "HIGH", "Nuclei"),
    ("Backup Configuration File Exposed", "A05: Security Misconfiguration", "HIGH", "Nuclei"),
    ("Sensitive File Disclosure", "A01: Broken Access Control", "HIGH", "FFuf"),
    ("Unrestricted Admin Endpoint", "A01: Broken Access Control", "CRITICAL", "Nuclei"),
]

BENIGN_CATALOG = [
    ("Missing X-Frame-Options Header", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Missing Content-Security-Policy Header", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Server Version Disclosure in HTTP Header", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Generic HTTP 500 Error Pattern", "A05: Security Misconfiguration", "MEDIUM", "FFuf"),
    ("Cookie Without SameSite Attribute", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Missing Strict-Transport-Security Header", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Unconfirmed SQL Error Regex (False Trigger)", "A03: Injection", "HIGH", "Loxs"),
    ("Missing X-Content-Type-Options Header", "A05: Security Misconfiguration", "LOW", "Loxs"),
    ("Public Health Endpoint Flagged as Admin", "A01: Broken Access Control", "MEDIUM", "FFuf"),
    ("Slow Response Time Flagged as DoS", "A05: Security Misconfiguration", "LOW", "Nuclei"),
]

LEGACY_ARTIFACT = Path(__file__).resolve().parent.parent / "docs" / "100_sampel_verifikasi_manual_bab4.csv"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_rows(
    seed: int = 42,
    n_valid: int = 38,
    n_benign: int = 62,
    threshold: float = 0.70,
    n_missed: int = 3,
    n_false_alarms: int = 4,
) -> List[Dict[str, Any]]:
    """Build the synthetic rows deterministically from ``seed``.

    - ``n_missed`` valid findings receive scores below the threshold (FN).
    - ``n_false_alarms`` benign findings receive scores at/above the threshold (FP).
    - All remaining decisions follow the threshold exactly.
    """
    if n_valid < 0 or n_benign < 0 or n_valid + n_benign == 0:
        raise ValueError("n_valid and n_benign must be >= 0 with at least one row")
    if not 0 <= n_missed <= n_valid:
        raise ValueError("n_missed must be between 0 and n_valid")
    if not 0 <= n_false_alarms <= n_benign:
        raise ValueError("n_false_alarms must be between 0 and n_benign")
    if not 0.0 < threshold < 1.0:
        raise ValueError("threshold must be between 0 and 1")

    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []

    for i in range(n_valid):
        name, owasp, severity, tool = rng.choice(VALID_CATALOG)
        if i < n_valid - n_missed:
            score = round(rng.uniform(threshold, 0.97), 3)
        else:
            score = round(rng.uniform(0.55, threshold - 0.01), 3)
        predicted_valid = score >= threshold
        rows.append({
            "scanner_tool": tool,
            "vulnerability_name": name,
            "owasp_category": owasp,
            "severity": severity,
            "rf_confidence_score": score,
            "ai_prediction": PRED_VALID if predicted_valid else PRED_NOISE,
            "ground_truth": GT_VALID,
            "evaluation_matrix": MATRIX_TP if predicted_valid else MATRIX_FN,
        })

    for i in range(n_benign):
        name, owasp, severity, tool = rng.choice(BENIGN_CATALOG)
        if i < n_false_alarms:
            score = round(rng.uniform(threshold, 0.76), 3)
        else:
            score = round(rng.uniform(0.10, threshold - 0.01), 3)
        predicted_valid = score >= threshold
        rows.append({
            "scanner_tool": tool,
            "vulnerability_name": name,
            "owasp_category": owasp,
            "severity": severity,
            "rf_confidence_score": score,
            "ai_prediction": PRED_VALID if predicted_valid else PRED_NOISE,
            "ground_truth": GT_BENIGN,
            "evaluation_matrix": MATRIX_FP if predicted_valid else MATRIX_TN,
        })

    rng.shuffle(rows)
    return [{"id": idx, **row} for idx, row in enumerate(rows, start=1)]


def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    matrix = {
        "TP": sum(1 for r in rows if r["evaluation_matrix"] == MATRIX_TP),
        "TN": sum(1 for r in rows if r["evaluation_matrix"] == MATRIX_TN),
        "FP": sum(1 for r in rows if r["evaluation_matrix"] == MATRIX_FP),
        "FN": sum(1 for r in rows if r["evaluation_matrix"] == MATRIX_FN),
    }
    tp, tn, fp, fn = matrix["TP"], matrix["TN"], matrix["FP"], matrix["FN"]
    total = len(rows)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "rows": total,
        "ground_truth_valid": sum(1 for r in rows if r["ground_truth"] == GT_VALID),
        "ground_truth_benign": sum(1 for r in rows if r["ground_truth"] == GT_BENIGN),
        "predicted_valid": sum(1 for r in rows if r["ai_prediction"] == PRED_VALID),
        "predicted_noise": sum(1 for r in rows if r["ai_prediction"] == PRED_NOISE),
        "matrix": matrix,
        "accuracy": round((tp + tn) / total, 6) if total else 0.0,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
    }


def write_benchmark(
    out_csv: Path,
    seed: int = 42,
    n_valid: int = 38,
    n_benign: int = 62,
    threshold: float = 0.70,
    n_missed: int = 3,
    n_false_alarms: int = 4,
    manifest_path: Path | None = None,
) -> Dict[str, Any]:
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_rows(
        seed=seed,
        n_valid=n_valid,
        n_benign=n_benign,
        threshold=threshold,
        n_missed=n_missed,
        n_false_alarms=n_false_alarms,
    )
    frame = pd.DataFrame(rows, columns=COLUMNS)
    frame.to_csv(out_csv, index=False, float_format="%.3f", lineterminator="\n")
    csv_sha = _sha256(out_csv)

    legacy = None
    if LEGACY_ARTIFACT.exists():
        legacy = {
            "path": "docs/100_sampel_verifikasi_manual_bab4.csv",
            "sha256": _sha256(LEGACY_ARTIFACT),
            "size_bytes": LEGACY_ARTIFACT.stat().st_size,
            "reproduced_by_this_generator": False,
            "note": (
                "Legacy 100x9 artifact dengan provenance tidak diketahui; tidak dapat "
                "direproduksi oleh generator ini maupun scripts/generate_bab4_dataset.py."
            ),
        }

    manifest = {
        "benchmark": BENCHMARK_NAME,
        "schema_version": SCHEMA_VERSION,
        "provenance": "synthetic-simulation",
        "disclaimer": (
            "Synthetic benchmark for reproducible pipeline evaluation. "
            "Bukan data lapangan, bukan hasil scan nyata, dan bukan pengganti artefak legacy."
        ),
        "seed": seed,
        "threshold": threshold,
        "params": {
            "n_valid": n_valid,
            "n_benign": n_benign,
            "n_missed_valid": n_missed,
            "n_false_alarms_benign": n_false_alarms,
        },
        "columns": COLUMNS,
        "csv": {
            "path": str(out_csv).replace("\\", "/"),
            "sha256": csv_sha,
            "size_bytes": out_csv.stat().st_size,
        },
        "summary": summarize(rows),
        "generator": {
            "path": "scripts/generate_benchmark_v2.py",
            "sha256": _sha256(Path(__file__).resolve()),
            "python": platform.python_version(),
        },
        "legacy_artifact": legacy,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    if manifest_path is None:
        manifest_path = out_csv.with_suffix(".manifest.json")
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--n-valid", type=int, default=38)
    parser.add_argument("--n-benign", type=int, default=62)
    parser.add_argument("--threshold", type=float, default=0.70)
    parser.add_argument("--n-missed", type=int, default=3)
    parser.add_argument("--n-false-alarms", type=int, default=4)
    default_out = Path(__file__).resolve().parent.parent / "datasets" / "benchmark_v2" / "benchmark_100_seed42.csv"
    parser.add_argument("--out", type=Path, default=default_out)
    parser.add_argument("--manifest", type=Path, default=None)
    args = parser.parse_args(argv)

    manifest = write_benchmark(
        out_csv=args.out,
        seed=args.seed,
        n_valid=args.n_valid,
        n_benign=args.n_benign,
        threshold=args.threshold,
        n_missed=args.n_missed,
        n_false_alarms=args.n_false_alarms,
        manifest_path=args.manifest,
    )
    s = manifest["summary"]
    print(f"Benchmark : {manifest['benchmark']} (seed={args.seed}, threshold={args.threshold})")
    print(f"CSV       : {args.out}")
    print(f"SHA256    : {manifest['csv']['sha256']}")
    print(f"Rows      : {s['rows']} | valid={s['ground_truth_valid']} benign={s['ground_truth_benign']}")
    print(f"Decision  : lolos={s['predicted_valid']} dibuang={s['predicted_noise']}")
    print(f"Matrix    : TP={s['matrix']['TP']} FN={s['matrix']['FN']} TN={s['matrix']['TN']} FP={s['matrix']['FP']}")
    print(f"Metrics   : accuracy={s['accuracy']} precision={s['precision']} recall={s['recall']} f1={s['f1']}")
    if manifest["legacy_artifact"]:
        print(f"Legacy    : {manifest['legacy_artifact']['path']} sha256={manifest['legacy_artifact']['sha256']} (NOT reproduced)")
    print(f"Manifest  : {manifest['manifest_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
