#!/usr/bin/env python3
"""One-command CLI for the CORVUS automated ground-truth experiment.

Examples:
    python run_experiment.py --mode preflight --apps both --scenarios 100
    python run_experiment.py --mode full --apps both --scenarios 100 \
        --capture-evidence --run-baseline --run-corvus --export-dataset

All targets must be local lab origins allowlisted by the harness.  The command
never starts or scans non-lab hosts and never writes secrets to disk.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from experiment_harness.pipeline import ExperimentPipeline, run_pipeline  # noqa: F401
from experiment_harness.state import ExecutionLockError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CORVUS automated ground-truth experiment harness (local Docker Juice Shop + DVWA)",
    )
    parser.add_argument(
        "--mode",
        choices=["preflight", "lab", "oracle", "capture", "baseline", "corvus", "evaluate", "export", "full"],
        default="full",
        help="pipeline mode (default: full)",
    )
    parser.add_argument("--apps", choices=["both", "juice-shop", "dvwa"], default="both")
    parser.add_argument("--scenarios", type=int, default=100, help="number of catalog scenarios to select (1-100)")
    parser.add_argument("--root", type=Path, default=None, help="experiment output root (separate from historical v7 data)")
    parser.add_argument("--catalog", type=Path, default=None, help="scenario catalog JSON path")
    parser.add_argument("--fresh", action="store_true", help="archive current state file and start a fresh experiment run id")
    parser.add_argument("--capture-evidence", action="store_true", help="capture/verify evidence (full mode always verifies)")
    parser.add_argument("--run-baseline", action="store_true", help="run baseline external scanners (full mode always runs)")
    parser.add_argument("--run-corvus", action="store_true", help="run CORVUS adapter (full mode always runs)")
    parser.add_argument("--export-dataset", action="store_true", help="export the versioned dataset (full mode always exports)")
    parser.add_argument("--corvus-mode", choices=["quick", "standard", "deep", "full"], default="quick")
    parser.add_argument("--dataset-version", default=None, help="dataset version label (default: 1.0.0 auto-suffixed if exists)")
    parser.add_argument("--overwrite-dataset", action="store_true", help="overwrite an existing dataset version directory (derived output only)")
    parser.add_argument("--review-sample-fraction", type=float, default=0.1)
    parser.add_argument("--base-url-juice-shop", default=None, help="override local lab base URL; still must pass allowlist")
    parser.add_argument("--base-url-dvwa", default=None, help="override local lab base URL; still must pass allowlist")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.scenarios < 1 or args.scenarios > 100:
        parser.error("--scenarios must be between 1 and 100")
    if not (0.0 <= args.review_sample_fraction <= 1.0):
        parser.error("--review-sample-fraction must be between 0 and 1")
    base_urls = {}
    if args.base_url_juice_shop:
        base_urls["juice-shop"] = args.base_url_juice_shop
    if args.base_url_dvwa:
        base_urls["dvwa"] = args.base_url_dvwa
    try:
        result = run_pipeline(
            mode=args.mode,
            root=args.root,
            catalog_path=args.catalog,
            apps=args.apps,
            scenario_count=args.scenarios,
            fresh=args.fresh,
            base_urls=base_urls or None,
            corvus_mode=args.corvus_mode,
            dataset_version=args.dataset_version,
            overwrite_dataset=args.overwrite_dataset,
            review_sample_fraction=args.review_sample_fraction,
        )
    except ExecutionLockError as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    except Exception as exc:
        print(json.dumps({"status": "FAILED", "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
