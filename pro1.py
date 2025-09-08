from itertools import batched

a=int(input("enter a"))
b=int(input("enter b"))
print("after swapping")
a=a^b
b=a^b
a=a^b
print("a=",a)
print("b=",b)

