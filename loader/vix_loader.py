import pandas as pd
import database.pg_database as pg
import configparser
from datetime import datetime, date,timedelta
import pandas_market_calendars as mcal

def get_sql_query(query_name, **kwargs):
    """
    Retrieves an SQL query from the config file and formats it using f-string parameters.
    """
    if 'SQL_QUERIES' not in config:
        #print ("Section 'SQL_QUERIES' not found in config.ini")
        raise ValueError("Section 'SQL_QUERIES' not found in config.ini")

    if query_name not in config['SQL_QUERIES']:
        raise ValueError(f"Query '{query_name}' not found in 'SQL_QUERIES' section.")
    sql_template = config['SQL_QUERIES'][query_name]
    
    # Use f-string formatting with the provided keyword arguments
    formatted_sql = sql_template.format(**kwargs)
    return formatted_sql

url="https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"

config = configparser.ConfigParser()
config.read(r'..\research\eq_model.ini')

df_cboe= pd.read_csv(url)
ticker= 'VIX'
target_tbl= 'raw.ohlc'
nPeriod = 14
db= pg.PostgresDatabase()

nyse = mcal.get_calendar('NYSE')
start_dt= datetime.strftime(date.today()+ timedelta(-10),'%Y-%m-%d')
schedule = nyse.schedule(start_date=start_dt, end_date= date.today()+ timedelta(0))
business_days = schedule.index.date
#max_vix_dt= datetime.strptime(max(df_cboe['DATE']), '%m/%d/%Y')
max_vix_dt= max(pd.to_datetime(df_cboe['DATE'],format='%m/%d/%Y'))
max_bd=max([ d for d in business_days if d<=date.today()])

fld=['DATE',  'OPEN',  'HIGH',   'LOW', 'CLOSE']
fld_map={x: x.lower() for x in fld}
df_cboe.rename(columns=fld_map, inplace=True) 
df_cboe= df_cboe.iloc[-nPeriod:]
print("the most recent business day is ", max_bd   )
print('the most recent vix date is ', max_vix_dt.date()   )
manual_flag= 0
if max_vix_dt.date()< max_bd and not manual_flag:
    sql_yhoo_vix= get_sql_query('sql_yahoo_vix',start_date=max_vix_dt.strftime('%Y-%m-%d')) 
    model_days= [str(i)+' day' for i in range(1,11,1)]
    df_yh= db.get_data_as_dataframe(sql_yhoo_vix)    
    pv_df = df_yh.pivot(index=['ticker','entity_id','data_source_id','date'], columns='attribute_nm', values='ts_value_float')
    col_vix= ['date','open', 'high', 'low', 'close'] 
    col_map={i: i.upper() for i in col_vix}   
    pv_df= pv_df.reset_index(inplace=False)
    pv_df= pv_df[col_vix]
    pv_df.rename(columns=col_map)
    df= pd.concat([df_cboe,pv_df], ignore_index = True, sort=False)
    if manual_flag:
        dic_new={ 'date': ['2026-01-29'], 
            'open': [16.06],
            'high': [19.74],
            'low': [16.02],
            'close': [16.88]}
        df_raw= pd.DataFrame.from_dict(dic_new)
        print(df_raw)
        df= df_raw
else:
    df= df_cboe        

df['date']= pd.to_datetime(df['date']).dt.date
print(df[:20])

#df= pd.concat([df_yh,df_cboe], ignore_index = True, sort=False)

df.insert(loc=0,column ='ticker',value=ticker)
df.insert(loc=6,column ='data_source_id',value=6)
df= df.iloc[-nPeriod:]

#sql_truncate=f"delete from table {target_tbl} where data_source_id =6"
sql_truncate=f"truncate table {target_tbl} "


db.execute_sql(sql_truncate)
#load data into raw table
db.df_table_copy(target_tbl,df)
print (df)
#update final table
update_dbo_sql=f"""
    merge into dbo.ohlcv t
    using ( select a.date, e.entity_id , a.open, a.high,a.low,a."close",cast(null as float) as volume,a.data_source_id , now()::timestamp as last_update_dt
    from  raw.ohlc a join dbo.entity e  on a.ticker =  e.ticker and a.data_source_id=6  ) s 
    on t.entity_id= s.entity_id and t.dtts=s.date 
    when MATCHED  then 
        update set close=s.close , open=s.open, high=s.high, low=s.low
    when NOT MATCHED  then 
        insert (dtts, entity_id,open,high,low,close,volume, data_source_id,last_update_dt) 
        values(s.date,s.entity_id,s.open,s.high, s.low,s.close,s.volume,s.data_source_id,s.last_update_dt)
"""
db.execute_sql(update_dbo_sql)
print("Data loaded successfully")
db.close()

