# -*- coding: utf-8 -*-
"""Phase 5 model artifact verification (30 Dec 2026). Read-only."""
import hashlib
import json
import os
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

warnings.filterwarnings("ignore")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO = r"D:\folsrc\RONINN\CORVUS-P"
MODEL = os.path.join(REPO, "models", "rf_ds5_est100.pkl")
TRAIN = os.path.join(REPO, "datasets", "preprocessed", "323383750fb840628f27d7f0eb49e88e_train.csv")
TEST = os.path.join(REPO, "datasets", "preprocessed", "323383750fb840628f27d7f0eb49e88e_test.csv")
CANON = os.path.join(REPO, "docs", "development", "canonical-metrics-2026-12-30.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    C = json.load(open(CANON, encoding="utf-8"))
    model = joblib.load(MODEL)
    te = pd.read_csv(TEST)
    Xte, yte = te.drop(columns=["label"]), te["label"]
    pred = model.predict(Xte)
    tn, fp, fn, tp = confusion_matrix(yte, pred, labels=[0, 1]).ravel()
    metrics = {
        "accuracy": float(accuracy_score(yte, pred)),
        "precision": float(precision_score(yte, pred, zero_division=0)),
        "recall": float(recall_score(yte, pred, zero_division=0)),
        "f1": float(f1_score(yte, pred, zero_division=0)),
        "fpr": float(fp / (fp + tn)) if (fp + tn) else None,
        "confusion": {"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)},
    }
    checks = {
        "model_exists": os.path.isfile(MODEL),
        "model_size_bytes": os.path.getsize(MODEL),
        "model_size_matches_canonical": os.path.getsize(MODEL) == C["rf"]["model_size_bytes"],
        "model_sha256": sha256(MODEL),
        "model_sha256_matches_canonical": sha256(MODEL) == C["rf"]["model_sha256"],
        "n_features_in": int(getattr(model, "n_features_in_", -1)),
        "n_estimators": int(len(getattr(model, "estimators_", []))),
        "test_rows": int(len(te)),
        "metrics_recomputed": metrics,
        "metrics_match_canonical": (
            abs(metrics["accuracy"] - C["rf"]["accuracy"]) < 1e-12
            and abs(metrics["precision"] - C["rf"]["precision"]) < 1e-12
            and abs(metrics["recall"] - C["rf"]["recall"]) < 1e-12
            and abs(metrics["f1"] - C["rf"]["f1"]) < 1e-12
            and abs(metrics["fpr"] - C["rf"]["fpr"]) < 1e-12
            and metrics["confusion"]["TN"] == C["rf"]["confusion_matrix"]["TN"]
            and metrics["confusion"]["FP"] == C["rf"]["confusion_matrix"]["FP"]
            and metrics["confusion"]["FN"] == C["rf"]["confusion_matrix"]["FN"]
            and metrics["confusion"]["TP"] == C["rf"]["confusion_matrix"]["TP"]
        ),
        "rf_role_canonical": C["rf"]["role"],
        "rf_used_for_validation": C["rf"]["used_for_validation"],
        "rf_ground_truth_for_http": C["rf"]["ground_truth_for_http"],
    }
    failures = []
    if not checks["model_size_matches_canonical"]:
        failures.append("size mismatch")
    if not checks["model_sha256_matches_canonical"]:
        failures.append("sha256 mismatch")
    if not checks["metrics_match_canonical"]:
        failures.append("metrics mismatch")
    if checks["rf_role_canonical"] != "ADVISORY_ONLY":
        failures.append("rf role not ADVISORY_ONLY")
    checks["failures"] = failures
    checks["status"] = "PASS" if not failures else "FAIL"
    print(json.dumps(checks, indent=2, ensure_ascii=False))
    return 0 if checks["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
