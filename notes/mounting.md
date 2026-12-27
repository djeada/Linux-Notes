## Mounting

Every night, a script copies your work to an external disk at `/srv/backup`. One night the disk was not connected. The script did not complain. It copied as always, and in the morning the *system* disk was full.

To see how this could happen, you need to know what Linux does with a disk. There are no letters like `C:` and `D:`. There is one tree of directories, and a filesystem becomes visible when it is attached to a directory in this tree. This is called *mounting*, and the directory is the *mount point*. The point of the story is that the mount point is a perfectly ordinary directory, and it is also there when the disk is not.

### The missing disk

Let us repeat that night in small. The disk has a partition `/dev/vdb1` with an ext4 filesystem, but nobody has mounted it:

```console
$ lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS /dev/vdb
NAME   SIZE FSTYPE LABEL  MOUNTPOINTS
vdb      2G
└─vdb1   2G ext4   backup
$ cp -r work /srv/backup/monday
$ df -h /srv/backup
Filesystem      Size  Used Avail Use% Mounted on
/dev/vda1        20G  1.3G   18G   7% /
```

`df` tells the truth: the copy is on `/dev/vda1`, the system disk. Now we mount the backup disk and look again:

```console
$ sudo mount /dev/vdb1 /srv/backup
$ ls /srv/backup
lost+found
$ findmnt /srv/backup
TARGET      SOURCE    FSTYPE OPTIONS
/srv/backup /dev/vdb1 ext4   rw,relatime
```

The directory `monday` has disappeared, and we see the content of the disk (`lost+found` is a directory that every new ext4 has, where `fsck` puts pieces it finds). Nothing was deleted. The filesystem lies on top of the old directory like a sheet of paper and hides it:

![Before mounting, /srv/backup shows the directory on the system disk. After mounting, the same path leads to the other disk, and the old content is hidden](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/mnt_tree.svg)

This makes the story worse. The forgotten copy still takes space, and while the disk is mounted you cannot even see it. If a system disk is fuller than its directories can explain, look under the mount points. You do not have to unmount anything for that. A *bind mount* shows a directory at a second place, without what is mounted in it:

```console
$ mkdir /tmp/under
$ sudo mount --bind / /tmp/under
$ ls /tmp/under/srv/backup
monday
$ sudo rm -r /tmp/under/srv/backup/monday
$ sudo umount /tmp/under
```

And how do you prevent it? The script should ask before it copies. `mountpoint -q /srv/backup || exit 1` is enough. You can also make the empty directory unwritable, even for root, before anything is mounted on it:

```console
$ sudo umount /srv/backup
$ sudo chattr +i /srv/backup
$ sudo cp -r work /srv/backup/monday
cp: cannot create directory '/srv/backup/monday': Operation not permitted
$ sudo mount /dev/vdb1 /srv/backup
$ sudo chown ada: /srv/backup
$ cp -r work /srv/backup/monday
$ ls /srv/backup
lost+found
monday
```

The mark `+i` belongs to the hidden directory. Once the disk is mounted, its own root directory counts, with its own owner and permissions.

### What is mounted where

To mount, you need to know the name of the device. `lsblk -f` lists all disks with their filesystems, labels and UUIDs, whether mounted or not. If a disk has partitions, you mount the partition, not the disk. Instead of the name of the device you can also give the label or the UUID, as in `mount LABEL=backup /srv/backup`. If a newly connected disk does not appear, the last lines of `sudo dmesg` tell what the kernel thinks about it.

`findmnt` shows what is mounted, as a tree. With a path after `-T`, it answers the question that would have saved our system disk, "on which filesystem is this?":

```console
$ findmnt --real
TARGET        SOURCE     FSTYPE OPTIONS
/             /dev/vda1  ext4   rw,relatime,discard,errors=remount-ro
├─/boot/efi   /dev/vda15 vfat   rw,relatime,fmask=0077,dmask=0077,codepage=437,iocharset=ascii,shortname=mixed,utf8,errors=remount-ro
└─/srv/backup /dev/vdb1  ext4   rw,relatime
$ findmnt -T /srv/backup/monday/book.txt
TARGET      SOURCE    FSTYPE OPTIONS
/srv/backup /dev/vdb1 ext4   rw,relatime
```

Without `--real` you also see the filesystems that need no disk, such as `/proc`, `/sys` and `/run`. `mount` without arguments prints the same information as a long, flat list.

