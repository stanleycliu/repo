# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 10:05:41 2024

@author: chliu
"""

import pandas as pd
import os,sys,copy
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

PATH= os.path.dirname(__file__)
RAW_INDEX_COL='Date'
#CURR_PATH=os.getcwd()
DEF_FILE_IN='Outliers.csv'
RAW_INDEX_COL='Date'

print(PATH)
#df_raw=pd.read_csv(os.path.join(CURR_PATH, DEF_FILE_IN),index_col=RAW_INDEX_COL)
df_raw=pd.read_csv(os.path.join(PATH, DEF_FILE_IN),index_col=False)
df_raw['Date']=pd.to_datetime(df_raw['Date'])
stat= [df_raw['Price'].mean(),df_raw['Price'].std(),df_raw['Price'].count() ]
m, st = stat[0], stat[1]

contam = float(.02)
scaler = StandardScaler()
#-1 in reshape function is used when you dont know or want to explicitly tell the dimension of that axis.E.G. 
#If you have an array of shape (2,4) then reshaping it with (-1, 1), 
#then the array will get reshaped in such a way that the resulting array has only 1 column and this is only possible by having 8 rows, hence, (8,1).
np_scaled = scaler.fit_transform(df_raw['Price'].values.reshape(-1, 1))
data = pd.DataFrame(np_scaled)
model =  IsolationForest(contamination=contam)

model.fit(data) 
data['anomaly'] = model.predict(data)
anom= data[data['anomaly']==-1]
df_reg=df_raw.loc[~df_raw.index.isin (anom.index),:]
st_reg= [df_reg['Price'].mean(),  df_reg['Price'].std()]

bad= df_raw.loc[anom.index,:]
bad['z_score']=bad['Price'].apply(lambda x: (x-m)/st)
print (df_raw.loc[anom.index,:])

# visualization
fig, ax = plt.subplots(figsize=(10,6))

ax.scatter(df_raw.index, df_raw['Price'], color='black', label = 'Normal')
ax.scatter(bad.index,bad['Price'], color='red', label = 'Anomaly')
plt.legend()
plt.grid()
plt.show();