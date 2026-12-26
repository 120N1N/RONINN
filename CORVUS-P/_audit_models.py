import joblib, glob, os
for f in sorted(glob.glob('models/*.pkl')):
    m=joblib.load(f)
    print('====',f,os.path.getsize(f))
    for a in ['n_features_in_','feature_names_in_','classes_','n_estimators','max_depth','random_state','class_weight','criterion']:
        try:
            v=getattr(m,a)
            print(' ',a,'=',list(v) if hasattr(v,'__iter__') and not isinstance(v,str) and a!='classes_' else v)
        except Exception as e: print(' ',a,'NA')
    print('  estimators',len(getattr(m,'estimators_',[])))
