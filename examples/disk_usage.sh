# packages: ncdu prometheus prometheus-node-exporter quota
# disks: 1G 1G
# varies: time
# varies: /\d+days/
# varies: /^bash +\d+/
# varies: /907M +(0|4.0K) 100%/
# varies: /7\.43\d+e\+08/
sudo mkfs.ext4 -q -L data /dev/vdb
sudo mkdir -p /srv/data /srv/home
sudo mount /dev/vdb /srv/data
sudo rmdir /srv/data/lost+found
sudo chown ada: /srv/data
cd /srv/data
mkdir -p shop/images shop/cache shop/logs backup
for i in 1 2 3 4 5; do head -c 9M /dev/urandom > shop/images/product$i.jpg; done
for i in {1..3000}; do head -c 100 /dev/urandom > shop/cache/session$i; done
yes "GET /index.html 200" | head -c 280M > shop/logs/access.log
head -c 140M /dev/urandom > "backup/old shop.tar"
sync
sudo useradd -m ben
