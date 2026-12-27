# disks: 256M
# varies: time
# varies: /^bash +\d+/
# varies: /246M +\d+K/
# varies: /"\.\/Cu\w+"|"Cu\w+"/
sudo mkfs.ext4 -q -N 2048 -L small /dev/vdb
sudo mkdir /srv/small
sudo mount /dev/vdb /srv/small
sudo chown ada: /srv/small
rmdir /srv/small/lost+found 2>/dev/null || sudo rmdir /srv/small/lost+found
cd /srv/small
