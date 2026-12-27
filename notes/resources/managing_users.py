"""Figures for notes/managing_users.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

# The lines of one user in the three files, with a password that is only used here
FILES = r"""
sudo groupadd -g 2000 bakers
sudo useradd -m -s /bin/bash -c Ben -G bakers ben
echo 'ben:rye-and-honey' | sudo chpasswd
getent passwd ben; getent group ben bakers
sudo getent shadow ben
"""


def fields(ax, x, y, parts):
    """A line of a file; every part is (text, colour, label below it)."""
    for text, colour, label in parts:
        for i, char in enumerate(text):
            ax.text(x + i + 0.5, y, char, family="monospace", fontsize=14, ha="center", va="center", color=colour)
        if label:
            ax.plot([x + 0.1, x + len(text) - 0.1], [y - 0.3, y - 0.3], color=colour, lw=1.4)
            ax.text(x + len(text) / 2, y - 0.4, label, ha="center", va="top", fontsize=9.5, color=colour)
        x += len(text)


def files():
    passwd, own, extra, shadow = measure(__file__, "files", FILES).splitlines()
    name, x, uid, gid, full, home, shell = passwd.split(":")
    _, method, setting, salt, result = shadow.split(":")[1].split("$")
    days = shadow.split(":", 2)[2]
    colon = (":", "#b0b0b0", None)
    fig, ax = plt.subplots(figsize=(8.8, 4.1))
    for y, title in [(4.0, "/etc/passwd"), (2.1, "/etc/group"), (0.2, "/etc/shadow")]:
        ax.text(0, y + 0.45, title, fontweight="bold", fontsize=11)
    fields(ax, 0, 4.0, [
        (name, C.ink, "name"), colon, (x, C.gray, None), colon, (uid, C.blue, "UID"), colon, (gid, C.aqua, "GID"), colon,
        (full, C.gray, "comment"), colon, (home, C.gray, "home directory"), colon, (shell, C.gray, "shell"),
    ])  # fmt: skip
    group, mark, number, _ = own.split(":")
    fields(
        ax, 5, 2.1, [(group, C.ink, None), colon, (mark, C.gray, None), colon, (number, C.aqua, "main group"), colon]
    )
    group, mark, number, member = extra.split(":")
    fields(ax, 21, 2.1, [
        (group, C.ink, None), colon, (mark, C.gray, None), colon, (number, C.violet, "GID"), colon,
        (member, C.ink, "members"),
    ])  # fmt: skip
    fields(ax, 0, 0.2, [
        (name, C.ink, "name"), colon, (f"${method}", C.orange, "method"), (f"${setting}", C.gray, None),
        (f"${salt[:6]}\N{HORIZONTAL ELLIPSIS}", C.violet, "salt"), (f"${result[:6]}\N{HORIZONTAL ELLIPSIS}", C.orange, "result"),
        colon, (days, C.gray, "days: last change, limits, end"),
    ])  # fmt: skip
    ax.annotate(
        "",
        (13, 2.42),
        (13, 3.22),
        arrowprops={"arrowstyle": "-|>", "color": C.aqua, "lw": 1.8, "shrinkA": 0, "shrinkB": 0},
    )
    ax.set_xlim(-0.3, 46)
    ax.set_ylim(-0.6, 4.8)
    ax.axis("off")
    save(fig, __file__, "users_files.svg")
    return passwd, own, extra, shadow


# How many passwords one processor core can try in a second
HASHES = r"""
cat > try.c <<'P'
#include <crypt.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
int main(void) {
    const char *methods[] = {"$1$", "$6$", "$y$"};
    for (int i = 0; i < 3; i++) {
        char setting[CRYPT_GENSALT_OUTPUT_SIZE], word[32];
        strcpy(setting, crypt_gensalt(methods[i], 0, NULL, 0));
        int n = 0;
        double start = now();
        while (now() - start < 4) { sprintf(word, "password%d", n++); crypt(word, setting); }
        printf("%s,%.1f,%s\n", methods[i], n / (now() - start), setting);
    }
}
P
gcc -O2 -o try try.c -lcrypt && ./try
openssl speed -seconds 3 -bytes 16 sha256 2> /dev/null | awk '/^sha256/ {sub("k", "", $2); printf "sha256,%.1f,\n", $2 * 1000 / 16}'
"""


# What still works after each way to close an account
LOCKS = r"""
ssh-keygen -q -t ed25519 -N '' -f key
yes_no() { if "$@" > /dev/null 2>&1; then echo yes; else echo no; fi; }
password() { echo 'rye-and-honey' | sudo -u cleo su ben -c true; }
key() { ssh -i key -o StrictHostKeyChecking=no -o BatchMode=yes ben@localhost true; }
tunnel() {
    ssh -i key -o StrictHostKeyChecking=no -o BatchMode=yes -N -L 2222:localhost:22 ben@localhost 2> /dev/null &
    sleep 2; timeout 3 bash -c 'read -r line < /dev/tcp/127.0.0.1/2222; [[ $line == SSH* ]]'; local open=$?
    kill $! 2> /dev/null; wait $! 2> /dev/null; return $open
}
sudo useradd -m cleo
while IFS='|' read -r name command; do
    sudo pkill -KILL sleep; sudo pkill -KILL -u ben; sudo userdel -r ben 2> /dev/null; sudo rm -rf /home/ben
    sudo useradd -m -s /bin/bash ben
    echo 'ben:rye-and-honey' | sudo chpasswd
    sudo install -d -o ben -m 700 /home/ben/.ssh; sudo install -o ben -m 600 key.pub /home/ben/.ssh/authorized_keys
    uid=$(id -u ben)
    sudo -u ben sh -c 'sleep 1000 > /dev/null 2>&1 &'
    eval "$command" > /dev/null 2>&1 < /dev/null
    echo "$name|$(yes_no password < /dev/null)|$(yes_no key < /dev/null)|$(yes_no tunnel < /dev/null)|$(yes_no pgrep -u $uid sleep)"
