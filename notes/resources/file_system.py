"""Figures for notes/file_system.md."""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "btrfs-progs xfsprogs"


def one_tree():
    rows = [
        ("/etc/hostname", "ext4", "disk /dev/vda1", C.blue),
        ("/srv/shop/order.txt", "ext4", "disk /dev/vdb", C.blue),
        ("/boot/efi/EFI", "vfat", "disk /dev/vda15", C.aqua),
        ("/tmp/draft.txt", "tmpfs", "memory", C.orange),
        ("/proc/uptime", "proc", "the kernel, when asked", C.violet),
    ]
    fig, ax = plt.subplots(figsize=(8.4, 3.3))
    ax.text(0, 0.95, "Path", fontweight="bold")
    ax.text(5.5, 0.95, "Filesystem", fontweight="bold", ha="center")
    ax.text(6.9, 0.95, "Where the bytes come from", fontweight="bold")
    ax.add_patch(plt.Rectangle((2.95, -4.4), 1.05, 4.8, fc="#f0edfd", ec=C.violet, lw=1.6))
    ax.text(3.475, -2, "VFS\n\nopen\nread\nwrite\nclose", ha="center", va="center", color=C.violet, linespacing=1.5)
    arrow = {"arrowstyle": "-|>", "color": "#8a8a8a", "lw": 1.6, "shrinkA": 0, "shrinkB": 0}
    for i, (path, kind, source, colour) in enumerate(rows):
        ax.text(0, -i, path, family="monospace", va="center", fontsize=10.5)
        ax.annotate("", (2.92, -i), (2.55, -i), arrowprops=arrow)
        ax.annotate("", (4.95, -i), (4.03, -i), arrowprops=arrow)
        ax.add_patch(plt.Rectangle((5, -i - 0.3), 1, 0.6, fc=colour, ec=colour))
        ax.text(5.5, -i, kind, color="white", ha="center", va="center")
        ax.annotate("", (6.8, -i), (6.05, -i), arrowprops=arrow)
        ax.text(6.9, -i, source, va="center")
    ax.set_xlim(-0.05, 9.3)
    ax.set_ylim(-4.6, 1.3)
    ax.axis("off")
    save(fig, __file__, "fs_tree.svg")


LAYOUT = r"""
sudo mkfs.ext4 -q /dev/vdb; sudo mount /dev/vdb /mnt; sudo chown ada: /mnt
dd if=/dev/zero of=/mnt/film bs=1M count=300 status=none; sync
sudo filefrag -v /mnt/film | awk '$1 ~ /^[0-9]+:$/ {print "film", $4 + 0, $5 + 0}'
sudo debugfs -R 'stat <8>' /dev/vdb 2> /dev/null | grep -A1 EXTENTS | tail -1 | sed 's/^/journal /'
sudo dumpe2fs /dev/vdb 2> /dev/null | grep -E '^Group|superblock at|Reserved GDT|bitmap at|Inode table'
"""


def layout():
    text = measure(__file__, "layout", LAYOUT, disks="1G", packages=PACKAGES)
    areas, tables = [], []  # first block, last block, colour
    for line in text.splitlines():
        numbers = [int(n) for n in re.findall(r"\d+", line)]
        if line.startswith("film"):
            areas.append((*numbers, C.blue))
        elif line.startswith("journal"):
            areas += [(int(a), int(b), C.orange) for a, b in re.findall(r"\):(\d+)-(\d+)", line)]
        elif "superblock at" in line:
            areas.append((numbers[0], numbers[0] + 128, C.red))  # with the group descriptors
        elif "Inode table" in line:
            tables.append([int(n) for n in re.search(r"at (\d+)-(\d+)", line).groups()])
    areas.append((tables[0][0], tables[-1][1], C.aqua))  # the tables of all groups lie side by side
    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    for group in range(8):
        ax.add_patch(plt.Rectangle((0, -group - 0.36), 128, 0.72, fc="#f3f3f3", ec="none"))
    for first, last, colour in areas:
        while first <= last:
            group = first // 32768
            end = min(last, group * 32768 + 32767)
            start, width = (first % 32768) / 256, (end - first + 1) / 256
            ax.add_patch(plt.Rectangle((start, -group - 0.36), max(width, 0.55), 0.72, fc=colour, ec="none"))
            first = end + 1
    for name, colour in [
        ("superblock and its copies", C.red),
        ("inodes", C.aqua),
        ("journal", C.orange),
        ("a file of 300 MB", C.blue),
        ("free", "#e0e0e0"),
    ]:
        ax.scatter([], [], marker="s", s=70, color=colour, label=name)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncols=5, columnspacing=1.2, handletextpad=0.2)
    ax.set_xlim(0, 128)
    ax.set_ylim(-7.5, 0.5)
    ax.set_yticks([-g for g in range(8)], [f"group {g}" for g in range(8)])
    ax.set_xticks(range(0, 129, 32), [f"{x} MB" for x in range(0, 129, 32)])
    ax.tick_params(length=0)
    ax.grid(visible=False)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.set_title("What ext4 puts where on a disk of 1 GB")
    save(fig, __file__, "fs_layout.svg")
    return areas


