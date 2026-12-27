"""Figures for notes/ci_cd.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()
PACKAGES = "nginx shellcheck"

# Four copies of a program that needs one second to start, behind nginx. A client asks every
# 20 ms and writes down which version answered, while the version is changed in four ways.
STRATEGIES = r"""
mkdir -p lab; cd lab
sudo systemctl stop nginx
cat > app.py <<'P'
import http.server, sys, time
time.sleep(1)
class App(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(sys.argv[1].encode())
    def log_message(self, *args): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), App).serve_forever()
P
cat > test.py <<'P'
import os, subprocess, sys, threading, time, urllib.request

OLD, NEW = [8001, 8002, 8003, 8004], [8011, 8012, 8013, 8014]
running = {}

def start(version, port):
    running[port] = subprocess.Popen([sys.executable, "app.py", version, str(port)])

def ready(port):
    while True:
        try:
            return urllib.request.urlopen(f"http://127.0.0.1:{port}", timeout=1).read()
        except OSError:
            time.sleep(0.05)

def stop(port):
    running[port].terminate()
    running.pop(port).wait()

def balance(ports, reload=True):
    servers = "".join(f"server 127.0.0.1:{p} max_fails=0; " for p in ports)
    with open("nginx.conf", "w") as f:
        f.write("events {} http { access_log off; error_log /dev/null; upstream shop { " + servers + "} "
                "server { listen 8080; location / { proxy_pass http://shop; } } }")
    if reload: nginx("-s", "reload")

def nginx(*args):
    subprocess.run(["/usr/sbin/nginx", "-e", "/dev/null", "-g", f"pid {os.getcwd()}/pid;", "-c", f"{os.getcwd()}/nginx.conf", *args], check=True)

def recreate():
    for p in OLD: stop(p)
    for p in OLD: start("v2", p)

def rolling():
    for p in OLD:
        stop(p); start("v2", p); ready(p)

def blue_green():
    for p in NEW: start("v2", p)
    for p in NEW: ready(p)
    balance(NEW)
    time.sleep(0.5)
    for p in OLD: stop(p)

def canary():
    start("v2", NEW[0]); ready(NEW[0]); balance(OLD[:3] + NEW[:1])
    time.sleep(2)
    for p in NEW[1:]: start("v2", p)
    for p in NEW[1:]: ready(p)
    balance(NEW)
    time.sleep(0.5)
    for p in OLD: stop(p)

def ask(name, begin, rows):
    while time.time() < begin + 7:
        t = time.time()
        try:
            answer = urllib.request.urlopen("http://127.0.0.1:8080", timeout=2).read().decode()
        except OSError:
            answer = "failed"
        rows.append(f"{name},{t - begin - 1:.3f},{answer}")
        time.sleep(max(0, 0.02 - (time.time() - t)))

balance(OLD, reload=False)
nginx()
for change in [recreate, rolling, blue_green, canary]:
    for p in OLD: start("v1", p)
    for p in OLD: ready(p)
    balance(OLD)
    time.sleep(0.5)
    rows = []
    client = threading.Thread(target=ask, args=(change.__name__, time.time(), rows))
    client.start()
    time.sleep(1)
    change()
    client.join()
    print("\n".join(rows))
    for p in list(running): stop(p)
