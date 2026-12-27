"""Figures for notes/networking.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def arrow(ax, start, end, colour):
    ax.annotate(
        "", end, start, arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 2.2, "shrinkA": 0, "shrinkB": 0}
    )


def path():
    fig, ax = plt.subplots(figsize=(9.2, 3.5))
    hosts = [
        (0, "lab", ["enp0s4", "192.168.50.10", "52:54:…:10"], None),
        (4.1, "server", ["enp0s4", "192.168.50.20", "52:54:…:20"], ["shop0", "10.20.0.1", "52:54:…:21"]),
        (9.7, "shop", ["eth0", "10.20.0.80", "52:54:…:80"], None),
    ]
    widths = [2.1, 3.7, 2.1]
    for (x, name, left, right), width in zip(hosts, widths, strict=True):
        ax.add_patch(plt.Rectangle((x, 0), width, 1.45, fc="white", ec=C.violet if right else C.blue, lw=1.8))
        ax.text(x + width / 2, 1.62, name + (" (the router)" if right else ""), ha="center", fontweight="bold")
        for centre, card in [(x + width / 4, left), (x + 3 * width / 4, right)] if right else [(x + width / 2, left)]:
            ax.text(centre, 0.72, "\n".join(card), ha="center", va="center", fontsize=9.6, linespacing=1.7)
    ax.plot([5.95, 5.95], [0.15, 1.3], color=C.light, lw=1.2)
    for start, end, macs in [(2.1, 4.1, "…:10  to  …:20"), (7.8, 9.7, "…:21  to  …:80")]:
        middle = (start + end) / 2
        arrow(ax, (start, 0.72), (end, 0.72), C.gray)
        ax.add_patch(plt.Rectangle((middle - 2.1, 2.35), 4.2, 0.62, fc=C.orange, ec="white", lw=1.5))
        ax.add_patch(plt.Rectangle((middle - 2.1, 2.97), 4.2, 0.62, fc=C.blue, ec="white", lw=1.5))
        ax.text(middle, 2.66, f"MAC  {macs}", ha="center", va="center", color="white", fontsize=10)
        ax.text(middle, 3.28, "IP  192.168.50.10  to  10.20.0.80", ha="center", va="center", color="white", fontsize=10)
        ax.plot([middle, middle], [0.85, 2.3], color=C.gray, lw=1, ls=":")
    ax.set_xlim(-0.1, 11.9)
    ax.set_ylim(-0.1, 3.7)
    ax.axis("off")
    save(fig, __file__, "networking_path.svg")


def prefix():
    rows = [
        ("192.168.50.10", "lab", C.blue),
        ("192.168.50.20", "same network", C.blue),
        ("10.20.0.80", "another network", C.orange),
    ]
    fig, ax = plt.subplots(figsize=(8.6, 2.5))
    for row, (address, what, colour) in enumerate(rows):
        bits = "".join(f"{int(part):08b}" for part in address.split("."))
        for i, bit in enumerate(bits):
            x = i + 0.6 * (i // 8)
            same = bit == "".join(f"{int(p):08b}" for p in rows[0][0].split("."))[i]
            shade = ("#e4effc" if same else "#fde3d6") if i < 24 else "white"
            ax.add_patch(plt.Rectangle((x, -row - 0.36), 0.94, 0.72, fc=shade, ec="#d0d0d0", lw=0.7))
            ax.text(x + 0.47, -row, bit, ha="center", va="center", fontsize=9, color=C.ink if i < 24 else C.gray)
        ax.text(-0.6, -row, address, ha="right", va="center", fontsize=10.5, color=colour, fontweight="bold")
        ax.text(34.6, -row, what, va="center", fontsize=10.5)
    ax.annotate("", (-0.05, 0.75), (25.2, 0.75), arrowprops={"arrowstyle": "<->", "color": C.gray, "lw": 1.2})
    ax.text(12.6, 0.95, "/24: these 24 bits are compared", ha="center", color=C.gray, fontsize=10)
    ax.text(29.7, 0.95, "the host", ha="center", color=C.gray, fontsize=10)
    ax.set_xlim(-8, 43)
    ax.set_ylim(-2.5, 1.4)
    ax.axis("off")
    save(fig, __file__, "networking_prefix.svg")


ROUNDS = r"""
sudo modprobe sch_netem
sudo ip netns add near; sudo ip netns add far
sudo ip link add eth0 netns near type veth peer name eth0 netns far
near() { sudo ip netns exec near "$@"; }; far() { sudo ip netns exec far "$@"; }
near ip addr add 10.0.0.1/24 dev eth0; far ip addr add 10.0.0.2/24 dev eth0
for side in near far; do
    $side ip link set lo up; $side ip link set eth0 up
    $side sysctl -qw net.ipv4.tcp_no_metrics_save=1
    $side tc qdisc add dev eth0 root netem delay 50ms limit 10000
