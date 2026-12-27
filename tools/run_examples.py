#!/usr/bin/env python3
"""Run the commands shown in the notes and compare their output with the text.

    python tools/run_examples.py              # check every note
    python tools/run_examples.py grep mount   # only notes whose name contains these
    python tools/run_examples.py --write grep # fill in the real output

A ```console block holds commands after "$ " (continued lines after "> ") and the output
below them. All blocks of a note run in order, in one shell of a new virtual machine (see
lab.py). A prompt "server$ " runs the command on a second machine. After "$ sudo reboot"
the machine starts again and the commands go on in a new shell. A line "..." in the output
stands for any number of lines. ```bash blocks are not run.

examples/<note name>.sh, if it exists, runs first and is not shown. Comments at its top
describe the machine:

    # distro: alma             default debian (Debian 13), or alma (AlmaLinux 10)
    # packages: fio sysstat    installed in addition; the image is kept for the next run
    # disks: 1G 2G             empty disks /dev/vdb, /dev/vdc
    # memory: 2048             in MB, default 1024
    # clock: real              instead of the fixed date
    # tty                      run in a terminal, for job control
    # second: server           a second machine on the network 192.168.50.0/24, prepared
                               by examples/<note name>.server.sh; lab is .10, server is .20
    # varies: time number      things that differ from run to run, see VARIES
    # varies: /Main PID: .*/   or a regular expression

Text that varies is compared only by its shape: "PID 812" matches "PID 797" with
"varies: number", but not "no such PID".
"""

import concurrent.futures as cf
import re
import sys
from pathlib import Path

from lab import Machine, Shell, clean, free_port, image

ROOT = Path(__file__).resolve().parent.parent
BLOCK = re.compile(r"^```console\n(.*?)^```$", re.DOTALL | re.MULTILINE)
PROMPT = re.compile(r"^(server)?\$ (.*)$")
VARIES = {
    "time": r"\b\d{1,2}:\d\d(:\d\d)?(\.\d+)?\b",
    "uuid": r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    "hex": r"\b(0x)?(?=[0-9a-f]*[0-9])[0-9a-f]{6,}\b",
    "number": r"\d+([.,]\d+)?( ?([KMGTk]i?B?|B)\b)?",
    "word": r"\b[A-Za-z0-9+/_-]*[0-9][A-Za-z0-9+/=_-]*",
}
VARIES_ORDER = ["time", "uuid", "hex", "word", "number"]


def settings(note):
    """The commented lines at the top of the note's setup file, and the file itself."""
    path = ROOT / "examples" / f"{note.stem}.sh"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    found = {"varies": []}
    for line in text.splitlines():
        match = re.fullmatch(r"# (distro|packages|disks|memory|clock|tty|second|varies):? ?(.*)", line)
        if not match:
            break
        name, value = match.groups()
        if name == "varies":
            found["varies"].append(value)
        else:
            found[name] = value
    return found, text


def parse(block):
    """Split a console block into [machine, command, expected output] steps."""
    steps = []
    for line in block.rstrip("\n").split("\n"):
        prompt = PROMPT.match(line)
        if prompt:
            steps.append([prompt[1] or "lab", prompt[2], []])
        elif re.match(r"> |>$", line) and steps and not steps[-1][2]:
            steps[-1][1] += "\n" + line[2:]
        elif steps:
            steps[-1][2].append(line)
        else:
            raise ValueError(f"a console block must start with '$ ': {line!r}")
    return [(machine, command, clean("\n".join(output))) for machine, command, output in steps]


