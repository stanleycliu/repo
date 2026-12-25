# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 18:35:30 2024

@author: chliu
"""
import psycopg2
from config import load_config
import pandas as pd

def connect():
    config= load_config()
    """ Connect to the PostgreSQL database server """
    try:
        # connecting to the PostgreSQL server
        with psycopg2.connect(**config) as conn:
            print('Connected to the PostgreSQL server.')
            return conn
    except (psycopg2.DatabaseError, Exception) as error:
        print(error)


if __name__ == '__main__':
    #config = load_config()
    conn= connect()
    df=pd.read_sql_query("SELECT * from dbo.entity",con=conn)
    print(df)