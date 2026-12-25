import csv
import time
import random
import requests_cache
import yfinance as yf
import datetime
from requests import Session
from requests_cache import CacheMixin, SQLiteCache
from requests_ratelimiter import LimiterMixin, MemoryQueueBucket
from pyrate_limiter import Duration, RequestRate, Limiter
import database.pg_database as pg
import pandas as pd 


path= r"C:\Data"

class CachedLimiterSession(CacheMixin, LimiterMixin, Session):
    pass

session = CachedLimiterSession(
    limiter=Limiter(RequestRate(2, Duration.SECOND*5)),  # max 2 requests per 5 seconds
    bucket_class=MemoryQueueBucket,
    backend=SQLiteCache("yfinance.cache"),
)

EDGAR_BASE_URL = "http://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK="

def create_full_list(list_of_symbols):
    print("Retrieving stock data from Yahoo Finance...")
    # Initialize an empty list to store stock data
    stock_data = []
    asof= datetime.datetime.today().strftime('%Y-%m-%d')
    
    # Loop over each stock symbol
    for symbol in list_of_symbols:
        stock = yf.Ticker(symbol, session=session)        
        print("loading data for ",symbol)
        # Get the necessary data
        data = {
            "date": asof,
            "ticker": symbol,
            'currentPrice': stock.info.get('currentPrice'),
            'marketCap': stock.info.get('marketCap'),
            'fiftyTwoWeekLow': stock.info.get('fiftyTwoWeekLow'),
            'fiftyTwoWeekHigh': stock.info.get('fiftyTwoWeekHigh'),
            'dividendYield': stock.info.get('dividendYield'),
            'sharesOutstanding': stock.info.get('sharesOutstanding'),
            'floatShares': stock.info.get('floatShares'),
            'shortRatio': stock.info.get('shortRatio'),
            'profitMargins': stock.info.get('profitMargins'),
            'bookValue': stock.info.get('bookValue'),
            'totalCash': stock.info.get('totalCash'),
            'totalDebt': stock.info.get('totalDebt'),
            'totalRevenue': stock.info.get('totalRevenue'),
            'ebitda': stock.info.get('ebitda'),
            'freeCashflow': stock.info.get('freeCashflow'),
            'operatingCashflow': stock.info.get('operatingCashflow'),
            'operatingMargins': stock.info.get('operatingMargins'),
            'earningsGrowth': stock.info.get('earningsGrowth'),
            'priceToSalesTrailing12Months': stock.info.get('priceToSalesTrailing12Months'),
            'priceToBook': stock.info.get('priceToBook'),
            'trailingPE': stock.info.get('trailingPE')
            #'SEC Filings': f"{EDGAR_BASE_URL}{symbol}"
        }        
        # Append the stock's data to the list
        stock_data.append(data)
        # Delay
        time.sleep(1)
    writeFile=1
    if writeFile:
        with open(path+'\\yahoo\\'+'constituents-financials.csv', 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=stock_data[0].keys())
            writer.writeheader()
            writer.writerows(stock_data)
        print("Data has been written to constituents-financials.csv")

    return pd.DataFrame(stock_data)

def process(list_of_symbols):
    print("Processing...")
    # List down all the symbols from the constituents.csv file
    '''
    with open(path+'\\constituent\\'+'sp500_constituents.csv') as f:
        reader = csv.reader(f)
        read_symbols = list(reader)
    list_of_symbols = [symbol[0] for symbol in read_symbols[1:]]
    '''
    #name = [symbol[1] for symbol in read_symbols[1:]]
    #sector = [symbol[2] for symbol in read_symbols[1:]] 

    df=create_full_list(list_of_symbols)
    print("Done!")
    

if __name__ == '__main__':
    db= pg.PostgresDatabase()
    tkr_sql='''
        select distinct ticker from dbo.components
        where index_name in ('^NDX','^GSPC')
        '''
    df_tk= db.get_data_as_dataframe (tkr_sql)
    ticker_list=df_tk['ticker'].tolist()
    
    
    print(ticker_list)
    #ticker_list=['AAPL','TSLA']
    df= create_full_list(ticker_list)
    target_tbl="raw.equity_financial"
    sql_truncate=f"truncate table {target_tbl}"
    #db.execute_sql(sql_truncate)
    print("loading data to raw.equity_financial....")
    db.df_table_copy(target_tbl,df)
    
    sql="""
        insert into dbo.equity_financial 
        select s.*, current_timestamp
        from raw.equity_financial s
        left join dbo.equity_financial t on  t.ticker= s.ticker and t.date=s.date
        where t.ticker is null and t.date is null;
    """
    db.execute_sql(sql)
    #process(ticker_list)
 
    """
    microsoft = yf.Ticker('MSFT')
    dict =  microsoft.info
    df = pd.DataFrame.from_dict(dict,orient='index')
    df = df.reset_index()
    """
    print("Yahoo Finance data has been successfully retrieved and processed.")
    db.close()