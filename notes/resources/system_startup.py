"""Figures for notes/system_startup.md."""

import re
import sys
import threading
import time
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from lab import Machine, Shell, image
from linuxviz import C, save, use_style

use_style()

UNITS = "local-fs.target sysinit.target basic.target ssh.service report.service backup-check.service multi-user.target"
PREPARE = r"""
echo 'GRUB_TERMINAL=serial' | sudo tee -a /etc/default/grub
sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="loglevel=6"/' /etc/default/grub
sudo update-grub
"""
SERVICES = r"""
for pair in backup-check:8 report:4; do
    printf '[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/bin/sleep %s\n[Install]\nWantedBy=multi-user.target\n' \
        ${pair#*:} | sudo tee /etc/systemd/system/${pair%:*}.service
    sudo systemctl enable ${pair%:*}
done
"""
LOOK = r"""
until systemctl is-system-running --wait > /dev/null 2>&1 || [ $? = 1 ]; do sleep 1; done
# not from the journal: it shows when it received a line of the kernel, not when the kernel wrote it
sudo dmesg | grep -E 'Linux version|Run /init' | cut -c1-60
systemctl show -p UserspaceTimestampMonotonic -p FinishTimestampMonotonic
for unit in UNITS; do
    systemctl show $unit -p Id,InactiveExitTimestampMonotonic,ActiveEnterTimestampMonotonic --value | paste -sd' '
done
systemd-analyze
""".replace("UNITS", UNITS)


def record():
    """Restart an ordinary machine and note when each line reaches its serial console."""
    kept = Path(__file__).resolve().parent / "data" / "system_startup_restart.txt"
    if kept.exists():
        return kept.read_text(encoding="utf-8")
    setup = (ROOT / "examples" / "system_startup.sh").read_text(encoding="utf-8")
    seen, running = [], True

    def watch(path):
        with path.open(encoding="utf-8", errors="replace") as console:
            console.seek(0, 2)
            while running:
                if line := console.readline():
                    seen.append((time.time(), line.strip()))
                else:
                    time.sleep(0.005)

    with Machine(image("debian", re.search("# packages: (.*)", setup)[1])) as machine:
        Shell(machine).run("{\n" + setup + PREPARE + "\n} > /dev/null 2>&1")
        thread = threading.Thread(target=watch, args=(Path(machine.folder.name) / "console.log",))
        thread.start()
        machine.reboot()
        plain = Shell(machine).run(LOOK)
        running = False
        thread.join()
        Shell(machine).run("{\n" + SERVICES + "\n} > /dev/null 2>&1")
        machine.reboot()
        slow = Shell(machine).run(LOOK)
    start = next(t for t, line in seen if "Restarting system" in line)
    wanted = re.compile("Restarting system|GRUB|Booting|Loading|Linux version|login:")
    console = [f"console {t - start:.3f} {line[:90]}" for t, line in seen if t >= start and wanted.search(line)]
    kept.write_text("\n".join([*console, "# without the services", plain, "# with them", slow, ""]), encoding="utf-8")
    return kept.read_text(encoding="utf-8")


def relay():
    """Who runs when, from the reset to the login."""
    text = record().split("# with them")[0]

    def at(pattern):
        return float(re.search(pattern, text)[1])

    kernel = at(r"console ([\d.]+) .*Linux version")
    marks = [
        0.0,
        at(r"console ([\d.]+) .*(?:GRUB|Booting|Loading)"),
        kernel,
        kernel + at(r"\[ *([\d.]+)\] Run /init"),
        kernel + at(r"UserspaceTimestampMonotonic=(\d+)") / 1e6,
        kernel + at(r"multi-user.target \d+ (\d+)") / 1e6,
    ]
    names = ["firmware", "GRUB", "kernel", "initramfs", "systemd"]
    finds = [
        "tests the hardware, looks for a disk to start from",
        "reads its menu, loads two files from /boot",
        "sets up memory and processors, unpacks the initramfs",
        "loads the driver of the disk, mounts the root filesystem",
        "starts everything else",
    ]
    colours = [C.gray, C.orange, C.violet, C.aqua, C.blue]
    fig, ax = plt.subplots(figsize=(8.8, 3.3))
    for i, (name, work, colour) in enumerate(zip(names, finds, colours, strict=True)):
        ax.barh(-i, marks[i + 1] - marks[i], left=marks[i], color=colour, height=0.62)
        right = marks[i + 1] + 0.06
        if i < 4:
            ax.text(right, -i, work, va="center", fontsize=10)
        else:
            ax.text(marks[i] - 0.06, -i, work, va="center", ha="right", fontsize=10)
        if i:
            ax.plot([marks[i]] * 2, [-i + 1 - 0.31, -i + 0.31], color=C.gray, lw=1, ls=":")
    ax.set_yticks([-i for i in range(5)], names, color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("seconds after the reset")
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "system_startup_relay.svg")
    print([round(mark, 2) for mark in marks])


