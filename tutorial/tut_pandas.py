import pandas as pd
import numpy as np
#empty dataframe

df=pd.DataFrame()

df = pd.DataFrame({"date": pd.to_datetime(["2024-05-01", "2024-05-02","2024-05-03"])})
df = pd.DataFrame({'date':pd.date_range(start='2020-11-03', end='2021-10-01')})

df = pd.DataFrame({"bdate": pd.to_datetime(["2024-05-01", "2024-05-02","2024-05-03"]),
"ticker":["test2","test2","test2"],
"price":[145,146,144.5]
})

aa={'A':[1,2,3,4],'B':[2,5,3,0]
}
cc={'A':[1,3,4,8],'C':[5,8,3,3]
}
dd={'D':['a','b','c','a','b'],'val':[1,2,3,4,5]
}
dfa=pd.DataFrame(aa)
dfc=pd.DataFrame(cc)
dfd=pd.DataFrame(dd)
mrg=dfa.merge(dfc,on=['A'],how='inner')
dfd.groupby('D').sum().reset_index()

#fill na with average value 
df = pd.DataFrame({
    'A': [1, 2, np.nan, 4],
    'B': [5, np.nan, 7, 8],
    'C': [9, 10, 11, np.nan],
    'D':['a','b','c','d']
})

# calculate the mean of each column
mean = df.mean()
# fill NaN values with the mean of each column
df.fillna(mean, inplace=True)

#create dataframe with index
#use list
data = [['John', 50, 'Male', 'Austin', 70],
        ['Cataline', 45 ,'Female', 'San Francisco', 80],
        ['Matt', 30 ,'Male','Boston', 95]]
columns = ['Name','Age','Sex', 'City', 'Marks']
idx = ['x', 'y', 'z']
df = pd.DataFrame(data, columns=columns, index=idx)
new_idx = ['a', 'y', 'z']
new_df = df.reindex(new_idx)
# get the count of all unique values of a categorical column in a DataFrame
df['Sex'].value_counts()
df.sort_values(by=['Age'])
df[(df.Name == "John") | (df.Marks > 90)]
df.loc[df['Name']=='John']
df.query('Name == "John" or Marks > 90')
df.groupby('Name').mean()
data = {
    'Name': ['John', 'Matt', 'John', 'Cateline'],
    'math_Marks': [18, 20, 19, 15],
    'science_Marks': [10, 20, 15, 12]
}

df = pd.DataFrame(data)
df['total'] = df.apply(lambda row : row["math_Marks"] + row["science_Marks"], axis=1)
#rolling mean
df['science_Marks'].rolling(window=2).mean()
#Creating a Series from an Array
data = np.array(['g', 'e', 'e', 'k', 's']) 

print(pd.Series(data)) 
ser = pd.Series(data, index=[10, 11, 12, 13, 14]) 

from datetime import datetime 
date_string = '2023-07-17'
dateTime = datetime.strptime(date_string, '%Y-%m-%d') 
dateTime.strftime('%Y%m%d')
#pandas.concat([Dataframe1,Dataframe2])
#drop a row
#DataFrame.drop([Row_Index_Number], axis=0)
#set index
#DataFrame.set_index('Column_Name')
#covert to numpy arrays
#Dataframe.to_numpy()