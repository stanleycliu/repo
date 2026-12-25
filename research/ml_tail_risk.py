import database.pg_database as pg
from ta.utils import dropna
from ta.momentum import RSIIndicator, StochasticOscillator,StochRSIIndicator
from ta.trend import MACD,EMAIndicator,ADXIndicator
from ta.volatility import BollingerBands,AverageTrueRange
import numpy as np
from sklearn.preprocessing import StandardScaler
import pandas as pd
import datetime
import json 
import os
import random
import re

def remove_special_characters(input_string):
    # Remove special characters using regex
    cleaned_string = re.sub(r'[^a-zA-Z0-9]', '', input_string)
    return cleaned_string

def sig_category(x, threhold_up, threhold_down):
    if x>= threhold_up:
        return 1
    elif x<= threhold_down:
        return -1
    else:
        return 0

def get_all_inner_values(data, inner_key):
    reDic = {}
    for outer_key, inner_dict in data.items():
        if isinstance(inner_dict, dict):
            reDic[outer_key]=inner_dict.get(inner_key)                
        #else:
        #    return data[outer_key].get(inner_key)
    return reDic 

def get_df_by_ticker(ticker,dateFrom, db, type='pct',nday=1):
    qry_tsy=f"""
            select tsf.ts_dt as dtts, 
            tsf.ts_value_float 
            from dbo.time_series_float tsf 
            join dbo.entity e on tsf.entity_id = e.entity_id 
            where e.ticker in ('{ticker}')
            and attribute_id =1 and data_source_id =1
            and ts_dt>= '{dateFrom}'
            order by ts_dt
            """
    dfy= db.get_data_as_dataframe(qry_tsy)
    fld= remove_special_characters(ticker)
    if type=='pct':
        dfy[fld]= (dfy['ts_value_float']-dfy['ts_value_float'].shift(nday))/dfy['ts_value_float'].shift(nday)
        #dfy[fld]= dfy['ts_value_float'].pct_change(nday)
    else: 
        dfy[fld]= dfy['ts_value_float']-dfy['ts_value_float'].shift(nday)
    return dfy.loc[:,['dtts',fld]]

ticker='SPY'
dateFrom='2020-01-01'
runDate = datetime.datetime.today().strftime("%Y-%m-%d")

input_param={
    '1 day': {'threshold': 0.004,
            'targetCol': 'ret_f1',
            'targetCatCol': 'cat_f1',
            'discount': 0.8,
            'nday': 1},
    '2 day': {'threshold': 0.005,
            'targetCol': 'ret_f2',
            'targetCatCol': 'cat_f2',
            'discount': 0.8,
            'nday': 2},            
    '3 day': {'threshold': 0.006,
              'targetCol': 'ret_f3',
              'targetCatCol': 'cat_f3',
              'discount': 0.8,
              'nday': 3},
    '4 day': {'threshold': 0.008,
              'targetCol': 'ret_f4',
              'targetCatCol': 'cat_f4',
              'discount': 0.8,
              'nday': 4},              
    '5 day': {'threshold': 0.01,
                'targetCol': 'ret_f5',
                'targetCatCol': 'cat_f5',
                'discount': 0.8,
                'nday': 5},
    '10 day': {'threshold': 0.015,
                'targetCol': 'ret_f10',
                'targetCatCol': 'cat_f10',
                'discount': 0.8,
                'nday': 10}                
                }
features=['rsi14','macd','macd_signal','macd_diff','rng_std_14','px_ema20_pct','px_ema50_pct','ema20_ema50_pct',
          'adx','adx_pos','adx_neg','atr',
            'stoch_rsi','stoch_rsi_d','stoch_rsi_k','stoch_k','stoch_d','stoch_diff','bol_hband','bol_mband',
          'bol_lband','bol_hband_ind','bol_lband_ind','vix']

inDay= '3 day'
nday= input_param[inDay]['nday']
tgtCol=input_param[inDay]['targetCatCol']
threshold=input_param[inDay]['threshold']*3
thDiscount=input_param[inDay]['discount']
retFc = input_param[inDay]['targetCol']
thDiscount= 1.0
splitR= 0.85
beta= 1


qry_ohlcv=f"""
    select ticker, dtts , open, high, low, close, volume
    from dbo.v_equity_price_adj where ticker='{ticker}' 
    order by 2
"""
qry_vix=f"""
    select entity_id, dtts, open, high, low, close  
    from dbo.ohlcv where entity_id =610 and  dtts >'20200101' and data_source_id =6
    order by dtts;
"""

db= pg.PostgresDatabase()
df= db.get_data_as_dataframe(qry_ohlcv)

dfv= db.get_data_as_dataframe(qry_vix)
dfv['vx_rng_1']= np.sign(dfv['close']-dfv['close'].shift(1))*(dfv['high']-dfv['low'])/100
dfv.rename(columns={'close':'vix'},inplace=True)
dfv=dfv.loc[:,['dtts','vix','vx_rng_1']]
dfv.vix=dfv.vix/100
dfv['std_rng_vol_10']= dfv['vx_rng_1'].rolling(10).std()*np.sqrt(252)

