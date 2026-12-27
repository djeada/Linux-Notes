## Logical Volumes (LVM)

The disk with the photos is full. A second disk is empty. With [partitions](https://github.com/djeada/Linux-Notes/blob/main/notes/partitions.md), you are stuck: a partition is one piece of one disk, so it can neither jump over its neighbour nor continue on another disk. You would have to copy everything to a larger disk, and do it again next year.

LVM, the *logical volume manager*, removes this limit with a simple idea. It puts a table between the filesystem and the disks. The filesystem sees one long, continuous device. When it asks for a block, the kernel looks up in the table on which disk and at which place this block really lies. If you want to make the device longer, you add lines to the table. If you want to move the data to another disk, you copy them and change the lines, while the filesystem notices nothing.

### Building a pool

There are three words to learn. A *physical volume* is a disk or a partition that you give to LVM. One or more of them form a *volume group*, a pool of space. From the pool you cut *logical volumes*, which you use like partitions. We have two empty disks of 1 GB:

```console
$ sudo pvcreate /dev/vdb /dev/vdc
  Physical volume "/dev/vdb" successfully created.
  Physical volume "/dev/vdc" successfully created.
$ sudo vgcreate pool /dev/vdb /dev/vdc
  Volume group "pool" successfully created
$ sudo lvcreate -L 600M -n photos pool
  Logical volume "photos" created.
$ sudo lvcreate -L 200M -n mail pool
  Logical volume "mail" created.
```

`pvcreate` writes to the start of the disk, and a partition table or a filesystem that was there is gone. So look twice at the name. Three short commands show the three layers:

```console
$ sudo pvs
  PV         VG   Fmt  Attr PSize    PFree
  /dev/vdb   pool lvm2 a--  1020.00m  220.00m
  /dev/vdc   pool lvm2 a--  1020.00m 1020.00m
$ sudo vgs
  VG   #PV #LV #SN Attr   VSize VFree
  pool   2   2   0 wz--n- 1.99g 1.21g
$ sudo lvs
  LV     VG   Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  mail   pool -wi-a----- 200.00m
  photos pool -wi-a----- 600.00m
```

`PFree` is what is left on each disk, and `VFree` what is left in the pool. This last number is the one you will look at most often. In the attributes of `lvs`, the `a` means active. Once the volume is mounted, an `o` for open stands behind it. For more details there are `pvdisplay`, `vgdisplay` and `lvdisplay`.

A logical volume appears as `/dev/pool/photos`. From here on it is like any other disk:

```console
$ sudo mkfs.ext4 -q /dev/pool/photos
$ sudo mount /dev/pool/photos /srv/photos
$ sudo chown ada: /srv/photos
$ head -c 500M /dev/urandom > /srv/photos/2026.tar
$ df -h /srv/photos
Filesystem               Size  Used Avail Use% Mounted on
/dev/mapper/pool-photos  574M  501M   32M  95% /srv/photos
```

`df` shows a longer name, `/dev/mapper/pool-photos`. Both mean the same. The hyphen separates the pool and the volume, and a hyphen inside a name is written twice. So `ubuntu--vg-ubuntu--lv`, which you see on many Ubuntu servers, is the volume `ubuntu-lv` in the group `ubuntu-vg`.

### When it is full

The photos fill most of their volume, and the pool has room. One command makes the volume longer, and the filesystem in it as well:

```console
$ sudo lvextend -r -L +600M pool/photos
  File system ext4 found on pool/photos mounted at /srv/photos.
  Size of logical volume pool/photos changed from 600.00 MiB (150 extents) to 1.17 GiB (300 extents).
  Extending file system ext4 to 1.17 GiB (1258291200 bytes) on pool/photos...
resize2fs /dev/pool/photos
resize2fs 1.47.2 (1-Jan-2025)
Filesystem at /dev/pool/photos is mounted on /srv/photos; on-line resizing required
old_desc_blocks = 1, new_desc_blocks = 1
The filesystem on /dev/pool/photos is now 307200 (4k) blocks long.

resize2fs done
  Extended file system ext4 on pool/photos.
  Logical volume pool/photos successfully resized.
$ df -h /srv/photos
Filesystem               Size  Used Avail Use% Mounted on
/dev/mapper/pool-photos  1.2G  501M  599M  46% /srv/photos
```

Nobody had to stop working. The `-r` is for the filesystem. Without it, only the device grows, `df` shows the old size, and you have to call `resize2fs` yourself, or `xfs_growfs` for XFS. Note also the `+`. With `-L 600M`, you ask for a *total* of 600 MB.

Now look at where the volume lies:

```console
$ sudo lvs --segments -o lv_name,seg_start_pe,seg_size_pe,seg_pe_ranges pool
  LV     Start SSize PE Ranges
  mail       0    50 /dev/vdb:150-199
  photos     0   150 /dev/vdb:0-149
  photos   150    55 /dev/vdb:200-254
  photos   205    95 /dev/vdc:0-94
```

This is the table of which we spoke. LVM counts in *extents* of 4 MB. The volume `photos` has 300 of them, in three pieces. The first 150 are at the beginning of `/dev/vdb`. Then comes `mail`, which was in the way. The next 55 fill the rest of the disk, and the last 95 are on the other disk.

![The volume photos consists of three pieces, two on the first disk around the volume mail and one on the second disk](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/lvm_map.svg)

Suppose ext4 reads the byte at position 1 GB of the volume. This is extent $1024/4 = 256$. It is in the third piece, which begins at extent 205, so it is extent $256 - 205 = 51$ of `/dev/vdc`, or $51 \cdot 4 = 204$ MB from the start of the area there. The kernel does this little calculation for every access, and it costs practically nothing.

How long can we go on?

```console
$ sudo lvextend -r -L +5G pool/photos
  File system ext4 found on pool/photos mounted at /srv/photos.
  Insufficient free space: 1280 extents needed, but only 160 available
```

5 GB would be 1280 extents, and the pool has only 160 left, 640 MB. It needs another disk:

```console
$ sudo vgextend pool /dev/vdd
  Physical volume "/dev/vdd" successfully created.
  Volume group "pool" successfully extended
$ sudo vgs
  VG   #PV #LV #SN Attr   VSize  VFree
  pool   3   2   0 wz--n- <2.99g 1.62g
```

A pool is not a reserve by itself, somebody has to notice that it runs low. Therefore do not give the whole pool away at the beginning. Make the volumes as large as they have to be now and leave the rest free. Growing takes one command, and shrinking is work.

### Exchanging a disk

The first disk begins to make strange noises. We move its content to the others, take it out of the pool, and could pull it out of the computer, all this while the photos are in use:

```console
$ sudo pvmove /dev/vdb 2>&1 | tail -1
  /dev/vdb: Moved: 100.00%
$ sudo vgreduce pool /dev/vdb
  Removed "/dev/vdb" from volume group "pool"
$ sudo pvremove /dev/vdb
  Labels on physical volume "/dev/vdb" successfully wiped.
$ sudo pvs
  PV         VG   Fmt  Attr PSize    PFree
  /dev/vdc   pool lvm2 a--  1020.00m      0
  /dev/vdd   pool lvm2 a--  1020.00m 640.00m
```

This also is the way to move a server from an old, slow disk to a new one.

### Making a volume smaller

Here the order matters. The filesystem has to become smaller first, or else you cut off its end. With `-r`, `lvreduce` takes care of this, but ext4 cannot shrink while it is mounted:

```console
$ sudo umount /srv/photos
$ sudo lvreduce -r -L 1000M pool/photos
  File system ext4 found on pool/photos.
  File system size (1.17 GiB) is larger than the requested size (1000.00 MiB).
  File system reduce is required using resize2fs.
  File system fsck will be run before reduce.
  Reducing file system ext4 to 1000.00 MiB (1048576000 bytes) on pool/photos...
e2fsck /dev/pool/photos
/dev/pool/photos: 13/76800 files (0.0% non-contiguous), 137416/307200 blocks
e2fsck done
resize2fs /dev/pool/photos 1024000k
resize2fs 1.47.2 (1-Jan-2025)
Resizing the filesystem on /dev/pool/photos to 256000 (4k) blocks.
The filesystem on /dev/pool/photos is now 256000 (4k) blocks long.

resize2fs done
  Reduced file system ext4 on pool/photos.
  Size of logical volume pool/photos changed from 1.17 GiB (300 extents) to 1000.00 MiB (250 extents).
  Logical volume pool/photos successfully resized.
$ sudo mount /dev/pool/photos /srv/photos
$ df -h /srv/photos
Filesystem               Size  Used Avail Use% Mounted on
/dev/mapper/pool-photos  968M  501M  408M  56% /srv/photos
```

Do not cut too close to what is in use. `resize2fs` needs some room to move the blocks and refuses a size that it finds too small, 800 MB in our case, although the photos take only 500. Then nothing is changed, neither the filesystem nor the volume.

By hand these are the steps `e2fsck -f`, `resize2fs` to the new size, and then `lvreduce`. A backup before is not a sign of cowardice. XFS cannot be shrunk. There you save the files, create a smaller volume, and copy them back. This is one more reason to begin small.

### Snapshots

You want to try something risky, an update or a script that renames all photos. A *snapshot* keeps the state of the volume at this moment:

```console
$ echo "good" > /srv/photos/state
$ sudo lvcreate -s -L 100M -n before pool/photos
  Logical volume "before" created.
$ echo "everything broken" > /srv/photos/state
$ sudo lvs
  LV     VG   Attr       LSize    Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  before pool swi-a-s---  100.00m      photos 0.02
  mail   pool -wi-a-----  200.00m
  photos pool owi-aos--- 1000.00m
```

It was created in an instant, although the volume has 1000 MB, and it got only 100 MB of space. This works because at first the snapshot is identical to the original, and so nothing has to be stored. Only when a block of the original is about to change, LVM first saves the old one in the snapshot (*copy on write*). The column `Data%` shows how much of the space is used up.

To go back, *merge* the snapshot into the original. Both must be unmounted, otherwise it happens at the next activation:

```console
$ sudo umount /srv/photos
$ sudo lvconvert --merge pool/before
  Merging of volume pool/before started.
  pool/photos: Merged: 100.00%
$ sudo mount /dev/pool/photos /srv/photos
$ cat /srv/photos/state
good
```

You can also mount a snapshot read-only and make a backup from it. The backup then shows a single moment, although people continue to work. For a snapshot of XFS you need the option `nouuid`, because the original with the same UUID is mounted too.

How large must a snapshot be? As large as the places in the original that change while it exists. It does not matter how often they change:

![New data fill the snapshot of 100 MB until it breaks at 100 percent. Overwriting the same 40 MB again and again stays at 40 percent](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/lvm_snapshot.svg)

If it gets full, it is lost. LVM cannot keep the old state any more and declares it invalid. The original goes on as if nothing had happened:

```console
$ sudo lvcreate -q -s -L 40M -n small pool/photos
  Logical volume "small" created.
$ head -c 60M /dev/urandom > /srv/photos/new.tar; sync
$ sudo lvs -o lv_name,lv_attr,origin,data_percent pool
  LV     Attr       Origin Data%
  mail   -wi-a-----
  photos owi-aos---
  small  swi-I-s--- photos 100.00
$ sudo mount -o ro /dev/pool/small /mnt
mount: /mnt: can't read superblock on /dev/mapper/pool-small.
       dmesg(1) may have more information after failed mount system call.
$ sudo lvremove -y pool/small
  Logical volume "small" successfully removed.
```

The large `I` in the attributes means invalid. If you still need a snapshot that fills up, make it larger with `lvextend -L +100M` in time.

Snapshots also cost speed. For each block that is changed for the first time, the old one must be read and written elsewhere:

![For 100 MB of new data the disk writes 100 MB without a snapshot. With a snapshot it reads 100 MB and writes about 200 MB, but only when a place changes for the first time](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/lvm_cost.svg)

So use them for hours or days, not for months. And they do not replace a backup, because they are on the same disks as the original.

### Promising more than you have

A *thin pool* takes the idea one step further. Its volumes have a size on paper, and take space only when something is written:

```console
$ sudo lvcreate -q --type thin-pool -L 400M -n thin pool
  Thin pool volume with chunk size 64.00 KiB can address at most <15.88 TiB of data.
  Logical volume "thin" created.
$ sudo lvcreate -V 2G --thin-pool thin -n project pool
  WARNING: Sum of all thin volume sizes (2.00 GiB) exceeds the size of thin pool pool/thin and the size of whole volume group (1.99 GiB).
  WARNING: You have not turned on protection against thin pools running out of space.
  WARNING: Set activation/thin_pool_autoextend_threshold below 100 to trigger automatic extension of thin pools before they get full.
  Logical volume "project" created.
$ sudo lvs -o lv_name,lv_size,pool_lv,data_percent pool
  LV      LSize    Pool Data%
  mail     200.00m
  photos  1000.00m
  project    2.00g thin 0.00
  thin     400.00m      0.00
```

There are 2 GB in a pool of 400 MB. This is practical if ten customers each want 100 GB and use 20. Snapshots in a thin pool share their blocks, need no size of their own, and you can have many of them at a much smaller cost. The price is a new kind of accident. When the pool is full, *all* volumes in it get write errors, although `df` in each of them shows plenty of space. We filled a pool through one volume and then wrote 20 MB to a second one, which was 3% full according to `df`. The program ended without an error. Only `sync` reported "No space left on device", and the data were lost. Watch `Data%`, and set `thin_pool_autoextend_threshold` in `/etc/lvm/lvm.conf`, so that the pool grows by itself.

### What if a disk dies?

A pool over several disks has a weak point. If a volume lies on two disks, it needs both. Suppose a disk fails within a year with a probability of 3%. Then both survive with $0.97^2 = 0.941$, and the risk for your data has nearly doubled, from 3% to 5.9%.

The remedy is to store everything twice, on different disks. This is called *RAID 1*, a mirror. Data are lost only if both fail, and with the same numbers this is $0.03^2 = 0.0009$, less than one in a thousand, even if nobody replaces the first one in the meantime. (This assumes that they fail independently. Two disks of the same age from the same box, in the same heat, do so less than one would like.) LVM can do this for single volumes. We make a second pool from two disks and then remove one of them from the running machine:

```console
$ sudo vgcreate -q vault /dev/vdb /dev/vde
  Physical volume "/dev/vdb" successfully created.
  Physical volume "/dev/vde" successfully created.
  Volume group "vault" successfully created
$ sudo lvcreate --type raid1 -m 1 -L 100M -n safe vault
  Logical volume "safe" created.
$ sudo mkfs.ext4 -q /dev/vault/safe
$ sudo mount /dev/vault/safe /srv/safe
$ echo "important" | sudo tee /srv/safe/papers.txt
important
$ until sudo lvs --noheadings -o sync_percent vault/safe | grep -q 100; do sleep 1; done
$ sudo lvs -o lv_name,lv_size,sync_percent,devices vault
  LV   LSize   Cpy%Sync Devices
  safe 100.00m 100.00   safe_rimage_0(0),safe_rimage_1(0)
$ echo 1 | sudo tee /sys/block/vde/device/../remove
1
$ cat /srv/safe/papers.txt
important
$ sudo lvs -o lv_name,sync_percent,lv_health_status vault
  WARNING: Couldn't find device with uuid 5hYMbQ-kCzC-fK87-sm0t-fx1y-mqpE-v9y1Yw.
  WARNING: VG vault is missing PV 5hYMbQ-kCzC-fK87-sm0t-fx1y-mqpE-v9y1Yw (last written to /dev/vde).
  LV   Cpy%Sync Health
  safe 100.00   partial
```

The files are still there. The disk is reported as missing. (The `until` line waits for the first copy. LVM makes it in the background, and before `Cpy%Sync` has reached 100, the second disk cannot replace the first.) We add a new one and let LVM copy the mirror to it:

```console
$ sudo vgextend vault /dev/vdf
  Physical volume "/dev/vdf" successfully created.
...
  Volume group "vault" successfully extended
$ sudo lvconvert -y --repair vault/safe
...
  Faulty devices in vault/safe successfully replaced.
$ sudo vgreduce --removemissing vault
...
  Wrote out consistent volume group vault.
$ until sudo lvs --noheadings -o sync_percent vault/safe | grep -q 100; do sleep 1; done
$ sudo lvs -o lv_name,sync_percent,lv_health_status,devices vault
  LV   Cpy%Sync Health          Devices
  safe 100.00                   safe_rimage_0(0),safe_rimage_1(0)
```

The dots stand for a lot of warnings about the lost disk. Other levels exist: RAID 5 and 6 store checksums instead of a full copy and survive the loss of one or two disks. RAID 0, or *striping*, spreads the blocks over several disks to make large transfers faster, and it survives nothing. With `lvcreate -i 2 -I 64`, a volume is written in stripes of 64 kB to two disks in turn. Many people build the RAID below LVM, with `mdadm` or a hardware controller, and give the result to LVM as one physical volume. Then everything in the pool is protected. The two tools use the same code in the kernel.

A mirror is no backup either. If you delete a file, it is deleted on both disks.

LVM can also use a small fast SSD as a *cache* for a volume on a slow large disk. You add the SSD to the group and connect the two with `lvconvert --type cache --cachevol FAST pool/slow`. `man lvmcache` explains the details.

### Good to know

LVM keeps its table at the start of each disk of a group. That is why you can take the disks to another computer, or start a rescue system, and find everything. If the volumes appear in `lvs` but not in `/dev`, they are not active yet:

```console
$ sudo umount /srv/photos
$ sudo vgchange -an pool
  0 logical volume(s) in volume group "pool" now active
$ ls /dev/pool
ls: cannot access '/dev/pool': No such file or directory
$ sudo vgchange -ay pool
  4 logical volume(s) in volume group "pool" now active
$ ls /dev/pool
mail
photos
project
```

Before every change, LVM also saves the table in `/etc/lvm/archive`. After a wrong `lvremove`, `vgcfgrestore --list pool` shows the older versions. Take the one that says "created *before* executing lvremove" and not simply the newest. `vgcfgrestore -f FILE pool` brings the volume back with its content, as long as nobody has written to the freed space. Then switch it on with `lvchange -ay pool/mail`.

On the Red Hat family, LVM looks only at disks that are listed in `/etc/lvm/devices/system.devices`. `pvcreate` and `vgcreate` add their disks to it. A disk from another computer stays invisible until you name it with `lvmdevices --adddev /dev/sdb`.

In `/etc/fstab` you can use the name `/dev/pool/photos`, which does not change when a disk gets a different letter. A UUID works too, but a snapshot has the same one as its original. See [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md).

To take everything apart, go back in the opposite order: `lvremove`, `vgremove`, `pvremove`.

Is it worth it? For a laptop with one disk and one filesystem, LVM is one more layer that does not do much, except to make encryption and swap convenient. On a server, where nobody knows today what will be needed in two years, it pays off with the first full disk. The EFI system partition always stays an ordinary partition, because the firmware does not understand LVM, and `/boot` usually too. Btrfs and ZFS contain a volume manager of their own, and you do not need both.

### Exercises

**1.** You have no spare disks, but want to practise. Build a pool from two files.

<details>
<summary>Answer</summary>

A loop device makes a file look like a disk:

```console
$ truncate -s 1G disk1.img disk2.img
$ sudo losetup --find --show disk1.img
/dev/loop0
$ sudo losetup --find --show disk2.img
/dev/loop1
$ sudo vgcreate practice /dev/loop0 /dev/loop1
  Physical volume "/dev/loop0" successfully created.
  Physical volume "/dev/loop1" successfully created.
  Volume group "practice" successfully created
$ sudo vgremove practice
  Volume group "practice" successfully removed
$ sudo losetup --detach-all
```

`vgcreate` calls `pvcreate` for new disks by itself. On a computer with snaps, some loop devices are in use already, so take the names that `losetup` prints, and detach only these.

</details>

**2.** `lvextend` says "Insufficient free space: 1280 extents needed, but only 129 available". How much is free, and what can you do?

<details>
<summary>Answer</summary>

$129 \cdot 4 = 516$ MB, if the group uses the usual extents of 4 MB (`vgs -o +vg_extent_size` shows it). You can take these with `lvextend -r -l +100%FREE`, add a disk with `vgextend`, or make another volume smaller, if it is not XFS.

</details>

**3.** A disk of 1 GB gives only 255 extents and not 256. Where is the missing one?

<details>
<summary>Answer</summary>

The first MB of the disk is for LVM itself: a label by which it is recognised, and the table of the group as readable text. What remains is 1023 MB, and only 255 whole extents of 4 MB fit in. You can read the text directly from the disk:

```console
$ sudo head -c 1M /dev/vdc | grep -a -A 3 'photos {' | head -4
photos {
id = "Peda39-8s3M-76yx-8cey-WeXO-KoUL-mn2Pgf"
status = ["READ", "WRITE", "VISIBLE"]
flags = []
```

</details>

**4.** You make a snapshot of 50 MB for a test and write a file with `fallocate -l 200M big` to the original. The snapshot is still nearly empty. Why? And why does it fill when you *delete* a large file and write a new one?

<details>
<summary>Answer</summary>

`fallocate` only reserves blocks and notes them in the metadata. Hardly any block of the disk is changed, so hardly any has to be saved. Deleting is just as cheap at first. But the freed blocks belong to the state that the snapshot has to keep, and as soon as new data are written there, the old content must be saved. LVM knows nothing of files and cannot tell whether a block is still needed.

</details>

**5.** `/home` is full, `/var` has 40 GB too much, and the pool is empty. Both are ext4. What is your plan?

<details>
<summary>Answer</summary>

Shrink `/var` and give the space to `/home`:

```bash
sudo lvreduce -r -L -30G pool/var     # /var must not be mounted
sudo lvextend -r -L +30G pool/home    # can stay mounted
```

`/var` is always in use on a running system, so the first line needs a rescue system or at least a stop of all services. If the space is urgent, look for a new disk instead. This is not a run example, because it needs a machine whose `/var` is on LVM.

</details>
