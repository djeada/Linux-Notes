"""Figures for notes/cron_jobs.md."""

import calendar
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

LINES = ["0 9 13 * *", "0 9 * * 5", "0 9 13 * 5", "0 9 */2 * 5"]
DAYS = (
    r"""
crontab - <<'T'
"""
    + "\n".join(f"{line} echo {i} $(date +\\%d) >> $HOME/ran" for i, line in enumerate(LINES))
    + r"""
T
sudo systemctl stop cron
for day in $(seq -w 31); do
    sudo date -s "2027-03-$day 08:59:58" > /dev/null
    sudo timeout 5 /usr/sbin/cron -f
done
cat ran
"""
)


def days():
    """On which days of March 2027 cron started jobs with these lines."""
    ran = [
        tuple(int(v) for v in line.split()) for line in measure(__file__, "days", DAYS, packages="cron").splitlines()
    ]
    weeks = calendar.Calendar().monthdayscalendar(2027, 3)
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 5.4))
    for i, (ax, line) in enumerate(zip(axes.flat, LINES)):
        for row, week in enumerate(weeks):
            for column, day in enumerate(week):
                if day:
                    on = (i, day) in ran
                    box = {"fc": C.orange if on else "#f1f1f1", "lw": 0}
                    ax.add_patch(plt.Rectangle((column + 0.05, -row - 0.95), 0.9, 0.9, **box))
                    ax.text(
                        column + 0.5, -row - 0.5, day, ha="center", va="center",
                        fontsize=9.5, color="white" if on else C.gray,
                    )  # fmt: skip
        for column, name in enumerate("MTWTFSS"):
            ax.text(column + 0.5, 0.3, name, ha="center", va="center", fontsize=9.5, color=C.ink)
        ax.set_title(line, family="monospace", fontsize=12, pad=6)
        ax.set_xlim(0, 7)
        ax.set_ylim(-5.05, 0.65)
        ax.axis("off")
    fig.subplots_adjust(hspace=0.25, wspace=0.12)
    save(fig, __file__, "cron_days.svg")
    return ran


OVERLAP = r"""
for d in vdb vdc; do
    sudo mkfs.ext4 -q /dev/$d; sudo mkdir /srv/$d; sudo mount /dev/$d /srv/$d; sudo chown ada: /srv/$d
    head -c 90M /dev/zero > /srv/$d/data
done
cat > job.sh <<'S'
#!/bin/bash
echo "$1 $$ start $(date +%s)" >> $HOME/times
dd if=/srv/$1/data of=/dev/null bs=64k count=1200 iflag=direct status=none
echo "$1 $$ end $(date +%s)" >> $HOME/times
S
chmod +x job.sh
sudo systemctl set-property cron.service IOReadBandwidthMax="/dev/vdb 1M" IOReadBandwidthMax="/dev/vdc 1M"
crontab - <<'T'
* * * * * $HOME/job.sh vdb
* * * * * flock -n /tmp/job.lock $HOME/job.sh vdc
T
sleep 400
date +%s
cat times
"""


def overlap():
    """A job that needs 80 seconds and is started every minute, without and with a lock."""
    text = measure(__file__, "overlap", OVERLAP, packages="cron", disks="256M 256M", memory=1024)
    lines = text.splitlines()
    now = next(int(line) for line in lines if re.fullmatch(r"\d+", line))
    events = [line.split() for line in lines if re.match(r"vd[bc] ", line)]
    zero = min(int(event[3]) for event in events)
    fig, axes = plt.subplots(2, 1, figsize=(7.8, 4.7), sharex=True, height_ratios=[1.35, 1])
    count = {}
    for ax, disk, colour, title in [
        (axes[0], "vdb", C.orange, "job.sh"),
        (axes[1], "vdc", C.blue, "flock -n /tmp/job.lock job.sh"),
    ]:
        runs = {}
        for name, pid, what, second in events:
            if name == disk:
                runs.setdefault(pid, {})[what] = (int(second) - zero) / 60
        for row, run in enumerate(sorted(runs.values(), key=lambda r: r["start"])):
            end = run.get("end", (now - zero) / 60)
            ax.barh(-row, end - run["start"], left=run["start"], height=0.72, color=colour, lw=0)
            if "end" not in run:
                ax.annotate("", (end + 0.12, -row), (end, -row), arrowprops={"arrowstyle": "->", "color": colour})
        count[disk] = runs
        ax.set_title(title, family="monospace", fontsize=11)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(visible=True, axis="x")
    axes[1].set_xlabel("minutes since the first start")
    axes[1].set_xticks(range(7))
    axes[1].set_xlim(-0.05, 6.4)
    fig.subplots_adjust(hspace=0.32)
    save(fig, __file__, "cron_overlap.svg")
    return count


if __name__ == "__main__":
    print(days())
    print(overlap())
