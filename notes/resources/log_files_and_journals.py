"""Figures for notes/log_files_and_journals.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# The night of the note, with a second access log of nginx that has milliseconds.
SETUP = (ROOT / "examples" / "log_files_and_journals.sh").read_text(encoding="utf-8")
PRECISE = "access_log /var/log/nginx/access.log; access_log /var/log/nginx/precise.log precise;"
NIGHT = (
    "printf 'log_format precise \"$msec $status $request_uri\";' | sudo tee /etc/nginx/conf.d/precise.conf > /dev/null\n"
    + SETUP.replace("listen 80 default_server;", "listen 80 default_server; " + PRECISE)
    + r"""
clear=@@@; echo "$clear"
date -d '2026-12-29 03:00' +%s
sudo sed 's/^/nginx /' /var/log/nginx/precise.log
sudo journalctl -u shop -u report -o short-unix --no-hostname | sed 's/^/journal /'
sudo journalctl -k -g 'Killed process' -o short-unix --no-hostname | sed 's/^/kernel /'
"""
)


def night():
    text = measure(__file__, "night", NIGHT, packages="jq nginx rsyslog").split("@@@\n", 1)[1]
    first, *lines = text.splitlines()
    zero, left, right = float(first), -4, 16
    events = []
    for line in lines:
        source, stamp, what = line.split(maxsplit=2)
        events.append((source, float(stamp) - zero, what))
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    down = next(t for s, t, w in events if s == "kernel")
    up = max(t for s, t, w in events if "shop is open" in w)
    report = next(t for s, t, w in events if "Starting report" in w)
    bar = {"height": 0.5, "lw": 0}
    ax.axvspan(down, up, color=C.red, alpha=0.08, lw=0)
    ax.barh(0, down - left, left=left, color=C.blue, **bar)
    ax.barh(0, right - up, left=up, color=C.blue, **bar)
    ax.text((left + down) / 2, 0, "running", ha="center", va="center", color="white", fontsize=10)
    ax.text((up + right) / 2, 0, "running again", ha="center", va="center", color="white", fontsize=10)
    ax.text((down + up) / 2, 0, f"down for {up - down:.0f} seconds", ha="center", va="center", color=C.red, fontsize=10)
    ax.scatter([down], [1], marker="x", s=80, lw=2.6, color=C.red, zorder=3)
    ax.text(down + 0.35, 1, "Out of memory: Killed process (python3)", va="center", fontsize=10)
    ax.scatter([report], [2], marker="o", s=60, color=C.orange, zorder=3)
    ax.text(report + 0.35, 2, "loading all orders into memory", va="center", fontsize=10)
    requests = [(t, w.split()[0]) for s, t, w in events if s == "nginx" and left < t < right]
    for status, colour in (("200", C.green), ("502", C.red)):
        times = [t for t, code in requests if code == status]
        ax.scatter(times, [3] * len(times), marker="o", s=60, color=colour, zorder=3)
        ax.text(max(times) + 0.35, 3, f"{len(times)} × 502" if status == "502" else status, va="center", color=colour)
    names = ["state of the service", "journal, kernel", "journal, shop", "access log of nginx"]
    ax.set_yticks(range(4), names, color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xticks([0, 5, 10, 15], ["03:00:00", "03:00:05", "03:00:10", "03:00:15"])
    ax.set_xlim(left, right)
    ax.set_ylim(-0.5, 3.5)
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "log_night.svg")
    return down, up, len(requests)


def paths():
    fig, ax = plt.subplots(figsize=(8.8, 3.9))

    def box(x, y, text, colour, width=1.9, height=0.62, filled=False, family=None, size=10):
        ax.add_patch(
            plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.7)
        )
        ax.text(x + width / 2, y, text, ha="center", va="center", fontsize=size, family=family,
                color="white" if filled else C.ink, linespacing=1.35)  # fmt: skip

    def arrow(start, end, label="", where=None, bend=0.0):
        shape = {"arrowstyle": "-|>", "color": "#8a8a8a", "lw": 1.6, "connectionstyle": f"arc3,rad={bend}"}
        ax.annotate("", end, start, arrowprops=shape, zorder=0)
        if label:
            ax.text(*where, label, fontsize=9, color=C.gray, ha="center", va="center")

    box(0, 3.3, "a service prints", C.blue)
    box(0, 2.45, "sshd, sudo, cron", C.blue)
    box(0, 1.6, "the kernel", C.violet)
    box(0, 0.4, "nginx", C.gray)
    box(2.9, 2.45, "journald", C.orange, 1.5, 0.8, filled=True, size=11)
    box(5.35, 3.3, "/var/log/journal", C.orange, 2, family="monospace", size=9)
    box(5.35, 1.6, "rsyslog", C.aqua, 1.4, filled=True)
    box(7.75, 2.1, "/var/log/syslog\n/var/log/auth.log", C.aqua, 2.05, 0.75, family="monospace", size=9)
    box(7.75, 1.15, "another machine", C.aqua, 2.05)
    box(5.35, 0.4, "/var/log/nginx/access.log", C.gray, 2.95, family="monospace", size=9)
    box(8.3, 3.3, "journalctl", C.ink, 1.5, family="monospace", size=9.5)
    for y in (3.3, 2.45, 1.6):
        arrow((1.9, y), (2.9, 2.45 + (y - 2.45) * 0.3))
    arrow((4.4, 2.6), (5.35, 3.2))
    arrow((4.4, 2.3), (5.35, 1.7), "a copy", (5.1, 2.2))
    arrow((6.75, 1.68), (7.75, 2.02))
    arrow((6.75, 1.52), (7.75, 1.2))
    arrow((1.9, 0.4), (5.35, 0.4))
    arrow((7.35, 3.3), (8.3, 3.3))
    ax.set_xlim(-0.05, 9.9)
    ax.set_ylim(0, 3.75)
    ax.axis("off")
    save(fig, __file__, "log_paths.svg")


ROTATE = r"""
[ -x /usr/sbin/logrotate ] || { echo "no logrotate"; exit 1; }
mkdir -p ~/logs; cd ~/logs
cat > writer.py <<'PY'
import os, signal, sys, time
rate, seconds = float(sys.argv[1]), float(sys.argv[2])
flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
log, again = os.open("app.log", flags), False
def hup(*_):
    global again
    again = True
