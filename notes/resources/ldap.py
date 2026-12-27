"""Figures for notes/ldap.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, save, use_style

use_style()


def tree():
    fig, ax = plt.subplots(figsize=(9.8, 4.3))

    def box(x, y, width, height, text, colour, filled=True, size=10):
        ax.add_patch(
            plt.Rectangle(
                (x - width / 2, y - height / 2),
                width,
                height,
                fc=colour if filled else "white",
                ec=colour,
                lw=1.6,
                zorder=2,
            )
        )
        ax.text(
            x, y, text, ha="center", va="center", fontsize=size, zorder=3, family="monospace",
            color="white" if filled else C.ink, linespacing=1.55,
        )  # fmt: skip

    def line(start, end, colour=C.light, width=1.8):
        middle = (start[1] + end[1]) / 2
        ax.plot(
            [start[0], start[0], end[0], end[0]],
            [start[1], middle, middle, end[1]],
            color=colour,
            lw=width,
            zorder=1.5 if colour == C.orange else 1,
        )

    root, people, groups = (5.0, 3.75), (2.6, 2.65), (8.2, 2.65)
    below = [(0.85, people, "uid=ben", C.blue), (2.6, people, "uid=cleo", C.orange), (4.35, people, "uid=dan", C.blue)]
    below += [(7.3, groups, "cn=staff", C.aqua), (9.1, groups, "cn=bakers", C.aqua)]
    for branch in (groups, people):
        line(root, branch, C.orange if branch is people else C.light, 2.4 if branch is people else 1.8)
    for x, branch, name, colour in below:
        chosen = name == "uid=cleo"
        line(branch, (x, 1.6), C.orange if chosen else C.light, 2.4 if chosen else 1.8)
        box(x, 1.6, 1.55, 0.5, name, colour)
    box(*root, 3.0, 0.5, "dc=bakery,dc=example", C.gray)
    box(*people, 1.55, 0.5, "ou=people", C.gray)
    box(*groups, 1.55, 0.5, "ou=groups", C.gray)
    box(2.6, 0.45, 4.4, 1.15, "cn: Cleo Rye\nmail: cleo@bakery.example\nuidNumber: 5001 ...", C.orange, False, 9.2)
    box(9.1, 0.6, 2.2, 0.85, "gidNumber: 5010\nmemberUid: cleo", C.aqua, False, 9.2)
    ax.plot([2.6, 2.6], [1.03, 1.35], color=C.orange, lw=1.6)
    ax.plot([9.1, 9.1], [1.03, 1.35], color=C.aqua, lw=1.6)
    ax.set_xlim(-0.05, 10.3)
    ax.set_ylim(-0.2, 4.05)
    ax.axis("off")
    save(fig, __file__, "ldap_tree.svg")


if __name__ == "__main__":
    tree()
