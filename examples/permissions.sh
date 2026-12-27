# packages: acl
# varies: time
# varies: /^drwxrwxrwt \d+ root root \d+/
sudo groupadd -g 2000 bakers
sudo useradd -m -u 1001 -G bakers -s /bin/bash ben
sudo useradd -m -u 1002 -s /bin/bash cleo
sudo usermod -aG bakers ada
sudo install -d -o ada -g ada /srv/bakery
cd /srv/bakery
