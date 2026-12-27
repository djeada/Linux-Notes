"""Figures for notes/package_managers.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def box(ax, x, y, width, height, title, text="", colour=C.gray, filled=False, size=10, family=None):
    """A box with its lower left corner at x, y."""
    ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour if filled else "white", ec=colour, lw=1.7, zorder=2))
    ink = "white" if filled else C.ink
    middle, shift = y + height / 2, 0.19 if text else 0
    ax.text(x + width / 2, middle + shift, title, ha="center", va="center", fontweight="bold", color=ink, zorder=3)
    ax.text(x + width / 2, middle - shift, text, ha="center", va="center", fontsize=size, color=ink, zorder=3,
            family=family, linespacing=1.35)  # fmt: skip


def arrow(ax, start, end, label="", where=None, align="center"):
    ax.annotate("", end, start, arrowprops={"arrowstyle": "-|>", "color": "#8a8a8a", "lw": 1.7}, zorder=1)
    if label:
        ax.text(*where, label, fontsize=9.3, color=C.gray, ha=align, va="center", linespacing=1.35)


def layers():
    fig, ax = plt.subplots(figsize=(8.4, 4))
    for i, name in enumerate(["Debian", "Debian security", "your own"]):
        box(ax, 0.2 + i * 2.75, 3.55, 2.5, 0.8, name, "list, signature, packages", C.gray, size=9)
        arrow(ax, (1.45 + i * 2.75, 3.55), (3.2 + i * 1.0, 2.95))
    box(ax, 1.4, 2.1, 5.6, 0.85, "apt  (dnf)", "what is needed? from where? is it genuine?", C.orange, filled=True)
    arrow(ax, (4.2, 2.1), (4.2, 1.6), "package files in the right order", (4.35, 1.85), "left")
    box(ax, 1.4, 0.75, 5.6, 0.85, "dpkg  (rpm)", "unpacks, runs the scripts, remembers", C.blue, filled=True)
    arrow(ax, (3.0, 0.75), (2.2, 0.32))
    arrow(ax, (5.4, 0.75), (6.2, 0.32))
    ax.text(2.1, 0.12, "/usr, /etc, /var", ha="center", va="center", family="monospace", fontsize=10)
    ax.text(
        6.3, 0.12, "/var/lib/dpkg  (/usr/lib/sysimage/rpm)", ha="center", va="center", family="monospace", fontsize=9
    )
    ax.set_xlim(0.1, 8.6)
    ax.set_ylim(-0.05, 4.45)
    ax.axis("off")
    save(fig, __file__, "packages_layers.svg")


PROGRAMS = ["nginx", "docker.io", "postgresql", "texlive", "ffmpeg", "libreoffice-writer", "gnome"]
RECOMMENDS = f"""
sudo apt-get -qq update
for name in {" ".join(PROGRAMS)}; do
    for choice in false true; do
        sudo apt-get install --assume-no -o APT::Install-Recommends=$choice $name 2>&1 |
            awk -v name=$name -v choice=$choice '/newly installed/ {{n = $3}} /After this operation/ {{mb = $5 == "kB" ? $4 / 1000 : $4}}
                END {{print name, choice, n, mb}}'
    done
done
"""


def recommends():
    rows = [line.split() for line in measure(__file__, "recommends", RECOMMENDS, clock="real").splitlines()]
    values = {(name, choice): (int(n), float(mb)) for name, choice, n, mb in rows}
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.7), sharey=True)
    for side, (ax, title) in enumerate(zip(axes, ["new packages", "megabytes on the disk"], strict=True)):
        most = max(value[side] for value in values.values())
        for row, name in enumerate(PROGRAMS):
            few, many = values[name, "false"][side], values[name, "true"][side]
            ax.barh(-row, few, height=0.6, color=C.blue, label="necessary" if row == 0 else None)
            ax.barh(-row, many - few, left=few, height=0.6, color=C.orange, label="recommended" if row == 0 else None)
            text = f"{few:.0f}" if many == few else f"{few:.0f} + {many - few:.0f}"
            ax.text(many + most * 0.02, -row, text, va="center", fontsize=9.5)
        ax.set_title(title)
        ax.set_xlim(0, most * 1.3)
        ax.set_yticks([-i for i in range(len(PROGRAMS))], PROGRAMS, color=C.ink)
        ax.tick_params(axis="y", length=0)
        ax.set_xticks([])
        ax.grid(visible=False)
        ax.spines[["bottom", "left"]].set_visible(False)
    axes[1].legend(loc="upper right", fontsize=10)
    fig.tight_layout()
    save(fig, __file__, "packages_recommends.svg")
    return values


TRUST = r"""
sudo apt-get -qq update; cd /var/lib/apt/lists
grep -E '^ [0-9a-f]{64} .* main/binary-amd64/Packages$' *_trixie_InRelease | awk '{print $1, $2}'
apt-cache show cowsay | awk '/^SHA256/ {print $2} /^Size/ {print $2}' | paste -sd ' '
apt-cache pkgnames | wc -l
"""


def trust():
    lists, package, number = measure(__file__, "trust", TRUST, clock="real").splitlines()
    list_hash, list_size = lists.split()
    first, second = package.split()
    hash_, size = (first, second) if len(first) == 64 else (second, first)
    fig, ax = plt.subplots(figsize=(8.8, 2.9))
    grid = [0, 2.35, 4.7, 7.05]
    size_mb = f"{int(list_size) / 1e6:.0f} MB, one entry\nfor each package"
    box(ax, grid[0], 1, 1.75, 1.2, "key", "on your disk since\nthe installation", C.green, size=8.8)
    box(ax, grid[1], 1, 1.75, 1.2, "InRelease", "signed table\nof contents", C.orange, size=8.8)
    box(ax, grid[2], 1, 1.75, 1.2, "Packages", size_mb, C.blue, size=8.8)
    box(ax, grid[3], 1, 1.75, 1.2, "cowsay.deb", f"{int(size) / 1000:.0f} kB,\nfrom any mirror", C.blue, size=8.8)
    labels = ["signature", f"checksum\n{list_hash[:8]}...", f"checksum\n{hash_[:8]}..."]
    for left, right, label in zip(grid, grid[1:], labels, strict=False):
        arrow(ax, (left + 1.75, 1.6), (right, 1.6), label, ((left + 1.75 + right) / 2, 2.55))
    ax.text(4.4, 0.45, "Whoever changes something on the right would also have to change everything to the left of it,\n"
            "and he cannot make a new signature without the private key.", ha="center", va="center", fontsize=9.8,
            linespacing=1.5)  # fmt: skip
    ax.set_xlim(-0.05, 8.85)
    ax.set_ylim(0.05, 2.9)
    ax.axis("off")
    save(fig, __file__, "packages_trust.svg")
    return number


if __name__ == "__main__":
    layers()
    print(recommends())
    print(trust())
