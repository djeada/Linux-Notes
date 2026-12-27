"""Figures for notes/running_executables.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "busybox-static cpio file musl-tools qemu-system-x86"


def fork_and_exec():
    fig, ax = plt.subplots(figsize=(8.4, 2.6))

    def bar(x, y, width, text, colour, filled=True):
        ax.add_patch(plt.Rectangle((x, y), width, 0.55, fc=colour if filled else "white", ec=colour, lw=1.6))
        ax.text(x + width / 2, y + 0.275, text, ha="center", va="center", color="white" if filled else colour)

    ax.text(-0.15, 1.875, "first process", ha="right", va="center", color=C.gray)
    ax.text(-0.15, 0.475, "second process", ha="right", va="center", color=C.gray)
    bar(0, 1.6, 1.6, "bash", C.blue)
    bar(1.6, 1.6, 4.3, "bash waits", C.blue, filled=False)
    bar(5.9, 1.6, 1.6, "bash", C.blue)
    bar(1.6, 0.2, 1.4, "bash", C.blue)
    bar(3.0, 0.2, 2.9, "date", C.orange)
    for start, end in [((1.6, 1.58), (1.6, 0.8)), ((5.9, 0.78), (5.9, 1.56))]:
        ax.annotate("", end, start, arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.7})
    ax.text(1.5, 1.17, "clone: a copy", ha="right", va="center", fontsize=10)
    ax.plot([3.0, 3.0], [0.8, 1.02], color=C.gray, lw=1.4)
    ax.text(3.0, 1.17, "execve: another program,\nsame process", ha="left", va="center", fontsize=10, linespacing=1.3)
    ax.text(6.0, 1.17, "the end is reported", ha="left", va="center", fontsize=10)
    ax.text(6.7, 2.3, "echo done", ha="center", fontsize=10, color=C.gray)
    ax.set_xlim(-1.5, 7.9)
    ax.set_ylim(0.1, 2.5)
    ax.axis("off")
    save(fig, __file__, "exec_fork.svg")


def search():
    fig, ax = plt.subplots(figsize=(8.4, 2.35))
    boxes = [
        ("LD_LIBRARY_PATH", "from the environment,\nfor one start", C.orange),
        ("RUNPATH", "stored in the program,\n$ORIGIN/lib", C.blue),
        ("/etc/ld.so.cache", "list for the system,\nmade by ldconfig", C.aqua),
        ("usual places", "/lib and /usr/lib\nof the distribution", C.gray),
    ]
    ax.text(0, 1.75, "Where is libgreet.so?", fontweight="bold", fontsize=12)
    for i, (title, text, colour) in enumerate(boxes):
        x = i * 2.1
        ax.add_patch(plt.Rectangle((x, 0.3), 1.85, 1.15, fc="white", ec=colour, lw=1.8))
        ax.add_patch(plt.Rectangle((x, 1.03), 1.85, 0.42, fc=colour, ec=colour, lw=1.8))
        ax.text(x + 0.925, 1.24, title, ha="center", va="center", color="white", fontweight="bold", fontsize=9.5)
        ax.text(x + 0.925, 0.66, text, ha="center", va="center", fontsize=8.6, linespacing=1.4)
        if i:
            ax.annotate(
                "", (x - 0.01, 0.87), (x - 0.24, 0.87), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.6}
            )
    ax.text(
        0, 0.02, "The first match wins. If all four fail: cannot open shared object file.", fontsize=9.5, color=C.gray
    )
    ax.set_xlim(-0.05, 8.2)
    ax.set_ylim(-0.1, 2)
    ax.axis("off")
    save(fig, __file__, "exec_search.svg")


START = r"""
cat > run.c <<'E'
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <time.h>
extern char **environ;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static int by_value(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
int main(int argc, char **argv) {
    enum { N = 1001 };
    static double t[N];
    for (int i = 0; i < N; i++) {
        pid_t pid; int status; double start = now();
        if (posix_spawn(&pid, argv[1], NULL, NULL, argv + 1, environ)) return 1;
        waitpid(pid, &status, 0);
        if (status) return 2;
        t[i] = now() - start;
    }
    qsort(t, N, sizeof *t, by_value);
    printf("%.0f\n", t[N / 2]);
}
E
gcc -O2 -o run run.c
echo 'int main(void) { return 0; }' > none.c
gcc -static -o static none.c; gcc -o dynamic none.c
flags=""; for i in $(seq 40); do echo "int f$i(void) { return $i; }" > f.c; gcc -shared -fPIC -o libf$i.so f.c; flags="$flags -lf$i"; done
gcc -o many none.c -L. -Wl,--no-as-needed $flags -Wl,-rpath,"$PWD"
printf '#!/bin/sh\n:\n' > sh.sh; printf '#!/bin/bash\n:\n' > bash.sh; printf '#!/usr/bin/python3\npass\n' > py.py
chmod +x *.sh *.py
for program in static dynamic many sh.sh bash.sh py.py; do echo "$program,$(./run ./$program)"; done
stat -c 'size,%n,%s' static dynamic
"""


def start():
    text = measure(__file__, "start", START, packages=PACKAGES)
    rows = [line.split(",") for line in text.splitlines() if not line.startswith("size")]
    labels = [
        "static",
        "dynamic, only libc",
        "dynamic, 40 more libraries",
        "script with #!/bin/sh",
        "script with #!/bin/bash",
    ]
    labels += ["script with #!/usr/bin/python3"]
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    largest = max(float(r[1]) for r in rows) / 1000
    for i, (_, micro) in enumerate(rows):
        ms = float(micro) / 1000
        ax.barh(-i, ms, height=0.6, color=C.blue if i < 3 else C.orange)
        ax.text(ms + largest / 80, -i, f"{ms:.2f} ms", va="center", fontsize=10)
    ax.set_yticks([-i for i in range(len(rows))], labels, color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.set_xlim(0, largest * 1.15)
    ax.grid(visible=False)
    ax.spines[["bottom"]].set_visible(False)
    ax.set_title("Starting and ending a program that does nothing (median of 1001)")
    save(fig, __file__, "exec_start.svg")
    return text


if __name__ == "__main__":
    fork_and_exec()
    search()
    print(start())