### Options

The last column of `findmnt` contains the options. They apply to the whole filesystem, are given after `-o`, and can be changed on the spot with `remount`:

```console
$ sudo mount -o remount,ro /srv/backup
$ touch /srv/backup/new
touch: cannot touch '/srv/backup/new': Read-only file system
$ sudo mount -o remount,rw,noexec /srv/backup
$ printf '#!/bin/sh\necho hello\n' > /srv/backup/hello
$ chmod +x /srv/backup/hello
$ /srv/backup/hello
bash: /srv/backup/hello: Permission denied
$ sh /srv/backup/hello
hello
```

| Option | Effect |
| --- | --- |
| `ro`, `rw` | read only, or read and write |
| `noexec` | programs on this filesystem cannot be started |
| `nosuid` | the set-user-ID bit is ignored, so nobody gets the rights of root through a file |
| `nodev` | device files are ignored |
| `noatime` | the time of the last access is not recorded (the default `relatime` records it about once a day) |

`ro` is right when you want to look at a damaged disk without changing it. There is one exception to know: ext4 finishes what its journal contains even then, and only `ro,noload` keeps it from that. If the root filesystem of a computer in rescue mode is read-only, `mount -o remount,rw /` makes it writable.

`nosuid` and `nodev` are a good idea for every disk that comes from somebody else. A stranger could have prepared a program on it that belongs to root and has the set-user-ID bit. `noexec` helps less than its name promises. As the last command shows, a script still runs if you give it to a shell.

### Memory sticks and disks from Windows

FAT and exFAT are the common language of all systems, and they know neither owners nor permissions. Linux has to make them up. Without further information, everything belongs to the user who mounted, which is root:

```console
$ sudo mkdir /mnt/stick
$ sudo mount /dev/vdc /mnt/stick
$ touch /mnt/stick/photo.jpg
touch: cannot touch '/mnt/stick/photo.jpg': Permission denied
$ sudo chown ada: /mnt/stick
chown: changing ownership of '/mnt/stick': Operation not permitted
```

`chown` cannot work, because there is no place to store the owner. You say it when you mount:

```console
$ sudo umount /mnt/stick
$ sudo mount -o uid=1000,gid=1000,umask=022 /dev/vdc /mnt/stick
$ touch /mnt/stick/photo.jpg
$ ls -l /mnt/stick
total 0
-rwxr-xr-x 1 ada ada 0 Dec 28 09:00 photo.jpg
$ truncate -s 4G /mnt/stick/film.mkv
truncate: failed to truncate '/mnt/stick/film.mkv' at 4294967296 bytes: File too large
```

The last error is a limit of FAT32: a file has to be smaller than 4 GB. exFAT does not have it and is otherwise used in the same way. For NTFS, the kernel has the driver `ntfs3`, which you may have to name with `-t ntfs3`, because the older program `ntfs-3g` is preferred if it is installed. The kernels of the Red Hat family come without `ntfs3`.

On a desktop, all this happens without you. When you plug in a stick, the service *udisks* mounts it below `/media/ada` or `/run/media/ada`, with you as the owner and with `nosuid` and `nodev`. In a terminal you get the same with `udisksctl mount -b /dev/sdb1`, without `sudo`.

### Taking a disk away

A copy to the stick is finished, the prompt is back. Is it safe to pull it out? We copied 40 MB and watched how much had arrived on the disk:

![cp ends after 0.04 seconds, but the last data reach the disk after 38 seconds, or at once when the filesystem is unmounted](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/mnt_written.svg)

`cp` was done after 0.04 seconds, and at that moment most of the photos existed only in memory. The kernel collects what programs write and takes its time to bring it to the disk. In our case the last part arrived after 38 seconds. Whoever pulls the stick before that has a damaged copy. `umount` writes everything that is missing, marks the filesystem as clean, and only then returns. With a slow stick this can take minutes. Wait for it. `sync` writes the data too, but the filesystem stays mounted, and the next program can change it again. So `sync` does not replace `umount`. (The command has no `n` after the `u`.)

Sometimes `umount` refuses:

