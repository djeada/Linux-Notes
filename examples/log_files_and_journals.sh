# packages: jq nginx rsyslog
# second: server
# varies: /\d\d:\d\d:\d\d(\.\d+)?/
# varies: /\[\d+\]|process \d+|_PID=\d+|port \d+|\d+#\d+: \*\d+/
# varies: /\d+kB|\d+ms|[\d.]+M\b/
# varies: /\d+ (kernel|systemd)$/
# varies: /[1-9]\d* (\/var\/log\/shop|total)/
# varies: /\b[0-9a-f]{32}\b/
sudo bash <<'ROOT'
useradd --system shop
mkdir -p /opt/shop
# The shop: a small web server behind nginx. A report needs all orders of the year in memory.
cat > /opt/shop/shop.py <<'PY'
import http.server


class Shop(http.server.BaseHTTPRequestHandler):
    pages = {"/": "Welcome", "/bread": "2 loaves left", "/cake": "Sold out"}

    def do_GET(self):
        if self.path.startswith("/report"):
            print("report: loading all orders into memory", flush=True)
            orders = b"x" * (300 << 20)
            print("report: done,", len(orders), "bytes", flush=True)
        page = self.pages.get(self.path)
        self.send_response(200 if page else 404)
        self.end_headers()
        self.wfile.write((page or "No such page").encode())

    def log_message(self, *_):
        pass


print("shop is open", flush=True)
http.server.HTTPServer(("127.0.0.1", 8000), Shop).serve_forever()
PY
cat > /etc/systemd/system/shop.service <<'UNIT'
[Unit]
Description=Bread shop
[Service]
ExecStart=/usr/bin/python3 /opt/shop/shop.py
User=shop
MemoryMax=100M
Restart=on-failure
RestartSec=8
[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/report.service <<'UNIT'
[Unit]
Description=Report of the year
[Service]
Type=oneshot
ExecStart=/usr/bin/curl -sf -o /var/tmp/report http://localhost/report?year=2026
UNIT
cat > /etc/systemd/system/report.timer <<'UNIT'
[Timer]
OnCalendar=*-*-* 03:00
AccuracySec=1s
UNIT
cat > /etc/nginx/sites-available/default <<'CONF'
server {
    listen 80 default_server;
    location / { proxy_pass http://127.0.0.1:8000; }
}
CONF
# A second program, which keeps its log file open and opens it again after SIGHUP.
cat > /opt/shop/orders.py <<'PY'
import itertools
import signal
import time

log = open("/var/log/shop/orders.log", "a", buffering=1)


def reopen(*_):
    global log
    log = open("/var/log/shop/orders.log", "a", buffering=1)


signal.signal(signal.SIGHUP, reopen)
for number in itertools.count(1001):
    log.write(f"{time.strftime('%F %T')} order {number}\n")
    time.sleep(0.2)
PY
cat > /etc/systemd/system/orders.service <<'UNIT'
[Unit]
Description=Orders of the shop
[Service]
ExecStart=/usr/bin/python3 /opt/shop/orders.py
ExecReload=/bin/kill -HUP $MAINPID
User=shop
LogsDirectory=shop
UNIT
printf 'PasswordAuthentication yes\nPerSourcePenalties no\n' > /etc/ssh/sshd_config.d/00-lab.conf
echo ada:honey | chpasswd
for host in 192.0.2.10 198.51.100.23 203.0.113.{7,8,9,80,99}; do ip addr add $host/32 dev lo; done
timedatectl set-time '2026-12-29 02:40:00'
systemctl daemon-reload
systemctl restart ssh
systemctl enable --now shop
systemctl restart nginx
sleep 1
visit() { curl -s -o /dev/null --interface "203.0.113.$1" "http://203.0.113.80/$2"; }
later() { date -s "+$1 seconds"; }
for i in {1..6}; do
    visit 7; later 37; visit 8 bread; later 51; visit 9; later 8; visit 9 cake; later 44; visit 7 bread; later 23
done
visit 8 favicon.ico
date -s '2026-12-29 02:59:56'
systemctl start report.timer
sleep 6
for page in "" bread bread "" cake; do visit 8 $page; sleep 0.4; done
sleep 9
for i in {1..4}; do visit 7 bread; later 61; visit 8 ; later 33; visit 9 cake; later 29; done
# Somebody tries passwords, and Ada mistypes hers.
date -s '2026-12-29 04:12:00'
printf '#!/bin/sh\necho wrong\n' > /tmp/wrong
printf '#!/bin/sh\nif [ -e /tmp/again ]; then echo honey; else touch /tmp/again; echo hoeny; fi\n' > /tmp/typo
chmod +x /tmp/wrong /tmp/typo
try() {
    SSH_ASKPASS=$1 SSH_ASKPASS_REQUIRE=force ssh -n -b "$2" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
        -o PreferredAuthentications=password "$3"@203.0.113.80 true
}
for name in admin root test oracle; do try /tmp/wrong 198.51.100.23 $name & done
try /tmp/wrong 203.0.113.99 git &
wait $(jobs -p)
date -s '2026-12-29 07:31:10'
try /tmp/typo 192.0.2.10 ada
timedatectl set-time '2026-12-29 08:00:00'
ROOT
