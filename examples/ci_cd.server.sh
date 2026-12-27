# The server of the shop: the user deploy, a directory for the versions, and the service.
sudo useradd --create-home --shell /bin/bash deploy
sudo install -d -o deploy -g deploy /srv/shop /srv/shop/releases
echo 'deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart shop' | sudo tee /etc/sudoers.d/deploy
cat <<'UNIT' | sudo tee /etc/systemd/system/shop.service
[Unit]
Description=The shop

[Service]
ExecStart=/usr/bin/python3 /srv/shop/current/shop.py
DynamicUser=yes
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable shop
# The key of the pipeline is made here and fetched by the other machine.
mkdir ~/key
ssh-keygen -q -t ed25519 -N '' -C pipeline -f ~/key/id_ed25519
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo install -m 600 -o deploy -g deploy ~/key/id_ed25519.pub /home/deploy/.ssh/authorized_keys
cat /etc/ssh/ssh_host_ed25519_key.pub > ~/key/host.pub
setsid -f python3 -m http.server -d ~/key 9999 > /dev/null 2>&1
