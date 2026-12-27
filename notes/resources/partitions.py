"""Figures for notes/partitions.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def tables():
    """Where MBR and GPT keep the list. The widths are not to scale."""
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    mbr = [("boot code\n+ 4 entries", "0", 1.5, C.orange), ("free", "1", 1.0, None)]
    mbr += [("partition 1", "2048", 2.0, C.blue), ("partition 2", "", 2.6, C.blue), ("", "", 2.4, None)]
    gpt = [("one entry:\n“all in use”", "0", 1.5, C.gray), ("GPT table\n128 entries", "1", 1.5, C.orange)]
    gpt += [("partition 1", "2048", 1.7, C.blue), ("partition 2", "", 1.8, C.blue), ("", "", 1.5, None)]
    gpt += [("copy of\nthe table", "last 33 sectors", 1.5, C.orange)]
    for y, title, parts in [(3.2, "MBR", mbr), (1.0, "GPT", gpt)]:
        x = 0
        ax.text(0, y + 1.05, title, fontweight="bold", fontsize=12)
        for text, sector, width, colour in parts:
            ax.add_patch(plt.Rectangle((x, y), width, 0.85, fc=colour or "#f0f0f0", ec="white", lw=2))
            ax.text(x + width / 2, y + 0.42, text, ha="center", va="center", fontsize=9.5, linespacing=1.3,
                    color="white" if colour else C.gray)  # fmt: skip
            if sector and not sector.startswith("last"):
                ax.text(x + 0.04, y - 0.12, f"sector {sector}", ha="left", va="top", fontsize=9, color=C.gray)
            elif sector:
                ax.text(x + width, y - 0.12, sector, ha="right", va="top", fontsize=9, color=C.gray)
            x += width
    ax.set_xlim(-0.05, 9.6)
    ax.set_ylim(0.4, 4.7)
    ax.axis("off")
    save(fig, __file__, "part_tables.svg")


def growing():
    """The steps of the example in the note: outline = partition, filled = filesystem."""
    steps = [
        ("at first", 2, 2, True),
        ("partition 2 deleted", 2, 2, False),
        ("growpart", 10, 2, False),
        ("resize2fs", 10, 10, False),
    ]
    fig, ax = plt.subplots(figsize=(8.0, 3.0))
    for i, (name, partition, filesystem, swap) in enumerate(steps):
        ax.add_patch(plt.Rectangle((0, -i - 0.3), 10, 0.6, fc="#f3f3f3", ec="none"))
        ax.add_patch(plt.Rectangle((0, -i - 0.3), filesystem, 0.6, fc=C.blue, ec="none"))
        ax.add_patch(plt.Rectangle((0, -i - 0.3), partition, 0.6, fc="none", ec=C.ink, lw=1.8, zorder=3))
        ax.text(filesystem / 2, -i, "ext4", color="white", ha="center", va="center")
        if swap:
            ax.add_patch(plt.Rectangle((2, -i - 0.3), 1, 0.6, fc=C.gray, ec=C.ink, lw=1.8, zorder=3))
            ax.text(2.5, -i, "swap", color="white", ha="center", va="center", zorder=4)
    ax.text(6, -2, "in the partition, unknown to ext4", ha="center", va="center", color=C.gray)
    ax.set_yticks([-i for i in range(4)], [s[0] for s in steps], color=C.ink)
    ax.set_xticks(range(0, 11, 2), [f"{x} GB" for x in range(0, 11, 2)])
    ax.tick_params(length=0)
    ax.set_xlim(-0.05, 10.1)
    ax.set_ylim(-3.45, 0.45)
    ax.grid(visible=False)
    ax.spines[["left", "bottom"]].set_visible(False)
    save(fig, __file__, "part_grow.svg")


ALIGNMENT = r"""
cat > write.py <<'P'
import mmap, os, random, sys
fd = os.open(sys.argv[1], os.O_RDWR | os.O_DIRECT)
blocks = os.lseek(fd, 0, os.SEEK_END) // 4096
data = mmap.mmap(-1, 4096); data.write(b"x" * 4096)
random.seed(1)
for block in random.sample(range(blocks), 1000): os.pwrite(fd, data, block * 4096)
P
# a file on ext4 plays a disk that can only read and write whole blocks of 4 kB
sudo mkfs.ext4 -q -E lazy_itable_init=0,lazy_journal_init=0 /dev/vdb; sudo mount /dev/vdb /mnt
sudo dd if=/dev/urandom of=/mnt/disk bs=1M count=600 status=none
count() { awk '{print $3 * 512, $7 * 512}' /sys/block/vdb/stat; }
for start in 2048 2049 63; do
    printf "label: dos\nstart=$start, size=1000000\n" | sudo sfdisk -q /mnt/disk
    sync; echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null
    loop=$(sudo losetup -fP --show /mnt/disk); sudo filefrag /mnt/disk > /dev/null; sleep 6; sync
    before=($(count)); sudo python3 write.py ${loop}p1; sync; after=($(count))
    echo "$start $((after[0] - before[0])) $((after[1] - before[1]))"
    sudo losetup -d $loop
done
"""


def alignment():
    text = measure(__file__, "alignment", ALIGNMENT, disks="1G")
    rows = [[int(v) for v in line.split()] for line in text.splitlines()]
    fig, ax = plt.subplots(figsize=(7.4, 2.5))
    for i, (start, read, written) in enumerate(rows[:2]):
        read, written = read / 2**20, written / 2**20
        ax.barh(-i, written, height=0.55, color=C.blue)
        ax.barh(-i, read, left=written, height=0.55, color=C.orange)
        ax.text(written / 2, -i, f"{written:.0f} MB written", ha="center", va="center", color="white", fontsize=10)
        if read > 1:
            ax.text(written + read / 2, -i, f"{read:.0f} MB read", ha="center", va="center", color="white", fontsize=10)
    ax.axvline(1000 * 4096 / 2**20, color=C.ink, lw=1.2, ls="--")
    ax.text(4, 0.42, "what the program wrote", fontsize=9.5, va="bottom")
    ax.set_yticks([-i for i in range(2)], [f"start at sector {r[0]}" for r in rows[:2]], color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.set_ylim(-1.4, 0.75)
    ax.grid(visible=False)
    ax.spines[["bottom"]].set_visible(False)
    save(fig, __file__, "part_alignment.svg")
    return rows


if __name__ == "__main__":
    tables()
    growing()
    print(alignment())
