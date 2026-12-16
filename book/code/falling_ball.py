g = -9.8          # metres per second, per second
y = 10.0          # start 10 m up
v = 0.0           # not moving yet
dt = 0.01         # the time step, in seconds
t = 0.0

while y > 0:
    v = v + g * dt      # gravity changes the speed
    y = y + v * dt      # the speed changes the height
    t = t + dt

print("hit the ground after", round(t, 2), "seconds")
print("formula says        ", round((2 * 10.0 / 9.8) ** 0.5, 2), "seconds")
