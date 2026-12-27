## System Startup

A program is a file on a disk. To read a file, the computer needs the driver of the disk and the code of the filesystem. But these are also in a file on the disk. How does a computer that has just been switched on, and knows nothing, get out of this circle?

It does it in steps. A small program in a chip on the main board knows just enough to load a slightly bigger one from the disk. This one can read files, and it loads the kernel. Each program finds and starts the next, and then it disappears. That is all there is to a system start, and it is also the key to repairing one: if the computer does not come up, the last thing on the screen tells you which of them was running, and so what it did not find.

![Five bars, one after the other: firmware for 0.2 s, GRUB until 0.6 s, the kernel until 0.8 s, the initramfs until 1.9 s, and systemd until 3.4 s](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/system_startup_relay.svg)

We measured this in a virtual machine, with a clock beside its console. (The change from the firmware to GRUB is where GRUB prints its first line, so a little of its own work is in the first bar.) On a real computer the firmware often needs ten seconds and more, because there is real hardware to wake up.

### Firmware

The program in the chip is called the *firmware*. First it tests the processor, the memory and the keyboard (POST, the *power-on self-test*). If this fails, there may be no picture yet, and the computer beeps, blinks, or shows a number on a small display. The manual of the main board explains the codes, and the most frequent causes are a memory module or a graphics card that does not sit properly.

Then it looks for something to start. There are two generations of firmware, and they do it differently. Our disk is prepared for both:

```console
$ lsblk -o NAME,SIZE,FSTYPE,PARTTYPENAME,MOUNTPOINTS /dev/vda
NAME     SIZE FSTYPE PARTTYPENAME        MOUNTPOINTS
vda       20G
├─vda1  19.9G ext4   Linux root (x86-64) /
├─vda14    3M        BIOS boot
└─vda15  124M vfat   EFI System          /boot/efi
```

![The first sector with 446 bytes of code, then a small partition with the rest of GRUB, the EFI partition, and the root filesystem. A BIOS goes from the first sector to the rest of GRUB and then to grub.cfg, UEFI goes to shimx64.efi and then to grub.cfg](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/system_startup_disk.svg)

The old *BIOS* knows nothing about files. It loads the first sector of the disk, 512 bytes, and jumps into it. Of these, 446 bytes are code, 64 the old partition table and 2 a mark that says "this can be started" (`55 aa`). Nobody can write a boot loader in 446 bytes. So this code only loads the next piece, from the partition of type BIOS boot.

*UEFI*, the firmware of nearly every computer since about 2012, can read a FAT filesystem. It looks into a partition of type EFI system and starts a program from there:

```console
$ sudo head -c 512 /dev/vda | tail -c 2 | od -An -t x1
 55 aa
$ sudo find /boot/efi -iname '*.efi'
/boot/efi/EFI/debian/shimx64.efi
/boot/efi/EFI/debian/grubx64.efi
/boot/efi/EFI/debian/mmx64.efi
/boot/efi/EFI/debian/fbx64.efi
/boot/efi/EFI/BOOT/BOOTX64.EFI
/boot/efi/EFI/BOOT/grubx64.efi
/boot/efi/EFI/BOOT/mmx64.efi
```

Which file it takes is written in a small memory on the main board. `efibootmgr` shows and changes these entries. Our lab machine has a BIOS, so the following comes from an emulated computer with UEFI, in which we have also added an entry for Debian:

```text
$ sudo efibootmgr --create --disk /dev/vda --part 15 --label debian --loader '\EFI\debian\shimx64.efi'
BootCurrent: 0001
Timeout: 0 seconds
BootOrder: 0003,0000,0001,0002
Boot0000* UiApp FvVol(7cb8bdc9-f8eb-4f34-aaea-3ee4af6516a1)/FvFile(462caa21-...)
Boot0001* UEFI Misc Device      PciRoot(0x0)/Pci(0x3,0x0){auto_created_boot_option}
Boot0002* EFI Internal Shell    FvVol(7cb8bdc9-f8eb-4f34-aaea-3ee4af6516a1)/FvFile(7c04a583-...)
Boot0003* debian        HD(15,GPT,6f55c1f0-70d5-4bfb-ad3f-748a9e0cb793,0x2000,0x3e000)/File(\EFI\debian\shimx64.efi)
```

