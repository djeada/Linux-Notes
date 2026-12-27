"""Figures for notes/performance_monitoring.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

LOAD = r"""
sudo mkfs.ext4 -q /dev/vdb; sudo mount /dev/vdb /mnt; sudo chown ada: /mnt
cpu() { awk '/^cpu /{print $5, $2+$3+$4+$5+$6+$7+$8}' /proc/stat; }
sleep 20
start=$SECONDS
sudo fsfreeze -f /mnt
for i in 1 2 3 4; do echo x > /mnt/$i & done
old=($(cpu))
for i in $(seq 43); do
    if [ $i = 31 ]; then sudo fsfreeze -u /mnt; fi
    sleep 5
    new=($(cpu))
    read one five fifteen rest < /proc/loadavg
    echo "$((SECONDS - start)),$one,$five,$fifteen,$((100 - 100 * (new[0] - old[0]) / (new[1] - old[1])))"
    old=(${new[@]})
done
"""


def load():
    """Four tasks that wait for a frozen disk for two and a half minutes."""
    lines = measure(__file__, "load", LOAD, disks="256M").splitlines()
    rows = np.array([[float(v) for v in line.split(",")] for line in lines if line.count(",") == 4])
    t = np.linspace(0, rows[-1, 0], 500)
    end = 150
    fig, (ax, low) = plt.subplots(2, 1, figsize=(7.4, 4.9), sharex=True, height_ratios=[4, 1.1])
    ax.step([0, 0, end, end, t[-1]], [0, 4, 4, 0, 0], color=C.gray, ls="--", lw=1.4)
    names = [
        (1, C.orange, "1 minute", 48, 2.75),
        (2, C.blue, "5 minutes", 105, 1.5),
        (3, C.aqua, "15 minutes", 105, 0.12),
    ]
    for (column, colour, name, x, y), minutes in zip(names, (1, 5, 15)):
        tau = 60 * minutes
        up = 4 * (1 - np.exp(-t / tau))
        ax.plot(t, np.where(t < end, up, 4 * (1 - np.exp(-end / tau)) * np.exp(-(t - end) / tau)), color=colour, lw=1.6)
        ax.scatter(rows[:, 0], rows[:, column], color=colour, s=16, zorder=3, lw=0)
        ax.text(x, y, name, color=colour, ha="right" if minutes == 1 else "center", va="center")
    ax.text(75, 4.12, "tasks that wait", color=C.gray, ha="center")
    ax.set_ylim(0, 4.6)
    ax.set_title("Load average")
    low.plot(rows[:, 0], rows[:, 4], color=C.violet)
    low.set_ylim(0, 100)
    low.set_yticks([0, 100], ["0", "100 %"])
    low.set_title("CPU usage")
    low.set_xticks([0, 60, 120, 180], ["0", "1", "2", "3"])
    low.set_xlabel("minutes")
    low.set_xlim(0, rows[-1, 0] + 2)
    fig.align_ylabels()
    fig.subplots_adjust(hspace=0.45)
    save(fig, __file__, "performance_load.svg")
    return rows


QUEUE = r"""
cat > queue.py <<'P'
import os, random, sys, time
os.sched_setaffinity(0, {1})
os.sched_setscheduler(0, os.SCHED_FIFO, os.sched_param(5))
SERVICE = 0.001
for busy, seconds in (0.1, 3), (0.3, 4), (0.5, 4), (0.7, 5), (0.8, 6), (0.9, 8):
    random.seed(7)
    now, finish, waits, work = time.monotonic, 0, [], 0.0
    arrival = now() + 0.05
    first = arrival
    while arrival < first + seconds:
        while now() < arrival:
            time.sleep(max(0, arrival - now() - 0.0001))
        need = random.expovariate(1 / SERVICE)
        begin = now()
        while now() - begin < need: pass
        waits.append(now() - arrival)
        work += need
        arrival += random.expovariate(busy / SERVICE)
    print(work / (now() - first), 1000 * sum(waits) / len(waits), len(waits), sep=",")
