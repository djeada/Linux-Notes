"""Figures for notes/containers_and_docker.md."""

import statistics
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "busybox-static docker-buildx docker-cli docker-compose docker.io podman"

MEASURE = r"""
{
echo '{"registry-mirrors": ["https://mirror.gcr.io"]}' | sudo tee /etc/docker/daemon.json
sudo systemctl restart docker
sudo chmod 666 /var/run/docker.sock
mkdir -p tiny/bin tiny/proc shop
cp /usr/bin/busybox tiny/bin/
ln -s busybox tiny/bin/true
docker pull -q alpine:3.22
podman pull -q docker.io/library/alpine:3.22

cat > watch.c <<'C'
/* Calculate without a pause and print the periods in which this program was running, in ms. */
#include <stdio.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
int main(int n, char **name) {
    double begin = now(), from = 0, last = 0, t;
    while ((t = now() - begin) < 1200) {
        if (t - last > 3) { printf("cpu,%s,%.1f,%.1f\n", name[1], from, last); from = t; }
        last = t;
    }
    printf("cpu,%s,%.1f,%.1f\n", name[1], from, last);
}
C
gcc -O2 -o watch watch.c
sudo mkdir /sys/fs/cgroup/oven
} > setup.log 2>&1
for limit in max 50000 20000; do
    echo "$limit 100000" | sudo tee /sys/fs/cgroup/oven/cpu.max > /dev/null
    sudo sh -c "echo \$\$ > /sys/fs/cgroup/oven/cgroup.procs; exec ./watch $limit"
done

timed() {
    for i in 1 2 3 4 5 6 7; do
        local begin=$(date +%s%N)
        "${@:2}" > /dev/null 2>&1 || echo "error: $1"
        echo "start,$1,$(( ($(date +%s%N) - begin) / 1000 ))"
    done
}
timed plain busybox true
timed namespaces sudo unshare --uts --pid --net --ipc --mount --fork --root=tiny --mount-proc /bin/true
timed sudo sudo busybox true
timed podman podman run --rm alpine:3.22 true
timed docker docker run --rm alpine:3.22 true
systemd-analyze | grep -oE '= .*' | sed 's/= /boot,/'

cd shop
printf 'flask==3.1.2\nredis==7.0.1\n' > requirements.txt
printf 'print("a page")\n' > shop.py
cat > Dockerfile <<'D'
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "shop.py"]
D
docker build -q -t shop . > build.log 2>&1 || cat build.log
docker history --no-trunc --human=false --format 'layer,{{.Size}},{{.CreatedBy}}' shop | cut -c1-150
docker images --format 'image,{{.Repository}},{{.Size}}'
"""


def rows(kind):
    lines = measure(__file__, "all", MEASURE, packages=PACKAGES, memory=2048).splitlines()
    return [line.split(",", 2 if kind == "layer" else -1)[1:] for line in lines if line.startswith(kind + ",")]


def throttled():
    fig, axes = plt.subplots(3, 1, figsize=(8.2, 3.3), sharex=True)
    names = {"max": "no limit", "50000": "--cpus 0.5", "20000": "--cpus 0.2"}
    for ax, (limit, name) in zip(axes, names.items(), strict=True):
        spans = [(float(a), float(b)) for kind, a, b in rows("cpu") if kind == limit]
        for a, b in spans:
            ax.axvspan(a, b, color=C.blue if limit == "max" else C.orange, lw=0)
        share = sum(min(b, 1000) - min(a, 1000) for a, b in spans) / 1000
        ax.text(1.015, 0.5, f"{100 * share:.0f} %", transform=ax.transAxes, va="center")
        ax.set_yticks([])
        ax.set_ylabel(name, rotation=0, ha="right", va="center", color=C.ink)
        ax.spines[["left", "bottom"]].set_visible(False)
        ax.set_facecolor("#f1f1f1")
        ax.grid(visible=False)
        ax.tick_params(length=0)
    axes[0].set_xlim(0, 1000)
    axes[0].set_title("When the program was running")
    axes[-1].set_xlabel("milliseconds")
    fig.subplots_adjust(hspace=0.35)
    save(fig, __file__, "containers_cpu.svg")


