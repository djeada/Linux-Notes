#!/usr/bin/env python3
"""Throwaway virtual machines in which the examples of the notes run.

    python tools/lab.py run script.sh                  # run a script in a new machine
    python tools/lab.py run script.sh --distro alma --disks "1G 1G" --packages "fio"
    python tools/lab.py prepare                        # download and build both images

Every machine starts from a clean image and is deleted afterwards, so nothing here can
change your own system. The images are kept in ~/.cache/linux-notes-vm (or $LINUX_NOTES_LAB).
Needs qemu-system-x86_64, qemu-img, genisoimage and access to /dev/kvm.

In a machine you are the user "ada" on the host "lab" and may use sudo. The clock starts
at Monday 28 December 2026, 09:00 UTC. Additional disks appear as /dev/vdb, /dev/vdc, ...
"""

import argparse
import fcntl
import hashlib
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

LAB = Path(os.environ.get("LINUX_NOTES_LAB", Path.home() / ".cache/linux-notes-vm"))
IMAGES = LAB / "images"
KEY = LAB / "id_ed25519"
CLOCK = "2026-12-28T09:00:00"
# At most this many run at the same time, over all processes. A second machine that belongs
# to a first one does not count, or two pairs could wait for each other for ever.
MACHINES = int(os.environ.get("LINUX_NOTES_MACHINES", "2"))
MARK = "@@output-ends-here@@"
URLS = {
    "debian": "https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2",
    "alma": "https://repo.almalinux.org/almalinux/10/cloud/x86_64/images/AlmaLinux-10-GenericCloud-latest.x86_64.qcow2",
}
BASE_PACKAGES = {
    "debian": "curl gcc git libc6-dev lsof make man-db manpages manpages-dev procps psmisc python3 strace tree xz-utils",
    "alma": "curl gcc git lsof make man-db man-pages policycoreutils-python-utils procps-ng psmisc python3 strace tar tree",
}
LAN = {"lab": "192.168.50.10", "server": "192.168.50.20"}

# Reads commands from descriptor 9, each ended by the byte 1, and runs them in this shell.
# A script does not get the messages about background jobs, so the last lines print them.
DRIVER = r"""
export LC_ALL=C.UTF-8 PAGER=cat SYSTEMD_PAGER=cat SYSTEMD_COLORS=0 SYSTEMD_URLIFY=0
export COLUMNS=100 TERM=dumb
unset SSH_CLIENT SSH_CONNECTION SSH_TTY MAIL
__lab=$(mktemp -d /tmp/.lab.XXXXXX)
__status() { return "$1"; }
while IFS= read -r -d $'\x01' -u 9 __command; do
    printf '%s\n' "$__command" > "$__lab/bash"
    __status "${__code:-0}"
    . "$__lab/bash" 9<&-
    __code=$?
    if [[ $- == *i* ]]; then
        if [[ $! != "$__last" ]]; then
            __last=$!
            jobs -l > "$__lab/jobs"
            while read -r __id __pid __rest; do
                [[ $__pid == "$__last" ]] && printf '%s %s\n' "${__id%%[+-]*}" "$__pid"
            done < "$__lab/jobs"
            jobs -n > /dev/null
        fi
        jobs -n
    fi
    printf '%s\n' '@@output-ends-here@@'
done
"""


# ssh would pass the language settings of your own system on to the machine
os.environ.update({"LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"})
for _name in [name for name in os.environ if name.startswith("LC_") and name != "LC_ALL"]:
    del os.environ[_name]


