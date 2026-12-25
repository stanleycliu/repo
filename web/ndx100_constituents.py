import pandas as pd
import database.pg_database as pg


path=r"C:\Data\constituent"
idx_nm='^NDX'
target_tbl='raw.components'

def list_wikipedia_nasdaq100() -> pd.DataFrame:
    url = 'https://en.m.wikipedia.org/wiki/Nasdaq-100'
    #<table class="wikitable sortable" id="constituents">
    return pd.read_html(url, attrs={'id': "constituents"})[0]

df = list_wikipedia_nasdaq100()

col_map={'Company':'company',
         'Symbol':'ticker',
         'GICS Sector':'sector',
         'GICS Sub-Industry':'subindustry'    
}

df.rename(columns=col_map,inplace=True) 
df.insert(loc=0,column ='index_name',value=idx_nm)

sql_truncate=f"truncate table {target_tbl}"
sql_update= f""" update dbo.components t
        set pub_to_dt=current_date
        where  t.index_name= '{idx_nm}'
        and not exists 
        (select * from raw.components s 
        where s.ticker= t.ticker
        and s.index_name=t.index_name  ) 
    """
sql_insert='''
    merge into dbo.components t
    using   raw.components  s 
    on s.index_name=t.index_name and s.ticker=t.ticker
    WHEN NOT MATCHED THEN
    insert (index_name, ticker, company,sector,subindustry,pub_from_dt,pub_to_dt)
    values(s.index_name, s.ticker, s.company,s.sector,s.subindustry,current_date,'2099-12-31')	
'''    

db= pg.PostgresDatabase()
db.execute_sql(sql_truncate)
db.df_table_copy(target_tbl,df)
db.execute_sql(sql_update)
db.execute_sql(sql_insert)
# Write to CSV
#df.to_csv(path+"\\"+"ndx100_constituents.csv", index=False)
