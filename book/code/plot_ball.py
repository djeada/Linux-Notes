import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

g, y, v, dt, t = -9.8, 10.0, 0.0, 0.01, 0.0
ts, ys = [], []
while y > 0:
    v += g * dt
    y += v * dt
    t += dt
    ts.append(t)
    ys.append(y)

plt.plot(ts, ys)
plt.xlabel("time (s)")
plt.ylabel("height (m)")
plt.title("A ball dropped from 10 m")
plt.savefig("ball.png", dpi=150)
print("wrote ball.png")
