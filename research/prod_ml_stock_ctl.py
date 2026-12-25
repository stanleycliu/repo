import database.pg_database as pg
from ta.utils import dropna
from ta.momentum import RSIIndicator, StochasticOscillator,StochRSIIndicator
from ta.trend import MACD,EMAIndicator,ADXIndicator
from ta.volatility import BollingerBands,AverageTrueRange
from ta.volume import MFIIndicator
import numpy as np
from sklearn.preprocessing import StandardScaler
import pandas as pd
import datetime
import json 
import os
import random
import re
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import classification_report,accuracy_score
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
import configparser

config = configparser.ConfigParser()
config.read('eq_model.ini')

def remove_special_characters(input_string):
    # Remove special characters using regex
    cleaned_string = re.sub(r'[^a-zA-Z0-9]', '', input_string)
    return cleaned_string

def calc_n_business_days(start_date, n, holiday_list):
    start_dte= pd.to_datetime(start_date)
    custom_bd=pd.tsoffsets.CustomBusinessDay(n=n,holidays= holiday_list, weekmask='Mon Tue Wed Thu Fri')
    new_date= start_dte + custom_bd
    return new_date                         

def add_n_trading_days(start_date, n_days,holidays):
    # Define holidays (e.g., New Year's)
    #holidays = ['2025-01-01']    
    # Use numpy to calculate the offset
    new_date = np.busday_offset(np.datetime64(start_date, 'D'), n_days, roll='following', holidays=holidays.astype('datetime64[D]'))
    return new_date
#get treasury yield and dollar index
def get_df_by_ticker(ticker,dateFrom, db, type='pct',nday=1):
    qry_tsy=f"""
            select tsf.ts_dt as dtts, tsf.ts_value_float 
            from dbo.time_series_float tsf 
            join dbo.entity e on tsf.entity_id = e.entity_id 
            where e.ticker in ('{ticker}')
            and attribute_id =1 and data_source_id in (1,7)
            and ts_dt>= '{dateFrom}'
            order by ts_dt
            """
    dfy= db.get_data_as_dataframe(qry_tsy)
    fld= remove_special_characters(ticker)
    if type=='pct':
        dfy[fld]= (dfy['ts_value_float']-dfy['ts_value_float'].shift(nday))/dfy['ts_value_float'].shift(nday)
    else: 
        dfy[fld]= dfy['ts_value_float']-dfy['ts_value_float'].shift(nday)
    return dfy.loc[:,['dtts',fld]]

def calculate_atr(df, period):
        """Calculate Average True Range"""
        high = df['high']
        low = df['low']
        close = df['close']

        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        return atr
qry_vix=f"""
        select entity_id, dtts, open, high, low, close  
        from dbo.ohlcv where entity_id =610 and  dtts >'20200101' and data_source_id =6
        order by dtts;
    """
query_fed= f"""select release_date as dtts, case when actual<= forecast then 1 else 0 end as fed 
    from raw.fomc_rate order by release_date;
    """
    #To exclude rows from training set
query_train_x=f"""
        select start_date, end_date, category, sub_category from dbo.train_control where category='War'     
    """
target_tbl= "raw.model_number_predict"
sql_truncate=f"truncate table {target_tbl} "
update_model_sql=f"""
        merge into lab.model_number_predict t
        using ( select run_date, ticker,dtts,fc_dt,  close, fc_ret, fc_type, predict,
        nday,accuracy,rmse, mae,r2,rand_state, model_ver, current_timestamp::timestamp as last_update_dt,vol
        from  raw.model_number_predict  ) s 
        on t.ticker= s.ticker and t.dtts=s.dtts and t.rand_state= s.rand_state and t.fc_type=s.fc_type 
        and t.run_date=s.run_date  and t.model_ver=s.model_ver
        when MATCHED  then 
            update set predict=s.predict , fc_ret=s.fc_ret, vol = s.vol
        when NOT MATCHED  then 
            insert (run_date, ticker,dtts,  fc_dt, close, fc_ret, fc_type, predict,
        nday,accuracy,rmse, mae,r2, rand_state, model_ver, last_update_dt,vol) 
            values(s.run_date, s.ticker,s.dtts, s.fc_dt, s.close, s.fc_ret, s.fc_type, s.predict,
                s.nday,s.accuracy,s.rmse,s.mae,s.r2,s.rand_state, s.model_ver,s.last_update_dt,s.vol)
    """

