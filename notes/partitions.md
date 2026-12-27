## Partitions

You wanted to delete an old partition, typed the wrong number, and the one with the photos is gone. `lsblk` does not show it any more. Is there any hope?

There is, and quite a lot of it. A partition is not a thing on the disk. It is one line in a short list, which says: "from this sector on, so many sectors, for this purpose". The kernel reads the list and gives every line a device of its own, such as `/dev/vdb1`. When you delete a partition, the line goes away, and the photos stay where they are. Write the same line again and everything is back.

This list is called the *partition table*. If you keep in mind that a partition is only two numbers, a start and a length, most of what follows can be guessed.

### A new disk

Our disk has 10 GB and is empty:

```console
$ lsblk /dev/vdb
NAME MAJ:MIN RM SIZE RO TYPE MOUNTPOINTS
vdb  254:16   0  10G  0 disk
```

The classic tool is `fdisk`. You talk to it in single letters. This is a session at a terminal, in which we make a partition of 2 GB for photos and one of 1 GB for swapping. An empty answer accepts the proposal:

```text
$ sudo fdisk /dev/vdb
Command (m for help): g
Created a new GPT disklabel (GUID: 17038FBE-CD86-4B23-B36B-4109866B1B19).

Command (m for help): n
Partition number (1-128, default 1):
First sector (2048-20971486, default 2048):
Last sector, +/-sectors or +/-size{K,M,G,T,P} (2048-20971486, default 20969471): +2G

Created a new partition 1 of type 'Linux filesystem' and of size 2 GiB.

Command (m for help): n
Partition number (2-128, default 2):
First sector (4196352-20971486, default 4196352):
Last sector, +/-sectors or +/-size{K,M,G,T,P} (4196352-20971486, default 20969471): +1G

Created a new partition 2 of type 'Linux filesystem' and of size 1 GiB.

Command (m for help): t
Partition number (1,2, default 2): 2
Partition type or alias (type L to list all): swap

Changed type of partition 'Linux filesystem' to 'Linux swap'.

Command (m for help): w
The partition table has been altered.
```

`g` starts a new list in the modern format, `n` adds a line, `d` deletes one, `t` changes the type, `p` prints everything, and `F` shows the free space. All this happens in memory. Only `w` writes to the disk, and `q` leaves without a trace. So you can try things without danger, and `p` before `w` is a good habit. Do not forget the `+` in `+2G`. Without it, the number means a position on the disk.

`sfdisk` does the same from a script. This is better when you prepare more than one computer, and we use it here because you can copy it:

```console
$ cat <<'EOF' | sudo sfdisk -q /dev/vdb
> label: gpt
> size=2G, type=linux, name=photos
> size=1G, type=swap
> EOF
$ sudo fdisk -l /dev/vdb
Disk /dev/vdb: 10 GiB, 10737418240 bytes, 20971520 sectors
Units: sectors of 1 * 512 = 512 bytes
Sector size (logical/physical): 512 bytes / 512 bytes
I/O size (minimum/optimal): 512 bytes / 512 bytes
Disklabel type: gpt
Disk identifier: 4380F7A8-598B-4089-98F5-7D9C2C2EE4DC

Device       Start     End Sectors Size Type
/dev/vdb1     2048 4196351 4194304   2G Linux filesystem
/dev/vdb2  4196352 6293503 2097152   1G Linux swap
```

There is a third tool, `parted`, which can also show the gaps:

```console
$ sudo parted /dev/vdb print free
Model: Virtio Block Device (virtblk)
Disk /dev/vdb: 10.7GB
Sector size (logical/physical): 512B/512B
Partition Table: gpt
Disk Flags:

Number  Start   End     Size    File system  Name    Flags
        17.4kB  1049kB  1031kB  Free Space
 1      1049kB  2149MB  2147MB               photos
 2      2149MB  3222MB  1074MB                       swap
        3222MB  10.7GB  7515MB  Free Space
```

Its sizes look different because it counts in powers of ten. 2 GiB are 2147 MB.

A partition is still only a piece of raw disk. It needs a filesystem before you can put files on it:

```console
$ sudo mkfs.ext4 -q /dev/vdb1
$ sudo mount /dev/vdb1 /srv/photos
$ echo "summer 2026" | sudo tee /srv/photos/album.txt
summer 2026
```