done
sudo mkdir -p /etc/netns/near
echo nameserver 10.0.0.2 | sudo tee /etc/netns/near/resolv.conf > /dev/null
echo "hosts: files dns" | sudo tee /etc/netns/near/nsswitch.conf > /dev/null
mkdir /tmp/www; cd /tmp/www
sizes="100 1000 2000 5000 8000 11000 12500 14000 17000 22000 30000 38000 42000 45000 55000 70000 85000
       96000 104000 120000 150000 180000 205000 225000 260000 300000 350000 420000 500000 600000 750000 900000"
for size in $sizes; do head -c $size /dev/urandom > $size; done
far setsid -f python3 -m http.server 80 > /dev/null 2>&1
far dnsmasq --no-resolv --local=/example/ --address=/shop.example/10.0.0.2
sleep 0.5; near ping -c 1 10.0.0.2 > /dev/null
for size in $sizes; do
    near curl -s -o /dev/null http://shop.example/$size \
        -w "$size,%{time_namelookup},%{time_connect},%{time_starttransfer},%{time_total}\n"
done
"""
PACKAGES = "bind9-dnsutils busybox dnsmasq-base ethtool netcat-openbsd network-manager tcpdump traceroute"


def rounds():
    text = measure(__file__, "rounds", ROUNDS, packages=PACKAGES)
    rows = np.array([[float(v) for v in line.split(",")] for line in text.splitlines()])
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.9), width_ratios=[1, 1.5])

    times = rows[0, 1:] * 1000
    steps = [("ask DNS", C.violet), ("connect", C.aqua), ("ask for the page", C.blue)]
    start = 0
    for row, ((name, colour), end) in enumerate(zip(steps, times[:3], strict=True)):
        left.barh(-row, end - start, left=start, color=colour, height=0.55)
        side = {"x": end + 8, "ha": "left"} if row < 2 else {"x": start - 8, "ha": "right"}
        left.text(y=-row, s=name, va="center", **side)
        start = end
    left.set_xticks([0, 100, 200, 300])
    left.set_yticks([])
    left.set_xlim(0, 320)
    left.set_ylim(-2.6, 0.6)
    left.spines["left"].set_visible(False)
    left.set_xlabel("milliseconds")
    left.set_title("A page of 100 bytes")

    sizes = np.logspace(2, 6, 800)
    trips = 3 + np.ceil(np.log2(sizes / 14480 + 1)).clip(1) - 1
    right.step(sizes / 1000, trips * 100, color=C.gray, ls="--", lw=1.5, where="mid")
    right.plot(rows[:, 0] / 1000, rows[:, 4] * 1000, "o", color=C.orange, ms=5.5)
    right.set_xscale("log")
    right.set_xticks([0.1, 1, 10, 100, 1000], ["100 B", "1 kB", "10 kB", "100 kB", "1 MB"])
    right.set_yticks(range(0, 1300, 200))
    right.set_ylim(0, 1300)
    right.set_xlabel("size of the page")
    right.set_ylabel("milliseconds")
    right.set_title("Larger pages")
    right.annotate("doubling in every round trip", (62, 510), (0.55, 760), color=C.gray, fontsize=10,
                   arrowprops={"arrowstyle": "-", "color": C.gray, "lw": 0.8})  # fmt: skip
    save(fig, __file__, "networking_rounds.svg")
    return rows


if __name__ == "__main__":
    path()
    prefix()
    print(rounds())
