# -*- coding: utf-8 -*-

#Q1) Write a program to find the factorial of a number using recursion.
def factorial(n):
    if n == 2:
        return 2
    #if n == 0:
    # return 1
    else:
        return n * factorial(n-1)

x=int(input('Enter a number you want to find factorial value:'))
result = factorial(x)
print(f"The factorial of {x} is {result}")

#Q2) Write a program to find the square of the largest element in an array.
def find_squared_largest(arr):
    largest = arr[0]
    for i in arr:
        if i > largest:
            largest = i
    return largest**2

array = [10, 5, 8, 20, 3,9,6,32,26]
largest_squared_number = find_squared_largest(array)
print(f"The largest squared number in the list is {largest_squared_number}")

#Q3) Write a program to find the number of times a number exists in a list. return in descending order of number of occurrences a number exists.
def count_of_numbers(L):
    d = {}
    for i in L:
        if i in d:
            d[i] += 1
        else:
            d[i] = 1
    return d

list = [ 8,45,25,6, 11, 29, 42, 25, 14,42,25]
#original sequance of no.of times a number exists 
count_of_numbers = count_of_numbers(list)
print(f'general no.of occurences of a number sequence{count_of_numbers}')
#return the sequence in descending order of its occurrences
count_of_numbers_result = dict(sorted(count_of_numbers.items(), key=lambda i:i[1], 
                                      reverse=True))

from datetime import datetime
datetime.strptime("2021-08-01", "%Y-%m-%d").strftime("%d-%m-%Y")

#Q4) write a program to find a number that is prime or not prime.
def is_prime(n):
    if n<2:
        return False 
    #for i in range(2,int(x**.5+1)): #time complexity is O(sqrt(n))   
    #       if if x%i==0:
    for i in range(2,n):  #time complexity is O(n)
        if n%i==0:
            return False
    return True   #if one is True then no need to check for the other so terminates the loop
n=int(input('enter a number:'))
if is_prime(n):
    print(f'given number {n} is prime')
else:
    print(f'given number {n} is not prime')    
    
#Q5) write a program to delete duplicates and return the list without duplicates.
def delete_duplicates(arr):
    res = []
    for i in arr:
        if i not in res:
            res.append(i)
    return res

array = [1, 2, 3, 2, 1, 3, 2, 4, 5, 4]
res = delete_duplicates(array)
reverse_res=sorted(delete_duplicates(array), reverse=True)
print(f'given array is: {array}')
print(f'array without duplicates is: {res}')
print(f'array without duplicates in reverse order is:{reverse_res}')

a=[1,2,3]
b=a
c=list(a)
a.append(4)
b.append(5)

#Q6) Write a program to find the second large number in a list.
def find_second_largest_num(arr):
    if len(arr) < 2:
        return "List should have at least two elements"

    unique_arr = list(set(arr))  # Remove duplicates
    unique_arr.sort(reverse=True)   # time complexity is O(nlogn)

    if len(unique_arr)>= 2:
        return unique_arr[1] 
    else:
        "No second-largest number"

array = [2,5,9,3,8,96,25,36,45]
res = find_second_largest_num(array)
print(f"The second-largest number is: {res}")

def second_largest_number(L):
    if len(L) < 2:
        return 'list should have more than one number'
    largest = float('-inf')
    second_largest = float('-inf')
    for i in L:
        if i > largest:
            second_largest = largest
            largest=i
        elif i > second_largest and i != largest:
            second_largest = i
    return second_largest
arr = [5,36,25,89,45,17,22,35]
result_optimized = second_largest_number(arr)
print(f" The second-largest number is: {result_optimized}")

#Q9) Write a program to count the lower and upper case characters in any text or sentence.
def count_case_characters(sentence):
    upper = 0
    lower = 0

    for char in sentence:
        if char.isupper():
            upper += 1
        elif char.islower():
            lower += 1
    return upper, lower


input_txt = "Hi Welcome to the Wrold of Python programming"
upper, lower = count_case_characters(input_txt)

print(f" given sentence: {input_txt}")
print(f"Uppercase characters count: {upper}")
print(f"Lowercase characters count: {lower}")

#write matrix
def mat_func(r_in,c_in):
    matrix = []
    for row in range(r_in):    
        a = []
        # A for loop for column entries
        for column in range(c_in):   
            a.append(column)
        matrix.append(a)  
    return matrix    
# or use list comprehension
def mat_func2(r_in,c_in):
    return [[column for column in range(c_in)] for row in range(r_in)]

#map function
def function(a):
    return a*a
x = map(function, (1,2,3,4))  #x is the map object
print(list(x))
tup= (5, 7, 22, 97, 54, 62, 77, 23, 73, 61)
newtuple = tuple(map(lambda x: x+3 , tup)) 
print(newtuple)

def func(x):
    if x>=3:
        return x
y = filter(func, (1,2,3,4,5,6))  
print(y)
print(list(y))

#reduce() function applies a provided function to ‘iterables’ and returns a single value, as the name implies.
    
from functools import reduce

reduce(lambda a,b: a+b,[23,21,45,98])


#stack, last in first out


# Python code to demonstrate Implementing  
# stack using list 
stack = ["Amar", "Akbar", "Anthony","Jayden"] 
stack.append("Ram") 
stack.append("Iqbal") 
print(stack) 
  
# Removes the last item 
print(stack.pop()) 
  
print(stack) 
  
# Removes the last item 
print(stack.pop()) 
  
print(stack)
##Stack class
class Node:
    def __init__(self, value):
        self.value = value
        self.next = None