#Get Treasury yield
dfy= get_df_by_ticker('^TNX',dateFrom,  db, 'diff', nday)
dfx= get_df_by_ticker('DX-Y.NYB', dateFrom, db,'pct', nday)
dyFld = [remove_special_characters('^TNX'), remove_special_characters('DX-Y.NYB')]
features.extend(dyFld)
#print(dfv)
#calculate technical indicators
##----------------------------------------------------------------------##
indicator_rsi = RSIIndicator(close=df["close"], window=14)
df['rsi14']= indicator_rsi.rsi()

indicator_macd = MACD(close=df["close"], window_fast =12,window_slow=26,window_sign =9 )
df['macd']= indicator_macd.macd()
df['macd_signal']= indicator_macd.macd_signal()
df['macd_diff']= indicator_macd.macd_diff()
indicator_ema20 = EMAIndicator(close=df["close"], window= 20)
df['ema20']= indicator_ema20.ema_indicator()
indicator_ema50 = EMAIndicator(close=df["close"], window= 50)
df['ema50']= indicator_ema50.ema_indicator()
indicator_ema200 = EMAIndicator(close=df["close"], window= 200)
df['ema200']= indicator_ema200.ema_indicator()
df['px_ema20_pct']= (df['close']-df['ema20'])/df['ema20']
df['px_ema50_pct']= (df['close']-df['ema50'])/df['ema50']
df['ema20_ema50_pct']= (df['ema20']-df['ema50'])/df['ema50']

indicator_stoch_rsi = StochRSIIndicator(close=df["close"], window=14)
df['stoch_rsi']= indicator_stoch_rsi.stochrsi()
df['stoch_rsi_d']= indicator_stoch_rsi.stochrsi_d()   
df['stoch_rsi_k']= indicator_stoch_rsi.stochrsi_k()  
#-------------------------------------------------------------#
#Return calculation
df['close_1']=df['close'].shift(1)
df['rng_1']= np.sign(df['close']-df['close_1'])*(df['high']-df['low'])/df['close']
df['rng_std_10']= df['rng_1'].rolling(10).std()*np.sqrt(252)
df['rng_std_14']= df['rng_1'].rolling(14).std()*np.sqrt(252)

df['ret_1']= (df['close']-df['close'].shift(1))/df['close'].shift(1)
df['ret_3']= (df['close']-df['close'].shift(3))/df['close'].shift(3)
df['ret_5']= (df['close']-df['close'].shift(5))/df['close'].shift(5)
df['ret_10']= (df['close']-df['close'].shift(10))/df['close'].shift(10)
df['ret_21']= (df['close']-df['close'].shift(21))/df['close'].shift(21)
##return standard deviation
df['std_3']= df['ret_1'].rolling(3).std()
df['std_5']= df['ret_1'].rolling(5).std()
df['std_10']= df['ret_1'].rolling(10).std()
df['std_21']= df['ret_1'].rolling(21).std()
#ADX line
#Below 20: Considered a weak or range-bound market 
#Between 20 and 25: Potential trend developing 
#Above 25: Strong trend present 
indicator_adx = ADXIndicator(high=df["high"], low=df["low"], close=df["close"], window=14)
df['adx']= indicator_adx.adx()
df['adx_pos']= indicator_adx.adx_pos()
df['adx_neg']= indicator_adx.adx_neg()
#Stochastics oscillator
#%K: tracks the current price position, 
#%D: smooths out the data to filter market noise
#Readings above 80 indicate overbought conditions, below 20 suggest oversold conditions.
#Traders use %K and %D crossovers to generate buy and sell signals, with bullish crossovers indicating potential buys and bearish crossovers indicating potential sells.
#Divergence between price action and the stochastic oscillator can signal potential trend reversals.
stoch_indicator= StochasticOscillator(df.close,df.high,df.low,window =14,smooth_window=3 )
df['stoch_k']= stoch_indicator.stoch()
df['stoch_d']= stoch_indicator.stoch_signal()
df['stoch_diff']= df['stoch_k']-df['stoch_d']
#Average True Range (ATR )
atr_indicator = AverageTrueRange(high=df["high"], low=df["low"], close=df["close"], window=14)
df['atr']= atr_indicator.average_true_range()/df['close_1']

