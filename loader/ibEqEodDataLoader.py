from ibapi.client import EClient
from ibapi.wrapper import EWrapper  
import time
import threading
from ibapi.contract import *
from ibapi.ticktype import TickTypeEnum
import pandas as pd
import database.pg_database as pg
import os
import datetime
'''
class MyWrapper(EWrapper):
    # Implement event handlers here
class MyClient(EClient):
    def __init__(self, wrapper):
        EClient.__init__(self, wrapper)
app = MyWrapper()
client = MyClient(app)
# Connect to TWS or IB Gateway
client.connect("127.0.0.1", 7497, 0)
'''
class IBapi(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self) 
        self.all_positions = pd.DataFrame(columns = ['Account','Symbol', 'Quantity', 'Average_Cost', 'Sec_Type'])
        self.all_accounts = pd.DataFrame(columns = ['reqId','Account', 'Tag', 'Value' , 'Currency'])
        self.hist_data= []
        
    def nextId(self):
        self.orderId += 1        
        print("The orderId is "+ str(self.orderId))
        return self.orderId      
      
    def nextValidId(self, orderId: int): 
        #super().nextValidId(orderId)  
        self.orderId = orderId     

    def currentTime(self, time):
        print(time)         
        
    def error(self, reqId, errorCode, errorString, advancedOrderReject=""):
        print(f"reqId: {reqId}, errorCode: {errorCode}, errorString: {errorString}, orderReject: {advancedOrderReject}")
        
    def contractDetails(self, reqId, contractDetails):
        attrs = vars(contractDetails)
        print("\n".join(f"{name}: {value}" for name,value in attrs.items()))
        #print(contractDetails.contract)   

    def contractDetailsEnd(self, reqId):
        print("End of contract details")
        self.disconnect()     

    def tickPrice(self, reqId, tickType, price, attrib):
        print(f"tickPrice. reqId: {reqId}, tickType: {TickTypeEnum.to_str(tickType)}, price: {price}, attribs: {attrib}")
    
    def tickSize(self, reqId, tickType, size):
        print(f"tickSize. reqId: {reqId}, tickType: {TickTypeEnum.to_str(tickType)}, size: {size}")
        
    def historicalData(self, reqId, bar):
        self.hist_data.append([ reqId,bar.date,bar.open,bar.high,bar.low, bar.close,bar.volume]) 
        print(" historicalData inside IBapi: ")
        print(reqId, bar)
    
    def historicalDataEnd(self, reqId, start, end):
        print(f"Historical Data Ended for {reqId}. Started at {start}, ending at {end}")
        self.cancelHistoricalData(reqId)        
        
                
def Stock(symbol, exchange=None,primExch=None):
    stock= Contract()
    stock.secType='STK'
    stock.symbol=symbol 
    stock.currency='USD'
    stock.exchange="SMART"
    if exchange:
        stock.exchange=exchange
    if primExch:
        stock.primaryExchange=primExch
    return stock        

data_path=r"C:\Data\IB"
file_name=r'ib_etf_tmp.csv'

app = IBapi()
app.connect('127.0.0.1', 7499, 1)

threading.Thread(target=app.run).start()
time.sleep(1)
stockList= ['SPY','QQQ','IWM','SOXX']
#stockList= ['SOXX']
#stockList= ['SPY']
ibCol=['reqid','date', 'open','high','low','close','volume']
dbCol=['ticker','date', 'open','high','low','close','volume','data_source_id']
#hismode: Backfill to back fill long history
#live: to get live data
hisMode='Live' #Backfill #Live'
reqMap={}
locTZ=' 16:00:00 US/Eastern'
#end_datetime=datetime.datetime.today().strftime("%Y%m%d")+locTZ

endDayOffset= 0
end_datetime=(datetime.datetime.today() - datetime.timedelta(days=endDayOffset)).strftime("%Y%m%d-%H:%M:%S")
#end_datetime='20230124'+ locTZ
print(end_datetime)
#ADJUSTED_LAST is divdend adjusted close price
dataType="TRADES" #'ADJUSTED_LAST','TRADES'
lookBackPeriod= '3 W'

barSize= '1 day'
useRTH = 1
df= pd.DataFrame()
for stock in stockList:
    mycontract = Stock(stock)
    reqid= app.nextId()
    reqMap[reqid]=stock
    #df= pd.DataFrame()
    #app.reqHistoricalData(reqid, mycontract, "", "2 W", "1 day", "TRADES", 0, 1, False, [])
    if hisMode =='Backfill':
        app.reqHistoricalData(reqid, mycontract, end_datetime, "7 Y", "1 day", dataType, useRTH, 1, False, [])
    else: 
        app.reqHistoricalData(reqid, mycontract, end_datetime, lookBackPeriod,barSize, dataType, useRTH, 1, False, [])         
    time.sleep(1)

df = pd.DataFrame(app.hist_data, columns= ibCol)

df['ticker']=df['reqid'].map(reqMap)
df['data_source_id']=2
print(df)
df=df.reindex(columns= dbCol)

#write data to csv file
file_path=os.path.join(data_path,file_name)
df.to_csv(file_path, index=False)    

#load data to database
db_flag=1

if db_flag and df.shape[0]>0:
    db= pg.PostgresDatabase()
    target_tbl= 'raw.ohlcv_ib'
    sql_truncate=f" truncate table {target_tbl} "
    db.execute_sql(sql_truncate)
    time.sleep(1)

    #load data into raw table
    db.df_table_copy(target_tbl,df)

    #update final table
    update_dbo_sql=f"""
        merge into dbo.ohlcv t
        using ( select a.date, e.entity_id , a.open, a.high,a.low,a."close", a.volume,a.data_source_id , now()::timestamp as last_update_dt
        from  raw.ohlcv_ib a join dbo.entity e  on a.ticker =  e.ticker  ) s 
        on t.entity_id= s.entity_id and t.dtts=s.date and t.data_source_id=s.data_source_id
        when MATCHED  then 
            update set close=s.close , open=s.open, high=s.high, low=s.low, volume=s.volume
        when NOT MATCHED  then 
            insert (dtts, entity_id,open,high,low,close,volume, data_source_id,last_update_dt) 
            values(s.date,s.entity_id,s.open,s.high, s.low,s.close,s.volume,s.data_source_id,s.last_update_dt)
    """
    db.execute_sql(update_dbo_sql)
    print("Data loaded successfully")
    db.close()
else:
    print("No data to load")    

app.disconnect()
