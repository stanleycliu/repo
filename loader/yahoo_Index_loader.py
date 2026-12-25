# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 22:39:24 2024

@author: chliu
"""
#sys.path.insert(0,r"C:\GitHub\repo\database")
import yfinance as yf
import datetime
import sys 
import database.pg_database as pg
import pandas as pd
import os 
import json

data_path=r"C:\Data\yahoo"
file_name=r'yahoo_index_tmp.csv'

map_attribute={'Close':1,
               'Volume':2,
               'Dividends':3,
               'Stock Splits':4}

with open ("config_yahoo.json",'r') as cfy:
    cf= json.load(cfy)
    
sql ='''
    select ticker,class, subclass from dbo.entity where bench=1 and enabled='Y' and class='ETF' 
    and subclass in ('Broadbased','Fixed income')
'''

col_ovrd={'Stock Splits':'Split',
          'Dividends':'Dividend',
         'Capital Gains':'Capital_Gains'    
        }
#asset in ('equity','index','rate')
asset="index"
def get_config(cf, asset_type):  
    tbl= cf.get(asset_type).get('table')
    cols= cf.get(asset_type).get('field')
    return tbl, cols 
    
target_tbl, cols = get_config(cf,asset)

db= pg.PostgresDatabase()
#df= db.get_data_as_dataframe(sql)
#print(df)
ticker_list=['^GSPC','^NDX','^DJI','^RUT','^IXIC', '^FVX','^TNX','^TYX','^IRX','DX-Y.NYB','^VIX','^STOXX50E','^N100','^SOX']
#ticker_list=['^GSPC','^NDX','^DJI','^IXIC','^TNX','^TYX','DX-Y.NYB','^VIX'] #,'^FVX','^IRX','^STOXX50E','^N100']
#ticker_list=['^RUT']
N= 21 #look back weeks 365*100
#N= 365*50
#N= 365*50
#last update Jan 24,2025
end_dt = datetime.date.today()+datetime.timedelta(1)
start_dt= end_dt+datetime.timedelta(-N)
df_raw= pd.DataFrame()

for tk in ticker_list:
    ticker_info= yf.Ticker(tk)
    df_t= ticker_info.history(start=start_dt,end=end_dt)
    df_t=df_t.reset_index()
    df_t.insert(loc=0,column ='Ticker',value=tk)
    df_raw= pd.concat([df_raw,df_t], ignore_index = True, sort=False)

#print(df_raw)
df_raw.rename(columns =col_ovrd, inplace = True)
print(df_raw)

df= df_raw[cols]
file_path=os.path.join(data_path,file_name)
df.to_csv(file_path, index=False) 

lat_str= ','.join([ "y."+x+",'"+x.lower()+"')" for x in cf['equity'].get('field')[2:]]) 
update_tsf_sql="""
        insert into dbo.time_series_float (ts_dt, entity_id,attribute_id,data_source_id,ts_value_float,pub_from_dt,pub_to_dt)
        select b.date, e.entity_id,a.attribute_id,1,b.itemval,b.date,'2099-12-31'
        from (
        select y."date",y.ticker , t.* 
        from raw.yahoo_index_data y 
        cross join lateral  
        (   values   
            (y.open,'open'),
            (y.high,'high'),
            (y.low,'low'),
            (y.close,'close'),
            (y.volume,'volume')) as t(itemval, attribute_nm) ) b
        join dbo.attribute a on b.attribute_nm=a.attribute_nm
        join dbo.entity e   on b.ticker=e.ticker
        left join dbo.time_series_float tsf on b.date=tsf.ts_dt and e.entity_id=tsf.entity_id and a.attribute_id=tsf.attribute_id
        and tsf.data_source_id=1
        where tsf.entity_id is null and tsf.attribute_id is null and tsf.ts_dt is null 
        and b.itemval<>0
        """
sql_truncate=f"truncate table {target_tbl}"
db.execute_sql(sql_truncate)
db.df_table_copy(target_tbl,df)
db.execute_sql (update_tsf_sql) 
#startDate = datetime.datetime(2019, 5, 31)
#ts=[]
#ticker_info= yf.Ticker("SPY")
#ts_tk= ticker_info.history(start=startDate,end=endDate)
