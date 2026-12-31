import os, json, time, hashlib, warnings
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split

warnings.filterwarnings('ignore')
BASE = r'D:\folsrc\RONINN\CORVUS-P'
RAW = os.path.join(BASE, r'datasets\diversevul_20230702.json')
TR = os.path.join(BASE, r'datasets\preprocessed\323383750fb840628f27d7f0eb49e88e_train.csv')
TE = os.path.join(BASE, r'datasets\preprocessed\323383750fb840628f27d7f0eb49e88e_test.csv')

t0 = time.time()
cwe_str = []
labels = []
n = 0
with open(RAW, encoding='utf-8') as f:
    for line in f:
        s = line.strip()
        if not s:
            continue
        r = json.loads(s)
        cwe_str.append(str(r.get('cwe')))
        labels.append(1 if str(r.get('target', 0)).lower().strip() in ('1', '1.0', 'true') else 0)
        n += 1
read_sec = time.time() - t0
y = pd.Series(labels, name='label')
cat = pd.Categorical(cwe_str)
codes = pd.Series(cat.codes + 1, name='owasp_category')
N = len(y)
df = pd.DataFrame({
    'severity_score': np.full(N, 1.0),
    'tool_source': np.ones(N, dtype=np.int64),
    'owasp_category': codes.astype(np.int64),
    'endpoint_depth': np.zeros(N, dtype=np.int64),
    'has_payload': np.zeros(N, dtype=np.int64),
    'response_length': np.zeros(N, dtype=np.int64),
    'caido_request_verb': np.ones(N, dtype=np.int64),
    'caido_param_count': np.zeros(N, dtype=np.int64),
    'caido_auth_headers_present': np.zeros(N, dtype=np.int64),
    'caido_content_type': np.ones(N, dtype=np.int64),
    'caido_response_size_mean': np.full(N, 1000.0),
    'caido_response_size_std': np.full(N, 100.0),
    'caido_status_codes_seen': np.ones(N, dtype=np.int64),
    'caido_endpoint_depth': np.ones(N, dtype=np.int64),
})
X = df
stratify_y = y if (len(y.unique()) > 1 and y.value_counts().min() > 1) else None
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify_y)
gen_tr = Xtr.copy(); gen_tr['label'] = ytr
gen_te = Xte.copy(); gen_te['label'] = yte
saved_tr = pd.read_csv(TR); saved_te = pd.read_csv(TE)
res = {
    'raw_rows': n, 'positives': int(y.sum()), 'read_seconds': round(read_sec, 2),
    'categories': int(len(cat.categories)),
    'train_shape_gen': list(gen_tr.shape), 'test_shape_gen': list(gen_te.shape),
    'train_shape_saved': list(saved_tr.shape), 'test_shape_saved': list(saved_te.shape),
    'train_equal': bool(gen_tr.reset_index(drop=True).equals(saved_tr.reset_index(drop=True))),
    'test_equal': bool(gen_te.reset_index(drop=True).equals(saved_te.reset_index(drop=True))),
    'train_labels_equal': bool(np.array_equal(gen_tr['label'].values, saved_tr['label'].values)),
    'test_labels_equal': bool(np.array_equal(gen_te['label'].values, saved_te['label'].values)),
    'train_cat_equal': bool(np.array_equal(gen_tr['owasp_category'].values, saved_tr['owasp_category'].values)),
    'test_cat_equal': bool(np.array_equal(gen_te['owasp_category'].values, saved_te['owasp_category'].values)),
}
if not res['train_equal']:
    res['train_label_mismatches'] = int((gen_tr['label'].values != saved_tr['label'].values).sum()) if res['train_shape_gen'] == res['train_shape_saved'] else None
    res['train_cat_mismatches'] = int((gen_tr['owasp_category'].values != saved_tr['owasp_category'].values).sum()) if res['train_shape_gen'] == res['train_shape_saved'] else None
if not res['test_equal']:
    res['test_label_mismatches'] = int((gen_te['label'].values != saved_te['label'].values).sum()) if res['test_shape_gen'] == res['test_shape_saved'] else None
    res['test_cat_mismatches'] = int((gen_te['owasp_category'].values != saved_te['owasp_category'].values).sum()) if res['test_shape_gen'] == res['test_shape_saved'] else None
with open(r'D:\jurnal\conference\output\work_files\_repro_split_result.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, indent=2)
print(json.dumps(res, indent=2))
