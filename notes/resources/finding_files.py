"""Figures for notes/finding_files.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

SIEVE = r"""
count() { sudo find /usr -xdev "$@" | wc -l; }
count
count -type f
count -type f -name '*.so*'
count -type f -name '*.so*' -size +1M
"""


def sieve():
    counts = [int(line) for line in measure(__file__, "sieve", SIEVE).splitlines()]
    tests = ["everything below /usr", "-type f", "-name '*.so*'", "-size +1M"]
    fig, ax = plt.subplots(figsize=(7.8, 3.3))
    total = counts[0]
    for i, (n, test) in enumerate(zip(counts, tests, strict=True)):
        y = -i * 1.25
        width = n / total
        ax.barh(y, width, height=0.55, color=C.blue if i < 3 else C.orange, zorder=2)
        if i:
            ax.barh(y, counts[i - 1] / total, height=0.55, color=C.light, alpha=0.6, zorder=1)
        ax.text(-0.02, y, test, ha="right", va="center", family="monospace" if i else None, fontsize=11)
        ax.text((counts[i - 1] if i else n) / total + 0.015, y, f"{n:,} left".replace(",", " ") if i else f"{n:,}".replace(",", " "),
                va="center", fontsize=10.5)  # fmt: skip
    ax.set_xlim(0, 1.2)
    ax.set_ylim(-4.2, 0.6)
    ax.axis("off")
    save(fig, __file__, "find_sieve.svg")
    return counts


# Which of the three forms of a test match a file of this size, or of this age
ROUNDING = r"""
mkdir s t
for kib in 0 1 500 1024 1025 1500 2048 2049 2700 3600; do truncate -s ${kib}K s/$kib; done
for hours in 1 12 23 25 40 47 49 60 71 73 90 118; do touch -d "$hours hours ago" t/$hours; done
for n in -2 2 +2; do
    echo "size $n $(find s -type f -size ${n}M -printf '%f ')"
    echo "mtime $n $(find t -type f -mtime $n -printf '%f ')"
done
"""


def rounding():
    rows = [line.split() for line in measure(__file__, "rounding", ROUNDING).splitlines()]
    found = {(row[0], row[1]): sorted(int(v) for v in row[2:]) for row in rows}
    colours = {"-2": C.blue, "2": C.orange, "+2": C.aqua}
    fig, axes = plt.subplots(2, 1, figsize=(8, 3.9), gridspec_kw={"hspace": 0.85})
    panels = [
        ("size", 1024, [0, 1, 2, 3.8], "size of the file in MB (1 MB = 1024 kB)", "-size {}M", "Sizes are rounded up"),
        ("mtime", 24, [0, 2, 3, 5.2], "time since the last change in days", "-mtime {}", "Ages are rounded down"),
    ]
    for ax, (test, unit, limits, label, form, title) in zip(axes, panels, strict=True):
        for i, n in enumerate(["-2", "2", "+2"]):
            ax.axvspan(limits[i], limits[i + 1], color=colours[n], alpha=0.16, lw=0)
            values = [v / unit for v in found[test, n]]
            assert all(limits[i] <= v <= limits[i + 1] for v in values), (test, n, values)
            ax.scatter(values, [0] * len(values), color=colours[n], s=38, zorder=3, clip_on=False)
            ax.text(
                (limits[i] + limits[i + 1]) / 2,
                0.62,
                form.format(n),
                ha="center",
                va="center",
                family="monospace",
                color=C.ink,
            )
        ax.set_xlim(0, limits[-1])
        ax.set_ylim(-0.6, 1)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(visible=False)
        ax.set_xticks(range(int(limits[-1]) + 1))
        ax.set_xlabel(label)
        ax.set_title(title, fontsize=11.5)
    save(fig, __file__, "find_rounding.svg")
    return found


SPEED = r"""
sudo updatedb
ms() { local start=$(date +%s%N); "$@" > /dev/null 2>&1; echo $((($(date +%s%N) - start) / 1000)); }
best() { for i in 1 2 3 4 5; do ms "$@"; done | sort -n | sed -n 3p; }
sync; echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null
sudo true
echo "find cold,$(ms sudo find / -xdev -name sshd_config)"
echo "find warm,$(best sudo find / -xdev -name sshd_config)"
echo "locate,$(best locate -b '\sshd_config')"
echo "entries,$(sudo find / -xdev | wc -l)"
mkdir many; touch many/{1..3000}
echo "exec one,$(best find many -type f -exec chmod 600 {} \;)"
echo "exec many,$(best find many -type f -exec chmod 600 {} +)"
"""


def speed():
    rows = dict(line.split(",") for line in measure(__file__, "speed", SPEED, packages="plocate").splitlines())
    bars = [
        ("find, first time", "find cold", C.blue), ("find, again", "find warm", C.blue), ("locate", "locate", C.orange),
        (r"-exec chmod 600 {} \;", "exec one", C.blue), ("-exec chmod 600 {} +", "exec many", C.orange),
    ]  # fmt: skip
    fig, ax = plt.subplots(figsize=(7.8, 3.5))
    y = 0.0
    for i, (label, key, colour) in enumerate(bars):
        if i in (0, 3):
            title = f"One name among {int(rows['entries']):,} on a small server".replace(",", " ")
            ax.text(1, y + 0.55, title if i == 0 else "chmod for 3000 files", fontweight="bold", va="center")
            y -= 0.15
        value = int(rows[key]) / 1000
        ax.barh(y, value, left=0, height=0.62, color=colour)
        text = f"{value / 1000:.1f} s" if value >= 1000 else f"{value:.0f} ms"
        ax.text(value * 1.12, y, text, va="center", fontsize=10)
        ax.text(0.93, y, label, ha="right", va="center", family="monospace" if i > 2 else None, fontsize=10.5)
        y -= 1.0 if i != 2 else 1.75
    ax.set_xscale("log")
    ax.set_xlim(1, 6000)
    ax.set_xticks([1, 10, 100, 1000], ["1 ms", "10 ms", "100 ms", "1 s"])
    ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "find_speed.svg")
    return rows


if __name__ == "__main__":
    print(sieve())
    print(rounding())
    print(speed())
