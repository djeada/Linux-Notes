def long_division(a, b):
    """Divide a by b the way you do it on paper, one digit at a time.
    Returns (quotient, remainder). Uses no / or // anywhere."""
    quotient = ""
    carry = 0
    for digit in str(a):
        carry = carry * 10 + int(digit)   # bring down the next digit
        count = 0
        while carry >= b:                 # how many times does b fit?
            carry = carry - b
            count = count + 1
        quotient = quotient + str(count)
    return int(quotient), carry


q, r = long_division(1234, 7)
print(q, r)                      # 176 2
assert q * 7 + r == 1234         # the check: it must put 1234 back together

for a in range(0, 500):
    for b in range(1, 20):
        q, r = long_division(a, b)
        assert q * b + r == a and 0 <= r < b
print("all checks passed")
