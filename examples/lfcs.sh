# packages: acl busybox-static git nbd-client nbd-server network-manager nftables nginx podman
# second: server
# varies: time uuid
# varies: /(?<![-0-9a-f])[0-9a-f]{12,64}\b/
# The computer as it is handed to the candidate
cd /home/ada
sudo systemctl disable --now nbd-server nginx nftables
sudo rm -f /etc/nginx/sites-enabled/default
printf '#!/bin/sh\necho sourdough\n' | sudo tee /usr/local/bin/askpass-lab
sudo chmod 755 /usr/local/bin/askpass-lab
export SSH_ASKPASS=/usr/local/bin/askpass-lab SSH_ASKPASS_REQUIRE=force
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
echo 'StrictHostKeyChecking accept-new' > ~/.ssh/config
ssh-copy-id server
git config --global user.name Ada
git config --global user.email ada@example.com
export GIT_AUTHOR_DATE=2026-12-05T08:00:00Z GIT_COMMITTER_DATE=2026-12-05T08:00:00Z

# Three certificates and one key
mkdir certs
cd certs
openssl req -x509 -newkey ed25519 -noenc -keyout ca.key -out ca.crt -days 3650 -subj '/CN=Test CA'
for name in a b c; do openssl genpkey -algorithm ed25519 -out $name.key; done
make() {
    openssl req -new -key $1.key -subj "/CN=$2" -addext "subjectAltName=DNS:$2" |
        openssl x509 -req -CA ca.crt -CAkey ca.key -days $3 -copy_extensions copy -out $1.crt
}
make a shop.example 80
make b mail.example 12
make c shop.example 300
mv c.key server.key
rm a.key b.key
cd ..

# A service that does not start
cat <<'END' | sudo tee /usr/local/bin/oven
#!/usr/bin/python3
import time

recipes = bytearray(60_000_000)
print("the oven is hot", flush=True)
time.sleep(100000)
END
cat <<'END' | sudo tee /etc/systemd/system/oven.service
[Unit]
Description=Oven control

[Service]
ExecStart=/usr/local/bin/oven
MemoryMax=20M
MemorySwapMax=0

[Install]
WantedBy=multi-user.target
END
sudo systemctl daemon-reload

# What is needed for a container without a registry
mkdir web
cp /usr/bin/busybox web/
cat > web/Containerfile <<'END'
FROM scratch
COPY busybox /bin/busybox
EXPOSE 80
CMD ["/bin/busybox", "httpd", "-f", "-p", "80", "-h", "/www"]
END
sudo mkdir -p /srv/bread /srv/books
echo "Bread of the day: rye" | sudo tee /srv/bread/index.html
echo "Income: 812" | sudo tee /srv/books/december.txt
sudo chmod -R o= /srv/books
sudo useradd -m -s /bin/bash ben
sudo useradd -m -s /bin/bash cleo
