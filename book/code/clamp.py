def clamp(x, lo, hi):
    assert lo <= hi, "precondition: the range must make sense"
    r = min(max(x, lo), hi)
    assert lo <= r <= hi, "postcondition: result is inside the range"
    return r


print(clamp(50, 0, 10))   # 10
print(clamp(5, 0, 10))    # 5
print(clamp(-3, 0, 10))   # 0
