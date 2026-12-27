"""Figures for notes/environment_variable.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "busybox-static cron docker-compose podman python3-venv"


def process(ax, x, y, title, lines, colour):
    ax.add_patch(plt.Rectangle((x, y), 2.1, 1.3, fc="white", ec=colour, lw=1.8, zorder=2))
    ax.add_patch(plt.Rectangle((x, y + 0.88), 2.1, 0.42, fc=colour, ec=colour, lw=1.8, zorder=2))
    ax.text(x + 1.05, y + 1.09, title, ha="center", va="center", color="white", fontweight="bold", zorder=3)
    for i, (text, ink) in enumerate(lines):
        ax.text(x + 0.12, y + 0.62 - 0.36 * i, text, va="center", fontsize=9.5, family="monospace", color=ink, zorder=3)


def copies():
    fig, ax = plt.subplots(figsize=(8.4, 2.7))
    process(ax, 0, 0.55, "shell", [("COLOR=blue", C.ink), ("HOME=/home/ada", C.ink)], C.blue)
    process(ax, 3.05, 0.55, "setup.sh", [("COLOR=blue  red", C.ink), ("HOME=/home/ada", C.ink)], C.orange)
    process(ax, 6.1, 0.55, "its programs", [("COLOR=red", C.ink), ("HOME=/home/ada", C.ink)], C.aqua)
    ax.plot([3.77, 4.18], [1.17, 1.17], color=C.red, lw=1.6, zorder=4)
    for x in (2.1, 5.15):
        ax.annotate(
            "", (x + 0.93, 1.35), (x + 0.04, 1.35), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.7}
        )
        ax.text(x + 0.475, 1.45, "copy", ha="center", fontsize=9.5, color=C.gray)
    ax.annotate(
        "", (1.05, 0.5), (4.1, 0.5),
        arrowprops={"arrowstyle": "-|>", "color": C.red, "lw": 1.5, "ls": "--", "connectionstyle": "arc3,rad=-0.22"},
    )  # fmt: skip
    ax.text(2.57, 0.17, "×", ha="center", va="center", color=C.red, fontsize=22, fontweight="bold")
    ax.text(4.4, 0.12, "no change ever comes back", va="center", fontsize=10, color=C.red)
    ax.set_xlim(-0.05, 8.25)
    ax.set_ylim(-0.1, 1.95)
    ax.axis("off")
    save(fig, __file__, "env_copies.svg")


def lookup():
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    ax.text(0, 2.35, "$ greet", family="monospace", fontsize=13, fontweight="bold", va="center")
    ax.text(0, 1.72, "First the shell itself", fontsize=10, color=C.gray)
    for i, name in enumerate(["alias?", "function?", "builtin?", "remembered?"]):
        ax.add_patch(plt.Rectangle((i * 1.35, 1.05), 1.22, 0.5, fc="white", ec=C.violet, lw=1.6))
        ax.text(i * 1.35 + 0.61, 1.3, name, ha="center", va="center", fontsize=9.5)
        if i:
            ax.annotate("", (i * 1.35, 1.3), (i * 1.35 - 0.13, 1.3), arrowprops={"arrowstyle": "-", "color": C.gray})
    ax.text(0, 0.62, "Then the directories in PATH", fontsize=10, color=C.gray)
    folders = [("/home/ada/bin", "version 2", C.orange), ("/home/ada/tools", "version 1", C.gray)]
    folders += [("/usr/local/bin", "", C.light), ("/usr/bin", "", C.light), ("/bin", "", C.light)]
    x = 0
    for name, found, colour in folders:
        width = 0.35 + 0.105 * len(name)
        chosen = colour == C.orange
        ax.add_patch(plt.Rectangle((x, -0.05), width, 0.5, fc=colour if chosen else "white", ec=colour, lw=1.6))
        ax.text(
            x + width / 2, 0.2, name, ha="center", va="center", fontsize=9, family="monospace",
            color="white" if chosen else C.ink,
        )  # fmt: skip
        note = {
            "version 2": "greet, version 2:\nfound, stop here",
            "version 1": "greet, version 1:\nnever reached",
        }.get(found, "")
        ax.text(x + width / 2, -0.18, note, ha="center", va="top", fontsize=9, color=colour, linespacing=1.35)
        x += width + 0.1
    ax.set_xlim(-0.05, x)
    ax.set_ylim(-0.75, 2.6)
    ax.axis("off")
    save(fig, __file__, "env_path.svg")


PLACES = r"""
echo 'export V_PROFILE=1' >> ~/.profile; echo 'export V_BASHRC=1' >> ~/.bashrc
echo 'export V_PROFILED=1' | sudo tee /etc/profile.d/v.sh > /dev/null
echo 'V_ETC=1' | sudo tee -a /etc/environment > /dev/null
mkdir -p ~/.config/environment.d; echo 'V_ENVD=1' > ~/.config/environment.d/v.conf
sudo systemctl restart user@1000
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519; cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys
printf 'Host localhost\n  StrictHostKeyChecking no\n' > ~/.ssh/config; chmod 600 ~/.ssh/config
show() { echo "$1|$(grep -o '^V_[A-Z]*' | tr '\n' ' ')"; }
printf 'export V_EXPORT=1\nenv > /tmp/login\nsudo env > /tmp/sudo\nexit\n' > input
script -qec "ssh -tt localhost" /dev/null < input > /dev/null 2>&1
printf '* * * * * env > /tmp/c; mv /tmp/c /tmp/cron\n' | crontab -
while [ ! -e /tmp/cron ]; do sleep 1; done
show login < /tmp/login
ssh localhost env | show command
show cron < /tmp/cron
systemd-run --user -q --wait --pipe env | show user
sudo systemd-run -q --wait --pipe -p User=ada env | show system
show sudo < /tmp/sudo
"""


def places():
    text = measure(__file__, "places", PLACES, packages=PACKAGES)
    seen = {name: found.split() for name, found in (line.split("|") for line in text.splitlines())}
    columns = [
        ("login", "ssh\nlogin"), ("command", "command\nover ssh"), ("cron", "cron\njob"),
        ("user", "user\nservice"), ("system", "system\nservice"), ("sudo", "sudo\ncommand"),
    ]  # fmt: skip
    rows = [
        ("V_EXPORT", "export at the prompt"), ("V_BASHRC", "~/.bashrc"), ("V_PROFILE", "~/.profile"),
        ("V_PROFILED", "/etc/profile.d/*.sh"), ("V_ETC", "/etc/environment"),
        ("V_ENVD", "~/.config/environment.d/*.conf"),
    ]  # fmt: skip
    fig, ax = plt.subplots(figsize=(8.4, 3.7))
    for x, (_, title) in enumerate(columns):
        ax.text(x, 0.95, title, ha="center", va="center", fontsize=9.5)
    for i, (variable, place) in enumerate(rows):
        ax.text(-0.6, -i, place, ha="right", va="center", fontsize=9.5, family="monospace" if i else None)
        for x, (who, _) in enumerate(columns):
            there = variable in seen[who]
            ax.add_patch(plt.Rectangle((x - 0.45, -i - 0.4), 0.9, 0.8, fc=C.blue if there else "#f3f3f3", ec="none"))
            ax.text(x, -i, "yes" if there else "–", ha="center", va="center", color="white" if there else C.gray)
    ax.set_xlim(-4.0, 5.5)
    ax.set_ylim(-5.5, 1.35)
    ax.axis("off")
    save(fig, __file__, "env_places.svg")
    return seen


if __name__ == "__main__":
    copies()
    lookup()
    print(places())
