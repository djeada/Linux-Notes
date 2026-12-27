"""Figures for notes/lfcs.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

PACKAGES = "acl busybox-static git nbd-client nbd-server network-manager nftables nginx podman"

# Two copies of a small web server behind nginx, ten requests per second, one copy stopped from second 10 to 20
BALANCE = r"""
cat > shop.py <<'P'
import http.server, sys
class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Length", "4"); self.end_headers(); self.wfile.write(sys.argv[1].encode())
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Shop).serve_forever()
P
start() { setsid -f python3 shop.py $1 > /dev/null 2>&1; }
start 8001; start 8002
sudo rm -f /etc/nginx/sites-enabled/default
cat <<'N' | sudo tee /etc/nginx/conf.d/shop.conf > /dev/null
upstream shop { zone shop 64k; server 127.0.0.1:8001; server 127.0.0.1:8002; }
server { listen 80; location / { proxy_pass http://shop; } }
N
sudo systemctl restart nginx; sleep 1
cat > ask.py <<'P'
import subprocess, time, urllib.request
begin, stopped, started = time.time(), False, False
for i in range(400):
    due = begin + i / 10
    time.sleep(max(0, due - time.time()))
    if i == 100: subprocess.run(["pkill", "-f", "shop.py 8001"])
    if i == 200: subprocess.run("setsid -f python3 shop.py 8001 > /dev/null 2>&1", shell=True)
    t = time.time()
    try: answer = urllib.request.urlopen("http://127.0.0.1/", timeout=5).read().decode()
    except Exception as e: answer = "error"
    print(f"{t - begin:.2f},{answer},{(time.time() - t) * 1000:.1f}")
P
python3 ask.py
"""


def balance():
    rows = [line.split(",") for line in measure(__file__, "balance", BALANCE, packages=PACKAGES).splitlines()]
    fig, ax = plt.subplots(figsize=(8.2, 2.7))
    lanes = {"8001": 1, "8002": 0, "error": -1}
    for lane, colour in [("8001", C.orange), ("8002", C.blue), ("error", C.red)]:
        times = [float(t) for t, answer, _ in rows if answer == lane]
        ax.scatter(times, [lanes[lane]] * len(times), marker="|", s=260, color=colour, lw=1.4)
    for x, text in [(10, "8001 is stopped"), (20, "8001 is started")]:
        ax.axvline(x, color=C.gray, lw=1.2, ls="--")
        ax.text(x + 0.3, 1.62, text, va="center", color=C.gray)
    ax.set_yticks([1, 0, -1], ["8001", "8002", "failed"], color=C.ink)
    ax.set_ylim(-1.5, 1.95)
    ax.set_xlim(0, 40)
    ax.set_xlabel("seconds; each line is a request")
    ax.grid(visible=False)
    ax.tick_params(length=0)
    save(fig, __file__, "lfcs_balance.svg")
    answers = [answer for _, answer, _ in rows]
    back = next(float(t) for t, answer, _ in rows if answer == "8001" and float(t) > 10.2)
    return {name: answers.count(name) for name in lanes}, back, max(float(ms) for *_, ms in rows)


def machines():
    fig, ax = plt.subplots(figsize=(9.0, 4.6))
    for x, width, name, address in [(0, 3.6, "lab", "192.168.50.10"), (6.3, 3.3, "server", "192.168.50.20")]:
        ax.add_patch(plt.Rectangle((x, 0), width, 5.0, fc="#f7f7f7", ec=C.gray, lw=1.6))
        ax.text(x + 0.2, 4.7, name, fontweight="bold", fontsize=12.5, va="center")
        ax.text(x + width - 0.2, 4.7, address, ha="right", va="center", color=C.gray, fontsize=10)

    def box(x, y, width, text, colour, height=0.6):
        ax.add_patch(plt.Rectangle((x, y - height / 2), width, height, fc=colour, ec="none"))
        ax.text(x + width / 2, y, text, ha="center", va="center", color="white", fontsize=10.5, linespacing=1.3)

    def arrow(start, end, text="", dy=0.08):
        ax.annotate("", end, start, arrowprops={"arrowstyle": "-|>", "color": C.gray, "lw": 1.6})
        if text:
            ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + dy, text, ha="center", va="bottom", fontsize=10)

    box(0.2, 4.05, 3.2, "shop, a clone", C.blue)
    box(0.2, 3.2, 3.2, "port 80, load balancer", C.blue)
    box(0.2, 2.35, 3.2, "port 8088, forwarded", C.blue)
    box(0.2, 1.5, 3.2, "/srv/block on /dev/nbd0", C.blue)
    box(0.2, 0.65, 3.2, "route to 10.30.0.0/24", C.blue)
    box(6.5, 4.05, 2.9, "shop.git", C.aqua)
    box(6.5, 3.2, 2.9, "shop, port 8002", C.aqua)
    box(6.5, 2.35, 2.9, "shop, port 8001", C.aqua)
    box(6.5, 1.5, 2.9, "block.img, 200 MB", C.aqua)
    box(6.5, 0.65, 2.9, "10.30.0.5", C.aqua)
    arrow((3.6, 4.05), (6.3, 4.05), "Git over SSH")
    arrow((3.6, 3.2), (6.3, 3.2), "HTTP")
    arrow((3.6, 3.2), (6.3, 2.5))
    arrow((3.6, 2.35), (6.3, 2.35))
    arrow((3.6, 1.5), (6.3, 1.5), "NBD, blocks")
    arrow((3.6, 0.65), (6.3, 0.65), "ping")
    ax.set_xlim(-0.05, 9.7)
    ax.set_ylim(-0.05, 5.05)
    ax.axis("off")
    save(fig, __file__, "lfcs_lab.svg")


if __name__ == "__main__":
    machines()
    print(balance())
