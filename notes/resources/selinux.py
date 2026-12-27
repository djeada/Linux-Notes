"""Figures for notes/selinux.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# Asks the kernel of a lab machine, for every file on it, what the policy allows to a service.
REACH = r"""
sudo systemctl start nginx
curl -s localhost > /dev/null
cat > reach.py <<'END'
import collections, os, stat, selinux
services = ["httpd_t", "named_t", "mysqld_t", "chronyd_t", "sshd_session_t"]
label = "system_u:system_r:%s:s0"
kind = selinux.string_to_security_class("file")
bit = {p: selinux.string_to_av_perm(kind, p) for p in ("open", "read", "write", "append")}
known = {}
def allowed(service, target):
    if (service, target) not in known:
        answer = selinux.av_decision()
        failed = selinux.security_compute_av_raw(label % service, target, kind, 0xFFFFFFFF, answer)
        known[service, target] = 0 if failed else answer.allowed
    return known[service, target]
files = secret = 0
read, change = collections.Counter(), collections.Counter()
for top, folders, names in os.walk("/"):
    folders[:] = [f for f in folders if top + "/" + f == "//boot" or not os.path.ismount(os.path.join(top, f))]
    for name in names:
        path = os.path.join(top, name)
        try:
            mode = os.lstat(path).st_mode
            target = selinux.lgetfilecon_raw(path)[1]
        except OSError:
            continue
        if not stat.S_ISREG(mode):
            continue
        files += 1
        private = not mode & stat.S_IROTH
        secret += private
        for service in services:
            rights = allowed(service, target)
            if rights & bit["open"]:
                read[service] += private and bool(rights & bit["read"])
                change[service] += bool(rights & (bit["write"] | bit["append"]))
print("all", secret, files, sep=",")
for service in services:
    print(service, read[service], change[service], sep=",")
