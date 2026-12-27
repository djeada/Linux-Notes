"""Figures for notes/services.md."""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# unit NAME writes a unit file from its input
UNIT = r"""
unit() { sudo tee "/etc/systemd/system/$1.service" > /dev/null; sudo systemctl daemon-reload; }
"""


def states():
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    boxes = {
        "inactive": (0.2, 2.2, C.gray, "it is not running"),
        "activating": (3.5, 2.2, C.yellow, "it is getting ready"),
        "active": (6.8, 2.2, C.green, "it is running"),
        "failed": (6.8, 0.1, C.red, "it has crashed"),
    }
    for name, (x, y, colour, text) in boxes.items():
        ax.add_patch(plt.Rectangle((x, y), 1.75, 0.85, fc="white", ec=colour, lw=2, zorder=2))
        ax.text(x + 0.875, y + 0.56, name, ha="center", va="center", fontweight="bold", color=colour, zorder=3)
        ax.text(x + 0.875, y + 0.22, text, ha="center", va="center", fontsize=8.8, zorder=3)

    def arrow(start, end, label, where, bend=0.0, colour=C.gray, align="center", style="-"):
        shape = {"arrowstyle": "-|>", "color": colour, "lw": 1.7, "ls": style, "connectionstyle": f"arc3,rad={bend}"}
        ax.annotate("", end, start, arrowprops=shape, zorder=1)
        ax.text(*where, label, ha=align, va="center", fontsize=9.6, color=colour, linespacing=1.35)

    arrow((1.95, 2.62), (3.5, 2.62), "systemctl start,\nor at boot", (2.72, 3.0))
    arrow((5.25, 2.62), (6.8, 2.62), "ready\n(Type=)", (6.02, 3.0))
    arrow((7.6, 3.05), (1.1, 3.05), "systemctl stop, or it has finished its work", (4.35, 4.02), 0.17)
    arrow((7.67, 2.2), (7.67, 0.95), "it crashes,\nno Restart= or\ntoo many tries", (7.8, 1.58), 0, C.red, "left")
    arrow((7.2, 2.2), (4.4, 2.2), "it crashes, Restart= is set", (5.8, 1.5), -0.28, C.orange)
    arrow((6.8, 0.5), (1.0, 2.2), "reset-failed", (2.9, 0.66), -0.22, C.gray, "right", "--")
    ax.set_xlim(0, 9.2)
    ax.set_ylim(0, 4.25)
    ax.axis("off")
    save(fig, __file__, "services_states.svg")


CRASHES = (
    UNIT
    + r"""
try() {
    printf '[Service]\nExecStart=/bin/sh -c "sleep 0.2; exit 1"\nRestart=always\n%b' "$2" | unit "$1"
    sudo systemctl start "$1"
}
try default ''
try two 'RestartSec=2\n'
try steps 'RestartSec=1\nRestartSteps=4\nRestartMaxDelaySec=16\n'
sleep 46
for name in default two steps; do
    sudo journalctl -u $name -o short-monotonic --no-hostname | grep -E 'Started|too quickly' | sed "s/^/$name /"
    echo "$name state $(systemctl show -P ActiveState $name)"
done
"""
)


