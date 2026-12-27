"""Figures for notes/task_state_analysis.md."""

import sys
from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def letters():
    """The states of a task and what leads from one to the other."""
    fig, ax = plt.subplots(figsize=(8.8, 4.3))

    def box(x, y, letter, text, colour, width=1.9):
        ax.add_patch(plt.Rectangle((x, y - 0.42), width, 0.84, fc=colour, lw=0, zorder=2))
        ax.text(x + 0.27, y, letter, ha="center", va="center", color="white", fontsize=17, fontweight="bold", zorder=3)
        ax.text(x + 0.52, y, text, va="center", color="white", fontsize=10, linespacing=1.3, zorder=3)

    def arrow(start, end, text, place, ha="center", bend=0.0):
        style = {"arrowstyle": "-|>", "color": "#8a8a8a", "lw": 1.6, "connectionstyle": f"arc3,rad={bend}"}
        ax.annotate("", end, start, arrowprops=style, zorder=1)
        ax.text(*place, text, ha=ha, va="center", fontsize=9.5, color=C.ink, linespacing=1.3)

    box(3.1, 3.6, "R", "waits for\na CPU", C.blue)
    box(3.1, 1.9, "R", "runs on\na CPU", C.blue)
    box(7.3, 3.1, "S", "waits, can be\ninterrupted", C.aqua, 2.2)
    box(7.3, 1.2, "D", "waits, cannot\nbe interrupted", C.orange, 2.2)
    box(-0.6, 2.75, "T", "stopped", C.gray)
    box(3.1, 0.1, "Z", "ended", C.red)

    arrow((3.65, 3.18), (3.65, 2.32), "its turn", (3.55, 2.75), "right")
    arrow((4.45, 2.32), (4.45, 3.18), "its time is up", (4.55, 2.75), "left")
    arrow((5.0, 2.05), (7.3, 2.8), "sleeps, reads,\nwaits for a lock", (6.35, 2.12), "left")
    arrow((7.3, 3.4), (5.0, 3.75), "event or signal", (6.15, 3.82))
    arrow((5.0, 1.7), (7.3, 1.15), "needs the disk", (5.95, 1.17))
    ax.plot([9.5, 9.85, 9.85, 4.05], [1.2, 1.2, 4.4, 4.4], color="#8a8a8a", lw=1.6, zorder=1)
    arrow((4.05, 4.4), (4.05, 4.02), "the disk has answered", (8.3, 4.58))
    arrow((3.1, 2.05), (1.3, 2.6), "STOP, Ctrl+Z", (2.1, 1.98))
    arrow((1.3, 2.95), (3.1, 3.5), "CONT", (2.1, 3.5))
    arrow((4.05, 1.48), (4.05, 0.52), "exit, or killed", (3.95, 1.0), "right")
    arrow((5.0, 0.1), (6.6, 0.1), "", (0, 0))
    ax.text(6.7, 0.1, "gone, when the parent\nhas read the exit status", va="center", fontsize=9.5)
    ax.set_xlim(-0.65, 9.95)
    ax.set_ylim(-0.4, 4.75)
    ax.axis("off")
    save(fig, __file__, "task_state_letters.svg")


SETUP = (Path(__file__).resolve().parents[2] / "examples/task_state_analysis.sh").read_text(encoding="utf-8")
TRACE = r"""
sudo systemctl start app; sleep 2
cat > trace.py <<'P'
import subprocess, time
pids = subprocess.run(["pgrep", "-x", "worker"], capture_output=True, text=True).stdout.split()
seen = {pid: "" for pid in pids}
start = time.monotonic()
for i in range(12000):
    for pid in pids:
        state = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0]
        if state == "S" and "lock" in open(f"/proc/{pid}/wchan").read():
            state = "L"
        seen[pid] += state
    time.sleep(max(0, start + 0.005 * (i + 1) - time.monotonic()))
for line in seen.values():
    print(line)
P
python3 trace.py
"""


def trace():
    rows = measure(__file__, "trace", SETUP + TRACE, disks="256M").splitlines()
    return [np.array(list(row)) for row in rows[-3:]]


def timeline(rows, start=2000, count=200):
    """What each worker did in one second."""
    colours = {"R": C.blue, "D": C.orange, "L": C.aqua, "S": C.light}
    fig, ax = plt.subplots(figsize=(8.4, 3.0))
    for i, row in enumerate(rows):
        part = row[start : start + count]
        edges = np.flatnonzero(np.r_[True, part[1:] != part[:-1], True])
        for a, b in pairwise(edges):
            ax.barh(-i, (b - a) * 5, left=a * 5, height=0.7, color=colours[part[a]], lw=0)
    for x, letter, text in [
        (0, "R", "R, computes"),
        (260, "D", "D, reads from the disk"),
        (640, "L", "S, waits for the lock"),
    ]:
        ax.add_patch(plt.Rectangle((x, 0.62), 22, 0.24, fc=colours[letter], lw=0))
        ax.text(x + 32, 0.74, text, va="center", fontsize=10)
    ax.set_yticks([0, -1, -2], ["worker 1", "worker 2", "worker 3"], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, count * 5)
    ax.set_ylim(-2.45, 1.0)
    ax.set_xlabel("milliseconds")
    ax.grid(visible=False)
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "task_state_timeline.svg")


def samples(rows):
    """How the measured share of D approaches the true one."""
    everything = np.concatenate(rows)
    share = np.mean(everything == "D")
    rng = np.random.default_rng(1)
    n = np.logspace(1, 3.7, 200)
    spread = 2 * np.sqrt(share * (1 - share) / n)
    fig, ax = plt.subplots(figsize=(7.2, 3.7))
    ax.fill_between(n, 100 * (share - spread), 100 * (share + spread), color=C.blue, alpha=0.13, lw=0)
    ax.axhline(100 * share, color=C.blue, lw=1.5)
    for size in [10, 20, 50, 100, 200, 500, 1000, 2000, 5000]:
        found = [100 * np.mean(rng.choice(everything, size) == "D") for _ in range(12)]
        ax.scatter([size] * 12, found, color=C.orange, s=16, zorder=3, lw=0)
    ax.set_xscale("log")
    ax.set_xticks([10, 100, 1000], ["10", "100", "1000"])
    ax.set_yticks([0, 20, 40, 60, 80], ["0", "20 %", "40 %", "60 %", "80 %"])
    ax.set_xlim(8, 6000)
    ax.set_ylim(0, 80)
    ax.set_xlabel("number of samples")
    ax.set_title("Share of D among the samples")
    ax.text(900, 100 * share + 9, r"within $2\sigma$", color=C.blue, ha="center")
    save(fig, __file__, "task_state_samples.svg")
    return share


if __name__ == "__main__":
    letters()
    seen = trace()
    print([{letter: round(float(np.mean(row == letter)), 3) for letter in "RDLS"} for row in seen])
    timeline(seen)
    print(samples(seen))