`BootCurrent` is the entry that was used this time, `BootOrder` the order in which the firmware tries them. A new entry goes to the front, so the next start begins with `Boot0003`. Its text says: partition 15 with this identifier, and there this file. `sudo efibootmgr --bootorder 0001,0003` changes the order.

If all entries are missing, for example because you put the disk into another computer, the firmware takes `\EFI\BOOT\BOOTX64.EFI`. This is why USB sticks start anywhere.

`shimx64.efi` is there because of *Secure Boot*. With it the firmware only starts programs with a signature it knows, and that means practically: one from Microsoft. Microsoft has signed the small program `shim`, which contains the key of Debian (or of your distribution) and checks GRUB and the kernel with it. `mokutil --sb-state` tells you whether Secure Boot is on. A kernel or a module that you have built yourself is refused then, until you sign it.

If the computer starts from the wrong device, press the key for the boot menu directly after switching it on, often F12, F11, F8 or Esc. The setup, where you change the order for good, is often behind F2 or Del. On a computer with UEFI, `sudo systemctl reboot --firmware-setup` goes there without any key.

### GRUB

GRUB is the *boot loader*. It can read ext4, XFS, LVM and more, so from here on everything is in files. It reads `/boot/grub/grub.cfg` and shows a menu. This is the entry that it starts by default:

```console
$ sudo sed -n '/^menuentry/,/^}/p' /boot/grub/grub.cfg | grep -E '^menuentry|search|linux|initrd' | cut -c 1-95
menuentry 'Debian GNU/Linux' --class debian --class gnu-linux --class gnu --class os $menuentry
        search --no-floppy --fs-uuid --set=root f7fa76b9-de47-4ac4-a505-a77ff67a5067
        linux   /boot/vmlinuz-6.12.122+deb13-cloud-amd64 root=PARTUUID=fa6159d0-1def-4585-9286-ac4187b0f
        initrd  /boot/initrd.img-6.12.122+deb13-cloud-amd64
```

"Search the filesystem with this UUID, load this kernel with these parameters, and load this `initrd` beside it." You do not write this file yourself. `update-grub` makes it from the kernels in `/boot` and from the settings in `/etc/default/grub`, and overwrites it at every kernel update. So your changes belong in the settings. We want a computer that restarts by itself ten seconds after a kernel panic:

```console
$ sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet panic=10"/' /etc/default/grub
$ sudo update-grub 2>&1 | tail -n 1
done
```

In the Red Hat family the file is `/boot/grub2/grub.cfg`, `sudo grub2-mkconfig -o /boot/grub2/grub.cfg` makes it, and each kernel has its own small file in `/boot/loader/entries`. There it is easiest to use `sudo grubby --update-kernel=ALL --args="panic=10"`. Some distributions use `systemd-boot` instead of GRUB, which is much smaller and only for UEFI.

Two kernels are installed on our machine, and we want to try the other one, but only once. If it does not work, the next start should take the old one again. `1>2` means entry 2 in submenu 1, and counting starts at 0:

```console
$ uname -r
6.12.122+deb13-cloud-amd64
$ sudo grub-reboot '1>2'
$ sudo reboot
$ uname -r
6.12.122+deb13-amd64
$ cat /proc/cmdline
BOOT_IMAGE=/boot/vmlinuz-6.12.122+deb13-amd64 root=PARTUUID=fa6159d0-1def-4585-9286-ac4187b0fdcd ro console=tty0 console=ttyS0,115200 earlyprintk=ttyS0,115200 consoleblank=0 quiet panic=10
```

If you sit in front of the computer, you use the menu instead. Often it is hidden. Press Esc after switching on (or hold Shift on a computer with BIOS). *Advanced options* lists the older kernels. With `e` you can change an entry for this one start: go to the line that begins with `linux`, add something at the end, and press Ctrl+X. This is the most important trick in this note, because every repair below begins with it. These are the parameters you will need:

