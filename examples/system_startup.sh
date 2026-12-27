# packages: efibootmgr linux-image-amd64 ovmf qemu-system-x86
# memory: 2048
# varies: uuid
# varies: /\[ *\d+\.\d+\]/
# varies: /\d+(\.\d+)?m?s\b/
# varies: /pid=\d+/
# varies: /\b[0-9a-f]{32}\b/
# varies: /\d\d:\d\d:\d\d/
# varies: /6\.12\.\d+(-\d)?/
# varies: /^\d+(?= )|load average.*/
# varies: /\(.*ago\)/
sudo passwd -l root
# rehearse starts a copy of this computer inside itself, so that a start can fail safely.
cat <<'PY' | sudo tee /usr/local/bin/rehearse
#!/usr/bin/python3
"""Start a copy of this computer inside itself and show its console.

    rehearse [OPTION]... ['KERNEL PARAMETERS' [LINE TO TYPE]...]
    rehearse --uefi [LINE TO TYPE]...

The copy uses a snapshot of the disk, which is thrown away. The lines are typed one after
the other, each when the copy waits for input. The first form starts the kernel directly,
--bios and --uefi start with the firmware and GRUB.
  --no-initrd    give the kernel no initramfs
  --times        print the seconds since power-on before each line
  --wait N       give up after N seconds (default 150)
QEMU imitates the processor in software (-accel tcg), which is slow but works everywhere.
Needs the packages qemu-system-x86, and ovmf for --uefi.
"""

import codecs
import glob
import itertools
import os
import re
import select
import shutil
import subprocess
import sys
import time

options = {"--wait": 150.0}
words = sys.argv[1:]
while words and words[0].startswith("--"):
    name = words.pop(0)
    options[name] = float(words.pop(0)) if name == "--wait" else True
root, disk = [
    subprocess.run(command, capture_output=True, text=True, check=True).stdout.split()[0]
    for command in (["findmnt", "-no", "SOURCE", "/"], ["sh", "-c", "lsblk -no PKNAME $(findmnt -no SOURCE /)"])
]
os.sync()
subprocess.run(["sudo", "blockdev", "--flushbufs", f"/dev/{disk}"], check=True)
command = "sudo qemu-system-x86_64 -accel tcg -m 512 -nographic -no-reboot -nic none".split()
command += ["-drive", f"file=/dev/{disk},format=raw,if=virtio,snapshot=on,cache=none"]
if "--uefi" in options:
    if not os.path.exists("nvram"):  # the memory in which the firmware keeps its settings
        shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "nvram")
    command += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd"]
    command += ["-drive", "if=pflash,format=raw,file=nvram"]
elif "--bios" not in options:
    version = os.uname().release
    parameters = words.pop(0) if words else ""
    if "root=" not in parameters:
        parameters = f"root={root} {parameters}"
    command += ["-kernel", f"/boot/vmlinuz-{version}", "-append", f"console=ttyS0 quiet {parameters}"]
    if "--no-initrd" not in options:
        command += ["-initrd", glob.glob(f"/boot/init*{version}*")[0]]
prompt = re.compile(r"(login: |Password: |[#$] |\(initramfs\) |to continue[^\n]*\s+)$")
colours = re.compile(r"\x1b(\[[0-9;:?=!<>]*[A-Za-z]|\][^\x07\x1b]*(\x07|\x1b\\)|[c78M=>]|[()][A-Z0-9])")
hidden = re.compile(r"SeaBIOS|iPXE|Press Ctrl-B|GROWROOT|-generator|sd-exec|AF_VSOCK|^\s*\[[* ]+\]|\[ *\*+ *\]")
decode = codecs.getincrementaldecoder("utf-8")(errors="ignore").decode
start = last = time.time()
machine = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
text, lines, line = "", [], ""
while time.time() - start < options["--wait"]:
    if select.select([machine.stdout], [], [], 0.1)[0]:
        data = os.read(machine.stdout.fileno(), 65536)
        if not data:
            break
        last = time.time()
        data = decode(data)
        text += data
        for part in re.split(r"(\n)", data):
            if part == "\n":
                lines.append((last - start, line))
                line = ""
            else:
                line += part
        if "end Kernel panic" in text:
            break
    elif time.time() - last > 1.5 and prompt.search(colours.sub("", text)):
        if not words:
            break
        machine.stdin.write(words.pop(0).encode() + b"\r")
        machine.stdin.flush()
        text = ""
        last = time.time()
if machine.poll() is None:
    machine.stdin.write(b"\x01x")  # Ctrl-A x ends QEMU
    machine.stdin.flush()
    machine.wait()
lines.append((time.time() - start, line))
shown = []
for seconds, line in lines:
    line = colours.sub("", line).split("\r\n")[0].strip("\r").split("\r")[-1].rstrip()
    line = re.sub(r"^.*?Booting from ROM\.\.\.?", "", line)
    if line and not hidden.search(line):
        shown.append((seconds, line))
# systemd reports units that fail together in any order. Sorted backwards, the cause comes first.
for _, group in itertools.groupby(shown, key=lambda entry: entry[1].startswith("[DEPEND]") or entry):
    group = list(group)
    for seconds, line in sorted(group, key=lambda entry: entry[1], reverse=True) if len(group) > 1 else group:
        print(f"{seconds:6.2f}  {line}" if "--times" in options else line)
PY
sudo chmod +x /usr/local/bin/rehearse
echo ada:ada | sudo chpasswd
# A quieter start of the kernel, and one that shows the same lines each time.
sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet"/' /etc/default/grub
sudo update-grub
