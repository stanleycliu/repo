# -*- coding: utf-8 -*-
"""
Created on Thu Dec 16 14:07:10 2021
@author: chliu
"""
'''
List is a collection which is ordered and changeable. Allows duplicate members.
Tuple is a collection which is ordered and unchangeable. Allows duplicate members, no append().
Set is a collection which is unordered, unchangeable*, and unindexed. No duplicate members.
Dictionary is a collection which is ordered** and changeable. No duplicate members.
'''
'''--------tuple---------------------
#A tuple is a collection which is ordered and unchangeable.tuple allow duplicates
one item tuple, thistuple = ("apple",),if use ('apple') will return str
Tuple constructor take in one input, thistuple = tuple(("apple", "banana", "cherry"))
Tuple is immutable, do not have append(), to add need covert to list
Tuple cannot remove item from it, to remove need to convert it to list 
The del keyword can delete the tuple completely
'''
'''
You cannot copy a list simply by typing list2 = list1, 
because: list2 will only be a reference to list1, 
and changes made in list1 will automatically also be made in list2.
Make a copy of a list with the copy() method: mylist = thislist.copy()
Make a copy of a list with the list() method: mylist = list(thislist)
    
'''
#shallow copy a list
a=[1,2,3,4]
b=a[:]
c=a.copy()
d=list(a)
d=a #This is reference 

thistuple = ("apple", "banana", "cherry")
print(thistuple[0])
#tuple constructor
thistuple = tuple(("apple", "banana", "cherry"))
thistuple2 = tuple(["apple", "banana", "cherry"])
y=list(thistuple)
y.append('orange')
tuple3=tuple(y)

thistuple = ("apple", "banana", "cherry")
y = ("orange",)
thistuple += y

y = list(thistuple)
y.remove('apple')
thistuple=tuple(y)

del thistuple
print(thistuple) #this will raise an error because the tuple no longer exists
#unpack tuple,The number of variables must match the number of values in the tuple, 
#if not, you must use an asterisk to collect the remaining values as a list.
fruits = ("apple", "banana", "cherry")
(green, yellow, red) = fruits
fruits = ("apple", "banana", "cherry", "strawberry", "raspberry")
(green, yellow, *red) = fruits
print(red)
(green, *tropic, red) = fruits
print(tropic)
fruits.count('apple')
fruits.index('banana')

#thistuple[0]='pear'
# will has error, 'tuple' object does not support item assignment
'''------------------set---------------------
A set is a collection which is unordered, unchangeable*, and unindexed.
Duplicates Not Allowed
#s[0]=10 will return error 
#'set' object is not subscriptable,Set items can be of any data type
Once a set is created, you CANNOT change its items, but you can add new items.
To add one item to a set use the add() method, CANNOT use +.
To remove one item, use remove(),If the item to remove does not exist, remove() will raise an error.
You can use the union() method that returns a new set containing all items from both sets, or the update() method that inserts all the items from one set into another:
The intersection_update() method will keep only the items that are present in both sets.
Mthod: add(),clear(),copy(), difference(), difference_update(),pop(),remove(),union(), update()
'''
s={1,2,3}
s.add(5)

thisset = {"apple", "banana", "cherry"}
thisset2 = {"apple", "mango", "pineapple"}
tropical = {"pineapple", "mango", "papaya"}
thisset.update(tropical)
print(thisset)

mylist = ["kiwi", "orange"]
thisset.update(mylist)
print(thisset)
thisset.remove("banana")

for x in thisset:
  print(x)
  
'''
A dictionary is a collection which is ordered*, changeable and do not allow duplicates.
To determine if a specified key is present in a dictionary use the in keyword:
dic.keys(),dic.values(),dic.items(),dic.update(),dic.copy(),dic.pop()
to change value dic[key]=new_value
The update() method will update the dictionary with the items from a given argument. If the item does not exist, the item will be added.
The pop() method removes the item with the specified key name:

dictionary has NO add, append, insert function , use d['key']=value to add item
As of Python version 3.7, dictionaries are ordered. In Python 3.6 and earlier, dictionaries are unordered.
Dictionaries cannot have two items with the same key,Duplicate values will overwrite existing values:
Loop through both keys and values, by using the items() method:

items in a dictionary returns a view of (key, value) pair.    
The pop() method removes and returns an element from a dictionary having the given key.
The popitem() method removes and returns the (key, value) pair from the dictionary in the Last In, First Out (LIFO) order.
'''  
  
