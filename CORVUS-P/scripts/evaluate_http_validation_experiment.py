#!/usr/bin/env python
"""Run the Phase 10 human-labeled HTTP validation experiment if a dataset exists.

Usage:
    python scripts/evaluate_http_validation_experiment.py \
        --dataset experiments/http_validation/human_labeled_http_findings.csv \
        --out experiments/http_validation/results/current.json

The script is offline and read-only with respect to the dataset. If the dataset
is missing or has no complete human labels it reports NOT_AVAILABLE and never
invents metrics.
"""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.core.http_validation_experiment import run_experiment  # noqa: E402

DEFAULT_DATASET = REPO / "experiments" / "http_validation" / "human_labeled_http_findings.csv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    result = run_experiment(args.dataset, args.out)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") == "READY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
