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
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report,accuracy_score

def ret_bucket(rng, x):
    for i in range(len(rng)):
         if x<= rng[i]:
             return i
    return len(rng)
         
def remove_special_characters(input_string):
    # Remove special characters using regex
    cleaned_string = re.sub(r'[^a-zA-Z0-9]', '', input_string)
    return cleaned_string

def sig_category(x, threhold_up, threhold_down):
    if x>= 0:
        return 1
    else:
        return -1    

def get_all_inner_values(data, inner_key):
    reDic = {}
    for outer_key, inner_dict in data.items():
        if isinstance(inner_dict, dict):
            reDic[outer_key]=inner_dict.get(inner_key)                
        #else:
        #    return data[outer_key].get(inner_key)
    return reDic 

#get treasury yield and dollar index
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
rtRng= range(-6,6,2) 
nPeriodFC = 50
splitR= 0.99
db= pg.PostgresDatabase()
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
    '10 day': {'threshold': 0.018,
                'targetCol': 'ret_f10',
                'targetCatCol': 'cat_f10',
                'discount': 0.8,
                'nday': 10}                
                }
featSelect=['rsi14','macd','macd_signal','macd_diff','px_ema20_pct','ema20_ema50_pct',
          'adx_pos','adx_neg','atr',
          'stoch_rsi','stoch_diff',
          'bol_hband_ind','bol_lband_ind','vix','vx_rng_1']
#'stoch_k','stoch_d','adx','bol_hband','bol_mband', 'bol_lband','rng_std_14','px_ema50_pct','vix_chg','stoch_rsi_d','stoch_rsi_k',,'seas'
inDayList=['1 day','2 day','3 day','4 day','5 day','10 day']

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
target_tbl= "raw.lab_model_fc"
sql_truncate=f"truncate table {target_tbl} "
update_model_sql=f"""
    merge into lab.model_price_fc t
    using ( select run_date, ticker,dtts,  close, fc_ret, fc_type, prediction,
    model, nday,accuracy,threshold,discount,radom_state,split_ratio, 
    precision, recall,num_feature,model_ver, current_timestamp::timestamp as last_update_dt
    from  raw.lab_model_fc ) s 
    on t.ticker= s.ticker and t.dtts=s.dtts and t.radom_state= s.radom_state and t.fc_type=s.fc_type 
    and t.run_date=s.run_date and t.threshold=s.threshold and t.split_ratio=s.split_ratio 
    and t.num_feature=s.num_feature and t.model_ver=s.model_ver
    when MATCHED  then 
        update set prediction=s.prediction , fc_ret=s.fc_ret
    when NOT MATCHED  then 
        insert (run_date, ticker,dtts,  close, fc_ret, fc_type, prediction,
    model, nday,accuracy,threshold,discount,radom_state,split_ratio, 
    precision,recall,num_feature, model_ver, last_update_dt) 
        values(s.run_date, s.ticker,s.dtts,  s.close, s.fc_ret, s.fc_type, s.prediction,
    s.model, s.nday,s.accuracy,s.threshold,s.discount,s.radom_state,s.split_ratio, 
    s.precision,s.recall,s.num_feature, s.model_ver,s.last_update_dt)
"""
seas_qry="""
select e.ticker,month, avg(ret) as ret, count(*) nyr
from (
	select  b.entity_id,
	b.yearmonth, 
	month,b.ts_dt, b.close, lag (close,1) over(partition by entity_id order by ts_dt) as preClose,
	(b.close- lag (close,1) over(partition by entity_id order by ts_dt))/lag ( close,1) over(partition by entity_id order by ts_dt) as ret
		from (
				select * from (
					select entity_id,
					date_part('year', ts_dt) *10000+date_part('month', ts_dt) *100+1 as yearMonth,
					date_part('month', ts_dt) as month,
					row_number () over (partition by entity_id,date_part('year', ts_dt) *100+date_part('month', ts_dt) order by ts_dt desc ) as rnk,
					ts_dt ,ts_value_float as close
					from dbo.time_series_float tsf  
					where tsf.entity_id in (37) and attribute_id =1
					and ts_dt> '2000-01-01'
				) a 
				where a.rnk=1 
			) b 
	) c join dbo.entity e on e.entity_id =c.entity_id
group by c.entity_id,month,e.ticker
order by e.ticker, 2
"""
betaDic={'SPY':1,'QQQ':1.16,'IWM':1.3}

beta= betaDic[ticker]
dfse = db.get_data_as_dataframe(seas_qry)
seas = dfse.loc[:,['month','ret']].set_index('month')['ret'].to_dict()
#df['seas'] = df['dtts'].apply(lambda x: seas.get(x.month))
#print(seas)

