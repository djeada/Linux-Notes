"""Figures for notes/rhcsa.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, save, use_style

use_style()

PACKAGES = "at autofs bzip2 chrony createrepo_c dosfstools firewalld flatpak httpd lvm2 nfs-utils rpm-build tuned"

# Seven settings: how to see it, how to change it now, how to change it for later
SETTINGS = [
    ("service runs", "systemctl is-active httpd", "systemctl start httpd", "systemctl enable httpd", "active"),
    (
        "port open in the firewall",
        "sudo firewall-cmd --query-service=http",
        "firewall-cmd --add-service=http",
        "firewall-cmd --permanent --add-service=http",
        "yes",
    ),
    ("disk mounted", "findmnt -n -o TARGET /data", "mount /dev/vdb /data", "line in /etc/fstab", "/data"),
    (
        "second address",
        "ip -br addr | grep -o 10.0.2.50",
        "ip addr add 10.0.2.50/24 dev CARD",
        "nmcli con mod NAME +ipv4.addresses 10.0.2.50/24",
        "10.0.2.50",
    ),
    ("kernel setting", "sysctl -n vm.swappiness", "sysctl -w vm.swappiness=17", "file in /etc/sysctl.d", "17"),
    (
        "SELinux boolean",
        "getsebool httpd_use_nfs | cut -d' ' -f3",
        "setsebool httpd_use_nfs on",
        "setsebool -P httpd_use_nfs on",
        "on",
    ),
    (
        "SELinux label",
        "stat -c %C /srv/shop | cut -d: -f3",
        "chcon -t httpd_sys_content_t /srv/shop",
        "semanage fcontext -a -t httpd_sys_content_t /srv/shop",
        "httpd_sys_content_t",
    ),
]
PREPARE = """
sudo mkdir -p /data /srv/shop
sudo mkfs.xfs -q -f /dev/vdb
sudo systemctl enable --now firewalld
"""
REAL = {
    "line in /etc/fstab": "sh -c 'echo /dev/vdb /data xfs defaults 0 0 >> /etc/fstab'",
    "file in /etc/sysctl.d": "sh -c 'echo vm.swappiness=17 > /etc/sysctl.d/90-lab.conf'",
}


def survival():
    """Change everything the quick way and restart, then everything the lasting way and restart."""
    kept = Path(__file__).resolve().parent / "data" / "rhcsa_survival.txt"
    if not kept.exists():
        from lab import Machine, Shell, image

        with Machine(image("alma", PACKAGES), disks=["1G"]) as vm:
            kept.write_text(survival_run(vm, Shell), encoding="utf-8")
    return [line.split(",") for line in kept.read_text(encoding="utf-8").splitlines()]


def survival_run(vm, shell_type):
    shell = shell_type(vm)
    shell.run(PREPARE)
    card = shell.run("ip -br link | awk '$1 != \"lo\" {print $1; exit}'")
    name = shell.run(f"nmcli -g GENERAL.CONNECTION device show {card}")
    look = lambda: [int(shell.run(see) == good) for _, see, _, _, good in SETTINGS]
    seen = [look()]
    for way in (2, 3):
        for setting in SETTINGS:
            command = REAL.get(setting[way], setting[way]).replace("CARD", card).replace("NAME", f"'{name}'")
            shell.run("sudo " + command)
        seen.append(look())
        shell.close()
        vm.reboot()
        shell = shell_type(vm)
        shell.run("sudo systemctl is-system-running --wait")
        seen.append(look())
        shell.run("sudo restorecon -R /srv/shop")
        seen.append(look())
    shell.close()
    return "\n".join(",".join(map(str, [SETTINGS[i][0], *column])) for i, column in enumerate(zip(*seen))) + "\n"


def matrix():
    """One row for each setting; dots show whether it is in effect."""
    rows = survival()
    fig, ax = plt.subplots(figsize=(8.8, 4.2))
    # columns of the data: 0 start, 1 quick, 2 restart, 3 restorecon, 4 lasting, 5 restart, 6 restorecon
    columns = [(1, 0, "at once"), (2, 1, "after the\nrestart"), (4, 2.6, "at once"), (5, 3.6, "after the\nrestart")]
    for i, (name, *seen) in enumerate(rows):
        y = -i
        ax.text(-0.75, y, name, ha="right", va="center")
        for column, x, _ in columns:
            works = seen[column] == "1"
            ax.scatter(
                [x], [y], s=190, color=C.blue if works else "white", ec=C.blue if works else C.red, lw=2, zorder=3
            )
        ax.plot([-0.4, 4.0], [y, y], color="#ebebeb", lw=1, zorder=1)
    for _, x, label in columns:
        ax.text(x, 0.55, label, ha="center", va="bottom", color=C.gray, linespacing=1.2)
    ax.text(0.5, 1.75, "the quick way", ha="center", fontweight="bold")
    ax.text(3.1, 1.75, "the lasting way", ha="center", fontweight="bold")
    ax.scatter([4.75], [-2.4], s=190, color=C.blue, ec=C.blue, lw=2)
    ax.text(5.0, -2.4, "in effect", va="center")
    ax.scatter([4.75], [-3.3], s=190, color="white", ec=C.red, lw=2)
    ax.text(5.0, -3.3, "not in effect", va="center")
    ax.set_xlim(-3.6, 6.3)
    ax.set_ylim(-len(rows) + 0.4, 2.1)
    ax.axis("off")
    save(fig, __file__, "rhcsa_survival.svg")


def box(ax, x, y, width, height, text, colour, filled=True, size=10.5, weight="normal"):
    ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour if filled else "white", ec=colour, lw=1.6))
    ax.text(
        x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=size, fontweight=weight,
        color="white" if filled else C.ink, linespacing=1.35,
    )  # fmt: skip


def machines():
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    for x, name, address in [(0, "lab", "192.168.50.10"), (6.2, "server", "192.168.50.20")]:
        ax.add_patch(plt.Rectangle((x, 0), 3.4, 4.1, fc="#f7f7f7", ec=C.gray, lw=1.6))
        ax.text(x + 0.2, 3.75, name, fontweight="bold", fontsize=12.5, va="center")
        ax.text(x + 3.2, 3.75, address, ha="right", va="center", color=C.gray, fontsize=10)
    box(ax, 0.2, 2.35, 3.0, 0.9, "/dev/vdb, 3 GB\nempty", C.blue)
    box(ax, 0.2, 1.25, 3.0, 0.9, "/dev/vdc, 1 GB\nvolume group shop", C.blue)
    box(ax, 0.2, 0.15, 3.0, 0.9, "httpd, port 8090\ndoes not start", C.red)
    for i, (text, label) in enumerate(
        [
            ("RPM packages", "http, /rpm"),
            ("Flatpaks", "http, /flatpak"),
            ("home directories", "NFS, /srv/homes"),
            ("the time", "NTP"),
        ]
    ):
        y = 2.65 - 0.83 * i
        box(ax, 6.4, y, 3.0, 0.62, text, C.aqua)
        ax.annotate("", (3.4, y + 0.31), (6.2, y + 0.31), arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.6})
        ax.text(4.8, y + 0.4, label, ha="center", va="bottom", fontsize=10)
    ax.set_xlim(-0.05, 9.65)
    ax.set_ylim(-0.05, 4.15)
    ax.axis("off")
    save(fig, __file__, "rhcsa_lab.svg")


if __name__ == "__main__":
    matrix()
    machines()
