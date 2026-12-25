import pandas as pd
import database.pg_database as pg

path=r"C:\Data\constituent"

col_map={'Security':'company',
         'Symbol':'ticker',
         'GICS Sector':'sector',
         'GICS Sub-Industry':'subindustry'    
}
db= pg.PostgresDatabase()
idx_nm='^GSPC'
wiki_flag=0
if wiki_flag:
    target_tbl='raw.components'
    link = (
    "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies#S&P_500_component_stocks")
    df = pd.read_html(link, header=0)[0]
else: 
    file_name="constituents.csv"
    rawFile= path+"\\"+file_name
    target_tbl= 'raw.components'
    df= pd.read_csv(rawFile,index_col=False )
    df.insert(loc=0,column ='index_name',value=idx_nm)    
    df.rename(columns=col_map,inplace=True) 
    col=['index_name','ticker','company','sector','subindustry']
    df=df[col]
    print(df)
    sql_truncate=f"truncate table {target_tbl}"

    db.execute_sql(sql_truncate)
    db.df_table_copy(target_tbl,df)
    sql_update= f""" 
    update dbo.components t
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
    db.execute_sql(sql_update)
    db.execute_sql(sql_insert)



# Write to CSV
#df.to_csv(path+"\\"+"sp500_constituents.csv", index=False)