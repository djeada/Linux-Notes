"""Figures for notes/xargs.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def split():
    """What xargs makes of two names, separated by newlines or by zero bytes."""
    names = ["summer cake.jpg", "old list.tmp"]
    cases = [
        ("find ... | xargs rm", "\n", "\\n", "".join(n + "\n" for n in names).split(), C.red),
        ("find ... -print0 | xargs -0 rm --", "\0", "\\0", names, C.blue),
    ]
    fig, ax = plt.subplots(figsize=(8.8, 4.3))
    cell = 0.28
    for row, (title, end, shown, words, colour) in enumerate(cases):
        top = 5.2 - 2.75 * row
        ax.text(0, top, title, family="monospace", fontweight="bold", fontsize=11.5)
        stream = "".join(n + end for n in names)
        cuts = " \n" if end == "\n" else "\0"
        starts, start = [], 0
        for i, char in enumerate(stream):
            cut = char in cuts
            ax.add_patch(
                plt.Rectangle((i * cell, top - 0.85), cell, 0.5, fc=C.orange if cut else "white", ec=C.light, lw=1)
            )
            label = shown if char == end else char
            ax.text(
                (i + 0.5) * cell, top - 0.61, label, family="monospace", ha="center", va="center",
                fontsize=8.5 if char == end else 10.5, color="white" if cut else C.ink,
            )  # fmt: skip
            if cut:
                starts.append((start, i))
                start = i + 1
        assert [stream[a:b] for a, b in starts] == words
        x = 1.0
        ax.text(0, top - 1.72, "rm --" if end == "\0" else "rm", family="monospace", va="center", fontsize=11.5)
        for (a, b), word in zip(starts, words, strict=True):
            width = 0.135 * len(word) + 0.35
            ax.add_patch(plt.Rectangle((x, top - 1.99), width, 0.54, fc=colour, ec="none", zorder=2))
            ax.text(
                x + width / 2, top - 1.72, word, family="monospace", ha="center", va="center", color="white",
                fontsize=10.5, zorder=3,
            )  # fmt: skip
            ax.annotate(
                "", (x + width / 2, top - 1.43), ((a + b) / 2 * cell, top - 0.88),
                arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.3},
            )  # fmt: skip
            x += width + 0.25
        ax.text(x + 0.1, top - 1.72, f"{len(words)} arguments", va="center", color=C.gray, fontsize=10.5)
    ax.set_xlim(-0.05, 8.6)
    ax.set_ylim(0.3, 5.6)
    ax.axis("off")
    save(fig, __file__, "xargs_split.svg")


BATCHES = r"""
mkdir files; seq 5000 | sed 's|^|files/f|' | xargs touch
once() { local start=$(date +%s%N); "$@"; echo $((($(date +%s%N) - start) / 1000)); }
best() { for i in 1 2 3; do once "$@"; done | sort -n | head -1; }
groups() { find files -type f -print0 | xargs -0 -n $1 chmod 644; }
for n in 1 2 5 10 30 100 300 1000 5000; do echo "$n,$(best groups $n)"; done
echo "each,$(best find files -type f -exec chmod 644 {} \;)"
echo "plus,$(best find files -type f -exec chmod 644 {} +)"
"""


def batches():
    rows = [line.split(",") for line in measure(__file__, "batches", BATCHES).splitlines()]
    points = [(int(n), int(t) / 1e6) for n, t in rows if n.isdigit()]
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    ax.plot(*zip(*points, strict=True), "o-", color=C.blue)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 10, 100, 1000, 5000], ["1", "10", "100", "1000", "5000"])
    ax.set_yticks([0.01, 0.1, 1, 10], ["0.01 s", "0.1 s", "1 s", "10 s"])
    ax.minorticks_off()
    ax.set_xlabel("files per command (xargs -n)")
    ax.set_title("Time for chmod on 5000 small files")
    for (n, t), (dx, dy) in {points[0]: (10, 0), points[5]: (0, 12)}.items():
        text = f"{t:.1f} s, 5000 programs" if n == 1 else f"{t:.2f} s, {5000 // n} programs"
        ax.annotate(text, (n, t), (dx, dy), textcoords="offset points", fontsize=10.5, va="center", color=C.ink)
    save(fig, __file__, "xargs_batches.svg")
    return rows


PARALLEL = r"""
nproc
head -c 12000000 /usr/lib/x86_64-linux-gnu/libc.so.6 > part; for i in 1 2 3 4 5 6; do cat /usr/bin/python3 >> part; done
head -c 6000000 part > data
cat > job.sh <<'S'
a=$(date +%s%N)
if [ $1 = calculate ]; then xz -T1 -c data > /dev/null; else sleep 1; fi
b=$(date +%s%N)
echo "$1,$2,$3,$(((a - START) / 1000000)),$(((b - START) / 1000000))"
S
for kind in calculate wait; do
    for p in 1 2 4; do
        export START=$(date +%s%N)
        seq 8 | xargs -n 1 -P $p sh job.sh $kind $p
    done
done
"""


def parallel():
    lines = measure(__file__, "parallel", PARALLEL).splitlines()
    rows = [line.split(",") for line in lines[1:]]
    fig, axes = plt.subplots(2, 3, figsize=(9, 4.2), sharey=True, sharex="row")
    ends = {}
    for row, (kind, title) in enumerate([("calculate", "compress 6 MB"), ("wait", "wait 1 s")]):
        for column, p in enumerate("124"):
            ax = axes[row][column]
            jobs = sorted((int(j), int(a) / 1000, int(b) / 1000) for k, q, j, a, b in rows if k == kind and q == p)
            for job, start, end in jobs:
                ax.barh(job, end - start, left=start, height=0.7, color=C.orange if row == 0 else C.aqua)
            total = max(b for _, _, b in jobs)
            ends[kind, p] = total
            ax.axvline(total, color=C.gray, ls="--", lw=1.2)
            left = column == 0
            ax.text(
                total * (0.97 if left else 1.05), 1.4, f"{total:.1f} s", ha="right" if left else "left",
                fontsize=10.5, color=C.ink, va="center",
            )  # fmt: skip
            ax.set_ylim(8.7, 0.3)
            ax.set_yticks([1, 8])
            ax.grid(visible=False, axis="y")
            if row == 0:
                ax.set_title(f"-P {p}", family="monospace")
            else:
                ax.set_xlabel("seconds")
            if column == 0:
                ax.set_ylabel(f"8 jobs that\n{title}")
    fig.tight_layout()
    save(fig, __file__, "xargs_parallel.svg")
    return lines[0], ends


if __name__ == "__main__":
    split()
    print(batches())
    print(parallel())