def restarts():
    starts, gave_up = {}, {}
    for line in measure(__file__, "crashes", CRASHES).splitlines():
        found = re.match(r"(\w+) \[ *([\d.]+)\] .*?(Started|too quickly)", line)
        if found:
            (starts if found[3] == "Started" else gave_up).setdefault(found[1], []).append(float(found[2]))
    names = {
        "default": "Restart=always",
        "two": "Restart=always\nRestartSec=2",
        "steps": "RestartSec=1\nRestartSteps=4\nRestartMaxDelaySec=16",
    }
    fig, ax = plt.subplots(figsize=(8.2, 3))
    for row, name in enumerate(names):
        times = [t - starts[name][0] for t in starts[name] if t - starts[name][0] < 45]
        ax.plot([0, 45], [-row, -row], color=C.light, lw=1, zorder=1)
        ax.scatter(times, [-row] * len(times), s=170, marker="|", color=C.blue, lw=2.2, zorder=2)
        if name in gave_up:
            end = gave_up[name][0] - starts[name][0]
            ax.scatter([end + 0.6], [-row], marker="x", color=C.red, s=60, lw=2.2, zorder=3)
            ax.text(
                end + 1.7, -row + 0.24, f"gives up after {len(times)} starts in {end:.1f} s", color=C.red, fontsize=10
            )
        else:
            ax.text(45.5, -row, f"{len(times)} starts", va="center", fontsize=10)
    ax.set_yticks([0, -1, -2], names.values(), family="monospace", fontsize=9, color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-1, 51)
    ax.set_xticks(range(0, 46, 10))
    ax.set_ylim(-2.5, 0.6)
    ax.grid(visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("seconds since the first start")
    ax.set_title("Each mark is a start of a program that crashes after 0.2 s")
    save(fig, __file__, "services_restart.svg")
    return {name: len(times) for name, times in starts.items()}


READY = (
    UNIT
    + r"""
cat > /tmp/db.py <<'PY'
import os, socket, time
time.sleep(3)
server = socket.create_server(("127.0.0.1", 5432))
print("listening", flush=True)
if "NOTIFY_SOCKET" in os.environ:
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
        notify.sendto(b"READY=1", os.environ["NOTIFY_SOCKET"])
while True:
    server.accept()[0].close()
PY
printf '[Unit]\nWants=db.service\nAfter=db.service\n[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/usr/bin/curl -sS telnet://127.0.0.1:5432\n' | unit ask
for type in simple notify; do
    printf '[Service]\nType=%s\nExecStart=/usr/bin/python3 /tmp/db.py\n' $type | unit db
    since=$(date +%s.%N)
    sudo systemctl start ask 2> /dev/null
    sleep 4
    show() { systemctl show -P "$2" "$1"; }
    echo "$type,$(show db ExecMainStartTimestampMonotonic),$(sudo journalctl -u db --since "@$since" -o short-monotonic | grep listening | tr -d '[' | awk '{print $1 * 1000000}'),$(show db ActiveEnterTimestampMonotonic),$(show ask ExecMainStartTimestampMonotonic),$(show ask Result)"
    sudo systemctl stop db ask
done
"""
)


def ready():
    fig, axes = plt.subplots(2, 1, figsize=(8.2, 3.5), sharex=True)
    result = {}
    for ax, line in zip(axes, measure(__file__, "ready", READY).splitlines(), strict=True):
        kind, *times, outcome = line.split(",")
        start, listening, active, asked = [float(t) for t in times]
        listening, active, asked = [(t - start) / 1e6 for t in (listening, active, asked)]
        result[kind] = (listening, active, asked, outcome)
        ax.barh(1, listening, height=0.5, color=C.light)
        ax.barh(1, 4.2 - listening, left=listening, height=0.5, color=C.blue)
        ax.text(listening / 2, 1, "db is loading", ha="center", va="center", fontsize=10)
        ax.text((4.2 + listening) / 2, 1, "db can answer", ha="center", va="center", fontsize=10, color="white")
        good = outcome == "success"
        ax.scatter([asked], [0], marker="o" if good else "x", s=75, lw=2.5, color=C.green if good else C.red, zorder=3)
        words = "ask is started and gets its answer" if good else 'ask is started: "Connection refused"'
        ax.text(asked + (-0.1 if good else 0.1), 0, words, ha="right" if good else "left", va="center", fontsize=10)
        ax.plot([active, active], [0.62, 1.5], color=C.orange, lw=2)
        ax.text(active + 0.05, 1.62, "active", color=C.orange, fontsize=10, va="center")
        ax.set_yticks([1, 0], ["db", "ask"], color=C.ink)
        ax.tick_params(axis="y", length=0)
        ax.set_ylim(-0.5, 1.8)
        ax.set_xlim(-0.05, 4.2)
        ax.grid(visible=False)
        ax.spines["left"].set_visible(False)
        ax.set_title(f"Type={kind}", fontsize=11, family="monospace")
    axes[1].set_xlabel("seconds after systemctl start ask")
    fig.tight_layout()
    save(fig, __file__, "services_ready.svg")
    return result


SETTINGS = [
    "User=shop",
    "NoNewPrivileges=yes",
    "ProtectSystem=strict",
    "ProtectHome=yes",
    "PrivateTmp=yes",
    "PrivateDevices=yes",
    "CapabilityBoundingSet=",
    "SystemCallFilter=@system-service",
    "RestrictAddressFamilies=AF_INET AF_INET6",
    "RestrictNamespaces=yes",
    "ProtectKernelTunables=yes",
    "ProtectKernelModules=yes",
]
EXPOSURE = (
    UNIT
    + "sudo useradd --system shop\nlines=''\n"
    + 'check() { lines="$lines$1\n"; printf \'[Service]\\nExecStart=/bin/sleep infinity\\n%s\' "$lines" | unit box; '
    + "systemd-analyze security --no-pager box.service | tail -n 1 | grep -oE '[0-9.]+ [A-Z]+' | tail -n 1; }\n"
    + "\n".join(f"check '{line}'" for line in ["", *SETTINGS])
)


def exposure():
    scores = [float(line.split()[0]) for line in measure(__file__, "exposure", EXPOSURE).splitlines()]
    fig, ax = plt.subplots(figsize=(8.2, 4.1))
    for row, (name, score) in enumerate(zip(["no settings", *SETTINGS], scores, strict=True)):
        ax.barh(-row, score, height=0.68, color=C.gray if row == 0 else C.blue)
        ax.text(score + 0.12, -row, f"{score:.1f}", va="center", fontsize=10)
        ax.text(
            -0.15, -row, name if row == 0 else "+ " + name, ha="right", va="center", fontsize=9.5, family="monospace"
        )
    ax.set_xlim(0, 10.4)
    ax.set_ylim(-len(SETTINGS) - 0.6, 0.6)
    ax.set_yticks([])
    ax.grid(visible=False, axis="y")
    ax.set_xlabel("exposure according to systemd-analyze security")
    save(fig, __file__, "services_exposure.svg")
    return scores


if __name__ == "__main__":
    states()
    print(restarts())
    print(ready())
    print(exposure())
