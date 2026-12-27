"""Figures for notes/pipe_and_redirect.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, text, colour, width, height=0.62, filled=True, size=10.5, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour, style="-", bend=0.0):
    ax.annotate(
        "", end, start, zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.9, "ls": style, "connectionstyle": f"arc3,rad={bend}"},
    )  # fmt: skip


def streams():
    """One program on a terminal, and the same program in a pipeline."""
    fig, ax = plt.subplots(figsize=(8.6, 4.3))
    ax.text(0, 5.35, "grep on a terminal", fontweight="bold", fontsize=11.5)
    box(ax, 0, 4.2, "keyboard", C.gray, 1.5, filled=False)
    box(ax, 3.1, 4.2, "grep", C.blue, 1.5, 1.3, family="monospace")
    box(ax, 6.3, 4.2, "screen", C.gray, 1.5, 1.3, filled=False)
    arrow(ax, (1.5, 4.2), (3.1, 4.2), C.gray)
    arrow(ax, (4.6, 4.5), (6.3, 4.5), C.blue)
    arrow(ax, (4.6, 3.9), (6.3, 3.9), C.red)
    ax.text(3.0, 4.3, "0", ha="right", color=C.gray, fontweight="bold")
    ax.text(4.7, 4.6, "1  output", color=C.blue, fontweight="bold")
    ax.text(4.7, 3.55, "2  errors", color=C.red, fontweight="bold")

    ax.text(0, 2.55, "grep 500 < access.log | sort > broken.txt", fontweight="bold", fontsize=11, family="monospace")
    box(ax, 0, 1.4, "access.log", C.gray, 1.5, filled=False)
    box(ax, 2.35, 1.4, "grep", C.blue, 1.3, 0.8, family="monospace")
    box(ax, 4.6, 1.4, "sort", C.blue, 1.3, 0.8, family="monospace")
    box(ax, 7.0, 1.4, "broken.txt", C.gray, 1.5, filled=False)
    box(ax, 7.0, 0.1, "screen", C.gray, 1.5, filled=False)
    arrow(ax, (1.5, 1.4), (2.35, 1.4), C.gray)
    arrow(ax, (3.65, 1.4), (4.6, 1.4), C.blue)
    arrow(ax, (5.9, 1.4), (7.0, 1.4), C.blue)
    ax.plot([3.0, 3.0], [1.0, 0.1], color=C.red, lw=1.9, zorder=1)
    ax.plot([5.25, 5.25], [1.0, 0.1], color=C.red, lw=1.9, zorder=1)
    arrow(ax, (3.0, 0.1), (7.0, 0.1), C.red)
    for x, y, text, colour in [
        (2.25, 1.52, "0", C.gray), (3.72, 1.52, "1", C.blue), (4.5, 1.52, "0", C.blue), (5.97, 1.52, "1", C.blue),
        (3.08, 0.72, "2", C.red), (5.33, 0.72, "2", C.red),
    ]:  # fmt: skip
        ax.text(x, y, text, color=colour, fontweight="bold", ha="right" if text == "0" else "left")
    ax.text(4.13, 1.62, "pipe", ha="center", color=C.gray, fontsize=9.5)
    ax.set_xlim(-0.05, 8.6)
    ax.set_ylim(-0.35, 5.7)
    ax.axis("off")
    save(fig, __file__, "pipes_streams.svg")


def order():
    """What the descriptors 1 and 2 point to after each redirection."""
    fig, axes = plt.subplots(2, 1, figsize=(8.6, 4.5))
    cases = [
        ("> out.txt 2>&1", ["at the start", "> out.txt", "2>&1"],
         [("terminal", "terminal"), ("out.txt", "terminal"), ("out.txt", "out.txt")], "both are in the file"),
        ("2>&1 > out.txt", ["at the start", "2>&1", "> out.txt"],
         [("terminal", "terminal"), ("terminal", "terminal"), ("out.txt", "terminal")], "errors stay on the terminal"),
    ]  # fmt: skip
    for ax, (title, steps, states, result) in zip(axes, cases, strict=True):
        ax.text(0, 3.05, title, fontweight="bold", fontsize=11.5, family="monospace")
        for i, (step, state) in enumerate(zip(steps, states, strict=True)):
            x = 2.75 * i
            ax.text(x, 2.35, step, fontsize=10.5, color=C.gray, family=None if i == 0 else "monospace")
            for row, (number, target) in enumerate(zip("12", state, strict=True)):
                y = 1.65 - 0.75 * row
                changed = i > 0 and states[i - 1][row] != target
                box(ax, x, y, number, C.blue if number == "1" else C.red, 0.42, 0.55)
                box(ax, x + 0.42, y, target, C.orange if changed else C.light, 1.45, 0.55, filled=changed)
            if i < 2:
                arrow(ax, (x + 2.05, 1.28), (x + 2.6, 1.28), C.gray)
        ax.text(7.6, 1.28, result.replace(" on", "\non").replace(" in", "\nin"), va="center", fontsize=11)
        ax.set_xlim(-0.05, 9.4)
        ax.set_ylim(0.4, 3.4)
        ax.axis("off")
    fig.subplots_adjust(hspace=0.15)
    save(fig, __file__, "pipes_order.svg")


FULL = r"""
cat > writer.py <<'P'
import os, sys, time
start = float(sys.argv[1])
written = 0
with open("writer.csv", "w") as log:
    for _ in range(256):
        written += os.write(1, b"x" * 1024)
        log.write(f"write,{time.monotonic() - start:.5f},{written}\n")
