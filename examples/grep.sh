# packages: ed
# varies: /^ada +\d+ .*/
mkdir ~/bakery && cd ~/bakery
python3 - <<'P'
import random
from datetime import datetime, timedelta

random.seed(11)
now = datetime(2026, 12, 27, 6, 0, 0)
cards = ["10.0.0.1", "10.0.0.12", "10.0.0.17"]
lines = []


def log(level, text, seconds=0):
    lines.append(f"{now + timedelta(seconds=seconds):%Y-%m-%d %H:%M:%S} {level:5} {text}")


order = 1000
while order < 1520:
    now += timedelta(seconds=random.randrange(10, 95))
    kind = random.random()
    if kind < 0.72 or order in (1078, 1079):
        order += 1
        euros = f"{random.randrange(3, 48)}.{random.choice(['00', '20', '50', '80'])}"
        log("INFO", f"order {order} received, {random.randrange(1, 9)} items, {euros} EUR")
        server = random.choice(cards)
        if order == 1079 or random.random() < 0.02:
            server = "10.0.0.12" if order == 1079 else server
            log("WARN", f"payment for order {order}: no answer from {server}, trying again", 5)
            log("ERROR", f"payment for order {order} failed: timeout after 30 s, server {server}", 35)
            log("INFO", f"order {order} put on hold, no confirmation sent", 35)
            now += timedelta(seconds=36)
        elif random.random() < 0.015:
            log("ERROR", f"payment for order {order} failed: card refused, server {server}", 2)
        else:
            log("INFO", f"payment for order {order} accepted, server {server}", 2)
    elif kind < 0.92:
        log("INFO", f"oven {random.randrange(1, 4)}: {random.randrange(205, 242)} C")
    elif kind < 0.95:
        log("WARN", f"oven {random.randrange(1, 4)}: Error reading the sensor, error code {random.choice([7, 7, 12])}")
    else:
        log("DEBUG", f"cache: {random.randrange(100, 1100)} entries, {random.randrange(0, 9)} errors")
with open("shop.log", "w") as f:
    f.write("\n".join(lines) + "\n")
P
mkdir -p shop/config shop/logs
cp shop.log shop/logs/2026-12-27.log
cat > shop/config/payment.conf <<'F'
# who takes the money
server = 10.0.0.1
server = 10.0.0.12

# seconds
timeout = 30
F
cat > shop/config/oven.conf <<'F'
sensor = /dev/ttyUSB0
timeout = 5
F
cat > shop/config/mail.conf <<'F'
#timeout = 10
from = bread@example.org
F
cat > shop/orders.py <<'F'
def pay(order, timeout=30):
    # TODO: tell the customer when the payment fails
    server = "10.0.0.12"
F
