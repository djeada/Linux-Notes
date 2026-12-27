"""Figures for notes/permissions.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, width, height, text, colour, filled=False, size=11, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.7, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, family=family, zorder=3, linespacing=1.35,
        color="white" if filled else C.ink,
    )  # fmt: skip


def arrow(ax, start, end, colour="#8a8a8a"):
    ax.annotate(
        "", end, start, arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.8, "shrinkA": 0, "shrinkB": 0}
    )


def classes():
    fig, ax = plt.subplots(figsize=(8.4, 3.5))
    stops = [
        (0.0, "Are you the owner,\nada?", "rw-", "ada reads and writes", C.blue),
        (3.2, "Are you in the group\nbakers?", "r--", "ben reads", C.aqua),
        (6.4, "Anybody else", "---", "cleo gets nothing", C.orange),
    ]
    ax.text(0, 3.55, "-rw-r-----  ada  bakers  bread.txt", family="monospace", fontsize=13)
    for i, (x, question, bits, result, colour) in enumerate(stops):
        box(ax, x, 2.5, 2.3, 0.95, question, colour)
        box(ax, x + 0.55, 0.95, 1.2, 0.6, bits, colour, filled=True, size=14, family="monospace")
        arrow(ax, (x + 1.15, 2.02), (x + 1.15, 1.26), colour)
        ax.text(x + 1.15, 0.36, result, ha="center", va="center", color=C.ink)
        if i < 2:
            arrow(ax, (x + 2.3, 2.5), (x + 3.2, 2.5))
            ax.text(x + 2.75, 2.63, "no", ha="center", color=C.gray)
            ax.text(x + 1.27, 1.63, "yes", va="center", color=C.gray)
    ax.set_xlim(-0.05, 8.75)
    ax.set_ylim(0.1, 3.95)
    ax.axis("off")
    save(fig, __file__, "permissions_classes.svg")


# Cleo is neither owner nor in the group, so the last digit of the mode counts for her
DIRECTORY = r"""
sudo useradd cleo
cd /srv
check() { if sudo -u cleo sh -c "$2" > /dev/null 2>&1; then echo "$mode,$1,yes"; else echo "$mode,$1,no"; fi; }
for mode in 0 1 2 3 4 5 6 7; do
    sudo rm -rf box; sudo mkdir box; echo x | sudo tee box/known > /dev/null; sudo chmod 70$mode box
    check "list the names" "ls box"
    check "see size and date" "ls -l box/known && ls -l box | grep -v '?????' | grep known"
    check "go in with cd" "cd box"
    check "read a file in it" "cat box/known"
    check "create a file" "touch box/new"
    check "delete a file" "rm -f box/known && ! ls box/known"
done
"""


def directory():
    rows = [line.split(",") for line in measure(__file__, "directory", DIRECTORY).splitlines()]
    actions = list(dict.fromkeys(row[1] for row in rows))
    fig, ax = plt.subplots(figsize=(7.8, 3.7))
    for mode, action, answer in rows:
        x, y = int(mode), -actions.index(action)
        good = answer == "yes"
        ax.add_patch(
            plt.Rectangle(
                (x + 0.04, y - 0.42), 0.92, 0.84, fc=C.aqua if good else C.red, alpha=0.85 if good else 0.16, ec="none"
            )
        )
        ax.text(x + 0.5, y, answer, ha="center", va="center", color="white" if good else "#a33", fontsize=10.5)
    for mode in range(8):
        letters = "".join(c if mode & bit else "-" for c, bit in zip("rwx", (4, 2, 1), strict=True))
        ax.text(mode + 0.5, 1.12, letters, ha="center", va="center", family="monospace", fontsize=13)
        ax.text(mode + 0.5, 0.7, str(mode), ha="center", va="center", color=C.gray, fontsize=10)
    for i, action in enumerate(actions):
        ax.text(-0.12, -i, action, ha="right", va="center")
    ax.text(-0.12, 1.12, "permission on the directory", ha="right", va="center", color=C.gray, fontsize=10)
    ax.set_xlim(-2.9, 8.02)
    ax.set_ylim(-len(actions) + 0.5, 1.4)
    ax.axis("off")
    save(fig, __file__, "permissions_directory.svg")
    return rows


UMASK = r"""
umask 027
touch file; mkdir dir
stat -c '%a' file dir
"""


def umask():
    results = [int(line, 8) for line in measure(__file__, "umask", UMASK).splitlines()]
    mask = 0o027
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 2.75))
    for ax, title, asked, got in zip(axes, ["New file", "New directory"], [0o666, 0o777], results, strict=True):
        assert got == asked & ~mask
        rows = [
            ("the program asks for", asked, C.blue),
            ("the umask takes away", mask, C.red),
            ("what you get", got, C.aqua),
        ]
        for r, (label, value, colour) in enumerate(rows):
            y = -r * 1.15
            for bit in range(9):
                on = value >> (8 - bit) & 1
                x = bit + 0.35 * (bit // 3)
                ax.add_patch(plt.Rectangle((x + 0.05, y - 0.42), 0.9, 0.84, fc=colour if on else "#f0f0f0", ec="none"))
                ax.text(
                    x + 0.5, y, "rwx"[bit % 3] if on else "-", ha="center", va="center", family="monospace", fontsize=12,
                    color="white" if on else "#aaaaaa",
                )  # fmt: skip
            ax.text(10.0, y, f"{value:03o}", va="center", family="monospace", fontsize=12.5)
            if ax is axes[0]:
                ax.text(-0.3, y, label, ha="right", va="center")
        for k, name in enumerate(["owner", "group", "others"]):
            ax.text(1.5 + 3.35 * k, 0.72, name, ha="center", color=C.gray, fontsize=10)
        ax.set_title(title, fontsize=11.5, pad=12)
        ax.set_xlim(-0.1, 11.4)
        ax.set_ylim(-2.8, 0.9)
        ax.axis("off")
    save(fig, __file__, "permissions_umask.svg")


if __name__ == "__main__":
    classes()
    print(directory())
    umask()
