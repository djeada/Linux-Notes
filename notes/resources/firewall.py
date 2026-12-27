"""Figures for notes/firewall.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "conntrack firewalld iptables netcat-openbsd nftables nmap tcpdump ufw"


def hooks():
    fig, ax = plt.subplots(figsize=(9.4, 3.9))

    def box(x, y, text, colour, width=1.75, filled=True):
        ax.add_patch(plt.Rectangle((x, y - 0.3), width, 0.6, fc=colour if filled else "white", ec=colour, lw=1.6))
        ax.text(x + width / 2, y, text, ha="center", va="center", fontsize=10.5, color="white" if filled else C.ink)

    def arrow(points, colour):
        xs, ys = zip(*points[:-1], strict=True)
        ax.plot(xs, ys, color=colour, lw=2, solid_capstyle="round")
        ax.annotate("", points[-1], points[-2], arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 2, "shrinkA": 0, "shrinkB": 0})  # fmt: skip

    box(3.9, 3.2, "programs on this machine", C.gray, 3.6, filled=False)
    box(1.5, 0.6, "prerouting", C.aqua)
    box(3.2, 1.9, "input", C.orange, 1.4)
    box(4.95, 0.6, "forward", C.violet, 1.5)
    box(6.8, 1.9, "output", C.blue, 1.4)
    box(8.2, 0.6, "postrouting", C.aqua)
    ax.text(0.05, 0.6, "packet\narrives", ha="center", va="center", fontsize=10)
    ax.text(11.45, 0.6, "packet\nleaves", ha="center", va="center", fontsize=10)
    arrow([(0.55, 0.6), (1.5, 0.6)], C.gray)
    arrow([(3.25, 0.6), (3.9, 0.6), (3.9, 1.6)], C.orange)
    arrow([(3.9, 2.2), (3.9, 2.55), (4.4, 2.55), (4.4, 2.9)], C.orange)
    arrow([(3.25, 0.6), (4.95, 0.6)], C.violet)
    arrow([(6.45, 0.6), (8.2, 0.6)], C.violet)
    arrow([(7.0, 2.9), (7.0, 2.55), (7.5, 2.55), (7.5, 2.2)], C.blue)
    arrow([(7.5, 1.6), (7.5, 0.6), (8.2, 0.6)], C.blue)
    arrow([(9.95, 0.6), (10.95, 0.6)], C.gray)
    notes = [
        (2.37, "new destination:\ndnat, redirect"),
        (5.7, "for other machines,\ncontainers"),
        (9.07, "new source:\nmasquerade, snat"),
    ]
    for x, text in notes:
        ax.text(x, 0.12, text, ha="center", va="top", fontsize=9, color=C.gray)
    ax.set_xlim(-0.5, 12)
    ax.set_ylim(-0.6, 3.6)
    ax.axis("off")
    save(fig, __file__, "firewall_hooks.svg")


KNOCK = r"""
sudo systemctl stop firewalld ufw; sudo nft flush ruleset
sudo ip netns add server
sudo ip link add out0 type veth peer name eth0 netns server
sudo ip addr add 10.0.0.1/24 dev out0; sudo ip link set out0 up
sudo ip netns exec server sh -c 'ip addr add 10.0.0.2/24 dev eth0; ip link set eth0 up; ip link set lo up'
sudo ip netns exec server nft -f - <<'END'
table inet f {
    chain input {
        type filter hook input priority filter;
        tcp dport 1001 drop
        tcp dport 1002 reject with tcp reset
    }
}
END
sudo timeout 150 tcpdump -tt -lni out0 tcp 2> /dev/null > packets.txt &
sleep 1
python3 - <<'END'
import socket, time
for port in 1002, 1001:
    start, s = time.monotonic(), socket.socket()
    try:
        s.connect(("10.0.0.2", port))
    except OSError as error:
        print(f"{port},{time.monotonic() - start:.4f},{error.strerror}")
