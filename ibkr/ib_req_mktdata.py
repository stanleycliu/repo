# -*- coding: utf-8 -*-
"""
Created on Thu Apr 25 13:40:05 2024

@author: chliu
"""

from ibapi.client import *
from ibapi.wrapper import *
import time
import threading
from ibapi.ticktype import TickTypeEnum
from ibapi.contract import *

class TestApp(EClient, EWrapper):
    def __init__(self):
        EClient.__init__(self, self)
        
    def nextId(self):
        self.orderId += 1
        return self.orderId      
      
    def nextValidId(self, orderId: int):   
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
        
    def testContract(self, orderId: int):        
        mycontract = Contract()
        mycontract.symbol = "AAPL"
        mycontract.secType = "STK"
        mycontract.exchange = "SMART"
        mycontract.currency = "USD"
        self.reqMarketDataType(4)
        self.reqMktData(orderId, mycontract, "", 0, 0, [])
        
    def error(self, reqId, errorCode, errorString, advancedOrderRejectJson=''):
        print("Error {} {} {} {}".format(reqId,errorCode,errorString,advancedOrderRejectJson))    
        
    def tickPrice(self, reqId, tickType, price, attrib):
        print(f"tickPrice. reqId: {reqId}, tickType: {TickTypeEnum.to_str(tickType)}, price: {price}, attribs: {attrib}")
    
    def tickSize(self, reqId, tickType, size):
        print(f"tickSize. reqId: {reqId}, tickType: {TickTypeEnum.to_str(tickType)}, size: {size}")
        
    def historicalData(self, reqId, bar):
        print(reqId, bar)
    
    def historicalDataEnd(self, reqId, start, end):
        print(f"Historical Data Ended for {reqId}. Started at {start}, ending at {end}")
        self.cancelHistoricalData(reqId)        

def Stock(symbol, exchange=None,primExch=None):
    stock= Contract()
    stock.symbol=symbol 
    stock.currency='USD'
    stock.exchange="SMART"
    if exchange:
        stock.exchange=exchange
    if primExch:
        stock.primaryExchange=primExch
    return stock

        
        
if __name__ == '__main__':        
    app = TestApp()
    app.connect("127.0.0.1", 7496, 1)
    threading.Thread(target=app.run).start()
    #time.sleep(1)
    mycontract = Contract()
    # Stock
    mycontract.symbol = "AAPL"
    mycontract.secType = "STK"
    mycontract.currency = "USD"
    mycontract.exchange = "SMART"
    mycontract.primaryExchange = "NASDAQ"
    app.reqMarketDataType(3)
    app.reqMktData(app.nextId(), mycontract, "232", False, False, [])
    
    app.reqHistoricalData(app.nextId(), mycontract, "20240923 16:00:00 US/Eastern", "1 D", "1 day", "TRADES", 1, 1, False, [])
    # Future
    # mycontract.symbol = "ES"
    # mycontract.secType = "FUT"
    # mycontract.currency = "USD"
    # mycontract.exchange = "CME"
    # mycontract.lastTradeDateOrContractMonth = 202412
    # Option
    """     
    mycontract.symbol = "SSO"
    mycontract.secType = "OPT"
    mycontract.currency = "USD"
    mycontract.exchange = "SMART"
    mycontract.lastTradeDateOrContractMonth = 20241018
    mycontract.right = "P" 

    #mycontract.tradingClass = "SPXW"
    #mycontract.strike = 88
    #app.reqContractDetails(app.nextId(), mycontract)

    for i in range(0,5):
        print(app.nextId())
        app.reqCurrentTime()
    """
        
