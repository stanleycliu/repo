# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 22:39:24 2024

@author: chliu
"""

import yfinance as yf
import datetime
map_attribute={'Close':1,
               'Volume':2,
               'Dividends':3,
               'Stock Splits':4}

ticker_list=['SPY']
startDate = datetime.datetime(2019, 5, 31)
endDate = datetime.date.today()
ts=[]
ticker_info= yf.Ticker("SPY")
ts_tk= ticker_info.history(start=startDate,end=endDate)
