# -*- coding: utf-8 -*-
"""
Created on Sun Apr 21 20:41:13 2024

@author: chliu
"""
import psycopg2
from base_database import BaseDatabase
from config import load_config
import pandas as pd

class PostgresDatabase(BaseDatabase):
       
    def connect(self):
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port= 5432
            )
            print("Connected to database successfully")
        except Exception as e:
            print(f"Error connecting to database: {e}")

    def run_sql(self, sql):
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql)
            data = cursor.fetchall()
            cursor.close()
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
        
    def get_data_as_dataframe(self, sql):
        try:
            return pd.read_sql(sql, self.conn)
        except Exception as e:
            print(f"Error retrieving data as DataFrame: {e}")
            return None
        
    def execute_sql(self, sql_query):
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql_query)
            self.conn.commit()
            cursor.close()
            print("Data executed successfully using SQL query")
        except Exception as e:
            self.conn.rollback()
            print(f"Error executed data using SQL query: {e}")        
        
    def insert_data_from_dataframe(self, table_name, df):
        try:
            df_columns = df.columns.tolist()
            columns = ', '.join(df_columns)
            values = [tuple(row) for row in df.to_numpy()]
            placeholders = ', '.join(['%s'] * len(df_columns))
            insert_query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
            
            cursor = self.conn.cursor()
            cursor.executemany(insert_query, values)
            self.conn.commit()
            cursor.close()
            print("Data inserted successfully")
        except Exception as e:
            self.conn.rollback()
            print(f"Error inserting data into table: {e}")
            
    def close(self):
        super().close()
        print("Connection to database closed")
        
if __name__ == "__main__":
    # Create an instance of PostgresDatabase

    config  = load_config()
    db = PostgresDatabase(**config )

    # Connect to the database
     # Connect to the database
    db.connect()

    # Example of running SQL query
    result = db.run_sql("SELECT * FROM  dbo.mark")
    print("SQL Query Result:", result)


    # Example of getting data as DataFrame
    sql_query = "SELECT * FROM dbo.mark"
    df = db.get_data_as_dataframe(sql_query)
    print("Data as DataFrame:")
    print(df)

    # Example of inserting data from DataFrame into a database table
    #table_name = 'your_table'
    sql='''
    INSERT INTO dbo.mark (bdate,ticker,price)
    VALUES ('20240417','TEST',96),
       ('20240418','TEST',998.56)
    '''
    db.execute_sql(sql)

    # Close the database connection
    db.close()