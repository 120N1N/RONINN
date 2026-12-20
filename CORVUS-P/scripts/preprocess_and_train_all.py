import os
import sys
import logging
from datetime import datetime

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.db.database import SessionLocal
from backend.db import models
from backend.core.preprocess import DatasetPreprocessor
from backend.core.train import RandomForestTrainer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("batch_pipeline")

DATASETS_CONFIG = [
    {
        "file": "datasets/sqli_dataset.csv",
        "label_col": "Vulnerability_Status",
        "name": "SQL Injection Payloads (SQLi)",
        "max_samples": 80000
    },
    {
        "file": "datasets/labeled.csv",
        "label_col": "label",
        "name": "Web Access & Attack Logs (HTTP)",
        "max_samples": 100000
    },
    {
        "file": "datasets/GUIDE_Test(microsoft).csv",
        "label_col": "IncidentGrade",
        "name": "Microsoft Threat & Incident Alerts (GUIDE)",
        "max_samples": 80000
    },
    {
        "file": "datasets/diversevul_20230702.json",
        "label_col": "target",
        "name": "DiverseVul Software Vulnerabilities",
        "max_samples": 80000
    }
]

def main():
    db = SessionLocal()
    try:
        admin_user = db.query(models.User).filter(models.User.username == "admin").first()
        if not admin_user:
            logger.error("Admin user not found in database!")
            return
        admin_id = admin_user.id
        logger.info(f"Using Admin ID: {admin_id}")

        results = []

        for idx, cfg in enumerate(DATASETS_CONFIG, 1):
            file_path = cfg["file"]
            if not os.path.exists(file_path):
                logger.warning(f"[{idx}/4] File not found: {file_path}, skipping...")
                continue

            logger.info("=" * 60)
            logger.info(f"[{idx}/4] Memulai Preprocessing: {cfg['name']} ({file_path})")
            logger.info("=" * 60)

            try:
                # 1. Preprocessing End-to-End
                dataset_id = DatasetPreprocessor.process_end_to_end(
                    file_path=file_path,
                    label_col=cfg["label_col"],
                    dataset_name=cfg["name"],
                    user_id=admin_id,
                    max_samples=cfg.get("max_samples", 100000)
                )

                dataset_rec = db.query(models.PreprocessedDataset).filter(models.PreprocessedDataset.id == dataset_id).first()
                logger.info(f"✅ Preprocessing Selesai! Dataset ID: {dataset_id} | Rows: {dataset_rec.rows} | Features: {dataset_rec.features}")

                # 2. Training Random Forest
                logger.info(f"🚀 Memulai Training Random Forest untuk Dataset #{dataset_id} (n_estimators=100)...")
                train_params = {"n_estimators": 100, "max_depth": None}
                model_id = RandomForestTrainer.train(
                    dataset_id=dataset_id,
                    params=train_params,
                    user_id=admin_id
                )

                model_rec = db.query(models.TrainedModel).filter(models.TrainedModel.id == model_id).first()
                metrics = model_rec.metrics or {}
                logger.info(f"🏆 Training Berhasil! Model ID: {model_id}")
                logger.info(f"   Accuracy : {metrics.get('accuracy', 0) * 100:.2f}%")
                logger.info(f"   Precision: {metrics.get('precision', 0) * 100:.2f}%")
                logger.info(f"   Recall   : {metrics.get('recall', 0) * 100:.2f}%")
                logger.info(f"   F1-Score : {metrics.get('f1_score', 0) * 100:.2f}%")

                results.append({
                    "dataset_id": dataset_id,
                    "dataset_name": cfg["name"],
                    "rows": dataset_rec.rows,
                    "model_id": model_id,
                    "metrics": metrics
                })

            except Exception as e:
                logger.error(f"❌ Gagal memproses {cfg['name']}: {e}", exc_info=True)

        # Set best model as active
        if results:
            best_model_id = max(results, key=lambda x: x["metrics"].get("f1_score", 0))["model_id"]
            db.query(models.TrainedModel).update({models.TrainedModel.is_active: False})
            best_model = db.query(models.TrainedModel).filter(models.TrainedModel.id == best_model_id).first()
            if best_model:
                best_model.is_active = True
                db.commit()
                logger.info(f"🌟 Model ID {best_model_id} ({best_model.name}) diaktifkan sebagai Active Model!")

        logger.info("\n" + "=" * 60)
        logger.info("RINGKASAN PREPROCESSING & TRAINING 4 DATASET:")
        logger.info("=" * 60)
        for r in results:
            m = r["metrics"]
            logger.info(f"Dataset #{r['dataset_id']} ({r['dataset_name']}) -> Model #{r['model_id']}")
            logger.info(f"  Rows: {r['rows']} | Acc: {m.get('accuracy', 0)*100:.2f}% | F1: {m.get('f1_score', 0)*100:.2f}%")

    finally:
        db.close()

if __name__ == "__main__":
    main()
