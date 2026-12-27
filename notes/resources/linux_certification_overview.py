"""Figures for notes/linux_certification_overview.md.

Levels and weights are from the pages of the providers, read on 27 December 2026.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# provider, [(column, text, practical exam?)], pairs of columns joined by "requires"
PATHS = [
    (
        "Red Hat",
        [
            (0, "RHCSA\nEX200", True),
            (1, "RHCE\n+ EX342 or EX294", True),
            (2, "RHCA\n+ 3 special exams", True),
        ],
    ),
    ("Linux\nFoundation", [(0, "LFCS", True)]),
    ("LPI", [(0, "LPIC-1\n101, 102", False), (1, "LPIC-2\n201, 202", False), (2, "LPIC-3\n1 of 4 exams", False)]),
    ("CompTIA", [(0, "Linux+\nXK0-006", False)]),
    ("SUSE", [(0, "SCA\nSLES 16", False)]),
]


def paths():
    fig, ax = plt.subplots(figsize=(8.4, 4.0))
    width, height = 2.1, 0.66
    for column, title in enumerate(["administrator", "advanced", "expert"]):
        ax.text(1.4 + 2.75 * column + width / 2, 0.72, title, ha="center", fontweight="bold")
    for row, (provider, exams) in enumerate(PATHS):
        ax.text(0, -row, provider, va="center", fontweight="bold", linespacing=1.2)
        for column, text, practical in exams:
            x = 1.4 + 2.75 * column
            colour = C.orange if practical else C.blue
            ax.add_patch(plt.Rectangle((x, -row - height / 2), width, height, fc=colour, ec="none"))
            ax.text(x + width / 2, -row, text, ha="center", va="center", color="white", fontsize=10, linespacing=1.3)
            if column:
                ax.annotate(
                    "",
                    (x, -row),
                    (x - 2.75 + width, -row),
                    arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.6},
                )
    ax.add_patch(plt.Rectangle((4.15, -3.75), 0.28, 0.28, fc=C.orange, ec="none"))
    ax.text(4.55, -3.61, "tasks on a running system", va="center")
    ax.add_patch(plt.Rectangle((4.15, -4.2), 0.28, 0.28, fc=C.blue, ec="none"))
    ax.text(4.55, -4.06, "questions (Linux+ also has small simulated tasks)", va="center")
    ax.set_xlim(-0.05, 9.1)
    ax.set_ylim(-4.4, 0.95)
    ax.axis("off")
    save(fig, __file__, "certification_paths.svg")


WEIGHTS = {
    "LFCS": [
        ("Operations\nDeployment", 25),
        ("Networking", 25),
        ("Storage", 20),
        ("Essential\nCommands", 20),
        ("Users,\nGroups", 10),
    ],
    "Linux+": [
        ("System\nManagement", 23),
        ("Troubleshooting", 22),
        ("Services and\nUsers", 20),
        ("Security", 18),
        ("Automation,\nScripting", 17),
    ],
}


def weights():
    fig, ax = plt.subplots(figsize=(8.6, 2.5))
    for row, (name, parts) in enumerate(WEIGHTS.items()):
        assert sum(weight for _, weight in parts) == 100
        left = 0
        for i, (part, weight) in enumerate(parts):
            ax.barh(-row, weight, left=left, height=0.72, color=C.blue, alpha=1 - 0.08 * i, ec="white", lw=2)
            ax.text(
                left + weight / 2, -row, f"{part}\n{weight} %", ha="center", va="center", color="white", fontsize=9.5,
                linespacing=1.3,
            )  # fmt: skip
            left += weight
    ax.set_yticks([0, -1], list(WEIGHTS), fontweight="bold", color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.set_xlim(0, 100)
    ax.grid(visible=False)
    ax.spines[["left", "bottom"]].set_visible(False)
    save(fig, __file__, "certification_weights.svg")


NAMES = "ls /usr/bin /usr/sbin | grep -v : | grep . | sort -u"


def commands():
    debian = set(measure(__file__, "debian", NAMES).split("\n"))
    alma = set(measure(__file__, "alma", NAMES, distro="alma").split("\n"))
    both, only_debian, only_alma = debian & alma, debian - alma, alma - debian
    fig, ax = plt.subplots(figsize=(8.4, 1.7))
    left = 0
    for names, text, colour in [
        (only_debian, "only Debian", C.aqua),
        (both, "on both machines", C.blue),
        (only_alma, "only AlmaLinux", C.orange),
    ]:
        ax.barh(0, len(names), left=left, height=0.6, color=colour, ec="white", lw=2)
        ax.text(left + len(names) / 2, 0, str(len(names)), ha="center", va="center", color="white", fontweight="bold")
        ax.text(left + len(names) / 2, 0.42, text, ha="center", va="bottom", color=C.ink)
        left += len(names)
    ax.set_xlim(0, left)
    ax.set_ylim(-0.35, 0.75)
    ax.axis("off")
    save(fig, __file__, "certification_commands.svg")
    return both, only_debian, only_alma


if __name__ == "__main__":
    paths()
    weights()
    both, only_debian, only_alma = commands()
    print(len(both), len(only_debian), len(only_alma))