P
cat > reader.py <<'P'
import os, sys, time
start = float(sys.argv[1])
read = 0
with open("reader.csv", "w") as log:
    time.sleep(max(0, start + 0.3 - time.monotonic()))
    while data := os.read(0, 1024):
        read += len(data)
        log.write(f"read,{time.monotonic() - start:.5f},{read}\n")
        time.sleep(0.004)
P
start=$(python3 -c 'import time; print(time.monotonic() + 0.2)')
python3 writer.py $start | python3 reader.py $start
cat writer.csv reader.csv
"""


def full():
    rows = [line.split(",") for line in measure(__file__, "full", FULL).splitlines()]
    data = {
        kind: ([float(t) for k, t, _ in rows if k == kind], [int(n) / 1024 for k, _, n in rows if k == kind])
        for kind in ("write", "read")
    }
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    first = data["write"][0][0]
    ax.step([t - first for t in data["write"][0]], data["write"][1], where="post", color=C.blue)
    ax.step([t - first for t in data["read"][0]], data["read"][1], where="post", color=C.orange)
    begin = data["read"][0][0] - first
    ax.annotate(
        "64 kB, and the writer\nhas to wait", (begin * 0.45, 65), (0.01, 128), fontsize=10.5, color=C.ink,
        arrowprops={"arrowstyle": "->", "color": C.gray},
    )  # fmt: skip
    now = 0.9
    levels = [max(n for t, n in zip(*data[kind], strict=True) if t - first <= now) for kind in ("read", "write")]
    ax.annotate("", (now, levels[1]), (now, levels[0]), arrowprops={"arrowstyle": "<->", "color": C.gray})
    ax.text(now + 0.02, sum(levels) / 2 + 13, "in the\npipe", fontsize=10, color=C.gray, va="center")
    ax.text(0.88, 190, "written", color=C.blue, fontweight="bold", ha="right")
    ax.text(1.17, 134, "read", color=C.orange, fontweight="bold")
    ax.set_xlabel("time in seconds")
    ax.set_ylabel("kB so far")
    ax.set_title("A fast writer and a slow reader")
    ax.set_xlim(-0.02, 1.42)
    ax.set_ylim(0, 270)
    ax.set_yticks([0, 64, 128, 192, 256])
    save(fig, __file__, "pipes_full.svg")
    return begin, levels


BUFFERING = r"""
cat > writer.py <<'P'
import time
for i in range(250):
    print(f"{i:4d} {time.monotonic():.3f} request from 198.51.100.7 for /bread.html, status 200, 8204 B", flush=True)
    time.sleep(0.02)
P
cat > reader.py <<'P'
import sys, time
start = None
for line in iter(sys.stdin.readline, ""):
    number, sent = line.split()[:2]
    start = start or float(sent)
    print(sys.argv[1], number, f"{time.monotonic() - start:.3f}", sep=",")
P
python3 writer.py | grep request | python3 reader.py block > block.csv &
python3 writer.py | grep --line-buffered request | python3 reader.py line > line.csv
wait
cat block.csv line.csv
"""


def buffering():
    rows = [line.split(",") for line in measure(__file__, "buffering", BUFFERING).splitlines()]
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    for kind, colour in [("line", C.blue), ("block", C.orange)]:
        points = [(float(t), int(n)) for k, n, t in rows if k == kind]
        ax.scatter(*zip(*points, strict=True), s=9, color=colour)
    ax.text(1.55, 118, "grep --line-buffered", color=C.blue, fontweight="bold", ha="right")
    ax.text(3.3, 60, "grep", color=C.orange, fontweight="bold")
    ax.set_xlabel("when the next program gets the line, in seconds")
    ax.set_ylabel("number of the line")
    ax.set_title("Fifty lines a second go through grep into a pipe")
    save(fig, __file__, "pipes_buffering.svg")
    return points[0], points[60]


if __name__ == "__main__":
    streams()
    order()
    print(full())
    print(buffering())
