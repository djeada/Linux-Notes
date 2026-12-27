"""Figures for notes/tar_and_gzip.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

LAYOUT = r"""
mkdir -p site/pages
printf '<h1>Old Mill Bakery</h1>\n<p>Open from 6 to 18.</p>\n' > site/pages/index.html
head -c 1300 /etc/services > site/prices.txt
ln -s pages/index.html site/start.html
tar --sort=name -cf site.tar site
tar --block-number -tvf site.tar | tr -s ' '
stat -c 'total %s' site.tar
"""


def layout():
    """The 512-byte blocks of a small archive."""
    lines = measure(__file__, "layout", LAYOUT).splitlines()
    total = int(lines[-1].split()[1]) // 512
    members = []
    for line in lines[:-1]:
        head, _, rest = line.partition(": ")
        start = int(head.split()[1])
        if "NULs" in rest:
            end = start
            break
        words = rest.split()
        members.append((start, words[5], int(words[2]), words[0][0]))
    fig, ax = plt.subplots(figsize=(8.8, 3.1))
    height = 1.0
    colours = {"header": C.blue, "data": C.orange}
    for i, (start, name, size, _) in enumerate(members):
        blocks = -(-size // 512)
        ax.add_patch(plt.Rectangle((start, 0), 1, height, fc=colours["header"], ec="white", lw=1.5))
        for k in range(blocks):
            filled = min(512, size - 512 * k) / 512
            ax.add_patch(plt.Rectangle((start + 1 + k, 0), 1, height, fc="#fde3d6", ec="white", lw=1.5))
            ax.add_patch(plt.Rectangle((start + 1 + k, 0), filled, height, fc=colours["data"], ec="none"))
        level = 1.35 + 0.42 * ((len(members) - 1 - i) % 5)
        ax.plot([start + 0.5, start + 0.5], [height, level - 0.05], color=C.light, lw=1.2, zorder=0)
        ax.text(start + 0.4, level, name, family="monospace", fontsize=9.5, va="bottom")
    for k in range(end, total):
        ax.add_patch(plt.Rectangle((k, 0), 1, height, fc="#ececec", ec="white", lw=1.5))
    ax.text(
        (end + total) / 2, 0.5, "zeros up to a multiple of 10 kB", ha="center", va="center", color=C.gray, fontsize=10
    )
    ax.set_xticks([0, end, total], ["0", f"{end * 512} bytes", f"{total * 512} bytes"])
    ax.text(0, -0.95, "header: name, mode, owner, size, time", color=C.blue, fontsize=10.5, fontweight="bold")
    ax.text(10.4, -0.95, "content, filled up to 512 bytes", color=C.orange, fontsize=10.5, fontweight="bold")
    ax.set_xlim(-0.1, total + 0.1)
    ax.set_ylim(-1.1, 3.4)
    ax.set_yticks([])
    ax.grid(visible=False)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    save(fig, __file__, "tar_layout.svg")
    return members, end, total


WINDOW = r"""
python3 -c 'import random; random.seed(2); open("block", "wb").write(random.randbytes(20000))'
for distance in 20000 24000 28000 31000 32000 32700 32900 34000 36000 40000 48000 60000; do
    { cat block; head -c $((distance - 20000)) /dev/zero; cat block; } > data
    echo "$distance,$(gzip -9 -c data | wc -c),$(xz -c data | wc -c)"
done
"""


def window():
    rows = [[int(v) for v in line.split(",")] for line in measure(__file__, "window", WINDOW).splitlines()]
    x = [r[0] / 1000 for r in rows]
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    ax.axvline(32.768, color=C.gray, ls="--", lw=1.3)
    ax.plot(x, [r[1] / 1000 for r in rows], "o-", color=C.orange)
    ax.plot(x, [r[2] / 1000 for r in rows], "o-", color=C.blue)
    ax.text(33.6, 29, "32 kB, as far as\ngzip looks back", color=C.gray, fontsize=10.5, va="center")
    ax.text(50, 41.6, "gzip", color=C.orange, fontweight="bold")
    ax.text(50, 21.6, "xz", color=C.blue, fontweight="bold")
    ax.set_ylim(0, 46)
    ax.set_xlabel("distance between the two copies in kB")
    ax.set_ylabel("compressed size in kB")
    ax.set_title("The same 20 kB of random data twice in a file")
    save(fig, __file__, "tar_window.svg")
    return rows


COMPRESSORS = r"""
tar --sort=name -c -C / usr/include usr/lib/python3.13 usr/bin 2> /dev/null | head -c 50000000 > data
stat -c 'size,%s' data
milliseconds() { local start=$(date +%s%N); "$@" > result; echo $((($(date +%s%N) - start) / 1000000)); }
best() { for i in 1 2; do milliseconds "$@"; done | sort -n | head -1; }
while read -r name command; do
    pack=$(best $command -c data); mv result packed
    echo "$name,$pack,$(best ${command%% *} -dc packed),$(stat -c %s packed)"
done <<'L'
gzip-1 gzip -1
gzip-6 gzip -6
gzip-9 gzip -9
bzip2-9 bzip2 -9
xz-0 xz -T1 -0
xz-3 xz -T1 -3
xz-6 xz -T1 -6
zstd-1 zstd -q --single-thread -1
zstd-3 zstd -q --single-thread -3
zstd-9 zstd -q --single-thread -9
zstd-19 zstd -q --single-thread -19
L
"""


def compressors():
    lines = measure(__file__, "compressors", COMPRESSORS, packages="bzip2 zstd").splitlines()
    total = int(lines[0].split(",")[1])
    rows = [(n, int(p) / 1000, int(u) / 1000, int(s) / total * 100) for n, p, u, s in (x.split(",") for x in lines[1:])]
    colours = {"gzip": C.orange, "bzip2": C.gray, "xz": C.blue, "zstd": C.aqua}
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4), sharey=True, gridspec_kw={"width_ratios": [1.5, 1]})
    for ax, column, title in [(axes[0], 1, "Packing"), (axes[1], 2, "Unpacking")]:
        for tool, colour in colours.items():
            points = [(r[column], r[3], r[0].split("-")[1]) for r in rows if r[0].startswith(tool + "-")]
            ax.plot([p[0] for p in points], [p[1] for p in points], "o-", color=colour, lw=1.5, label=tool)
            if column == 1:
                for time, size, level in points:
                    ax.annotate(
                        f"-{level}",
                        (time, size),
                        (6, -13) if tool == "bzip2" else (6, 5),
                        textcoords="offset points",
                        fontsize=9,
                        color=colour,
                    )
        ax.set_xscale("log")
        ax.set_title(title)
        ax.set_xlabel("seconds")
    axes[0].set_xticks([0.1, 0.3, 1, 3, 10, 30], ["0.1", "0.3", "1", "3", "10", "30"])
    axes[1].set_xticks([0.03, 0.1, 0.3, 1, 3], ["0.03", "0.1", "0.3", "1", "3"])
    for ax in axes:
        ax.minorticks_off()
    axes[0].set_ylabel(f"size in % of {total / 1e6:.0f} MB")
    axes[0].legend(loc="upper right")
    fig.tight_layout()
    save(fig, __file__, "tar_compressors.svg")
    return rows


if __name__ == "__main__":
    print(layout())
    print(*window(), sep="\n")
    print(*compressors(), sep="\n")
