"""Figures for notes/ssh_and_scp.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# Runs in a lab machine, which connects to itself. Every packet is held back for 25 ms.
COPY = r"""
sudo modprobe sch_netem
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/lab_copy
cat ~/.ssh/lab_copy.pub >> ~/.ssh/authorized_keys
printf 'Host localhost\n    IdentityFile ~/.ssh/lab_copy\n' > ~/.ssh/config
ssh-keyscan -t ed25519 localhost > ~/.ssh/known_hosts 2> /dev/null
for n in 1 25 50 100 200; do
    mkdir -p f$n
    for ((i = 0; i < n; i++)); do head -c 1000 /dev/urandom > f$n/$i; done
done
sudo tc qdisc add dev lo root netem delay 25ms limit 10000
seconds() {
    local start=$EPOCHREALTIME
    "${@:3}" > /dev/null
    awk -v what="$1" -v n="$2" -v a=$start -v b=$EPOCHREALTIME 'BEGIN { printf "%s,%d,%.2f\n", what, n, b - a }'
}
for n in 1 25 50 100 200; do
    seconds scp $n scp -rq f$n localhost:scp$n
    seconds rsync $n rsync -a f$n localhost:rsync$n
    seconds tar $n bash -c "tar -cf - f$n | ssh localhost 'mkdir tar$n; tar -xf - -C tar$n'"
done
for i in 1 2 3; do seconds first 0 ssh localhost true; done
ssh -f -N -o ControlMaster=yes -o ControlPath=~/.ssh/master localhost
for i in 1 2 3; do seconds again 0 ssh -o ControlPath=~/.ssh/master localhost true; done
"""


def box(ax, x, y, width, height, text, colour, filled=True, size=10, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=3)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=4, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour=C.gray):
    ax.annotate(
        "", end, start, zorder=5,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.9, "shrinkA": 0, "shrinkB": 0},
    )  # fmt: skip


def tunnels():
    """Four ways to use one connection. The start of each way is blue and the goal orange."""
    fig, ax = plt.subplots(figsize=(10.2, 5.4))
    for x, width, name in [(0, 4.0, "Ada's laptop"), (6.6, 3.45, "server")]:
        ax.add_patch(plt.Rectangle((x, -0.62), width, 5.62, fc="#f4f6f8", ec="none", zorder=0))
        ax.text(x + width / 2, 5.12, name, ha="center", fontweight="bold", fontsize=11.5)
    rows = [
        (4.25, "-L 9000:localhost:8080", "browser", ":9000", ":8080\norders", None),
        (2.95, "-R 3000:localhost:3000", ":3000\ndraft", None, ":3000", "colleague"),
        (1.65, "-D 1080", "browser", ":1080", None, "any address"),
        (0.35, "-J server vault", "ssh", None, None, "vault:22"),
    ]
    for y, option, first, port, there, beyond in rows:
        back = option.startswith("-R")
        ax.add_patch(plt.Rectangle((4.0, y - 0.17), 2.6, 0.34, fc="#d9cffa", ec="none", zorder=1))
        ax.text(5.3, y + 0.32, option, ha="center", fontsize=8.6, family="monospace")
        box(ax, 0.2, y, 1.25, 0.72, first, C.orange if back else C.blue, size=9.6)
        if port:
            box(ax, 2.65, y, 0.95, 0.5, port, C.gray, filled=False, size=9.6, family="monospace")
            arrow(ax, (1.45, y), (2.65, y))
            arrow(ax, (3.6, y), (6.85 if there else 10.75, y), C.violet)
        elif back:
            arrow(ax, (6.85, y), (1.45, y), C.violet)
        else:
            arrow(ax, (1.45, y), (10.75, y), C.violet)
        if there:
            box(
                ax,
                6.85,
                y,
                1.25,
                0.72 if not back else 0.5,
                there,
                C.gray if back else C.orange,
                not back,
                9.6,
                "monospace" if back else None,
            )
        if beyond:
            box(
                ax,
                8.6 if back else 10.75,
                y,
                1.25 if back else 1.4,
                0.72,
                beyond,
                C.blue if back else C.orange,
                size=9.6,
            )
            if back:
                arrow(ax, (8.6, y), (8.1, y))
    ax.set_xlim(-0.05, 12.2)
    ax.set_ylim(-0.7, 5.4)
    ax.axis("off")
    save(fig, __file__, "ssh_tunnels.svg")


def copy():
    rows = [line.split(",") for line in measure(__file__, "copy", COPY, packages="netcat-openbsd rsync").splitlines()]
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    names = {"scp": ("scp -r", C.orange), "rsync": ("rsync -a", C.blue), "tar": ("tar | ssh", C.aqua)}
    for tool, (label, colour) in names.items():
        files, seconds = zip(*[(int(n), float(s)) for what, n, s in rows if what == tool], strict=True)
        ax.plot(files, seconds, "o-", color=colour)
        height = {"scp": seconds[-1], "rsync": 2.7, "tar": 0.4}[tool]
        ax.text(files[-1] + 4, height, label, color=colour, va="center", fontweight="bold")
    ax.set_xlabel("Number of files with 1 kB each")
    ax.set_ylabel("Seconds")
    ax.set_xlim(0, 235)
    ax.set_ylim(bottom=0)
    save(fig, __file__, "ssh_copy.svg")


if __name__ == "__main__":
    tunnels()
    copy()
