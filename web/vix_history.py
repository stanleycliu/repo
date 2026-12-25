import pandas as pd
import database.pg_database as pg

url="https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
df= pd.read_csv(url)

ticker= 'VIX'
target_tbl= 'raw.ohlc'

fld=['DATE',  'OPEN',  'HIGH',   'LOW', 'CLOSE']
fld_map={x: x.lower() for x in fld}

df.rename(columns=fld_map, inplace=True) 
df.insert(loc=0,column ='ticker',value=ticker)
df.insert(loc=6,column ='data_source_id',value=6)

#sql_truncate=f"delete from table {target_tbl} where data_source_id =6"
sql_truncate=f"truncate table {target_tbl} "

db= pg.PostgresDatabase()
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