END
sudo python3 reach.py
"""


def reach():
    text = measure(__file__, "reach", REACH, distro="alma", packages="nginx setools-console setroubleshoot-server")
    rows = [(name, int(a), int(b)) for name, a, b in (line.split(",") for line in text.splitlines())]
    meaning = {
        "httpd_t": "nginx",
        "named_t": "DNS server",
        "mysqld_t": "MySQL",
        "chronyd_t": "clock",
        "sshd_session_t": "ssh",
    }
    names = ["root without SELinux"] + [f"root in {name} ({meaning[name]})" for name, _, _ in rows[1:]]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.3), sharey=True)
    titles = ["Private files it can read", "Files it can change"]
    for column, (ax, title) in enumerate(zip(axes, titles, strict=True), 1):
        for i, row in enumerate(rows):
            ax.barh(-i, row[column], height=0.6, color=C.orange if i else C.blue)
            ax.text(
                row[column] + rows[0][column] * 0.015,
                -i,
                f"{row[column]:,}".replace(",", " "),
                va="center",
                fontsize=10,
            )
        ax.set_title(title, fontsize=11.5)
        ax.set_xlim(0, rows[0][column] * 1.17)
        ax.set_xticks([])
        ax.grid(visible=False)
        ax.spines[["bottom", "left"]].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_yticks([-i for i in range(len(rows))], names, color=C.ink)
    fig.tight_layout(w_pad=2)
    save(fig, __file__, "selinux_reach.svg")


def box(ax, x, y, width, height, text, colour, filled=True, size=10, family=None):
    ax.add_patch(plt.Rectangle((x, y), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2))
    ax.text(
        x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.5,
    )  # fmt: skip


def arrow(ax, start, end, colour=C.gray, style="-"):
    ax.annotate(
        "", end, start, zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.9, "ls": style, "shrinkA": 0, "shrinkB": 0},
    )  # fmt: skip


def decision():
    fig, ax = plt.subplots(figsize=(9.2, 3.5))
    box(ax, 0, 1.25, 1.75, 1.1, "nginx wants\nto read\nindex.html", C.gray, filled=False)
    box(ax, 2.65, 1.1, 2.55, 1.4, "Permissions\nuser nginx,\nfile root rw-r--r--", C.blue)
    box(ax, 6.1, 1.1, 2.75, 1.4, "SELinux policy\nhttpd_t reads\nuser_home_t?", C.orange)
    box(ax, 9.75, 1.45, 1.05, 0.7, "open", C.green)
    arrow(ax, (1.75, 1.8), (2.65, 1.8))
    arrow(ax, (5.2, 1.8), (6.1, 1.8))
    arrow(ax, (8.85, 1.8), (9.75, 1.8), C.light)
    arrow(ax, (3.92, 1.1), (3.92, 0.35), C.light)
    arrow(ax, (7.47, 1.1), (7.47, 0.35), C.red)
    ax.text(5.65, 1.95, "yes", ha="center", fontsize=10)
    ax.text(9.3, 1.95, "yes", ha="center", fontsize=10, color="#a0a0a0")
    ax.text(4.05, 0.68, "no", va="center", fontsize=10, color="#a0a0a0")
    ax.text(7.6, 0.68, "no", va="center", fontsize=10, color=C.red)
    ax.text(3.92, 0.17, "Permission denied", ha="center", va="center", fontsize=10, color="#a0a0a0")
    ax.text(
        7.47, 0.17, "Permission denied, and a line in audit.log", ha="center", va="center", fontsize=10, color=C.red
    )
    ax.text(3.92, 2.68, "Who are you?", ha="center", fontweight="bold", fontsize=11)
    ax.text(7.47, 2.68, "What are you?", ha="center", fontweight="bold", fontsize=11)
    ax.set_xlim(-0.05, 10.9)
    ax.set_ylim(0, 3)
    ax.axis("off")
    save(fig, __file__, "selinux_decision.svg")


def labels():
    fig, ax = plt.subplots(figsize=(10.4, 3.9))
    for x, title in [(0, "Rules for paths"), (7.0, "Label on the file"), (11.3, "Kernel")]:
        ax.text(x, 3.3, title, fontweight="bold", fontsize=11.5)
    rules = [
        ("/var/www(/.*)?", "httpd_sys_content_t"),
        ("/srv/.*", "var_t"),
        ("/srv/shop(/.*)?", "httpd_sys_content_t"),
    ]
    for y, (path, kind) in zip([2.45, 1.8, 1.15], rules, strict=True):
        colour = C.orange if "shop" in path else C.gray
        box(ax, 0, y, 2.15, 0.55, path, colour, filled=False, size=9.3, family="monospace")
        box(ax, 2.15, y, 2.65, 0.55, kind, colour, filled=False, size=9.3, family="monospace")
    box(ax, 7.0, 1.0, 2.75, 0.85, "/srv/shop/index.html\nhttpd_sys_content_t", C.blue, size=9.3, family="monospace")
    box(ax, 11.3, 1.0, 1.55, 0.85, "httpd_t\nmay read it", C.violet, size=10)
    arrow(ax, (4.8, 1.43), (7.0, 1.43), C.orange)
    ax.text(5.87, 1.53, "restorecon", ha="center", fontsize=10, family="monospace")
    ax.text(5.87, 1.17, "copies the rule", ha="center", fontsize=9, color=C.gray)
    arrow(ax, (11.3, 1.43), (9.75, 1.43), C.violet)
    ax.text(10.55, 1.53, "looks here", ha="center", fontsize=9.5)
    arrow(ax, (2.4, 0.42), (2.4, 1.15), C.orange)
    ax.text(2.4, 0.2, "semanage fcontext -a", ha="center", fontsize=10, family="monospace")
    ax.text(2.4, -0.08, "changes the list and no file", ha="center", fontsize=9, color=C.gray)
    arrow(ax, (8.37, 0.42), (8.37, 1.0), C.blue)
    ax.text(8.37, 0.2, "chcon", ha="center", fontsize=10, family="monospace")
    ax.text(8.37, -0.08, "changes the file and no rule", ha="center", fontsize=9, color=C.gray)
    arrow(ax, (8.37, 2.45), (8.37, 1.85), C.blue)
    born = "a new file takes the type of its directory,\nmv leaves the label as it is"
    ax.text(8.37, 2.56, born, ha="center", fontsize=9, color=C.gray)
    ax.set_xlim(-0.05, 12.95)
    ax.set_ylim(-0.2, 3.6)
    ax.axis("off")
    save(fig, __file__, "selinux_labels.svg")


if __name__ == "__main__":
    decision()
    labels()
    reach()
