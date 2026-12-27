## Hardware on Linux

You plug in a USB stick and nothing happens. No window opens, and there is no new directory. Is the stick broken? Is a driver missing? Or did everything work, and you only do not know where to look?

Between a device and your programs there are three steps, and a device can get stuck after each one. The computer has to *see* it, that is, some bus such as USB or PCI has to report it. Then a part of the kernel that knows how to talk to such a device, a *driver*, has to take care of it. And finally it needs a *name* under which programs can reach it. If you know which commands belong to which step, you find out in a minute where it hangs.

![Three steps: the bus sees the device 0781:5591, the driver usb-storage takes care of it, and it gets the name /dev/sda](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/hardware_path.svg)

### What is there

`lspci` lists the devices on the PCI bus. In a normal computer these are nearly all the built-in ones: graphics, network, sound, disk controllers. We try everything in a virtual machine, so the names are a little unusual:

```console
$ lspci -nn | cut -c 1-110
00:00.0 Host bridge [0600]: Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller [8086:29c0]
00:01.0 VGA compatible controller [0300]: Device [1234:1111] (rev 02)
00:02.0 SCSI storage controller [0100]: Red Hat, Inc. Virtio block device [1af4:1001]
00:03.0 SCSI storage controller [0100]: Red Hat, Inc. Virtio block device [1af4:1001]
00:04.0 Ethernet controller [0200]: Red Hat, Inc. Virtio network device [1af4:1000]
00:05.0 Unclassified device [00ff]: Red Hat, Inc. Virtio RNG [1af4:1005]
00:1f.0 ISA bridge [0601]: Intel Corporation 82801IB (ICH9) LPC Interface Controller [8086:2918] (rev 02)
00:1f.2 SATA controller [0106]: Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mod
00:1f.3 SMBus [0c05]: Intel Corporation 82801I (ICH9 Family) SMBus Controller [8086:2930] (rev 02)
```

The two numbers in brackets at the end, such as `[1234:1111]`, are the most useful part. The first one stands for the manufacturer, the second for the product. The device reports only the numbers, and `lspci` takes the names from a list. If the list does not know a device, as with the graphics card here, search the internet for the numbers. What is printed on the box does not help much, because the same product is often sold with different chips inside.

For other parts of the computer there are other commands:

| Question | Command |
| --- | --- |
| Which USB devices? | `lsusb` |
| Which disks and partitions? | `lsblk`, with filesystems and UUIDs `lsblk -f` |
| Hard disk or SSD? | `lsblk -d -o NAME,ROTA,SIZE,MODEL`. 1 means that something rotates |
| Which processor? | `lscpu`. The kind alone: `uname -m` |
| Which memory modules, in which slots? | `sudo dmidecode -t memory` |
| How much memory is left? | `free -h`, column `available` |
| Everything as a list | `sudo lshw -short` |

`dmidecode` reads a table that the firmware left in memory. That is why it needs `sudo`, and why it sometimes contains nonsense: it is as good as the manufacturer was careful. Virtual disks may also claim to rotate:

```console
$ lsblk -d -o NAME,ROTA,SIZE,TYPE
NAME ROTA  SIZE TYPE
sr0     0 1024M rom
vda     1   20G disk
vdb     1    1G disk
$ lscpu | grep -E '^(CPU\(s\)|Thread|Core|Socket)'
CPU(s):                                  2
Thread(s) per core:                      1
Core(s) per socket:                      2
Socket(s):                               1
$ grep -c '^processor' /proc/cpuinfo
2
```

The three numbers of `lscpu` are multiplied. A server with 2 sockets, 8 cores in each and 2 threads per core has 2 × 8 × 2 = 32 CPUs from the point of view of the kernel. Newer processors with fast and slow cores do not fit into this scheme, and there you look at `lscpu -e`.

### Is there a driver?

`lspci -k` adds the driver to each device. For the disk and the graphics card of our machine it says:

```console
$ lspci -k -s 00:02.0
00:02.0 SCSI storage controller: Red Hat, Inc. Virtio block device
        Subsystem: Red Hat, Inc. Device 0002
        Kernel driver in use: virtio-pci
$ lspci -k -s 00:01.0
00:01.0 VGA compatible controller: Device 1234:1111 (rev 02)
        Subsystem: Red Hat, Inc. Device 1100
```

