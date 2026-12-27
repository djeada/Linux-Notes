"""Figures for notes/encryption.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()

FLIPS = r"""
cat > flips.py <<'END'
import collections, hashlib, random
random.seed(1)
count = collections.Counter()
for _ in range(10000):
    text = random.randbytes(100)
    bit = random.randrange(800)
    other = (int.from_bytes(text) ^ 1 << bit).to_bytes(100)
    a, b = (int.from_bytes(hashlib.sha256(t).digest()) for t in (text, other))
    count[(a ^ b).bit_count()] += 1
for changed, times in sorted(count.items()):
    print(changed, times, sep=",")
END
python3 flips.py
"""

SPEED = r"""
for cipher in aes-256-gcm chacha20-poly1305; do
    openssl speed -mr -seconds 2 -bytes 16384 -evp $cipher 2> /dev/null | grep '^+F'
done
openssl speed -mr -seconds 2 rsa3072 2> /dev/null | grep '^+F'
"""


def box(ax, x, y, width, height, text, colour, filled=True, size=10, family=None):
    ax.add_patch(
        plt.Rectangle((x, y - height / 2), width, height, fc=colour if filled else "white", ec=colour, lw=1.6, zorder=2)
    )
    ax.text(
        x + width / 2, y, text, ha="center", va="center", fontsize=size, zorder=3, family=family,
        color="white" if filled else C.ink, linespacing=1.4,
    )  # fmt: skip


def arrow(ax, start, end, colour=C.gray):
    ax.annotate(
        "", end, start, zorder=1,
        arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.9, "shrinkA": 0, "shrinkB": 0},
    )  # fmt: skip


def hybrid():
    fig, ax = plt.subplots(figsize=(9.8, 3.7))
    ax.add_patch(plt.Rectangle((4.3, -0.05), 2.5, 3.0, fc="#f1f1f1", ec="none", zorder=0))
    for x, title in [(2.0, "Ada"), (5.55, "pay.txt.gpg"), (9.1, "Ben")]:
        ax.text(x, 3.2, title, ha="center", fontweight="bold", fontsize=11.5)
    box(ax, 0, 2.3, 1.5, 0.75, "pay.txt", C.gray, filled=False)
    box(ax, 0, 0.7, 1.5, 0.75, "session key\n(random)", C.orange)
    box(ax, 4.55, 2.3, 2.0, 0.75, "encrypted file", C.gray)
    box(ax, 4.55, 0.7, 2.0, 0.75, "encrypted\nsession key", C.blue)
    box(ax, 9.6, 2.3, 1.5, 0.75, "pay.txt", C.gray, filled=False)
    box(ax, 9.6, 0.7, 1.5, 0.75, "session key", C.orange)
    for start, end in [(1.5, 4.55), (6.55, 9.6)]:
        arrow(ax, (start, 2.3), (end, 2.3))
        arrow(ax, (start, 0.7), (end, 0.7))
    for x, y, text, colour in [
        (3.0, 2.44, "AES, with the session key", C.orange),
        (3.0, 0.84, "with Ben's public key", C.blue),
        (8.1, 2.44, "with the session key", C.orange),
        (8.1, 0.84, "with Ben's private key", C.blue),
    ]:
        ax.text(x, y, text, ha="center", fontsize=9.6, color=colour)
    ax.set_xlim(-0.05, 11.15)
    ax.set_ylim(-0.1, 3.5)
    ax.axis("off")
    save(fig, __file__, "encryption_hybrid.svg")


def luks():
    fig, ax = plt.subplots(figsize=(9.8, 3.6))
    ax.add_patch(plt.Rectangle((3.2, 0), 7.9, 2.75, fc="white", ec=C.ink, lw=1.4, zorder=0))
    ax.text(3.2, 2.92, "/dev/vdb", fontweight="bold", fontsize=11.5, family="monospace")
    ax.add_patch(plt.Rectangle((3.2, 0), 3.3, 2.75, fc="#f1f1f1", ec="none", zorder=0.5))
    ax.text(4.85, 2.4, "header, 16 MB", ha="center", fontsize=10, color=C.gray)
    ax.text(8.8, 2.4, "data", ha="center", fontsize=10, color=C.gray)
    for y, slot, words in [(1.75, "keyslot 0", "sourdough"), (0.95, "keyslot 1", "emergency rye 7")]:
        box(ax, 0, y, 1.95, 0.55, words, C.gray, filled=False, size=10)
        box(ax, 3.45, y, 1.25, 0.55, slot, C.blue)
        arrow(ax, (1.95, y), (3.45, y))
        ax.text(2.6, y + 0.1, "argon2id", ha="center", fontsize=9, color=C.gray)
        arrow(ax, (4.7, y), (5.25, 1.35 + (y - 1.35) * 0.45), C.blue)
    box(ax, 5.25, 1.35, 1.05, 0.85, "volume\nkey", C.orange)
    box(ax, 7.1, 1.35, 3.6, 1.45, "every block of the filesystem,\nencrypted with the volume key", C.violet)
    arrow(ax, (6.3, 1.35), (7.1, 1.35), C.orange)
    ax.set_xlim(-0.05, 11.2)
    ax.set_ylim(-0.1, 3.2)
    ax.axis("off")
    save(fig, __file__, "encryption_luks.svg")


def avalanche():
    rows = [line.split(",") for line in measure(__file__, "flips", FLIPS).splitlines()]
    changed, times = (np.array(column, dtype=float) for column in zip(*rows, strict=True))
    fig, ax = plt.subplots(figsize=(8.6, 3.7))
    ax.bar(changed, times, width=0.8, color=C.blue, label="measured")
    x = np.linspace(96, 160, 300)
    ax.plot(
        x,
        times.sum() * np.exp(-((x - 128) ** 2) / 128) / np.sqrt(128 * np.pi),
        color=C.orange,
        label="256 thrown coins",
    )
    ax.set_xlabel("Bits of the SHA-256 hash that changed after one bit of the text was flipped")
    ax.set_ylabel("Times in 10 000 attempts")
    ax.set_xticks(range(96, 161, 8))
    ax.set_xlim(96, 160)
    ax.legend(frameon=False)
    save(fig, __file__, "encryption_avalanche.svg")


def speed():
    """The lines of openssl: bytes per second for the ciphers, and operations per second for RSA."""
    rows = [line.split(":") for line in measure(__file__, "speed", SPEED).splitlines()]
    aes, chacha = (float(row[3]) for row in rows if row[0] == "+F")
    encrypt, decrypt = next(map(float, row[5:7]) for row in rows if row[0] == "+F2")
    block = 3072 // 8  # the most that one RSA operation can carry
    names = ["AES-256-GCM", "ChaCha20-Poly1305", "RSA-3072, encrypt", "RSA-3072, decrypt"]
    values = [aes, chacha, encrypt * block, decrypt * block]
    texts = [f"{aes / 1e9:.1f} GB", f"{chacha / 1e9:.1f} GB", f"{values[2] / 1e6:.0f} MB", f"{values[3] / 1e6:.1f} MB"]
    fig, ax = plt.subplots(figsize=(8.6, 2.9))
    ax.barh(names[::-1], values[::-1], color=[C.orange, C.orange, C.blue, C.blue], height=0.62)
    for i, (value, text) in enumerate(zip(values[::-1], texts[::-1], strict=True)):
        ax.text(value * 1.15, i, text, va="center")
    ax.set_xscale("log")
    ax.set_xlim(1e4, 7e10)
    ax.set_xticks([1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10], ["10 kB", "100 kB", "1 MB", "10 MB", "100 MB", "1 GB", "10 GB"])
    ax.minorticks_off()
    ax.grid(visible=False, axis="y")
    ax.set_xlabel("Per second on one core. Every step to the right is ten times as much.")
    save(fig, __file__, "encryption_speed.svg")


if __name__ == "__main__":
    hybrid()
    luks()
    avalanche()
    speed()
