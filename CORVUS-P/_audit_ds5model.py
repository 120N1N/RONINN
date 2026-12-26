import joblib, warnings
warnings.filterwarnings('ignore')
m=joblib.load('models/rf_ds5_est100.pkl')
for a in ['n_estimators','max_depth','min_samples_split','min_samples_leaf','max_features','class_weight','random_state','criterion']:
    print(a,'=',getattr(m,a))
print('classes',m.classes_,'n_features',m.n_features_in_)
import sklearn; print('loaded sklearn',sklearn.__version__)
print('estimators',len(m.estimators_))
