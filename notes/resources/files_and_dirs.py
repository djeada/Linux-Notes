"""Figures for notes/files_and_dirs.md."""

import sys
from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# 200 photos of 2 MB and one file of 200 MB. "ssh localhost" stands for another computer.
SYNC = r"""
ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519 && cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys
ssh -o StrictHostKeyChecking=accept-new localhost true 2> /dev/null
mkdir photos
for i in $(seq 200); do head -c 2000000 /dev/urandom > photos/$i.jpg; done
head -c 200000000 /dev/urandom > photos/catalogue.db
row() {
    local start=$(date +%s.%N) end
    if [ "$1" = cp ]; then cp -a photos/. "$3"; sent=$(du -sb --apparent-size photos | cut -f1)
    else sent=$(rsync -a --stats photos/ "$3" | tr -d , | awk '/Total bytes (sent|received)/ {n += $NF} END {print n}'); fi
    end=$(date +%s.%N)
    echo "$2|$1|$sent|$(echo "$start $end" | awk '{printf "%.2f", $2 - $1}')"
}
mkdir c
for tool in cp rsync ssh; do
    case $tool in cp) to=c;; rsync) to=r;; ssh) to=localhost:s;; esac
    row $tool "first copy" $to
done
for tool in cp rsync ssh; do
    case $tool in cp) to=c;; rsync) to=r;; ssh) to=localhost:s;; esac
    row $tool "nothing changed" $to
done
head -c 2000000 /dev/urandom > photos/201.jpg
for tool in cp rsync ssh; do
    case $tool in cp) to=c;; rsync) to=r;; ssh) to=localhost:s;; esac
    row $tool "one new photo" $to
done
sleep 1
printf 'one more line' | dd of=photos/catalogue.db bs=1 seek=100000000 conv=notrunc status=none
for tool in cp rsync ssh; do
    case $tool in cp) to=c;; rsync) to=r;; ssh) to=localhost:s;; esac
    row $tool "13 bytes changed in the catalogue" $to
done
"""


def size(n):
    for unit, factor in [("MB", 1e6), ("kB", 1e3)]:
        if n >= factor:
            return f"{n / factor:.0f} {unit}"
    return f"{n} bytes"


