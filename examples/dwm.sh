# packages: asciinema debsums dosfstools dwm ffmpeg i3-wm imagemagick libx11-dev libxft-dev libxinerama-dev openbox qemu-system-x86 scrot stterm suckless-tools x11-utils x11-xserver-utils xdotool xterm xvfb
# varies: time
# varies: /\d+ kB/
# A screen that nobody sees (Xvfb), dwm on it, and two helpers in the place of hands and eyes
cd /home/ada
export DISPLAY=:1
Xvfb :1 -screen 0 1280x720x24 > /dev/null 2>&1 &
sleep 2

# press KEYS: press a combination, for example "press alt+shift+Return"
press() {
    xdotool key "$@"
    sleep 0.7
}

# windows: position and size of every visible window, from left to right and from top to bottom
windows() {
    for id in $(xdotool search --onlyvisible --name . | sort -u); do
        case "$(xprop -id "$id" WM_CLASS 2> /dev/null)" in *dwm* | *"not found"* | "") continue ;; esac
        xwininfo -id "$id" | awk '
            /xwininfo: Window id/ {name = $5}
            /Absolute upper-left X/ {x = $NF} /Absolute upper-left Y/ {y = $NF}
            /Width/ {w = $NF} /Height/ {h = $NF}
            END {printf "%4d %4d  %4d x %d\n", x, y, w, h}'
    done | sort -n -k1,1 -k2,2 | awk '$1 < 1280 && $1 >= 0'
}
