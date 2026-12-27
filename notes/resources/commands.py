"""Figures for notes/commands.md."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from linuxviz import C, measure, save, use_style

use_style()


def text_line(ax, text, y=0.0, size=15, colours=None):
    """Monospaced text with one character per unit, starting at x = 0."""
    for i, char in enumerate(text):
        colour = colours[i] if colours else C.ink
        ax.text(i + 0.5, y, char, family="monospace", fontsize=size, ha="center", va="center", color=colour)


def bracket(ax, start, end, y, colour, height=0.14):
    ax.plot([start, start, end, end], [y, y - height, y - height, y], color=colour, lw=1.8, solid_joinstyle="miter")


def anatomy():
    line = "ls -l --human-readable garden"
    parts = [
        ("ls", "the program", C.blue),
        ("-l", "", C.orange),
        ("--human-readable", "two options, one in the short\nand one in the long form", C.orange),
        ("garden", "an argument", C.aqua),
    ]
    prompt = "ada@lab:~$ "
    fig, ax = plt.subplots(figsize=(8.6, 1.75))
    text_line(ax, prompt, colours=[C.gray] * len(prompt))
    bracket(ax, 0.1, len(prompt) - 1.1, -0.3, C.gray)
    ax.text(
        (len(prompt) - 1) / 2, -0.62, "the prompt,\nnot typed", ha="center", va="top", color=C.gray, linespacing=1.3
    )
    at = 0
    for word, label, colour in parts:
        at = line.index(word, at)
        x = len(prompt) + at
        for i, char in enumerate(word):
            ax.text(x + i + 0.5, 0, char, family="monospace", fontsize=15, ha="center", va="center", color=colour)
        bracket(ax, x + 0.1, x + len(word) - 0.1, -0.3, colour)
        shift = -1.4 if word.startswith("--") else 0  # below both options
        ax.text(x + len(word) / 2 + shift, -0.62, label, ha="center", va="top", color=colour, linespacing=1.3)
        at += len(word)
    ax.set_xlim(-0.3, len(prompt) + len(line) + 0.3)
    ax.set_ylim(-1.5, 0.45)
    ax.axis("off")
    save(fig, __file__, "commands_anatomy.svg")


COUNT = r"""
for word in systemctl journalctl mkdir whoami; do
    for ((i = 0; i <= ${#word}; i++)); do
        echo "$word,$i,$(compgen -c "${word:0:i}" | sort -u | wc -l)"
    done
done
"""


def completion():
    rows = [line.split(",") for line in measure(__file__, "completion", COUNT).splitlines()]
    words = list(dict.fromkeys(row[0] for row in rows))
    fig, ax = plt.subplots(figsize=(7.6, 0.62 * len(words) + 1.25))
    for row, word in enumerate(words):
        counts = [int(n) for w, _, n in rows if w == word]
        needed = counts.index(1)
        for i, char in enumerate(word):
            colour = C.orange if i < needed else C.light
            ax.add_patch(
                plt.Rectangle(
                    (i + 0.06, -row - 0.36), 0.88, 0.72, fc=colour, ec="none", alpha=0.18 if i < needed else 0.35
                )
            )
            ax.text(
                i + 0.5, -row + 0.12, char, family="monospace", fontsize=14, ha="center", va="center",
                color=C.ink if i < needed else C.gray,
            )  # fmt: skip
            ax.text(
                i + 0.5, -row - 0.23, str(counts[i + 1]) if i < needed else "", fontsize=9, ha="center", va="center",
                color=C.orange, fontweight="bold",
            )  # fmt: skip
    ax.text(0, 0.95, f"{rows[0][2]} commands before the first letter", fontweight="bold", va="center")
    ax.text(0, 0.6, "the number below a letter: commands that still fit", color=C.gray, fontsize=10, va="center")
    ax.set_xlim(-0.05, 10.6)
    ax.set_ylim(-len(words) + 0.55, 1.15)
    ax.axis("off")
    save(fig, __file__, "commands_completion.svg")
    return rows


# Types a line in a real terminal, goes to one position and presses one key
KEYS = r"""
echo "PS1=''; bind 'set enable-bracketed-paste off'" > rc
tmux new-session -d -s t -x 80 -y 5 "bash --rcfile rc -i"
sleep 1
line='tar -czf garden-2026.tar.gz garden'
for key in none C-a C-e M-b M-f C-u C-w C-k; do
    tmux send-keys -t t C-e C-u; tmux send-keys -t t -l "$line"; tmux send-keys -t t C-a; tmux send-keys -t t -N 20 Right
    [ $key = none ] || tmux send-keys -t t $key
    sleep 0.5
    echo "$key|$(tmux display -p -t t '#{cursor_x}')|$(tmux capture-pane -p -t t | grep . | tail -1)"
done
"""


def keys():
    rows = [line.split("|") for line in measure(__file__, "keys", KEYS, packages="tmux").splitlines()]
    seen = {key: (int(x), text) for key, x, text in rows}
    cursor, line = seen["none"]
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    ax.add_patch(plt.Rectangle((-0.35, -0.42), len(line) + 0.7, 0.84, fc="#f6f6f6", ec="none"))
    text_line(ax, line, size=16)
    ax.plot([cursor, cursor], [-0.36, 0.36], color=C.ink, lw=2.6)
    for key, label, y in [
        ("M-b", "Alt+B", 0.6),
        ("M-f", "Alt+F", 0.6),
        ("C-a", "Ctrl+A", 1.35),
        ("C-e", "Ctrl+E", 1.35),
    ]:
        x = seen[key][0]
        ax.annotate(
            "",
            (x, y),
            (cursor, y),
            arrowprops={"arrowstyle": "-|>", "color": C.blue, "lw": 1.8, "shrinkA": 0, "shrinkB": 0},
        )
        ax.text((x + cursor) / 2, y + 0.1, label, ha="center", va="bottom", color=C.blue, fontweight="bold")
    ax.plot([cursor, cursor], [0.36, 1.35], color=C.light, lw=1.2, zorder=0)
    for level, (key, label) in enumerate([("C-w", "Ctrl+W"), ("C-u", "Ctrl+U")]):
        gone = len(line) - len(seen[key][1])
        assert line[: cursor - gone] + line[cursor:] == seen[key][1]
        y = -0.55 - 0.85 * level
        bracket(ax, cursor - gone, cursor - 0.08, y, C.red)
        ax.text(cursor - gone / 2, y - 0.24, label, ha="center", va="top", color=C.red, fontweight="bold")
    assert seen["C-k"][1] == line[:cursor]
    bracket(ax, cursor + 0.08, len(line), -0.55, C.red)
    ax.text((cursor + len(line)) / 2, -0.79, "Ctrl+K", ha="center", va="top", color=C.red, fontweight="bold")
    ax.text(len(line) + 0.35, 2.15, "blue: where the cursor goes", ha="right", color=C.blue)
    ax.text(len(line) + 0.35, -1.95, "red: what is deleted", ha="right", color=C.red)
    ax.set_xlim(-0.5, len(line) + 0.5)
    ax.set_ylim(-2.2, 2.4)
    ax.axis("off")
    save(fig, __file__, "commands_keys.svg")
    return rows


if __name__ == "__main__":
    anatomy()
    print(completion())
    print(keys())
