"""Figures for notes/virtual_machines.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
ROOT = Path(__file__).resolve().parents[2]
PACKAGES = "busybox-static cpio libvirt-clients libvirt-daemon-system qemu-system-x86 qemu-utils virtinst"

# How long does it take if it stays in the guest, goes to KVM, or goes to QEMU? The test
# machines are guests of KVM themselves. Nanoseconds, the best of seven rounds.
EXITS = r"""
cat > exits.c <<'C'
#include <cpuid.h>
#include <stdio.h>
#include <sys/io.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
#define TIME(name, n, code) do { \
        double best = 1e18; \
        for (int round = 0; round < 7; round++) { \
            double t = now(); \
            for (long i = 0; i < n; i++) { code; } \
            t = (now() - t) / n; \
            if (t < best) best = t; \
        } \
        printf("exit,%s,%.2f\n", name, best); \
    } while (0)
int main(void) {
    volatile long x = 0;
    unsigned a, b, c, d;
    TIME("add", 100000000, x += i);
    TIME("syscall", 1000000, syscall(SYS_getppid));
    TIME("cpuid", 100000, __cpuid(0, a, b, c, d));
    if (ioperm(0x3f8, 8, 1) == 0) TIME("serial", 20000, inb(0x3fd));
}
C
gcc -O2 -o exits exits.c
sudo ./exits
"""


def box(ax, x, y, width, height, text, colour, filled=True, size=10):
    ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour if filled else "white", ec=colour, lw=1.5, zorder=2))
    ax.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=size, zorder=3, linespacing=1.3,
            color="white" if filled else C.ink)  # fmt: skip


def stacks():
    """Who stands between a program in a guest and the hardware."""
    fig, ax = plt.subplots(figsize=(10, 4.0))
    titles = ["hypervisor on\nthe hardware", "KVM", "hypervisor as\na program", "containers"]
    examples = ["ESXi, Hyper-V, Xen", "Linux with QEMU", "VirtualBox,\nVMware Workstation", "Docker, Podman"]
    for k in range(4):
        x = 2.55 * k
        ax.text(x + 1.05, 5.55, titles[k], ha="center", va="center", fontweight="bold", linespacing=1.25)
        box(ax, x, 0, 2.1, 0.7, "hardware", C.gray, filled=False)
        for j in range(2):
            guest = x + 1.1 * j
            low = [1.6, 2.5, 2.5, 1.6][k]
            if k < 3:
                box(ax, guest, low, 1.0, 0.8, "kernel", C.orange, size=9.5)
                box(ax, guest, low + 0.9, 1.0, 0.8, "programs", C.orange, filled=False, size=9.5)
            else:
                box(ax, guest, low, 1.0, 0.8, "programs", C.orange, filled=False, size=9.5)
        if k == 0:
            box(ax, x, 0.8, 2.1, 0.7, "hypervisor", C.blue)
        elif k == 1:
            box(ax, x, 0.8, 2.1, 0.7, "Linux kernel + KVM", C.blue)
            box(ax, x, 1.6, 1.0, 0.8, "QEMU", C.aqua, size=9.5)
            box(ax, x + 1.1, 1.6, 1.0, 0.8, "QEMU", C.aqua, size=9.5)
        elif k == 2:
            box(ax, x, 0.8, 2.1, 0.7, "Windows, macOS, Linux", C.blue, size=9.5)
            box(ax, x, 1.6, 2.1, 0.8, "hypervisor", C.aqua)
        else:
            box(ax, x, 0.8, 2.1, 0.7, "one Linux kernel", C.blue)
        ax.text(x + 1.05, -0.2, examples[k], ha="center", va="top", fontsize=9.5, color=C.gray, linespacing=1.3)
    ax.set_xlim(-0.1, 9.85)
    ax.set_ylim(-0.95, 6)
    ax.axis("off")
    save(fig, __file__, "vm_stacks.svg")


def networks():
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.6))
    kinds = ["NAT", "bridged", "host only", "internal"]
    for ax, kind in zip(axes, kinds, strict=True):
        ax.set_title(kind, loc="center", pad=4)
        ax.add_patch(plt.Rectangle((0, 0), 4, 2.75, fc="#f6f6f6", ec=C.light, lw=1.2))
        ax.text(0.12, 0.12, "host", fontsize=9, color=C.gray)
        for x, name in [(0.25, "VM 1"), (2.55, "VM 2")]:
            box(ax, x, 0.55, 1.2, 0.6, name, C.orange, size=9.5)
            ax.plot([x + 0.6] * 2, [1.15, 1.75], color=C.gray, lw=1.6, zorder=1)
        colour = C.aqua if kind == "bridged" else C.blue
        ax.plot([0.5, 3.5], [1.75, 1.75], color=colour, lw=5, solid_capstyle="round", zorder=2)
        address = {
            "NAT": "192.168.122.x",
            "bridged": "192.168.50.x",
            "host only": "192.168.56.x",
            "internal": "any",
        }[kind]
        ax.text(2, 1.43, address, ha="center", va="center", fontsize=8.5, color=C.gray,
                bbox={"fc": "#f6f6f6", "ec": "none", "pad": 1.5}, zorder=3)  # fmt: skip
        if kind != "internal":
            ax.scatter([2], [1.75], s=55, color=C.ink, zorder=4)
            ax.text(2.13, 1.9, "host", fontsize=8.5, va="bottom")
        box(ax, 0.9, 3.45, 2.2, 0.5, "LAN, Internet", C.gray, filled=False, size=9.5)
        if kind == "NAT":
            ax.annotate("", (1.6, 3.45), (1.6, 1.85), arrowprops={"arrowstyle": "-|>", "color": C.blue, "lw": 1.8})
            ax.text(1.48, 2.45, "address\nof the host", ha="right", va="center", fontsize=8.5, linespacing=1.2)
        elif kind == "bridged":
            ax.annotate("", (1.6, 3.45), (1.6, 1.85), arrowprops={"arrowstyle": "<|-|>", "color": C.aqua, "lw": 1.8})
        else:
            ax.plot([1.45, 1.75], [2.98, 3.22], color=C.red, lw=2.2)
            ax.plot([1.45, 1.75], [3.22, 2.98], color=C.red, lw=2.2)
        ax.set_xlim(-0.1, 4.1)
        ax.set_ylim(-0.1, 4.05)
        ax.axis("off")
    fig.subplots_adjust(wspace=0.06)
    save(fig, __file__, "vm_networks.svg")


def measured(kind):
    setup = (ROOT / "examples/virtual_machines.sh").read_text(encoding="utf-8")
    script = "{\n" + setup + "\n} > setup.log 2>&1\n" + EXITS
    lines = measure(__file__, "all", script, packages=PACKAGES, memory=2048).splitlines()
    return [line.split(",")[1:] for line in lines if line.startswith(kind + ",")]


def exits():
    times = {name: float(value) for name, value in measured("exit")}
    bars = [
        ("add", "an addition", "stays in the guest", C.blue),
        ("syscall", "a system call", "stays in the guest", C.blue),
        ("cpuid", "the instruction cpuid", "exit to KVM", C.orange),
        ("serial", "look at the serial port", "exit to KVM and on to QEMU", C.red),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 2.7))
    for i, (name, _, where, colour) in enumerate(bars):
        value = times[name]
        ax.barh(-i, value - 0.05, left=0.05, height=0.58, color=colour)
        label = f"{value:.1f} ns" if value < 10 else f"{value:.0f} ns" if value < 1000 else f"{value / 1000:.1f} µs"
        ax.text(value * 1.2, -i, f"{label}, {where}", va="center", fontsize=10.5)
    ax.set_xscale("log")
    ax.set_xlim(0.05, 4e5)
    ax.set_yticks([-i for i in range(len(bars))], [bar[1] for bar in bars], color=C.ink)
    ax.set_xticks([0.1, 1, 10, 100, 1000, 10000], ["0.1 ns", "1 ns", "10 ns", "0.1 µs", "1 µs", "10 µs"])
    ax.tick_params(length=0)
    ax.minorticks_off()
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "vm_exits.svg")
    return times


if __name__ == "__main__":
    stacks()
    networks()
    print(exits())
