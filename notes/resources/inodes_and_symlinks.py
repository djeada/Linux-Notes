"""Figures for notes/inodes_and_symlinks.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, text, colour, width=1.7, height=0.62, filled=True, size=10, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour="#8a8a8a", style="-", bend=0.0):
    ax.annotate(
        "", end, start, zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.7, "ls": style, "connectionstyle": f"arc3,rad={bend}"},
    )  # fmt: skip


def names_and_inodes():
    fig, ax = plt.subplots(figsize=(8.4, 3.7))
    for x, title in [(0, "Names in a directory"), (3.35, "Inodes"), (6.9, "Data blocks")]:
        ax.text(x, 3.72, title, fontweight="bold", fontsize=11.5)
    for y, name, number in [(3, "shopping.txt", 11), (2.1, "today.txt", 11), (0.6, "latest", 14)]:
        box(ax, 0, y, name, C.gray, 1.35, filled=False, family="monospace")
        box(ax, 1.35, y, str(number), C.gray, 0.55, filled=False, family="monospace")
    box(ax, 3.35, 2.55, "11  regular file\n2 names, owner ada\n19 bytes, times", C.blue, 2.3, 1.25)
    box(ax, 3.35, 0.6, '14  symbolic link\n1 name, owner ada\n"today.txt"', C.orange, 2.3, 1.25)
    box(ax, 6.9, 2.55, "buy milk\nbuy bread", C.aqua, 1.75, 0.95, family="monospace")
    arrow(ax, (1.9, 3), (3.35, 2.8))
    arrow(ax, (1.9, 2.1), (3.35, 2.35))
    arrow(ax, (1.9, 0.6), (3.35, 0.6))
    arrow(ax, (5.65, 2.55), (6.9, 2.55))
    arrow(ax, (3.35, 0.95), (0.9, 1.77), C.orange, "--", 0.05)
    ax.set_xlim(-0.05, 8.75)
    ax.set_ylim(-0.1, 4)
    ax.axis("off")
    save(fig, __file__, "inodes_names.svg")


FREED = r"""
sudo mkfs.ext4 -q /dev/vdb && sudo mount /dev/vdb /mnt && sudo chown ada: /mnt && cd /mnt
used() { sync; echo "$1,$(($(stat -f -c '(%b-%f)*%S' .) / 1048576 - base))"; }
base=0; base=$(used x | cut -d, -f2)
dd if=/dev/zero of=big.log bs=1M count=100 status=none; used "create big.log"
ln big.log copy.log;  used "ln big.log copy.log"
rm big.log;           used "rm big.log"
exec 3< copy.log;     used "a program opens copy.log"
rm copy.log;          used "rm copy.log"
exec 3<&-;            used "the program ends"
"""


def freed_space():
    rows = [line.split(",") for line in measure(__file__, "freed", FREED, disks="1G").splitlines()]
    names, opened = [1, 2, 1, 1, 0, 0], [0, 0, 0, 1, 1, 0]
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    for i, (_, size) in enumerate(rows):
        y = -i
        ax.barh(y, float(size), height=0.55, color=C.blue if names[i] else C.orange)
        ax.text(float(size) + 2, y, f"{size} MB", va="center", fontsize=10)
        ax.text(128, y, str(names[i]), ha="center", va="center", fontsize=11)
        ax.text(146, y, str(opened[i]), ha="center", va="center", fontsize=11)
    ax.text(0, 0.75, "used on the disk", fontweight="bold")
    ax.text(128, 0.75, "names", ha="center", fontweight="bold")
    ax.text(146, 0.75, "open", ha="center", fontweight="bold")
    ax.set_yticks([-i for i in range(len(rows))], [row[0] for row in rows], color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.set_xlim(0, 153)
    ax.set_ylim(-5.5, 1.1)
    ax.grid(visible=False)
    ax.spines[["bottom"]].set_visible(False)
    save(fig, __file__, "inodes_freed.svg")


FILL = r"""
cat > fill.py <<'P'
import os, sys
size, n = int(sys.argv[1]), 0
data = b"x" * size
try:
    while True:
        if n % 1000 == 0: os.makedirs(f"/mnt/{n // 1000}")
        with open(f"/mnt/{n // 1000}/{n}", "wb") as f: f.write(data)
        n += 1
except OSError: pass
s = os.statvfs("/mnt")
print(size, n, s.f_files, s.f_blocks * s.f_frsize, s.f_ffree, sep=",")
P
for size in 1000 4000 12000 32000 100000 300000; do
    sudo mkfs.ext4 -q -F -i 16384 -m 0 /dev/vdb; sudo mount /dev/vdb /mnt; sudo python3 fill.py $size; sudo umount /mnt
done
"""


def limits():
    rows = [[int(v) for v in line.split(",")] for line in measure(__file__, "fill", FILL, disks="1G").splitlines()]
    inodes, space = rows[0][2], rows[0][3]
    sizes = np.logspace(2.7, 5.8, 400)
    blocks = np.ceil(sizes / 4096) * 4096
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(sizes, space / blocks, color=C.gray, ls="--", lw=1.5)
    ax.axhline(inodes, color=C.gray, ls="--", lw=1.5)
    ax.plot(sizes, np.minimum(inodes, space / blocks), color=C.blue)
    ax.scatter([r[0] for r in rows], [r[1] for r in rows], color=C.orange, zorder=3, s=55)
    ax.axvspan(sizes[0], 16384, color=C.orange, alpha=0.08, lw=0)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(sizes[0], sizes[-1])
    ax.set_ylim(1e3, 1e6)
    ax.set_xticks([1e3, 1e4, 1e5], ["1 kB", "10 kB", "100 kB"])
    ax.set_yticks([1e3, 1e4, 1e5, 1e6], ["1000", "10 000", "100 000", "1 000 000"])
    ax.set_xlabel("size of each file")
    ax.set_title("How many files fit on an ext4 disk of 1 GB")
    ax.text(2800, 2200, "inodes run out first", ha="center", color=C.ink)
    ax.text(1e5, 2200, "space runs out first", ha="center", color=C.ink)
    ax.text(3.2e5, inodes * 1.18, f"{inodes:,} inodes".replace(",", " "), ha="center", color=C.gray, fontsize=10)
    ax.grid(visible=True, which="major")
    save(fig, __file__, "inodes_limits.svg")
    return rows


if __name__ == "__main__":
    names_and_inodes()
    freed_space()
    print(limits())