END
sleep 1
grep -F '[S]' packets.txt | awk '{print $5 $1}' | sed 's/.*\.\(100[12]\):/\1,/'
"""


def drop_reject():
    lines = [line.split(",") for line in measure(__file__, "knock", KNOCK, packages=PACKAGES).splitlines()]
    end = {row[0]: float(row[1]) for row in lines if len(row) == 3}
    sent = np.array([float(row[1]) for row in lines if len(row) == 2 and row[0] == "1001"])
    sent -= sent[0]
    fig, ax = plt.subplots(figsize=(8, 2.6))
    ax.plot([0, end["1001"]], [0, 0], color=C.light, lw=6, solid_capstyle="butt")
    ax.plot(sent, 0 * sent, "o", color=C.orange, ms=8)
    ax.plot([end["1001"]], [0], "X", color=C.red, ms=11)
    ax.plot([0], [1], "X", color=C.red, ms=11)
    ax.text(4, 1, f"answer after {1000 * end['1002']:.1f} ms", va="center")
    ax.text(end["1001"], 0.28, f"gives up after {end['1001']:.0f} s", ha="right")
    for a, b in zip(sent[5:], [*sent[6:], end["1001"]], strict=True):
        if b - a > 6:
            ax.text((a + b) / 2, -0.24, f"{b - a:.0f} s", ha="center", va="top", fontsize=9.5, color=C.gray)
    ax.set_yticks([0, 1], ["drop", "reject"], color=C.ink, fontsize=12)
    ax.set_ylim(-0.75, 1.5)
    ax.set_xlim(-3, 138)
    ax.set_xticks(range(0, 121, 20))
    ax.set_xlabel("seconds since the first packet")
    ax.set_title("A client knocks at a closed door")
    ax.grid(visible=False, axis="y")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "firewall_drop_reject.svg")
    return end, sent


LIMIT = r"""
sudo systemctl stop firewalld ufw; sudo nft flush ruleset
sudo ip netns add server
sudo ip link add out0 type veth peer name eth0 netns server
sudo ip addr add 10.0.0.1/24 dev out0; sudo ip link set out0 up
sudo ip netns exec server sh -c 'ip addr add 10.0.0.2/24 dev eth0; ip link set eth0 up; ip link set lo up'
sudo ip netns exec server nft -f - <<'END'
table inet f {
    chain input {
        type filter hook input priority filter;
        udp dport 2000 limit rate 10/second burst 20 packets accept
        udp dport 2000 drop
    }
}
END
cat > receive.py <<'END'
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("10.0.0.2", 2000))
s.settimeout(3)
try:
    while True:
        print(s.recv(100).decode())
except TimeoutError:
    pass
END
sudo ip netns exec server python3 receive.py > got.txt &
sleep 1
python3 - <<'END'
import socket, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
start = time.monotonic()
for n in range(160):
    time.sleep(max(0, n / 40 - (time.monotonic() - start)))
    s.sendto(f"{time.monotonic() - start:.4f}".encode(), ("10.0.0.2", 2000))
END
wait; cat got.txt
"""


def limit():
    got = np.array([float(v) for v in measure(__file__, "limit", LIMIT, packages=PACKAGES).split()])
    t = np.linspace(0, 4, 400)
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(t, 40 * t, color=C.gray, ls="--", lw=1.5)
    ax.plot(t, 20 + 10 * t, color=C.blue, ls="--", lw=1.5)
    ax.step(np.append(got, 4), np.append(np.arange(1, len(got) + 1), len(got)), color=C.orange, where="post", lw=2.6)
    ax.text(2.1, 92, "sent: 40t", color=C.gray, ha="right")
    ax.text(3.0, 62, "tokens: 20 + 10t", color=C.blue, ha="center")
    ax.text(2.6, 33, "let through", color=C.orange, ha="center")
    ax.set_xlim(0, 4)
    ax.set_ylim(0, 110)
    ax.set_xlabel("seconds")
    ax.set_title("Packets under a limit of 10 per second, burst 20")
    save(fig, __file__, "firewall_limit.svg")
    return got


if __name__ == "__main__":
    hooks()
    print(drop_reject())
    print(limit())
