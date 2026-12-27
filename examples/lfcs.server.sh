# The other side: a Git repository, two copies of a small web shop, a block device, and a network behind this machine.
echo 'ada:sourdough' | sudo chpasswd
echo 'PasswordAuthentication yes' | sudo tee /etc/ssh/sshd_config.d/10-lab.conf
sudo systemctl reload ssh
sudo systemctl disable --now nginx nftables

sudo mkdir -p /srv/git
sudo chown ada: /srv/git
git config --global user.name Ben
git config --global user.email ben@example.com
git config --global init.defaultBranch main
commit() { GIT_AUTHOR_DATE="2026-12-$1T08:00:00Z" GIT_COMMITTER_DATE="2026-12-$1T08:00:00Z" git commit -q "${@:2}"; }
git init -q --bare /srv/git/shop.git
git clone -q /srv/git/shop.git ~/shop
cd ~/shop
printf 'rye 3.20\nspelt 3.90\noat 3.50\n' > prices.txt
git add prices.txt
commit 01 -m "Prices of the autumn"
git branch winter
printf 'rye 3.30\nspelt 3.90\noat 3.50\n' > prices.txt
commit 04 -am "Rye is more expensive"
git checkout -q winter
printf 'rye 3.20\nspelt 3.90\noat 3.50\nstollen 9.80\n' > prices.txt
commit 02 -am "Stollen for the winter"
printf 'rye 3.40\nspelt 3.90\noat 3.50\nstollen 9.80\n' > prices.txt
commit 03 -am "Rye bread with nuts"
git checkout -q main
git push -q --all
cd ~

cat <<'END' | sudo tee /usr/local/bin/shop.py
import http.server
import sys


class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        text = f"shop {sys.argv[1]}, visitor {self.headers.get('X-Forwarded-For', self.client_address[0])}\n".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("", int(sys.argv[1])), Shop).serve_forever()
END
cat <<'END' | sudo tee /etc/systemd/system/shop@.service
[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/shop.py %i
DynamicUser=yes

[Install]
WantedBy=multi-user.target
END
sudo systemctl daemon-reload
sudo systemctl enable --now shop@8001 shop@8002

sudo truncate -s 200M /srv/block.img
sudo mkfs.ext4 -q -L BLOCK /srv/block.img
sudo chown nbd: /srv/block.img
printf '[generic]\n[block]\nexportname = /srv/block.img\n' | sudo tee /etc/nbd-server/config
sudo systemctl enable --now nbd-server
sudo systemctl restart nbd-server

sudo nmcli con add type dummy ifname cellar con-name cellar ip4 10.30.0.5/24