| Parameter | Effect |
| --- | --- |
| `root=UUID=...` | the filesystem that becomes `/` |
| `ro` | mount it read-only at first, so that it can be checked |
| `quiet` | fewer messages. Remove it if you want to see what happens |
| `systemd.unit=rescue.target` | start only the minimum (`single` or `1` do the same) |
| `init=/bin/bash` | start a shell instead of systemd |
| `rd.break` | stop in the initramfs (RHEL, Fedora). On Debian and Ubuntu: `break=mount` |
| `nomodeset` | leave the graphics card alone, if the screen stays black |

`cat /proc/cmdline` shows afterwards what the running kernel was given.

### The kernel and its helper

GRUB has put two things into memory, the kernel and the *initramfs*. The kernel unpacks itself, sets up memory and processors, and starts its built-in drivers. Now it should mount the root filesystem, and here is our circle again. The driver for this disk is not built in, it is a module, and the module is a file on the disk. The kernel could contain the drivers for all disks in the world, but the root filesystem may also be on an encrypted partition that needs a password, on LVM, or on a server.

The initramfs solves this. It is an archive with a complete little Linux: a shell, some tools and the modules that might be needed. The kernel unpacks it into memory and starts the program `/init` in it:

```console
$ sudo lsinitramfs /boot/initrd.img-$(uname -r) | wc -l
1339
$ sudo lsinitramfs /boot/initrd.img-$(uname -r) | grep -E '^init$|/bin/(sh|mount)$|virtio_blk|ahci|dm-mod'
usr/lib/modules/6.12.122+deb13-amd64/kernel/drivers/ata/acard-ahci.ko.xz
usr/lib/modules/6.12.122+deb13-amd64/kernel/drivers/ata/ahci.ko.xz
usr/lib/modules/6.12.122+deb13-amd64/kernel/drivers/ata/libahci.ko.xz
usr/lib/modules/6.12.122+deb13-amd64/kernel/drivers/block/virtio_blk.ko.xz
usr/lib/modules/6.12.122+deb13-amd64/kernel/drivers/md/dm-mod.ko.xz
init
usr/bin/mount
usr/bin/sh
$ sudo dmesg | grep -E 'unpack rootfs|Run /init|vda: |EXT4-fs \(vda1\): mounted'
[    0.144075] Trying to unpack rootfs image as initramfs...
[    0.258363] Run /init as init process
[    0.304821]  vda: vda1 vda14 vda15
[    1.360341] EXT4-fs (vda1): mounted filesystem f7fa76b9-de47-4ac4-a505-a77ff67a5067 ro with ordered data mode. Quota mode: none.
```

(The numbers in front are seconds since the start of the kernel.) `/init` loads the drivers, asks for the password if there is one, mounts the real root filesystem on a directory, makes this directory the new `/` and starts `/sbin/init` in it. The last two actions are the work of `switch_root`. After that nobody needs the archive any more, and the memory is free again.

Because the initramfs contains *copies*, it becomes old. If you change something that matters early, such as `/etc/crypttab` or a file in `/etc/modprobe.d`, build it again: `sudo update-initramfs -u` on Debian and Ubuntu, `sudo dracut -f` on RHEL and Fedora. There the file is called `initramfs-....img`, and `lsinitrd` lists it.

### Process number 1

```console
$ ls -l /sbin/init
lrwxrwxrwx 1 root root 22 Apr 13  2026 /sbin/init -> ../lib/systemd/systemd
$ ps -p 1 -o pid,comm,args
    PID COMMAND         COMMAND
      1 systemd         /sbin/init
```

The first real process always has the number 1. The kernel starts it as `/sbin/init`, and today this is nearly everywhere a link to *systemd*. It reads its *units*, small files that describe services, mounts and other things, and starts them, as many at the same time as their dependencies allow. (How to write units is described in [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md).)

To know where to go, it needs an aim. A *target* is a unit that does nothing itself, but wants others. `default.target` is the final aim, and on the way there are milestones: `local-fs.target` (all filesystems from `/etc/fstab` are mounted), `sysinit.target` (the basic things such as clock, logging and kernel settings are ready), `basic.target`, and `multi-user.target` (the services run, you can log in).

```console
$ systemctl get-default
graphical.target
$ sudo systemctl set-default multi-user.target
Created symlink '/etc/systemd/system/default.target' → '/usr/lib/systemd/system/multi-user.target'.
```

