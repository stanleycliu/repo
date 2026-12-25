import configparser
import database.pg_database as pg
import pandas as pd
import numpy as np
import json
from datetime import datetime

config = configparser.ConfigParser()
config.read('eq_model.ini')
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

def add_n_trading_days(start_date, n_days,holidays):
    # Define holidays (e.g., New Year's)
    #holidays = ['2025-01-01']    
    # Use numpy to calculate the offset
    new_date = np.busday_offset(np.datetime64(start_date, 'D'), n_days, roll='following', holidays=holidays.astype('datetime64[D]'))
    return new_date
if __name__ == "__main__":
    import os
    db= pg.PostgresDatabase()

    ticker = 'SPY'
    qry_ohlcv = get_sql_query('qry_ohlcv', ticker=ticker)
    sql_seas= get_sql_query('qry_seas', seas_fact=0.2,idxTicker=ticker)
    splitR= config['PARAMETERS']['split_ratio']
    feat= config['PARAMETERS']['ta_feature']

    feat_ls= json.loads(feat.replace("'",'"'))
    #start_dt= config['PARAMETERS']['start_date']
    start_dt= pd.to_datetime('2026-04-30').date()

    sql_yhoo_vix= get_sql_query('sql_yahoo_vix',start_date=start_dt)
    #df_spy= db.get_data_as_dataframe(qry_ohlcv)   
    model_days= [str(i)+' day' for i in range(1,11,1)]
    df= db.get_data_as_dataframe(sql_yhoo_vix)  
     
    #holidays = config['HOLIDAY']['holiday_list']    
    raw_holidays = config['HOLIDAY']['holiday_list']
    # Removes brackets, single quotes, and whitespaces, then splits by comma
    clean_list = [d.strip("'\n ") for d in raw_holidays.strip("[]\n ").split(",")]
    formatted_dates = []
    for date_str in clean_list:
        if not date_str:  # Skips any empty strings caused by trailing commas
            continue
        dt = datetime.strptime(date_str, '%m/%d/%Y')
        formatted_dates.append(dt.strftime('%Y-%m-%d'))
    # 5. Convert to a NumPy datetime64 array
    holidays_arr = np.array(formatted_dates, dtype='datetime64[D]')
    #bus_dt=add_n_trading_days('2026-05-19', 10,holidays=holidays_arr)
    clean_holidays = holidays_arr.astype('datetime64[D]')
    df['bus_dt']= df['date'].apply(lambda x: add_n_trading_days(str(x).strip(), 10, holidays= clean_holidays))
    col_vix= ['ticker','date','bus_dt','open', 'high', 'low', 'close']   
    #df.drop(columns=['date'], inplace=True)
    print(df)
    pv_df = df.pivot(index=['ticker','entity_id','data_source_id','date','bus_dt'], columns='attribute_nm', values='ts_value_float')
    pv_df= pv_df.reset_index(inplace=False)
    pv_df= pv_df[col_vix]
    print(pv_df)
    #print(pv_df)
    #print(pv_df.columns)  
  
    path = config['FILE_PATHS']['ib_csv_dir']
    #df = db.get_data_as_dataframe(qry_ohlcv)
    #print(df)

    fileOut="equity_ini_ib_"+ticker+".csv"
    file_path=os.path.join(path,fileOut)  
    df.to_csv(file_path, index=False)