```console
$ cd /srv/backup/monday
$ sudo umount /srv/backup
umount: /srv/backup: target is busy.
$ lsof /srv/backup
COMMAND PID USER  FD   TYPE DEVICE SIZE/OFF NODE NAME
bash    731  ada cwd    DIR 254,17     4096   13 /srv/backup/monday
lsof    829  ada cwd    DIR 254,17     4096   13 /srv/backup/monday
lsof    830  ada cwd    DIR 254,17     4096   13 /srv/backup/monday
```

Somebody is still using it. An open file is enough, or a shell that stands in one of the directories, like ours. `sudo fuser -vm /srv/backup` gives a similar list, also for programs of other users. The best remedy is to end these programs in a friendly way:

```console
$ cd
$ sudo umount /srv/backup
$ sudo mount /dev/vdb1 /srv/backup
```

There is also `umount -l`, the *lazy* way. It removes the filesystem from the tree at once, and really closes it when the last user is done. You do not see any more when that is, so it does not tell you when you can unplug the disk. `umount -f` is meant for network filesystems whose server does not answer.

### At every start: /etc/fstab

What you mount by hand is gone after a reboot. The permanent mounts are in the file `/etc/fstab`, one per line with six fields:

![The six fields of a line in fstab: source, mount point, type, options, dump and check order](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/mnt_fstab.svg)

The source could be `/dev/vdb1`, but these names are given in the order in which the disks are found. Connect one more disk and `/dev/sdb1` may be a different one. A label or, better, a UUID is written in the filesystem itself and moves with it. The fifth field was for a backup program that hardly anybody uses, and is 0. The sixth is the order in which `fsck` checks the filesystems at the start, 1 for the root, 2 for the others, and 0 for no check.

A mistake in this file can keep the computer from starting, so check it at once. Here is a line with a typing error:

```console
$ sudo blkid /dev/vdb1
/dev/vdb1: LABEL="backup" UUID="5ca1ab1e-0000-4000-8000-000000000001" BLOCK_SIZE="4096" TYPE="ext4" PARTUUID="f1915c59-9fd5-4d40-85ea-268865275177"
$ echo 'UUID=5ca1ab1e-0000-4000-8000-000000000001 /srv/bakup ext4 defaults 0 2' | sudo tee -a /etc/fstab
UUID=5ca1ab1e-0000-4000-8000-000000000001 /srv/bakup ext4 defaults 0 2
$ sudo findmnt --verify
0 parse errors, 1 error, 1 warning
/srv/bakup
   [E] unreachable on boot required target: No such file or directory
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload
```

`findmnt --verify` reads the file and compares it with reality. We correct the line and then mount everything that is in the file and not yet mounted:

```console
$ sudo sed -i 's/bakup/backup/' /etc/fstab
$ sudo umount /srv/backup
$ sudo systemctl daemon-reload
$ sudo mount -a
$ findmnt /srv/backup
TARGET      SOURCE    FSTYPE OPTIONS
/srv/backup /dev/vdb1 ext4   rw,relatime
```

If `mount -a` prints nothing and `findmnt` shows the disk, the line is good. The `daemon-reload` is needed because systemd translates each line into a unit of its own, and it is systemd that mounts them when the computer starts. For our line this unit is called `srv-backup.mount`, and `systemctl status srv-backup.mount` shows what happened to it.

What if the disk is not there at the next start? We tried it with a line for a disk that does not exist. After a while the machine stopped with this message:

```text
[ TIME ] Timed out waiting for device dev-d…ce - /dev/disk/by-label/nosuchdisk.
[DEPEND] Dependency failed for srv-films.mount - /srv/films.
[DEPEND] Dependency failed for local-fs.target - Local File Systems.
...
You are in emergency mode. After logging in, type "journalctl -xb" to view
system logs, "systemctl reboot" to reboot, or "exit"
to continue bootup.

Cannot open access to console, the root account is locked.
See sulogin(8) man page for more details.

Press Enter to continue.
```

systemd takes the file seriously. It waits 90 seconds for the missing disk (we had shortened this to 5 with the option `x-systemd.device-timeout=5s`) and then does not go on, because something might depend on it. The line about the locked account is the nasty part. On Ubuntu, and on a Debian that was installed without a password for root, this account is locked, and then you cannot even log in to repair the file. You need a rescue system, or a boot option. For a server far away, that is a long night. (We copied the message from the console, because nothing else of the machine could be reached any more.)

The option `nofail` prevents this. The disk is mounted if it is there, and if not, the start goes on:

