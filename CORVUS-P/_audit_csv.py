import pandas as pd
f='docs/100_sampel_verifikasi_manual_bab4.csv'
df=pd.read_csv(f)
print('shape',df.shape); print('cols',list(df.columns)); print(df.head(8).to_string()); print(df.tail(5).to_string())
print('ground_truth',df['ground_truth'].value_counts().to_dict())
print('tools',df['scanner_tool'].value_counts().to_dict())
print('scores unique',df['rf_confidence_score'].nunique(),'min',df['rf_confidence_score'].min(),'max',df['rf_confidence_score'].max())
print('score .744 count',(df['rf_confidence_score']==0.744).sum())
if 'id' in df.columns: print('id range',df['id'].min(),df['id'].max())
