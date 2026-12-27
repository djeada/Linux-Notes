# packages: gawk
sudo update-alternatives --set awk /usr/bin/mawk
mkdir ~/bakery && cd ~/bakery
cat > orders.txt <<'F'
date       customer item  number price
2026-12-21 Ben      rye        2  3.80
2026-12-21 Mia      wheat      1  2.90
2026-12-22 Ben      rolls     12  0.45
2026-12-22 Zoe      rye        1  3.80
2026-12-23 Mia      cake       1 24.00
2026-12-24 Ben      cake       2 24.00
2026-12-24 Zoe      rolls     30  0.45
F
cat > shop.conf <<'F'
# settings of the shop
data = /usr/local/shop/data
logs = /usr/local/shop/logs

# begin hours
open  = 6:00
close = 18:00
# end hours
phone = 555-010-1234
F