COST = (
    "cat > bench.py <<'PYTHON'\n"
    + (ROOT / "scripts/fs_benchmark.py").read_text(encoding="utf-8")
    + r"""
PYTHON
for fs in "ext2 -q -F" "ext4 -q -F" "xfs -q -f" "btrfs -q -f"; do
    sudo wipefs -qa /dev/vdb; sudo mkfs.$fs /dev/vdb; sudo mount /dev/vdb /mnt; sudo chown ada: /mnt
    for size in 4 16 64 256 1024 4096; do
        echo "${fs%% *} $size $(python3 bench.py /mnt --size $(python3 -c "print($size / 1024)") --files 200 --workers 1 | tail -1)"
    done
    sudo umount /mnt
done
"""
)


def cost_of_safety():
    rows = [line.split() for line in measure(__file__, "cost", COST, disks="4G", packages=PACKAGES).splitlines()]
    fig, ax = plt.subplots(figsize=(7.2, 4))
    looks = [
        ("btrfs", "Btrfs", C.orange, 0),
        ("ext4", "ext4", C.blue, 0),
        ("xfs", "XFS", C.aqua, -7),
        ("ext2", "ext2", C.gray, 7),
    ]
    for kind, name, colour, shift in looks:
        points = [(int(r[1]), float(r[-1].rstrip("x"))) for r in rows if r[0] == kind]
        ax.plot(*zip(*points, strict=True), marker="o", color=colour, ls="--" if kind == "ext2" else "-")
        ax.annotate(
            name, points[0], xytext=(-9, shift), textcoords="offset points", ha="right", va="center", color=colour
        )
    ax.axhline(1, color="#b5b5b5", lw=1)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log", base=2)
    ax.set_xlim(1.2, 5000)
    ax.set_ylim(0.85, 40)
    ax.set_xticks([4, 16, 64, 256, 1024, 4096], ["4 kB", "16 kB", "64 kB", "256 kB", "1 MB", "4 MB"])
    ax.set_yticks([1, 2, 4, 8, 16, 32], ["1", "2", "4", "8", "16", "32"])
    ax.set_xlabel("size of the file that a program saves with fsync")
    ax.set_title("Bytes written to the disk per byte of the file")
    save(fig, __file__, "fs_cost.svg")
    return rows


RECOVERY = r"""
cat > fill.py <<'P'
import os, sys
for n in range(int(sys.argv[1]), int(sys.argv[2])):
    if n % 500 == 0: os.makedirs(f"/mnt/{n // 500}", exist_ok=True)
    with open(f"/mnt/{n // 500}/{n}", "wb") as f: f.write(b"x" * 4000)
P
now() { date +%s%N; }
forget() { sync; echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null; }
sudo mkfs.ext4 -q -i 8192 /dev/vdb
have=0
for n in 50000 100000 200000 400000 600000; do
    sudo mount /dev/vdb /mnt; sudo python3 fill.py $have $n; have=$n; sync
    sudo touch /mnt/0/crash{1..100}; sudo xfs_io -x -c "shutdown -f" /mnt; sudo umount /mnt
    forget; a=$(now); sudo mount /dev/vdb /mnt; b=$(now); sudo umount /mnt
    for i in 1 2 3; do
        forget; c=$(now); sudo e2fsck -fp /dev/vdb > /dev/null; d=$(now); echo "$n $(((b - a) / 1000)) $(((d - c) / 1000))"
    done
done
"""


def recovery():
    rows = [
        [int(v) for v in r.split()]
        for r in measure(__file__, "recovery", RECOVERY, disks="8G", packages=PACKAGES).splitlines()
    ]
    files = sorted({r[0] for r in rows})
    check = [sorted(r[2] for r in rows if r[0] == n)[1] / 1e6 for n in files]
    replay = [next(r[1] for r in rows if r[0] == n) / 1e6 for n in files]
    fig, ax = plt.subplots(figsize=(7.2, 3.7))
    ax.plot([n / 1000 for n in files], check, marker="o", color=C.orange)
    ax.plot([n / 1000 for n in files], replay, marker="o", color=C.blue)
    ax.text(385, check[-2] + 0.05, "e2fsck reads all inodes\nand directories", ha="right", va="center", color=C.orange)
    ax.text(590, replay[-1] + 0.03, "mount replays the journal", ha="right", va="bottom", color=C.blue)
    ax.set_xlim(0, 620)
    ax.set_ylim(0, None)
    ax.set_xlabel("thousand files on the disk")
    ax.set_ylabel("seconds")
    ax.set_title("Time until ext4 is consistent again after a crash")
    save(fig, __file__, "fs_recovery.svg")
    return list(zip(files, replay, check, strict=True))


if __name__ == "__main__":
    one_tree()
    layout()
    print(*cost_of_safety(), sep="\n")
    print(*recovery(), sep="\n")
