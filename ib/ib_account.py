from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.common import TickerId
from ibapi.contract import Contract
from threading import Thread
import random

import pandas as pd
import time
from ibapi.ticktype import TickTypeEnum

class ib_class(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)

        self.all_positions = pd.DataFrame(columns = ['Account','Symbol', 'Quantity', 'Average_Cost', 'Sec_Type'])
        self.all_accounts = pd.DataFrame(columns = ['reqId','Account', 'Tag', 'Value' , 'Currency'])
        self.data = []
        self.hist_data= []

    def error(self, reqId:TickerId, errorCode:int, errorString:str, advancedOrderRejectJson = ""):
        if reqId > -1:
            print("Error. Id: " , reqId, " Code: " , errorCode , " Msg: " , errorString)

    def position(self, account, contract, pos, avgCost):
        index = str(account)+str(contract.symbol)
        self.all_positions.loc[index]= account, contract.symbol, pos, avgCost, contract.secType
        
    def accountSummary(self, reqId, account, tag, value, currency):
        index = str(account)
        self.all_accounts.loc[index]=reqId, account, tag, value, currency

    def historicalData(self, reqId, bar):
        print(f'Request_id: {reqId} Time: {bar.date} Close: {bar.close}')
        self.hist_data.append([reqId, bar.date, bar.close])        
                
    def tickPrice(self, reqId, tickType, price, attrib):
        #ticker type: https://interactivebrokers.github.io/tws-api/tick_types.html
        #LAST=4,BID=1,ASK=2,VOLUME=8
        #TickTypeEnum.VOLUME
	     if tickType == 2: # and reqId == 1:
		      print('The current ask price is: ', price)        

def make_contract(sybmbol, secType, exchange='SMART'):
    if secType=='STK':
        ctr = Contract()
        ctr.symbol = sybmbol
        ctr.secType = secType
        ctr.exchange = exchange
        ctr.currency = 'USD'        
    return ctr
'''
def make_request_id(req_type: str,req_symbol: list):
    if req_type=='market_spot':
        return list(range(100,100+len(req_symbol)))
    elif req_type=='mraket_history':
         return list(range(1000,1000+len(req_symbol)))
    elif req_type=='read_position':
        return [31]
    elif req_type=='read_nav':
        return [41]    
    else:
        return [random.randint(1,30)]
'''        
def connect_to_server(app):
    def run_loop():
        app.run()
    app.connect('127.0.0.1', 7496, 707)
    #Start the socket in a thread
    api_thread = Thread(target=run_loop, daemon=True)
    api_thread.start()
    time.sleep(0.5) #Sleep interval to allow time for connection to server

def get_spot_market_data(reqId,contract, secType, exchange='SMART'):
    app = ib_class()    
    connect_to_server(app)
    app.reqMktData(reqId, contract, '', False, False, [])
    spot_data= app.data
    time.sleep(0.5)
    return spot_data

def get_historical_market_data(reqId,contract, exchange='SMART'):
    app = ib_class()    
    connect_to_server(app)    
    app.reqHistoricalData(reqId, contract, '', '2 D', '1 hour', 'BID', 0, 1, False, []) 
    time.sleep(2)
    hist_data= app.hist_data
    return hist_data
    
def read_positions(): #read all accounts positions and return DataFrame with information
    app = ib_class()    
    connect_to_server(app)
    app.reqPositions() # associated callback: position
    print("Waiting for IB's API response for accounts positions requests...\n")
    time.sleep(3)
    current_positions = app.all_positions # associated callback: position
    current_positions.set_index('Account',inplace=True,drop=True) #set all_positions DataFrame index to "Account"
    
    app.disconnect()
    return(current_positions)

def read_navs(): #read all accounts NAVs    
    app = ib_class()  
    connect_to_server(app)

    app.reqAccountSummary(0,"All","NetLiquidation")  # associated callback: accountSummary / Can use "All" up to 50 accounts; after that might need to use specific group name(s) created on TWS workstation
    print("Waiting for IB's API response for NAVs requests...\n")
    time.sleep(3)
    current_nav = app.all_accounts
    
    app.disconnect()

    return(current_nav)

if __name__ == "__main__":
    #ib_app=ib_class()
    #position= read_positions()
    #print(position)
    
    ctr = make_contract ('AAPL','STK')
    req_id= 101
    print(req_id)
    hist_data=  get_historical_market_data(req_id,ctr)
    print(hist_data)
    #nav= read_navs()
    #print(nav)
    
    