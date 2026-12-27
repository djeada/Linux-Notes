"""Figures for notes/disk_io_analysis.md."""

import sys
from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

SETUP = (ROOT / "examples" / "disk_io_analysis.sh").read_text(encoding="utf-8")
MEASURE = (
    "{\n"
    + SETUP
    + r"""
} > /dev/null 2>&1
result() {
    python3 -c "
import json, sys
r = json.load(sys.stdin)['jobs'][0]['read']
print(*sys.argv[1:], round(r['iops'], 1), round(r['lat_ns']['mean'] / 1e6, 4))" "$@"
}
for disk in slow fast; do
    warm=0.3
    [ $disk = slow ] && warm=1.5  # 128 requests of 5 ms need 0.64 s before the first one is through
    for depth in 1 2 4 8 16 32 64 128; do
        sudo fio --name=x --filename=/dev/$disk --rw=randread --bs=4k --direct=1 --ramp_time=$warm --runtime=1.5 --time_based \
            --ioengine=libaio --iodepth=$depth --size=100% --output-format=json | result depth $disk $depth
    done
done
cd /srv/data
dd if=/dev/urandom of=film bs=1M count=100 status=none
cp film copy
sync
cat > person.py <<'P'
import mmap, os, random, sys, time
f = os.open("/srv/data/film", os.O_RDONLY | os.O_DIRECT)
page = mmap.mmap(-1, 4096)
random.seed(1)
times, end = [], time.time() + 4
while time.time() < end:
    start = time.time()
    os.preadv(f, [page], random.randrange(25600) * 4096)
    times.append(round((time.time() - start) * 1000, 2))
    time.sleep(0.02)
print("person", *sys.argv[1:], *times)
P
sudo modprobe bfq
queue=/sys/block/slow/queue
for scheduler in none mq-deadline bfq; do
    echo $scheduler | sudo tee $queue/scheduler > /dev/null
    echo 64 | sudo tee $queue/nr_requests > /dev/null 2>&1
    echo "# $scheduler $(cat $queue/nr_requests)"
    python3 person.py $scheduler alone
    for class in 2 3; do
        ionice -c $class fio --name=backup --filename=copy --rw=read --bs=64k --direct=1 --runtime=5 --time_based \
            --ioengine=libaio --iodepth=16 --output-format=json > backup.json &
        sleep 0.6
        python3 person.py $scheduler class$class
        wait
        result backup $scheduler class$class < backup.json
    done
done
"""
)


def rows(kind):
    text = measure(__file__, "all", MEASURE, packages="fio iotop sysstat", memory=2048)
    return [line.split()[1:] for line in text.splitlines() if line.startswith(kind + " ")]


def queue():
    """More requests at the same time: more work done, or only longer waiting?"""
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.6))
    for disk, colour in (("fast", C.blue), ("slow", C.orange)):
        data = np.array([[float(x) for x in row[1:]] for row in rows("depth") if row[0] == disk])
        for ax, column in zip(axes, (1, 2), strict=True):
            ax.plot(data[:, 0], data[:, column], "-o", color=colour, ms=6)
        print(disk, [(int(d), round(n), t, round(n * t / 1000, 1)) for d, n, t in data.tolist()])
    axes[0].text(1, 330, "/dev/slow", color=C.orange, fontsize=10)
    axes[0].text(6, 22000, "/dev/fast", color=C.blue, fontsize=10)
    axes[1].text(6, 11, "/dev/slow", color=C.orange, fontsize=10)
    axes[1].text(1, 0.2, "/dev/fast", color=C.blue, fontsize=10)
    axes[0].set_title("Requests per second")
    axes[1].set_title("Time per request")
    axes[0].set_yscale("log")
    axes[1].set_yscale("log")
    axes[0].set_yticks([100, 1000, 10000, 100000], ["100", "1000", "10 000", "100 000"])
    axes[1].set_yticks([0.1, 1, 10, 100], ["0.1 ms", "1 ms", "10 ms", "100 ms"])
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xticks([1, 4, 16, 64], ["1", "4", "16", "64"])
        ax.minorticks_off()
        ax.set_xlabel("requests on their way at the same time")
    fig.tight_layout(w_pad=2.5)
    save(fig, __file__, "disk_io_analysis_queue.svg")


def elevator():
    """The way of the head for six requests, in order of arrival and as an elevator."""
    asked = [10, 22, 20, 35, 2, 40]
    lift = [20, 22, 35, 40, 10, 2]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.3), sharey=True)
    for ax, order, colour, name in ((axes[0], asked, C.orange, "as they came"), (axes[1], lift, C.blue, "elevator")):
        way = [20, *order]
        length = sum(abs(a - b) for a, b in pairwise(way))
        ax.plot(way, range(len(way)), "-o", color=colour, ms=7)
        for i, place in enumerate(way):
            before, after = way[max(i - 1, 0)], way[min(i + 1, len(way) - 1)]
            left = max(before, after) > place and min(before, after) >= place  # both lines go right
            shift = 0.28 * ((before > place > after) - (before < place < after))
            text = "start" if i == 0 else str(place)
            x = place - 1.3 if left else place + 1.3
            ax.text(x, i + shift, text, va="center", ha="right" if left else "left", fontsize=10)
        ax.set_title(f"{name}: {length} tracks")
        ax.set_xlabel("track")
        ax.set_xlim(-3, 46)
        ax.set_yticks([])
        ax.grid(visible=False, axis="y")
        ax.spines["left"].set_visible(False)
    axes[0].invert_yaxis()
    fig.tight_layout(w_pad=2.5)
    save(fig, __file__, "disk_io_analysis_elevator.svg")


def priority():
    """How long a person waits for one block while a backup is running."""
    cases = [
        ("no backup", "mq-deadline", "alone", C.gray),
        ("mq-deadline", "mq-deadline", "class2", C.orange),
        ("mq-deadline, backup with ionice -c 3", "mq-deadline", "class3", C.blue),
        ("bfq", "bfq", "class2", C.blue),
        ("none", "none", "class2", C.blue),
    ]
    data = {(row[0], row[1]): np.array([float(x) for x in row[2:]]) for row in rows("person")}
    fig, ax = plt.subplots(figsize=(8.2, 3.3))
    shift = np.random.default_rng(1)
    for i, (_, scheduler, case, colour) in enumerate(cases):
        times = data[scheduler, case]
        ax.scatter(times, -i + shift.uniform(-0.2, 0.2, len(times)), s=14, color=colour, alpha=0.6, lw=0)
        ax.plot([np.median(times)] * 2, [-i - 0.33, -i + 0.33], color=C.ink, lw=2)
    ax.set_yticks([-i for i in range(len(cases))], [case[0] for case in cases], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 600)
    ax.axvline(500, color=C.gray, lw=1, ls=":")
    ax.text(494, 0, "deadline: 500 ms", ha="right", va="center", color=C.gray, fontsize=10)
    ax.set_xlabel("milliseconds until one block of 4 KiB is there (bar: the middle value)")
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "disk_io_analysis_priority.svg")
    for key, times in data.items():
        print(*key, len(times), "median", round(float(np.median(times)), 1), "max", times.max())
    print(rows("backup"))


if __name__ == "__main__":
    elevator()
    queue()
    priority()
