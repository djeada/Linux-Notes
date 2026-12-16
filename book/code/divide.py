def divide(a, b):
    """How many times does b fit into a, and what is left over?"""
    count = 0
    while a >= b:
        a = a - b
        count = count + 1
    return count, a


print(divide(17, 5))   # (3, 2)
print(divide(100, 7))  # (14, 2)
