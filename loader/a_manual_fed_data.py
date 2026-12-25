from fredapi import Fred 
from datetime import date
import pandas as pd
import database.pg_database as pg

api_key="126c911f75f54e8bd95fe9fdda97ef40"
id_hy_oas='BAMLH0A0HYM2'  # ICE BofA US High Yield Index Option-Adjusted Spread
id_ig_oas='BAMLC0A0CM' # ICE BofA US Corporate Index Option-Adjusted Spread
corp_bbb_oas='BAMLC0A4CBBB' # ICE BofA US Corporate BBB Option-Adjusted Spread
tick_list=[id_hy_oas]
start_date='2000-01-01'
full_load= 0
end_date= date.today().strftime("%Y-%m-%d")
fred = Fred(api_key)

db= pg.PostgresDatabase()
target_tbl= 'raw.ticker_close'
df_t= db.execute_sql("select * from raw.ticker_close")
sql_truncate = f"truncate table {target_tbl} "


print(df_t)

db.execute_sql(sql_truncate)
manual_flag = 1
nPeriod=20 # for daily load, only load last n days data
df_raw= pd.DataFrame()
if manual_flag:
    dic_new={ 'date': ['2026-12-24'],
             'ticker': [id_hy_oas],
             'close': [3.51]
             }
    df_raw= pd.DataFrame.from_dict(dic_new)
    print(df_raw)
else: 
    for tk in tick_list:
        s= fred.get_series(tk, start_date= start_date, end_date= end_date).dropna()
        df= s.to_frame(name='close')
        df.insert(loc=0,column ='ticker',value=tk)
        df.reset_index(inplace=True)
        df.rename(columns={'index':'date'}, inplace=True)
        if tk==id_hy_oas:            
            print(df.tail(20))
        db.execute_sql(sql_truncate)
        df_raw= pd.concat([df_raw,df], ignore_index = True, sort=False)
#df.rename(columns =col_ovrd, inplace = True)
#df_new= pd.DataFrame([dic_new])
#df_raw= pd.concat([df_raw,df_new],axis= 0, ignore_index = True, sort=False)
#print(df_raw)
df_raw['date']= pd.to_datetime(df_raw['date']).dt.date
df_raw['data_source_id']=7
df_raw['last_update_dt']= pd.to_datetime('now')
sql_truncate=f" delete from {target_tbl} where data_source_id=7 "

sql_update= f"""
    merge into dbo.time_series_float t
    using ( select a.date, e.entity_id ,a."close",a.data_source_id , now()::timestamp as last_update_dt
    from  raw.ticker_close a join dbo.entity e  on a.ticker =  e.ticker and a.data_source_id=7  ) s 
    on t.entity_id= s.entity_id  and t.ts_dt=s.date and t.attribute_id=1 and t.pub_to_dt= date '2099-12-31'
    when MATCHED  then 
        update set ts_value_float=s.close 
    when NOT MATCHED  then 
        insert (ts_dt, entity_id,attribute_id, data_source_id,ts_value_float,pub_from_dt,pub_to_dt,last_update_dttm) 
        values(s.date,s.entity_id,1,s.data_source_id,s.close,s.date,date '2099-12-31',s.last_update_dt)
"""
if full_load:
    db.df_table_copy(target_tbl,df_raw)
else:    
    db.df_table_copy(target_tbl,df_raw.tail(nPeriod))
db.execute_sql(sql_update)
print("Data loaded successfully")

"""
hy_oas_s = fred.get_series(id_hy_oas, start_date='2000-01-01', end_date= end_date).dropna()
df_hy_oas= df_hy_oas=hy_oas_s.to_frame(name='ticker')

ig_oas_s = fred.get_series(id_ig_oas, start_date='2000-01-01', end_date=end_date).dropna()
df_ig_oas= ig_oas_s.to_frame(name='ig_oas')

df_fred=pd.concat([hy_oas_s, ig_oas_s], axis=1)
df_fred.columns=['hy_oas', 'ig_oas']

hy_bbb_data = fred.get_series('BAMLC0A4CBBB', start_date='2000-01-01', end_date='2025-08-28')
spread_data = fred.get_series('T10YFF', start_date='2000-01-01', end_date='2025-08-28')
"""
'''
today = date.today()
new_row = pd.DataFrame([{'date': today, 'value': 110}])
df = pd.concat([df, new_row], ignore_index=True)
'''