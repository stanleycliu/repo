# -*- coding: utf-8 -*-
"""
Created on Tue May  5 17:09:25 2020

@author: chliu
"""
import numpy as np
import matplotlib.pyplot as plt

def my_func(x):
    return 3*(x+4)**0.5-2*(x-4)**0.5

x = np.linspace(0, 5,101)
x2 = np.linspace(0, 5,101)
m=1
a=10
b=2
c=-10
y1=3*(x+4)**0.5
y1= x**0.5
y2=log(x)
y3=1/x
#y1=m*x**3+a*x*x+b*x+c
#y2=a*x*x+b*x+c

##start to plot
fig, axs = plt.subplots(2)
fig.suptitle('Vertically stacked subplots')
axs[0].plot(x, y1,'ro',x, y2,'g-.')
axs[0].grid()
axs[1].plot(x, y3)
plt.grid()
plt.show()

axs[0].plot(x, y1)
axs[0].grid()
axs[0].plot(x, y2)
plt.grid()
plt.show()
from scipy.optimize import fsolve
z=fsolve(my_func,[4])
##Another way to plot
plt.suptitle('Horizontally stacked subplots')
plt.subplot(1,2,1)
plt.plot(x,y1)
plt.xlim(-10,5)
plt.ylim(-20,200)
plt.subplot(1,2,2)
plt.plot(x,y2)
plt.grid()
plt.show()
##Same graph 
plt.plot(x, y1)
plt.plot(x, y2)
plt.grid()

plt.figure(figsize=(5,8))
plt.plot(x, np.sin(x), lw=2, color='r', marker='o', mec='k', mfc='b')

plt.xlabel('x data', fontsize=12, fontweight='bold')
plt.ylabel('y data', fontsize=12, fontstyle='italic', color='b')

# set all font properties
fig = plt.gcf()
for o in  fig.findobj(lambda x:hasattr(x, 'set_fontname')
                      or hasattr(x, 'set_fontweight')
                      or hasattr(x, 'set_fontsize')):
    o.set_fontname('Arial')
    o.set_fontweight('bold')
    o.set_fontsize(14)

# make anything you can set linewidth to be lw=2
def myfunc(x):
    return hasattr(x, 'set_linewidth')

for o in  fig.findobj(myfunc):
    o.set_linewidth(2)
plt.tight_layout() # auto-adjust position of axes to fit figure.

#Show scatter and line plot 
# Artist module: The containers that you will use to plot your data, 
#such as Axis, Axes and Figure, and other graphical objects such as 
#text, patches, etc. are types of Artists.  
#matplotlib.pyplot module provides an interface that allows you to implicitly 
#and automatically create figures and axes to achieve the desired plot.  
#pylab bulk imports pyplot and the numpy library and was generally recommended
#when you were working with arrays, doing mathematics interactively and wanted 
#access to plotting features.
fig = plt.figure()#plt.figure(figsize=(20,10))
ax = fig.add_subplot(111)
ax.plot([1, 2, 3, 4], [10, 20, 25, 30], color='lightblue', linewidth=3)
ax.scatter([0.3, 3.8, 1.2, 2.5], [11, 25, 9, 26], color='darkgreen', marker='^')
ax.set_xlim(0.5, 4.5)
plt.show()

plt.plot([1, 2, 3, 4], [10, 20, 25, 30], color='lightblue', linewidth=3)
plt.scatter([0.3, 3.8, 1.2, 2.5], [11, 25, 9, 26], color='darkgreen', marker='^')
plt.xlim(0.5, 4.5)
plt.show()
#two y-axis
fig = plt.figure()
ax1 = fig.add_subplot(111)
ax1.plot(x, y1)
ax1.set_ylabel('y1')

ax2 = ax1.twinx() #Create a twin Axes sharing the xaxis
ax2.plot(x, y2, 'r-')
ax2.set_ylabel('y2', color='r')
for tl in ax2.get_yticklabels():
    tl.set_color('r')
    
###################
# x-axis values 
x = [1,2,3,4,5,6,7,8,9,10] 
# y-axis values 
y = [2,4,5,7,6,8,9,11,12,12] 
  
# plotting points as a scatter plot 
plt.scatter(x, y, label= "stars", color= "green",  
            marker= "*", s=30) 
  
