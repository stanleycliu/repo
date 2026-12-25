# -*- coding: utf-8 -*-
"""
Created on Mon Sep  7 22:18:34 2020

@author: chliu
"""
'''
unpacking * or **
'''
#path for ibapi C:\ProgramData\Anaconda3\Lib\site-packages\ibapi

numbers = [1, 2, 3, 4, 5, 6]
*a, = numbers
# a = [1, 2, 3, 4, 5, 6]

*a, b = numbers
# a = [1, 2, 3, 4, 5]
# b = 6

a, *b, = numbers
# a = 1 
# b = [2, 3, 4, 5, 6]

a, *b, c = numbers
# a = 1
# b = [2, 3, 4, 5]
# c = 6

from datetime import datetime
now = datetime.now() 
date_time = now.strftime("%m/%d/%Y, %H:%M:%S")
d = date_time.strftime("%m/%d/%Y, %H:%M:%S")

def save_ranking(*args):
    print(args) 
save_ranking('ming', 'alice', 'tom', 'wilson', 'roy')
# ('ming', 'alice', 'tom', 'wilson', 'roy')

def save_ranking2(*args, **kwargs):
    print(args)     
    print(kwargs)
save_ranking2('ming', 'alice', 'tom', fourth='wilson', fifth='roy')
# ('ming', 'alice', 'tom')
# {'fourth': 'wilson', 'fifth': 'roy'}

# Declare the zero-valued tuple with 100 length
zeros_tuple = (0,) * 100 
'''
You can achieve something like struct by defining an empty class and then defining attributes of the class. 
You can check if an object has a particular attribute using hasattr.
'''
class Antoine:
    pass

a = Antoine()
a.name = 'benzene'
a.Trange = [-16, 104]

print(a.name)
print(hasattr(a, 'Trange'))
print(hasattr(a, 'A'))
'''output
benzene
True
False'''

#Suppose we want the part of the vector where x > 2. We could do that by inspection, but there is a better way. We can create a mask of boolean (0 or 1) values that specify whether x > 2 or not, and then use the mask as an index.
import numpy as np
x = np.linspace(-np.pi, np.pi, 10)
print(x[x > 2])
d1={'Product':['A','B','C'],'East':[112,123,344],'West':[123,342,123]}
df1=pd.DataFrame(d1)
df1.melt(id_vars='Product',value_vars=['East','West'])

