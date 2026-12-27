"""Figures for notes/shells_and_bash_configuration.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "cron fish ksh93u+m tcsh tmux zsh"


def terminal():
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    boxes = [
        (0, "Terminal", "draws the window,\nreads the keyboard", C.blue),
        (3.05, "/dev/pts/0", "device file\nin the kernel", C.violet),
        (6.1, "Shell", "bash: reads the line,\nstarts programs", C.orange),
    ]
    for x, title, text, colour in boxes:
        ax.add_patch(plt.Rectangle((x, 1.2), 2.05, 1.25, fc="white", ec=colour, lw=1.8))
        ax.add_patch(plt.Rectangle((x, 2.02), 2.05, 0.43, fc=colour, ec=colour, lw=1.8))
        ax.text(x + 1.025, 2.225, title, ha="center", va="center", color="white", fontweight="bold")
        ax.text(x + 1.025, 1.6, text, ha="center", va="center", fontsize=9.5, linespacing=1.4)
    for y, text, forward in [(2.0, "ls ⏎".replace("⏎", "+ Enter"), True), (1.45, "characters", False)]:
        for x in (2.05, 5.1):
            ends = ((x + 0.95, y), (x + 0.05, y)) if forward else ((x + 0.05, y), (x + 0.95, y))
            ax.annotate("", *ends, arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.5})
            ax.text(x + 0.5, y + 0.1, text, ha="center", fontsize=9, color=C.gray)
    ax.add_patch(plt.Rectangle((6.1, 0), 2.05, 0.6, fc=C.aqua, ec=C.aqua))
    ax.text(7.125, 0.3, "ls", ha="center", va="center", color="white", fontweight="bold")
    ax.annotate("", (7.125, 0.62), (7.125, 1.18), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.5})
    ax.text(7.25, 0.82, "starts", fontsize=9, color=C.gray)
    ax.annotate(
        "", (4.075, 1.18), (6.08, 0.3),
        arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.5, "connectionstyle": "angle,angleA=0,angleB=90"},
    )  # fmt: skip
    ax.text(5.1, 0.4, "writes its output", ha="center", fontsize=9, color=C.gray)
    ax.set_xlim(-0.05, 8.25)
    ax.set_ylim(-0.05, 2.55)
    ax.axis("off")
    save(fig, __file__, "shells_terminal.svg")


FILES = r"""
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519; cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys
printf 'Host localhost\n  StrictHostKeyChecking no\n' > ~/.ssh/config; chmod 600 ~/.ssh/config
T=/tmp/trace; : > $T; chmod 666 $T; export TERM=xterm
mark() { sudo sed -i "1i echo -n '$2+ ' >> $T" $1; echo "echo -n '$2 ' >> $T" | sudo tee -a $1 > /dev/null; }
mark /etc/profile profile; mark /etc/bash.bashrc bash.bashrc
for f in profile bashrc bash_logout; do mark ~/.$f .$f; done
printf '#!/bin/bash\n:\n' > s.sh; chmod +x s.sh
typed() { : > $T; (sleep 1; echo exit; sleep 1) | script -qec "$2" /dev/null > /tmp/out 2>&1; echo "$1|$(cat $T)"; }
alone() { : > $T; "${@:2}" > /tmp/out 2>&1 < /dev/null; echo "$1|$(cat $T)"; }
typed "ssh server" "ssh -tt localhost"
typed "su - ada, sudo -i" "sudo su - ada"
typed "new tmux window" "tmux"
typed "new terminal tab, bash" "bash"
typed "su ada, sudo -s" "sudo su ada"
alone "ssh server command" ssh localhost true
alone "su - ada -c command" sudo su - ada -c true
alone "bash -l script.sh" bash -l ./s.sh
alone "./script.sh" ./s.sh
: > $T; printf 'SHELL=/bin/bash\n* * * * * true; touch /tmp/ran\n' | crontab -
while [ ! -e /tmp/ran ]; do sleep 1; done; echo "cron job|$(cat $T)"
alone "systemd service" sudo systemd-run --wait -q -p User=ada /home/ada/s.sh
"""


def files():
    rows = [line.split("|") for line in measure(__file__, "files", FILES, packages=PACKAGES).splitlines()]
    columns = ["profile", "bash.bashrc", ".profile", ".bashrc", ".bash_logout"]
    titles = ["/etc/\nprofile", "/etc/\nbash.bashrc", "~/\n.profile", "~/\n.bashrc", "~/\n.bash_logout"]
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    for x, title in enumerate(titles):
        ax.text(x, 0.9, title, ha="center", va="center", fontsize=8.5, family="monospace", linespacing=1.3)
    groups = {0: "login,\ninteractive", 3: "interactive", 5: "for one\ncommand", 8: "script,\ncron, service"}
    y = 0.0
    for i, (way, trace) in enumerate(rows):
        if i in groups:
            y -= 0.25 if i else 0
            size = next(k for k in [*groups, len(rows)] if k > i) - i
            ax.text(-3.95, y - (size - 1) / 2, groups[i], ha="left", va="center", fontsize=9.5, color=C.gray)
            if i:
                ax.plot([-3.95, 4.5], [y + 0.62] * 2, color=C.light, lw=1)
        ax.text(-0.55, y, way, ha="right", va="center", fontsize=10.5)
        opened = [word[:-1] for word in trace.split() if word.endswith("+")]
        for x, name in enumerate(columns):
            ax.add_patch(plt.Rectangle((x - 0.42, y - 0.38), 0.84, 0.76, fc="#f3f3f3", ec="none"))
            if name in opened:
                whole = name in trace.split()
                colour = C.blue if whole else C.orange
                ax.add_patch(plt.Rectangle((x - 0.42, y - 0.38), 0.84 if whole else 0.3, 0.76, fc=colour, ec="none"))
                where = x if whole else x - 0.27
                ax.text(
                    where, y, str(opened.index(name) + 1), ha="center", va="center", color="white", fontweight="bold"
                )
        y -= 0.92
    ax.add_patch(plt.Rectangle((-0.42, y - 0.35), 0.3, 0.45, fc=C.blue))
    ax.text(0, y - 0.12, "read, in this order", va="center", fontsize=9.5)
    ax.add_patch(plt.Rectangle((2.0, y - 0.35), 0.15, 0.45, fc=C.orange))
    ax.text(2.25, y - 0.12, "left after the first lines", va="center", fontsize=9.5)
    ax.set_xlim(-4, 4.55)
    ax.set_ylim(y - 0.45, 1.35)
    ax.axis("off")
    save(fig, __file__, "shells_files.svg")
    return rows


START = r"""
cat > tool <<'P'
#!/usr/bin/python3
print(":")
P
chmod +x tool; mkdir more; cp ~/.bashrc more/; cp ~/.profile more/
for i in 1 2 3; do echo "eval \"\$($PWD/tool)\"" >> more/.bashrc; done
cat > time.py <<'P'
import os, statistics, subprocess, time
home = os.environ["HOME"]
cases = [("sh -c (Dash)", home, "dash -c :"), ("bash -c", home, "bash -c :"),
         ("bash, no files", home, "bash --norc -i -c :"), ("bash, new tab", home, "bash -i -c :"),
         ("bash, login", home, "bash -l -i -c :"), ("bash, new tab, plus 3 lines", home + "/more", "bash -i -c :")]
