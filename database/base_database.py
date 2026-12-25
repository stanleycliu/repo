# -*- coding: utf-8 -*-
"""
Created on Sat Apr 20 21:08:07 2024

@author: chliu
"""
from abc import ABC, abstractmethod 

class BaseDatabase(ABC):
    _instance = None
        
    def __init__(self, **kwargs):
        self.host = kwargs.get('host')
        self.database = kwargs.get('database')
        self.user = kwargs.get('user')
        self.password = kwargs.get('password')
        self.port = 5432
        self.conn = None
        
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance._connection = None
        return cls._instance           
        
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def run_sql(self, sql):
        pass

    @abstractmethod
    def run_stored_proc(self, proc_name, **kwargs):
        pass

    @abstractmethod
    def get_data_as_dataframe(self, sql):
        pass
    
    @abstractmethod
    def df_table_insert(self, table_name, df):
        pass    

    #@abstractmethod
    #def close(self):
    #    if self.conn is not None:
    #        self.conn.close()