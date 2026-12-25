# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 19:52:26 2024

@author: chliu
"""

import psycopg2
from config import load_config

def get_entity():
    """ Retrieve data from the vendors table """
    config  = load_config()
    try:
        with psycopg2.connect(**config) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * from dbo.entity")
                print("The number of record: ", cur.rowcount)
                row = cur.fetchone()

                while row is not None:
                    print(row)
                    row = cur.fetchone()

    except (Exception, psycopg2.DatabaseError) as error:
        print(error)

if __name__ == '__main__':
    get_entity()  