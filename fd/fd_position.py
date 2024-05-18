# -*- coding: utf-8 -*-
"""
Created on Thu May  2 14:22:16 2024

@author: chliu
"""
import os
import pandas as pd
import datetime
import numpy as np
import scipy.stats as si
import py_vollib 
from py_vollib.black_scholes  import black_scholes as bs
from py_vollib.black_scholes.implied_volatility import implied_volatility as iv
import py_vollib.black_scholes.greeks.analytical as gk
import re
#from scipy.stats import norm
#https://medium.com/@polanitzer/implied-volatility-in-python-compute-the-volatilities-implied-by-option-prices-observed-in-the-e2085c184270
#iv(1.5, S, K, t, r, 'p')
#bs('p', S, K, t, r, 0.3)
#gk.delta('p', S, K, t, r, vol)
#HOOD240517C19
global r 
r = float(0.05)

def is_equity(x):
    keys=[' INC',' COM',' ETF',' ADS',' ADR',' ORD']
    #regrx
    #pat='|'.join(keys)
    #mat= re.findall(pat,x)
    if [1 for key in keys if key in x]:
        return 1
    else:
        return 0
    
def is_option(x):
    pat= re.search(r"\d\d\d\d\d\d[CP]",x)
    if pat:
        ticker= x[:pat.span()[0]].replace('-','').replace('+','')
        pt_str= x[pat.span()[0]: pat.span()[1]]
        mt_cp= re.search('[CP]', pt_str )
        expiry ='20'+ pt_str[:mt_cp.span()[0]]
        cp = pt_str[mt_cp.span()[0]:mt_cp.span()[1]]
        
        # 1, ticker, strike, expiry, cp
        return 1, ticker, x[pat.span()[1]:],expiry,cp
    else:
        return 0 , None, None, None, None
    
PATH=r"C:\Company\Trading\FD"
DATE= datetime.date(2024,5,4).strftime('%B-%d-%Y')
#FD_FILE=r'Portfolio_Positions_May-04-2024'
FD_FILE = 'Portfolio_Positions_'+DATE+'.csv'
path= os.path.join(PATH,FD_FILE)

df = pd.read_csv(path )

df= df[df['Quantity'].notna() & df['Current Value'].notna()]
df['is_equity'] = df.apply(lambda row: is_equity(row['Description']), axis=1)
df_eq=df[df['is_equity']==1]
df[['is_option','ticker','strike','expiry','cp']]= df.apply(lambda row: is_option(row['Symbol']),axis=1,result_type="expand")
df_op=df[df['is_option']==1]
df_op['tot_pnl']= df_op['Total Gain/Loss Dollar'].apply(lambda x: float(x.replace('$','')))
df_op.groupby('ticker')['tot_pnl'].agg(['sum'])

def primeFactors(n):
    import math
    out=[]
     
    # Print the number of two's that divide n
    while n % 2 == 0:
        out.append(2)
        n = n / 2
         
    # n must be odd at this point
    # so a skip of 2 ( i = i + 2) can be used
    for i in range(3,int(math.sqrt(n))+1,2):
         
        # while i divides n , print i and divide n
        while n % i== 0:
            out.append(i)
            n = n / i
             
    # Condition if n is a prime
    # number greater than 2
    if n > 2:
        out.append(n)
    return out    