`graphical.target` is everything in `multi-user.target` plus the login window. `set-default` changes a link and has an effect at the next start. `sudo systemctl isolate multi-user.target` does the opposite: it changes over *now*, stops everything that does not belong to the new target, including your desktop with unsaved documents, and leaves the default alone.

Before systemd there were *runlevels*, numbers with a meaning, and scripts in `/etc/init.d`. You still find them in books, and systemd translates them:

| Runlevel | Target | |
| --- | --- | --- |
| 0 | `poweroff.target` | off |
| 1 | `rescue.target` | one user, for repairs |
| 2, 3, 4 | `multi-user.target` | network and services, text only |
| 5 | `graphical.target` | the same with a desktop |
| 6 | `reboot.target` | restart |

The old command `sudo init 1` still works, and `runlevel` is no longer part of Debian 13. Some distributions have never changed to systemd, for example Alpine, which uses OpenRC.

### What takes so long?

`systemd-analyze` looks at its watch. To have something to find, we install two services that do nothing but sleep, 8 and 4 seconds, and start again:

```console
$ for job in backup-check:8 report:4; do
>     cat <<EOF | sudo tee /etc/systemd/system/${job%:*}.service > /dev/null
> [Service]
> Type=oneshot
> RemainAfterExit=yes
> ExecStart=/bin/sleep ${job#*:}
> [Install]
> WantedBy=multi-user.target
> EOF
>     sudo systemctl enable -q ${job%:*}
> done
$ sudo reboot
$ systemctl is-system-running --wait
running
$ systemd-analyze
Startup finished in 1.279s (kernel) + 9.481s (userspace) = 10.760s
multi-user.target reached after 9.481s in userspace.
$ systemd-analyze blame | head -n 4
8.013s backup-check.service
4.013s report.service
 193ms dev-vda1.device
  89ms apparmor.service
```

`blame` sorts by the time that each unit needed for itself. It is tempting to add these up, or to begin with the one at the top. But look at when they ran:

![Timeline of the start: basic.target, then ssh, report and backup-check start at the same moment, report is ready after 4 seconds, backup-check after 8, and only then multi-user.target is reached](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/system_startup_units.svg)

Both started at the same moment. If you remove `report`, although it took 4 seconds, you win nothing. If you remove `backup-check`, you win 4 seconds and not 8, because then `report` is the last one. The question is which one was the last, for which one it had to wait, and so on. This is the *critical chain*:

```console
$ systemd-analyze critical-chain | tail -n +4 | head -n 4
multi-user.target @9.481s
└─backup-check.service @1.467s +8.013s
  └─basic.target @1.466s
    └─sockets.target @1.466s
```

Read it from the bottom. The number after `@` is the moment at which a service began or a target was reached, `+` is the time it needed. `backup-check` could begin after 1.467 s, when `basic.target` was reached. It took 8.013 s, and 1.467 + 8.013 = 9.480 is when `multi-user.target` was reached. `report` does not appear at all. (These numbers count from the start of systemd, the ones in the figure from the start of the kernel, about 1.3 s earlier.)

At home the culprits have names such as `NetworkManager-wait-online.service`, which waits for the network, or a disk in `/etc/fstab` that does not exist any more. And often the best solution is not to wait: a service with `Type=oneshot` holds up the start until it is finished, and a [timer](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md) can start the same job five minutes later.

### When it does not start