for inDay in inDayList:
    #inDay= '3 day'
    nday= input_param[inDay]['nday']
    tgtCol=input_param[inDay]['targetCatCol']
    threshold=input_param[inDay]['threshold']
    thDiscount=input_param[inDay]['discount']
    retFc = input_param[inDay]['targetCol']
    #thDiscount= 1.0

    features= featSelect.copy()   

    df = db.get_data_as_dataframe(qry_ohlcv)
    df['seas'] = df['dtts'].apply(lambda x: seas.get(x.month))
    dfv= db.get_data_as_dataframe(qry_vix)    
    dfv['vx_rng_1']= np.sign(dfv['close']-dfv['close'].shift(nday))*(dfv['high']-dfv['low'])/dfv['close'].shift(nday) #* np.sqrt(252)
    dfv.rename(columns={'close':'vix'},inplace=True)
    dfv=dfv.loc[:,['dtts','vix','vx_rng_1']]

    dfv['vix_chg']= dfv['vix'].pct_change(periods= nday)
    dfv.vix=dfv.vix/100    
    dfv['std_rng_vol_10']= dfv['vx_rng_1'].rolling(10).std()*np.sqrt(252)

    #Get Treasury yield
    dfy= get_df_by_ticker(r'^TNX', dateFrom,  db, 'diff', nday)
    dfx= get_df_by_ticker(r'DX-Y.NYB', dateFrom, db,'pct', nday)
    #dfe= get_df_by_ticker(r'^STOXX50E', dateFrom,  db, 'pct', nday)
    dyFld = [remove_special_characters(r'^TNX'), remove_special_characters(r'DX-Y.NYB')]
    #dyFld = [remove_special_characters(r'^TNX'), remove_special_characters(r'DX-Y.NYB'),remove_special_characters(r'^STOXX50E')]

    features.extend(dyFld)
    #print("The features before fx and rate are ")
    #print(features)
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
    #df['rng_std_10']= df['rng_1'].rolling(10).std()*np.sqrt(252)
    df['rng_std_14']= df['rng_1'].rolling(14).std()*np.sqrt(252)

    #ADX line
    #Below 20: Considered a weak or range-bound market , between 20 and 25: Potential trend developing 
    #Above 25: Strong trend present 
    indicator_adx = ADXIndicator(high=df["high"], low=df["low"], close=df["close"], window=14)
    df['adx']= indicator_adx.adx()
    df['adx_pos']= indicator_adx.adx_pos()
    df['adx_neg']= indicator_adx.adx_neg()
    #Stochastics oscillator
    #%K: tracks the current price position, %D: smooths out the data to filter market noise
    #Readings above 80 indicate overbought conditions, below 20 suggest oversold conditions.
    #Use %K and %D crossovers to generate buy and sell signals, with bullish crossovers indicating potential buys and bearish crossovers indicating potential sells.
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
    df['bol_hband']= (df.close-boll_indicator.bollinger_hband())/df.close
    df['bol_mband']= (df.close-boll_indicator.bollinger_mavg())/df.close
    df['bol_lband']= (df.close- boll_indicator.bollinger_lband())/df.close
    df['bol_hband_ind']= boll_indicator.bollinger_hband_indicator()
    df['bol_lband_ind']= boll_indicator.bollinger_lband_indicator()
    ##Forecasting
    retFc='ret_fc'
    df[retFc]= (df['close'].shift(-nday)-df['close'])/df['close']
    #merge vix data
    df= pd.merge(df, dfv, on='dtts',how='left')
    df= pd.merge(df, dfy, on='dtts',how='left')
    df= pd.merge(df, dfx, on='dtts',how='left')
    #print(df.tail(25))
    #df= pd.merge(df, dfe, on='dtts',how='left')
    feat= ['dtts']+ features
    ranState= random.randint(1, 80)
    df[tgtCol]= df[retFc].apply(lambda x: sig_category(x,threshold*beta,-threshold*thDiscount*beta))

    xRaw= df.loc[:,features]
    y= df.loc[:,tgtCol]
    scaler = StandardScaler()
    x = scaler.fit_transform(xRaw)
    dSize= len(df)
    if inDay=='5 day':
        print(df.tail(25))

    split= int(splitR*dSize)
    x_train, x_test = x[50:split], x[split:]
    y_train, y_test = y[50:split], y[split:]


    x_new = x[-nPeriodFC:]
    y_new = y[-nPeriodFC:]

    rf_clf = RandomForestClassifier(n_estimators=100, random_state= ranState)
    model = rf_clf.fit(x_train, y_train)
    #report = classification_report(y_test, model.predict(x_test),output_dict=True)
    report = classification_report(y_new, model.predict(x_new),output_dict=True)
    dicPrecision=get_all_inner_values(report,'precision')
    dicP= {int(key): value for key, value in dicPrecision.items() if len(key)<=2}
    dicRecall= get_all_inner_values(report,'recall')
    dicRc= {int(key): value for key, value in dicRecall.items() if len(key)<=2}

    #accuracy= accuracy_score(y_test, model.predict(x_test))
    #testResult=model.predict(x_test)
    accuracy= accuracy_score(y_new, model.predict(x_new))    
    testResult = model.predict(x_new)   

    modelVer= 0.5
    #ver 0.5 category changed from 3 to 2 
    #dfOut=df.loc[split:,['ticker','dtts','close',retFc]]
    dfOut=df.loc[df.index[-nPeriodFC:],['ticker','dtts','close',retFc]]
    dfOut= dfOut.rename(columns={retFc:'fc_ret'})
    dfOut['fc_type']= inDay
    dfOut['prediction']= testResult
    dfOut.insert(0,'run_date',runDate)
    dfOut['model']='RandomForest'
    dfOut['nday']= nday
    dfOut['accuracy']=accuracy
    dfOut['threshold']=threshold
    dfOut['discount']=thDiscount
    dfOut['radom_state']= ranState
    dfOut['split_ratio']=splitR
    #dfOut['feature']=','.join(features)
    #dfOut['target']=tgtCol
    dfOut['precision']= dfOut['prediction'].map(dicP)
    dfOut['recall']= dfOut['prediction'].map(dicRc)
    dfOut['num_feature']=len(features)
    dfOut['model_ver'] = modelVer
  
    """
    path=r"C:\Data\IB"
    fileOut="equity_predict_ib"+ticker+".csv"
    file_path=os.path.join(path,fileOut)
    dfOut.to_csv(file_path, index=False)
    """
    print(dfOut.tail(25))

    #Load model data to database
    db_flag= 1
    if db_flag:
        db.execute_sql(sql_truncate)
        db.df_table_copy(target_tbl,dfOut)
        db.execute_sql (update_model_sql) 

db.close()
#print("The new features are: ")
#print(x_new)
featStr=",".join(feat)
print(featStr)


