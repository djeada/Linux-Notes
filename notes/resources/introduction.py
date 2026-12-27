"""Figures for notes/introduction.md."""

import sys
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, width, height, text, colour, filled=True, size=11, weight="normal"):
    ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour if filled else "white", ec=colour, lw=1.6))
    ax.text(
        x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=size, fontweight=weight,
        color="white" if filled else C.ink, linespacing=1.35,
    )  # fmt: skip


def layers():
    fig, ax = plt.subplots(figsize=(8.4, 4.3))
    for i, name in enumerate(["web\nbrowser", "shell,\nls, cp", "web\nserver", "package\nmanager", "systemd"]):
        box(ax, 1.62 * i, 3.1, 1.5, 0.85, name, C.blue)
    box(ax, 0, 2.15, 7.98, 0.75, "libraries: ready-made parts that many programs share", C.blue, filled=False)
    box(ax, 0, 0.95, 7.98, 0.9, "the kernel: Linux", C.orange, size=13, weight="bold")
    for i, name in enumerate(["processor", "memory", "disks", "network", "screen,\nkeyboard"]):
        box(ax, 1.62 * i, -0.25, 1.5, 0.75, name, C.gray, filled=False)
    for x in (0.75, 2.37, 3.99, 5.61, 7.23):
        ax.annotate("", (x, 0.95), (x, 0.5), arrowprops={"arrowstyle": "<|-|>", "color": C.gray, "lw": 1.3})
    ax.annotate("", (3.99, 2.15), (3.99, 1.85), arrowprops={"arrowstyle": "<|-|>", "color": C.gray, "lw": 1.3})
    ax.plot([8.2, 8.32, 8.32, 8.2], [0.95, 0.95, 3.95, 3.95], color=C.ink, lw=1.6)
    ax.text(
        8.45, 2.45, "the distribution:\nDebian, Fedora,\nUbuntu, ...", va="center", fontweight="bold", linespacing=1.4
    )
    ax.text(8.45, 0.12, "the computer", va="center", color=C.gray)
    ax.set_xlim(-0.05, 10.3)
    ax.set_ylim(-0.35, 4.05)
    ax.axis("off")
    save(fig, __file__, "intro_layers.svg")


SIZES = r"""dpkg-query -W -f='${Package}\t${Installed-Size}\t${Homepage}\n'"""


GROUPS = ["the kernel and its drivers", "GNU project", "everything else"]


def group(package, homepage):
    if package.startswith("linux-image"):
        return GROUPS[0]
    return GROUPS[1] if "gnu.org" in homepage else GROUPS[2]


def sizes():
    rows = [line.split() for line in measure(__file__, "sizes", SIZES).splitlines()]
    size = Counter({name: 0 for name in GROUPS})
    count = Counter()
    for package, kilobytes, *homepage in rows:
        name = group(package, " ".join(homepage))
        size[name] += int(kilobytes) * 1.024 / 1000
        count[name] += 1
    return rows, size, count


# year, name, branch it comes from (x of the parent year, lane), lane, colour
FAMILY = [
    (1969, "Unix", None, 0, C.gray),
    (1977, "BSD", 0, 1, C.gray),
    (2001, "macOS", 1, 1, C.gray),
    (1983, "GNU", None, 2, C.violet),
    (1991, "Linux (the kernel)", None, 3, C.orange),
    (1993, "Debian", 3, 4, C.blue),
    (2004, "Ubuntu", 4, 5, C.blue),
    (1994, "Red Hat", 3, 6, C.blue),
    (2003, "Fedora and RHEL", 6, 6, C.blue),
    (2021, "AlmaLinux, Rocky", 6, 7, C.blue),
    (1994, "SUSE", 3, 8, C.blue),
    (2002, "Arch Linux", 3, 9, C.blue),
    (2008, "Android", 3, 10, C.aqua),
]


def family():
    fig, ax = plt.subplots(figsize=(8.8, 5.2))
    lanes = {}
    for year, name, parent, lane, colour in FAMILY:
        y = -lane
        if parent is not None and parent != lane:
            ax.plot([year, year], [-parent, y], color=C.light, lw=1.4, zorder=1)
        if lane not in lanes:
            ax.plot([year, 2027], [y, y], color=colour, lw=2.4, alpha=0.35, zorder=2, solid_capstyle="butt")
        lanes[lane] = year
        ax.scatter([year], [y], color=colour, s=55, zorder=3)
        ax.text(year + 0.6, y + 0.17, f"{name}", va="bottom", fontsize=10.5, color=C.ink)
    ax.set_xlim(1967, 2027)
    ax.set_ylim(-10.5, 0.9)
    ax.set_yticks([])
    ax.set_xticks(range(1970, 2030, 10))
    ax.spines["left"].set_visible(False)
    ax.grid(visible=True, axis="x")
    ax.grid(visible=False, axis="y")
    save(fig, __file__, "intro_family.svg")


def sizes_figure():
    """The size of all packages, divided by origin."""
    _, size, count = sizes()
    fig, ax = plt.subplots(figsize=(8.0, 1.9))
    for i, ((name, value), colour) in enumerate(zip(size.items(), [C.orange, C.violet, C.blue])):
        ax.barh(-i, value, height=0.62, color=colour)
        ax.text(value + 6, -i, f"{value:.0f} MB in {count[name]} packages", va="center")
    ax.set_yticks([0, -1, -2], GROUPS, color=C.ink)
    ax.set_xlim(0, max(size.values()) * 1.35)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.grid(visible=False)
    ax.spines["bottom"].set_visible(False)
    save(fig, __file__, "intro_sizes.svg")


if __name__ == "__main__":
    layers()
    family()
    sizes_figure()
