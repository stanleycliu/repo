# You have to install modules ib_insync, tzdata, pandas for execute the code
from ib_insync import IB, Stock,Forex, util, Order

# Create an instance of the IB class
ib = IB()
# Connect to TWS or IB Gateway
ib.connect('127.0.0.1', 7496, clientId=111)

# Create a Forex contract for EUR/USD
#contract = Forex('EURUSD')
contract= Stock('AAPL','SMART','USD')
#ticker = ib.reqMktData(contract, '456')
#ib.qualifyContracts(contract)
#print(ticker.dividends)
# Historical data request
# whatToShow='MIDPOINT'
bars = ib.reqHistoricalData(
    contract, endDateTime='', durationStr='10 D',
    barSizeSetting='1 day', whatToShow='TRADES ', useRTH=True)

# Convert historical data to a pandas DataFrame
df = util.df(bars)
print(df)  
