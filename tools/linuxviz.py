"""One style for all figures, and measurements made in a virtual machine.

    from linuxviz import C, measure, save, use_style
    use_style()
    text = measure(__file__, "cache", SCRIPT, packages="fio")   # what the script printed
    save(fig, __file__, "io_cache.svg")                         # -> <script dir>/plots/

``measure`` runs the script in a new machine (see lab.py) and keeps what it printed in
data/<note>_<name>.txt beside the figure script. Later runs read that file, so the figures
can be redrawn without a machine. Delete the file to measure again.

Colours mean the same everywhere: blue = the usual or first thing, orange = the thing being
discussed, aqua = a second one, violet = the kernel or a third one, red = lost, denied or
failed, gray = not used, and construction lines.
"""

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))


class C:
    blue = "#257de0"
    orange = "#f47230"
    aqua = "#00b894"
    yellow = "#f2a600"
    violet = "#6a4ce2"
    green = "#008a17"
    red = "#ec4647"
    ink = "#191919"
    gray = "#666666"
    light = "#d9d9d9"


# One-hue ramp for contours, heatmaps and iteration order (light = small/early).
BLUES = LinearSegmentedColormap.from_list("blues", ["#eef6ff", "#9dc8f7", "#338ced", "#1757ac", "#0e3d7e"])


def use_style():
    mpl.rcParams.update(
        {
            "figure.figsize": (7.2, 4.4),
            "figure.dpi": 100,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "font.size": 11,
            "axes.titlesize": 12.5,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 10,
            "axes.labelcolor": C.gray,
            "axes.edgecolor": "#b5b5b5",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.prop_cycle": mpl.cycler(color=[C.blue, C.orange, C.aqua, C.violet, C.red, C.gray]),
            "grid.color": "#ebebeb",
            "grid.linewidth": 0.8,
            "xtick.color": C.gray,
            "ytick.color": C.gray,
            "lines.linewidth": 2,
            "lines.markersize": 7,
            "legend.frameon": False,
            "mathtext.fontset": "cm",
            # Outlined text renders identically on GitHub, the website and in print.
            "svg.fonttype": "path",
            "svg.hashsalt": "linux-notes",
        }
    )


def save(fig, script, name):
    """Save ``fig`` into the ``plots`` folder beside ``script`` and close it."""
    out = Path(script).resolve().parent / "plots" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata = {"Date": None} if out.suffix == ".svg" else None
    fig.savefig(out, bbox_inches="tight", dpi=160, metadata=metadata)
    plt.close(fig)
    return out


def measure(script, name, commands, **machine):
    """What ``commands`` print in a new machine; kept in data/ beside ``script``.

    Options: distro, packages, disks (as strings, like in examples/*.sh), memory, clock, tty.
    """
    script = Path(script).resolve()
    kept = script.parent / "data" / f"{script.stem}_{name}.txt"
    if not kept.exists():
        from lab import Machine, Shell, image

        picture = image(machine.pop("distro", "debian"), machine.pop("packages", ""))
        tty, disks = machine.pop("tty", False), machine.pop("disks", "").split()
        with Machine(picture, disks=disks, **machine) as vm:
            text = Shell(vm, tty).run(commands, timeout=600)
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(text + "\n", encoding="utf-8")
    return kept.read_text(encoding="utf-8").strip("\n")
