"""Figures for notes/sed_and_awk.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, text, colour, width, height=0.62, filled=True, size=10.5, family="monospace", ink=C.ink):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.5, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else ink, linespacing=1.35,
    )  # fmt: skip


def arrow(ax, start, end, colour=C.gray, style="-", bend=0.0):
    ax.annotate(
        "", end, start, zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.7, "ls": style, "connectionstyle": f"arc3,rad={bend}"},
    )  # fmt: skip


def cycle():
    """sed 's/rye/spelt/; /Mia/d' for four short lines."""
    lines = ["Ben rye 2", "Mia wheat 1", "Ben rolls 12", "Zoe rye 1"]
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    columns = [(0, "read a line"), (2.5, "s/rye/spelt/"), (5.0, "/Mia/d"), (7.5, "print")]
    for x, title in columns:
        mono = "/" in title
        ax.text(x + 0.95, 4.0, title, ha="center", fontsize=11, fontweight="bold", family="monospace" if mono else None)
    for i, line in enumerate(lines):
        y = 3.2 - 0.85 * i
        after = line.replace("rye", "spelt")
        box(ax, 0, y, line, C.gray, 1.9, filled=False)
        box(ax, 2.5, y, after, C.orange if after != line else C.light, 1.9, filled=after != line)
        arrow(ax, (1.9, y), (2.5, y))
        arrow(ax, (4.4, y), (5.0, y))
        if "Mia" in line:
            box(ax, 5.0, y, "deleted", C.red, 1.9, filled=False, family=None, ink=C.red)
        else:
            box(ax, 5.0, y, after, C.light, 1.9, filled=False)
            arrow(ax, (6.9, y), (7.5, y))
            box(ax, 7.5, y, after, C.blue, 1.9)
    ax.set_xlim(-0.05, 9.45)
    ax.set_ylim(0.2, 4.35)
    ax.axis("off")
    save(fig, __file__, "sed_awk_cycle.svg")


def hold():
    """sed -n '1!G; h; $p' for three lines, computed step by step."""
    lines = ["rye", "wheat", "cake"]
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    hold_space = ""
    for i, line in enumerate(lines):
        x = 3.15 * i
        pattern = line if i == 0 else line + "\n" + hold_space
        ax.text(x + 1.2, 4.3, f"line {i + 1}", ha="center", fontweight="bold", fontsize=11.5)
        step = "" if i == 0 else "G"
        ax.text(x + 1.2, 3.85, "pattern space", ha="center", color=C.gray, fontsize=10)
        for k in range(3):
            text = (pattern.split("\n") + ["", ""])[k]
            new = k == 0
            y = 3.4 - 0.48 * k
            box(ax, x + 0.4, y, text, C.orange if new else (C.blue if text else C.light), 1.6, 0.48, filled=bool(text))
        if step:
            ax.text(x + 0.3, 2.68, "G", ha="right", va="center", family="monospace", fontweight="bold", color=C.blue)
        ax.text(x + 1.2, -0.12, "hold space", ha="center", color=C.gray, fontsize=10)
        hold_space = pattern
        for k in range(3):
            text = (hold_space.split("\n") + ["", ""])[k]
            box(ax, x + 0.4, 1.4 - 0.48 * k, text, C.violet if text else C.light, 1.6, 0.48, filled=bool(text))
        arrow(ax, (x + 1.2, 2.2), (x + 1.2, 1.64), C.violet)
        ax.text(x + 1.32, 1.92, "h", va="center", family="monospace", fontweight="bold", color=C.violet)
        if i < 2:
            arrow(ax, (x + 2.0, 1.16), (x + 3.55, 2.68), C.blue, "--", 0.12)
    ax.text(8.45, 2.92, "$p", family="monospace", fontweight="bold", color=C.ink, va="center")
    ax.text(8.45, 2.5, "prints\nthis", fontsize=10, color=C.ink, va="center")
    ax.set_xlim(0, 9.1)
    ax.set_ylim(-0.25, 4.6)
    ax.axis("off")
    save(fig, __file__, "sed_awk_hold.svg")


def fields():
    """What awk '$2 == "Ben" { print $3, $4 * $5 }' does with one line."""
    record = "2026-12-22 Ben      rolls     12  0.45"
    values = record.split()
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    ax.text(0, 4.25, record, family="monospace", fontsize=12.5)
    ax.text(5.6, 4.25, "$0, the record", color=C.gray, fontsize=10.5)
    widths = [2.0, 1.2, 1.2, 1.0, 1.0]
    x, middles = 0, []
    for i, (value, width) in enumerate(zip(values, widths, strict=True), 1):
        used = {2: C.orange, 3: C.blue, 4: C.blue, 5: C.blue}.get(i, C.gray)
        ax.text(
            x + width / 2, 3.62, f"${i}", ha="center", family="monospace", color=used, fontweight="bold", fontsize=11
        )
        box(ax, x, 3.1, value, used, width, 0.6, filled=i > 1)
        middles.append(x + width / 2)
        x += width + 0.2
    ax.text(x + 0.1, 3.1, "NF = 5", va="center", family="monospace", color=C.gray, fontsize=11)
    box(ax, 0.35, 1.55, '$2 == "Ben"', C.orange, 2.4, 0.7, filled=False)
    box(ax, 3.7, 1.55, "{ print $3, $4 * $5 }", C.blue, 3.4, 0.7, filled=False)
    ax.text(1.55, 0.95, "pattern", ha="center", color=C.gray, fontsize=10.5)
    ax.text(5.4, 0.95, "action", ha="center", color=C.gray, fontsize=10.5)
    arrow(ax, (middles[1], 2.8), (1.9, 1.9), C.orange)
    for middle, target in zip(middles[2:], (4.7, 5.5, 6.3), strict=True):
        arrow(ax, (middle, 2.8), (target, 1.9), C.blue)
    arrow(ax, (2.75, 1.55), (3.7, 1.55))
    ax.text(3.2, 1.68, "true", ha="center", fontsize=10, color=C.gray)
    arrow(ax, (7.1, 1.55), (7.7, 1.55))
    result = f"{values[2]} {float(values[3]) * float(values[4]):g}"
    ax.text(7.8, 1.55, result, family="monospace", va="center", fontsize=12.5)
    ax.set_xlim(-0.05, 9.1)
    ax.set_ylim(0.7, 4.6)
    ax.axis("off")
    save(fig, __file__, "sed_awk_fields.svg")


SPEED = r"""
python3 - <<'P'
import random
random.seed(3)
with open("big.txt", "w") as f:
    for i in range(5_000_000):
        f.write(f"order {random.randrange(100)} rye\n")
