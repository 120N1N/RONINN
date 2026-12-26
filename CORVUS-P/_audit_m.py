import joblib, pandas as pd, numpy as np
m=joblib.load('models/rf_ds5_est100.pkl')
print('max_depth',m.max_depth,'n_estimators',m.n_estimators,'classes',m.classes_,'feature_names',list(m.feature_names_in_))
print('n_features',m.n_features_in_)
# manifest scan check
import json,glob,os
man=json.load(open(sorted(glob.glob('tools_output/*/parameters.json'))[0],encoding='utf-8'))
print('sample manifest keys:',list(man.keys())[:25])
print(json.dumps({k:man[k] for k in list(man.keys())[:12]},indent=1)[:1200])
