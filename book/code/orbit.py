import math

GM = 1.0                 # strength of the Sun's pull (units chosen so GM = 1)
x, y = 1.0, 0.0          # start 1 unit to the right of the Sun
vx, vy = 0.0, 1.0        # moving "up" at the speed of a circular orbit
dt = 0.001
steps = 0

while True:
    r = math.sqrt(x * x + y * y)
    ax = -GM * x / r ** 3      # gravity points at the Sun, strength 1/r^2
    ay = -GM * y / r ** 3
    vx = vx + ax * dt
    vy = vy + ay * dt
    x = x + vx * dt
    y = y + vy * dt
    steps += 1
    if steps > 10 and y >= 0 and y - vy * dt < 0:   # crossed back to the start
        break

print("one orbit took", round(steps * dt, 3), "time units")
print("theory says    ", round(2 * math.pi, 3))