signal.signal(signal.SIGHUP, hup)
start, n = time.time(), 0
while time.time() - start < seconds:
    for _ in range(max(0, int((time.time() - start) * rate - n))):
        if again:
            os.close(log); log = os.open("app.log", flags); again = False
        os.write(log, b"%d the oven is hot\n" % n); n += 1
    time.sleep(0.0005)
print(n)
PY
for way in reload copytruncate; do
    for rate in 100 1000 10000 100000; do
        rm -f app.log* state
        if [ $way = reload ]; then
            printf '%s/app.log {\n size 1\n rotate 50\n create\n postrotate\n pkill -HUP -f [w]riter.py\n endscript\n}\n' "$PWD" > conf
        else
            printf '%s/app.log {\n size 1\n rotate 50\n copytruncate\n}\n' "$PWD" > conf
        fi
        chmod 644 conf
        python3 writer.py $rate 12 > written &
        for i in {1..10}; do sleep 1; /usr/sbin/logrotate -s state conf; done
        wait
        echo "$way,$rate,$(cat written),$(cat app.log* | awk '{print $1}' | sort -un | wc -l)"
    done
done
"""


def rotate():
    text = measure(__file__, "rotate", ROTATE, packages="jq nginx rsyslog")
    rows = [line.split(",") for line in text.splitlines()]
    lost = {(way, int(rate)): int(written) - int(found) for way, rate, written, found in rows}
    rates = [100, 1000, 10000, 100000]
    fig, ax = plt.subplots(figsize=(8, 2.9))
    for row, rate in enumerate(rates):
        value = lost["copytruncate", rate]
        ax.barh(-row, value, height=0.62, color=C.orange, label="copytruncate" if row == 0 else None)
        ax.text(value * 1.12, -row, f"{value} lines", va="center", fontsize=10)
    if any(lost["reload", rate] for rate in rates):
        raise ValueError(f"create and reload lost lines, too: {lost}")
    ax.text(
        5500, 0, "create and reload:\n0 lines at every speed", va="center", ha="right", color=C.blue, linespacing=1.4
    )
    ax.set_xscale("log")
    ax.set_xlim(1, 6000)
    ax.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    ax.set_yticks([-i for i in range(len(rates))], [f"{rate:,} lines per second".replace(",", " ") for rate in rates])
    ax.tick_params(axis="y", length=0, labelcolor=C.ink)
    ax.grid(visible=False, axis="y")
    ax.set_xlabel("lines lost in ten rotations with copytruncate (each step is ten times more)")
    save(fig, __file__, "log_rotate.svg")
    return lost


if __name__ == "__main__":
    paths()
    print(night())
    print(rotate())