```console
$ echo 'LABEL=nosuchdisk /srv/archive ext4 nofail,x-systemd.device-timeout=5s 0 2' | sudo tee -a /etc/fstab
LABEL=nosuchdisk /srv/archive ext4 nofail,x-systemd.device-timeout=5s 0 2
$ sudo reboot
$ findmnt /srv/backup
TARGET      SOURCE    FSTYPE OPTIONS
/srv/backup /dev/vdb1 ext4   rw,relatime
$ findmnt /srv/archive || echo "no archive, but we are here"
no archive, but we are here
```

Use it for everything that the system does not need in order to run. But remember the story from the beginning, because now you have a mount point that can be empty without anybody telling you.

### Mounting when needed

Some filesystems are needed only now and then, a network share or an archive. With the option `x-systemd.automount`, systemd puts a guard on the mount point. The first access triggers the mount, and after a time without use it is unmounted again:

```console
$ sudo sed -i '/nosuchdisk/d' /etc/fstab
$ echo 'LABEL=films /srv/films ext4 noauto,x-systemd.automount,x-systemd.idle-timeout=5s 0 2' | sudo tee -a /etc/fstab
LABEL=films /srv/films ext4 noauto,x-systemd.automount,x-systemd.idle-timeout=5s 0 2
$ sudo systemctl daemon-reload
$ sudo systemctl start srv-films.automount
$ findmnt -no SOURCE,FSTYPE /srv/films
systemd-1 autofs
$ ls /srv/films
lost+found
$ findmnt -no SOURCE,FSTYPE /srv/films
systemd-1 autofs
/dev/vdd  ext4
$ sleep 12
$ findmnt -no SOURCE,FSTYPE /srv/films
systemd-1 autofs
```

The older program for the same purpose is *autofs*, which you still meet in many networks and in exams. It has a main file that connects a directory with a list, and a list that says what to mount there under which name:

```console
$ echo '/disks /etc/auto.disks --timeout=60' | sudo tee /etc/auto.master.d/disks.autofs
/disks /etc/auto.disks --timeout=60
$ echo 'films -fstype=ext4 :/dev/vdd' | sudo tee /etc/auto.disks
films -fstype=ext4 :/dev/vdd
$ sudo systemctl restart autofs
$ ls /disks/films
lost+found
$ findmnt -no SOURCE,FSTYPE /disks/films
/dev/vdd ext4
```

With names such as `server:/export/&` in the list, one line can serve the home directories of a whole company.

What about mounting a certain stick as soon as it is plugged in, on a computer without a desktop? Many instructions suggest a rule for *udev* that starts a script with `mount` in it. This does not work any more. udev runs such programs in a closed environment that forbids mounting. The rule can ask systemd to do it instead. This one starts the unit that belongs to our line in `fstab`:

```console
$ cat <<'EOF' | sudo tee /etc/udev/rules.d/99-films.rules
> ACTION=="add", ENV{ID_FS_LABEL}=="films", TAG+="systemd", ENV{SYSTEMD_WANTS}+="srv-films.mount"
> EOF
ACTION=="add", ENV{ID_FS_LABEL}=="films", TAG+="systemd", ENV{SYSTEMD_WANTS}+="srv-films.mount"
$ sudo systemctl stop srv-films.automount autofs
$ sudo udevadm control --reload
$ sudo udevadm trigger --action=add /dev/vdd
$ sudo udevadm settle; sleep 1
$ findmnt -no SOURCE,FSTYPE /srv/films
/dev/vdd ext4
```

