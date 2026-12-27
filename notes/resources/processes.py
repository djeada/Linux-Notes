"""Figures for notes/processes.md."""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

SPAWN = r"""
for i in 1 2 3 4 5; do
    strace --seccomp-bpf -f -ttt -o trace -e trace=clone,execve,wait4,exit_group bash -c 'ls -lR /usr/lib/systemd; echo done' > /dev/null 2>&1
done
cat trace
"""


def spawn():
    """The life of one command, with the times that strace saw."""
    times = {}
    shell = None
    for line in measure(__file__, "spawn", SPAWN).splitlines():
        pid, time, what = line.split(maxsplit=2)
        shell = shell or pid
        who = "shell" if pid == shell else "child"
        name = re.sub(r"\W*(\w+).*", r"\1", what) + ("_end" if "resumed" in what or "exited" in what else "")
        times.setdefault((who, name), float(time))
    start = times["shell", "clone"]
    t = {key: (value - start) * 1000 for key, value in times.items()}
    loaded, ended = t["child", "execve"], t["child", "exit_group"]
    collected = t["shell", "wait4_end"]
    first, last = -0.55 * collected, 1.55 * collected

    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    bar = {"height": 0.42, "lw": 0}
    ax.barh(1, -first, left=first, color=C.blue, **bar)
    ax.barh(1, collected, left=0, color=C.light, **bar)
    ax.barh(1, last - collected, left=collected, color=C.blue, **bar)
    ax.barh(0, loaded, left=0, color=C.blue, **bar)
    ax.barh(0, ended - loaded, left=loaded, color=C.orange, **bar)
    ax.text(first / 2, 1, "bash", ha="center", va="center", color="white")
    ax.text((last + collected) / 2, 1, "bash", ha="center", va="center", color="white")
    ax.text(collected / 2, 1, "waits for its child", ha="center", va="center", color=C.ink)
    ax.text((loaded + ended) / 2, 0, "ls", ha="center", va="center", color="white")
    down = {"arrowstyle": "-|>", "color": C.gray, "lw": 1.6}
    ax.annotate("", (0, 0.21), (0, 0.79), arrowprops=down)
    ax.annotate("", (collected, 0.79), (collected, 0.21), arrowprops=down)
    ax.text(-0.08, 0.5, "clone: bash copies itself", ha="right", va="center", fontsize=10)
    ax.text(collected + 0.08, 0.5, "exit status 0", ha="left", va="center", fontsize=10)
    ax.annotate(
        f"execve: the copy becomes ls\nafter {loaded:.1f} ms", (loaded, -0.21), (loaded + 0.25, -0.66),
        fontsize=10, va="center", arrowprops={"arrowstyle": "-", "color": C.gray, "lw": 1},
    )  # fmt: skip
    ax.set_yticks([1, 0], ["shell", "child"], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(first - 0.1, last + 0.1)
    ax.set_xticks(range(int(collected) + 1))
    ax.set_ylim(-1, 1.3)
    ax.set_xlabel("milliseconds since the child was created")
    ax.grid(visible=False)
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "processes_spawn.svg")
    return t


LOGOUT = r"""
sudo useradd -m -s /bin/bash ben
ssh-keygen -q -t ed25519 -N '' -f key
sudo mkdir /home/ben/.ssh; sudo cp key.pub /home/ben/.ssh/authorized_keys; sudo chown -R ben: /home/ben/.ssh
ssh-keyscan localhost > known 2> /dev/null
cat > logout.py <<'P'
import subprocess, time
SSH = "ssh -tt -q -i key -o UserKnownHostsFile=known ben@localhost".split()
STARTS = ["JOB", "JOB &", "nohup JOB &", "JOB & disown", "setsid JOB", "screen -dm JOB", "systemd-run --user JOB"]
def alive():
    return subprocess.run(["pgrep", "-u", "ben", "-x", "sleep"], capture_output=True).returncode == 0
for linger in "no", "yes":
    if linger == "yes":
        subprocess.run(["sudo", "loginctl", "enable-linger", "ben"])
        STARTS = STARTS[-1:]
    for start in STARTS:
        for end in "exit", "lost":
            if (start, end) == ("JOB", "exit"): continue
            login = subprocess.Popen(SSH, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.5)
            login.stdin.write((start.replace("JOB", "sleep 4000") + "\n").encode()); login.stdin.flush()
            time.sleep(1)
            assert alive()
            if end == "exit":
                login.stdin.write(b"exit\n"); login.stdin.flush(); login.wait()
            login.kill()
            time.sleep(15)
            print(start.replace("JOB", "job"), linger, end, "running" if alive() else "ended", sep=",")
            subprocess.run(["sudo", "pkill", "-9", "-u", "ben", "sleep"])
P
python3 logout.py
"""