nginx("-s", "stop")
P
sudo python3 test.py
"""


def strategies():
    rows = [line.split(",") for line in measure(__file__, "strategies", STRATEGIES, packages=PACKAGES).splitlines()]
    names = {
        "recreate": "stop all,\nstart all",
        "rolling": "rolling:\none by one",
        "blue_green": "blue-green:\nswitch over",
        "canary": "canary:\none, wait, all",
    }
    colours = {"v1": C.blue, "v2": C.orange, "failed": C.red}
    height = {"v1": 0.17, "v2": -0.17, "failed": 0.0}
    fig, ax = plt.subplots(figsize=(8.6, 4.1))
    lost = {}
    for i, name in enumerate(names):
        for answer, colour in colours.items():
            t = [float(r[1]) for r in rows if r[0] == name and r[2] == answer]
            ax.vlines(t, -i + height[answer] - 0.14, -i + height[answer] + 0.14, color=colour, lw=1.1)
        lost[name] = sum(r[0] == name and r[2] == "failed" for r in rows)
        ax.text(6.12, -i, f"{lost[name]} failed", va="center", color=C.red if lost[name] else C.gray)
    for x, (answer, label) in zip(
        [-1, 0.9, 2.8], [("v1", "old version"), ("v2", "new version"), ("failed", "no answer")], strict=True
    ):
        ax.vlines([x, x + 0.05, x + 0.1], 0.62, 0.84, color=colours[answer], lw=1.4)
        ax.text(x + 0.22, 0.73, label, va="center", fontsize=10.5)
    ax.set_yticks([-i for i in range(4)], list(names.values()), color=C.ink)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-1.05, 6.05)
    ax.set_ylim(-3.5, 0.95)
    ax.set_xlabel("seconds since the start of the deployment")
    ax.grid(visible=False)
    ax.axvline(0, color=C.light, lw=1.2, zorder=0)
    ax.spines["left"].set_visible(False)
    save(fig, __file__, "cicd_strategies.svg")
    return lost


def path():
    """The four pushes of the note and how far each of them got."""
    stages = ["fresh copy", "check", "build", "deploy", "answers"]
    pushes = [
        ("the first version", 5, None),
        ("prices.py is not in the commit", 1, "ModuleNotFoundError"),
        ("with prices.py", 5, None),
        ("needs a file that only\nAda's computer has", 4, "no answer: back to the old version"),
    ]
    d = 1.45
    fig, ax = plt.subplots(figsize=(10, 3.1))
    for k, stage in enumerate(stages):
        ax.text(k * d, 0.65, stage, ha="center", fontweight="bold")
    for i, (name, good, error) in enumerate(pushes):
        ax.text(-0.75, -i, name, ha="right", va="center", fontsize=10.5, linespacing=1.3)
        ax.plot([0, (good if error else good - 1) * d], [-i, -i], color=C.light, lw=3, zorder=1)
        ax.scatter([k * d for k in range(good)], [-i] * good, s=230, color=C.blue, zorder=2)
        for k in range(good):
            x = k * d
            ax.plot([x - 0.07, x - 0.015, x + 0.085], [-i - 0.01, -i - 0.09, -i + 0.1], color="white", lw=2, zorder=3)
        if error:
            x = good * d
            ax.scatter([x], [-i], s=230, color=C.red, zorder=2)
            for a, b in [(-1, 1), (1, -1)]:
                ax.plot([x - 0.06, x + 0.06], [-i + 0.08 * a, -i + 0.08 * b], color="white", lw=2, zorder=3)
            ax.text(x + 0.25, -i, error, va="center", fontsize=10, color=C.red)
    ax.set_xlim(-3.7, 9)
    ax.set_ylim(-3.4, 1)
    ax.axis("off")
    save(fig, __file__, "cicd_path.svg")


def flaky():
    n = np.arange(0, 1001)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for p, colour, label, x in [(0.01, C.red, "1 in 100", 175), (0.001, C.orange, "1 in 1000", 560), (0.0001, C.blue, "1 in 10 000", 700)]:  # fmt: skip
        y = 100 * (1 - (1 - p) ** n)
        ax.plot(n, y, color=colour)
        ax.text(x, y[x] - 5 if p > 0.0005 else y[x] + 4, label, color=colour, va="top" if p > 0.0005 else "bottom")
    y = 100 * (1 - 0.999**200)
    ax.scatter([200], [y], color=C.orange, zorder=3)
    ax.annotate(f"200 tests: {y:.0f} %", (200, y), (225, y - 2), va="top", fontsize=10.5)
    ax.set_xlim(0, 1000)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 25, 50, 75, 100], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    ax.set_xlabel("number of tests, each of which fails by chance")
    ax.set_title("Pipelines that fail although nothing is wrong")
    save(fig, __file__, "cicd_flaky.svg")
    return y


if __name__ == "__main__":
    path()
    print(flaky())
    print(strategies())
