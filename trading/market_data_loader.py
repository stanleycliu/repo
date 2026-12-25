
import sys
import database.db_connect as db
import pandas as pd

conn= db.connect()
tkr_sql='''
select ticker, class, subclass  
from dbo.entity where class in ('ETF','Stock') and subclass not in ('Leveraged') 
and enabled='Y' 
'''
df= pd.read_sql_query(tkr_sql,con=conn)
print(df)
