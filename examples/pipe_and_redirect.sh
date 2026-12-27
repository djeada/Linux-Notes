# tty
# varies: time
# varies: /pipe:\[\d+\]/
# varies: /\/proc\/\d+\/fd/
sudo localedef -i en_US -f UTF-8 en_US.UTF-8
mkdir ~/shop && cd ~/shop
python3 - <<'P'
import random
from datetime import datetime, timedelta

random.seed(7)
visitors = [f"{net}.{n}" for net in ("198.51.100", "192.0.2") for n in range(2, 252)]
random.shuffle(visitors)
weights = [1 / (i + 4) for i in range(len(visitors))]
pages = ["/", "/bread.html", "/cakes.html", "/opening-hours.html", "/logo.png", "/order", "/old-menu.html"]
sizes = [5120, 8204, 9377, 2210, 14336, 1893, 196]
lines = []
start = datetime(2026, 12, 26, 6, 0, 0)
for _ in range(2400):
    when = start + timedelta(seconds=random.randrange(48 * 3600 - 6 * 3600))
    page = random.choices(range(7), [30, 22, 18, 9, 30, 6, 3])[0]
    status, size = 200, sizes[page]
    if page == 6:
        status = 404
    elif page == 5 and random.random() < 0.12:
        status, size = 500, 170
    elif random.random() < 0.15:
        status, size = 304, 0
    lines.append((when, random.choices(visitors, weights)[0], "POST" if page == 5 else "GET", pages[page], status, size))
start = datetime(2026, 12, 27, 3, 12, 0)
for i in range(311):
    lines.append((start + timedelta(seconds=2 * i), "203.0.113.66", "POST", "/wp-login.php", 404, 196))
with open("access.log", "w") as f:
    for when, ip, method, page, status, size in sorted(lines):
        f.write(f'{ip} - - [{when:%d/%b/%Y:%H:%M:%S} +0000] "{method} {page} HTTP/1.1" {status} {size}\n')
P
