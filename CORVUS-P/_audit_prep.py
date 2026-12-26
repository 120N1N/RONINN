import pandas as pd, glob, os
for f in sorted(glob.glob('datasets/preprocessed/*.csv')):
    df=pd.read_csv(f,nrows=3)
    print(os.path.basename(f), 'cols',len(df.columns), list(df.columns)[:16])