db_flag= 0
modelVer= 4.0
idxDic= {'SPY':'^GSPC','SOXX':'^SOX','QQQ':'^NDX','IWM':'^RUT'}
dateFrom='2020-01-01'
runDate = datetime.datetime.today().strftime("%Y-%m-%d")
rng= range(-8,9,2)
db= pg.PostgresDatabase()
featSelect=['rsi14','macd','macd_signal','macd_diff','px_ema20_pct','ema20_ema50_pct',
        'adx_pos','adx_neg','atr','mfi',
        'stoch_k','stoch_d',
        'bol_hband_ind','bol_lband_ind','vix_chg','vx_rng_1','ir_tn']
#remove 'seas',rsi14_cat,rsi14,rsi14_vol,stoch_diff',
#'stoch_k','stoch_d','adx','bol_hband','bol_mband', 'bol_lband','rng_std_14','px_ema50_pct','vix_chg','stoch_rsi','seas',
inDayList=['1 day','2 day','3 day','4 day','5 day','6 day','7 day','8 day','9 day','10 day']
MAX_DAY= 22
#ticker_list=['SPY']
ticker_list=['SPY','QQQ','SOXX','IWM']
#ticker_list=['SPY']
for ticker in ticker_list:
    
    idxTicker= idxDic[ticker]
    qry_ohlcv=f"""
        select ticker, dtts , open, high, low, close, volume
        from dbo.v_equity_price_adj where ticker='{ticker}' 
        order by 2
    """

    seas_fact= 0.2
    seas_qry=f"""
    select e.ticker,month, avg(ret) as ret, count(*) nyr
    from (
        select  b.entity_id,
        b.yearmonth, 
        month,b.ts_dt, b.close, lag (close,1) over(partition by entity_id order by ts_dt) as preClose,
        {seas_fact}*(b.close- lag (close,1) over(partition by entity_id order by ts_dt))/lag ( close,1) over(partition by entity_id order by ts_dt) as ret
            from (
                    select * from (
                        select entity_id,
                        date_part('year', ts_dt) *10000+date_part('month', ts_dt) *100+1 as yearMonth,
                        date_part('month', ts_dt) as month,
                        row_number () over (partition by entity_id,date_part('year', ts_dt) *100+date_part('month', ts_dt) order by
                        ts_dt desc ) as rnk,
                        ts_dt ,ts_value_float as close
                        from dbo.time_series_float tsf  
                        where tsf.entity_id in (37,40,97,619) and attribute_id =1
                        and ts_dt> '2000-01-01'
                    ) a 
                    where a.rnk=1 
                ) b 
        ) c join dbo.entity e on e.entity_id =c.entity_id
    where e.ticker in ('{idxTicker}')    
    group by c.entity_id,month,e.ticker
    order by e.ticker, 2
    """
    betaDic={'SPY':1,'QQQ':1.16,'IWM':1.3,'SOXX':2.5}

    beta= betaDic[ticker]
    dfse = db.get_data_as_dataframe(seas_qry)

    seas = dfse.loc[:,['month','ret']].set_index('month')['ret'].to_dict()
    df_model= pd.DataFrame()

    splitR= 0.99
    features= featSelect.copy()  

    df_r = db.get_data_as_dataframe(qry_ohlcv)
    df_v = db.get_data_as_dataframe(qry_vix)
    df_f = db.get_data_as_dataframe(query_fed)
    df_trainx= db.get_data_as_dataframe(query_train_x)


    indicator_rsi = RSIIndicator(close=df_r["close"], window=14)
    df_r['rsi14']= indicator_rsi.rsi()
    #df_r['rsi14_cat']= df_r['rsi14'].apply(categorize_rsi)
    df_r['rsi14_vol']= df_r['rsi14']*df_r['volume']/1000000
    indicator_macd = MACD(close=df_r["close"], window_fast =12,window_slow=26,window_sign =9 )
    df_r['macd']= indicator_macd.macd()
    df_r['macd_signal']= indicator_macd.macd_signal()
    df_r['macd_diff']= indicator_macd.macd_diff()
    indicator_ema20 = EMAIndicator(close=df_r["close"], window= 20)
    df_r['ema20']= indicator_ema20.ema_indicator()
    indicator_ema50 = EMAIndicator(close=df_r["close"], window= 50)
    df_r['ema50']= indicator_ema50.ema_indicator()
    df_r['px_ema20_pct']= (df_r['close']-df_r['ema20'])/df_r['ema20']
    df_r['px_ema50_pct']= (df_r['close']-df_r['ema50'])/df_r['ema50']
    df_r['ema20_ema50_pct']= (df_r['ema20']-df_r['ema50'])/df_r['ema50']

    df_r['atr']=calculate_atr(df_r,14)/df_r['close']

    indicator_stoch_rsi = StochRSIIndicator(close=df_r["close"], window=14)
    df_r['stoch_rsi']= indicator_stoch_rsi.stochrsi()
    df_r['stoch_rsi_d']= indicator_stoch_rsi.stochrsi_d()   
    df_r['stoch_rsi_k']= indicator_stoch_rsi.stochrsi_k()  
    #-------------------------------------------------------------#
    #Return calculation
    df_r['close_1']=df_r['close'].shift(1)
    df_r['rng_1']= np.sign(df_r['close']-df_r['close_1'])*(df_r['high']-df_r['low'])/df_r['close']
    df_r['rng_std_14']= df_r['rng_1'].rolling(14).std()*np.sqrt(252)

    #ADX line
    #Below 20: Considered a weak or range-bound market , between 20 and 25: Potential trend developing 
    #Above 25: Strong trend present 
    indicator_adx = ADXIndicator(high=df_r["high"], low=df_r["low"], close=df_r["close"], window=14)
    df_r['adx']= indicator_adx.adx()
    df_r['adx_pos']= indicator_adx.adx_pos()
    df_r['adx_neg']= indicator_adx.adx_neg()
    #Stochastics oscillator
    #%K: tracks the current price position, %D: smooths out the data to filter market noise
    #Readings above 80 indicate overbought conditions, below 20 suggest oversold conditions.
    #Use %K and %D crossovers to generate buy and sell signals, with bullish crossovers indicating potential buys and bearish crossovers indicating potential sells.
    #Divergence between price action and the stochastic oscillator can signal potential trend reversals.
    stoch_indicator= StochasticOscillator(df_r.close,df_r.high,df_r.low,window =14,smooth_window=3 )
    df_r['stoch_k']= stoch_indicator.stoch()
    df_r['stoch_d']= stoch_indicator.stoch_signal()
    #df_r['stoch_diff']= df_r['stoch_k']-df_r['stoch_d']
    #Average True Range (ATR )
    atr_indicator = AverageTrueRange(high=df_r["high"], low=df_r["low"], close=df_r["close"], window=14)
    df_r['atr']= atr_indicator.average_true_range()/df_r['close_1']
    df_r['mfi'] = MFIIndicator(df_r['high'], df_r['low'], df_r['close'], df_r['volume']).money_flow_index()

    #Bollinger Bands
    #Bollinger Bands to assess market volatility and identify potential entry and exit points,on the idea that prices tend to remain within the bands' upper and lower limits.
    #The direction of the middle band can indicate a trend's strength: when it's heading upward, it suggests an uptrend, and the converse when heading downward. 
    ##In addition, the width of the bands reflects market volatility. Narrow bands indicate less volatility, which means a significant price move could be imminent.
    #As the price touches or moves outside the upper band, it could be overbought, suggesting a potential selling or short opportunity. 
    #Similarly, if the price touches or falls outside the lower band, the asset may be oversold, indicating a possible buying opportunity. 
    boll_indicator= BollingerBands(df_r.close,window=20,window_dev=2)
    df_r['bol_hband']= (df_r.close-boll_indicator.bollinger_hband())/df_r.close
    df_r['bol_mband']= (df_r.close-boll_indicator.bollinger_mavg())/df_r.close
    df_r['bol_lband']= (df_r.close- boll_indicator.bollinger_lband())/df_r.close
    df_r['bol_hband_ind']= boll_indicator.bollinger_hband_indicator()
    df_r['bol_lband_ind']= boll_indicator.bollinger_lband_indicator()

    extend_flag= 0
    from sklearn.preprocessing import LabelEncoder
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline

    raw_holidays = config['HOLIDAY']['holiday_list']
    # Removes brackets, single quotes, and whitespaces, then splits by comma
    clean_list = [d.strip("'\n ") for d in raw_holidays.strip("[]\n ").split(",")]
    formatted_dates = []
    for date_str in clean_list:
        if not date_str:  # Skips any empty strings caused by trailing commas
            continue
        dt = datetime.datetime.strptime(date_str, '%m/%d/%Y')
        formatted_dates.append(dt.strftime('%Y-%m-%d'))
    # 5. Convert to a NumPy datetime64 array
    holidays_arr = np.array(formatted_dates, dtype='datetime64[D]')
    clean_holidays = holidays_arr.astype('datetime64[D]')

    for inDay in inDayList:
        nday= int(inDay.split()[0])
        tgtCol ='ret_f'+str(nday)
        retFc = 'ret_fc'+str(nday)
        df= df_r.copy()
        #rsi14','macd','macd_signal','macd_diff','px_ema20_pct','ema20_ema50_pct'
        feat_diff = ['adx_pos','adx_neg']
        df[feat_diff]=df[feat_diff].shift(nday)
        #df['fc_dt']=df['dtts']+ pd.tseries.offsets.BusinessDay(nday)
        df['fc_dt']= df['dtts'].apply(lambda x: add_n_trading_days(str(x).strip(), nday, holidays= clean_holidays))
        
        df['seas'] = df['fc_dt'].apply(lambda x: seas.get(x.month))
        dfv= df_v.copy() 
        dfv['vx_rng_1']= np.sign(dfv['close']-dfv['close'].shift(nday))*(dfv['high']-dfv['low'])/dfv['close'].shift(nday) #* np.sqrt(252)
        dfv.rename(columns={'close':'vix'},inplace=True)
        dfv=dfv.loc[:,['dtts','vix','vx_rng_1']]
        dfv['vix_chg']= dfv['vix'].pct_change(periods= nday)
        dfv.vix=dfv.vix/100    
        dfv['std_rng_vol_10']= dfv['vx_rng_1'].rolling(10).std()*np.sqrt(252/nday)
        #Get Treasury yield,FX,European market, HY OAS
        dfy= get_df_by_ticker(r'^TNX', dateFrom,  db, 'diff', nday)
        dfx= get_df_by_ticker(r'DX-Y.NYB', dateFrom, db,'pct', nday)
        #dfe= get_df_by_ticker(r'^STOXX50E', dateFrom,  db, 'pct', nday)
        dfh= get_df_by_ticker(r'BAMLH0A0HYM2', dateFrom,  db, 'diff', nday)
        dfi= get_df_by_ticker(r'^IRX', dateFrom,  db, 'diff', nday)
        #^IRX as interactive feature with Fed fund rate decision
        #dyFld = [remove_special_characters(i) for i in [r'^TNX', r'DX-Y.NYB', r'^STOXX50E', r'BAMLH0A0HYM2',r'fed',r'^IRX']]
        dyFld = [remove_special_characters(i) for i in [r'^TNX', r'DX-Y.NYB',  r'BAMLH0A0HYM2',r'fed',r'^IRX']]
        ##for categorycal feature
        """
        categorical_features=['fed']
        preprocessor = ColumnTransformer(
            transformers=[
                ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features)
            ],
            remainder='passthrough' # Keep other columns (numerical) as they are
        )
        
        pipeline = Pipeline([
        ('preprocess', preprocessor),
        ('model', RandomForestRegressor(n_estimators=100, random_state=42))
        ])
        """
        if not extend_flag:
            features.extend(dyFld)
            extend_flag = 1
        ##Forecasting
        retFc='ret_fc'
        df[retFc]= (df['close'].shift(-nday)-df['close'])/df['close']    
        #merge vix data
        df= pd.merge(df, dfv, on='dtts',how='left')
        df= pd.merge(df, dfy, on='dtts',how='left')
        df= pd.merge(df, dfx, on='dtts',how='left')
        #df= pd.merge(df, dfe, on='dtts',how='left')
        df= pd.merge(df, dfh, on='dtts',how='left')
        df= pd.merge(df, df_f, on='dtts',how='left')  
        df= pd.merge(df, dfi, on='dtts',how='left')     
        df['fed']= df['fed'].fillna(0)
        #print(df)
        df['ir_tn']= df['IRX']- df['TNX'].shift(nday)
        df['IRX']=(df['IRX']/100-df['fed']).shift(nday)    
        
        df['dtts'] = pd.to_datetime(df['dtts'])
        """
        start = df_trainx['start_date'].iloc[0]
        end = df_trainx['end_date'].iloc[0]
        # Keep rows OUTSIDE the range
        df = df[(df['dtts'] < start) | (df['dtts'] > end)] # Exclude rows that fall within the training control date range
        #df = df[~df['dtts'].between(start, end)]
        """
        df_trainx['start_date'] = pd.to_datetime(df_trainx['start_date'])
        df_trainx['end_date'] = pd.to_datetime(df_trainx['end_date'])
        # 2. Initialize a mask of all 'False'
        mask = pd.Series(False, index=df.index)
        # 3. Loop through ranges and flip to 'True' if dtts is in range
        for _, row in df_trainx.iterrows():
            #In-place OR operator 
            mask |= df['dtts'].between(row['start_date'], row['end_date'])

        # 4. Filter for rows where mask is NOT True (using ~)
        df = df[~mask]


        feat= ['dtts']+ features
        ranState= random.randint(1, 80)
        df_na=df.copy().dropna()
        df[tgtCol]= df[retFc]
        df_na[tgtCol]= df_na[retFc]

        xRaw= df.loc[:,features]    
        y= df.loc[:,tgtCol]    
        y2= df_na.loc[:,tgtCol]
        scaler = StandardScaler()
        x = scaler.fit_transform(xRaw)
        x2= scaler.fit_transform(df_na.loc[:,features])
    
        dSize= len(df)
        #idxStart= 50+MAX_DAY-10
        idxStart= 50
        testSize= 50
        split= int(splitR*dSize)
        train_test_flag= 0
        if train_test_flag:
            x_train, x_test_tm, y_train, y_test_tm = train_test_split(x2, y2, test_size=1-splitR, random_state=ranState)           
        ###test using most recent peiod data as test set
        else:
            x_train = x[idxStart:split]
            y_train = y[idxStart:split]    
            x_train = x_train[~np.isnan(x[idxStart:split]).any(axis=1)]
            y_train = y_train[~np.isnan(x[idxStart:split]).any(axis=1)]       
        
        x_test, y_test=  x[-testSize:], y[-testSize:]
        testLen= len(x_test)
        
        rf_clf = RandomForestRegressor(n_estimators=100, random_state= ranState)
        model = rf_clf.fit(x_train, y_train)
        coef_flag= 0
        if inDay=='5 day':
            model_out= model
            if coef_flag:
                lin_mod = LinearRegression()
                lin_mod.fit(x_train, y_train)
                coefficients = pd.Series(lin_mod.coef_, index=xRaw.columns)
                print("Linear Regression Coefficients for Features:")
                print(coefficients)

        #ipeline.fit(x_train, y_train)
        from sklearn.utils import resample
        def bootstrap_predictions(model, X_test, n_bootstrap=100):
            preds = []
            for _ in range(n_bootstrap):
                X_resampled = resample(X_test, random_state=_)
                preds.append(model.predict(X_resampled))
            return np.array(preds)
        bootstrap_preds = bootstrap_predictions(rf_clf, x_test)
        #bootstrap_preds = bootstrap_predictions(pipeline, x_test)
        std_pred = bootstrap_preds.std(axis=0)
        #pred_mean = pipeline.predict(x_test)
        pred_mean = model.predict(x_test)
        nstd=1.0
        pred_lbound = pred_mean - nstd * std_pred
        pred_hbound = pred_mean + nstd * std_pred

        #model = rf_clf.fit(x_train, y_train)
        #testResult=model.predict(x_test)
        #to caclulate goodness of fit, keep last 70 days as test set    
        mse= mean_squared_error(y_test[:testSize-nday], pred_mean[:testSize-nday])
        rmse = mse**0.5
        mae = mean_absolute_error(y_test[:testSize-nday], pred_mean[:testSize-nday])
        r2 = r2_score(y_test[:testSize -nday], pred_mean[:testSize-nday])
        if r2<=0.1:
            print('*'*180)
            print (f"************Ignore the model predictions, model performance is poor for {ticker}: R² = {r2} *******************")
        #mape = np.mean(np.abs((y_test[:testSize-nday] - pred_mean[:testSize-nday]) / np.abs(y_test[: testSize-nday])))
        mape = mean_absolute_error(y_test[:testSize -nday], pred_mean[:testSize-nday])
        accuracy= round(100*(1 - mape), 2)
        #accuracy = model.score(x_test[:testSize-nday], y_test[:testSize-nday])
        #print((mse, rmse,mse, r2, mape, accuracy))
        #dfOut= dfOut.rename(columns={'fc_dt':'end_date'})
        dfOut=df.loc[ df.index[-testSize:],['ticker','dtts','fc_dt','close',retFc]]
        dfOut= dfOut.rename(columns={retFc:'fc_ret'})
        dfOut['fc_type']= inDay   
        dfOut['predict']= pred_mean
        dfOut.insert(0,'run_date',runDate)
        dfOut['nday']= nday
        dfOut['accuracy']=accuracy
        dfOut['rmse']= rmse
        dfOut['mae']= mae
        dfOut['r2']= r2
        dfOut['rand_state']= ranState
        dfOut['model_ver'] = modelVer
        dfOut['vol']= std_pred* np.sqrt(252)
        df2= dfOut.copy()
        df2['pred_lb']= pred_lbound
        df2['pred_ub']= pred_hbound  
        print(df2.tail(20))
        df_model= pd.concat([df_model,dfOut], ignore_index = True, sort=False)
    
        #Load model data to database    
        if db_flag:
            db.execute_sql(sql_truncate)
            db.df_table_copy(target_tbl,dfOut)
            db.execute_sql (update_model_sql) 

    import json
    #print(features)
    model_group='RandomForest'
    mod_dic={}
    mod_dic['model']= model_group
    mod_dic['model_ver']= modelVer
    #mod_dic['beta']= beta
    mod_dic['split_ratio']= splitR
    mod_dic['features']= features
    mod_json= json.dumps(mod_dic)
    #print(mod_json)
    model_sql=f"""
    insert into lab.model_version (model_type,model_group,model_ver,model_detail,last_update_dt)
    select 'equity', '{model_group}', {modelVer}, '{mod_json}', current_timestamp::timestamp
    where not exists ( select 1 from lab.model_version 
        where model_type='equity' and model_group='{model_group}' and model_ver={modelVer}  and model_detail = '{mod_json}')
    """
    db_flag=1
    if db_flag:
        db.execute_sql(model_sql)


    path=r"C:\Data\IB"
    fileOut="equity_reg_predict_ib_train_ctr"+ticker+".csv"
    fileTA="equity_ta_"+ticker+".csv"
    file_path=os.path.join(path,fileOut)

    dfOut.to_csv(file_path, index=False)
    df.tail(100).to_csv(os.path.join(path,fileTA), index=False)

    importances = model_out.feature_importances_
    feature_importance_df = pd.DataFrame({'feature': features, 'importance': importances})
    feature_importance_df = feature_importance_df.sort_values(by='importance', ascending=False)
    #print(feature_importance_df)

    plot_flag= 0
    if plot_flag:    
        import matplotlib.pyplot as plt
        import seaborn as sns

        plt.figure(figsize=(10, 6))
        sns.barplot(x='importance', y='feature', data=feature_importance_df)
        plt.title('Feature Importances from RandomForestRegressor')
        plt.xlabel('Importance (Mean Decrease in Impurity)')
        plt.ylabel('Feature')
        plt.tight_layout()
        plt.show()

db.close()