#Bollinger Bands
#Bollinger Bands to assess market volatility and identify potential entry and exit points,on the idea that prices tend to remain within the bands' upper and lower limits.
#The direction of the middle band can indicate a trend's strength: when it's heading upward, it suggests an uptrend, and the converse when heading downward. 
##In addition, the width of the bands reflects market volatility. Narrow bands indicate less volatility, which means a significant price move could be imminent.
#As the price touches or moves outside the upper band, it could be overbought, suggesting a potential selling or short opportunity. 
#Similarly, if the price touches or falls outside the lower band, the asset may be oversold, indicating a possible buying opportunity. 
boll_indicator= BollingerBands(df.close,window=20,window_dev=2)
df['bol_hband']= boll_indicator.bollinger_hband()
df['bol_mband']= boll_indicator.bollinger_mavg()
df['bol_lband']= boll_indicator.bollinger_lband()
df['bol_hband_ind']= boll_indicator.bollinger_hband_indicator()
df['bol_lband_ind']= boll_indicator.bollinger_lband_indicator()
##Forecasting
df['ret_f1']= (df['close'].shift(-1)-df['close'])/df['close']
df['ret_f2']= (df['close'].shift(-2)-df['close'])/df['close']
df['ret_f3']= (df['close'].shift(-3)-df['close'])/df['close']
df['ret_f4']= (df['close'].shift(-4)-df['close'])/df['close']
df['ret_f5']= (df['close'].shift(-5)-df['close'])/df['close']
df['ret_f10']= (df['close'].shift(-10)-df['close'])/df['close']
#merge vix data
df= pd.merge(df, dfv, on='dtts',how='left')
df= pd.merge(df, dfy, on='dtts',how='left')
df= pd.merge(df, dfx, on='dtts',how='left')

ranState= random.randint(1, 60)
df[tgtCol]= df[retFc].apply(lambda x: sig_category(x,threshold*beta,-threshold*thDiscount*beta))

xRaw= df.loc[:,features]
y= df.loc[:,tgtCol]

scaler = StandardScaler()
x = scaler.fit_transform(xRaw)
dSize= len(df)

split= int(splitR*dSize)
x_train, x_test = x[50:split], x[split:]
y_train, y_test = y[50:split], y[split:]

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report,accuracy_score

rf_clf = RandomForestClassifier(n_estimators=100, random_state= ranState)
model = rf_clf.fit(x_train, y_train)
report = classification_report(y_test, model.predict(x_test),output_dict=True)
#print(report)
dicPrecision=get_all_inner_values(report,'precision')
dicP= {int(key): value for key, value in dicPrecision.items() if len(key)<=2}
dicRecall= get_all_inner_values(report,'recall')
dicRc= {int(key): value for key, value in dicRecall.items() if len(key)<=2}

accuracy= accuracy_score(y_test, model.predict(x_test))
#print("The accuracy of the model is:")
#print(accuracy)

testResult=model.predict(x_test)
dfOut=df.loc[split:,['ticker','dtts','close',retFc]]
dfOut= dfOut.rename(columns={retFc:'fc_ret'})
dfOut['fc_type']= retFc
dfOut['prediction']=testResult
dfOut.insert(0,'run_date',runDate)
dfOut['model']='RandomForest'
dfOut['nday']=nday
dfOut['accuracy']=accuracy
dfOut['threshold']=threshold
dfOut['discount']=thDiscount
dfOut['radom_state']= ranState
dfOut['split_ratio']=splitR
#dfOut['feature']=','.join(features)
#dfOut['target']=tgtCol
dfOut['precision']= dfOut['prediction'].map(dicP)
dfOut['recall']= dfOut['prediction'].map(dicRc)
#bdate=df['dtts'][split:]
#out=pd.DataFrame.from_dict(dict(zip(bdate,testResult)).items())
#out.columns=['date','prediction']
dfTail = dfOut[dfOut['prediction']==-1]
print(dfTail.tail(30))

path=r"C:\Data\IB"

fileOut="equity_predict_ib"+ticker+".csv"
file_path=os.path.join(path,fileOut)
dfOut.to_csv(file_path, index=False)
print(dfOut.tail(30))

import database.pg_database as pg
target_tbl= "raw.lab_eq_lm_model"
sql_truncate=f"truncate table {target_tbl} "

#db= pg.PostgresDatabase()
#db.execute_sql(sql_truncate)
#load data into raw table
#db.df_table_copy(target_tbl,dfd)
"""
y_ret=df.loc[:,'ret_f5']
y_ret_train, y_ret_test = y_ret[:split], y_ret[split:]
model_ret= rf_clf.fit(x_train, y_ret_train)
report_ret = classification_report(y_ret_test, model_ret.predict(x_test))
accuracy_ret= accuracy_score(y_ret_test, model_ret.predict(x_test))
testResult_ret=model_ret.predict(x_test)
out_ret=pd.DataFrame.from_dict(dict(zip(bdate,testResult_ret)).items())
out_ret.columns=['date','prediction']
out_ret['ret_f5']=y_ret_test[split:].values

mode_type='price'
fileOutRet="equity_predict_ib"+ticker+'_ret_'+mode_type+".csv"
file_path2=os.path.join(path,fileOutRet)
out_ret.to_csv(file_path2, index=False)
"""


