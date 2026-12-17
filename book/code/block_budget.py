# Why fixing one block at a time works: the same budget, two ways.
# A block only changes visibly once it gets more than a threshold T.

budget = 100          # what the city has this year, in "units"
blocks = 20           # distressed blocks
T = 15                # below this, nothing anyone can see happens
years = 10

# Strategy 1: spread it evenly, every year.
fixed_spread = 0
per_block = budget / blocks
for year in range(years):
    if per_block > T:
        fixed_spread += blocks
print("spread evenly:", per_block, "per block per year ->", fixed_spread, "blocks fixed")

# Strategy 2: concentrate on one block until it is done, then the next one.
fixed_concentrated = 0
remaining = 0
cost_to_fix = 60      # overshoot: finishing a block costs more than T
for year in range(years):
    remaining += budget          # unspent money carries over
    while remaining >= cost_to_fix and fixed_concentrated < blocks:
        remaining -= cost_to_fix
        fixed_concentrated += 1
print("one at a time:", fixed_concentrated, "blocks fixed, each one finished")
