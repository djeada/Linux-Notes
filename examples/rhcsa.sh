# distro: alma
# packages: at autofs bzip2 chrony createrepo_c dosfstools firewalld flatpak httpd lvm2 nfs-utils rpm-build tuned
# disks: 3G 1G
# second: server
# varies: time uuid
# varies: /\b[0-9A-F]{4}-[0-9A-F]{4}\b/
# varies: /(?<=192\.168\.50\.20 ) +8 .*/
# varies: /\d+ \d+ (?=python3)/
# varies: /\b\d+min( \d+s)?|\b\d+s\b/
# The computer as it is handed to the candidate
cd /home/ada
sudo systemctl disable --now httpd autofs chronyd tuned atd
sudo systemctl enable --now firewalld

# A volume group that is in use
sudo vgcreate shop /dev/vdc
sudo lvcreate -y -L 300M -n photos shop
sudo mkfs.xfs -q /dev/shop/photos
sudo mkdir -p /srv/photos
echo '/dev/shop/photos /srv/photos xfs defaults 0 0' | sudo tee -a /etc/fstab
sudo systemctl daemon-reload
sudo mount /srv/photos
sudo cp /usr/lib/os-release /srv/photos/window.jpg

# Files of a colleague who has left
sudo useradd dora
sudo mkdir -p /var/archive/2024 /var/archive/2025
for file in 2024/films.tar:3 2025/cakes.tar:2 2025/notes.txt:0; do
    sudo dd if=/dev/zero "of=/var/archive/${file%:*}" bs=1M "count=${file#*:}" status=none
done
sudo chown -R dora: /var/archive
sudo dd if=/dev/zero of=/var/archive/2024/other.tar bs=1M count=2 status=none

# A web server that is configured and does not start
sudo mkdir -p /srv/shop
echo "Fresh bread from six" | sudo tee /srv/shop/index.html
cat <<'END' | sudo tee /etc/httpd/conf.d/shop.conf
Listen 8090
<VirtualHost *:8090>
    DocumentRoot /srv/shop
</VirtualHost>
<Directory /srv/shop>
    Require all granted
</Directory>
END

# A process that has eaten too much
setsid -f python3 -c 'import time; cake = bytearray(250_000_000); time.sleep(100000)' > /dev/null 2>&1

# The password for "server", typed by a program
printf '#!/bin/sh\necho sourdough\n' | sudo tee /usr/local/bin/askpass-lab
sudo chmod 755 /usr/local/bin/askpass-lab
export SSH_ASKPASS=/usr/local/bin/askpass-lab SSH_ASKPASS_REQUIRE=force
mkdir -p ~/.ssh
echo 'StrictHostKeyChecking accept-new' > ~/.ssh/config
chmod 600 ~/.ssh/config
