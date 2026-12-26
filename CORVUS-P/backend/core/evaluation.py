"""
Evaluation helpers for Corvus.

IMPORTANT: these functions only compute metrics from real measured inputs.
Earlier versions returned hardcoded/random numbers; that was removed because
fabricated metrics must never be presented as experimental results.
"""
import time
from typing import Any, Dict, List


class EvaluationManager:
    @staticmethod
    def measure_scan_overhead(raw_scan_seconds: float, with_features_seconds: float) -> Dict[str, float]:
        """Compute overhead from two real measured durations (seconds)."""
        raw = max(0.0, float(raw_scan_seconds))
        full = max(0.0, float(with_features_seconds))
        overhead = max(0.0, full - raw)
        pct = (overhead / raw * 100.0) if raw > 0 else 0.0
        return {
            "raw_scan_seconds": round(raw, 3),
            "scan_with_features_seconds": round(full, 3),
            "feature_overhead_seconds": round(overhead, 3),
            "feature_overhead_percent": round(pct, 2),
        }

    @staticmethod
    def compare_false_positive_rates(raw_total: int, raw_fp: int, filtered_total: int, filtered_fp: int) -> Dict[str, Any]:
        """Compute FPR from real labelled counts (true/false positives)."""
        raw_total = max(0, int(raw_total))
        raw_fp = max(0, int(raw_fp))
        filtered_total = max(0, int(filtered_total))
        filtered_fp = max(0, int(filtered_fp))
        raw_rate = (raw_fp / raw_total) if raw_total else 0.0
        filtered_rate = (filtered_fp / filtered_total) if filtered_total else 0.0
        reduction = ((raw_rate - filtered_rate) / raw_rate * 100.0) if raw_rate > 0 else 0.0
        return {
            "raw_scanner_fpr": round(raw_rate, 4),
            "corvus_fpr": round(filtered_rate, 4),
            "relative_fpr_reduction_percent": round(reduction, 2),
        }

    @staticmethod
    def timer():
        return time.perf_counter()


def measure_callable_seconds(fn, *args, **kwargs):
    """Utility: run a callable and return (result, elapsed_seconds)."""
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, time.perf_counter() - start