d = {'a' : 'A', 'b' : 'B', 'c' : 'C'}

##wrong,throw error 
#for i in d.keys(): dictionary changed size during iteration
for i in d.keys():
    del d[i] 
    #d.keys(del d[i])
##correct way using list   
for i in list(d.keys()):
    del d[i]
    
# Using dictionary comprehension
#for key in [key for key in myDict if key == 3]: del myDict[key]
for key in [key for key in d ]: del d[key]   

d['M']='new'
##dict comprehension
#Dictionary comprehension is a powerful concept and can be used to substitute for loops 
#and lambda functions.
double_dict1 = {k:'Item '+v for (k,v) in d.items()}
print(double_dict1)

#dictionary comprehension
keys = ['a','b','c','d','e']
values = [1,2,3,4,5]
dic={k:v for (k,v) in zip(keys,values)}

myDict = {x: x**2 for x in [1,2,3,4,5]}
print (myDict)
sDict = {x.upper(): x*3 for x in 'coding '}

newdict = {x: x**3 for x in range(10) if x**3 % 4 == 0}
print(newdict)

#nested dictionary comprehension
# given string
l="GFG" 
# using dictionary comprehension
dic = {
    x: {y: x + y for y in l} for x in l
}
 

fahrenheit = {'t1':-30, 't2':-20, 't3':-10, 't4':0}
celsius = list(map(lambda x: (float(5)/9)*(x-32), fahrenheit.values()))
celsius_dict = dict(zip(fahrenheit.keys(), celsius))
print(celsius_dict)

celsius = {k:(float(5)/9)*(v-32) for (k,v) in fahrenheit.items()}
print(celsius)

