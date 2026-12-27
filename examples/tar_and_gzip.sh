# packages: bzip2 zstd
# varies: /\d+ [-0-9]+ [:0-9]+ (hosts|shadow)$/
# varies: /(?<=^4341)\d\d(?= a\.tar\.gz)/
# varies: /(?<=^4132)\d\d(?= a\.tar\.xz)/
# "server" is this machine itself, reached through ssh with a separate home directory
sudo useradd -m -s /bin/bash web
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
sudo install -d -o web -g web -m 700 /home/web/.ssh
sudo install -o web -g web -m 600 ~/.ssh/id_ed25519.pub /home/web/.ssh/authorized_keys
printf 'Host server\n  HostName localhost\n  User web\n  StrictHostKeyChecking no\n  LogLevel ERROR\n' > ~/.ssh/config
sudo mkdir -p /srv/site
echo '<h1>Bread and rolls</h1>' | sudo tee /srv/site/index.html
echo 'open: 6 to 18' | sudo tee /srv/site/hours.txt
export TAR_OPTIONS=--sort=name
mkdir ~/bakery && cd ~/bakery
python3 - <<'P'
import os
import random
from datetime import datetime, timedelta

random.seed(5)
os.makedirs("site/pages")
os.makedirs("site/cache")
with open("site/pages/bread.html", "w") as f:
    f.write("<h1>Bread</h1>\n<p>Rye, wheat and spelt, fresh from 6 am.</p>\n")
with open("site/pages/index.html", "w") as f:
    f.write("<h1>Old Mill Bakery</h1>\n<p>Open from 6 to 18.</p>\n")
with open("site/photo.jpg", "wb") as f:
    f.write(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + random.randbytes(299_989))
with open("site/publish.sh", "w") as f:
    f.write("#!/bin/sh\nrsync -a pages/ web1:/srv/site/\n")
for i in range(3):
    with open(f"site/cache/{i}.tmp", "wb") as f:
        f.write(random.randbytes(20_000))
when = datetime(2026, 12, 24, 6, 0, 0)
with open("site/access.log", "w") as f:
    for _ in range(12_000):
        when += timedelta(seconds=random.randrange(1, 9))
        page = random.choice(["/index.html", "/bread.html", "/photo.jpg"])
        f.write(f'198.51.100.{random.randrange(2, 250)} - - [{when:%d/%b/%Y:%H:%M:%S} +0000] "GET {page} HTTP/1.1" 200\n')
P
ln -s pages/index.html site/start.html
chmod 644 site/*.* site/*/*.* && chmod 755 site/publish.sh site site/pages site/cache
find site -depth -exec touch -h -d '2026-12-24 18:00' {} +
