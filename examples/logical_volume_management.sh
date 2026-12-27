# packages: lvm2 thin-provisioning-tools xfsprogs
# disks: 1G 1G 1G 1G 1G
# varies: time uuid
# varies: /[A-Za-z0-9]{6}(-[A-Za-z0-9]{4}){5}-[A-Za-z0-9]{6}/
sudo mkdir -p /srv/photos /srv/safe
cd /home/ada
