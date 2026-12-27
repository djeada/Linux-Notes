# packages: alsa-utils dmidecode hdparm linux-image-amd64 lshw pciutils rfkill smartmontools usbutils
# disks: 1G
# varies: /^\[ *\d+\.\d+\]/
# varies: /flags 0x\w+ phys_seg \d+/
# varies: /[A-Z][a-z]{2} +\d+ \d\d:\d\d/
# varies: /copied, [\d.]+ s, [\d.]+ [MG]B.s/
# varies: /6\.12\.\d+(-\d)?/
# varies: /(?<=scsi host)\d+|(?<=scsi )\d+(?=:)|(?<=sd )\d+(?=:)|(?<=generic sg)\d+/
# varies: /^2[78]\d\d\d$/
# The next start takes the other kernel, which has the drivers for real computers.
sudo sed -i 's/^GRUB_DEFAULT=.*/GRUB_DEFAULT="1>2"/' /etc/default/grub
sudo update-grub
# A USB stick that exists only in the kernel: dummy_hcd is a USB port without a socket,
# g_mass_storage a device that sits in it and has a file as its memory.
truncate -s 64M stick
echo 'start=2048, type=83' | sudo sfdisk -q stick
loop=$(sudo losetup -fP --show stick)
sudo mkfs.ext4 -q -L holiday "${loop}p1"
sudo losetup -d "$loop"
sudo mv stick /var/lib/stick
cat <<'P' | sudo tee /usr/local/bin/plug
#!/bin/sh
sudo modprobe dummy_hcd
sudo modprobe g_mass_storage file=/var/lib/stick removable=1 idVendor=0x0781 idProduct=0x5591 \
    iManufacturer=SanDisk iProduct="Ultra Flair" iSerialNumber=4C530001
sleep 3
P
cat <<'P' | sudo tee /usr/local/bin/unplug
#!/bin/sh
sudo modprobe -r g_mass_storage
sleep 1
P
sudo chmod +x /usr/local/bin/plug /usr/local/bin/unplug