P
head -300000 big.txt > middle.txt; head -2000 big.txt > small.txt
cat > sum.py <<'P'
import sys
total = 0
for line in sys.stdin:
    total += int(line.split()[1])
print(total)
P
loop() { s=0; while read -r _ n _; do s=$((s + n)); done; echo $s; }
programs() { s=0; while read -r line; do n=$(echo "$line" | cut -d' ' -f2); s=$((s + n)); done; echo $s; }
test() {
    file=$1; shift
    for i in 1 2 3; do
        start=$(date +%s%N); "$@" < $file > result; echo "$(($(date +%s%N) - start))"
    done | sort -n | head -1 | tr '\n' ,
    echo "$(wc -l < $file),$(cat result)"
}
cat big.txt > /dev/null
test big.txt mawk '{ s += $2 } END { print s }'
test big.txt gawk '{ s += $2 } END { print s }'
test big.txt python3 sum.py
test middle.txt loop
test small.txt programs
"""


def speed():
    rows = [
        [int(v) for v in line.split(",")]
        for line in measure(__file__, "speed", SPEED, packages="gawk").splitlines()
    ]  # fmt: skip
    names = ["mawk", "gawk", "Python", "a loop in Bash", "a loop that starts\ncut for each line"]
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    rates = []
    for i, (nanoseconds, lines, _) in enumerate(rows):
        rate = lines / (nanoseconds / 1e9)
        rates.append(rate)
        ax.barh(-i, rate, height=0.6, color=C.blue if i < 3 else C.orange)
        rounded = f"{float(f'{rate:.2g}'):,.0f}".replace(",", " ")
        ax.text(rate * 1.15, -i, rounded, va="center", fontsize=10.5)
    ax.set_xscale("log")
    ax.set_xlim(100, 1.6e8)
    ax.set_xticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7], ["100", "1000", "10 000", "100 000", "1 million", "10 million"])
    ax.minorticks_off()
    ax.set_yticks([-i for i in range(len(rows))], names, color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.grid(visible=False, axis="y")
    ax.set_title("Lines per second when adding up one column")
    save(fig, __file__, "sed_awk_speed.svg")
    return rates


if __name__ == "__main__":
    cycle()
    hold()
    fields()
    print(speed())
