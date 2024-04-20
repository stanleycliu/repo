import pandas as pd
import pyodbc
from base.dataset import TabularDataset
from db import sql_connection

class DatabaseDataset(TabularDataset,ABC):
    def __init__(
        self,
        database_name: str,
        connection_getter: ConnectionGetter = None,
        custom_connection: pyodbc.Connection = None,
        query: str = None,
        stored_proc: str = None,
        params: Union[list, dict]= None,
        chunk_size: int= None,
        db_type: str= None, #default is sql
        **kwargs,):
        assert not (connection_getter is not None and custom_connection is not None), valueError (
            "you must pass in either a custom connection or connection getter")
        self.custom_connection= custom_connection
        self.connection_getter=  connection_getter
        self.query= query 
        self.stored_proc = stored_proc 
        self.params = arams
        self.database_name = database_name
        self.chunk_size= chunk_size
        self.db_type= db_type 
        self._validte_inputs()
        super().__init__(**kwargs)
    @property
    def _connection(self):
        if self.custom_connection is None:
            return self.connection_getter.get_connectoin()
        else:
            return self.custom_connection
            
    @staticmethod
    def _get_default_conn_kwags(kwags: dict, connection_getter) -> dict: 
        """
        set default connection
        args: kwargs: May contain a custom pyodbc.Connection, or a connection_getter
        """
        new_kwargs = kwargs.copy()
        if "connection_getter" not in new_kwargs and "custom_connection" not in new_kwargs:
            new_kwargs['connection_getter']= connection_getter
        return new_kwargs
    
    def _validte_inputs(self):
        #^ is bitwise XOR
        #It evaluates to True if and only if its arguments differ (one is True, the other is False).
        assert bool(self.query)^bool(self.stored_proc), ValueError(
        "you must pass iterh SQL query OR Store proc")
        assert self.database_name is not None, ValueError (
        "you must provide the database name")
        
    def _get_columns_names_from_data(self):
        if instance(self._data,pd.DataFrame):
        else: 
            raise TypeError(
                f"object outputted by dataset is of unexpected type {type(self._data)}}
                
    def _pre_generate(self):
        pattern= re.compile("[\W ]+")
        if self.stored_proc is not None:
            init_parameters= inspect.signagure(self.__init__).parameters
            sorted_init_parmas = sorted([pattern.sub("", parm) for parm in init_parameters)            
            
            conn= self._connection 
            try:
                proc_parms = sql_connection.run_sql(
                        conn,
                        f""" SELECT 'parm_name' = name 
                        FROM {self.database_name}.sys.parameters
                        WHRE object_id = object_id('{self.stored_proc}')
                        ORDER BY name""",
                        )
                proc_parms = list(proc_parms["parm_name"])
                sorted_proc_params = sorted ([pattern.sub("",param].lower() for param in proc_parms])
                
                if not set(sorted_proc_params).issubset(set(sorted_init_params)):
                    raise ValueError(
                    f""" There is a discrepancey between parameter your dataset takes in its 
                    __int__ function and the parameters of the stored procedure it calls. \n 
                    The stored proc param must be a subset of teh __init__ parameters. \n
                    __init__ param: {", ".join(sorted(init_parameters.keys()))}
                    stred proc param: {", ".join(sorted(proc_parms))} \n 
                    Please abide by pep standards and sql nameing conventions
                    """
                except BaseException as e:
                    raise Exception (
                    f"""An error occurred while executing your dataset
                    "{self.__class__.__name__}":{e}"""
                    )
                finally:
                    if self.custom_connection is None:
                        conn.close()
                        
    
            
            