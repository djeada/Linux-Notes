"""Figures for notes/hardware.md."""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from lab import Machine, Shell, image
from linuxviz import C, save, use_style

use_style()


def box(ax, x, y, text, colour, width, height=0.62, filled=True, size=10, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour="#8a8a8a"):
    ax.annotate("", end, start, zorder=1, arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.7})


def path():
    """The three steps between a device and a program, and how to look at each."""
    fig, ax = plt.subplots(figsize=(8.8, 3.6))
    steps = [
        (0, "1. Does the bus see it?", "device\n0781:5591", C.gray, "lsusb\nlspci"),
        (3.0, "2. Does a driver\n    take care of it?", "driver\nusb-storage", C.violet, "lsusb -t\nlspci -k"),
        (6.0, "3. Has it got a name?", "name\n/dev/sda", C.blue, "lsblk, ls /dev\nip link"),
    ]
    for x, question, thing, colour, commands in steps:
        ax.text(x, 3.3, question, fontweight="bold", fontsize=11, va="center")
        box(ax, x, 2.2, thing, colour, 2.0, 1.0, size=11)
        ax.text(x + 1.0, 1.1, commands, ha="center", va="center", family="monospace", fontsize=10, linespacing=1.5)
    arrow(ax, (2.0, 2.2), (3.0, 2.2))
    arrow(ax, (5.0, 2.2), (6.0, 2.2))
    ax.plot([0, 8.0], [0.55, 0.55], color=C.light, lw=1.2)
    ax.text(4.0, 0.25, "What happens on the way is in the kernel log: journalctl -k", ha="center", color=C.gray)
    ax.set_xlim(-0.05, 8.6)
    ax.set_ylim(0, 3.7)
    ax.axis("off")
    save(fig, __file__, "hardware_path.svg")


def alias():
    """How the description of a device finds its module."""
    parts = [
        ("v0781", "v*", "vendor"), ("p5591", "p*", "product"), ("d0612", "d*", "version"),
        ("dc00dsc00dp00", "dc*dsc*dp*", "class of the\nwhole device"), ("ic08", "ic08", "mass\nstorage"),
        ("isc06", "isc06", "SCSI\ncommands"), ("ip50", "ip50", "bulk\ntransfer"), ("in00", "in*", "number"),
    ]  # fmt: skip
    fig, ax = plt.subplots(figsize=(9.4, 2.9))
    x, unit = 1.75, 0.118
    ax.text(0, 2.0, "device says", va="center", fontweight="bold")
    ax.text(0, 1.0, "usb_storage\nlooks for", va="center", fontweight="bold", linespacing=1.3)
    for have, want, meaning in parts:
        width = max(len(have) * unit, 0.86 if "*" not in want else 0.62) + 0.08
        must = "*" not in want
        colour = C.violet if must else C.gray
        box(ax, x, 2.0, have, colour, width - 0.06, 0.5, filled=must, size=9.5, family="monospace")
        box(ax, x, 1.0, want, colour, width - 0.06, 0.5, filled=must, size=9.5, family="monospace")
        ax.plot([x + width / 2 - 0.03] * 2, [1.25, 1.75], color=colour, lw=1.6, ls="-" if must else ":")
        ax.text(
            x + width / 2 - 0.03, 2.62, meaning, ha="center", va="center", fontsize=8.6, color=C.gray, linespacing=1.2
        )
        x += width
    ax.text(1.72, 0.45, "The filled fields must be equal, a star fits everything.", color=C.gray, fontsize=10)
    ax.set_xlim(-0.05, x + 0.05)
    ax.set_ylim(0.3, 2.95)
    ax.axis("off")
    save(fig, __file__, "hardware_alias.svg")


def record():
    """The events after plugging in. The drivers need a reboot, which measure() cannot do."""
    here = Path(__file__).resolve()
    kept = here.parent / "data" / "hardware_plug.txt"
    if not kept.exists():
        setup = (here.parents[2] / "examples" / "hardware.sh").read_text(encoding="utf-8")
        with Machine(image("debian", re.search("# packages: (.*)", setup)[1])) as machine:
            Shell(machine).run("{\n" + setup + "\n} > /dev/null 2>&1")
            machine.reboot()
            text = Shell(machine).run(RECORD)
        kept.write_text(text + "\n", encoding="utf-8")
    return kept.read_text(encoding="utf-8")


RECORD = """
sudo modprobe dummy_hcd
sudo udevadm monitor --kernel --udev > events.txt 2>&1 &
sleep 1
plug
sudo pkill udevadm
grep usb1/1-1 events.txt
sudo dmesg | grep 'usb 1-1'
"""


def plug():
    """What the kernel and udev did after the stick was plugged in."""
    text = record()
    events = re.findall(r"(KERNEL|UDEV) *\[([\d.]+)\] (\w+) +(\S+) \((\w+)\)", text)

    def logged(words):
        return float(re.search(rf"\[ *([\d.]+)\] usb 1-1: {words}", text)[1])

    # The kernel log and udevadm use clocks that differ by some hundredths of a second. The
    # kernel announces the device (first event) directly after it has logged the serial number.
    known = logged("SerialNumber") - logged("new high-speed")
    start = float(events[0][1]) - known

    def when(source, action, device):
        return next(float(t) for s, t, a, d, _ in events if (s, a) == (source, action) and re.search(device, d)) - start

    rows = [
        ("the port notices a device", 0.0, C.gray),
        ("the device has told who it is", when("KERNEL", "add", "/1-1$"), C.violet),
        ("usb-storage is loaded and takes it", when("KERNEL", "bind", "/1-1:1.0$"), C.violet),
        ("the disk in it answers", when("KERNEL", "add", "/target[^/]*$"), C.violet),
        ("the kernel has read the partition table", when("KERNEL", "add", "/sda1$"), C.violet),
        ("udev is ready: /dev/disk/by-label/holiday", when("UDEV", "add", "/sda1$"), C.blue),
    ]
    fig, ax = plt.subplots(figsize=(8.4, 3.3))
    for i, (_, seconds, colour) in enumerate(rows):
        ax.plot([0, seconds], [-i, -i], color=C.light, lw=1.4, zorder=1)
        ax.scatter([seconds], [-i], color=colour, s=70, zorder=3)
        ax.text(seconds + 0.04, -i, f"{seconds:.2f} s", va="center", fontsize=10)
    ax.set_yticks([-i for i in range(len(rows))], [name for name, _, _ in rows], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-0.02, rows[-1][1] + 0.3)
    ax.set_ylim(-5.6, 0.6)
    ax.set_xlabel("seconds after the stick was plugged in")
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "hardware_plug.svg")
    print([(name, round(seconds, 3)) for name, seconds, _ in rows])


if __name__ == "__main__":
    path()
    alias()
    plug()
