import pandas as pd
import csv
import database.pg_database as pg
#https://www.investing.com/economic-calendar/interest-rate-decision-168
path = r"C:\Data\Fed_Meeting_Hist.txt"
data=[]
with open(path, 'r', newline='', encoding='utf-8') as tsv_file:
    tsv_reader = csv.reader(tsv_file, delimiter='\t')
    for row in tsv_reader:
        data.append(row)
#for row in data:
#    print(row)
df= pd.DataFrame(data[1:], columns=data[0])
df= df[df['Actual'].str.strip()!='']
df= df[df['Forecast'].str.strip()!='']

df['Release Date']= pd.to_datetime(df['Release Date'])
#df['FOMC Rate Decision']= df['FOMC Rate Decision'].str.replace('%','', regex=False).astype(float)
df['Actual']= df['Actual'].str.replace('%','', regex=False).astype(float)
df['Forecast']= df['Forecast'].str.replace('%','', regex=False).astype(float)
df['Previous']= df['Previous'].str.replace('%','', regex=False).astype(float)
df.rename(columns={"Release Date":"Release_Date"}, inplace=True)

cols=['Release_Date','Time','Actual','Forecast','Previous']
df2=df[cols]
target_tbl="raw.fomc_rate"

print(df.columns)
db= pg.PostgresDatabase()
try:
    #db.df_table_insert(target_tbl,df2)
    db.df_table_copy(target_tbl,df2)
    print("Data loaded successfully")
except Exception as e:
    print("Error in loading data:", e)
db.close()




