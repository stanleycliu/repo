import pandas as pd
import os
path=r"C:\Data\Fidelity"
file="Fid_performance_20250910.csv"
df_raw=pd.read_csv(os.path.join(path,file))
df_raw.reset_index()
print(df_raw.head(20))
df_raw['mkt_val_pnl']= df_raw['Market change'].str.replace('$', '', regex=False).str.replace(',', '', regex=False).astype(float)
df_raw['dividends_pnl']= df_raw['Dividends'].str.replace('$', '', regex=False).str.replace(',', '', regex=False).astype(float)
df_raw['interest_pnl']= df_raw['Interest'].str.replace('$', '', regex=False).str.replace(',', '', regex=False).astype(float)
mv_sum = df_raw['mkt_val_pnl'].sum()
div_sum = df_raw['dividends_pnl'].sum()
Int_sum = df_raw['interest_pnl'].sum()
print("total pnl:")
print(sum([mv_sum , div_sum, Int_sum]))
print([mv_sum , div_sum, Int_sum])

