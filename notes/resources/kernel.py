"""Figures for notes/kernel.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, text, colour, width, height=0.62, filled=True, size=10, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour="#8a8a8a", style="-|>"):
    ax.annotate("", end, start, zorder=1, arrowprops={"arrowstyle": style, "color": colour, "lw": 1.7})


def border():
    """What `cat note.txt` asks the kernel for, from top to bottom."""
    fig, ax = plt.subplots(figsize=(8.4, 4.3))
    ax.axhspan(2.55, 5.1, color=C.blue, alpha=0.07, lw=0)
    ax.axhspan(0.75, 2.55, color=C.violet, alpha=0.09, lw=0)
    ax.axhline(2.55, color=C.violet, lw=1.6)
    ax.text(0.1, 4.82, "User mode", fontweight="bold", color=C.blue, va="center")
    ax.text(0.1, 1.0, "Kernel mode", fontweight="bold", color=C.violet, va="center")
    box(ax, 0.1, 4.1, "cat note.txt", C.blue, 9.0, 0.6, family="monospace", size=11)
    calls = [
        ('openat("note.txt")', "finds the file,\nchecks permissions", "3"),
        ("read(3, ...)", "takes the content from\nmemory or the disk", "6"),
        ("write(1, ...)", "hands the text to\nthe terminal", "6"),
        ("exit_group(0)", "takes all the memory\nback, wakes the shell", None),
    ]
    for i, (call, work, answer) in enumerate(calls):
        x = 0.1 + 2.3 * i
        ax.text(x + 1.05, 3.45, call, ha="center", va="center", family="monospace", fontsize=9)
        arrow(ax, (x + 0.75, 3.25), (x + 0.75, 2.2), C.violet)
        if answer:
            arrow(ax, (x + 1.45, 2.2), (x + 1.45, 3.25), C.violet)
            ax.text(x + 1.58, 2.85, answer, va="center", family="monospace", fontsize=10)
        box(ax, x, 1.78, work, C.violet, 2.1, 0.8, size=9)
    for i, name in enumerate(["CPU", "memory", "disk", "network", "screen, keys"]):
        box(ax, 0.1 + 1.84 * i, 0.32, name, C.gray, 1.64, 0.5, filled=False)
    ax.set_xlim(0, 9.2)
    ax.set_ylim(0, 5.1)
    ax.axis("off")
    save(fig, __file__, "kernel_border.svg")


def memory():
    """The addresses a program can use, and those of the kernel, to scale."""
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    half = 128  # TiB on each side
    ax.add_patch(plt.Rectangle((0, 0), half, 1, fc=C.blue, alpha=0.18, ec=C.blue, lw=1.6))
    ax.add_patch(plt.Rectangle((half + 40, 0), half, 1, fc=C.violet, alpha=0.18, ec=C.violet, lw=1.6))
    ax.text(half + 20, 0.5, "...", ha="center", va="center", fontsize=16, color=C.gray)
    ax.text(half / 2, 1.13, "the program, 128 TiB", ha="center", fontweight="bold", color=C.blue)
    ax.text(half * 1.5 + 40, 1.13, "the kernel, 128 TiB", ha="center", fontweight="bold", color=C.violet)
    places = [
        (0x560F5FBC9000, "program\nand heap", C.blue),
        (0x7F5C8E474000, "libraries\nand stack", C.blue),
    ]
    for address, name, colour in places:
        x = address / 2**40
        ax.plot([x, x], [0, 1], color=colour, lw=2.4)
        ax.annotate(name, (x, 0.02), (x, -0.3), ha="center", va="top", fontsize=10, arrowprops={"arrowstyle": "-", "color": colour})  # fmt: skip
    for address, name in [
        (0xFFFF891C00000000, "a map of all\nthe memory"),
        (0xFFFFFFFFB2400000, "code of\nthe kernel"),
    ]:
        x = half + 40 + (address - 0xFFFF800000000000) / 2**40
        ax.plot([x, x], [0, 1], color=C.violet, lw=2.4)
        ax.annotate(name, (x, 0.02), (min(x, 290), -0.3), ha="center", va="top", fontsize=10, arrowprops={"arrowstyle": "-", "color": C.violet})  # fmt: skip
    ax.text(0, -0.13, "0", ha="center", fontsize=9, color=C.gray, family="monospace")
    ax.set_xlim(-6, 304)
    ax.set_ylim(-0.95, 1.3)
    ax.axis("off")
    save(fig, __file__, "kernel_memory.svg")


CHUNKS = r"""
cat > reader.c <<'P'
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
int main(int argc, char **argv) {
    size_t chunk = atol(argv[1]);
    char *b = malloc(chunk);
    int f = open("big", O_RDONLY);
    struct timespec a, c;
    clock_gettime(CLOCK_MONOTONIC, &a);
    while (read(f, b, chunk) > 0) {}
    clock_gettime(CLOCK_MONOTONIC, &c);
    printf("%zu %.6f\n", chunk, (c.tv_sec - a.tv_sec) + (c.tv_nsec - a.tv_nsec) / 1e9);
}
P
gcc -O2 -o reader reader.c
head -c 16777216 /dev/zero > big
for i in 1 2 3; do for c in 1 4 16 64 256 1024 4096 16384 65536; do ./reader $c; done; done
"""


def chunks():
    """Reading 16 MiB from the page cache with calls of different sizes."""
    rows = [line.split() for line in measure(__file__, "chunks", CHUNKS, packages=PACKAGES).splitlines()]
    sizes = np.array(sorted({int(r[0]) for r in rows}))
    times = np.array([min(float(r[1]) for r in rows if int(r[0]) == s) for s in sizes])
    total = 2**24
    fixed = times[0] / total  # one call per byte: nearly only the price of the calls
    rest = times[-1] - fixed * total / sizes[-1]
    x = np.logspace(0, np.log10(sizes[-1]), 200)
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(x, fixed * total / x, color=C.violet, ls="--", lw=1.4)
    ax.axhline(rest, color=C.gray, ls="--", lw=1.4)
    ax.plot(x, fixed * total / x + rest, color=C.blue)
    ax.scatter(sizes, times, color=C.orange, zorder=3, s=55)
    ax.text(5, 1.1, "price of the calls", color=C.violet, fontsize=10)
    ax.text(1.3, rest * 1.25, "copying the bytes", color=C.gray, fontsize=10)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 16, 256, 4096, 65536], ["1 byte", "16", "256", "4 KiB", "64 KiB"])
    ax.set_yticks([1e-3, 1e-2, 1e-1, 1], ["1 ms", "10 ms", "0.1 s", "1 s"])
    ax.set_xlabel("bytes per call of read")
    ax.set_title("Time to read a file of 16 MiB that is in memory")
    save(fig, __file__, "kernel_chunks.svg")
    print("ns per call", fixed * 1e9, "rest ms", rest * 1e3, dict(zip(sizes.tolist(), times.tolist(), strict=True)))


WINDOW = r"""
sudo ip netns add far
sudo ip link add near0 type veth peer name far0 netns far
sudo ip addr add 10.0.0.1/24 dev near0
sudo ip link set near0 up
sudo ip -n far addr add 10.0.0.2/24 dev far0
sudo ip -n far link set far0 up
sudo tc qdisc add dev near0 root netem delay 25ms limit 100000
sudo ip netns exec far tc qdisc add dev far0 root netem delay 25ms limit 100000
sudo sysctl -q net.ipv4.tcp_no_metrics_save=1 net.ipv4.tcp_wmem="4096 16384 67108864"
echo 0 | sudo tee /sys/module/tcp_cubic/parameters/hystart > /dev/null
cat > receive.py <<'P'
import socket, sys, time
s = socket.create_server(("", 9000))
c, _ = s.accept()
start, bytes_, first, last = time.time(), 0, None, None
while data := c.recv(1 << 20):
    last = time.time() - start
    if last > 2.5:  # after that TCP has found its speed
        if first is None:
            first = last
        else:
            bytes_ += len(data)