for name, folder, command in cases:
    env = {"HOME": folder, "PATH": "/usr/bin", "TERM": "xterm-256color", "LANG": "C.UTF-8"}
    times = []
    for _ in range(200):
        start = time.perf_counter()
        subprocess.run(command.split(), env=env, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        times.append((time.perf_counter() - start) * 1000)
    print(name, round(statistics.median(times), 2), sep="|")
P
python3 time.py
"""


def start():
    text = measure(__file__, "start", START, packages=PACKAGES)
    rows = [(name, float(ms)) for name, ms in (line.split("|") for line in text.splitlines())]
    labels = [
        "sh -c :   (Dash)",
        "bash -c :",
        "interactive, without files",
        "interactive, Debian's ~/.bashrc",
        "login, all of Debian's files",
        'interactive, plus three lines\neval "$(tool)" in ~/.bashrc',
    ]
    fig, ax = plt.subplots(figsize=(7.6, 3.4))
    for i, (_, ms) in enumerate(rows):
        ax.barh(-i, ms, height=0.6, color=C.blue if i < 3 else C.orange)
        ax.text(ms + 0.6, -i, f"{ms:.1f} ms", va="center", fontsize=10)
    ax.set_yticks([-i for i in range(len(rows))], labels, color=C.ink)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.set_xlim(0, max(ms for _, ms in rows) * 1.15)
    ax.grid(visible=False)
    ax.spines[["bottom"]].set_visible(False)
    ax.set_title("Time until a shell has started and ended (median of 200)")
    save(fig, __file__, "shells_start.svg")
    return rows


if __name__ == "__main__":
    terminal()
    print(files())
    print(start())
