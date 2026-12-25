class Node:
    def __init__(self, data):
        self.data = data
        self.next = None
# Create nodes
node1 = Node(1)
node2 = Node(2)
node3 = Node(3)

# Link the nodes
node1.next = node2
node2.next = node3

# Access the next node
print(node1.next.data)
print(node2.next.data)
##Q: 21. Merge Two Sorted Lists
"""
for example,
Input: list1 = [1,2,4], list2 = [1,3,4]
Output: [1,1,2,3,4,4]
"""
"""Solution
Approach 1: Recursion
Intuition

We can recursively define the result of a merge operation on two lists as
the following (avoiding the corner case logic surrounding empty lists):

{ 
list1[0]+merge(list1[1:],list2)
list2[0]+merge(list1,list2[1:])
list1[0]<list2[0]
otherwise
Namely, the smaller of the two lists' heads plus the result of a merge on
the rest of the elements.
"""
class Solution:
    def mergeTwoLists(self, l1, l2):
        if l1 is None:
            return l2
        elif l2 is None:
            return l1
        elif l1.val < l2.val:
            l1.next = self.mergeTwoLists(l1.next, l2)
            return l1
        else:
            l2.next = self.mergeTwoLists(l1, l2.next)
            return l2
        
"""
Questoin: remove duplicates from sorted list
"""        
class Solution:
    def removeDuplicates(self, nums: List[int]) -> int:
        size = len(nums)
        insertIndex = 1
        for i in range(1, size):
            # Found unique element
            if nums[i - 1] != nums[i]:
                # Updating insertIndex in our main array
                nums[insertIndex] = nums[i]
                # Incrementing insertIndex count by 1
                insertIndex = insertIndex + 1
        return insertIndex