"""Figures for notes/utilities.md. The pictures come from a virtual screen (Xvfb) in a lab machine.

Delete a file in data/ or plots/ to make it again.
"""

import base64
import io
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

EXAMPLES = (HERE.parents[1] / "examples/utilities.sh").read_text(encoding="utf-8")
SETUP = EXAMPLES.partition("# A virus scanner")[0]
PACKAGES = next(line for line in SETUP.splitlines() if line.startswith("# packages: "))[len("# packages: ") :]

PICTURES = (
    SETUP
    + r"""
send() { convert $1 -colors 48 PNG8:- | base64 -w 0 | sed "s/^/$2|/"; echo; }
scrot whole.png; send whole.png whole
scrot -u window.png; send window.png window
scrot -a 0,0,640,360 area.png; send area.png area
curl -sSfO https://deb.debian.org/debian/dists/trixie/main/installer-amd64/current/images/netboot/mini.iso
sudo dd if=mini.iso of=/dev/vdb bs=4M conv=fsync status=none
# The emulated computer has no KVM; it runs for a few seconds, until the menu is there
( sleep 5; echo 'screendump boot.ppm'; sleep 1; echo quit ) | sudo timeout 12 qemu-system-x86_64 -accel tcg -m 256 \
    -display none -monitor stdio -drive file=/dev/vdb,format=raw -snapshot > /dev/null
sudo chown ada boot.ppm; send boot.ppm boot
"""
)


def pictures():
    """The three screenshots beside each other, and the start menu of the stick."""
    if all((HERE / "plots" / f"utilities_{name}.png").exists() for name in ("shots", "boot")):
        return
    from lab import Machine, Shell, image

    with Machine(image("debian", PACKAGES), disks=["256M"]) as machine:
        store(Shell(machine).run(PICTURES, timeout=300))


def store(text):
    seen = {}
    for line in text.splitlines():
        name, _, data = line.partition("|")
        if data and name in ("whole", "window", "area", "boot"):
            seen[name] = base64.b64decode(data)
    (HERE / "plots" / "utilities_boot.png").write_bytes(seen["boot"])
    font = ImageFont.truetype(font_manager.findfont("DejaVu Sans Mono"), 21)
    canvas = Image.new("RGB", (1760, 476), "white")
    draw = ImageDraw.Draw(canvas)
    x = 0
    for name, command in [("whole", "scrot screen.png"), ("window", "scrot -u window.png"), ("area", "scrot -a ...")]:
        picture = Image.open(io.BytesIO(seen[name])).convert("RGB")
        picture = picture.resize((int(picture.width * 0.6), int(picture.height * 0.6)), Image.LANCZOS)
        draw.text((x, 6), command, font=font, fill="#0b0b0b")
        canvas.paste(picture, (x, 44))
        x += picture.width + 40
    canvas.crop((0, 0, x - 40, 476)).quantize(48).save(HERE / "plots" / "utilities_shots.png", optimize=True)


# Ten seconds of a session in a terminal, once as text and once as pictures without loss, then converted
RECORDING = (
    SETUP
    + r"""
pkill -x st; sleep 0.5
cat > session.sh <<'S'
type_out() { printf 'ada@lab:~$ '; for ((i = 0; i < ${#1}; i++)); do printf '%s' "${1:i:1}"; sleep 0.08; done; echo; eval "$1"; sleep 1; }
type_out 'ls -l /etc | head -n 25'
type_out 'df -h'
type_out 'grep -c bash /etc/passwd'
type_out 'ps aux | head -n 20'
S
st -e bash -c 'sleep 1; bash session.sh; sleep 100' &
sleep 1.5
ffmpeg -loglevel error -f x11grab -framerate 10 -video_size 1280x720 -i :1 -t 10 -c:v libx264 -preset ultrafast -qp 0 raw.mkv
asciinema rec -q -c 'bash session.sh' demo.cast > /dev/null 2>&1
script -q -c 'bash session.sh' -T times.txt out.txt > /dev/null
ffmpeg -loglevel error -i raw.mkv -pix_fmt yuv420p -crf 23 film23.mp4
ffmpeg -loglevel error -i raw.mkv -pix_fmt yuv420p -crf 35 film35.mp4
ffmpeg -loglevel error -i raw.mkv film.gif
size() { echo "$1|$(cat ${@:2} | wc -c)"; }
size script out.txt times.txt
size asciinema demo.cast
size "mp4, crf 35" film35.mp4
size "mp4, crf 23" film23.mp4
size "without loss" raw.mkv
size "GIF" film.gif
size "seconds" /dev/null
"""
)


def recording():
    rows = [line.split("|") for line in measure(__file__, "recording", RECORDING, packages=PACKAGES).splitlines()]
    rows = sorted([(name, int(size) / 1000) for name, size in rows if name != "seconds"], key=lambda row: row[1])
    fig, ax = plt.subplots(figsize=(7.6, 2.9))
    for i, (name, size) in enumerate(rows):
        colour = C.orange if name in ("script", "asciinema") else C.blue
        ax.plot([1, size], [-i, -i], color=colour, lw=1.5, alpha=0.4)
        ax.scatter([size], [-i], s=70, color=colour, zorder=3)
        ax.text(size * 1.2, -i, f"{size:.0f} kB" if size >= 10 else f"{size:.1f} kB", va="center")
    ax.set_yticks([-i for i in range(len(rows))], [name for name, _ in rows], color=C.ink)
    ax.set_xscale("log")
    ax.set_xlim(1, rows[-1][1] * 4)
    ax.set_xticks([1, 10, 100, 1000], ["1 kB", "10 kB", "100 kB", "1 MB"])
    ax.minorticks_off()
    ax.tick_params(length=0)
    ax.grid(visible=False, axis="y")
    ax.set_title("Ten seconds of a terminal, orange: as text")
    save(fig, __file__, "utilities_recording.svg")
    return rows


if __name__ == "__main__":
    print(recording())
    pictures()
