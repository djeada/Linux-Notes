# packages: autofs exfatprogs genisoimage ntfs-3g
# disks: 2G 8G 1G
# varies: time uuid
# varies: /^(bash|lsof) +\d+/
echo ', ' | sudo sfdisk -q --label gpt /dev/vdb
sudo mkfs.ext4 -q -L backup -U 5ca1ab1e-0000-4000-8000-000000000001 /dev/vdb1
sudo mkfs.vfat -n STICK -i 5A1ADBED /dev/vdc
sudo mkfs.ext4 -q -L films -U 5ca1ab1e-0000-4000-8000-000000000002 /dev/vdd
sudo mkdir /srv/backup /srv/films
sudo chown ada: /srv/backup
cd /home/ada
mkdir work
echo "chapter one" > work/book.txt
