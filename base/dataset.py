import re
import types 
from abc import ABC
from abc import abstractmethod
from enum import Enum
import pandas as pd

class DataSet(ABC):
    '''core building block of Data Hub'''
    def __init__(delf, **kwargs)
        self._data= None 
    @property 
    @abstractmethod 
    def owner_user_names(self):
        pass 
    
    @abstractmethod
    def _generate(self):
        pass 
        
    @property 
    def is_published(self):
        return False 
        
    def _pre_generate(self):
        pass 
        
    def _post_generate(self):
        pass 
        
    def data(self, regenerate = True, skeip_pre=False, skip_post=False):
        '''
        args:
            regenerate: regenerate the data insead of reading from cache
            skip_pre: skeips pre_generate()
            skip_post: skips post_generate()
        '''   
        if not self.is_active:
            raise RuntimeError (f"dataset {self.__class__.__name__} is marked as inactive."}
        if not regenerate and self._data is not None:
            return self._data 
        if not skip_pre:
            self._pre_generate()
            
        self._data=self._generate()
        if not skip_post:
            self._post_generate() 
        return self._data 

class TablularDataset(DataSet,ABC):
    '''
    Tabular data set that must either return dataframe for types.GeneratorType
    columns attribute can be optionall
    '''    
    class AutoName(str, Enum):
        def _generate_next_value(name, start,count, last_values):
            return name
            
    @property
    def _columns_present(self):
        return hasattr(self, "Columns")
    
    @property
    def _column_names(self):
        if not self._columns_present:
            raise RuntimeError("You have not defined a 'column' enum in you Dataset subclass")
        
        col_vals = [col.value for col in self.Columns]
        col_names= [col.name for col in self.Columns]
        if col_vals != col_names:
            raise RuntimeError(f"""There was a discrepancye betwen name in you defined columns and assiegned values\n'n.
                {", ".join(col_vals)}\n 
            corresponding values: \n" + {",".join(col_names)}\n
            Please set all you enum values to 'auto()        """)
        else:
            return col_names

    def _post_generate(self):
        assert isinstance(self._data, pd.Datafrmae) or isinstance(
            self._data,types.GeneratorType),
                f"{self._data} must be a Dataframe or Generator type object"
        if self._columns_present:
            self._assert_columns_match()
        
    @abstractmethod
    def _get_columns_names_from_data(self):
        pass 
        
    def _assert_columns_match(self):        
        column_names= self._get_columns_names_from_data()
        if column_names is None:
            raise RuntimeError ("You need to override _get_columns_names_from_data when 'colulmns' is defined")
        
        pattern = re.compile"[\W ]+")
        # check that the columns in the result match the defined column in the class 
        sorted_cols_enum = sorted([pattern.sub("", col.value.lower()) for col in self.Columns])
        sorted_cols_result = sorted([pattern.sub("", col.lower()) for col in column_names])
        
        if sorted_cols_result and sorted_cols_enum != sorted_cols_result: 
            raise ValueError (
            """ if your subclass of TablularDataset fefined a 'Columns' it needs all 
                 columns of your resfult manually defined 
              """)
              
        
               
        