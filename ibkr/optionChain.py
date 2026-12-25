from ib_insync import IB, Stock, util

# Create an instance of the IB class
ib = IB()
# Connect to TWS or IB Gateway
ib.connect('127.0.0.1', 7496, clientId=107)

# Define the underlying asset (e.g., stock symbol)
ticker = 'QQQ'
stock = Stock(ticker, 'SMART', 'USD')
# Qualify the stock contract (ensures it is valid and retrieves additional contract details)
ib.qualifyContracts(stock)
ib.sleep(1)

chains = ib.reqSecDefOptParams(stock.symbol, '', stock.secType, stock.conId)

# Print the option chain parameters as a DataFrame using util.df
df=util.df(chains)
df=df.loc[df.exchange=='SMART']
#list of expiratoin and strike
expiration=df.expirations.iloc[0]
strike=df.strikes.iloc[0]

print(expiration)
print(strike)
#print(util.df(chains))
ib.disconnect()