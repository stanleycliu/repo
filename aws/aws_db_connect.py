# -*- coding: utf-8 -*-
"""
Created on Sun Apr 28 12:26:54 2024

@author: chliu
"""

from sshtunnel import SSHTunnelForwarder
import paramiko
import psycopg2
import pandas as pd
path_to_secret_key=r"C:\Users\chliu\.ssh\postgres1.PEM"
mypkey = paramiko.RSAKey.from_private_key_file(path_to_secret_key)
ssh_config_file=None
#try:
#('18.218.68.47', 22),('172.31.38.243',22)
with SSHTunnelForwarder(('18.218.68.47',22), ssh_username= "ubuntu", 
                        ssh_private_key= path_to_secret_key,
     remote_bind_address=('localhost', 5432)) as server:     
     server.start()
     print("server connected")

     params = {
         'database': 'trading',
         'user': 'postgre',
         'password': 'postgre707',
         'host': 'localhost',
         'port': server.local_bind_port
         }

     conn = psycopg2.connect(**params)
     curs = conn.cursor()
     curs.execute('select * from dbo.attribute'   )
     data = curs.fetchall()
     print(data)
     print("database connected")

#except:
#    print ("Connection Failed")
print(conn)
