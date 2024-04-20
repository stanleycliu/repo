# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 10:05:41 2024

@author: chliu
"""

import pandas as pd
import os,sys,copy
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
RAW_INDEX_COL='Date'
CURR_PATH=os.getcwd()
DEF_FILE_IN='Outliers.csv'
RAW_INDEX_COL='Date'

#df_raw=pd.read_csv(os.path.join(CURR_PATH, DEF_FILE_IN),index_col=RAW_INDEX_COL)
df_raw=pd.read_csv(os.path.join(CURR_PATH, DEF_FILE_IN),index_col=False)
stat= [df_raw['Price'].mean(),df_raw['Price'].std(),df_raw['Price'].count() ]
contam = float(.01)
scaler = StandardScaler()
np_scaled = scaler.fit_transform(df_raw['Price'].values.reshape(-1, 1))
data = pd.DataFrame(np_scaled)
model =  IsolationForest(contamination=contam)
model.fit(data) 
data['anomaly'] = model.predict(data)
anom= data[data['anomaly']==-1]
bad=df_raw.loc[anom.index,:]
bad['z_score']=bad['Price'].apply(lambda x: (x-m)/st)
print (df_raw.loc[anom.index,:])