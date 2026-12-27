# packages: asciinema debsums dosfstools dwm ffmpeg i3-wm imagemagick libx11-dev libxft-dev libxinerama-dev openbox qemu-system-x86 scrot stterm suckless-tools x11-utils x11-xserver-utils xdotool xterm xvfb
# disks: 256M
# varies: time
# varies: /\d+\+0 records|\d+ bytes \(\d+ MB, \d+ MiB\)/
# varies: /[0-9a-f]{64}/
# varies: /\d+(\.\d+)? s, \d+(\.\d+)? [MG]B\/s/
# A screen in memory with two terminals, for the pictures
cd /home/ada
export DISPLAY=:1
Xvfb :1 -screen 0 1280x720x24 > /dev/null 2>&1 &
sleep 2
dwm > /dev/null 2>&1 &
sleep 1
st -f 'DejaVu Sans Mono:size=13' -e sh -c 'echo "Error: the printer is on fire."; sleep 100000' &
sleep 1
st -f 'DejaVu Sans Mono:size=13' -e sh -c 'df -h -x tmpfs; echo; tail -n 14 /etc/services; sleep 100000' &
sleep 1

# A virus scanner without its service for updates, which would load 200 MB in the background
sudo systemctl mask clamav-freshclam
echo 'debconf debconf/frontend select Noninteractive' | sudo debconf-set-selections
sudo apt-get -qq update
sudo DEBIAN_FRONTEND=noninteractive apt-get -qqy install --no-install-recommends clamav
