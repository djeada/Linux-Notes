## Files and Filesystems

Three files, three commands, and everything looks the same:

```console
$ cat /etc/hostname
lab
$ cat /proc/uptime
6.67 7.74
$ echo "a thought" > /tmp/draft.txt
```

But the first file lies on a disk. The second is on no disk at all: the kernel calculates its content, the seconds since the start of the computer, at the moment you ask. The third was only written to memory and will be gone after a reboot.

This is the central idea of files in Linux. There is one tree of names, which begins at `/`, and different *filesystems* provide its branches. A filesystem is the piece of software that answers questions such as "what is in this directory?" and "give me the first 4096 bytes of that file". How it finds the answer is its own business.

![Five paths go through the same kernel interface to different filesystems, which take the bytes from disks, from memory or from the kernel](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/fs_tree.svg)

The layer in the middle is called *VFS*, the virtual filesystem. A program calls `open` and `read`, and VFS passes the call on to the filesystem that is responsible for this part of the tree. `df -T` shows which one that is:

```console
$ df -hT /etc/hostname /tmp/draft.txt /boot/efi /proc/uptime
Filesystem     Type   Size  Used Avail Use% Mounted on
/dev/vda1      ext4    20G  1.3G   18G   7% /
tmpfs          tmpfs  484M   12K  484M   1% /tmp
/dev/vda15     vfat   124M  8.9M  115M   8% /boot/efi
proc           proc      0     0     0    - /proc
```

In the first half of this note we walk through the tree. In the second half we look under it, at how a filesystem turns a disk into files, and what it does when the power fails.

### Where things are

Almost all distributions put the same things in the same places. The convention is written down in the Filesystem Hierarchy Standard, and `man file-hierarchy` describes what is usual today.

| Directory | What you find there |
| --- | --- |
| `/etc` | the configuration of this computer, as text files |
| `/usr` | programs, libraries and documentation. It belongs to the package manager |
| `/usr/local` | what you install yourself, for example scripts in `/usr/local/bin` |
| `/opt` | large packages from other vendors, each in a directory of its own |
| `/var` | data that programs write while they run: logs in `/var/log`, caches, mail, databases |
| `/home`, `/root` | the personal files of the users, and those of the administrator |
| `/srv` | data that this computer serves to others |
| `/tmp`, `/var/tmp` | temporary files of everybody |
| `/boot` | the kernel and the files of the boot loader |
| `/dev` | devices, such as the disk `/dev/vda` |
| `/proc`, `/sys` | windows into the kernel: processes, settings, hardware |
| `/run` | the state of running services since the start: sockets, process numbers |
| `/mnt`, `/media` | places to attach other disks, by hand or automatically |

The reason behind most of it is that different people own the parts. An update may replace everything in `/usr`, so a script that you put in `/usr/bin` can be overwritten or lead to a conflict. It is safe in `/usr/local/bin`, which no package touches. An update must not simply replace `/etc`, because it holds your decisions. And if you want to know what to save from a server before you install it anew, `/etc`, `/home`, `/srv` and parts of `/var` are the answer, while `/usr` comes back by itself.

Older texts explain that `/bin` and `/sbin` contain the few programs needed to start and repair the system, and `/usr/bin` all the others. This separation has been given up. The old names are links now:

```console
$ ls -ld /bin /sbin /lib
lrwxrwxrwx 1 root root 7 Nov  8 20:20 /bin -> usr/bin
lrwxrwxrwx 1 root root 7 Nov  8 20:20 /lib -> usr/lib
lrwxrwxrwx 1 root root 8 Nov  8 20:20 /sbin -> usr/sbin
```

The two temporary directories differ in how long they keep things. `/var/tmp` survives a reboot. `/tmp` need not. On Debian 13 and Fedora it is a `tmpfs`, a filesystem in memory. In the Red Hat family and on older Debian systems it is a directory on the disk. If a program writes gigabytes to `/tmp`, this difference decides whether it fills the memory or the disk. Debian 13 and AlmaLinux 10 also have a daily job that deletes what has not been used for 10 days in `/tmp` and for 30 days in `/var/tmp`. Never leave anything there that you still need.

`/proc`, `/sys` and `/run` have nothing on a disk. A program such as `ps` or `free` is little more than a reader of `/proc`:

