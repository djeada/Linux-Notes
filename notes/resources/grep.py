"""Figures for notes/grep.md."""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

LINE = "2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12"
PIECES = [
    ("^", C.gray, "start of\nthe line"),
    ("2026-12-27 07:4", C.blue, "exactly this text"),
    ("[0-9]", C.orange, "one\ndigit"),
    (".*", C.gray, "anything"),
    (" ERROR ", C.blue, "exactly\nthis"),
    (".*", C.gray, "anything"),
    ("timeout", C.blue, "exactly\nthis"),
]


def anatomy():
    """The pattern, piece by piece, above the text that each piece has matched."""
    found = re.match("".join(f"({piece})" for piece, _, _ in PIECES), LINE)
    fig, ax = plt.subplots(figsize=(9.6, 2.7))
    unit = 0.1
    gap = 5 * unit
    width = sum(len(piece) * 1.45 * unit + gap for piece, _, _ in PIECES) - gap
    x = (len(LINE) * unit - width) / 2
    for i, char in enumerate(LINE):
        ax.text((i + 0.5) * unit, 0, char, family="monospace", fontsize=9.6, ha="center", va="center", zorder=3)
    for number, (piece, colour, meaning) in enumerate(PIECES, 1):
        size = len(piece) * 1.45 * unit
        middle = x + size / 2
        for i, char in enumerate(piece.replace(" ", "\N{OPEN BOX}")):
            ax.text(
                x + (i + 0.5) * 1.45 * unit, 1.5, char, family="monospace", fontsize=14, color=colour,
                fontweight="bold", ha="center", va="center",
            )  # fmt: skip
        ax.text(middle, 1.95, meaning, fontsize=9, color=C.gray, ha="center", va="bottom", linespacing=1.2)
        start, end = found.span(number)
        ax.add_patch(
            plt.Polygon(
                [(x, 1.24), (x + size, 1.24), (max(end, start + 0.15) * unit, 0.22), (start * unit, 0.22)],
                fc=colour,
                alpha=0.16,
                lw=0,
            )
        )
        ax.add_patch(plt.Rectangle((start * unit, -0.2), (end - start) * unit, 0.42, fc=colour, alpha=0.16, lw=0))
        x += size + gap
    ax.set_xlim(-0.1, len(LINE) * unit + 0.1)
    ax.set_ylim(-0.35, 2.6)
    ax.axis("off")
    save(fig, __file__, "grep_anatomy.svg")


SPEED = r"""
python3 - <<'P'
import random
random.seed(1)
words = "order payment customer bread rye oven delivery error timeout connection accepted refused invoice cart address".split()
with open("big.log", "w") as f:
    for i in range(3_000_000):
        f.write(f"2026-12-27 08:{i // 60 % 60:02d}:{i % 60:02d} INFO  [{random.randrange(9000)}] "
                + " ".join(random.choices(words, k=5)) + f" 198.51.100.{i % 256}\n")
P
stat -c 'size,%s' big.log
cat big.log > /dev/null
TIMEFORMAT=%3R
while read -r options pattern; do
    for i in 1 2 3; do { time grep "$options" "$pattern" big.log > out.txt; } 2>&1; done | sort -n | head -1 | tr '\n' ' '
    echo "$options $pattern"
done <<'L'
-c zebra
-cF zebra
-ci zebra
-cE zebra|giraffe
-cE pay[a-z]*x[0-9]+
-cE ([a-z])\1\1
L
"""


def speed():
    lines = measure(__file__, "speed", SPEED).splitlines()
    rows = [line.split(" ", 1) for line in lines[1:]]
    fig, ax = plt.subplots(figsize=(7.6, 3.1))
    for i, (seconds, command) in enumerate(rows):
        colour = C.orange if "\\1" in command else C.blue
        ax.barh(-i, float(seconds), height=0.6, color=colour)
        ax.text(float(seconds) + 0.1, -i, f"{float(seconds):.1f} s", va="center", fontsize=10.5)
    labels = ["grep " + c.replace("-c ", "", 1).replace("-c", "-", 1) for _, c in rows]
    ax.set_yticks([-i for i in range(len(rows))], labels, family="monospace", color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.grid(visible=False)
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.set_xlim(0, max(float(s) for s, _ in rows) * 1.12)
    ax.set_title("Searching 250 MB, 3 million lines, no match")
    save(fig, __file__, "grep_speed.svg")
    return lines


BACKTRACKING = r"""
cat > evil.py <<'P'
import re, subprocess, time
def best(f, n=3):
    times = []
    for _ in range(n):
        start = time.perf_counter(); f(); times.append(time.perf_counter() - start)
    return min(times)
for n in range(8, 29, 2):
    text = "a" * n + "!"
    open("a.txt", "w").write(text + "\n")
    run = lambda how: subprocess.run(["grep", how, "^(a+)+$", "a.txt"], capture_output=True)
    print(n, best(lambda: re.search("^(a+)+$", text), 1 if n > 22 else 3), best(lambda: run("-E")), best(lambda: run("-P")),
          run("-P").returncode, sep=",")
P
python3 evil.py
"""


def backtracking():
    rows = [
        [float(v) for v in line.split(",")] for line in measure(__file__, "backtracking", BACKTRACKING).splitlines()
    ]
    n = [r[0] for r in rows]
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    ax.plot(n, [r[1] for r in rows], "o-", color=C.orange)
    ax.plot(n, [r[2] for r in rows], "o-", color=C.blue)
    ax.set_yscale("log")
    ax.set_yticks([1e-5, 1e-3, 1e-1, 10], ["10 µs", "1 ms", "0.1 s", "10 s"])
    ax.set_xticks(n)
    ax.set_xlabel("letters a before the exclamation mark")
    ax.set_title("Time to find that ^(a+)+\\$ does not match one short line")
    ax.text(21.3, 0.9, "Python", color=C.orange, fontweight="bold", ha="right")
    ax.text(26.5, 3.2e-3, "grep -E", color=C.blue, fontweight="bold", ha="center")
    save(fig, __file__, "grep_backtracking.svg")
    return rows


if __name__ == "__main__":
    anatomy()
    print(*speed(), sep="\n")
    print(*backtracking(), sep="\n")
