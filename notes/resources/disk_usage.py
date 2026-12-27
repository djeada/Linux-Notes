"""Figures for notes/disk_usage.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

RESERVED = r"""
sudo mkfs.ext4 -q /dev/vdb; sudo mount /dev/vdb /mnt; sudo chown ada: /mnt
head -c 2G /dev/zero > /mnt/filler 2> /dev/null; sync
echo "device $(sudo blockdev --getsize64 /dev/vdb)"
stat -f -c 'blocks %b free %f available %a size %S' /mnt
stat -c 'filler %s' /mnt/filler
echo "root $(sudo dumpe2fs -h /dev/vdb 2> /dev/null | awk '/^Reserved block count/ {print $4}')"
"""


def reserved():
    text = measure(__file__, "reserved", RESERVED, disks="1G").split()
    value = {name: int(number) for name, number in zip(text[::2], text[1::2], strict=True)}
    mb = 2**20
    device = value["device"] / mb
    size, free = value["blocks"] * value["size"] / mb, value["free"] * value["size"] / mb
    root = value["root"] * value["size"] / mb
    parts = [
        (device - size, "bookkeeping", C.gray, "above"),
        (size - free, "for the files of everybody", C.blue, "inside"),
        (root, "only for root", C.orange, "above"),
        (free - root, "ext4 itself", C.violet, "below"),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 2.1))
    x = 0
    for width, name, colour, place in parts:
        ax.barh(0, width, left=x, height=0.6, color=colour, edgecolor="white", lw=1.5)
        y, va = {"above": (0.38, "bottom"), "inside": (0, "center"), "below": (-0.38, "top")}[place]
        ink = "white" if place == "inside" else colour
        text = f"{name}\n{width:.0f} MB"
        ax.text(x + width / 2, y, text, ha="center", va=va, color=ink, fontsize=10, linespacing=1.3)
        x += width
    ax.set_xlim(-45, device + 45)
    ax.set_ylim(-0.95, 0.95)
    ax.axis("off")
    save(fig, __file__, "du_reserved.svg")
    return value, parts


SIZES = r"""
for d in /var/lib/dpkg/info /usr/share/doc /etc /usr/lib/python3 /usr/share/man /usr/bin; do
    echo "$d $(sudo du -xs --apparent-size -B1 $d | cut -f1) $(sudo du -xs -B1 $d | cut -f1) $(sudo find $d -xdev -type f | wc -l)"
done
"""


def two_sizes():
    rows = [line.split() for line in measure(__file__, "sizes", SIZES).splitlines()]
    rows.sort(key=lambda r: int(r[2]) / int(r[1]))
    fig, ax = plt.subplots(figsize=(7.6, 3.5))
    for y, (name, length, disk, files) in enumerate(rows):
        ratio = int(disk) / int(length)
        ax.barh(y, ratio, height=0.6, color=C.orange if ratio > 1.5 else C.blue)
        ax.text(
            ratio + 0.05,
            y,
            f"{int(disk) / 2**20:.0f} MB in {int(files):,} files".replace(",", " "),
            va="center",
            fontsize=10,
        )
        ax.text(-0.05, y, name, ha="right", va="center", family="monospace", fontsize=10)
    ax.axvline(1, color=C.ink, lw=1.2, ls="--")
    ax.set_yticks([])
    ax.set_xlim(0, 4.6)
    ax.set_xticks([0, 1, 2, 3], ["0", "1", "2", "3"])
    ax.grid(visible=False, axis="y")
    ax.spines[["left"]].set_visible(False)
    ax.set_xlabel("space on the disk / length of the files")
    save(fig, __file__, "du_sizes.svg")
    return rows


if __name__ == "__main__":
    print(reserved())
    print(*two_sizes(), sep="\n")