done <<'T'
nothing done yet|true
usermod -L ben|sudo usermod -L ben
usermod -s /usr/sbin/nologin ben|sudo usermod -s /usr/sbin/nologin ben
usermod -e 1 ben|sudo usermod -e 1 ben
userdel -f ben|sudo userdel -f ben
T
"""


def hashes():
    rows = [line.split(",") for line in measure(__file__, "hashes", HASHES).splitlines()]
    speed = {name: float(value) for name, value, *_ in rows}
    bars = [
        ("SHA-256, a plain checksum", "sha256", C.gray), ("md5crypt", "$1$", C.blue),
        ("sha512crypt", "$6$", C.blue), ("yescrypt, used today", "$y$", C.orange),
    ]  # fmt: skip
    fig, ax = plt.subplots(figsize=(7.8, 2.5))
    for i, (label, key, colour) in enumerate(bars):
        ax.barh(-i, speed[key], height=0.6, color=colour)
        text = f"{speed[key] / 1e6:.1f} million" if speed[key] > 1e6 else f"{speed[key]:,.0f}".replace(",", " ")
        ax.text(speed[key] * 1.2, -i, text, va="center", fontsize=10.5)
    ax.set_yticks([-i for i in range(len(bars))], [bar[0] for bar in bars], color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xscale("log")
    ax.set_xlim(1, 2e8)
    ax.set_xticks([1, 1e2, 1e4, 1e6, 1e8], ["1", "100", "10 000", "1 million", "100 million"])
    ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.grid(visible=False, axis="y")
    ax.set_title("Attempts per second on one processor core")
    save(fig, __file__, "users_hashes.svg")
    return speed


def locks():
    rows = [line.split("|") for line in measure(__file__, "locks", LOCKS).splitlines() if "|" in line]
    heads = [
        "log in with\nthe password",
        "log in with\nan SSH key",
        "SSH tunnel\n(ssh -N)",
        "programs that\nrun already",
    ]
    fig, ax = plt.subplots(figsize=(8.2, 3.2))
    for i, (command, *answers) in enumerate(rows):
        ax.text(-0.1, -i, command, ha="right", va="center", family="monospace" if i else None, fontsize=10.5)
        for j, answer in enumerate(answers):
            still = answer == "yes"
            ax.add_patch(
                plt.Rectangle(
                    (j + 0.03, -i - 0.42),
                    0.94,
                    0.84,
                    fc=C.aqua if still else C.red,
                    alpha=0.85 if still else 0.16,
                    ec="none",
                )
            )
            text = "possible" if still and j < 3 else "go on" if still else "closed" if j < 3 else "ended"
            ax.text(j + 0.5, -i, text, ha="center", va="center", color="white" if still else "#a33", fontsize=10.5)
    for j, head in enumerate(heads):
        ax.text(j + 0.5, 0.92, head, ha="center", va="center", color=C.gray, fontsize=9.5)
    ax.set_xlim(-3.0, 4.02)
    ax.set_ylim(-len(rows) + 0.5, 1.35)
    ax.axis("off")
    save(fig, __file__, "users_locks.svg")
    return rows


if __name__ == "__main__":
    print(files())
    print(hashes())
    print(locks())
