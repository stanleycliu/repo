# -*- coding: utf-8 -*-
"""
Created on Mon Apr 22 20:46:14 2024

@author: chliu
"""
from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.contract import Contract
from ibapi.account_summary_tags import AccountSummaryTags
import threading
import time
import pandas as pd


class IBapi(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        #self.data = []
        self.hist_data= []
       
    def historicalData(self, reqId, bar):
        print(f'Time: {bar.date} Close: {bar.close}')
        #self.hist_data.append([bar.symbol,bar.date, bar.close])  
        self.hist_data.append([reqId, bar.date, bar.close])         
        
    def account_summary(self, reqId, acct_group, acc_type):
        return self.reqAccountSummary(reqId, acct_group, acc_type)  
    
    def tickPrice(self, reqId, tickType, price, attrib):
        #ticker type: https://interactivebrokers.github.io/tws-api/tick_types.html
	    if tickType == 2: # and reqId == 1:
		    print('The current ask price is: ', price)      


if __name__ == "__main__":

    #def run_loop():
    #    app2.run()
    
    app2 = IBapi()
    app2.connect('127.0.0.1', 7496, 51)          
    #positions_list = app.account_summary(9001,"All",AccountSummaryTags.AllTags)
    #print(positions_list)
    #self.reqAccountSummary(9001, "All", AccountSummaryTags.AllTags)
    #Start the socket in a thread    
    #api_thread = threading.Thread(target=run_loop, daemon=True)
    #api_thread.start()        
    time.sleep(1) #Sleep interval to allow time for connection to server
    
    #Create contract object
    apple_contract = Contract()
    apple_contract.symbol = 'AAPL'
    apple_contract.secType = 'STK'
    apple_contract.exchange = 'SMART'
    apple_contract.currency = 'USD'
    
    #Request Market Data
    #app2.reqMktData(10, apple_contract, '', False, False, [])
    #print(app2.data)
    #app.reqHistoricalData(app.nextId(), mycontract, "20240923 16:00:00 US/Eastern", "1 W", "1 day", "TRADES", 1, 1, False, [])
    app2.reqHistoricalData(1001, apple_contract, "20250107 16:00:00 US/Eastern", '10 D', '1 day', 'TRADES', 0, 1, False, [])      
    df = pd.DataFrame(app2.hist_data, columns=['DateTime', 'Close'])
    df['DateTime'] = pd.to_datetime(df['DateTime'],unit='s') 
    print (df)
    app2.disconnect()
    
    '''
    time.sleep(10) #Sleep interval to allow time for incoming price data
    
    app.disconnect()
    '''
