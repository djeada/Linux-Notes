"""Figures for notes/ports.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def arrow(ax, start, end, colour, width=2.0):
    ax.annotate(
        "", end, start, arrowprops={"arrowstyle": "-|>", "color": colour, "lw": width, "shrinkA": 0, "shrinkB": 0}
    )


def connections():
    fig, ax = plt.subplots(figsize=(8.8, 3.6))
    clients = [
        (3.0, "192.168.50.10", "57266", C.blue),
        (1.9, "192.168.50.10", "57276", C.orange),
        (0.5, "192.168.50.11", "57266", C.aqua),
    ]
    ax.add_patch(plt.Rectangle((-0.2, 1.45), 3.2, 2.0, fc="none", ec=C.light, lw=1.5))
    ax.add_patch(plt.Rectangle((-0.2, 0.05), 3.2, 0.9, fc="none", ec=C.light, lw=1.5))
    ax.add_patch(plt.Rectangle((6.3, 0.05), 3.4, 3.4, fc="none", ec=C.light, lw=1.5))
    ax.text(1.4, 3.6, "clients", ha="center", fontweight="bold")
    ax.text(8, 3.6, "server 192.168.50.20", ha="center", fontweight="bold")
    ax.add_patch(plt.Rectangle((6.3, 0.05), 0.75, 3.4, fc="#eeeeee", ec=C.light, lw=1.5))
    ax.text(6.68, 1.75, "port 8000", ha="center", va="center", rotation=90, fontsize=11)
    for y, address, port, colour in clients:
        ax.text(1.75, y, address, ha="right", va="center", fontsize=10.5)
        ax.add_patch(plt.Rectangle((1.95, y - 0.24), 0.95, 0.48, fc=colour, ec="none"))
        ax.text(2.42, y, port, ha="center", va="center", color="white", fontsize=10.5)
        arrow(ax, (2.9, y), (6.3, y), colour)
        ax.add_patch(plt.Rectangle((7.25, y - 0.27), 2.3, 0.54, fc="white", ec=colour, lw=1.6))
        ax.text(8.4, y, f"{address}:{port}", ha="center", va="center", fontsize=9.5)
    ax.text(4.65, 2.45, "same address, other port", ha="center", va="center", fontsize=10, color=C.gray)
    ax.text(4.65, 0.75, "same port, other address", ha="center", va="center", fontsize=10, color=C.gray)
    ax.set_xlim(-0.3, 9.8)
    ax.set_ylim(-0.05, 3.95)
    ax.axis("off")
    save(fig, __file__, "ports_connections.svg")


def states():
    """The packets of a request to Python's web server, which closes first; the time is not to scale."""
    left, right, delay = 0.0, 5.0, 0.55
    packets = [  # sent by the client?, text, time it leaves
        (True, "SYN", 0.3),
        (False, "SYN, ACK", 0.95),
        (True, "ACK", 1.6),
        (True, "GET /", 2.2),
        (False, "Fresh bread, 2 euros", 2.95),
        (False, "FIN", 3.55),
        (True, "ACK", 4.2),
        (True, "FIN", 4.8),
        (False, "ACK", 5.45),
    ]
    client = [
        ("SYN-SENT", 0.3, 1.5, C.yellow),
        ("ESTAB", 1.5, 4.1, C.blue),
        ("CLOSE-WAIT", 4.1, 4.8, C.red),
        ("LAST-ACK", 4.8, 6.0, C.gray),
    ]
    server = [
        ("LISTEN", 0, 0.85, C.violet),
        ("SYN-RECV", 0.85, 2.15, C.yellow),
        ("ESTAB", 2.15, 3.55, C.blue),
        ("FIN-WAIT", 3.55, 5.35, C.gray),
        ("TIME-WAIT\nfor 60 seconds", 5.35, 7.0, C.orange),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    for x, side, rows in [(left - 0.16, "right", client), (right, "left", server)]:
        for name, start, end, colour in rows:
            ax.add_patch(plt.Rectangle((x, -end), 0.16, end - start, fc=colour, ec="white", lw=1.2))
            where = x - 0.12 if side == "right" else x + 0.28
            ax.text(where, -(start + end) / 2, name, ha=side, va="center", fontsize=10)
    for from_client, text, start in packets:
        a, b = ((left, -start), (right, -start - delay)) if from_client else ((right, -start), (left, -start - delay))
        arrow(ax, a, b, C.blue if "GET" in text or "bread" in text else C.gray, 1.6)
        ax.text(2.5, -start - delay / 2, text, ha="center", va="center", fontsize=10,
                bbox={"fc": "white", "ec": "none", "pad": 1.5})  # fmt: skip
    ax.text(left - 0.08, 0.25, "client", ha="center", fontweight="bold")
    ax.text(right + 0.08, 0.25, "server", ha="center", fontweight="bold")
    ax.set_xlim(-1.7, 7.1)
    ax.set_ylim(-7.1, 0.6)
    ax.axis("off")
    save(fig, __file__, "ports_states.svg")


TIMEWAIT = r"""
sudo ip netns add client; sudo ip netns add server
sudo ip link add eth0 netns client type veth peer name eth0 netns server
sudo ip netns exec client sh -c 'ip addr add 10.0.0.1/24 dev eth0; ip link set eth0 up; ip link set lo up'
sudo ip netns exec server sh -c 'ip addr add 10.0.0.2/24 dev eth0; ip link set eth0 up; ip link set lo up'
sudo ip netns exec client sysctl -qw net.ipv4.ip_local_port_range="20000 20999"
cat > server.py <<'END'
import socket
s = socket.create_server(("10.0.0.2", 80), backlog=1024)
while True:
    c, _ = s.accept()
    c.recv(1)       # wait until the client has closed
    c.close()
END
cat > client.py <<'END'
import errno, socket, time
start, good, step = time.monotonic(), 0, 0
while (now := time.monotonic() - start) < 126:
    if now >= step:
        print(f"{now:.1f},{good}", flush=True)
        step += 0.5
    s = socket.socket()
    try:
        s.connect(("10.0.0.2", 80))
        good += 1
    except OSError as e:
        assert e.errno == errno.EADDRNOTAVAIL, e
        time.sleep(0.05)
    s.close()
END
sudo setsid -f ip netns exec server python3 server.py > /dev/null 2>&1
sleep 0.5; sudo ip netns exec client python3 client.py
"""


def timewait():
    text = measure(__file__, "timewait", TIMEWAIT, packages="lsof netcat-openbsd nftables nmap tcpdump")
    rows = np.array([[float(v) for v in line.split(",")] for line in text.splitlines()])
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    seconds = np.array([0, 126])
    ax.plot(seconds, 1000 + seconds * 1000 / 60, color=C.gray, ls="--", lw=1.4)
    ax.step(rows[:, 0], rows[:, 1], color=C.orange, where="post", lw=2.4)
    ax.text(30, 780, "all ports in TIME-WAIT", ha="center", fontsize=10.5)
    ax.text(83, 2640, "1000 per minute", ha="center", color=C.gray, fontsize=10.5)
    ax.set_xticks(range(0, 121, 30))
    ax.set_yticks([0, 1000, 2000, 3000])
    ax.set_xlim(-1, 127)
    ax.set_ylim(0, 3300)
    ax.set_xlabel("seconds")
    ax.set_title("Connections opened so far, with 1000 ports")
    save(fig, __file__, "ports_timewait.svg")
    return rows


if __name__ == "__main__":
    connections()
    states()
    print(timewait()[::20])