def sync():
    rows = [line.split("|") for line in measure(__file__, "sync", SYNC, packages="file rsync").splitlines()]
    cases = list(dict.fromkeys(row[0] for row in rows))
    tools = [
        ("cp", "cp -a", C.blue),
        ("rsync", "rsync -a, same computer", C.orange),
        ("ssh", "rsync -a, over ssh", C.aqua),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 4.3))
    for i, case in enumerate(cases):
        for j, (tool, label, colour) in enumerate(tools):
            sent = next(int(row[2]) for row in rows if row[:2] == [case, tool])
            y = -i - (j - 1) * 0.26
            ax.barh(y, sent, height=0.23, color=colour, label=label if i == 0 else None)
            ax.text(sent * 1.18, y, size(sent), va="center", fontsize=9.5, color=C.ink)
    names = {"13 bytes changed in the catalogue": "13 bytes changed\nin the catalogue"}
    ax.set_yticks([-i for i in range(len(cases))], [names.get(case, case) for case in cases], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xscale("log")
    ax.set_xlim(1e3, 4e9)
    ax.set_xticks([1e3, 1e6, 1e9], ["1 kB", "1 MB", "1 GB"])
    ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.grid(visible=False, axis="y")
    ax.set_title("How much is copied: 200 photos and a catalogue of 200 MB")
    ax.legend(loc="lower center", bbox_to_anchor=(0.42, -0.26), ncols=3, fontsize=10, handlelength=1.2)
    save(fig, __file__, "files_rsync.svg")
    return rows


def tree_paths():
    """The directory tree of the note with the absolute and the relative way to one file."""
    nodes = {
        "/": (4.6, 4), "etc": (2.2, 3), "home": (4.6, 3), "usr": (7.0, 3), "ada": (4.6, 2),
        "card": (2.6, 1), "trips": (6.0, 1), "2026": (6.0, 0), "lisbon": (4.6, -1), "route.csv": (7.6, -1),
        "notes.txt": (4.6, -2),
    }  # fmt: skip
    edges = [
        ("/", "etc"), ("/", "home"), ("/", "usr"), ("home", "ada"), ("ada", "card"), ("ada", "trips"),
        ("trips", "2026"), ("2026", "lisbon"), ("2026", "route.csv"), ("lisbon", "notes.txt"),
    ]  # fmt: skip
    fig, ax = plt.subplots(figsize=(8.4, 5.0))
    for a, b in edges:
        ax.plot(*zip(nodes[a], nodes[b], strict=True), color=C.light, lw=1.6, zorder=0)
    route = ["/", "home", "ada", "trips", "2026", "route.csv"]
    for a, b in pairwise(route):
        way(ax, nodes[a], nodes[b], C.blue, 0.13)
    for a, b in [("lisbon", "2026"), ("2026", "route.csv")]:
        way(ax, nodes[a], nodes[b], C.orange, 0.13 if a == "lisbon" else -0.13)
    for name, (x, y) in nodes.items():
        file = "." in name
        here = name == "lisbon"
        ax.text(
            x, y, name, ha="center", va="center", family="monospace", fontsize=11.5, zorder=3,
            color="white" if here else C.ink,
            bbox={"boxstyle": "round,pad=0.32", "fc": C.orange if here else ("#eef6ff" if file else "white"),
                  "ec": C.orange if here else "#9a9a9a", "lw": 1.2},
        )  # fmt: skip
    ax.text(3.75, -1, "you are here", ha="right", va="center", color=C.orange)
    ax.text(7.0, 1.75, "/home/ada/trips/2026/route.csv", color=C.blue, family="monospace", fontsize=11)
    ax.text(7.0, 1.4, "absolute: from the root", color=C.blue, fontsize=10)
    ax.text(7.0, 0.55, "../route.csv", color=C.orange, family="monospace", fontsize=11)
    ax.text(7.0, 0.2, "relative: from where you are", color=C.orange, fontsize=10)
    ax.set_xlim(1.6, 10.9)
    ax.set_ylim(-2.4, 4.4)
    ax.axis("off")
    save(fig, __file__, "files_paths.svg")


# "show" stands for any program and prints what it was given
WORDS = r"""
mkdir card && touch card/{IMG_0101.jpg,IMG_0102.jpg,IMG_0103.jpg,MOV_0109.mp4,.nomedia}
show() { printf '%s|' "$@"; echo; }
show card/*.jpg
show card/IMG_010?.png
show 'card/*.jpg'
show {lisbon,porto,faro}
"""


def words():
    rows = [
        ("ls card/*.jpg", "a pattern: replaced by the names of existing files"),
        ("ls card/IMG_010?.png", "no such file: the pattern is left as it is"),
        ("ls 'card/*.jpg'", "in quotes: not touched"),
        ("mkdir {lisbon,porto,faro}", "a list in braces: written out, files do not matter"),
    ]
    got = [line.rstrip("|").split("|") for line in measure(__file__, "words", WORDS).splitlines()]
    fig, ax = plt.subplots(figsize=(8.8, 3.7))
    fig.subplots_adjust(left=0, right=1)
    ax.text(0, 0.62, "You type", fontweight="bold")
    ax.text(30, 0.62, "The program receives", fontweight="bold")
    for i, ((typed, why), arguments) in enumerate(zip(rows, got, strict=True)):
        y = -i * 1.15
        ax.text(0, y, typed, family="monospace", fontsize=11, va="center")
        ax.text(0, y - 0.37, why, fontsize=9.5, va="center", color=C.gray)
        ax.annotate("", (29.3, y), (27.2, y), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.5})
        x = 30
        for k, word in enumerate([typed.split()[0], *arguments]):
            width = len(word) + 1.4
            colour = C.blue if k == 0 else C.orange if word not in typed.replace("'", "").split() else C.gray
            ax.add_patch(plt.Rectangle((x, y - 0.21), width, 0.42, fc="white", ec=colour, lw=1.5))
            ax.text(x + width / 2, y, word, family="monospace", fontsize=10, ha="center", va="center", color=colour)
            x += width + 0.7
    ax.set_xlim(-0.2, 93)
    ax.set_ylim(-4.0, 1.0)
    ax.axis("off")
    save(fig, __file__, "files_words.svg")


def way(ax, start, end, colour, side):
    """An arrow beside the line from start to end."""
    (x0, y0), (x1, y1) = start, end
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    dx, dy = side * (y1 - y0) / length, -side * (x1 - x0) / length
    shrink = 13 if x0 == x1 else 27
    ax.annotate(
        "", (x1 + dx, y1 + dy), (x0 + dx, y0 + dy), zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 2, "shrinkA": shrink, "shrinkB": shrink},
    )  # fmt: skip


if __name__ == "__main__":
    tree_paths()
    words()
    print(sync())