def units():
    """What systemd started when, with two slow services."""
    rows = re.findall(r"^(\S+\.(?:target|service)) (\d+) (\d+)$", record().split("# with them")[1], re.MULTILINE)
    fig, ax = plt.subplots(figsize=(8.4, 3.3))
    for i, (name, begin, ready) in enumerate(rows):
        begin, ready = int(begin) / 1e6, int(ready) / 1e6
        slow = name in ("report.service", "backup-check.service")
        if name.endswith("target"):
            ax.scatter([ready], [-i], marker="D", s=60, color=C.violet, zorder=3)
        else:
            ax.barh(-i, max(ready - begin, 0.05), left=begin, color=C.orange if slow else C.blue, height=0.55)
        ax.text(ready + 0.18, -i, f"{ready:.1f} s", va="center", fontsize=10)
        print(name, round(begin, 2), round(ready, 2))
    ax.set_yticks([-i for i in range(len(rows))], [row[0] for row in rows], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, max(int(row[2]) for row in rows) / 1e6 + 1.2)
    ax.set_xlabel("seconds after the kernel started")
    ax.grid(visible=False, axis="y")
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "system_startup_units.svg")


def disk():
    """Where each stage finds the next one, on the disk of the machine."""
    fig, ax = plt.subplots(figsize=(8.8, 3.9))
    parts = [
        (0.0, 1.0, "sector 0", C.gray),
        (1.1, 1.7, "BIOS boot, 3 MB", C.orange),
        (2.9, 2.3, "EFI system, 124 MB", C.orange),
        (5.3, 3.7, "root filesystem, 20 GB", C.blue),
    ]
    for x, width, name, colour in parts:
        ax.add_patch(plt.Rectangle((x, 1.45), width, 1.1, fc=colour, alpha=0.14, ec=colour, lw=1.6))
        ax.text(x + width / 2, 2.32, name, ha="center", va="center", fontsize=9.5, color=colour, fontweight="bold")
    mono = {"family": "monospace", "fontsize": 9, "ha": "center", "va": "center"}
    ax.text(0.5, 1.82, "446 bytes", fontsize=9, ha="center", va="center")
    ax.text(1.95, 1.82, "rest of GRUB", fontsize=9, ha="center", va="center")
    ax.text(4.05, 1.82, "shimx64.efi\ngrubx64.efi", linespacing=1.4, **mono)
    ax.text(6.15, 1.82, "grub.cfg\nvmlinuz", linespacing=1.4, **mono)
    ax.text(7.95, 1.82, "initrd.img\n/sbin/init", linespacing=1.4, **mono)

    def bow(start, end, y, up, colour):
        ax.annotate(
            "", (end, y), (start, y), zorder=1,
            arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.8,
                        "connectionstyle": f"arc3,rad={-0.45 if up else 0.45}"},
        )  # fmt: skip

    ax.text(0.0, 3.55, "BIOS", fontweight="bold", color=C.violet, va="center")
    ax.annotate("", (0.4, 2.6), (0.25, 3.4), arrowprops={"arrowstyle": "-|>", "color": C.violet, "lw": 1.8})
    bow(0.6, 1.9, 2.6, True, C.violet)
    bow(2.1, 6.1, 2.6, True, C.violet)
    ax.text(2.9, 0.45, "UEFI", fontweight="bold", color=C.aqua, va="center", ha="right")
    ax.annotate("", (3.6, 1.4), (3.0, 0.55), arrowprops={"arrowstyle": "-|>", "color": C.aqua, "lw": 1.8})
    bow(4.2, 6.1, 1.4, False, C.aqua)
    ax.set_xlim(-0.05, 9.1)
    ax.set_ylim(0.2, 3.75)
    ax.axis("off")
    save(fig, __file__, "system_startup_disk.svg")


if __name__ == "__main__":
    disk()
    relay()
    units()
