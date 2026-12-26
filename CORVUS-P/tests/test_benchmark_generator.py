"""Reproducibility tests for the synthetic benchmark v2 generator."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "generate_benchmark_v2.py"
LEGACY_CSV = ROOT / "docs" / "100_sampel_verifikasi_manual_bab4.csv"


def _load_generator():
    spec = importlib.util.spec_from_file_location("generate_benchmark_v2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_same_seed_reproduces_identical_csv(tmp_path):
    gen = _load_generator()
    out_a = tmp_path / "a" / "bench.csv"
    out_b = tmp_path / "b" / "bench.csv"
    ma = gen.write_benchmark(out_a, seed=42)
    mb = gen.write_benchmark(out_b, seed=42)
    assert out_a.read_bytes() == out_b.read_bytes()
    assert ma["csv"]["sha256"] == mb["csv"]["sha256"] == _sha256(out_a)
    assert ma["summary"] == mb["summary"]


def test_different_seed_changes_csv(tmp_path):
    gen = _load_generator()
    out_a = tmp_path / "a.csv"
    out_b = tmp_path / "b.csv"
    gen.write_benchmark(out_a, seed=42)
    gen.write_benchmark(out_b, seed=43)
    assert out_a.read_bytes() != out_b.read_bytes()


def test_default_shape_distribution_and_matrix_consistency(tmp_path):
    gen = _load_generator()
    out = tmp_path / "bench.csv"
    manifest = gen.write_benchmark(out, seed=42)
    df = pd.read_csv(out)

    assert list(df.columns) == gen.COLUMNS
    assert df.shape == (100, 9)
    assert df["id"].tolist() == list(range(1, 101))
    assert (df["ground_truth"] == gen.GT_VALID).sum() == 38
    assert (df["ground_truth"] == gen.GT_BENIGN).sum() == 62

    # Predictions and evaluation_matrix must be mathematically consistent.
    assert (df["ai_prediction"] == (df["rf_confidence_score"] >= 0.70).map(
        {True: gen.PRED_VALID, False: gen.PRED_NOISE}
    )).all()
    matrix = manifest["summary"]["matrix"]
    assert matrix == {"TP": 35, "TN": 58, "FP": 4, "FN": 3}
    assert manifest["legacy_artifact"]["reproduced_by_this_generator"] is False
    assert manifest["legacy_artifact"]["sha256"] == _sha256(LEGACY_CSV)

    # Raw CSV keeps exactly 3 decimals for scores.
    score_tokens = out.read_text(encoding="utf-8").splitlines()[1:]
    assert len(score_tokens) == 100
    for line in score_tokens:
        score = line.split(",")[5]
        assert len(score.split(".")[1]) == 3


def test_generator_does_not_touch_legacy_artifact(tmp_path):
    gen = _load_generator()
    before = _sha256(LEGACY_CSV)
    gen.write_benchmark(tmp_path / "bench.csv", seed=42)
    assert _sha256(LEGACY_CSV) == before


def test_invalid_parameters_rejected(tmp_path):
    gen = _load_generator()
    with pytest.raises(ValueError):
        gen.write_benchmark(tmp_path / "x.csv", n_valid=5, n_missed=6)
    with pytest.raises(ValueError):
        gen.write_benchmark(tmp_path / "x.csv", n_valid=0, n_benign=0)
