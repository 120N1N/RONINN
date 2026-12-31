#!/usr/bin/env python3
"""Triage archived verification CSV with the evidence-based validation engine.

Reads the manual verification sheet read-only and writes separate triage
artifacts under ``output/work_files/``. It never fills manual label columns
and performs no network requests.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.core.finding_triage import triage_csv  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only evidence triage for live v7 findings")
    parser.add_argument(
        "--csv",
        default=os.path.join("docs", "verifikasi_manual_temuan_live_v7_2026-12-26.csv"),
        help="Source verification CSV (read-only)",
    )
    parser.add_argument("--out-dir", default=os.path.join("output", "work_files"))
    parser.add_argument("--target", default="https://suarapipa.com")
    args = parser.parse_args()

    result = triage_csv(args.csv, out_dir=args.out_dir, target=args.target)
    counts = result["summary"]["counts"]
    print(f"Source SHA-256: {result['source_sha256']}")
    print(f"Rows: {len(result['rows'])}")
    print("Validation statuses:", ", ".join(f"{k}={v}" for k, v in counts.items()))
    print(f"Triage CSV: {result['csv_out']}")
    print(f"Report: {result['report_out']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