[Files and Filesystems](https://github.com/djeada/Linux-Notes/blob/main/notes/file_system.md) explains the first step and [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md) the second, also how to make it permanent.

### What the disks are called

The names tell you how a disk is connected. `sd` is for SATA and USB disks (`/dev/sda`, `/dev/sdb`), `vd` for the virtual disks of KVM, `nvme` for fast SSDs, and `mmcblk` for memory cards. `hd` in old books means disks of the 1990s. The number of the partition follows, so `/dev/sdb2` is the second partition of the second disk. If the name of the disk ends with a digit, a `p` separates the two: `/dev/nvme0n1p1` is partition 1 of the disk `nvme0n1`.

The letters are given in the order in which the disks are found, and this can change with the next start. Before you do anything that cannot be undone, look at the size and the model, and use the names that do not change:

```console
$ ls /dev/disk/by-id/ | grep virtio
virtio-lab-disk-1
virtio-lab-disk-1-part1
virtio-lab-disk-1-part2
virtio-lab-disk-2
virtio-lab-disk-3
$ lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS /dev/vdb
NAME   SIZE TYPE FSTYPE MOUNTPOINTS
vdb     10G disk
├─vdb1   2G part ext4   /srv/photos
└─vdb2   1G part
```

### Two kinds of tables

The list has existed in two formats. The older one, *MBR* (master boot record), is from 1983 and sits in the first sector of the disk, together with the code that starts the computer. *GPT* (GUID partition table) belongs to UEFI, the successor of the BIOS, and is what you should use today.

![In an MBR disk the list is in sector 0. In a GPT disk it begins at sector 1 and has a copy in the last 33 sectors](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/part_tables.svg)

The limits of MBR follow from its size. After 446 bytes of code there is room for four entries of 16 bytes and two bytes as a mark, which makes 512, one sector. In each entry, the start and the length are numbers of 32 bits. Let us make an MBR table on another disk and look at the entry of its first partition. The start is at byte 454, the length behind it:

```console
$ cat <<'EOF' | sudo sfdisk -q /dev/vdd
> label: dos
> size=200M, bootable
> size=200M
> size=100M, type=swap
> type=extended
> size=200M
> size=+
> EOF
$ sudo od -A d -t u4 -j 454 -N 8 /dev/vdd
0000454       2048     409600
0000462
```

The largest number of 32 bits is $2^{32} - 1$. With sectors of 512 bytes, a partition ends at the latest after

$$(2^{32} - 1) \cdot 512 = 2{,}199{,}023{,}255{,}040 \text{ bytes},$$

which is 2 TB. What lies behind that cannot be used. Here is a disk of 3 TB. `parted` refuses to make one partition of it in an MBR table, `sfdisk` makes one that is too small, and with GPT it works:

```console
$ sudo parted -s /dev/vdc mklabel msdos mkpart primary 1MiB 100%
Error: partition length of 6442448896 sectors exceeds the msdos-partition-table-imposed maximum of 4294967295
$ echo 'size=+' | sudo sfdisk --label dos /dev/vdc 2>&1 | grep 'new partition'
/dev/vdc1: Created a new partition 1 of type 'Linux' and of size 2 TiB.
$ sudo parted -s /dev/vdc mklabel gpt mkpart data 1MiB 100%
$ lsblk /dev/vdc
NAME   MAJ:MIN RM SIZE RO TYPE MOUNTPOINTS
vdc    254:32   0   3T  0 disk
└─vdc1 254:33   0   3T  0 part
```

`dos` and `msdos` are other names for MBR. They appear in the line "Disklabel type" of `fdisk -l`.

The limit of four partitions was reached early. As a way out, one of the four (and only one) can be an *extended* partition, a container for more, the *logical* ones. The disk that we just made shows how it looks:

```console
$ sudo fdisk -l /dev/vdd | tail -7
Device     Boot   Start     End Sectors  Size Id Type
/dev/vdd1  *       2048  411647  409600  200M 83 Linux
/dev/vdd2        411648  821247  409600  200M 83 Linux
/dev/vdd3        821248 1026047  204800  100M 82 Linux swap / Solaris
/dev/vdd4       1026048 2097151 1071104  523M  5 Extended
/dev/vdd5       1028096 1437695  409600  200M 83 Linux
/dev/vdd6       1439744 2097151  657408  321M 83 Linux
```

The three ordinary ones are called *primary*. Logical partitions always begin with number 5, even if one of the first four is free. If you delete number 4, everything in it goes too. The star marks the *active* partition. Simple boot code from the time of DOS starts the system from there, and GRUB does not care.

GPT knows none of this. It has room for 128 entries, each with a unique number (GUID) and a name, and it uses 64 bits for the positions, enough for 9.4 billion terabytes. It also checks itself with checksums and keeps a copy at the end of the disk. In sector 0 there is still an MBR with one entry that covers the whole disk. This *protective MBR* keeps old programs, which do not know GPT, from taking the disk for an empty one.

### Which partitions does a computer need?

Here is the disk from which our test machine started:

```console
$ lsblk -o NAME,SIZE,PARTTYPENAME,FSTYPE,MOUNTPOINTS /dev/vda
NAME     SIZE PARTTYPENAME        FSTYPE MOUNTPOINTS
vda       20G
├─vda1  19.9G Linux root (x86-64) ext4   /
├─vda14    3M BIOS boot
└─vda15  124M EFI System          vfat   /boot/efi
```

Two small ones are for the start, and everything else is a single filesystem. The *EFI system partition* contains the boot loader for computers with UEFI. It has to be FAT, because the firmware can read nothing else. The *BIOS boot* partition of a few megabytes has no filesystem. GRUB puts its code there when an old BIOS starts from a GPT disk. A normal installation needs only one of the two, and this image has both so that it runs everywhere. See [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md).

Should you split the rest? A partition of its own for `/home` makes it easy to install the system anew without touching your files. On a server, a separate `/var` stops a mad log file from filling the disk of the whole system. Two directories on the same filesystem do not have this protection, whatever their permissions are. But each border you draw today is a guess about tomorrow. One day `/home` is full, and next to it there are 40 GB free in `/var` that you cannot use. If you want borders that can be moved, use [LVM](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md) or, on one filesystem, [quotas](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_usage.md).

A *swap* partition takes pages from memory that are not in use at the moment. It has a signature instead of a filesystem:

```console
$ sudo mkswap -q /dev/vdb2
$ sudo swapon /dev/vdb2
$ sudo swapon --show
NAME      TYPE       SIZE USED PRIO
/dev/vdb2 partition 1024M   0B   -2
```

Today a swap file does the same, and it is easier to change. Many distributions create one, or swap to compressed memory (*zram*).

### Making a partition larger

The photos need more room, and there are 7 GB free at the end of the disk. But between them and our partition lies the swap:

```console
$ sudo growpart /dev/vdb 1
NOCHANGE: partition 1 is size 4194304. it cannot be grown
```

A partition is one piece without gaps, and it can only grow into the free space directly behind it. So the swap has to go first. Then we make the partition longer, and after it the filesystem. The photos stay available all the time:

```console
$ sudo swapoff /dev/vdb2
$ sudo parted -s /dev/vdb rm 2
$ sudo growpart /dev/vdb 1
CHANGED: partition=1 start=2048 old: size=4194304 end=4196351 new: size=20969439 end=20971486
$ df -h /srv/photos
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb1       2.0G  540K  1.8G   1% /srv/photos
$ sudo resize2fs /dev/vdb1
resize2fs 1.47.2 (1-Jan-2025)
Filesystem at /dev/vdb1 is mounted on /srv/photos; on-line resizing required
old_desc_blocks = 1, new_desc_blocks = 2
The filesystem on /dev/vdb1 is now 2621179 (4k) blocks long.
$ df -h /srv/photos
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb1       9.8G  540K  9.4G   1% /srv/photos
```

![Four steps: partition and filesystem of 2 GB with swap behind them, the swap removed, the partition grown to 10 GB, the filesystem grown to 10 GB](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/part_grow.svg)

In the first `df`, the partition (the black frame) is already larger, and ext4 does not know it yet. This is the usual reason when "the disk was enlarged but nothing changed", for example after you gave a virtual machine a bigger disk. XFS needs `xfs_growfs /srv/photos` instead of `resize2fs`.

`growpart` comes in the package `cloud-guest-utils`, on the Red Hat family `cloud-utils-growpart`. In older instructions you are told to delete the partition with `fdisk` and create it again with a new end. This works too, as we know now, but only if the new one begins at *exactly* the same sector. `fdisk` may propose a different one. It also finds the old filesystem and asks if it should remove the signature. The answer is no.

Making a partition smaller goes in the opposite order, first the filesystem, then the partition. If you turn it around, you cut off the end of the filesystem:

```console
$ sudo umount /srv/photos
$ echo ', 5G' | sudo sfdisk -q -N 1 /dev/vdb
$ sudo mount /dev/vdb1 /srv/photos
mount: /srv/photos: wrong fs type, bad option, bad superblock on /dev/vdb1, missing codepage or helper program, or other error.
       dmesg(1) may have more information after failed mount system call.
$ sudo dmesg | tail -1 | cut -d']' -f2
 EXT4-fs (vdb1): bad geometry: block count 2621179 exceeds size of device (1310720 blocks)
```

ext4 notices that 2.6 million blocks do not fit into 1.3 million, and refuses. Nothing is lost yet, because we changed one number and can change it back. Then we do it properly. To be safe, we make the filesystem a little smaller than needed, and at the end let it fill the partition:

```console
$ echo ', +' | sudo sfdisk -q -N 1 /dev/vdb
$ sudo e2fsck -fp /dev/vdb1
/dev/vdb1: 13/655360 files (0.0% non-contiguous), 59952/2621179 blocks
$ sudo resize2fs /dev/vdb1 4G 2>&1 | tail -2
The filesystem on /dev/vdb1 is now 1048576 (4k) blocks long.
$ echo ', 5G' | sudo sfdisk -q -N 1 /dev/vdb
$ sudo resize2fs /dev/vdb1 2>&1 | tail -2
The filesystem on /dev/vdb1 is now 1310720 (4k) blocks long.
$ sudo mount /dev/vdb1 /srv/photos
$ df -h /srv/photos
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb1       4.9G  540K  4.7G   1% /srv/photos
```

A mistake in such a sequence can cost all files, so make a backup before you begin. And if the filesystem is XFS, stop here, because XFS cannot be made smaller.

### The deleted partition

Now to the accident from the beginning. This is the time to do what you should do before every change, save the list:

```console
$ sudo umount /srv/photos
$ sudo sfdisk --dump /dev/vdb | tee table.txt
label: gpt
label-id: 4380F7A8-598B-4089-98F5-7D9C2C2EE4DC
device: /dev/vdb
unit: sectors
first-lba: 2048
last-lba: 20971486
sector-size: 512

/dev/vdb1 : start=        2048, size=    10485760, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, uuid=B8B44086-F940-4490-AA37-706456AD9FB4, name="photos"
$ sudo sfdisk -q --delete /dev/vdb
$ lsblk /dev/vdb
NAME MAJ:MIN RM SIZE RO TYPE MOUNTPOINTS
vdb  254:16   0  10G  0 disk
```

The table is empty, and we write it back from the file:

```console
$ sudo sfdisk -q /dev/vdb < table.txt
Partition #1 contains a ext4 signature.
$ sudo mount /dev/vdb1 /srv/photos
$ cat /srv/photos/album.txt
summer 2026
```

Without such a file, you need to find the start and the length again. The program `testdisk` searches the disk for the beginnings of filesystems and can often restore the table. The important thing is that nobody writes to the disk in the meantime. While the partition is still mounted, `/sys/class/block/vdb1/start` and `size` beside it show both numbers, because the kernel still remembers them.

The table itself can be damaged too, for example by `dd` with the wrong target. GPT has its copy for this case. We overwrite the first one:

```console
$ sudo umount /srv/photos
$ sudo dd if=/dev/zero of=/dev/vdb bs=512 seek=1 count=33 status=none
$ sudo fdisk -l /dev/vdb | tail -2
The primary GPT table is corrupt, but the backup appears OK, so that will be used.
Device     Start      End  Sectors Size Type
/dev/vdb1   2048 10487807 10485760   5G Linux filesystem
```

`fdisk` uses the copy, and `w` in it would write both anew. If sector 0 is gone as well, `fdisk` does not recognise the disk and offers a new, empty table. Do not accept that. `gdisk` finds the copy even then.

```console
$ echo w | sudo fdisk /dev/vdb > /dev/null
The primary GPT table is corrupt, but the backup appears OK, so that will be used.
$ sudo fdisk -l /dev/vdb | head -1
Disk /dev/vdb: 10 GiB, 10737418240 bytes, 20971520 sectors
```

The other side of the coin: deleting partitions does not protect your data from the next owner of the disk. Neither does `wipefs -a`, which removes only the few bytes by which filesystems are recognised. If you give a disk away, overwrite all of it, or better, have it encrypted from the start, see [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md).

### From MBR to GPT

An old disk with MBR can be converted without moving the data, since only the list changes. The tool is `gdisk`, or for scripts its sister `sgdisk`:

```console
$ sudo sgdisk -g /dev/vdd | tail -4
Warning! Secondary partition table overlaps the last partition by
33 blocks!
You will need to delete this partition or resize it in another utility.
Aborting write of new partition table.
```

This is a well-known obstacle. GPT needs the last 33 sectors for the copy of its table, 32 for the 128 entries of 128 bytes and one for the header. Our last partition ends too close to the end of the disk. On a real disk you would first shrink its filesystem, as above. Ours is empty, so we make it smaller right away:

```console
$ echo ', 300M' | sudo sfdisk -q -N 6 /dev/vdd
$ sudo sgdisk -g /dev/vdd | tail -1
The operation has completed successfully.
$ sudo sgdisk -p /dev/vdd | tail -7
Number  Start (sector)    End (sector)  Size       Code  Name
   1            2048          411647   200.0 MiB   8300  Linux filesystem
   2          411648          821247   200.0 MiB   8300  Linux filesystem
   3          821248         1026047   100.0 MiB   8200  Linux swap
   5         1028096         1437695   200.0 MiB   8300  Linux filesystem
   6         1439744         2054143   300.0 MiB   8300  Linux filesystem
```

The extended partition is gone and the logical ones have become ordinary ones. They kept their numbers and, more important, their filesystems with their UUIDs. If the computer starts from this disk with a BIOS, the boot loader needs the small extra partition we saw above, because GPT has taken the place behind sector 0 where GRUB used to hide. The gap in front of the first partition is large enough for it:

```console
$ sudo sgdisk -a 1 -n 7:34:2047 -t 7:ef02 /dev/vdd
The operation has completed successfully.
$ sudo grub-install /dev/vdd
Installing for i386-pc platform.
Installation finished. No error reported.
```

With UEFI, you need an EFI system partition instead. Have a rescue system at hand when you do this to the disk you boot from.

### Why the first partition starts at sector 2048

The table would leave room for a partition from sector 34 on. All tools leave a gap of 2048 sectors, exactly 1 MB. The reason is inside the disk. Most disks still *talk* in sectors of 512 bytes, but they write in larger units, 4 kB or more. If a partition starts at an odd sector, every block of the filesystem lies across two of these units. To change it, the disk must read both, change a part of each, and write both back.

We measured this with a partition on something that can only write whole blocks of 4 kB. A program wrote 1000 blocks at random places:

![Starting at sector 2048, 4 MB are written. Starting at sector 2049, 8 MB are read and 8 MB written](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/part_alignment.svg)

One sector too far, and the disk has four times the work for the same data. Old tools began at sector 63, which gave exactly the same bad result. A start that is divisible by 1 MB fits all common units. You do not have to think about this as long as you accept the proposed start. If a disk comes from an old system, `sudo parted /dev/sdb align-check optimal 1` checks partition 1.

### Exercises

**1.** `lsblk` shows a disk `sda` of 500 GB with `sda1` of 50 GB at `/` and `sda2` of 50 GB at `/home`. Nothing else. What do you know about the other 400 GB, and how can you check it?

<details>
<summary>Answer</summary>

They belong to no partition. `lsblk` does not say so, you can only conclude it from the sizes. `sudo parted /dev/sda print free` or `F` in `fdisk` shows the gaps with their positions. This matters, because `sda1` could not use them. It has `sda2` right behind it.

</details>

**2.** After this command, can you mount `/dev/vdc1`?

```console
$ sudo parted -s /dev/vdc mklabel gpt mkpart data ext4 1MiB 100%
$ sudo mount /dev/vdc1 /mnt
mount: /mnt: wrong fs type, bad option, bad superblock on /dev/vdc1, missing codepage or helper program, or other error.
       dmesg(1) may have more information after failed mount system call.
```

<details>
<summary>Answer</summary>

No. `ext4` is here only a remark in the list, from which `parted` chooses the type of the partition. It does not create a filesystem. That is the job of `mkfs.ext4`. By the way, `mklabel` has replaced the whole table, including all partitions that were there.

</details>

**3.** At the question for the last sector, you answer `+50G`, `-50G`, or `50G`. What is the difference?

<details>
<summary>Answer</summary>

With `+50G`, the partition gets 50 GB from its start. With `-50G`, it reaches so far that 50 GB stay free at the end of the disk. `50G` without a sign is no valid position, and `fdisk` rejects it. A plain number is the number of the last sector.

</details>

**4.** There are disks that also talk in sectors of 4096 bytes. How large can a partition with MBR be on them?

<details>
<summary>Answer</summary>

$2^{32} \cdot 4096$ bytes, which is 16 TB, eight times as much. The limit is in the number of sectors. Some USB cases for large disks used this trick to make them work with old systems. The unpleasant surprise comes when you take the disk out and connect it directly. Then its sectors have 512 bytes, all positions in the table are wrong, and the partition seems to be damaged.

</details>

**5.** You want to change a partition, and the tool says that it is in use. You are sure that you have unmounted it. What else can hold it?

<details>
<summary>Answer</summary>

It may be active as swap (`swapon --show`), or belong to LVM, a RAID or an encrypted device. `lsblk` shows these as branches under the partition. It can also be mounted a second time at another place, which `findmnt /dev/vdb1` shows. The partition of the running system you change from a rescue system.

</details>