The disk has a driver, the graphics card does not. The bus sees it, and nobody takes care of it. This is the second case of the introduction, and the most frequent one with new laptops. The driver may exist but not in *your* kernel. Ours is made for virtual machines in a data centre, where nobody looks at a screen, and Debian left out most drivers. The general kernel `linux-image-amd64` is installed too, and we have already selected it for the next start:

```console
$ uname -r
6.12.122+deb13-cloud-amd64
$ sudo reboot
$ uname -r
6.12.122+deb13-amd64
$ lspci -k -s 00:01.0
00:01.0 VGA compatible controller: Device 1234:1111 (rev 02)
        Subsystem: Red Hat, Inc. Device 1100
        Kernel driver in use: bochs-drm
        Kernel modules: bochs
$ ls /dev/dri
by-path
card0
```

The same hardware, another kernel, and now there is a driver and a device `card0`. For a new laptop the answer is therefore often a newer kernel, for example from the backports of Debian. If you want to know beforehand, start the computer from a USB stick with a current live system and look at `lspci -k` there.

### A stick is plugged in

Now to the stick. We have a second terminal open with `sudo journalctl -kf`, plug it in, and wait a moment. (`plug` is our own command. It pretends that a stick was connected, and is in the [setup file](https://github.com/djeada/Linux-Notes/blob/main/examples/hardware.sh) of this note. With a real stick you use your hand.)

```console
$ plug
$ sudo journalctl -k -o cat | grep -A 20 'usb 1-1: new'
usb 1-1: new high-speed USB device number 2 using dummy_hcd
usb 1-1: New USB device found, idVendor=0781, idProduct=5591, bcdDevice= 6.12
usb 1-1: New USB device strings: Mfr=3, Product=4, SerialNumber=5
usb 1-1: Product: Ultra Flair
usb 1-1: Manufacturer: SanDisk
usb 1-1: SerialNumber: 4C530001
usb-storage 1-1:1.0: USB Mass Storage device detected
scsi host6: usb-storage 1-1:1.0
usbcore: registered new interface driver usb-storage
usbcore: registered new interface driver uas
scsi 6:0:0:0: Direct-Access     Linux    File-Stor Gadget 0612 PQ: 0 ANSI: 2
scsi 6:0:0:0: Attached scsi generic sg1 type 0
sd 6:0:0:0: Power-on or device reset occurred
sd 6:0:0:0: [sda] 131072 512-byte logical blocks: (67.1 MB/64.0 MiB)
sd 6:0:0:0: [sda] Write Protect is off
sd 6:0:0:0: [sda] Mode Sense: 0f 00 00 00
sd 6:0:0:0: [sda] Write cache: enabled, read cache: enabled, doesn't support DPO or FUA
 sda: sda1
sd 6:0:0:0: [sda] Attached SCSI removable disk
```

You can follow the three steps line by line. The bus found a device and read who it is (`0781:5591`, made by SanDisk). The driver `usb-storage` took it, and then presented it as a disk, `sda`, with one partition, `sda1`. The commands from the figure show the same:

```console
$ lsusb
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 002: ID 0781:5591 SanDisk Corp. Ultra Flair
$ lsusb -t
/:  Bus 001.Port 001: Dev 001, Class=root_hub, Driver=dummy_hcd/1p, 480M
    |__ Port 001: Dev 002, If 0, Class=Mass Storage, Driver=usb-storage, 480M
$ lsblk /dev/sda
NAME   MAJ:MIN RM SIZE RO TYPE MOUNTPOINTS
sda      8:0    1  64M  0 disk
└─sda1   8:1    1  63M  0 part
```

So nothing was broken. The stick is there, only nobody has *mounted* it yet, that is, connected its files with a directory. A desktop does that for you, a server does not (see [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md)).

How long does it take until a stick can be used? We recorded the messages of the kernel and of udev, which we meet below:

![Timeline after plugging in: identity known after 0.14 s, driver after 0.15 s, the disk answers after 1.2 s, partition table read after 1.6 s, name ready after 1.7 s](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/hardware_plug.svg)

Nearly all of it is waiting. The kernel gives a USB disk one second to wake up before it asks the first question. This is why a script that runs `mount` directly after connecting a disk fails now and then. `udevadm settle` waits until all events have been handled, and even that is too early if the disk has not reported yet. It is better to wait for the name itself, with `udevadm wait /dev/disk/by-label/holiday`.

### How the right driver is found

There are thousands of drivers, and nobody had to choose one. Every device describes itself in one line, its *modalias*:

```console
$ cat /sys/bus/usb/devices/1-1:1.0/modalias
usb:v0781p5591d0612dc00dsc00dp00ic08isc06ip50in00
$ grep ic08isc06ip50 /lib/modules/$(uname -r)/modules.alias
alias usb:v*p*d*dc*dsc*dp*ic08isc06ip50in* uas
alias usb:v*p*d*dc*dsc*dp*ic08isc06ip50in* usb_storage
$ wc -l < /lib/modules/$(uname -r)/modules.alias
27471
$ sudo modprobe -R "$(cat /sys/bus/usb/devices/1-1:1.0/modalias)"
uas
usb_storage
```

And every module contains a list of patterns that it can serve. They are collected in one large file, and `modprobe` looks through it. Here is how the two lines fit together:

![The line of the stick and the pattern of usb_storage: only the class 08, the subclass 06 and the protocol 50 have to be equal, the other fields have a star](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/hardware_alias.svg)

`modprobe` has found two modules. `uas` is made for newer disks with a faster protocol. It has a look at the stick, declines, and `usb_storage` takes it.

This driver does not care about SanDisk. It accepts any device that says "I am mass storage, I speak SCSI commands", and so a stick that was built yesterday works with an old kernel. The same is true for keyboards, mice, most webcams and sound cards. A graphics card or a Wi-Fi chip has its own language, and its driver lists each product number by itself. This is where new hardware makes trouble.

If the module is there and the device still does not work, look into the kernel log for the word *firmware*. Many devices contain a small processor and expect the driver to bring its program. The kernel looks for these files in `/lib/firmware`, and complains if one is missing:

```console
$ sudo dmesg | grep -i 'firmware load'
[    2.300658] platform regulatory.0: Direct firmware load for regulatory.db failed with error -2
$ sudo modinfo -F firmware iwlwifi | head -n 3
iwlwifi-100-5.ucode
iwlwifi-1000-5.ucode
iwlwifi-135-6.ucode
```

The number -2 means "no such file". Here only the table with the Wi-Fi rules of each country is missing (package `wireless-regdb`), which does no harm in a machine without Wi-Fi. The second command shows what the driver for Intel's Wi-Fi may ask for. On Debian these files are in packages such as `firmware-iwlwifi`, `firmware-amd-graphics` or `firmware-misc-nonfree`, on Ubuntu and Fedora in `linux-firmware`. Load, unload and exclude modules as described in [Kernel](https://github.com/djeada/Linux-Notes/blob/main/notes/kernel.md).

### Names are files

Unix has a simple answer to the question how a program talks to a disk: like to a file. The names in `/dev` are *device files*:

```console
$ ls -l /dev/sda1 /dev/null
crw-rw-rw- 1 root root 1, 3 Dec 28 09:00 /dev/null
brw-rw---- 1 root disk 8, 1 Dec 28 09:00 /dev/sda1
```

The first letter is `b` for a *block device*, which you can read and write in any order (disks, partitions), or `c` for a *character device*, which is a stream (terminals, serial ports, sound, printers). Where the size of a file would be, there are two numbers. The first chooses the driver, the second tells the driver which of its devices is meant. The name itself means nothing, as a small experiment shows. `/dev/null` is character device 1, 3. We create another file with the same numbers:

```console
$ sudo mknod hole c 1 3
$ sudo sh -c 'echo "gone for ever" > hole'
$ sudo cat hole
$ sudo rm hole
```

A second `/dev/null`. It is one of a few device files without any hardware. `/dev/null` swallows everything, `/dev/zero` delivers zeros without end, `/dev/urandom` random bytes, and `/dev/full` behaves like a full disk, which is useful for testing what your script does then:

```console
$ head -c 4 /dev/zero | od -An -t x1
 00 00 00 00
$ echo test > /dev/full
bash: echo: write error: No space left on device
```

(`/dev/random` is the same as `/dev/urandom` today, except that it waits for a moment directly after the start, if the kernel has not collected enough randomness yet.)

Network cards are the exception. They have a name (`ip link` shows it), but no file.

### Rules for names

Tomorrow you plug in two sticks, and the one that is `sda` today may be `sdb`. The letters are given in the order of arrival. For a script that writes a backup this is dangerous. Therefore `udev`, the program that manages `/dev`, creates more names that depend on the device and not on the order:

```console
$ ls -l /dev/disk/by-id /dev/disk/by-label | grep sda
lrwxrwxrwx 1 root root  9 Dec 28 09:00 usb-Linux_File-Stor_Gadget_4C530001-0:0 -> ../../sda
lrwxrwxrwx 1 root root 10 Dec 28 09:00 usb-Linux_File-Stor_Gadget_4C530001-0:0-part1 -> ../../sda1
lrwxrwxrwx 1 root root 10 Dec 28 09:00 holiday -> ../../sda1
```

(Our stick is an imitation, and here it says so.) A script that mounts `/dev/disk/by-label/holiday` finds the right stick in any order.

Behind this are rules, and you can write your own. First you need something that identifies the stick. `udevadm info` shows all that udev knows about a device:

```console
$ udevadm info -q property /dev/sda1 | grep -E '^(DEVTYPE|ID_BUS|ID_SERIAL_SHORT|ID_FS_LABEL)='
DEVTYPE=partition
ID_BUS=usb
ID_SERIAL_SHORT=4C530001
ID_FS_LABEL=holiday
```

Now a rule. We want this stick to be called `/dev/holiday`, and to belong to Ada:

```console
$ cat <<'EOF' | sudo tee /etc/udev/rules.d/70-holiday.rules
> SUBSYSTEM=="block", ENV{DEVTYPE}=="partition", ENV{ID_SERIAL_SHORT}=="4C530001", SYMLINK+="holiday", OWNER="ada", MODE="0600"
> EOF
SUBSYSTEM=="block", ENV{DEVTYPE}=="partition", ENV{ID_SERIAL_SHORT}=="4C530001", SYMLINK+="holiday", OWNER="ada", MODE="0600"
$ udevadm verify /etc/udev/rules.d/70-holiday.rules
1 udev rules files have been checked.
  Success: 1
  Fail:    0
$ sudo udevadm control --reload
$ unplug
$ plug
$ ls -l /dev/holiday /dev/sda1
lrwxrwxrwx 1 root root    4 Dec 28 09:00 /dev/holiday -> sda1
brw------- 1 ada  disk 8, 1 Dec 28 09:00 /dev/sda1
```

A rule is a single line. With `==` you ask a question, with `=` you set something, and `+=` adds to a list. If all the questions are answered with yes, the rest is done. A forgotten `=` is the classic mistake here, because `SUBSYSTEM="block"` is not a question. The files are read in the order of their names, and later rules win. A property like `ID_SERIAL_SHORT` is set by the system's own files, which begin with 60, so our file has to come after them.

`RUN+="..."` starts a program. It must be a very short one, because udev kills everything that is still running when the event is over, and what it mounts nobody else can see. To start a backup when the disk arrives, let systemd do the work: `TAG+="systemd", ENV{SYSTEMD_WANTS}="backup.service"`. If a rule does nothing, `sudo udevadm monitor --property` shows what arrives, and `udevadm test` explains which rules were used.

### It has a name, and still

Sometimes all three steps are fine and there is an obstacle afterwards. Two examples. Ada's computer gets a sound card:

```console
$ sudo modprobe snd_dummy
$ cat /proc/asound/cards
 0 [Dummy          ]: Dummy - Dummy
                      Dummy 1
$ aplay -l
aplay: device_list:279: no soundcards found...
$ ls -l /dev/snd/pcmC0D0p
crw-rw---- 1 root audio 116, 2 Dec 28 09:00 /dev/snd/pcmC0D0p
$ sudo aplay -l | head -n 2
**** List of PLAYBACK Hardware Devices ****
card 0: Dummy [Dummy], device 0: Dummy PCM [Dummy PCM]
```

"No soundcards found" is not true. The card is there, but only members of the group `audio` may use it, and Ada is not one of them. If you sit at the computer, `logind` gives you the permission for sound, camera and USB devices, and takes it away when you log out. Over SSH you do not get it. The groups `dialout` (serial ports) and `disk` work in the same way. The last one is dangerous: whoever may read the raw disk can read every file on it.

The second example is Wi-Fi. Radio can be switched off, by a key on the laptop, in the settings, or by a switch at the side:

```console
$ sudo modprobe mac80211_hwsim radios=1
$ sudo rfkill block wifi
$ sudo rfkill list
0: phy0: Wireless LAN
        Soft blocked: yes
        Hard blocked: no
$ sudo ip link set wlan0 up
RTNETLINK answers: Operation not possible due to RF-kill
$ sudo rfkill unblock wifi
$ sudo ip link set wlan0 up
```

"Soft blocked" goes away with `rfkill unblock`. "Hard blocked" is a real switch or a setting of the firmware, and no command helps.

For the other kinds of devices, these are the drivers you will meet and the commands to begin with:

| Device | Typical drivers | Look and adjust |
| --- | --- | --- |
| Graphics | `i915`, `xe` (Intel), `amdgpu`, `nouveau` or `nvidia` | `lspci -k`; the settings of the desktop, `xrandr` under X11 |
| Network cable | `e1000e`, `igc`, `r8169` | `ip link`: `NO-CARRIER` means no signal in the cable; `ethtool` |
| Wi-Fi | `iwlwifi`, `ath11k`, `mt7921e` | `rfkill`, `iw dev`, `nmcli device wifi` |
| Sound | `snd_hda_intel`, `snd_usb_audio` | `wpctl status`, `alsamixer` (M switches the sound of a channel on and off) |
| SATA and SCSI disks | `ahci`, `sd_mod` | `sudo hdparm -I`, `sudo smartctl -a` |
| NVMe | `nvme` | `sudo nvme list`, `sudo smartctl -a` |

Graphics cards from Intel and AMD work with the drivers in the kernel. For NVIDIA you can choose. The free driver `nouveau` is enough for a desktop. For games and for calculations with CUDA you need NVIDIA's own. Take it from your distribution (`sudo ubuntu-drivers install` on Ubuntu, `nvidia-driver` from the *non-free* section on Debian) and not from the website, because then it is built again for each new kernel. `nvidia-smi` shows whether it runs.

### When hardware breaks

A broken disk is a different matter from a missing driver. It is seen, has a driver and a name, and then does not deliver. The kernel can imitate this:

```console
$ unplug
$ sudo modprobe scsi_debug dev_size_mb=64 opts=2
$ sudo dd if=/dev/sda of=/dev/null bs=4k
dd: error reading '/dev/sda': Input/output error
582+0 records in
582+0 records out
2383872 bytes (2.4 MB, 2.3 MiB) copied, 0.296696 s, 8.0 MB/s
$ sudo dmesg | grep 'medium error' | tail -n 1
[   12.904599] critical medium error, dev sda, sector 4656 op 0x0:(READ) flags 0x0 phys_seg 1 prio class 2
$ sudo smartctl -H /dev/sda | tail -n 2
SMART Health Status: OK
```

`dd` reports "Input/output error", and the kernel log says why: *medium error*, sector 4656 cannot be read. Whenever a program shows an input/output error, look into the log. And notice the last line. The disk was asked for its health and answers "OK". In this case the disk is an imitation and always says so, but real disks do the same surprisingly often. A bad answer is a reason to replace the disk today, a good answer proves little. More can be learned from the details, `sudo smartctl -a`:

| Value | What it tells you |
| --- | --- |
| `Reallocated_Sector_Ct` | sectors that have been replaced by spare ones. A few can be fine, a growing number is not |
| `Current_Pending_Sector`, `Offline_Uncorrectable` | sectors that cannot be read. Data is lost already |
| `UDMA_CRC_Error_Count` | errors on the way to the computer. Change the cable, not the disk |
| `Percentage Used`, `Available Spare` | wear of an NVMe disk |

`sudo smartctl -t long` lets the disk test itself. With the first signs, copy the data before you do anything else.

The other parts are harder to catch, because they produce errors that look like bad software. If programs crash at random and archives have wrong checksums, suspect the memory. Install the package `memtest86+`, choose it in the boot menu and let it run for a night. One error is enough to replace the module.

If the computer becomes slow after ten minutes or switches itself off, it is probably too hot. `sensors` from the package `lm-sensors` prints temperatures. Compare them while `stress-ng --cpu 0 --timeout 60s` keeps all CPUs busy. If they come near the limit that is shown as `crit`, clean the fan first.

If a device disappears and returns, with `USB disconnect` and `reset` in the log, the cable or the port is bad, or it gets too little power. Try another port directly at the computer.

Virtual machines have no sensors and no real memory modules, so these three checks were not run for this note. If the computer is just slow and nothing is broken, [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md) and [Disk I/O Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md) are the better places to look.

### Where does it hang?

| You see | Then |
| --- | --- |
| Not in `lspci` or `lsusb`, nothing in the log when you plug it in | cable, port, power, switched off in the firmware setup, or dead. Try it in another computer |
| Listed, but no driver (`lspci -k`, `lsusb -t`) | search for the numbers, take a newer kernel |
| Driver there, `firmware` in the log | install the firmware package |
| Name there, "Permission denied" or "not found" only as a normal user | the group of the device file |
| Everything there, silent | muted, `rfkill`, wrong output selected |
| Input/output error | kernel log, `smartctl`, save the data |

Change one thing at a time and write down what you changed. And before you unload a driver, think of what depends on it: over SSH it is easy to switch off the network card through which you are talking.

### Exercises

1. Plug in a USB stick (or any device) while `sudo udevadm monitor --kernel --udev` is running. Every event comes twice, once marked `KERNEL` and once `UDEV`. What happens between the two?

<details>
<summary>Answer</summary>

The kernel reports that the device exists and has already created the plain file, such as `/dev/sda1`. Then udev goes through its rules, reads the label and the serial number, creates the links in `/dev/disk`, and sets owner and permissions. After that it announces the event again for the programs that listen, for example the desktop. A program that reacts to the first message can still find a file with the wrong owner.
</details>

2. `lsusb` shows your stick, `lsblk` does not. What can you conclude, and what do you look at next?

<details>
<summary>Answer</summary>

The bus works, so cable and port are fine. The second step is missing. `lsusb -t` shows whether there is a driver: with `Driver=[none]` the module `usb-storage` was not loaded, perhaps because somebody has blacklisted it for security reasons. If there is a driver, the log tells whether the stick failed when it was read. Or the device is not a disk at all. Some Wi-Fi sticks and phones behave like this.
</details>

3. Predict and then try: what does `cat /dev/sda1 | head -c 2000 | strings` print for a partition with ext4, who may do it, and what does this mean for a file with the permissions 600 on that partition?

<details>
<summary>Answer</summary>

You see pieces of the filesystem itself, such as its label and the last place where it was mounted. Only root and the group `disk` may read the device file. Somebody who may read it does not need the permissions of the files, because he reads underneath the filesystem. So membership in `disk` is as good as root, and a lost laptop needs encryption, not `chmod`.
</details>

4. Find the driver of the network card of your computer without `lspci`.

<details>
<summary>Answer</summary>

`readlink /sys/class/net/enp0s2/device/driver` (with the name of your card) points to the driver. `/sys` contains one directory for each device, and most of the commands in this note only make it readable. `ethtool -i enp0s2` works too.
</details>

5. Your server has two identical backup disks. Even the serial numbers are the same, which happens with cheap USB adapters. How can you still give them fixed names?

<details>
<summary>Answer</summary>

By the content or by the place. The filesystems have different UUIDs, so `/dev/disk/by-uuid/...` works as long as you do not format them again, or you give them labels. `/dev/disk/by-path/...` depends on the port, so the disk in the upper socket always has the same name, whichever disk it is.
</details>