```console
$ stat -c '%n: %s bytes, %F' /proc/cpuinfo
/proc/cpuinfo: 0 bytes, regular empty file
```

Zero bytes, and yet there is text in it. The kernel writes the text only when somebody reads, so it cannot tell the length before.

### Kinds of files

"Everything is a file" means that many things can be opened, read and written by name. The first letter of `ls -l` tells you what you have in front of you:

```console
$ ls -ld /etc/hostname /etc /bin /dev/vda /dev/tty /run/systemd/notify /run/initctl
lrwxrwxrwx  1 root root      7 Nov  8 20:20 /bin -> usr/bin
crw-rw-rw-  1 root tty    5, 0 Dec 28 09:00 /dev/tty
brw-rw----  1 root disk 254, 0 Dec 28 09:00 /dev/vda
drwxr-xr-x 67 root root   4096 Dec 27 13:40 /etc
-rw-r--r--  1 root root      4 Dec 27 13:24 /etc/hostname
prw-------  1 root root      0 Dec 28 09:00 /run/initctl
srwxrwxrwx  1 root root      0 Dec 28 09:00 /run/systemd/notify
```

| Letter | Kind |
| --- | --- |
| `-` | a regular file. For the kernel its content is just bytes |
| `d` | a directory, a list of names |
| `l` | a symbolic link, a pointer to another path |
| `b` | a block device. It is read in blocks at any position, like a disk |
| `c` | a character device. It delivers a stream of bytes, like a terminal or a keyboard |
| `s` | a socket, through which programs talk in both directions |
| `p` | a named pipe, one program writes and another reads |

