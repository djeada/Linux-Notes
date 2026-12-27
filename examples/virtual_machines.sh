# packages: busybox-static cpio libvirt-clients libvirt-daemon-system qemu-system-x86 qemu-utils virtinst
# memory: 2048
# varies: /\d+\.\d+ ?s\b/
# varies: /^ *\d+ ada .*/
# varies: /\b52:54:00(:[0-9a-f]{2}){3}\b/
# varies: /192\.168\.122\.\d+/
# varies: /\d\d:\d\d:\d\d/
# varies: /^(vda|vnet)\d*/
# varies: /^(\d+ ){4}\d+$/
# The guest: the kernel of this machine and an initramfs with BusyBox and a tiny web server.
export PATH=$PATH:/usr/sbin
mkdir -p ~/vm
cd ~/vm
root=$(mktemp -d)
mkdir -p $root/{bin,dev,lib,mnt,proc,sys,www,var/log,var/run} $root/etc/acpi/PWRF $root/
cp /usr/bin/busybox $root/bin/
for name in virtio_blk virtio_net virtio_balloon button evdev; do
    modprobe --show-depends $name
done | awk '$1 == "insmod" && !seen[$2]++ {print $2}' | while read -r module; do
    xz -dc $module > $root/lib/$(basename $module .xz)
    basename $module .xz >> $root/modules
done
cat > $root/init <<'INIT'
#!/bin/busybox sh
# Kernel parameters: address=1.2.3.4/24 instead of DHCP, run="COMMAND" to run it and switch off
/bin/busybox --install -s /bin
export PATH=/bin
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
for module in $(cat /modules); do insmod /lib/$module; done
acpid  # listens to the power button
ip link set lo up
ip link set eth0 up
address=$(sed -n 's/.*address=\([^ ]*\).*/\1/p' /proc/cmdline)
if [ -n "$address" ]; then ip addr add $address dev eth0; else udhcpc -q -n -t 9 -T 1 -i eth0 -s /etc/udhcpc.sh; fi
mount -t ext4 -o discard /dev/vda /mnt || mount -t tmpfs none /mnt
echo "$(($(cat /mnt/starts 2> /dev/null) + 1))" > /mnt/starts
sync
echo "Fresh bread. This is start number $(cat /mnt/starts)." > /www/index.html
run=$(sed -n 's/.*run="\([^"]*\)".*/\1/p' /proc/cmdline)
[ -n "$run" ] && { eval "$run"; umount /mnt; poweroff -f; }
exec httpd -f -p 80 -h /www
INIT
cat > $root/etc/udhcpc.sh <<'DHCP'
#!/bin/sh
[ "$1" = bound ] || exit 0
ip addr add $ip/$mask dev $interface
ip route add default via $router
DHCP
printf '#!/bin/sh\nsync\numount /mnt\npoweroff -f\n' > $root/etc/acpi/PWRF/00000080
printf 'i=0\nwhile [ $i -lt 300000 ]; do i=$((i + 1)); done\n' > count.sh
cp count.sh $root/
chmod +x $root/init $root/etc/udhcpc.sh $root/etc/acpi/PWRF/00000080
(cd $root && find . | cpio --quiet -o -H newc) | gzip > guest.img
cp /boot/vmlinuz-$(uname -r) kernel
truncate -s 1G raw.img
mkfs.ext4 -q raw.img
qemu-img convert -O qcow2 raw.img disk.qcow2
rm raw.img
