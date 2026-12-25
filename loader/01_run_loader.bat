@echo off
python yahoo_index_loader.py
python yahoo_price_loader.py
python fred_mkt_data.py
python ibEqEodDataLoader.py
python vix_loader.py
PAUSE