def logout():
    """Which jobs are still there 15 seconds after the end of an SSH connection."""
    rows = {}
    for line in measure(__file__, "logout", LOGOUT).splitlines():
        start, linger, end, result = line.split(",")
        rows.setdefault("  the same, with linger" if linger == "yes" else start, {})[end] = result
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    for i, (start, results) in enumerate(rows.items()):
        ax.text(0, -i, start, family="monospace", va="center", fontsize=10.5)
        for x, end in [(4.6, "exit"), (6.6, "lost")]:
            result = results.get(end)
            if result:
                colour = C.aqua if result == "running" else C.red
                ax.add_patch(plt.Rectangle((x - 0.95, -i - 0.4), 1.9, 0.8, fc=colour, lw=0))
            ax.text(x, -i, result or "not possible", ha="center", va="center", color="white" if result else C.gray)
    ax.text(0, 0.85, "started with", fontweight="bold")
    ax.text(4.6, 0.85, "exit typed", ha="center", fontweight="bold")
    ax.text(6.6, 0.85, "connection lost", ha="center", fontweight="bold")
    ax.set_xlim(-0.05, 7.6)
    ax.set_ylim(-len(rows) + 0.5, 1.2)
    ax.axis("off")
    save(fig, __file__, "processes_logout.svg")
    return rows


NICE = r"""
cat > share.py <<'P'
import os, subprocess, time
SPIN = "import os, sys; os.sched_setaffinity(0, {1}); os.nice(int(sys.argv[1])); print(os.getpid(), flush=True)\nwhile True: pass"
open("spin.py", "w").write(SPIN)
def start(nice, *login):
    process = subprocess.Popen([*login, "python3", "spin.py", str(nice)], stdout=subprocess.PIPE, text=True)
    return process, int(process.stdout.readline())
def used(pid):
    return int(open(f"/proc/{pid}/schedstat").read().split()[0])
SSH = "ssh -q -i key -o UserKnownHostsFile=known ada@localhost".split()
for name, login, values in ("one", [], (0, 1, 2, 3, 5, 7, 10, 13, 16, 19)), ("two", SSH, (0, 5, 10, 15, 19)):
    for nice in values:
        pair = [start(0, *login), start(nice, *login)]
        time.sleep(0.3)
        before = [used(pid) for _, pid in pair]
        time.sleep(4)
        given = [used(pid) - old for (_, pid), old in zip(pair, before)]
        print(name, nice, 100 * given[1] / sum(given), sep=",")
        for process, pid in pair:
            os.kill(pid, 9); process.wait()
P
ssh-keygen -q -t ed25519 -N '' -f key
cat key.pub >> ~/.ssh/authorized_keys
ssh-keyscan localhost > known 2> /dev/null
python3 share.py
"""


def nice():
    """The part of a CPU that the nicer of two busy programs gets."""
    rows = [line.split(",") for line in measure(__file__, "nice", NICE).splitlines()]
    one = [(int(n), float(share)) for name, n, share in rows if name == "one"]
    two = [(int(n), float(share)) for name, n, share in rows if name == "two"]
    x = np.linspace(0, 19, 200)
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.plot(x, 100 / (1 + 1.25**x), color=C.blue, zorder=2)
    ax.scatter(*zip(*one), color=C.blue, zorder=3, s=50)
    ax.plot([0, 19], [50, 50], color=C.orange, ls="--", lw=1.5, zorder=1)
    ax.scatter(*zip(*two), color=C.orange, zorder=3, s=50, marker="s")
    ax.text(12, 53, "in two SSH logins", color=C.orange, ha="center")
    ax.text(5.6, 26, r"in the same login, and the curve $1/(1+1.25^n)$", color=C.blue)
    ax.set_xticks([0, 5, 10, 15, 19])
    ax.set_yticks([0, 10, 20, 30, 40, 50], ["0", "10 %", "20 %", "30 %", "40 %", "50 %"])
    ax.set_xlim(-0.5, 19.6)
    ax.set_ylim(0, 60)
    ax.set_xlabel("nice value of the second program (the first has 0)")
    ax.set_title("CPU time of the second program")
    save(fig, __file__, "processes_nice.svg")
    return rows


if __name__ == "__main__":
    print(spawn())
    print(logout())
    print(nice())
