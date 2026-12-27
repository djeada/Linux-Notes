# packages: plocate
# disks: 1G
# varies: time
# find prints the entries in the order of the directory. Without dir_index that is the order
# in which they were created, on every disk.
sudo mkfs.ext4 -q -O ^dir_index /dev/vdb
sudo mount /dev/vdb /mnt
sudo rmdir /mnt/lost+found
sudo cp -a ~/.bash* ~/.profile /mnt
sudo chown ada: /mnt
sudo umount /mnt
sudo mount /dev/vdb /home/ada
cd /home/ada
make() { # size date name
    mkdir -p "$(dirname "$3")"
    head -c "$1" /dev/zero > "$3"
    touch -d "$2" "$3"
}
make 84211 "2025-11-03 18:20" docs/2025/Invoice-heating.pdf
make 61873 "2026-04-17 10:02" "docs/2026/invoice 0417.pdf"
make 73020 "2026-11-03 12:45" docs/2026/invoice-1103.pdf
make 18220 "2026-11-28 20:14" docs/2026/taxes.ods
make 0 "2026-11-03 12:44" downloads/invoice-1103.pdf.part
make 131072000 "2026-12-26 21:30" downloads/film.mkv
make 47185920 "2026-02-11 08:00" old/backup.tar
make 912384 "2026-12-28 08:10" projects/shop/build.log
make 3120 "2026-12-27 16:40" projects/shop/app.js
make 910 "2026-12-23 11:05" projects/shop/style.css
for i in $(seq 1 40); do make $((i * 97)) "2026-12-23 11:0$((i % 10))" projects/shop/node_modules/lib$i/index.js; done