def run(steps, options, setup="", second_setup=""):
    """The output of every step, run in new machines."""
    picture = image(options.get("distro", "debian"), options.get("packages", ""))
    common = {"memory": int(options.get("memory", 1024))}
    if "clock" in options:
        common["clock"] = options["clock"]
    second = options.get("second")
    if second:
        common["lan"] = free_port()
    machines, shells, outputs = {}, {}, []
    try:
        for name in ["lab", "server"] if second else ["lab"]:
            disks = options.get("disks", "").split() if name == "lab" or second == "server disks" else []
            machines[name] = Machine(picture, name=name, disks=disks, **common)
            machines[name].__enter__()
        for name, script in {"server": second_setup, "lab": setup}.items():
            if name in machines:
                shells[name] = Shell(machines[name], "tty" in options and name == "lab")
                shells[name].run("{\n" + script + "\n:\n} > /tmp/.setup.log 2>&1")
        for name, command, _ in steps:
            if command in ("sudo reboot", "sudo systemctl reboot"):
                shells[name].close()
                machines[name].reboot()
                shells[name] = Shell(machines[name], "tty" in options and name == "lab")
                outputs.append("")
            else:
                outputs.append(shells[name].run(command))
    finally:
        for shell in shells.values():
            shell.close()
        for machine in machines.values():
            if hasattr(machine, "folder"):
                machine.__exit__()
    return outputs


def masks(options):
    named, own = set(), []
    for value in options["varies"]:
        if value.startswith("/") and value.endswith("/"):
            own.append(value[1:-1])
        else:
            named.update(value.split())
    if named - set(VARIES):
        raise ValueError(f"unknown: varies: {named - set(VARIES)}")
    return [re.compile(p) for p in own + [VARIES[n] for n in VARIES_ORDER if n in named]]


def shape(line, patterns):
    """The line with everything that varies replaced and with single spaces."""
    for pattern in patterns:
        line = pattern.sub("\N{BULLET}", line)
    return re.sub(r"\s+", " ", line).strip() if patterns else line


def matches(expected, actual, patterns):
    if expected == actual:
        return True
    want = [line if line.strip() == "..." else shape(line, patterns) for line in expected.split("\n")]
    have = [shape(line, patterns) for line in actual.split("\n")] if actual else []
    reachable = {0}  # how many lines of the output may have been used up so far
    for line in want:
        if line.strip() == "...":
            reachable = set(range(min(reachable), len(have) + 1)) if reachable else set()
        else:
            reachable = {i + 1 for i in reachable if i < len(have) and have[i] == line}
    return len(have) in reachable


def check(note, write=False):
    text = note.read_text(encoding="utf-8")
    blocks = [parse(block) for block in BLOCK.findall(text)]
    if not blocks:
        return 0, []
    options, setup = settings(note)
    server = ROOT / "examples" / f"{note.stem}.server.sh"
    steps = [step for block in blocks for step in block]
    outputs = iter(run(steps, options, setup, server.read_text() if server.exists() else ""))
    patterns = masks(options)
    problems, rendered = [], []
    for block in blocks:
        lines = []
        for machine, command, expected in block:
            actual = next(outputs)
            good = matches(expected, actual, patterns)
            if not good:
                problems.append((command, expected, actual))
            prompt = "$ " if machine == "lab" else f"{machine}$ "
            lines.append(prompt + command.replace("\n", "\n> "))
            shown = expected if good else actual
            lines += [shown] if shown else []
        rendered.append("```console\n" + "\n".join(lines) + "\n```")
    if write and problems:
        if note.read_text(encoding="utf-8") != text:
            raise RuntimeError("the note was edited while its examples ran; nothing written, please run it again")
        fresh = iter(rendered)
        note.write_text(BLOCK.sub(lambda _: next(fresh), text), encoding="utf-8")
    return len(steps), problems


def main(argv):
    write = "--write" in argv
    names = [a for a in argv if a != "--write"]
    notes = [n for n in sorted((ROOT / "notes").glob("*.md")) if not names or any(x in n.stem for x in names)]
    total = failed = broken = 0
    with cf.ThreadPoolExecutor(3) as pool:
        for note, job in [(note, pool.submit(check, note, write)) for note in notes]:
            try:
                count, problems = job.result()
            except (RuntimeError, ValueError) as error:
                print(f"--- {note.name}: not run\n{error}\n")
                broken += 1
                continue
            total += count
            failed += len(problems)
            for command, expected, actual in problems:
                print(f"--- {note.name}: $ {command}")
                print(f"in the note:\n{expected}\nreal output:\n{actual}\n")
    print(f"{total} commands run, {failed} {'rewritten' if write else 'different'}")
    if broken:
        print(f"{broken} notes could not be run")
    return bool(broken or failed and not write)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
