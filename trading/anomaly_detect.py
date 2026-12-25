# -*- coding: utf-8 -*-
"""
Created on Fri Dec  3 17:29:37 2021
@author: chliu
------------------------------Instruction-----------------------------------------
The original raw data Outlier.csv need to copied to the current working directory
To get a clean data .csv file, user has the option to provide a default output file 
name, if not a default name (outlier_out.csv) will be used. The cleaned data will be
loaded to current working directory.
Example to run the program from command line
python Test_Exoduspoint.py --fileout outlier_clean.csv

-----------------Expected result----------------
The bad (outlier) data will be printed on console, 
Cleansed data will be exported to current working directory in .csv format

-----------Logic for the data cleasing----------
1) Identify 0 price record
2) Identify record with NaN
3) Identify outlier by calculating daily return and filtering large move 
(greater than 10 standard deveation)
-----------------------------------------------------------------------------------
"""
import pandas as pd
import os,sys,copy
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
RAW_INDEX_COL='Date'
CURR_PATH=os.getcwd()
DEF_FILE_IN='Outliers.csv'
DEF_FILE_OUT='outlier_out.csv'
dic_validation={1: 'remove_zero()',
                2: 'remove_nan()',
                3: 'validate_sharpe()' }

class Outlier_Check:
    def __init__(self, path, file_in=DEF_FILE_IN, file_out=DEF_FILE_OUT):
        '''Initialize path, filename, index
        '''
        self._path = path
        self._fileIn = file_in
        self._fileOut = file_out
        self._df_raw = pd.DataFrame()
        self.df_stock = pd.DataFrame()
        self.bad_idx= []
        self.col_name= []
       
    def read_raw(self):          
        '''
        Read raw data, return a copy for data analysis with US data format  
        '''
        self._df_raw=pd.read_csv(os.path.join(self._path, self._fileIn),index_col=RAW_INDEX_COL)
        self.col_name=list(self._df_raw.columns)
        df_cp= copy.deepcopy(self._df_raw)
        df_cp.index = pd.to_datetime(self._df_raw.index, format = '%d/%m/%Y').strftime('%Y%m%d')
        return df_cp     
    
   
    def remove_zero(self):
        '''
        Validation rule 1, remove price<=0
        '''
        self.df_stock=self.read_raw()            
        #check price<=0
        idx_bad=list(self.df_stock[self.df_stock[self.col_name[0]]<=0].index)
        self.bad_idx.append(idx_bad)
        self.df_stock=self.df_stock.drop(idx_bad)        
    
    def remove_nan(self):
        ''' 
        Validation rule 2, remove price is null
        '''
        idx_with_nan = [index for index, row in self.df_stock.iterrows() if row.isnull().any()]
        if idx_with_nan:
            self.bad_idx.append(idx_with_nan)
            self.df_stock=self.df_stock.drop(idx_with_nan)  
            
    def ml_detct(self):
        contam = float(.01)
        scaler = StandardScaler()
        np_scaled = scaler.fit_transform(self._df_raw['Price'].values.reshape(-1, 1))
        data = pd.DataFrame(np_scaled)
        model =  IsolationForest(contamination=contam)
        model.fit(data) 
        data['anomaly'] = model.predict(data)
        print(data)
                            
         
    def validate_sharpe(self, threshold=10):
        '''
        Validation rule 3, use sharpe to filter outlier 
        '''
        self.df_stock['Rets']=self.df_stock / self.df_stock.shift(1) -1
        self.df_stock['Sharpe']= (self.df_stock['Rets']-self.df_stock['Rets'].mean())/self.df_stock['Rets'].std()
        idx_lrg=list(self.df_stock[(self.df_stock['Sharpe']>threshold) | (self.df_stock['Sharpe']<-threshold)].index)
        self.bad_idx.append(idx_lrg)           
    
   
    def get_bad_record(self):   
        '''
        Print bad record
        '''
        bad_flat_list=[item for sublist in self.bad_idx for item in sublist]
        bad_index_raw=pd.to_datetime( bad_flat_list,format= '%Y%m%d').strftime('%d/%m/%Y')        
        sys.stdout.write('---------Record with bad data-------------\n')
        bad_data=self._df_raw.loc[bad_index_raw]
        bad_data.index.name=RAW_INDEX_COL
        bad_data.to_csv(sys.stdout)
    
     
    def final_df_out(self):
        '''Export clean data
        '''
        bad_flat_list=[item for sublist in self.bad_idx for item in sublist]
        bad_index_raw=pd.to_datetime( bad_flat_list,format= '%Y%m%d').strftime('%d/%m/%Y')
        df_out=self._df_raw[~self._df_raw.index.isin(bad_index_raw)]
        df_out.to_csv(os.path.join(self._path, self._fileOut), index=True)

    def run_validation(self):  
        '''
        run validation rules stored in a dictionry
        '''
        for key, val in dic_validation.items():
            function_name=val            
            eval('self.'+function_name)
            
        self.get_bad_record()
        self.final_df_out()      
        
        
def main (argv):
    file_out=''
    import argparse

    parser = argparse.ArgumentParser()
    
    parser.add_argument('--fileout', default=DEF_FILE_OUT,required=False,
                        help="output file name in csv format")
    
    args = parser.parse_args()    

    file_out=args.fileout
    
    obj_outlier=Outlier_Check(CURR_PATH,DEF_FILE_IN,file_out)
    obj_outlier.run_validation()
    return 0


if __name__ == '__main__':
    main(sys.argv[1:])
            
 

    