def sh(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


class Lock:
    """An exclusive lock on a file; with several names, on whichever is free first."""

    def __init__(self, *names):
        self.paths = [LAB / name for name in names]

    def __enter__(self):
        LAB.mkdir(parents=True, exist_ok=True)
        while True:
            for path in self.paths:
                self.file = path.open("w")
                try:
                    fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return self
                except BlockingIOError:
                    self.file.close()
            time.sleep(0.5)

    def __exit__(self, *_):
        self.file.close()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for_kvm(minutes=600):
    """On many desktops you may use /dev/kvm only while your screen is not locked."""
    for second in range(0, minutes * 60, 5):
        if os.access("/dev/kvm", os.R_OK | os.W_OK):
            return
        if second == 0:
            print("no access to /dev/kvm; waiting (is the screen locked?)", file=sys.stderr)
        time.sleep(5)
    raise RuntimeError("no access to /dev/kvm: add yourself to the group kvm and log in again")


class Machine:
    """A running machine. Use it in a with statement."""

    def __init__(self, image, name="lab", disks=(), memory=1024, clock=CLOCK, lan=None, seed=None, keep=False):
        self.image, self.name, self.disks, self.memory = Path(image), name, list(disks), memory
        self.clock, self.lan, self.seed, self.keep = clock, lan, seed, keep

    def __enter__(self):
        self.slot = None
        if self.name == "lab":
            self.slot = Lock(*[f"slot{i}" for i in range(MACHINES)])
            self.slot.__enter__()
        self.folder = tempfile.TemporaryDirectory(prefix="vm-", dir=LAB)
        try:
            self.boot()
        except BaseException:
            self.__exit__()
            raise
        return self

    def boot(self):
        wait_for_kvm()
        folder = Path(self.folder.name)
        root = self.image
        if not self.keep:
            root = folder / "root.qcow2"
            sh("qemu-img", "create", "-q", "-f", "qcow2", "-b", self.image, "-F", "qcow2", root)
        self.port = free_port()
        args = ["setpriv", "--pdeathsig", "KILL"]  # no machine outlives the program that started it
        args += ["nice", "-n", "19", "qemu-system-x86_64", "-machine", "q35,accel=kvm"]
        args += ["-cpu", "host,vmx=off,svm=off", "-smp", "2"]
        args += ["-m", str(self.memory), "-display", "none", "-serial", f"file:{folder}/console.log"]
        args += ["-drive", f"file={root},if=none,id=root,cache=unsafe,discard=unmap"]
        args += ["-device", "virtio-blk-pci,drive=root,bootindex=0"]
        for i, size in enumerate(self.disks):
            disk = folder / f"disk{i}.qcow2"
            sh("qemu-img", "create", "-q", "-f", "qcow2", disk, size)
            args += ["-drive", f"file={disk},if=none,id=disk{i},cache=unsafe,discard=unmap"]
            args += ["-device", f"virtio-blk-pci,drive=disk{i},serial=lab-disk-{i + 1}"]
        if self.seed:
            args += ["-drive", f"file={self.seed},if=virtio,format=raw,readonly=on"]
        args += ["-netdev", f"user,id=net,hostfwd=tcp:127.0.0.1:{self.port}-:22"]
        args += ["-device", "virtio-net-pci,netdev=net,mac=52:54:00:00:00:01"]
        if self.lan:
            args += ["-netdev", f"socket,id=lan,mcast=230.0.0.1:{self.lan},localaddr=127.0.0.1"]
            last = LAN[self.name].rsplit(".", 1)[1]
            args += ["-device", f"virtio-net-pci,netdev=lan,mac=52:54:00:00:00:{last}"]
        args += ["-device", "virtio-rng-pci"]
        if self.clock != "real":
            args += ["-rtc", f"base={self.clock}"]
        self.process = subprocess.Popen(args, stdin=subprocess.DEVNULL, stderr=(folder / "qemu.log").open("w"))
        self.wait()
        if self.lan:
            self.connect_lan()

    def ssh(self, *command, **kwargs):
        options = [
            "-i",
            KEY,
            "-p",
            str(self.port),
            "-o",
            "StrictHostKeyChecking=no",
            "-o",
            "UserKnownHostsFile=/dev/null",
        ]
        options += ["-o", "LogLevel=ERROR", "-o", "ConnectTimeout=3", "-o", "IdentitiesOnly=yes"]
        return [str(a) for a in ["ssh", *options, "ada@127.0.0.1", *command]]

    def wait(self, old_boot=None, timeout=120):
        end = time.time() + timeout
        while time.time() < end:
            if self.process.poll() is not None:
                raise RuntimeError("qemu stopped: " + (Path(self.folder.name) / "qemu.log").read_text())
            try:
                probe = subprocess.run(
                    self.ssh("cat /proc/sys/kernel/random/boot_id"),
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if probe.returncode == 0 and probe.stdout.strip() != old_boot:
                    self.boot_id = probe.stdout.strip()
                    return
            except subprocess.TimeoutExpired:
                pass
            time.sleep(0.3)
        raise RuntimeError(
            f"{self.name} did not start:\n" + (Path(self.folder.name) / "console.log").read_text()[-2000:]
        )

    def connect_lan(self):
        card = "card=$(grep -l '52:54:00:00:00:[12]0' /sys/class/net/*/address | cut -d/ -f5); "
        hosts = "".join(f"{ip} {name}\\n" for name, ip in LAN.items())
        self.sudo(
            card
            + f"grep -q 192.168.50 /etc/hosts || printf '{hosts}' >> /etc/hosts; hostnamectl set-hostname {self.name}; "
            + f"if command -v nmcli > /dev/null; then nmcli -t con add type ethernet ifname $card con-name lan ip4 {LAN[self.name]}/24 > /dev/null; "
            + f"else ip addr add {LAN[self.name]}/24 dev $card; ip link set $card up; fi"
        )

    def sudo(self, script):
        return sh(*self.ssh("sudo bash -s"), input=script, text=True, stdout=subprocess.PIPE).stdout

    def reboot(self):
        old = self.boot_id
        subprocess.run(self.ssh("sudo systemctl reboot"), check=False, capture_output=True)
        self.wait(old)
        if self.lan:
            self.connect_lan()

    def __exit__(self, *_):
        if getattr(self, "process", None):
            self.process.kill()
            self.process.wait()
        self.folder.cleanup()
        if self.slot:
            self.slot.__exit__()


class Shell:
    """One bash session in a machine. ``run`` returns what a command printed."""

    def __init__(self, machine, tty=False):
        self.machine = machine
        machine_file = "/tmp/.lab-driver"
        sh(*machine.ssh(f"cat > {machine_file}"), input=DRIVER, text=True)
        start = f"exec 9<&0 < /dev/null; exec bash --norc --noprofile {machine_file} 2>&1"
        if tty:  # a terminal, for job control and for programs that insist on one
            inner = f"stty cols 100 rows 40; exec bash --norc --noprofile -i {machine_file}"
            start = f"exec 9<&0; sleep infinity | script -qefc '{inner}' /dev/null 2>&1"
        self.process = subprocess.Popen(
            machine.ssh(start),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors="replace",
            bufsize=1,
        )
        self.lines = queue.Queue()
        threading.Thread(target=self.read, daemon=True).start()
        self.run(":")

    def read(self):
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def run(self, command, timeout=180):
        self.process.stdin.write(command + "\x01")
        self.process.stdin.flush()
        out, end = [], time.time() + timeout
        while True:
            try:
                line = self.lines.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                raise RuntimeError(f"no end after {timeout} s: {command}\n{''.join(out)[-2000:]}") from None
            if line is None:
                raise RuntimeError(f"the shell stopped at: {command}\n{''.join(out)[-2000:]}")
            if line.rstrip("\r\n").endswith(MARK):
                out.append(line.rstrip("\r\n")[: -len(MARK)])
                return clean("".join(out))
            out.append(line)

    def close(self):
        self.process.kill()


def clean(text):
    """Drop trailing spaces, what a progress display overwrites, and our file names."""
    text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text)
    while "\b" in text:
        text = re.sub(r"[^\b\n]\x08|^\x08+", "", text, flags=re.MULTILINE)
    text = text.expandtabs()
    lines = [line.rstrip("\r").split("\r")[-1].rstrip() for line in text.split("\n")]
    lines = [re.sub(r"^(bash: )?\S*/bash: line \d+: ", "bash: ", line) for line in lines]
    return "\n".join(lines).strip("\n")


def image(distro="debian", packages=""):
    """Path of an image with these packages; it is built when used for the first time."""
    with Lock(f"build-{distro}"):
        base = build_base(distro)
        names = " ".join(sorted(packages.split()))
        if not names:
            return base
        path = IMAGES / f"{distro}-{hashlib.sha256(names.encode()).hexdigest()[:10]}.qcow2"
        if not path.exists():
            print(f"building an image with {names}", file=sys.stderr)
            draft = path.with_suffix(".draft")
            sh("qemu-img", "create", "-q", "-f", "qcow2", "-b", base, "-F", "qcow2", draft)
            finish(draft, lambda m: m.sudo(install(distro, names)))
            draft.rename(path)
        return path


def install(distro, names):
    if distro == "debian":
        return f"export DEBIAN_FRONTEND=noninteractive; set -e; apt-get -qq update; apt-get -qqy install {names} > /dev/null"
    return f"set -e; dnf -qy install epel-release > /dev/null; dnf -qy install {names} > /dev/null"


def finish(draft, work, seed=None):
    """Start the image itself, change it, and switch the machine off cleanly."""
    with Machine(draft, clock="real", seed=seed, keep=True, memory=2048) as machine:
        work(machine)
        subprocess.run(machine.ssh("sudo sync; sudo systemctl poweroff"), check=False, capture_output=True)
        machine.process.wait(timeout=90)


def build_base(distro):
    base = IMAGES / f"{distro}-base.qcow2"
    if base.exists():
        return base
    IMAGES.mkdir(parents=True, exist_ok=True)
    original = IMAGES / f"{distro}.qcow2"
    if not original.exists():
        print(f"downloading {URLS[distro]}", file=sys.stderr)
        sh("curl", "-fL", "-o", original.with_suffix(".part"), URLS[distro])
        original.with_suffix(".part").rename(original)
    if not KEY.exists():
        sh("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "lab", "-f", KEY)
    with tempfile.TemporaryDirectory(dir=LAB) as folder:
        folder = Path(folder)
        (folder / "meta-data").write_text("instance-id: lab\nlocal-hostname: lab\n")
        (folder / "user-data").write_text(
            "#cloud-config\nusers:\n  - name: ada\n    gecos: Ada\n    uid: 1000\n    shell: /bin/bash\n"
            "    sudo: ALL=(ALL) NOPASSWD:ALL\n    ssh_authorized_keys:\n"
            f"      - {KEY.with_suffix('.pub').read_text().strip()}\n"
        )
        sh("genisoimage", "-quiet", "-output", folder / "seed.iso", "-volid", "cidata", "-joliet", "-rock",
           folder / "user-data", folder / "meta-data")  # fmt: skip
        draft = base.with_suffix(".draft")
        shutil.copy(original, draft)
        sh("qemu-img", "resize", "-q", draft, "20G")
        finish(
            draft, lambda m: m.sudo(PREPARE + install(distro, BASE_PACKAGES[distro]) + "\n" + TIDY), folder / "seed.iso"
        )
    draft.rename(base)
    return base


PREPARE = """
cloud-init status --wait > /dev/null || true
timedatectl set-ntp false || true
timedatectl set-timezone UTC
"""
TIDY = """
touch /etc/cloud/cloud-init.disabled
systemctl disable --now apt-daily.timer apt-daily-upgrade.timer unattended-upgrades dnf-makecache.timer 2> /dev/null || true
rm -f /home/ada/.bash_history /etc/sudoers.d/README
true
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["run", "prepare"])
    parser.add_argument("script", nargs="?", type=Path)
    parser.add_argument("--distro", default="debian", choices=list(URLS))
    parser.add_argument("--packages", default="")
    parser.add_argument("--disks", default="")
    parser.add_argument("--memory", type=int, default=1024)
    parser.add_argument("--clock", default=CLOCK)
    parser.add_argument("--tty", action="store_true")
    args = parser.parse_args()
    if args.action == "prepare":
        for distro in URLS:
            print(image(distro))
        return
    picture = image(args.distro, args.packages)
    with Machine(picture, disks=args.disks.split(), memory=args.memory, clock=args.clock) as machine:
        print(Shell(machine, args.tty).run(args.script.read_text(), timeout=600))


if __name__ == "__main__":
    main()