# x-axis label 
plt.xlabel('x - axis') 
# frequency label 
plt.ylabel('y - axis') 
# plot title 
plt.title('My scatter plot!') 
# showing legend 
plt.legend() 
  
# function to show the plot 
plt.show() 

x = [1,2,3,4,5,6] 
# corresponding y axis values 
y = [2,4,1,5,2,6] 
  
# plotting the points  
plt.plot(x, y, color='green', linestyle='dashed', linewidth = 3, 
         marker='o', markerfacecolor='blue', markersize=12)   
# setting x and y axis range 
plt.ylim(1,8) 
plt.xlim(1,8) 
  
# naming the x axis 
plt.xlabel('x - axis') 
plt.ylabel('y - axis')   
# giving a title to my graph 
plt.title('Some cool customizations!')   

plt.show() 

#Simple barchart example
students = ['Jayden', 'Ashley', 'Michael', 'John', 'Emma', 'Sarah']
#y_pos = np.arange(len(objects))
score = [10,10,6,8,7,5]

plt.bar(students, score, align='center',width=0.5, color='lightblue',alpha=0.5)
#plt.plot(students,score)
plt.title('Student Performane')
plt.show()

#example to show legend
x = np.linspace(-2, 2, 101)
#a = b = np.arange(0, 3, .02)
#c = np.exp(a)
#d = c[::-1]
y1=x**3
y2=x**2
y3=x
y=y1+y2+y3
# Create plots with pre-defined labels.
fig, ax = plt.subplots()
ax.plot(x, y1, 'k--', label='Simple Cubic')
ax.plot(x, y2, 'k:', label='Simple Quadratic')
ax.plot(x, y3, 'b-', label='linear')
ax.plot(x, y, 'k', linewidth = 3,color='green',label='Total')
legend = ax.legend(loc='upper center', shadow=True, fontsize='medium')
# Put a nicer background color on the legend.
legend.get_frame().set_facecolor('C0')
plt.show()

###################
x1 = [date2num(dt.datetime(2021, 1, 15, 1, 1, 1)), date2num(dt.datetime(2021, 1, 15, 9, 1, 1))]

y1 = [6, 2]

x2 = [ date2num(dt.datetime(2021, 1, 15, 2, 1, 1)),
    date2num(dt.datetime(2021, 1, 15, 4, 1, 1)),
    date2num(dt.datetime(2021, 1, 15, 6, 1, 1)),
    date2num(dt.datetime(2021, 1, 15, 8, 1, 1)),
    date2num(dt.datetime(2021, 1, 15, 10, 1, 1))
]

y2 = [3, 6, 5, 4, 1]
fig, ax = plt.subplots()
ax.plot_date(x1, y1, 'o--')
ax.plot_date(x2, y2, 'o:')
ax.grid()
plt.show()


'''basic subplot using axes
plt.style.use("ggplot")
fig = plt.figure()
ax1 = fig.add_subplot(131)
ax2 = fig.add_subplot(132)
ax3 = fig.add_subplot(133)
ax1.plot([1, 2, 3, 4], [10, 20, 25, 30], color='lightblue', linewidth=3)
ax1.scatter([0.3, 3.8, 1.2, 2.5], [11, 25, 9, 26], color='darkgreen', marker='^')
ax1.set_xlim(0.5, 4.5)
ax2.barh([0.5,1,2.5],[0,1,2])
ax2.axhline(0.45)
ax3.scatter(np.linspace(0, 1, 5), np.linspace(0, 5, 5))
ax1.set(title="Subplot1", xlabel="x", ylabel="y")
ax3.set(title="Subplot3", xlabel="x", ylabel="y")
plt.legend('Test plot')
fig.suptitle('Test 3 subplot')
plt.show()

plt.savefig("foo.png", transparent=True)
pp = PdfPages('multipage.pdf')
pp.savefig()
pp.close()
'''

'''
# plotting a histogram 
plt.hist(ages, bins, range, color = 'green', 
        histtype = 'bar', rwidth = 0.8) 
  
# x-axis label 
plt.xlabel('age') 
# frequency label 
plt.ylabel('No. of people') 
# plot title 
plt.title('My histogram') 
  
# function to show the plot 
plt.show() 
'''