`udevadm trigger` pretends that the disk was just connected. How rules are written is described in [Hardware](https://github.com/djeada/Linux-Notes/blob/main/notes/hardware.md).

### Not only disks

Everything that a filesystem driver can read can be mounted. An ISO image is a file with the filesystem of a CD in it. `mount` connects it to a *loop device*, which makes a file look like a disk:

```console
$ genisoimage -quiet -R -o work.iso work
$ sudo mkdir /mnt/iso
$ sudo mount work.iso /mnt/iso
mount: /mnt/iso: WARNING: source write-protected, mounted read-only.
$ cat /mnt/iso/book.txt
chapter one
$ findmnt /mnt/iso
TARGET   SOURCE     FSTYPE  OPTIONS
/mnt/iso /dev/loop0 iso9660 ro,relatime,nojoliet,check=s,map=n,blocksize=2048,iocharset=utf8
```

In older texts you find `mount -o loop`, which today is added by itself. The same trick gives you a disk for experiments, as in the first exercise.

A bind mount, as we used it above, shows an existing directory at a second place. Containers get their directories in this way, and a program that is locked in a part of the tree can be given one directory from outside. A *tmpfs* lives in memory and takes a maximal size:

```console
$ sudo mkdir /mnt/logs /mnt/ram
$ sudo mount --bind /var/log /mnt/logs
$ sudo mount -t tmpfs -o size=50M tmpfs /mnt/ram
$ df -h /mnt/logs /mnt/ram
Filesystem      Size  Used Avail Use% Mounted on
/dev/vda1        20G  1.3G   18G   7% /mnt/logs
tmpfs            50M     0   50M   0% /mnt/ram
```

Directories of other computers are mounted with `mount -t nfs server:/export/data /mnt/data`, see [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md), and shares of Windows and Samba with the type `cifs`. For this one you need the package `cifs-utils`. We have not run it here, for lack of a Windows server:

```bash
sudo mount -t cifs //server/share /mnt/share -o username=ada,uid=1000
```

It asks for the password. For `/etc/fstab`, put it in a file that only root can read, and use the option `credentials=/root/.smb`, because everybody can read `fstab`.

### Exercises

**1.** Practise without a second disk. Make a file of 100 MB, a filesystem in it, and mount it.

<details>
<summary>Answer</summary>

```console
$ truncate -s 100M disk.img
$ /usr/sbin/mkfs.ext4 -q disk.img
$ sudo mkdir /mnt/practice
$ sudo mount disk.img /mnt/practice
$ df -h /mnt/practice
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       89M   46K   82M   1% /mnt/practice
$ sudo umount /mnt/practice
```

You need no `sudo` for `mkfs`, because the file is yours. (Debian does not look in `/usr/sbin` for ordinary users, so the full path is necessary there.) Everything in this note can be tried in this way without danger for your real disks. The images of virtual machines work on the same principle.

</details>

**2.** You mount a second filesystem on `/srv/backup`, although one is mounted there already. Is this allowed, and what do you see?

<details>
<summary>Answer</summary>

It is allowed. The new one lies on top and hides the first, as the first hides the directory. `findmnt /srv/backup` shows both. `umount /srv/backup` takes off the upper sheet, and the lower one is visible again. This happens by accident if you run a `mount` command twice with different disks, and it explains why sometimes something is still there after `umount`.

</details>

**3.** A user without root rights should be able to mount the stick at `/mnt/stick`, and nothing else. How?

<details>
<summary>Answer</summary>

With the option `user` in `/etc/fstab`:

```console
$ echo 'UUID=5A1A-DBED /mnt/stick vfat noauto,user 0 0' | sudo tee -a /etc/fstab
UUID=5A1A-DBED /mnt/stick vfat noauto,user 0 0
$ mount /mnt/stick
$ findmnt -no OPTIONS /mnt/stick | tr ',' '\n' | grep -E 'no|uid'
nosuid
nodev
noexec
uid=1000
$ umount /mnt/stick
```

The user gives only the mount point, and all the rest comes from the file. `noauto` keeps the stick from being expected at the start. With `user`, the options `noexec`, `nosuid` and `nodev` are switched on automatically, and FAT gives the files to the person who mounted. An ordinary `mount /dev/vdc /mnt/stick` would still be refused.

</details>

**4.** On a server, `/data` should be on a disk. After a reboot, `ls /data` is empty, and no error was reported. Name three possible reasons and how you tell them apart.

<details>
<summary>Answer</summary>

`findmnt /data` tells first whether something is mounted. If not, the line may be missing in `/etc/fstab`, because somebody mounted by hand and forgot it. Or the line has `nofail` and the disk was not found, which `systemctl status data.mount` and `lsblk -f` show. If something *is* mounted, it may be the wrong one, for example because the line says `/dev/sdb1` and the letters have changed. Compare the size and the UUID.

</details>

**5.** Why can you not unmount `/`, and what happens to it when the computer is switched off?

<details>
<summary>Answer</summary>

It is always in use: every running program comes from there. At shutdown, systemd ends all services and unmounts the other filesystems. Then it mounts the root filesystem read-only with `remount`, which writes everything that is pending and marks it as clean. This is the reason to shut a computer down properly instead of cutting the power.

</details>
