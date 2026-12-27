"""Figures for notes/mounting.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "autofs exfatprogs genisoimage ntfs-3g"


def tree():
    """The same path before and after mounting, as in the first example of the note."""
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.5))
    for ax, mounted in zip(axes, (False, True), strict=True):
        ax.text(0, 4.55, "after mount" if mounted else "before", fontweight="bold", fontsize=12)
        ax.add_patch(plt.Rectangle((0, 0.1), 2.6, 4.1, fc="#eaf3fe", ec=C.blue, lw=1.4))
        ax.text(0.1, 0.28, "system disk /dev/vda1", color=C.blue, fontsize=9.5)
        for y, name, x in [(3.8, "/", 0.15), (3.1, "srv", 0.45), (2.4, "backup", 0.75)]:
            ax.text(x, y, name, family="monospace", va="center", fontweight="bold" if name == "backup" else None)
        for x, top, bottom in [(0.24, 3.6, 3.1), (0.54, 2.9, 2.4)]:
            ax.plot([x, x, x + 0.17], [top, bottom, bottom], color="#8a8a8a", lw=1.2)
        faint = "#a9bfd8" if mounted else C.ink
        ax.plot([0.84, 0.84, 1.01], [2.2, 1.7, 1.7], color="#c9d6e4" if mounted else "#8a8a8a", lw=1.2)
        ax.text(1.05, 1.7, "monday", family="monospace", va="center", color=faint)
        if mounted:
            ax.text(1.05, 1.25, "hidden, still\ntakes space", va="center", fontsize=9, color=C.gray)
        ax.add_patch(plt.Rectangle((3.3, 0.1), 1.9, 4.1, fc="#fef0e8", ec=C.orange, lw=1.4))
        ax.text(3.4, 0.28, "/dev/vdb1", color=C.orange, fontsize=9.5)
        ax.text(3.45, 2.4, "/", family="monospace", va="center", fontweight="bold")
        ax.plot([3.54, 3.54, 3.71], [2.2, 1.7, 1.7], color="#8a8a8a", lw=1.2)
        ax.text(3.75, 1.7, "lost+found", family="monospace", va="center", fontsize=9.5)
        if mounted:
            ax.annotate("", (3.4, 2.4), (1.75, 2.4), arrowprops={"arrowstyle": "-|>", "color": C.orange, "lw": 2.2})
        ax.set_xlim(-0.05, 5.3)
        ax.set_ylim(0, 4.9)
        ax.axis("off")
    fig.subplots_adjust(wspace=0.08)
    save(fig, __file__, "mnt_tree.svg")


def fstab():
    fields = [
        ("UUID=5ca1ab1e-...", "what:\nthe filesystem", C.blue),
        ("/srv/backup", "where:\nthe mount point", C.orange),
        ("ext4", "type", C.aqua),
        ("defaults", "options,\nwith commas", C.violet),
        ("0", "dump,\nalways 0", C.gray),
        ("2", "order of\nthe check", C.gray),
    ]
    fig, ax = plt.subplots(figsize=(8.6, 1.5))
    x = 0
    for text, meaning, colour in fields:
        width = max(len(text) * 0.155, 0.95)
        ax.text(x + width / 2, 1, text, family="monospace", fontsize=12, ha="center", va="center")
        ax.plot([x + 0.05, x + width - 0.05], [0.72, 0.72], color=colour, lw=3)
        ax.text(x + width / 2, 0.58, meaning, ha="center", va="top", color=colour, fontsize=10, linespacing=1.3)
        x += width + 0.18
    ax.set_xlim(-0.05, x)
    ax.set_ylim(-0.05, 1.2)
    ax.axis("off")
    save(fig, __file__, "mnt_fstab.svg")


WRITTEN = r"""
sudo mkfs.ext4 -q -E lazy_itable_init=0,lazy_journal_init=0 /dev/vdb
sudo mount /dev/vdb /mnt; sudo chown ada: /mnt
dd if=/dev/urandom of=photos.tar bs=1M count=40 status=none
cat > watch.py <<'P'
import subprocess, sys, time
unmount_at = float(sys.argv[1])
def written(): return int(open("/sys/block/vdb/stat").read().split()[6]) * 512
subprocess.run(["cat", "photos.tar"], stdout=subprocess.DEVNULL)
time.sleep(2)
base, start = written(), time.monotonic()
subprocess.run(["cp", "photos.tar", "/mnt/copy"], check=True)
print(sys.argv[1], "cp", round(time.monotonic() - start, 3))
helper = None
while (now := time.monotonic() - start) < 45:
    if helper is None and now > unmount_at: helper = subprocess.Popen(["sudo", "umount", "/mnt"])
    print(sys.argv[1], round(now, 2), written() - base)
    time.sleep(0.1)
P
python3 watch.py 5; sudo mount /dev/vdb /mnt; rm /mnt/copy; sync; sleep 6; python3 watch.py 999
"""


def written():
    text = measure(__file__, "written", WRITTEN, disks="1G", packages=PACKAGES)
    rows = [line.split() for line in text.splitlines()]
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for run, colour, label in [("5", C.blue, "umount after 5 s"), ("999", C.orange, "nothing done")]:
        points = [(float(t), int(b) / 2**20) for r, t, b in rows if r == run and t != "cp"]
        ax.plot(*zip(*points, strict=True), color=colour, label=label)
    copied = max(float(r[2]) for r in rows if r[1] == "cp")
    ax.axvline(copied, color=C.gray, ls="--", lw=1.3)
    ax.text(copied + 0.6, 21, "cp says\n“done”", color=C.gray, va="center", fontsize=10)
    ax.set_xlim(-0.5, 45)
    ax.set_ylim(-1, 46)
    ax.set_xlabel("seconds since the start of cp")
    ax.set_ylabel("MB on the disk")
    ax.legend(loc="lower right")
    ax.set_title("When 40 MB really arrive")
    save(fig, __file__, "mnt_written.svg")
    return copied, rows[1:8]


if __name__ == "__main__":
    tree()
    fstab()
    print(written())
