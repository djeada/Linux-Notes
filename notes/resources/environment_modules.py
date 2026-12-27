"""Figures for notes/environment_modules.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def mechanism():
    fig, ax = plt.subplots(figsize=(8.4, 3.5))
    boxes = [
        (0, 2.0, 3.0, "Your shell", "module load rover/1.0", C.blue),
        (5.2, 2.0, 3.0, "modulecmd, a program", "works out the new values", C.orange),
        (5.2, 0.0, 3.0, "/opt/modulefiles/rover/1.0", "prepend-path PATH ...", C.aqua),
    ]
    for x, y, width, title, text, colour in boxes:
        ax.add_patch(plt.Rectangle((x, y), width, 1.15, fc="white", ec=colour, lw=1.8))
        ax.add_patch(plt.Rectangle((x, y + 0.7), width, 0.45, fc=colour, ec=colour, lw=1.8))
        ax.text(
            x + width / 2, y + 0.925, title, ha="center", va="center", color="white", fontweight="bold", fontsize=10
        )
        mono = "monospace" if colour != C.orange else None
        ax.text(x + width / 2, y + 0.35, text, ha="center", va="center", fontsize=9.5, family=mono)

    def arrow(start, end, colour=C.gray):
        ax.annotate("", end, start, arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.7})

    arrow((3.05, 2.85), (5.15, 2.85))
    ax.text(4.1, 2.97, "starts", ha="center", fontsize=9.5, color=C.gray)
    arrow((6.7, 1.18), (6.7, 1.95))
    ax.text(6.85, 1.56, "reads", va="center", fontsize=9.5, color=C.gray)
    ax.plot([5.2, 4.1, 4.1], [2.25, 2.25, 0.98], color=C.orange, lw=1.7)
    ax.add_patch(plt.Rectangle((0, 0.0), 4.6, 0.95, fc="#fff4ee", ec=C.orange, lw=1.2))
    lines = "PATH=/opt/rover/1.0/bin:/usr/bin; export PATH;\nROVER_HOME=/opt/rover/1.0; export ROVER_HOME;"
    ax.text(0.12, 0.475, lines, va="center", fontsize=8.6, family="monospace", linespacing=1.6)
    ax.text(4.2, 1.56, "prints", va="center", fontsize=9.5, color=C.orange)
    arrow((1.5, 0.98), (1.5, 1.95), C.blue)
    ax.text(1.65, 1.46, "eval: the shell\nruns these lines itself", va="center", fontsize=9.5, color=C.blue)
    ax.set_xlim(-0.05, 8.25)
    ax.set_ylim(-0.05, 3.2)
    ax.axis("off")
    save(fig, __file__, "modules_eval.svg")


OPENED = r"""
. /etc/profile.d/modules.sh
sudo mkdir -p /opt/many; sudo chown ada: /opt/many
export MODULEPATH=/opt/many
opened() { strace -f -y -e trace=openat -o trace modulecmd bash "$@" > /dev/null 2>&1; grep -c 'openat.*= .*/opt/many' trace; }
ms() {
    local start=$EPOCHREALTIME i
    for i in 1 2 3 4 5; do modulecmd bash "$@" > /dev/null 2>&1; done
    local end=$EPOCHREALTIME
    echo $(((${end/./} - ${start/./}) / 5000))
}
for n in 10 50 200 1000 5000; do
    rm -rf /opt/many/* /opt/many/.modulecache
    for ((i = 1; i <= n / 5; i++)); do
        mkdir /opt/many/app$i
        for v in 1 2 3 4 5; do printf '#%%Module\nprepend-path PATH /opt/app%s/%s.0/bin\n' $i $v > /opt/many/app$i/$v.0; done
    done
    line="$n,$(opened avail),$(opened load app1/1.0),$(ms avail),$(ms load app1/1.0)"
    modulecmd bash cachebuild /opt/many > /dev/null 2>&1
    echo "$line,$(opened avail),$(opened load app1/1.0)"
done
"""


def opened():
    text = measure(__file__, "opened", OPENED, packages="environment-modules")
    rows = [[int(v) for v in line.split(",")] for line in text.splitlines()]
    n = [r[0] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for column, colour, label in [
        (1, C.orange, "module avail"),
        (5, C.blue, "module avail, with cache"),
        (2, C.aqua, "module load app1/1.0"),
    ]:
        values = [r[column] for r in rows]
        ax.plot(n, values, "o-", color=colour)
        ax.text(
            n[-1] * 1.25,
            values[-1],
            f"{label}\n{values[-1]} file" + "s" * (values[-1] > 1),
            va="center",
            fontsize=10,
            color=colour,
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(8, 45000)
    ax.set_xticks([10, 100, 1000, 5000], ["10", "100", "1000", "5000"])
    ax.set_yticks([1, 10, 100, 1000, 10000], ["1", "10", "100", "1000", "10 000"])
    ax.minorticks_off()
    ax.set_xlabel("modulefiles in the directory")
    ax.set_title("Files and directories that one command opens")
    save(fig, __file__, "modules_opened.svg")
    return rows


if __name__ == "__main__":
    mechanism()
    print(opened())
