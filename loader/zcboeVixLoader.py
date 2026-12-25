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


df= pd.read_csv(url)
ticker= 'VIX'
target_tbl= 'raw.ohlc'
db= pg.PostgresDatabase()

fld=['DATE',  'OPEN',  'HIGH',   'LOW', 'CLOSE']
fld_map={x: x.lower() for x in fld}
df.rename(columns=fld_map, inplace=True) 

manual_flag= 0
if manual_flag:
        dic_new={ 'date': ['2026-01-29'], 
            'open': [16.06],
            'high': [19.74],
            'low': [16.02],
            'close': [16.88]}
        df_raw= pd.DataFrame.from_dict(dic_new)
        print(df_raw)
        df= df_raw
   
        
df.insert(loc=0,column ='ticker',value=ticker)
df.insert(loc=6,column ='data_source_id',value=6)
nPeriod = 14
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