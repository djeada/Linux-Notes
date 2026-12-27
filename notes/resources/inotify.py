"""Figures for notes/inotify.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

UPLOAD = r"""
mkdir inbox
cat > upload.py <<'P'
import os, subprocess, time
watch = subprocess.Popen("inotifywait -q -m --format %e inbox".split(), stdout=subprocess.PIPE, text=True)
time.sleep(0.5)
start = time.time()
if os.fork() == 0:
    with open("inbox/film.mp4", "wb", buffering=0) as f:
        for _ in range(10):
            time.sleep(0.3); f.write(bytes(1000000))
        time.sleep(0.3)
    os._exit(0)
for line in watch.stdout:
    print(round(time.time() - start, 3), os.path.getsize("inbox/film.mp4"), line.split(",")[0].strip())
    if line.startswith("CLOSE"): break
watch.kill()
P
python3 upload.py
"""


def upload():
    """Events during a slow upload, and the size of the file at that moment."""
    rows = [line.split() for line in measure(__file__, "upload", UPLOAD, packages="inotify-tools").splitlines()]
    times = [float(row[0]) for row in rows]
    sizes = [int(row[1]) / 1e6 for row in rows]
    colours = {"CREATE": C.red, "OPEN": C.gray, "MODIFY": C.blue, "CLOSE_WRITE": C.aqua}
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    ax.step([0, *times, times[-1] + 0.5], [0, *sizes, sizes[-1]], where="post", color=C.light, lw=2.5, zorder=1)
    ax.scatter(times, sizes, color=[colours[row[2]] for row in rows], s=60, zorder=3)
    ax.text(0.36, 0.0, "CREATE, OPEN", color=C.red, va="center")
    ax.text(times[6] + 0.1, sizes[6] - 0.5, "MODIFY, ten times", color=C.blue, va="center")
    ax.text(times[-1] + 0.02, sizes[-1] + 0.75, "CLOSE_WRITE", color=C.aqua, ha="center", va="center")
    ax.set_xlim(-0.05, times[-1] + 0.5)
    ax.set_ylim(-0.6, 11.6)
    ax.set_yticks([0, 5, 10], ["0", "5 MB", "10 MB"])
    ax.set_xlabel("seconds")
    ax.set_title("Size of the file when the event arrives")
    save(fig, __file__, "inotify_upload.svg")
    return rows


RACE = r"""
cat > race.py <<'P'
import os, shutil, subprocess, time
TIMES = 150
for delay in 0.01, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5, 1, 2, 5:
    shutil.rmtree("tree", ignore_errors=True); os.mkdir("tree")
    out = open("events", "w")
    watch = subprocess.Popen("inotifywait -q -m -r -e create --format %f tree".split(), stdout=out)
    time.sleep(0.4)
    for i in range(TIMES):
        os.mkdir(f"tree/dir{i}")
        end = time.perf_counter() + delay / 1000
        while time.perf_counter() < end: pass
        open(f"tree/dir{i}/file{i}", "w").close()
        time.sleep(0.012)
    time.sleep(0.3)
    watch.kill(); watch.wait()
    found = {line.strip() for line in open("events")}
    print(delay, sum(f"file{i}" in found for i in range(TIMES)), TIMES, sep=",")
P
python3 race.py
"""


def race():
    """How often a file in a new directory is reported by inotifywait -r."""
    lines = measure(__file__, "race", RACE, packages="inotify-tools").splitlines()
    rows = np.array([[float(v) for v in line.split(",")] for line in lines])
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.plot(rows[:, 0], 100 * rows[:, 1] / rows[:, 2], color=C.blue, marker="o")
    ax.set_xscale("log")
    ax.set_xticks([0.01, 0.1, 1], ["0.01", "0.1", "1"])
    ax.set_ylim(-4, 106)
    ax.set_yticks([0, 50, 100], ["0", "50 %", "100 %"])
    ax.set_xlabel("milliseconds between mkdir and the file in it")
    ax.set_title("Files that were reported")
    save(fig, __file__, "inotify_race.svg")
    return rows.tolist()


OVERFLOW = r"""
cat /proc/sys/fs/inotify/max_queued_events
cat > late.py <<'P'
import ctypes, os, shutil, struct
libc = ctypes.CDLL(None)
for count in 1000, 2000, 3000, 4000, 5000, 6000, 8000, 10000:
    shutil.rmtree("in", ignore_errors=True); os.mkdir("in")
    fd = libc.inotify_init1(os.O_NONBLOCK)
    libc.inotify_add_watch(fd, b"in", 0x100 | 0x20 | 0x8)  # create, open, close after writing
    for i in range(count):
        open(f"in/{i}", "w").close()
    created = lost = 0
    while True:
        try: data = os.read(fd, 1 << 16)
        except BlockingIOError: break
        while data:
            _, mask, _, size = struct.unpack_from("iIII", data)
            created += bool(mask & 0x100); lost += bool(mask & 0x4000)
            data = data[16 + size:]
    os.close(fd)
    print(count, created, lost, sep=",")
P
python3 late.py
"""


def overflow():
    """Reported files when the reader comes after all of them have been created."""
    lines = measure(__file__, "overflow", OVERFLOW, packages="inotify-tools").splitlines()
    limit = int(lines[0])
    rows = np.array([[int(v) for v in line.split(",")] for line in lines[1:]])
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.plot([0, 10500], [0, 10500], color=C.gray, ls="--", lw=1.4)
    x = np.linspace(0, 10500, 200)
    ax.plot(x, np.minimum(x, limit / 3), color=C.blue, zorder=1)
    colours = [C.red if lost else C.blue for lost in rows[:, 2]]
    ax.scatter(rows[:, 0], rows[:, 1], color=colours, zorder=3, s=50)
    ax.text(6300, 7000, "all of them", color=C.gray, ha="right")
    ax.text(8000, limit / 3 - 900, "Q_OVERFLOW", color=C.red, ha="center")
    ax.set_xlim(0, 10500)
    ax.set_ylim(0, 10500)
    ax.set_xlabel("files created before the program reads its queue")
    ax.set_title("Files it hears about")
    save(fig, __file__, "inotify_overflow.svg")
    return limit, rows.tolist()


if __name__ == "__main__":
    print(upload())
    print(race())
    print(overflow())
