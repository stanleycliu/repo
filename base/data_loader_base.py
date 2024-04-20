from abc import ABC, abstractmethod

class DataLoaderBase(ABC):
    def __init__(self, db_connect_obj=None, data_directory=None, table_name=Nonoe, file_name=None):
        self.file_name= file_name 
        self.db_connect_obj= db_connect_obj
        self.data_directory= data_directory
        self.table_name= table_name 
        
    @abstractmethod
    def parse_data(self, file_obj):
        pass
    
    @abstractmethod
    def log_data_loading(self):
        pass 
    
    @abstractmethod
    def load_data(self, data):
        pass     
    '''
    def truncate_table(self):
        with self.db_connection_cursor() as cursor:
            cursor.execute(f"Trunchate Table {self.table_name}")
            self.db_connection.commit()
        self.db_connection.close()
    '''    