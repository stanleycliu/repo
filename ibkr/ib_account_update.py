#from ibapi.client import EClient
#from ibapi.wrapper import EWrapper
from ibapi.client import *
from ibapi.wrapper import *
from ibapi.contract import Contract
#from threading import Timer
import threading
import time
from ibapi.ticktype import TickTypeEnum

class TestApp(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)

    def error(self, reqId, errorCode, errorString, advancedOrderReject=""):
        print("Error: ", reqId, " ", errorCode, " ", errorString)
        
    def nextValidId(self, orderId):
        self.orderId = orderId    
        self.start()
        
    def nextId(self):
        self.orderId += 1
        print("*****The orderId is "+str(self.orderId))
        return self.orderId    
     
    def reqIds(self,numIds):
        self.orderId= numIds     


    def updatePortfolio(self, contract: Contract, position: float, marketPrice: float, marketValue: float,
                        averageCost: float, unrealizedPNL: float, realizedPNL: float, accountName: str):
        print("UpdatePortfolio.", "Symbol:", contract.symbol, "SecType:", contract.secType, "Exchange:", contract.exchange,
              "Position:", position, "MarketPrice:", marketPrice, "MarketValue:", marketValue, "AverageCost:", averageCost,
              "UnrealizedPNL:", unrealizedPNL, "RealizedPNL:", realizedPNL, "AccountName:", accountName)

    def updateAccountValue(self, key: str, val: str, currency: str, accountName: str):
        print("UpdateAccountValue. Key:", key, "Value:", val, "Currency:", currency, "AccountName:", accountName)

    def updateAccountTime(self, timeStamp: str):
        print("UpdateAccountTime. Time:", timeStamp)

    def accountDownloadEnd(self, accountName: str):
        print("AccountDownloadEnd. Account:", accountName)

    def start(self):
        # Account number can be omitted when using reqAccountUpdates with single account structure
        self.reqAccountUpdates(True, "")
        
    def historicalData(self, orderId, bar):
        print(f"OrderID {orderId}--Historical Data: {bar}")        

    def stop(self):
        self.reqAccountUpdates(False, "")
        self.done = True
        self.disconnect()
        
    def error(self, reqId, errorCode, errorString, advancedOrderReject=""):
        print(f"reqId: {reqId}, errorCode: {errorCode}, errorString: {errorString}, orderReject: {advancedOrderReject}")
                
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

def main():
    app = TestApp()
    app.connect("127.0.0.1", 7496, 0)
    t1=threading.Thread(target=app.run).start()
    time.sleep(1)
    app.nextId()
    #mycontract = Stock('AAPL')
    app.reqMarketDataType(3)
    threading.Timer(3, app.stop).start()
    date_to='20241004'
    app.reqHistoricalData(app.nextId(), Stock('AAPL'), "20241004 16:00:00 US/Eastern", "5 D", "1 day", "TRADES", 1, 1, False, [])
    app.reqHistoricalData(app.nextId(), Stock('SSO'), "20241004 16:00:00 US/Eastern", "5 D", "1 day", "TRADES", 1, 1, False, [])
    threading.Thread(target=app.run).start()

    #app.run()
    '''
    threading.Thread(target=app.run).start()
    time.sleep(2)
    app.disconnect()
    '''
if __name__ == "__main__":
    main()