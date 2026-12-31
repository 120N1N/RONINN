import os, json, hashlib, time, warnings
import numpy as np, pandas as pd, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

warnings.filterwarnings('ignore')
BASE = r'D:\folsrc\RONINN\CORVUS-P'
OUT = r'D:\jurnal\conference\output\work_files\_repro_ds5_refit.pkl'
tr = pd.read_csv(os.path.join(BASE, r'datasets\preprocessed\323383750fb840628f27d7f0eb49e88e_train.csv'))
te = pd.read_csv(os.path.join(BASE, r'datasets\preprocessed\323383750fb840628f27d7f0eb49e88e_test.csv'))
Xtr, ytr = tr.drop(columns=['label']), tr['label']
Xte, yte = te.drop(columns=['label']), te['label']
saved = joblib.load(os.path.join(BASE, r'models\rf_ds5_est100.pkl'))
t0 = time.time()
m = RandomForestClassifier(n_estimators=100, max_depth=15, class_weight='balanced', random_state=42)
m.fit(Xtr, ytr)
fit_sec = time.time() - t0
pred = m.predict(Xte)
spred = saved.predict(Xte)
tn, fp, fn, tp = confusion_matrix(yte, pred, labels=[0, 1]).ravel()
res = {
    'fit_seconds': round(fit_sec, 2),
    'train_shape': list(tr.shape), 'test_shape': list(te.shape),
    'n_estimators': len(m.estimators_),
    'max_depth_param': m.max_depth,
    'criterion': m.criterion, 'class_weight': m.class_weight, 'random_state': m.random_state,
    'sklearn_version': __import__('sklearn').__version__,
    'metrics': {
        'accuracy': float(accuracy_score(yte, pred)),
        'precision': float(precision_score(yte, pred, zero_division=0)),
        'recall': float(recall_score(yte, pred, zero_division=0)),
        'f1_score': float(f1_score(yte, pred, zero_division=0)),
        'fpr': float(fp / (fp + tn)),
        'cm': {'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp)},
    },
    'pred_equal_to_saved': bool(np.array_equal(pred, spred)),
    'pred_disagreements': int(np.sum(pred != spred)),
    'feature_importance_max_abs_diff': float(np.max(np.abs(m.feature_importances_ - saved.feature_importances_))),
    'feature_importance_equal': bool(np.allclose(m.feature_importances_, saved.feature_importances_, rtol=0, atol=1e-15)),
    'saved_sklearn_version_attr': getattr(saved, '_sklearn_version', None),
}
joblib.dump(m, OUT)
res['refit_sha256_16'] = hashlib.sha256(open(OUT, 'rb').read()).hexdigest().upper()[:16]
res['saved_sha256_16'] = hashlib.sha256(open(os.path.join(BASE, r'models\rf_ds5_est100.pkl'), 'rb').read()).hexdigest().upper()[:16]
res['refit_size'] = os.path.getsize(OUT)
res['saved_size'] = os.path.getsize(os.path.join(BASE, r'models\rf_ds5_est100.pkl'))
with open(r'D:\jurnal\conference\output\work_files\_repro_ds5_result.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, indent=2)
print(json.dumps(res, indent=2))
