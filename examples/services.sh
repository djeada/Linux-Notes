# varies: /\d\d:\d\d:\d\d/
# varies: /PID: \d+|Process: \d+|─\d+ |pid \d+|\[\d+\]/
# varies: /\d+(\.\d+)?m?s( ago)?\b/
# varies: /\d+(\.\d+)?[MK]\b/
# varies: /Invocation: \w+/
# varies: /\b\d{9,10}\b/
sudo mkdir -p /opt/shop /srv/shop
cat <<'PY' | sudo tee /opt/shop/shop.py
"""A web shop: every file in /srv/shop is a page. It has mistakes."""
import http.server
import sys


class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/cake":
            sys.exit("cake is not implemented")
        page = open("/srv/shop" + self.path).read()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(page.encode())


http.server.HTTPServer(("", 8080), Shop).serve_forever()
PY
echo "2 loaves left" | sudo tee /srv/shop/bread
echo "Dear diary, the shop has a hole." > ~/diary.txt
chmod 755 ~
# A database that needs three seconds until it can answer, and tells systemd when it can.
cat <<'PY' | sudo tee /opt/shop/db.py
import os
import socket
import sys
import time

if os.path.exists("/opt/shop/db-is-broken"):
    sys.exit("cannot read my files")
time.sleep(3)
server = socket.create_server(("127.0.0.1", 5432))
if "NOTIFY_SOCKET" in os.environ:
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
        notify.sendto(b"READY=1", os.environ["NOTIFY_SOCKET"])
while True:
    server.accept()[0].close()
PY