Breaking the start of your own computer to learn how to repair it is not pleasant. We have written a small script, `rehearse`, which starts a copy of the machine inside itself, in an emulator, shows its screen, and throws the copy away afterwards. The first argument is added to the kernel parameters, just as if you had typed it in GRUB after `e`. The other arguments are typed into the copy. (It is in the [setup file](https://github.com/djeada/Linux-Notes/blob/main/examples/system_startup.sh) of this note. It was written for this virtual machine, so read it before you use it anywhere else.)

What happens without an initramfs?

```console
$ rehearse --no-initrd | grep -E "Can't|not syncing: VFS" | head -n 2
[    1.410081] /dev/root: Can't lookup blockdev
[    1.411310] Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(0,0)
```

The kernel has found no driver for the disk, so there are no disks at all, and it gives up. "Unable to mount root fs on unknown-block(0,0)" is a famous message. You see it when a kernel update was interrupted, or after building your own kernel without the driver. The way out: choose the older kernel in the menu, then create the missing file with `sudo update-initramfs -c -k <version>`, and run `sudo update-grub`.

Next we let `root=` point to a partition that does not exist, as after the exchange of a disk:

```console
$ rehearse root=/dev/vda9 'ls /dev/vda*'
Gave up waiting for root file system device.  Common problems:
 - Boot args (cat /proc/cmdline)
   - Check rootdelay= (did the system wait long enough?)
 - Missing modules (cat /proc/modules; ls /dev)
ALERT!  /dev/vda9 does not exist.  Dropping to a shell!
(initramfs) ls /dev/vda*
brw------- 1 0 0 254, 0 /dev/vda
brw------- 1 0 0 254, 1 /dev/vda1
brw------- 1 0 0 254,14 /dev/vda14
brw------- 1 0 0 254,15 /dev/vda15
(initramfs)
```

This time the initramfs is running. It waits half a minute for the disk and then gives you a shell. There you can look which disks are there (`blkid` shows the UUIDs), and with this knowledge correct the `linux` line in GRUB.

The next one happens most often. Somebody adds a backup disk to `/etc/fstab`, and later the disk is unplugged:

```console
$ echo "UUID=0b7e64a5-0000-4000-8000-000000000001 /srv/backup ext4 defaults,x-systemd.device-timeout=8s 0 2" | sudo tee -a /etc/fstab
UUID=0b7e64a5-0000-4000-8000-000000000001 /srv/backup ext4 defaults,x-systemd.device-timeout=8s 0 2
$ rehearse
[ TIME ] Timed out waiting for device dev-d…7e64a5-0000-4000-8000-000000000001.
[DEPEND] Dependency failed for systemd-fsck…7e64a5-0000-4000-8000-000000000001.
[DEPEND] Dependency failed for srv-backup.mount - /srv/backup.
[DEPEND] Dependency failed for local-fs.target - Local File Systems.
You are in emergency mode. After logging in, type "journalctl -xb" to view
system logs, "systemctl reboot" to reboot, or "exit"
to continue bootup.
Cannot open access to console, the root account is locked.
See sulogin(8) man page for more details.
Press Enter to continue.
```

The root filesystem was found, systemd is running, and one missing disk stops everything. A filesystem in `fstab` counts as necessary, so `local-fs.target` fails, and systemd changes to the *emergency mode*. (We have shortened the waiting time. Normally it is 90 seconds, in which a red star wanders over the screen.) If the disk is not so important, say so with `nofail`:

```console
$ sudo sed -i 's/defaults,x-systemd/nofail,x-systemd/' /etc/fstab
$ rehearse
[ TIME ] Timed out waiting for device dev-d…7e64a5-0000-4000-8000-000000000001.
[DEPEND] Dependency failed for systemd-fsck…7e64a5-0000-4000-8000-000000000001.
[DEPEND] Dependency failed for srv-backup.mount - /srv/backup.
Debian GNU/Linux 13 lab ttyS0
lab login:
$ sudo sed -i '$d' /etc/fstab
```

The missing disk is still reported, but nothing waits for it any more, and at the end you can log in.

After changing `fstab`, always try `sudo mount -a` and `sudo findmnt --verify` before you restart. More about this file is in [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md).

Did you notice what the emergency mode said? "Cannot open access to console, the root account is locked." It wants the password of root, and on Debian cloud images and on Ubuntu root has none. So the mode that is meant for repairs lets nobody in. On a computer of your own you can go around this with one more kernel parameter:

```console
$ rehearse 'systemd.unit=emergency.target systemd.setenv=SYSTEMD_SULOGIN_FORCE=1' '' 'findmnt -no OPTIONS /' 'systemctl list-units --type=target --plain --no-legend'
...
You are in emergency mode. After logging in, type "journalctl -xb" to view
system logs, "systemctl reboot" to reboot, or "exit"
to continue bootup.
Press Enter for system maintenance
(or press Control-D to continue):
root@lab:~# findmnt -no OPTIONS /
ro,relatime
root@lab:~# systemctl list-units --type=target --plain --no-legend
emergency.target loaded active active Emergency Mode
root@lab:~#
```

There are two such modes. `emergency.target` starts a shell and nothing else. The root filesystem is read-only, so your first command is `mount -o remount,rw /`. `rescue.target` goes further: it mounts everything in `fstab` and starts the basic services, but no network. Rescue is more comfortable, and it fails if `fstab` is the problem.

### The lost password

Nobody knows the password of root any more. With `init=/bin/bash` the kernel starts a shell as process 1. No systemd, no login, no question:

```console
$ rehearse init=/bin/bash 'mount -o remount,rw /' 'echo root:new-secret | chpasswd' 'passwd -S root' 'exec /sbin/init' root new-secret whoami
bash: cannot set terminal process group (-1): Inappropriate ioctl for device
bash: no job control in this shell
root@(none):/# mount -o remount,rw /
root@(none):/# echo root:new-secret | chpasswd
root@(none):/# passwd -S root
root P 2026-12-28 0 99999 7 -1
root@(none):/# exec /sbin/init
Debian GNU/Linux 13 lab ttyS0
lab login: root
Password:
...
root@lab:~# whoami
root
root@lab:~#
```

(In real life you type `passwd root`, and it asks you twice.) Do not leave this shell with `exit`. It is process 1, and if that ends, the kernel panics, because it cannot live without it. `exec /sbin/init` replaces the shell by systemd, and the start goes on.

In the Red Hat family the documented way uses the initramfs, and there is a trap in it. We tried it in AlmaLinux 10, with `rd.break` at the end of the `linux` line, once with the fourth line and once without:

```text
sh-5.2# mount -o remount,rw /sysroot
sh-5.2# chroot /sysroot
sh-5.2# echo newpass | passwd --stdin root
sh-5.2# touch /.autorelabel
sh-5.2# exit
sh-5.2# exit
```

Without it the computer started, and the new password was refused: `Login incorrect`. SELinux gives every file a label, but in the initramfs it is not active yet, so the new `/etc/shadow` had none, and the login program was not allowed to read it. With `/.autorelabel`, all files get their labels at the next start (which can take minutes on a large disk), the computer restarts once more, and the login works. More in [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md).

This should make you think. Whoever can sit down at your computer needs a minute to become root. A password for GRUB makes it harder, but the disk can still be taken out. Only encryption helps against that ([Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md)).

### Where did it stop?

| The last thing you see | Who was running | What to do |
| --- | --- | --- |
| nothing, beeps, or the logo of the manufacturer | firmware | cables, memory, graphics card; reset the settings of the firmware |
| "No bootable device" | firmware | order of the disks, `efibootmgr`, missing EFI file |
| `grub>` or `grub rescue>` | GRUB | it does not find its files. Start a live system and install GRUB again |
| "Unable to mount root fs" | kernel | older kernel, then a new initramfs |
| a prompt `(initramfs)` or `dracut:/#` | initramfs | wrong `root=`, missing driver, broken disk |
| "Emergency mode" | systemd | `journalctl -xb`, usually `/etc/fstab` |
| login works, but something is missing | services | `systemctl --failed`, `journalctl -u NAME` |
| black screen instead of the desktop | graphics driver | `nomodeset`, or Ctrl+Alt+F3 for a text login |

If nothing helps, start the computer from a USB stick with a live system, mount your root filesystem at `/mnt`, bind `/dev`, `/proc` and `/sys` into it, and go inside with `chroot /mnt`. From there you can reinstall a kernel or GRUB as if the system were running.

If the computer has come up again, look at what happened before. The journal keeps the previous starts:

```console
$ journalctl --list-boots -q | tail -n 2 | awk '{print $1, $3, $4, $5}'
-1 Mon 2026-12-28 09:00:09
0 Mon 2026-12-28 09:00:15
$ sudo journalctl -b -1 -p err -o cat | sort -u | head -n 5
/usr/lib/systemd/system-generators/systemd-ssh-generator failed with exit status 1.
Failed to query local AF_VSOCK CID: Cannot assign requested address
...
```

`-b` is the present start, `-b -1` the one before, `-p err` only errors, `-k` only the kernel. Not every error is a disaster. Our machine complains about a special connection to its host that it does not have, and works well without it. After a panic there may be nothing, because the kernel could not write any more. Then take a photo of the screen.

### Going down, and the first settings

`sudo reboot` and `sudo poweroff` do it at once. On a server with other users it is kinder to announce it:

```console
$ sudo shutdown -r +10 "New kernel, back in two minutes"
Reboot scheduled for Mon 2026-12-28 09:12:56 UTC, use 'shutdown -c' to cancel.
$ sudo shutdown -c
$ uptime -s
2026-12-28 09:00:12
```

`-r` restarts, `-h` switches off, and `-c` cancels. Everybody who is logged in gets the message. `uptime -s` shows since when the computer has been running, which is a quick check that the restart has really happened.

Two settings are worth a look on every new machine, because they appear in every line of the log: its name and its time zone.

```console
$ sudo hostnamectl set-hostname web1
$ sudo timedatectl set-timezone Europe/Berlin
$ timedatectl | grep -E 'Local|Universal|zone'
               Local time: Mon 2026-12-28 10:02:56 CET
           Universal time: Mon 2026-12-28 09:02:56 UTC
                Time zone: Europe/Berlin (CET, +0100)
```

The clock in the computer runs in universal time, and the time zone only changes how it is shown. Servers in several countries are often left at UTC, so that their logs can be compared. If the time itself is wrong, look at the line `System clock synchronized`, because then nobody is asking a time server.

### Exercises

1. A server hangs at every start for 90 seconds and then comes up normally. Which two commands do you try first, and what do you expect?

<details>
<summary>Answer</summary>

`systemd-analyze critical-chain` shows the unit that held up the others, and `sudo journalctl -b -p warning` probably contains "Timed out waiting for device". 90 seconds is the usual limit of systemd. As the start goes on afterwards, it is not a necessary filesystem. Perhaps it is a swap partition that was formatted again and has a new UUID, which `/etc/fstab` does not know yet. A service that never reports that it is ready is given up after 90 seconds as well.
</details>

2. You have changed `/etc/default/grub` and restarted, but `/proc/cmdline` looks as before. Name two possible reasons.

<details>
<summary>Answer</summary>

`update-grub` was forgotten, so `grub.cfg` is still the old one. Or another file wins: Debian also reads `/etc/default/grub.d/*.cfg` after it, and cloud images set their parameters there. In our machine the timeout of 0 comes from such a file.
</details>

3. Predict what the kernel does with `init=/bin/true`, and try it with `rehearse init=/bin/true`.

<details>
<summary>Answer</summary>

`true` is a program that ends at once with success. As process 1 it must not do that. The kernel says "Attempted to kill init! exitcode=0x00000000" and panics, although no error happened.
</details>

4. A colleague wants to save time and removes the initramfs from the boot menu of a server, "because the kernel can do it alone". On which servers is he right?

<details>
<summary>Answer</summary>

Where the driver of the disk and the filesystem of `/` are built into the kernel, and `/` is a plain partition given as `root=/dev/...` or `PARTUUID=`. The kernel itself cannot look for `UUID=`, because that is a property of the filesystem, and it cannot open LUKS or LVM. `grep -E 'CONFIG_(EXT4_FS|VIRTIO_BLK|SATA_AHCI|BLK_DEV_NVME)=' /boot/config-$(uname -r)` shows what is built in (`y`) and what is a module (`m`). In our figure the initramfs needs one second, and that is all there is to win.
</details>

5. After an update your computer shows `grub rescue>`. From a live system you see that the root partition is `/dev/nvme0n1p3` and the EFI partition `/dev/nvme0n1p1`. Write down the commands that install GRUB again.

<details>
<summary>Answer</summary>

`mount /dev/nvme0n1p3 /mnt`, `mount /dev/nvme0n1p1 /mnt/boot/efi`, then `for d in dev proc sys run; do mount --rbind /$d /mnt/$d; done` and `chroot /mnt`. Inside, `grub-install` and `update-grub` on Debian and Ubuntu. On RHEL with UEFI you do not use `grub2-install`, but reinstall the packages: `dnf reinstall shim-x64 grub2-efi-x64`. If `/boot` is a partition of its own, mount it before the EFI partition.
</details>