def starts():
    data = {}
    for name, value in rows("start"):
        data.setdefault(name, []).append(int(value) / 1000)
    times = {name: statistics.median(values) for name, values in data.items()}
    by_hand = times["namespaces"] - (times["sudo"] - times["plain"])  # without the time that sudo takes
    boot = rows("boot")[0][0]
    seconds = sum(float(part[:-1]) * (60 if part.endswith("n") else 1) for part in boot.replace("min", "n").split())
    bars = [
        ("a program", times["plain"], C.blue),
        ("in namespaces, by hand", by_hand, C.orange),
        ("podman run", times["podman"], C.orange),
        ("docker run", times["docker"], C.orange),
        ("the test machine boots", seconds * 1000, C.violet),
    ]
    fig, ax = plt.subplots(figsize=(7.6, 2.9))
    for i, (_, value, colour) in enumerate(bars):
        ax.barh(-i, value - 0.3, left=0.3, height=0.58, color=colour)
        label = f"{value:.1f} ms" if value < 10 else f"{value:.0f} ms" if value < 1000 else f"{value / 1000:.1f} s"
        ax.text(value * 1.15, -i, label, va="center")
    ax.set_xscale("log")
    ax.set_xlim(0.3, 1e5)
    ax.set_yticks([-i for i in range(len(bars))], [bar[0] for bar in bars], color=C.ink)
    ax.set_xticks([1, 10, 100, 1000, 10000], ["1 ms", "10 ms", "0.1 s", "1 s", "10 s"])
    ax.tick_params(length=0)
    ax.minorticks_off()
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    ax.set_title("Time until it has started and ended")
    save(fig, __file__, "containers_start.svg")
    return times, by_hand, boot


def layers():
    """The image of the shop: every instruction that changes files is a layer."""
    history = [(int(size), text) for size, text in rows("layer")][::-1]
    first = next(i for i, (_, text) in enumerate(history) if "requirements.txt" in text and "COPY" in text)
    base = sum(size for size, _ in history[:first])
    size = {
        "pip": next(s for s, text in history if "pip install --no-cache-dir -r" in text),
        "list": history[first][0],
        "code": next(s for s, text in history if text.startswith("COPY . .")),
    }
    mb = lambda n: f"{n / 1e6:.0f} MB" if n > 1e6 else f"{n} bytes"
    stack = [
        ("FROM python:3.13-slim", mb(base), 1.35, C.blue),
        ("COPY requirements.txt .", mb(size["list"]), 0.5, C.blue),
        ("RUN pip install ...", mb(size["pip"]), 0.7, C.blue),
        ("COPY . .", mb(size["code"]), 0.5, C.orange),
    ]
    fig, ax = plt.subplots(figsize=(8.8, 3.7))
    y = 0
    for text, amount, height, colour in stack:
        ax.add_patch(plt.Rectangle((0, y), 6.1, height - 0.07, fc=colour, lw=0))
        ax.text(0.15, y + height / 2 - 0.04, text, color="white", va="center", family="monospace", fontsize=10.5)
        ax.text(5.95, y + height / 2 - 0.04, amount, color="white", va="center", ha="right")
        y += height
    for k, name in enumerate(["container 1", "container 2", "container 3"]):
        ax.add_patch(plt.Rectangle((2.08 * k, y + 0.12), 1.94, 0.5, fc="white", ec=C.gray, lw=1.5, ls="--"))
        ax.text(2.08 * k + 0.97, y + 0.37, name, ha="center", va="center", fontsize=10.5)
    ax.text(6.35, y + 0.37, "one writable layer each,\nremoved with the container", va="center", linespacing=1.35)
    ax.text(6.35, y - 0.27, "changes with every version", va="center")
    ax.text(6.35, (y - 0.55) / 2, "read only, on the disk once,\nshared by all versions\nand all containers", va="center", linespacing=1.35)  # fmt: skip
    ax.set_xlim(-0.05, 9.7)
    ax.set_ylim(-0.05, y + 0.75)
    ax.axis("off")
    save(fig, __file__, "containers_layers.svg")
    return stack


if __name__ == "__main__":
    throttled()
    print(starts())
    print(layers())
