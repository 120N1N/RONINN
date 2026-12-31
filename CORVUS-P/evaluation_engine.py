"""Top-level wrapper for the evaluation engine."""
from experiment_harness.evaluation_engine import (  # noqa: F401
    EVALUATION_SCHEMA,
    EVALUATION_VERSION,
    canonicalize_oracle_results,
    compute_binary_metrics,
    evaluate_experiment,
    render_evaluation_markdown,
    scenario_eligibility,
    write_evaluation,
)

__all__ = [
    "EVALUATION_SCHEMA",
    "EVALUATION_VERSION",
    "canonicalize_oracle_results",
    "compute_binary_metrics",
    "evaluate_experiment",
    "render_evaluation_markdown",
    "scenario_eligibility",
    "write_evaluation",
]