print(sys.argv[1], round(bytes_ / (last - first)), flush=True)
P
cat > send.py <<'P'
import socket, time
c = socket.create_connection(("10.0.0.2", 9000))
end, data = time.time() + 5, bytes(1 << 18)
while time.time() < end:
    c.sendall(data)
P
ping -c 3 -q 10.0.0.2 | tail -n 1
# The same first and largest size: otherwise we would measure how fast the kernel lets it grow.
for size in 131072 262144 524288 1048576 2097152 4194304 6291456 8388608; do
    for try in 1 2; do
        sudo ip netns exec far sysctl -q net.ipv4.tcp_rmem="4096 $size $size"
        sudo ip netns exec far python3 receive.py $size &
        sleep 0.4
        python3 send.py
        wait
    done
done
"""


def window():
    """TCP over a line with 50 ms round trip: the rate is limited by the buffer."""
    lines = [line.split() for line in measure(__file__, "window", WINDOW, packages=PACKAGES).splitlines()]
    rows = [(int(a), int(b)) for a, b in (line for line in lines if len(line) == 2 and line[0].isdigit())]
    sizes = np.array(sorted({size for size, _ in rows}))
    rates = np.array([np.mean([rate for size, rate in rows if size == s]) for s in sizes]) / 1e6
    trip = 0.050
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    x = np.array([sizes[0], sizes[-1]])
    ax.plot(x, x / trip / 1e6, color=C.gray, ls="--", lw=1.4)
    ax.text(3.2e5, 13, "buffer / round trip", color=C.gray, fontsize=10, ha="center")
    ax.plot(sizes, rates, "-o", color=C.blue, ms=7)
    ax.axvline(6291456, color=C.orange, lw=1.4)
    ax.text(5.6e6, 1.7, "largest by default", color=C.orange, fontsize=10, ha="right")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([131072, 1048576, 8388608], ["128 KiB", "1 MiB", "8 MiB"])
    ax.minorticks_off()
    ax.set_yticks([1, 10, 100], ["1", "10", "100"])
    ax.set_xlabel("receive buffer")
    ax.set_title("MB/s over a line with a round trip of 50 ms")
    save(fig, __file__, "kernel_window.svg")
    print(dict(zip(sizes.tolist(), rates.tolist(), strict=True)))


PACKAGES = "linux-headers-cloud-amd64 linux-image-cloud-amd64"

if __name__ == "__main__":
    border()
    memory()
    chunks()
    window()