Hard links do not appear here, because they are ordinary names. See [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md). Devices are the subject of [Hardware](https://github.com/djeada/Linux-Notes/blob/main/notes/hardware.md).

What is *inside* a regular file, only its content can tell. The ending of the name is a hint for people and for desktop programs, and the system ignores it. The command `file` looks at the first bytes:

```console
$ cp /usr/bin/ls photo.jpg
$ file photo.jpg | cut -d, -f1-2
photo.jpg: ELF 64-bit LSB pie executable, x86-64
$ ./photo.jpg /srv
safe
shop
```

Two more things surprise people who come from other systems. Upper and lower case are different, so `Test` and `test` are two files. A name can have up to 255 bytes and contain every character except `/`. And a name that begins with a dot is *hidden*, which only means that `ls` leaves it out unless you add `-a`. Programs keep their settings in such files in your home directory. It is a convention against clutter and protects nothing.

### From a disk to files

Now we go below the tree. A disk knows nothing of names. It is a long row of numbered blocks, and the only things it can do are "read block 65536" and "write block 65536". Everything else is bookkeeping, and `mkfs` ("make filesystem") writes the empty books. Here is a new disk of 1 GB:

```console
$ sudo mkfs.ext4 -L shop /dev/vdb
mke2fs 1.47.2 (1-Jan-2025)
...
Creating filesystem with 262144 4k blocks and 65536 inodes
Filesystem UUID: 73a415f8-a3e1-466f-aa71-14ed2af48ec3
Superblock backups stored on blocks:
        32768, 98304, 163840, 229376

...
Creating journal (8192 blocks): done
...
$ sudo mount /dev/vdb /srv/shop
$ sudo chown ada: /srv/shop
$ cd /srv/shop
```

Be careful with the name of the device. `mkfs` starts new books, and whatever the old ones listed is lost.

The numbers in this output can be checked with a pencil. (We count as the tools do, 1 kB is 1024 bytes.) A block has 4 kB, eight of the sectors of 512 bytes in which the disk itself counts. So 1 GB has $2^{30}/2^{12} = 262{,}144$ of them. To remember which blocks are free, ext4 needs one bit for each. It cuts the disk into *block groups* and gives each group exactly one block for these bits. One block has $4096 \cdot 8 = 32{,}768$ bits, so a group has 32,768 blocks, which is 128 MB, and our disk has 8 groups.

![Map of the disk with eight rows of 128 MB: inode tables at the start, the journal in group 4, a large file in groups 2 to 4, and copies of the superblock in groups 1, 3, 5 and 7](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/fs_layout.svg)

This is the real position of everything on such a disk after we stored a file of 300 MB. The *superblock* at the beginning describes the filesystem as a whole: its size, its block size, its features. Without it, nothing else can be found, so there are copies in the groups 1, 3, 5 and 7. The inodes, 65,536 of them with 256 bytes each, take 16 MB. The orange part is the journal, to which we will come soon. Together with a few smaller tables, the bookkeeping takes 51 MB, 5% of the disk. Another 5% are kept free for root, see [Disk Usage](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_usage.md).

Now we store a file and ask where it went:

```console
$ echo "2 kg apples" > order.txt
$ sync
$ sudo filefrag -v order.txt
Filesystem type is: ef53
File size of order.txt is 12 (1 block of 4096 bytes)
 ext:     logical_offset:        physical_offset: length:   expected: flags:
   0:        0..       0:      65536..     65536:      1:             last,eof
order.txt: 1 extent found
```

Its 12 bytes lie in one block, whose number is in the column `physical_offset`. To be convinced, we go past the filesystem and read this block directly from the disk:

```console
$ block=$(sudo filefrag -v order.txt | awk '$1 == "0:" {print $4 + 0}')
$ sudo dd if=/dev/vdb bs=4096 skip=$block count=1 status=none | head -c 12
2 kg apples
```

There it is. The inode of the file holds a short list of such lines, called *extents*: "from block 0 of the file on, 1 block, beginning at that place on the disk". An extent can describe up to 128 MB, so even the file of 300 MB in the picture needs only a few. Older filesystems noted every block separately. A directory is stored in the same way, except that its blocks contain names and inode numbers. A file can have at most $2^{32}$ blocks, which is 16 TB.

If a disk is nearly full, ext4 finds no long free runs any more and has to scatter a file over many extents. This is *fragmentation*. On a rotating disk it costs time, because the head has to travel. On an SSD it matters much less.

### What a power failure does

When a program writes, the kernel copies the data into memory, says "done", and writes them to the disk later, often only after half a minute. This makes computers fast. It also means that there is always something that exists only in memory. The part of memory with file contents is the *page cache*, and pages that still have to be written are called *dirty*.

Let us pull the plug. The program `xfs_io` can tell a filesystem to stop at once, as if the power had gone (in spite of its name, this works for ext4 too). Of our three files, only the second is brought to the disk with `sync`:

```console
$ echo apples > first.txt
$ echo pears > second.txt
$ sync second.txt
$ echo plums > third.txt
$ cat first.txt second.txt third.txt
apples
pears
plums
$ cd
$ sudo xfs_io -x -c shutdown /srv/shop
$ sudo umount /srv/shop
$ sudo mount /dev/vdb /srv/shop
$ head -v /srv/shop/*.txt
==> /srv/shop/first.txt <==

==> /srv/shop/order.txt <==
2 kg apples

==> /srv/shop/second.txt <==
pears
```

The second file is safe. The third never existed. And the first is there but empty, which is the most confusing of the three. Its *name* had reached the disk together with that of the second file, but its content had not. If you have ever found an empty configuration file after a crash, this was the reason.

So `echo` or `cp` returning without an error does not mean that the data are safe. A program that cares calls `fsync`, as `sync second.txt` did, and waits. To replace a file safely, it writes a new one, calls `fsync`, and then gives the new file the old name. In each moment there is a complete file under this name.

### The journal

There is a second danger in a crash. To create a file, ext4 has to change several places: the bits for used inodes and blocks, the inode, the directory. If the power fails in between, the books contradict each other. A block might be in use and marked as free, and later be given to a second file.

The old filesystem ext2 had to be checked as a whole after every crash. A program compared all inodes with all bitmaps. The bigger the disk, the longer it took. Its successor ext3 brought the *journal*, a small area to which the planned changes are written first, with an end mark. Only then are they made at their places. After a crash there are two cases. If the end mark is there, the changes are repeated from the journal. If it is missing, the entry is ignored, as if nothing had happened. ext4 completes an entry every 5 seconds, or when a program asks for it. Our `sync second.txt` completed the one with the names of the first two files. The entry with `third.txt` was still open. When we mounted the disk again, the kernel reported the recovery:

```console
$ sudo dmesg | grep EXT4 | tail -2 | cut -d']' -f2 | cut -c1-90
 EXT4-fs (vdb): recovery complete
 EXT4-fs (vdb): mounted filesystem 73a415f8-a3e1-466f-aa71-14ed2af48ec3 r/w with ordered d
```

![Time for a full check grows with the number of files to 0.7 seconds, and the journal always takes less than 0.1 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/fs_recovery.svg)

We measured this on a fast virtual disk that lies in memory for the most part. On a real disk with many millions of files, the orange curve goes to minutes or hours, and the blue one stays where it is.

Usually the journal contains only the *metadata*, that is the books and not the contents of files. By default (`data=ordered`), ext4 writes the content of a file before it completes the journal entry that refers to it. Therefore after a crash you may miss the latest data, but you do not find the remains of somebody else's deleted file in yours. The journal protects the filesystem. For your data you still need `fsync`, and for everything else a backup.

Safety has a price. When a program saves a small file with `fsync`, the disk has to write more than the file:

![Bytes written per byte of the file: for files of 4 kB 26 on Btrfs, 9 on ext4 and 3 on XFS and ext2, and close to 1 for all of them at 1 MB](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/fs_cost.svg)

For a file of 4 kB, ext4 wrote 36 kB: one block for the content and about eight for the journal. XFS makes shorter notes. Btrfs, which we meet below, has to write a new branch of its tree. From about 1 MB on, the difference is gone. This is why databases put many small changes into one transaction and one `fsync`. The figure was made with [fs_benchmark.py](https://github.com/djeada/Linux-Notes/blob/main/scripts/fs_benchmark.py). You can start it on your own disk with `python3 fs_benchmark.py DIRECTORY --size 0.004 --files 200`, and it also shows the speed with several workers. We print no speeds here, because in our virtual machine they changed by a factor of two from one run to the next. How to measure them properly is the subject of [Disk I/O](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md).

### When the books are damaged

A journal does not help if the disk itself writes nonsense, or if somebody writes to the wrong device. We destroy the superblock:

```console
$ sudo umount /srv/shop
$ sudo dd if=/dev/zero of=/dev/vdb bs=1024 seek=1 count=1 status=none
$ sudo mount /dev/vdb /srv/shop
mount: /srv/shop: wrong fs type, bad option, bad superblock on /dev/vdb, missing codepage or helper program, or other error.
       dmesg(1) may have more information after failed mount system call.
```

"Wrong fs type, bad option, bad superblock" is the message for nearly everything that can go wrong with `mount`. Here it is the last of the three. The copies help now. With `-n`, `mkfs` only shows what it would do, and so tells us where they are:

```console
$ sudo mkfs.ext4 -n /dev/vdb
...
Superblock backups stored on blocks:
        32768, 98304, 163840, 229376
$ sudo e2fsck -b 32768 -p /dev/vdb
shop was not cleanly unmounted, check forced.
...
shop: 15/65536 files (0.0% non-contiguous), 13021/262144 blocks
$ sudo mount /dev/vdb /srv/shop
$ cat /srv/shop/order.txt
2 kg apples
```

`e2fsck` is the checker for ext2, ext3 and ext4, and `fsck` calls the right one for each type. Two rules belong to it. Never let it repair a mounted filesystem, because then two parties write to the same books. (The root filesystem is checked early in the boot, or from a rescue system.) And if you fear that the disk is dying, copy it first and repair the copy. For XFS the program is `xfs_repair`. `fsck.xfs` exists, but it does nothing, by design.

### Which filesystem?

The installer of your distribution has a default, and it is a good choice: ext4 on Debian and Ubuntu, XFS in the Red Hat family, Btrfs on Fedora Workstation and openSUSE.

| | ext4 | XFS | Btrfs |
| --- | --- | --- | --- |
| after a crash | journal | journal | never overwrites, so the old state is complete |
| grow while in use | yes | yes | yes |
| shrink | yes, unmounted | in practice no | yes, even in use |
| checksums of the content | no | no | yes |
| snapshots, compression, several disks | no | no | yes |
| number of inodes | fixed by `mkfs` | grows as needed | grows as needed |

ext4 is the one with the fewest surprises. XFS comes from the company SGI, was made for large files, and divides the disk into groups that several threads can fill at the same time. That is why it is popular on servers with much parallel work. Btrfs works differently: it never overwrites a block. It writes the changed block to a free place and then switches to the new version (*copy on write*). This makes some things easy that the others cannot do at all.

The first is noticing errors. Disks sometimes return wrong data without an error message. Let us do that to ext4, by changing one character directly on the disk:

```console
$ echo "transfer 100 EUR to Ben" > /srv/shop/bank.txt
$ sudo umount /srv/shop
$ place=$(sudo cat /dev/vdb | tr '\0' '\n' | grep -abo -m1 '100 EUR' | cut -d: -f1)
$ printf 9 | sudo dd of=/dev/vdb bs=1 seek=$place conv=notrunc status=none
$ sudo mount /dev/vdb /srv/shop
$ cat /srv/shop/bank.txt
transfer 900 EUR to Ben
```

ext4 hands out 900 EUR and has no idea. Now the same with Btrfs, which stores a checksum for every block. We give it two disks and ask it to keep everything twice:

```console
$ sudo mkfs.btrfs -q -d raid1 -m raid1 /dev/vdc /dev/vdd
$ sudo mount /dev/vdc /srv/safe
$ sudo chown ada: /srv/safe
$ (echo "transfer 100 EUR to Ben"; yes "nothing else" | head -500) > /srv/safe/bank.txt
$ sudo umount /srv/safe
$ for disk in vdc vdd; do
>   place=$(sudo cat /dev/$disk | tr '\0' '\n' | grep -abo -m1 '100 EUR' | cut -d: -f1)
>   echo "$disk: $place"
> done
vdc: 137756681
vdd: 116785161
$ printf 9 | sudo dd of=/dev/vdd bs=1 seek=$place conv=notrunc status=none
$ sudo mount /dev/vdc /srv/safe
$ sudo btrfs scrub start -B /srv/safe 2>&1 | grep -A3 summary
Error summary:    csum=1
  Corrected:      1
  Uncorrectable:  0
  Unverified:     0
$ head -1 /srv/safe/bank.txt
transfer 100 EUR to Ben
```

A *scrub* reads everything and compares it with the checksums. It found the wrong block and replaced it with the good copy from the other disk. With only one disk, reading the file would have ended with "Input/output error". That is less pleasant than a repaired file, but much better than a wrong amount of money.

The second is *snapshots*. As old blocks are not overwritten, keeping an old version costs nothing but not freeing them:

```console
$ btrfs subvolume create /srv/safe/docs
Create subvolume '/srv/safe/docs'
$ echo "first draft" > /srv/safe/docs/letter
$ sudo btrfs subvolume snapshot -r /srv/safe/docs /srv/safe/docs-monday
Create readonly snapshot of '/srv/safe/docs' in '/srv/safe/docs-monday'
$ echo "everything new" > /srv/safe/docs/letter
$ cat /srv/safe/docs-monday/letter
first draft
```

A snapshot on the same disk is still no backup, as it dies with the disk. And there is a price, which the figure above showed. Databases and images of virtual machines, which change small pieces in the middle of large files, are the weak spot of copy on write. ZFS is built on the same ideas and is popular for storage servers, but its licence keeps it out of the kernel, and you have to install it separately.

Some other names you will meet. *FAT32* (`vfat`) and *exFAT* are for memory sticks and cameras, because every system can read them. They know no owners or permissions, and FAT32 cannot store a file of 4 GB or more. *NTFS* is the filesystem of Windows, which Linux reads and writes with the driver `ntfs3`. *NFS* gets its files from another computer, see [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md). *F2FS* is made for flash memory and used in many phones. *JFS* and *ReiserFS* appear in older books, and ReiserFS was removed from the kernel in version 6.13.

Encryption is usually not the task of the filesystem. LUKS encrypts the whole device below it, see [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md).

The kernel lists those it can handle at the moment. A line with `nodev` needs no disk:

```console
$ grep -E 'proc|tmpfs|ext4|xfs|btrfs' /proc/filesystems
nodev   tmpfs
nodev   proc
nodev   devtmpfs
        ext4
        btrfs
$ sudo modprobe xfs
$ grep -w xfs /proc/filesystems
        xfs
```

XFS was missing at first, only because its module had not been needed yet. `mount` loads it automatically. The tools are a separate matter. For `mkfs.xfs` you install `xfsprogs`, for Btrfs `btrfs-progs`.

### Changing a filesystem

A few properties can be changed later, without losing the files. The label is one of them. `blkid` shows it, with the type and the UUID that `/etc/fstab` needs (see [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md)):

```console
$ sudo e2label /dev/vdb market
$ sudo blkid /dev/vdb
/dev/vdb: LABEL="market" UUID="0923fee1-18af-40a3-ae88-5088de6aa9b8" BLOCK_SIZE="4096" TYPE="ext4"
```

`lsblk -f` lists the same for all disks at once and does not need root. It takes the data from a cache, though, and immediately after such a change it can still show the old label.

The size is another. ext4 can grow while it is in use, and shrink only when it is not mounted:

```console
$ sudo resize2fs /dev/vdb 500M
resize2fs 1.47.2 (1-Jan-2025)
resize2fs: On-line shrinking not supported
Filesystem at /dev/vdb is mounted on /srv/shop; on-line resizing required
$ sudo umount /srv/shop
$ sudo e2fsck -fp /dev/vdb
market: 16/65536 files (0.0% non-contiguous), 13022/262144 blocks
$ sudo resize2fs /dev/vdb 500M
resize2fs 1.47.2 (1-Jan-2025)
Resizing the filesystem on /dev/vdb to 128000 (4k) blocks.
The filesystem on /dev/vdb is now 128000 (4k) blocks long.
$ sudo mount /dev/vdb /srv/shop
```

Without a size, `sudo resize2fs /dev/vdb` takes all the space the device has. It never changes the device itself. If the filesystem is on a partition or a logical volume, that has to grow *before* it and shrink *after* it. The two notes on [partitions](https://github.com/djeada/Linux-Notes/blob/main/notes/partitions.md) and [LVM](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md) show how. XFS grows with `xfs_growfs`, and only while mounted. To make it smaller, you save the files, create it anew and copy them back.

### Exercises

**1.** `/root` and `/` are both called "root". What is each of them, and why is the administrator's home not in `/home`?

<details>
<summary>Answer</summary>

`/` is the top of the tree, the directory that contains all others. `/root` is the home directory of the user root. `/home` is often a separate disk or comes over the network. If it cannot be attached, root must still be able to log in and repair the system, so its home is on the same filesystem as the system.

</details>

**2.** Convert an ext2 filesystem to ext3 without losing the files. What changes?

<details>
<summary>Answer</summary>

Only a journal is added, because that is the whole difference:

```console
$ sudo umount /srv/shop
$ sudo mkfs.ext2 -q -F /dev/vdb
$ sudo tune2fs -O has_journal /dev/vdb
tune2fs 1.47.2 (1-Jan-2025)
Creating journal inode: done
$ sudo blkid -o value -s TYPE /dev/vdb
ext3
```

</details>

**3.** Two shells run the loop below on the same file at the same time. Each adds 1 five hundred times. What do you expect in the file, and why is it less? Repair it with `flock`.

```console
$ cat <<'EOF' > count.sh
> for i in {1..500}; do n=$(cat counter); echo $((n + 1)) > counter; done
> EOF
$ echo 0 > counter
$ bash count.sh & bash count.sh & wait
$ test $(cat counter) -lt 1000 && echo "less than 1000"
less than 1000
```

<details>
<summary>Answer</summary>

One expects 1000. But both shells can read the same number, add 1 and write the same result, and one step is lost. Filesystems allow several programs to read and write the same file, and leave it to them to agree. `flock` runs a command while it holds a lock on a file, and everyone who asks for the same lock waits:

```console
$ cat <<'EOF' > count.sh
> for i in {1..500}; do flock lock bash -c 'n=$(cat counter); echo $((n + 1)) > counter'; done
> EOF
$ echo 0 > counter
$ bash count.sh & bash count.sh & wait
$ cat counter
1000
```

A lock only works among programs that use it. An editor that knows nothing of it can write at any time.

</details>

**4.** How much space does ext4 need to remember the free blocks of a disk of 16 TB, and how many block groups are there?

<details>
<summary>Answer</summary>

A group has 128 MB, so there are $2^{44}/2^{27} = 131{,}072$ groups. Each has one block of 4 kB for the bits, which makes 512 MB. That is one bit for 32,768 bits of data, or 0.003%.

</details>
