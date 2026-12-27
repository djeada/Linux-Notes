"""Figures for notes/logical_volume_management.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "lvm2 thin-provisioning-tools xfsprogs"

MAP = r"""
{
    sudo vgcreate pool /dev/vdb /dev/vdc
    sudo lvcreate -L 600M -n photos pool
    sudo lvcreate -L 200M -n mail pool
    sudo lvextend -L +600M pool/photos
} > /dev/null 2>&1
sudo pvs --segments --noheadings --separator , -o pv_name,pvseg_start,pvseg_size,lv_name,seg_start_pe
"""


def volume_map():
    text = measure(__file__, "map", MAP, disks="1G 1G", packages=PACKAGES)
    rows = [line.strip().split(",") for line in text.splitlines()]
    disks = {"/dev/vdb": 0, "/dev/vdc": 290}
    volumes = {"photos": (0, C.blue), "mail": (345, C.aqua)}
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    for disk, x in disks.items():
        ax.add_patch(plt.Rectangle((x, 0), 255, 0.7, fc="#f0f0f0", ec="none"))
        ax.text(x, -0.12, f"{disk}, 255 extents", va="top", color=C.gray)
    for disk, start, size, volume, first in rows:
        if not volume:
            continue
        left, width = disks[disk] + int(start), int(size)
        top_start, colour = volumes[volume]
        top = top_start + int(first or 0)
        ax.add_patch(plt.Rectangle((left, 0), width, 0.7, fc=colour, ec="white", lw=1.5))
        ax.add_patch(plt.Rectangle((top, 2), width, 0.7, fc=colour, ec="white", lw=1.5))
        ax.fill([left, left + width, top + width, top], [0.72, 0.72, 1.98, 1.98], color=colour, alpha=0.15, lw=0)
        for x, y in [(left, 0.35), (top, 2.35)]:
            ax.text(x + width / 2, y, size, color="white", ha="center", va="center")
    ax.text(0, 2.82, "photos, 300 extents = 1200 MB", color=C.blue, fontweight="bold")
    ax.text(345, 2.82, "mail, 50 extents", color=C.aqua, fontweight="bold")
    ax.set_xlim(-3, 550)
    ax.set_ylim(-0.45, 3.1)
    ax.axis("off")
    save(fig, __file__, "lvm_map.svg")
    return rows


SNAPSHOT = r"""
{
    sudo vgcreate pool /dev/vdb
    sudo lvcreate -L 400M -n data pool
    sudo dd if=/dev/urandom of=/dev/pool/data bs=1M count=400
} > /dev/null 2>&1
fill() { sudo lvs --noheadings -o data_percent pool/snap | tr -d ' '; }
for way in new same; do
    sudo lvcreate -q -s -L 100M -n snap pool/data > /dev/null 2>&1
    for step in 0 10 20 30 40 50 60 70 80 90 95 100 110 120 130 140 150 160; do
        if ((step > 0)); then
            from=$last; [[ $way == same ]] && from=$((last % 40))
            sudo dd if=/dev/urandom of=/dev/pool/data bs=1M seek=$from count=$((step - last)) oflag=direct conv=notrunc status=none
        fi
        last=$step
        echo "$way $step $(fill) $(sudo lvs --noheadings -o lv_attr pool/snap | tr -d ' ')"
    done
    sudo lvremove -qy pool/snap > /dev/null 2>&1
done
"""


def snapshot():
    text = measure(__file__, "snapshot", SNAPSHOT, disks="1G", packages=PACKAGES)
    rows = [line.split() for line in text.splitlines()]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for way, colour in [("new", C.blue), ("same", C.aqua)]:
        good = [(int(r[1]), float(r[2])) for r in rows if r[0] == way and r[3][4] == "a"]
        ax.plot(*zip(*good, strict=True), marker="o", color=colour, ms=5)
        broken = [int(r[1]) for r in rows if r[0] == way and r[3][4] == "I"]
        if broken:
            ax.scatter([broken[0]], [100], marker="X", s=130, color=C.red, zorder=4)
            ax.text(broken[0] + 3, 101, "invalid", color=C.red, va="bottom")
    ax.text(52, 62, "always at new places", color=C.blue, ha="right")
    ax.text(160, 46, "the same 40 MB again and again", color=C.aqua, ha="right")
    ax.set_xlim(0, 163)
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 25), [f"{y}%" for y in range(0, 101, 25)])
    ax.set_xlabel("MB written to the original")
    ax.set_title("Data% of a snapshot of 100 MB")
    save(fig, __file__, "lvm_snapshot.svg")
    return rows


COST = r"""
{
    sudo vgcreate pool /dev/vdb
    sudo lvcreate -L 300M -n data pool
    sudo dd if=/dev/urandom of=/dev/pool/data bs=1M count=300
} > /dev/null 2>&1
count() { awk '{print $3 * 512, $7 * 512}' /sys/block/vdb/stat; }
work() {
    sync; sleep 1; before=($(count))
    sudo dd if=/dev/urandom of=/dev/pool/data bs=1M count=100 oflag=direct conv=notrunc status=none
    sync; after=($(count)); echo "$1 $((after[0] - before[0])) $((after[1] - before[1]))"
}
work plain
sudo lvcreate -q -s -L 200M -n snap pool/data > /dev/null 2>&1
work first
work second
"""


def cost():
    text = measure(__file__, "cost", COST, disks="1G", packages=PACKAGES)
    rows = [line.split() for line in text.splitlines()]
    names = {
        "plain": "without a snapshot",
        "first": "with a snapshot,\nfirst change",
        "second": "with a snapshot,\nsame places again",
    }
    fig, ax = plt.subplots(figsize=(7.4, 2.7))
    for i, (name, read, written) in enumerate(rows):
        read, written = int(read) / 2**20, int(written) / 2**20
        ax.barh(-i, written, height=0.55, color=C.blue)
        ax.barh(-i, read, left=written, height=0.55, color=C.orange)
        ax.text(written / 2, -i, f"{written:.0f} MB written", color="white", ha="center", va="center")
        if read > 20:
            ax.text(written + read / 2, -i, f"{read:.0f} MB read", color="white", ha="center", va="center")
        ax.text(-5, -i, names[name], ha="right", va="center")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_ylim(-2.45, 0.45)
    ax.grid(visible=False)
    ax.spines[["left", "bottom"]].set_visible(False)
    save(fig, __file__, "lvm_cost.svg")
    return rows


if __name__ == "__main__":
    print(volume_map())
    print(*snapshot(), sep="\n")
    print(*cost(), sep="\n")
