import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

def my_func(x):
    return 3*(x+4)**0.5-2*(x-4)**0.5

x = np.linspace(-5, 5,101)
print('The value of x is:')
print(x)
#x2 = np.linspace(-5, 5,101)
#m, a, b, c =1, 10, 2, -10
#y1=3*(x+4)**0.5
y1= -x +5
y2= -3*x + 7
#y3=1/x
fig, axs = plt.subplots()
fig.suptitle('Two linear equations')
plt.plot(x, y1,'r' ,label="y=-x+5")
plt.plot(x, y2,'g-',label="y=-3x+7")
#axs.grid()
#axs[1].plot(x, y3)
x_spacing_minor = 1
y_spacing_minor = 1
axs.xaxis.set_major_locator(MultipleLocator(x_spacing_minor))
axs.grid(which='major',color = 'grey', linestyle = '--', linewidth = 0.5)
#axs.minorticks_on()
#plt.grid(color = 'grey', linestyle = '--', linewidth = 0.5)
plt.legend()
plt.show()

