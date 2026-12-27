"""Figures for notes/nfs.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "netcat-openbsd nfs-common nfs-kernel-server nftables tcpdump"


def identity():
    fig, ax = plt.subplots(figsize=(8.8, 2.7))
    for x, title, name, colour in [(0, "client", "eva", C.orange), (7, "server", "ben", C.blue)]:
        ax.add_patch(plt.Rectangle((x, 0), 3.2, 2.3, fc="none", ec=C.light, lw=1.5))
        ax.text(x + 1.6, 2.45, title, ha="center", fontweight="bold")
        ax.text(x + 1.6, 1.86, "/etc/passwd", ha="center", va="center", fontsize=9.5, color=C.gray)
        ax.text(x + 1.6, 1.4, f"{name}:x:1001:1001", ha="center", va="center", family="monospace", fontsize=10.5)
        ax.add_patch(plt.Rectangle((x + 0.85, 0.3), 1.5, 0.6, fc=colour, ec="none"))
        ax.text(x + 1.6, 0.6, name, ha="center", va="center", color="white", fontsize=11.5)
    ax.annotate("", (7.8, 0.6), (2.4, 0.6), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 2})
    ax.text(5.1, 0.88, "read diary.txt, user 1001", ha="center", fontsize=10.5)
    ax.set_xlim(-0.1, 10.3)
    ax.set_ylim(-0.1, 2.8)
    ax.axis("off")
    save(fig, __file__, "nfs_identity.svg")


REQUESTS = r"""
sudo modprobe sch_netem
sudo mkdir -p /srv/shared /mnt/shared
sudo chmod 777 /srv/shared
echo '/srv/shared 127.0.0.1(rw,sync,no_subtree_check)' | sudo tee /etc/exports > /dev/null
sudo exportfs -ra
sudo mount 127.0.0.1:/srv/shared /mnt/shared
mkdir many one
for i in $(seq 200); do head -c 4096 /dev/urandom > many/$i; done
cat many/* > one/large
requests() {
    awk '/mounted on/ {on = /shared/} on && /^\t *(OPEN|WRITE|CLOSE|SETATTR):/ {printf "%s%s ", $1, $2}' /proc/self/mountstats
}
for run in 1 2 3; do
    for delay in 0 1 2 3 4 5; do     # one way, so the round trip is twice as long
        sudo tc qdisc replace dev lo root netem delay ${delay}ms limit 10000
        sleep 0.3
        for what in many one; do
            before=$(requests); start=$(date +%s%N)
            cp -r $what /mnt/shared/$what-$delay-$run
            end=$(date +%s%N)
            echo "$delay,$what,$(( (end - start) / 1000 )),$before,$(requests)"
        done
    done
done
"""


def requests():
    rows = [line.split(",") for line in measure(__file__, "requests", REQUESTS, packages=PACKAGES).splitlines()]
    delays = sorted({float(r[0]) for r in rows})
    trip = 2 * np.array(delays)
    many, one = (
        np.array([np.median([int(r[2]) / 1e6 for r in rows if r[1] == what and float(r[0]) == d]) for d in delays])
        for what in ("many", "one")
    )
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(trip, 200 * 4 * trip / 1000, color=C.gray, ls="--", lw=1.5)
    ax.plot(trip, many, "o", color=C.orange)
    ax.plot(trip, one, "o", color=C.blue)
    ax.text(5.6, 6.3, "200 files of 4 kB", ha="right", color=C.orange)
    ax.text(7.3, 4.6, "200 · 4 round trips", color=C.gray, ha="left", fontsize=10)
    ax.text(7.5, 0.55, "one file of 800 kB", ha="center", color=C.blue)
    ax.set_xlim(-0.2, 10.6)
    ax.set_ylim(-0.2, 9.6)
    ax.set_xlabel("round trip to the server in milliseconds")
    ax.set_title("Seconds to copy 800 kB to an NFS directory")
    save(fig, __file__, "nfs_requests.svg")
    return rows


OUTAGE = r"""
sudo mkdir -p /srv/shared /mnt/shared
sudo chmod 777 /srv/shared
echo '/srv/shared 127.0.0.1(rw,sync,no_subtree_check)' | sudo tee /etc/exports > /dev/null
sudo exportfs -ra
sudo mount 127.0.0.1:/srv/shared /mnt/shared
cat > write.py <<'END'
import os, time
start = time.time()
with open("/mnt/shared/numbers", "w") as f:
    n = 0
    while time.time() - start < 25:
        n += 1
        print(n, file=f, flush=True)
        os.fsync(f.fileno())
        print(f"{time.time():.2f},{n}", flush=True)
        time.sleep(0.1)
END
python3 write.py > times.txt &
sleep 5
echo "stop,$(date +%s.%N)"; sudo systemctl stop nfs-server
sleep 9.5
sudo systemctl start nfs-server; echo "start,$(date +%s.%N)"
wait
cat times.txt
echo "lines,$(wc -l < /srv/shared/numbers)"
"""


def outage():
    rows = [line.split(",") for line in measure(__file__, "outage", OUTAGE, packages=PACKAGES).splitlines()]
    points = np.array([[float(v) for v in row] for row in rows if row[0][0].isdigit()])
    begin = points[0, 0]
    points[:, 0] -= begin
    down, up = (float(row[1]) - begin for row in rows if row[0] in ("stop", "start"))
    gap = np.argmax(np.diff(points[:, 0]))
    last, first = points[gap], points[gap + 1]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.axvspan(down, up, color=C.red, alpha=0.08, lw=0)
    ax.plot(points[:, 0], points[:, 1], ".", color=C.blue, ms=5)
    ax.text((down + up) / 2, 80, "server away", ha="center", color=C.red)
    ax.text(last[0] + 0.3, last[1] - 3, f"{last[1]:.0f}", va="top", fontsize=10.5)
    ax.text(first[0] + 0.3, first[1] - 3, f"{first[1]:.0f}", va="top", fontsize=10.5)
    ax.set_xlim(0, 25)
    ax.set_ylim(0, None)
    ax.set_xlabel("seconds")
    ax.set_title("Numbers written to a file on the server")
    save(fig, __file__, "nfs_outage.svg")
    return down, up, last, first, rows[-1], len(points)


if __name__ == "__main__":
    identity()
    for row in requests():
        print(row)
    print(outage())
