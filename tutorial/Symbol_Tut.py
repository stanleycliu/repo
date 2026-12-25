# -*- coding: utf-8 -*-
"""
Created on Tue Jul  6 19:47:32 2021

@author: chliu
"""


# import sympy 
from sympy import * 
x = Symbol('x')  
y = Symbol('y') 

f = 3*x**4+2*x**3-36*x**2+24*x+32
g = x + 2/3

  
# Using sympy.div() method 
q, r = div(f, g, domain ='QQ')

h = x - 2

q2, r2 = div(q, h, domain ='QQ')

#solve equation
#f=3*(x+4)**0.5-2*(x-4)**0.5
f=2*x**4-12*x**3-39*x*x+94*x+90
rt= solve(f,x)
