"""
Description: Module containing some (technical) indicators
"""

import ta 
import pandas as pd
import numpy as np
from handle_data import handler

class indicators:
    
    def __init__(self):
        self.handle = handler()

    def ATR(self, df, period = 14, multiplier = 1):
        """ ATR bands input ATR(time = 14, multiplier = 1)."""
        
        df.columns = map(str.lower, df.columns) 
        df.sort_index(inplace = True)
        df = df.reset_index() 

        if type(period) == int:
            z = ta.average_true_range(df['high'], df['low'], df['close'], period)
            z = z.iloc[-1]
            return float(z)*multiplier

        else:
            for i in period:
                df[f'ATR{i}'] = ta.average_true_range(df['high'], df['low'], df['close'], i)
            return df.iloc[-1]


  
    def MA(self, df, period = 14):
        
        df.columns = map(str.lower, df.columns) 
        df.sort_index(inplace = True)

        if type(period) == int:
            z = df.close.rolling(period).mean()
            z = z.iloc[-1]
            return round(float(z), 5)
        
        else:
            for i in period:
                df[f'MM{i}'] = df.close.rolling(i).mean()
            return df.iloc[-1]

        

    def rsi(self, df, period=14): 

        df.columns = map(str.lower, df.columns) 
        df.sort_index(inplace = True)
        df = df.reset_index() 

        rsi_k = ta.stoch(df['high'], df['low'], df['close'], period)
        rsi_k = rsi_k.iloc[-1]
        rsi_d = ta.stoch_signal(df['high'], df['low'], df['close'], period, 3)
        rsi_d = rsi_d.iloc[-1]

        return int(rsi_d), int(rsi_k)

def rsi(price, n=14):
    """rsi indicator"""
    gain = price.diff().fillna(
        0
    )  # difference between day n and n-1, replace nan (first value) with 0

    def rsiCalc(p):
        # subfunction for calculating rsi for one lookback period
        avgGain = p[p > 0].sum() / n
        avgLoss = -p[p < 0].sum() / n
        rs = avgGain / avgLoss
        return 100 - 100 / (1 + rs)

    # run for all periods with rolling_apply
    return pd.rolling_apply(gain, n, rsiCalc)