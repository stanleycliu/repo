# -*- coding: utf-8 -*-
"""
Created on Sun Apr 21 20:41:13 2024

@author: chliu
"""
import psycopg2
from base_database import *
#from base_database import BaseDatabase
from config import load_config
import pandas as pd
import sqlalchemy as sa
from sqlalchemy import create_engine,text
from functools import lru_cache

class PostgresDatabase(BaseDatabase):    
    #_instance = None
    
    def __init__(self):
        config  = load_config()
        super().__init__(**config)
        self.connect()
    '''
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance._connection = None
        return cls._instance   
    '''
    def connect(self):
        try:            
   
            self.conn = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port= 5432
            )
            self.engine= create_engine(f'postgresql+psycopg2://{self.user}:{self.password}@{self.host}/{self.database}')                                    
            print("Connected to database successfully")
        except Exception as e:
            print(f"Error connecting to database: {e}")

    def run_sql(self, sql):
        try:
            """
            cursor = self.conn.cursor()
            cursor.execute(sql)
            data = cursor.fetchall()
            cursor.close()
            """
            data= pd.read_sql(sql, con=self.conn)
            return data
        except Exception as e:
            print(f"Error executing SQL query: {e}")
            return None

    def run_stored_proc(self, proc_name, **kwargs):
        try:
            cursor = self.conn.cursor()
            cursor.callproc(proc_name, kwargs)
            data = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            cursor.close()
            return pd.DataFrame(data, columns=columns)
        except Exception as e:
            print(f"Error executing stored procedure: {e}")
            return None
        
    @lru_cache(maxsize=32)    
    def get_data_as_dataframe(self, sql)  -> pd.DataFrame:
        try:
            return pd.read_sql(sql, self.engine)
            #return pd.read_sql(sql, self.conn)
        except Exception as e:
            print(f"Error retrieving data as DataFrame: {e}")
            return None

    @lru_cache(maxsize=32)    
    def execute_sql(self, sql_query)  -> pd.DataFrame:
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql_query)
            self.conn.commit()
            cursor.close()
            #print("execute_sql >>>> executed successfully using SQL query")
        except Exception as e:
            #self.conn.rollback()
            print(f"Error executed data using SQL query: {e}")                    
        
    def df_table_insert(self, table_name, df):
        try:
            df_columns = df.columns.tolist()
            columns = ', '.join(df_columns)
            values = [tuple(row) for row in df.to_numpy()]
            placeholders = ', '.join(['%s'] * len(df_columns))
            insert_query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
            """
            with self.conn.connect() as connection:
                connection.execute(text(sql_query))
                connection.commit()
            """
            cursor = self.conn.cursor()
            cursor.executemany(insert_query, values)
            self.conn.commit()
            cursor.close()
    
            #print("df_table_insert>>>>data inserted successfully")
            
        except Exception as e:
            #self.conn.rollback()
            print(f"Error inserting data into table: {e}")
            
    def df_table_copy(self, table_name,df):
        try:
            from io import StringIO
            sio = StringIO()
            df_columns = df.columns.tolist()
            columns = ', '.join(df_columns)
            df.to_csv(sio, index=None, header=None)
            sio.seek(0)
            
            with self.conn.cursor() as c:
                c.copy_expert(
                    sql=f"""
                    COPY {table_name} (
                        {columns}
                    ) FROM STDIN WITH CSV""",
                    file=sio
                )                           
            self.conn.commit()
            """
            with self.conn.connect() as connection:
                with connection.connection.cursor() as cursor:
                    cursor.copy_from(sio, table_name, sep=',', columns=df_columns)
            connection.commit()
            """
            
            
        except Exception as e:
            #self.conn.rollback()
            print(f"Error using StringIo to copy data into table: {e}")
                    
            
    def close(self):
        #super().close()
        self.conn.close()
        print("Connection to database closed")
        
if __name__ == "__main__":
    # Create an instance of PostgresDatabase

    #config  = load_config()
    #print(config)
    #db = PostgresDatabase(**config )
    db= PostgresDatabase()
 
    # Connect to the database
     # Connect to the database
    #db.connect()

    # Example of running SQL query
    tbl="dbo.entity"
    result = db.run_sql(f"SELECT * FROM  {tbl}")
    print("SQL Query Result:", result)


    # Example of getting data as DataFrame


    # Example of inserting data from DataFrame into a database table
    #table_name = 'your_table'
    sql='''
    INSERT INTO dbo.mark (bdate,ticker,price)
    VALUES ('20240417','TEST',96),
       ('20240418','TEST',998.56)
    '''
    db.execute_sql(''' delete from dbo.mark''')
    #to load df2 into table
    df2 = pd.DataFrame({"bdate": pd.to_datetime(["2024-05-01", "2024-05-02","2024-05-03"]),
    "ticker":["test4","test4","test4"],
    "price":[145,146,144.5]
    })
    db.df_table_copy('dbo.mark',df2)
    #db.df_table_insert('dbo.mark',df2)
    sql_query = "SELECT * FROM dbo.mark"
    df = db.get_data_as_dataframe(sql_query)
    print("Data as DataFrame:")
    print(df)
    # Close the database connection    
    #db.close()