P
echo -1 | sudo tee /proc/sys/kernel/sched_rt_runtime_us > /dev/null
sudo python3 queue.py
"""


def queue():
    """Mean time to answer a request against the usage of the CPU."""
    rows = [[float(v) for v in line.split(",")] for line in measure(__file__, "queue", QUEUE).splitlines()]
    x = np.linspace(0, 0.955, 300)
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(100 * x, 1 / (1 - x), color=C.blue)
    ax.scatter([100 * r[0] for r in rows], [r[1] for r in rows], color=C.orange, zorder=3, s=55)
    ax.axhline(1, color=C.gray, ls="--", lw=1.3)
    ax.text(99, 1.35, "the work itself: 1 ms", color=C.gray, ha="right", fontsize=10)
    ax.text(70, 5.5, r"$\frac{1\ \mathrm{ms}}{1-\rho}$", color=C.blue, ha="center", fontsize=17)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 17)
    ax.set_xticks([0, 20, 40, 60, 80, 100], ["0", "20 %", "40 %", "60 %", "80 %", "100 %"])
    ax.set_xlabel(r"usage $\rho$ of the CPU")
    ax.set_title("Milliseconds until a request is answered")
    save(fig, __file__, "performance_queue.svg")
    return rows


CLIFF = r"""
sudo fallocate -l 1G /swapfile; sudo chmod 600 /swapfile; sudo mkswap -q /swapfile; sudo swapon /swapfile
cat > touch.c <<'P'
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(int argc, char **argv) {
  size_t pages = strtoul(argv[1], 0, 10) * 256, n = 200000;
  char *memory = malloc(pages * 4096);
  for (size_t i = 0; i < pages; i++) memory[i * 4096] = 1;
  struct timespec a, b;
  unsigned long x = 88172645463325252ul, sum = 0;
  clock_gettime(CLOCK_MONOTONIC, &a);
  size_t done = 0;
  do {
    for (int k = 0; k < 64; k++, done++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; sum += memory[(x % pages) * 4096]++; }
    clock_gettime(CLOCK_MONOTONIC, &b);
  } while (done < n * 5 && b.tv_sec - a.tv_sec < 2);
  printf("%s,%.1f\n", argv[1], ((b.tv_sec - a.tv_sec) * 1e9 + b.tv_nsec - a.tv_nsec) / done + (sum == 1));
}
P
gcc -O1 touch.c -o touch
for size in 50 100 150 180 190 200 210 220 250 300 400; do
    sudo systemd-run -q --pipe --wait -p MemoryMax=200M $PWD/touch $size
done
"""


def cliff():
    """Time to touch a random page of memory when only 200 MB are allowed to be in RAM."""
    lines = measure(__file__, "cliff", CLIFF).splitlines()
    rows = [[float(v) for v in line.split(",")] for line in lines if line.count(",") == 1]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.axvspan(200, 420, color=C.orange, alpha=0.08, lw=0)
    x = np.linspace(200.05, 420, 2000)
    ax.plot(x, 15 + (1 - 200 / x) * 23000, color=C.orange, zorder=1)
    ax.plot([30, 200], [15, 15], color=C.orange, zorder=1)
    ax.plot(*zip(*rows), color=C.blue, marker="o", ls="none", zorder=3)
    ax.axvline(200, color=C.gray, ls="--", lw=1.3)
    ax.set_yscale("log")
    ax.set_xlim(30, 420)
    ax.set_xlabel("memory that the program uses, in MB (200 MB are allowed)")
    ax.set_title("Time to touch one random page")
    ax.set_yticks([1e1, 1e2, 1e3, 1e4, 1e5], ["10 ns", "100 ns", "1 µs", "10 µs", "100 µs"])
    ax.set_ylim(5, 5e5)
    ax.text(115, 1e5, "fits into the memory", ha="center")
    ax.text(310, 20, "part of it is in the swap", ha="center")
    save(fig, __file__, "performance_swap.svg")
    return rows


if __name__ == "__main__":
    print(load())
    print(queue())
    print(cliff())