dict1 = {'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5}
dict1_cond = {k:v for (k,v) in dict1.items() if v>2}
print(dict1_cond)

dict1_doubleCond = {k:v for (k,v) in dict1.items() if v>2 if v%2 == 0}
print(dict1_doubleCond)

dict1_tripleCond = {k:('even' if v%2==0 else 'odd') for (k,v) in dict1.items()}
print(dict1_tripleCond)
#dictionary compare use == operator
dict1 = {'Name': 'asif', 'Age': 5}
dict2 = {'Name': 'lalita', 'Age': 78}
if dict1 == dict2:
    print ("dict1 is equal to dict2")
else:
    print ("dict1 is not equal to dict2")
    

#simple recusion
def countdown(n):
    print(n)
    if n == 0:
        return             # Terminate recursion
    else:
        countdown(n - 1) 
def countdown2(n):
    while n >= 0:
        print(n)
        n -= 1
        
def factorial(n):
     return 1 if n <= 1 else n * factorial(n - 1)

def factorial2(n):
    return_value = 1
    for i in range(2, n + 1):
        return_value *= i
    return return_value
    
def factorial(x):
#    while True:
    if x==1:
        return 1        
    return x*factorial(x-1)

def Fibonacci(n):
    if n<= 0:
        print("Incorrect input")
    # First Fibonacci number is 0
    elif n == 1:
        return 0
    # Second Fibonacci number is 1
    elif n == 2:
        return 1
    else:
        return Fibonacci(n-1)+Fibonacci(n-2)
    
def prime_factors(n):
    i = 2
    factors = []
    while i * i <= n:
        if n % i:
            i += 1
        else:
            n //= i
            factors.append(i)
    if n > 1:
        factors.append(n)
    return factors

def primeFactors(n):
    import math
    out=[]     
    # Print the number of two's that divide n
    while n % 2 == 0:
        out.append(2)
        n = n / 2         
    # n must be odd at this point
    # so a skip of 2 ( i = i + 2) can be used
    for i in range(3,int(math.sqrt(n))+1,2):
         
        # while i divides n , print i and divide n
        while n % i== 0:
            out.append(i)
            n = n / i
             
    # Condition if n is a prime
    # number greater than 2
    if n > 2:
        out.append(n)
    return out       

#flatten list using extend
def flatten_extend(nested):
    flat= []
    for row in nested:
        flat.extend(row)
    return flat    

from collections import deque
dq = deque(['name','age','DOB','test']) 
print(dq)
dq.pop()
dq.popleft()
print(dq)

a = [1, 2, 3]
try:
    print ("Second element = %d" %(a[1])) 
    # Throws error since there are only 3 elements in array
    print ("Fourth element = %d" %(a[3])) 
except:
    print ("An error occurred")
##Decorator
def make_pretty(func):
    def inner(*args):
        print("I got decorated")
        return func(*args)
    return inner
@make_pretty    
def ordinary(x):
    print("I am ordinary " + x )   

ordinary('student')
    
#Two decorators
def star(func):
    def inner(*args, **kwargs):
        print("*" * 15)
        func(*args, **kwargs)
        print("*" * 15)
    return inner

def percent(func):
    def inner(*args, **kwargs):
        print("%" * 15)
        func(*args, **kwargs)
        print("%" * 15)
    return inner
    
@star
@percent
def printer(msg):
    print(msg)

printer("Hello")
''' output
%%%%%%%%%%%%%%%
***************
Hello
***************
%%%%%%%%%%%%%%%    
    '''
def decorator_list(fnc):
    def inner(list_of_tuples):
        return [fnc(val[0], val[1]) for val in list_of_tuples]
    return inner
@decorator_list
def add_together(a, b):
    return a + b

print(add_together([(1, 3), (3, 17), (5, 5), (6, 7)]))    
#assignment 
list1 = ["Tom", "Sam", "Jim"]
list2 = list1
id(list1)
id(list2)
# lists, dicts, and sets functions can only create shallow copy 
#new_list = list(original_list)
#new_dict = dict(original_dict)
#new_set = set(original_set)
#to create shallow list copy use list[:]

def shallow_copy(dic_in):
   copy={}
   for k, v in dic_in.items():
       copy[k] = v
   return copy	
   
def deep_copy(dic_in):
   copy={}
   copy2={}
   for k, v in dic_in.items():
       copy[k] = v
       if isinstance(v,dict) :
           for k2,v2 in v.items():
               copy2[k2] = v2
           copy[k]= copy2
   return copy	

dd = {'a': 1, 
'b': 2, 
'c': {'d': 4, 'e': 5}
}
#In shallow copy del and add new element will not impact on original copy
cc['e']=10
del cc['c']
    
cc= deep_copy(dd)
cc['c']['d'] = 44

def deepcopy_dict(d):
    new_dict = {}
    for key, value in d.items():
        if isinstance(value, dict):
            new_dict[key] = deepcopy_dict(value)
        else:
            new_dict[key] = value
    return new_dict
 
# Original dictionary
original_dict = {'title': 'GeeksforGeeks',
                 'website': {'category': 'Computer Science'}}
 
# Deep copy using recursion
copied_dict = deepcopy_dict(original_dict)
 
# Modify the copied_dict to demonstrate deep copying
copied_dict['website']['category'] = 'Programming'
 
# Output
print("Original Dictionary:")
print(original_dict)
print("Copied Dictionary:")
print(copied_dict)
#we can use the update() method with an iterable of key-value pairs, such as a list of tuples. 
myDict = {'a': 1, 'b': 2}
new_data = {'c': 3, 'd': 4}
myDict.update(new_data)

print(myDict)

myDict = {'a': 1, 'b': 2}
new_data = [('c', 3), ('d', 4)]

myDict.update(new_data)

class House:
	def __init__(self, price):
		self._price = price

	@property
	def price(self):
		return self._price
	
	@price.setter
	def price(self, new_price):
		if new_price > 0 and isinstance(new_price, float):
			self._price = new_price
		else:
			print("Please enter a valid price")

	@price.deleter
	def price(self):
		del self._price
        
#key word /non key word argument

def myFun(arg1, *argv):
    print(argv)
    print ("First argument :", arg1)
    for arg in argv:
        print("Next argument through *argv :", arg)
 
myFun('Hello', 'Welcome', 'to', 'GeeksforGeeks')

def myFun2(**kwargs):
    print(kwargs)
    for key, value in kwargs.items():
        print ("%s == %s" %(key, value))
myFun2(first ='Geeks', mid ='for', last='Geeks')  

#reverse string
def reverseString( s):
    def helper(left, right):
        if left < right:
            s[left], s[right] = s[right], s[left]
            helper(left + 1, right - 1)
    helper(0, len(s) - 1)
    return s    
        
def reverseString2(s):
    left, right = 0, len(s) - 1
    while left < right:
        s[left], s[right] = s[right], s[left]
        left, right = left + 1, right - 1
    return s
         
#find consecutive number
def group_consecutive(test_list):
    test_list.sort()
    result = []
    i = 0
    while i < len(test_list):
        j = i
        while j < len(test_list) - 1 and test_list[j+1] == test_list[j]+1:
            j += 1
        if j>i:    
            result.append((test_list[i], test_list[j]))
        i = j + 1
    return result
 
# initialize list
test_list = [1, 2, 3, 6, 7, 8, 11, 12, 13]
 
# printing original list
print("The original list is : " + str(test_list))
 
# Consecutive elements grouping list
res = group_consecutive(test_list) 
# printing result
print("Grouped list is : " + str(res))
   
#Set is an unordered collection of data type that is iterable, mutable and has no duplicate elements. 
#The order of elements in a set is undefined though it may consist of various elements.
#List in Python are ordered and have a definite count. 
#The elements in a list are indexed according to a definite sequence and the indexing of a list is done with 0 being the first index.

set1 = set(["Geeks", "For", "Geeks"])
List = []
List.append(1)
List2 = ['For', 'Geeks']
List.append(List2)
print(List)
        
#find index for an element in a list
[i for i, e in enumerate([1, 2, 1]) if e == 1]

def substrings(s):
    result = []
    for i in range(len(s)):
        for j in range(i + 1, len(s) + 1):
            result.append(s[i:j])
    result=list(set(result)) 
           
    return result


def substrings2(s):
    result = []
    for i in range(len(s)):
        for j in range(i+1 , len(s) ):
            #result=list(set(result))
            if s[i:j][::-1] not in result or s[i:j] not in result:
                result.append(s[i:j])          
    return result

def substrings3(s):
    result = []
    for i in range(len(s)):
        for j in range(i+1 , len(s) ):
            result.append(s[i:j])
    result=list(set(result)) 
          
    return result

input_string = 'aidbkkd'
substrings_list = substrings(input_string)
print(substrings_list)
def reverse_string(s):
    return s[::-1]

if element_to_remove in my_list:
    my_list.remove(element_to_remove)
    print("Element removed successfully.")
else:
    print("Element not found in the list.")        
#generator functions are a special kind of function that return a lazy iterator. 
#These are objects that you can loop over like a list. However, unlike lists, lazy iterators do not store their contents in memory

import sys
sq_gc = (num**2 for num in range(50000))
sq_ls = [num**2 for num in range(50000)]
#generator return 112 vs list size = 43032
print(sys.getsizeof(sq_gc))
print(sys.getsizeof(sq_ls))
print(sys.getsizeof(range(100000)))
import re
txt = "The rain in Spain check"
x = re.search("^The.*r", txt)
y=re.findall('ai',txt)
z=re.split("\s",txt)
#sub to replace the matches
x = re.sub("\s", "9", txt)

m=[x  for x in fizz_map.keys() if 12%x==0]
re.split(r'[^a-zA-Z0-9]',"Rose are red. orang are orange! Yeah!!")

regex = r"([a-zA-Z]+) (\d+)"
#regex = r"([a-zA-Z]+) ([0-9][0-9])"
match = re.search(regex, "I was born on June 24")

#scope
#Normally, when you create a variable inside a function, that variable is local, and can only be used inside that function.
#To create a global variable inside a function, you can use the global keyword
x = 300
def myfunc():
  global x
  x = 200
  print('x inside myfunc '+str(x))
  
myfunc()
print(x)

##remove dup from list
mylist = ["a", "b", "a", "c", "c"]
mylist = list(dict.fromkeys(mylist))

set1 = {"a", "b" , "c"}
set2 = {1, 2, 3, 'a','b'}
set1.update(set2)
print(set1)

print(set1.intersection_update(set2))


# @property decorator method must return the value of the property.
class Student:
    def __init__(self, name):
        self.__name=name
    @property
    def st_name(self):
        return self.__name

    @st_name.setter   #property-name.setter decorator
    def name(self, value):
        self.__name = value
s = Student('Steve')
s.name 
s.name ='Bill'
print(s.name)        

import pandas as pd
df = pd.DataFrame({'A' : ['foo', 'bar', 'foo', 'bar',
                          'foo', 'bar'],
                   'B' : ['one', 'one', 'two', 'three',
                          'two', 'two'],
                   'C' : [1, 5, 5, 2, 5, 5],
                   'D' : [2.0, 5., 8., 1., 2., 9.]})

grouped = df.groupby('A')
grouped.transform(lambda x: (x - x.mean()) / x.std())


df = pd.DataFrame({'A': 'a a b'.split(),
                   'B': [1,2,3],
                   'C': [4,6,5]})
g = df.groupby('A')
g[['B', 'C']].apply(lambda x: x / x.sum())

values_list = [[15, 2.5, 100], [20, 4.5, 50], [25, 5.2, 80],
               [45, 5.8, 48], [40, 6.3, 70], [41, 6.4, 90],
               [51, 2.3, 111]]
'''apply(func, axis=0): call a function func along an axis of the DataFrame. It returns the result of applying func along the given axis.
transform(func, axis=0): call a function func on self producing a DataFrame with transformed values. It returns a DataFrame that has the same length as self.
difference between apply and transform
(1) transform() works with function, a string function, a list of functions, and a dict. However, apply() is only allowed with function.
(2) transform() cannot produce aggregated results.
(3) apply() works with multiple Series at a time. But, transform() is only allowed to work with a single Series at a time.
'''  
# creating a pandas dataframe
#df = pd.DataFrame(values_list, columns=['Field_1', 'Field_2', 'Field_3'])
#df = df.assign(Product=lambda x: (x['Field_1'] * x['Field_2'] * x['Field_3']))
df = pd.DataFrame(values_list, columns=['Field_1', 'Field_2', 'Field_3'],
                  index=['a', 'b', 'c', 'd', 'e', 'f', 'g'])
#axis=1 apply across columns
df = df.apply(lambda x: np.square(x) if x.name == 'd' else x, axis=1)
df['Field_1'] = df['Field_1'].apply(lambda x: np.sqrt(x))

def plus_10(x):
    return x+10
print(df)
#both apply and transform can manipulate whole dataframe
df.apply(plus_10)
df.transform(plus_10)
df['Field_1'].transform(np.sqrt)
#transform can use a list of functions
df['Field_1'].transform([np.sqrt, np.exp])
#single column
df['B_ap'] = df['Field_1'].apply(plus_10)
# The lambda equivalent
df['B_ap'] = df['Field_1'].apply(lambda x: x+10)
df['B_tr'] = df['Field_1'].transform(plus_10)
# The lambda equivalent
df['B_tr'] = df['Field_1'].transform(lambda x: x+10)
sys.getsizeof(df)

def fab(max):
    a,b = 0,1
    while a < max:
        yield a
        a, b = b, a+b
for i  in fab(20):
    print(i)

'''
A class method is a method that is bound to the class and not the object of the class.
Class method has the access to the state of the class as it takes a class parameter that points to the class and not the object instance.
A static method is also a method that is bound to the class and not the object of the class.
A static method can’t access or modify the class state.
'''
from datetime import date
  
class Person:
    def __init__(self, name, age):
        self.name = name
        self.age = age
      
    # a class method to create a Person object by birth year.
    @classmethod
    def fromBirthYear(cls, name, year):
        return cls(name, date.today().year - year)
      
    # a static method to check if a Person is adult or not.
    @staticmethod
    def isAdult(age):
        return age > 18
    
    def isAdult2(age):
        return age > 18
      
  
person1 = Person('mayank', 21)
person2 = Person.fromBirthYear('mayank', 1996)
  
print (person1.age)
print (person2.age)  
print (Person.isAdult(22))
print (Person.isAdult2(22))


import queue
import threading

q = queue.Queue()

def task(num):
    while not q.empty():                                                   # get values from threads
        print(q.get())
        print(f" Task {num} finished")
        q.task_done()                                                      #sends signal to queue for every task completed


class Thread(threading.Thread):                                            #creating thread class

    def __init__(self, num, q):
        threading.Thread.__init__(self)
        self.num = num
        self.q = q

    def run(self):
        return_value = "Working on task: " + str(self.num)
        self.q.put(return_value)
        task(self.num)


def main():
    for i in range(1, 6):
        t = Thread(i, q)                                                  #thread created
        t.daemon = True
        t.start()

    q.join()                                                              # wait for threads to finish
    print("All tasks completed")
    

print('\n'.join ("convert text to multiple lines".split(' ')))

import re
## \s white space include [ \t\n\r\f\v]
## ^ match start of a string
## $ end of string
#add exclmaing sign
    
st=st="Apple is red. Orange is orange!2 pears are yellow?"
re.split(r'[^a-zA-Z0-9\s]',st)
'!'.join (re.split(r'[`\-=~@#$%^&*()_+\[\]{};\'\\:"|<,./<>?]', st))+'!'

#Abstract base class
import abc
  
  
class MySequence(metaclass=abc.ABCMeta):
    pass

class CustomListLikeObjCls(object):
    pass
  
MySequence.register(CustomListLikeObjCls)
print(issubclass(CustomListLikeObjCls, MySequence))
  
@MySequence.register
class CustomListLikeObjCls2(object):
    pass
print(issubclass(CustomListLikeObjCls2, MySequence))

MySequence.register(list)
MySequence.register(tuple)
  
a = [1, 2, 3]
b = ('x', 'y', 'z')
  
print('List instance:', isinstance(a, MySequence))
print('Tuple instance:', isinstance(b, MySequence))
print('Object instance:', isinstance(CustomListLikeObjCls, MySequence))
print('Object instance:', isinstance(object(), MySequence))
    
from enum import Enum, auto
class Color(Enum):
    RED = auto()
    BLUE = auto()
    GREEN = auto()
list(Color)
    

df1=pd.DataFrame({'a':['A','A','B','B','C','D'],'b':[1,1,0,2,2,5]})
#to group row into a list
df1.groupby('a')['b'].apply(list).reset_index(name='new_field')
grouped = df1.groupby('a',as_index = False)
grouped_index = grouped.apply(lambda x: x.reset_index(drop = True)).reset_index()

##find divisor
lst=[14, 12, 4, 5,18,19]
num = 2
[i for i,v in enumerate(lst) if v%num==0]
even_nos = list(filter(lambda x: (x % 2 == 0), lst))

import numpy as np
 
# Declaring Range
temp = [2, 7, 5, 64, 14]
li = np.array(temp)
even_num = li[li % 2 == 0]
print(even_num)

def get_divisors(n):
    for i in range(1, int(n / 2) + 1):
        if n % i == 0:
            yield i
    yield n
def prime_factors(n):
    i = 2
    while i * i <= n:
        if n % i == 0:
            n /= i
            yield i
        else:
            i += 1

    if n > 1:
        yield n

def fibonacci_of(n):
    if n in {0, 1}:  # Base case
        return n
    return fibonacci_of(n - 1) + fibonacci_of(n - 2)  # Recursive case        

[fibonacci_of(n) for n in range(15)]

if __name__ == "__main__":
    main()     
