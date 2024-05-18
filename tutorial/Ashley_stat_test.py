# -*- coding: utf-8 -*-
"""
Created on Mon May 22 20:21:26 2023

@author: chliu
"""

import pandas as pd
import matplotlib.pyplot as plt
#from sklearn.linear_model import LinearRegression
import numpy as np
import seaborn as sns
import statsmodels.api as sm

raw_data = pd.read_csv("c:\\data\\unemployment.csv",header=0)

raw_data['median_HHI_2020']=raw_data['Median_Household_Income_2020'].str.replace(',','').astype(float)
raw_data=raw_data.sort_values(by=['median_HHI_2020'],ascending=False).reset_index()

raw_data[raw_data['Area_name'].str.contains('Nassau')]

urate_col=['State','Area_name','Civilian_labor_force_2020','Unemployment_rate_2021','median_HHI_2020']
urate_income=raw_data[urate_col]

cntry_col=['State','Area_name','Civilian_labor_force_2000','Civilian_labor_force_2010',
'Civilian_labor_force_2020','median_HHI_2020','FIPS_code']

df_county_stat=raw_data[cntry_col]
df_county_stat.loc[:25,:]

raw_data['median_HHI_2020'].quantile([0,0.25,0.5,0.75,0.8,0.95,0.99,0.995,1])

df_region=pd.DataFrame(["IL","IN","MI","OH","WI"],columns=['State_mw'])

df_income_mw=raw_data.merge(df_region,how='inner',left_on=['State'],right_on=['State_mw'])

[raw_data['median_HHI_2020'].mean(), raw_data['median_HHI_2020'].std()]

[df_income_mw['median_HHI_2020'].mean(), df_income_mw['median_HHI_2020'].std()]


fig, axs = plt.subplots(1, 2, sharey=True, tight_layout=True)
#plt.hist(raw_data['median_HHI_2020'], bins=50, density=True)
axs[0].hist(raw_data['median_HHI_2020'], bins=20) #, density=True)
axs[1].hist(df_income_mw['median_HHI_2020'], bins=20)#, density=True)
plt.grid()
plt.show()


df_xy=urate_income[['median_HHI_2020','Unemployment_rate_2021']].dropna(axis=0,how='any')
x=np.array(df_xy['median_HHI_2020']).reshape(-1,1)
y=np.array(df_xy['Unemployment_rate_2021'])

sns.lmplot(x ="median_HHI_2020", y ="Unemployment_rate_2021", data = urate_income, order = 1, ci = None)
 
plt.scatter(urate_income['median_HHI_2020'], urate_income['Unemployment_rate_2021'])
#reg = LinearRegression().fit(x, y)

x = sm.add_constant(x)
model = sm.OLS(y, x).fit()
model.summary()

from scipy.stats import f

dfn = 2  # Degrees of freedom for the numerator
dfd = len(raw_data)-1  # Degrees of freedom for the denominator

alpha = 0.05  # Significance level (1 - confidence level)
critical_value = f.ppf(1 - alpha, dfn, dfd)

print(critical_value)