class Stack:
    # Initializing a stack.
    # Use a dummy node, which is
    # easier for handling edge cases.
    def __init__(self):
        self.head = Node("head")
        self.size = 0

    # String representation of the stack
    def __str__(self):
        cur = self.head.next
        out = ""
        while cur:
            out += str(cur.value) + "->"
            cur = cur.next
        return out[:-2]

    # Get the current size of the stack
    def getSize(self):
        return self.size

    # Check if the stack is empty
    def isEmpty(self):
        return self.size == 0

    # Get the top item of the stack
    def peek(self):

        # Sanitary check to see if we
        # are peeking an empty stack.
        if self.isEmpty():
            raise Exception("Peeking from an empty stack")
        return self.head.next.value

    # Push a value into the stack.
    def push(self, value):
        node = Node(value)
        node.next = self.head  # Make the new node point to the current head
        self.head = node  # Update the head to be the new node
        self.size += 1


    # Remove a value from the stack and return.
    def pop(self):
        if self.isEmpty():
            raise Exception("Popping from an empty stack")
        remove = self.head.next
        self.head.next = self.head.next.next
        self.size -= 1
        return remove.value
# Driver Code
if __name__ == "__main__":
    stack = Stack()
    for i in range(1, 11):
        stack.push(i)
    print(f"Stack: {stack}")

    for _ in range(1, 6):
        remove = stack.pop()
        print(f"Pop: {remove}")
    print(f"Stack: {stack}")
##End stack class
#tree recusive
class TreeNode:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None

def tree_height(node):
    if node is None:
        return 0
    else:
        left_height = tree_height(node.left)
        right_height = tree_height(node.right)
        return max(left_height, right_height) + 1

def tree_depth(node):
    if node is None:
        return 0
    else:
        left_depth = tree_depth(node.left)
        right_depth = tree_depth(node.right)
        return max(left_depth, right_depth) + 1

# Example usage:
# Create a binary tree
root = TreeNode(1)
root.left = TreeNode(2)
root.right = TreeNode(3)
root.left.left = TreeNode(4)
root.left.right = TreeNode(5)
root.right.left = TreeNode(6)
root.right.right = TreeNode(7)

# Calculate height and depth
print("Height of the tree:", tree_height(root))
print("Depth of the tree:", tree_depth(root))


#Another tree 
class Node:
    def __init__(self, data):
        self.data = data
        self.children = []
        
from collections import deque

# Function to add an edge between vertices x and y
def addEdge(x, y, adj):
    adj[x].append(y)
    adj[y].append(x)

# Function to print the parent of each node
def printParents(node, adj, parent):
    # current node is Root, thus, has no parent
    if parent == 0:
        print("{}->Root".format(node))
    else:
        print("{}->{}".format(node, parent))

    # Using DFS
    for cur in adj[node]:
        if cur != parent:
            printParents(cur, adj, node)

# Function to print the children of each node
def printChildren(Root, adj):
    # Queue for the BFS
    q = deque()
    # pushing the root
    q.append(Root)
    # visit array to keep track of nodes that have been
    # visited
    vis = [0] * len(adj)
    # BFS
    while q:
        node = q.popleft()
        vis[node] = 1
        print("{}->".format(node)),
        for cur in adj[node]:
            if vis[cur] == 0:
                print(cur),
                q.append(cur)
        print()

# Function to print the leaf nodes
def printLeafNodes(Root, adj):
    # Leaf nodes have only one edge and are not the root
    for i in range(1, len(adj)):
        if len(adj[i]) == 1 and i != Root:
            print(i),

# Function to print the degrees of each node
def printDegrees(Root, adj):
    for i in range(1, len(adj)):
        print(i, ":"),
        # Root has no parent, thus, its degree is equal to
        # the edges it is connected to
        if i == Root:
            print(len(adj[i]))
        else:
            print(len(adj[i]) - 1)

# Driver code
N = 7
Root = 1
# Adjacency list to store the tree
adj = [[] for _ in range(N + 1)]
# Creating the tree
addEdge(1, 2, adj)
addEdge(1, 3, adj)
addEdge(1, 4, adj)
addEdge(2, 5, adj)
addEdge(2, 6, adj)
addEdge(4, 7, adj)

# Printing the parents of each node
print("The parents of each node are:")
printParents(Root, adj, 0)

# Printing the children of each node
print("The children of each node are:")
printChildren(Root, adj)

# Printing the leaf nodes in the tree
print("The leaf nodes of the tree are:")
printLeafNodes(Root, adj)

# Printing the degrees of each node
print("The degrees of each node are:")
printDegrees(Root, adj)        
##End of tree        
#buggle sort
def bubbleSort(arr):
    n = len(arr)
    # optimize code, so if the array is already sorted, it doesn't need
    # to go through the entire process
    # Traverse through all array elements
    for i in range(n-1):

        # range(n) also work but outer loop will
        # repeat one time more than needed.
        # Last i elements are already in place
        swapped = False
        for j in range(0, n-i-1):

            # traverse the array from 0 to n-i-1
            # Swap if the element found is greater
            # than the next element
            if arr[j] > arr[j + 1]:
                swapped = True
                arr[j], arr[j + 1] = arr[j + 1], arr[j]

        if not swapped:
            # if we haven't needed to make a single swap, we
            # can just exit the main loop.
            return


# Driver code to test above
arr = [64, 34, 25, 12, 22, 11, 90]

bubbleSort(arr)

print("Sorted array is:")
for i in range(len(arr)):
    print("% d" % arr[i], end=" ")

