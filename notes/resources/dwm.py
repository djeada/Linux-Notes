"""Figures for notes/dwm.md. The screenshots are taken on a virtual screen (Xvfb) in a lab machine.

Delete a PNG in plots/ to take the screenshots again.
"""

import base64
import sys
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

SETUP = (HERE.parents[1] / "examples/dwm.sh").read_text(encoding="utf-8")
PACKAGES = next(line for line in SETUP.splitlines() if line.startswith("# packages: "))[len("# packages: ") :]

LAYOUTS = (
    SETUP
    + r"""
look() { windows | sed "s/^/$1|/"; }
dwm > /dev/null 2>&1 &
sleep 1
for n in one two three four; do press alt+shift+Return; look $n; done
press alt+i; look masters; press alt+d
press alt+l alt+l; look wider; press alt+h alt+h
"""
)

TITLES = {
    "one": "one window",
    "two": "two",
    "three": "three",
    "four": "four",
    "masters": "Alt+I: two masters",
    "wider": "Alt+L twice",
}


def layouts():
    seen = {}
    for line in measure(__file__, "layouts", LAYOUTS, packages=PACKAGES).splitlines():
        name, _, numbers = line.partition("|")
        if name in TITLES:
            seen.setdefault(name, []).append([int(n) for n in numbers.replace("x", " ").split()])
    fig, axes = plt.subplots(2, 3, figsize=(8.6, 3.9))
    for ax, (name, title) in zip(axes.flat, TITLES.items()):
        rows = seen[name]
        masters = 2 if name == "masters" else 1
        for i, (x, y, width, height) in enumerate(sorted(rows)):
            colour = C.orange if i < masters else C.blue
            ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour, ec="white", lw=2.5))
        ax.add_patch(plt.Rectangle((0, 0), 1280, min(y for _, y, *_ in rows) - 1, fc=C.gray, ec="none"))
        ax.set_xlim(-4, 1284)
        ax.set_ylim(724, -4)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, fontsize=11, fontweight="normal", pad=5)
    fig.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, fc=C.orange), plt.Rectangle((0, 0), 1, 1, fc=C.blue)],
        labels=["master area", "stack"], loc="lower center", ncols=2, bbox_to_anchor=(0.5, -0.07),
    )  # fmt: skip
    fig.tight_layout(h_pad=1.2, w_pad=1.5)
    save(fig, __file__, "dwm_layouts.svg")
    return seen


SHOTS = (
    SETUP
    + r"""
shoot() { import -window root png:- | convert - -colors 48 PNG8:- | base64 -w 0 | sed "s/^/$1|/"; echo; }
write() { xdotool type --delay 5 "$1"; xdotool key Return; sleep 0.5; }
fill() {
    press $1+shift+Return; write 'cd dwm; clear; wc -l dwm.c config.def.h; git log --format="%h %ad %s" --date=short | head -n 14'
    press $1+shift+Return; write 'top -d 100'
    press $1+shift+Return; write 'clear; man dwm'
}
git clone -q https://git.suckless.org/dwm
git -C dwm -c advice.detachedHead=false checkout -q 6.8
dwm > /dev/null 2>&1 & 
sleep 1
xsetroot -name "$(date '+%a %d %b, %H:%M')"
fill alt
shoot dwm_tiled
cd dwm
make > /dev/null
sed -i 's/borderpx  = 1/borderpx  = 4/; s/"#005577"/"#d95f0e"/; s/define MODKEY Mod1Mask/define MODKEY Mod4Mask/' config.h
make > /dev/null
press alt+shift+q
./dwm > /dev/null 2>&1 &
sleep 1
xsetroot -name "$(cut -d' ' -f1 /proc/loadavg) | $(date '+%a %d %b, %H:%M')"
sleep 0.5
shoot dwm_own
"""
)


def screenshots():
    names = ["dwm_tiled.png", "dwm_own.png"]
    if all((HERE / "plots" / name).exists() for name in names):
        return
    from lab import Machine, Shell, image

    with Machine(image("debian", PACKAGES)) as machine:
        store(Shell(machine).run(SHOTS, timeout=300))


def store(text):
    for line in text.splitlines():
        name, _, data = line.partition("|")
        if name in ("dwm_tiled", "dwm_own"):
            (HERE / "plots" / f"{name}.png").write_bytes(base64.b64decode(data))


if __name__ == "__main__":
    print(layouts())
    screenshots()
