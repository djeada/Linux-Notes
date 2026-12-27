## Disk Usage

It is Monday morning. The shop takes no orders, nobody can log in properly, and the log ends with "No space left on device". The disk is full. Now you want to know three things, in this order: which filesystem is full, what is filling it, and how you get the shop running without deleting the wrong thing.

Two commands answer the first two questions, and they look at the disk from opposite sides. `df` asks the filesystem how many of its blocks it has given away. `du` walks through the directories and adds up the files that it finds. Most of the time they agree. When they do not, the difference is the most interesting clue you have.

### Which filesystem is full?

```console
$ df -h -x tmpfs -x devtmpfs
Filesystem      Size  Used Avail Use% Mounted on
/dev/vda1        20G  1.6G   18G   9% /
/dev/vda15      124M  8.9M  115M   8% /boot/efi
/dev/vdb        974M  478M  430M  53% /srv/data
```

`df` means *disk free*. There is one line per mounted filesystem, `-h` prints sizes for people, and `-x` leaves out those that live in memory. With a path, you get only the line that matters. `df -h .` asks about the place where you are, and `-T` adds the type of the filesystem.

Our shop has its data on a disk of its own, `/srv/data`, and that is about half full at the moment. Let us fill it, as a mad program would:

```console
$ head -c 2G /dev/zero > shop/logs/debug.log
head: error writing 'standard output': No space left on device
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb        974M  907M  4.0K 100% /srv/data
$ sudo touch /srv/data/root-was-here && echo "root can still write"
root can still write
```

Look at the numbers. Used is smaller than Size, and still nothing is available. This is no mistake. ext4 keeps 5% of the blocks for root, so that the administrator and the system services can go on working when the users have filled everything. A few more megabytes it holds back for its own emergencies:

![Of a disk of 1024 MB, 51 MB are for the bookkeeping of ext4, 906 MB for the files of everybody, 51 MB for root only, and 16 MB ext4 keeps for itself](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/du_reserved.svg)

Therefore `Use%` is not Used divided by Size. It is Used divided by the sum of Used and Avail. On a data disk of 10 TB, the reserve is 500 GB that nobody will ever need. `sudo tune2fs -m 1 /dev/vdb` lowers it to 1%, even while the disk is in use. For the system disk, leave it as it is. XFS and Btrfs have nothing of this kind for root.

If `df -h` shows enough space and you get the error all the same, look at `df -i`. The filesystem may have run out of inodes, see [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md).

### What is filling it?

`du` (*disk usage*) adds up a directory with everything below it. Ask for one level at a time, sort, and follow the largest one:

```console
$ rm shop/logs/debug.log
$ du -xh --max-depth=1 . | sort -h
141M    ./backup
337M    ./shop
477M    .
$ du -sh shop/* | sort -h
12M     shop/cache
46M     shop/images
281M    shop/logs
```

After two steps we have found it, the logs. `-s` gives one sum for each argument, and `sort -h` understands that 900K is less than 2.0M, which `sort -n` does not. On the real system you would begin with `sudo du -xh --max-depth=1 /`. The `sudo` is necessary, because `du` cannot count directories that it may not read. And `-x` keeps it on one filesystem. Without it, `du` also walks through `/proc`, network shares and the other disks, and you get a large number that says nothing.

The sums contain each other. `./shop` is already part of the last line, so do not add them up.

If you want to look around instead of typing, use `ncdu`. It reads the tree once, and then you move through it with the arrow keys, always sorted by size. With `d` you can delete, so `ncdu -r`, which only reads, is a good habit on a server. It is a package of its own, in the Red Hat family from EPEL.

Sometimes a single file is the culprit, and `find` is faster:

```console
$ find /srv/data -xdev -type f -size +50M -printf '%s\t%p\n' | sort -n | numfmt --to=iec
140M /srv/data/backup/old shop.tar
280M /srv/data/shop/logs/access.log
```

### Two sizes of a file

A file has a length, and it occupies blocks. These are different numbers:

```console
$ ls -l shop/cache/session1
-rw-rw-r-- 1 ada ada 100 Dec 28 09:00 shop/cache/session1
$ du -h shop/cache/session1
4.0K    shop/cache/session1
$ du -sh shop/cache
12M     shop/cache
$ du -sh --apparent-size shop/cache
293K    shop/cache
```

A block of 4 kB belongs to one file only. So 100 bytes take 4 kB, and 3000 such files take 12 MB. This is why a directory with many small files needs much more room than its content, and why a copy of it on a filesystem with other blocks has another size. Here are some directories of a fresh Debian system:

![The small files in /etc need 2.6 times their length on the disk, manual pages 1.8 times, and the large programs in /usr/bin almost exactly their length](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/du_sizes.svg)

It also happens the other way round. A *sparse* file has holes, which are read as zeros and need no blocks. Images of virtual machines are often made in this way:

```console
$ truncate -s 10G machine.img
$ ls -lh machine.img
-rw-rw-r-- 1 ada ada 10G Dec 28 09:00 machine.img
$ du -h machine.img
0       machine.img
```

This is a file of 10 GB on a disk of 1 GB. It becomes a problem when somebody copies it with a program that does not know about holes, or when the machine begins to fill them.

### When df and du disagree

Here is another Monday. We follow the largest directories, delete the log, and nothing improves:

```console
$ exec 3< shop/logs/access.log
$ rm machine.img shop/logs/access.log
$ df -h --output=used,avail /srv/data
 Used Avail
 478M  430M
$ du -sh /srv/data
197M    /srv/data
```

`df` counts 280 MB more than `du` can find. The blocks are given away, but there is no name for them. These are the usual reasons:

A deleted file is still open in a program. This is our case, and `sudo lsof +L1` shows which program it is. The note on [inodes](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md) explains why. (Here we ask only about `bash`, because it is our shell that has the file open.) Restart the program, and the space comes back. The next time, empty such a file with `truncate -s 0 access.log` instead of deleting it.

```console
$ sudo lsof -a -c bash +L1 /srv/data
COMMAND PID USER FD   TYPE DEVICE  SIZE/OFF NLINK NODE NAME
bash    739  ada 3r   REG 254,16 293601280     0 3021 /srv/data/shop/logs/access.log (deleted)
$ exec 3<&-
$ df -h --output=used,avail /srv/data
 Used Avail
 198M  710M
```

Files are hidden below a mount point. Somebody wrote to the directory when nothing was mounted there. [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md) shows how to look under it.

`du` was not allowed to read everything, because you forgot `sudo`. Error messages thrown away with `2> /dev/null` make this easy to overlook.

If `du` finds *more* than `df`, you have probably counted other filesystems (use `-x`), or files with several hard links in separate calls. Within one call, `du` counts them once. On Btrfs, copies and snapshots share their blocks, and only `btrfs filesystem usage` knows the truth.

### Making room

First get air to breathe, with something that is safe to remove. These are good candidates on nearly every system:

```console
$ sudo apt-get clean
$ sudo journalctl --disk-usage
Archived and active journals take up 16M in the file system.
$ sudo journalctl -q --vacuum-size=100M
$ sudo apt-get -qq autoremove
```

The first line deletes packages that were downloaded and are already installed (`dnf clean all` on the Red Hat family). The next two show the journal of systemd and limit it. Ours is still far below the 100 MB, so nothing was deleted. Without a limit of your own, it may take 10% of the disk, but not more than 4 GB. The last command removes packages that nothing needs any more, often old kernels. On a computer with Docker, look at `docker system df`. Unused images and build caches easily reach tens of gigabytes, and `docker system prune` removes them.

Then deal with the cause. A log that grows without limit needs rotation, see [Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md). Old text files become much smaller when they are [compressed](https://github.com/djeada/Linux-Notes/blob/main/notes/tar_and_gzip.md). And if the data are simply more than they were, the disk has to grow, which is easy with [LVM](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md).

Do not delete files in `/usr` or `/var/lib` by hand, however large they are. They belong to packages and databases, which will miss them.

### Limits for each user

On a computer with many users, one of them can fill the disk for all. Permissions do not help, because they say who may write and not how much. A *quota* does. ext4 can keep the account itself, if you switch this on while the filesystem is not mounted:

```console
$ sudo mkfs.ext4 -q /dev/vdc
$ sudo tune2fs -O quota /dev/vdc
tune2fs 1.47.2 (1-Jan-2025)
$ sudo mount -o usrquota,grpquota /dev/vdc /srv/home
$ sudo mkdir /srv/home/ben
$ sudo chown ben: /srv/home/ben
$ sudo setquota -u ben 20M 30M 0 0 /srv/home
$ sudo -u ben head -c 25M /dev/zero | sudo -u ben tee /srv/home/ben/a > /dev/null
$ sudo -u ben head -c 25M /dev/zero | sudo -u ben tee /srv/home/ben/b > /dev/null
tee: /srv/home/ben/b: Disk quota exceeded
```

There are two limits. The *soft* limit of 20 MB may be crossed. The first file was written without an error, but from this moment on, Ben has a period of grace, 7 days by default, to clean up. After that, he cannot write any more. The *hard* limit of 30 MB cannot be crossed for a moment, and the second file broke off there. The two zeros are the same limits for the number of files, and zero means none. `repquota` shows the accounts of all users:

```console
$ sudo repquota /srv/home
*** Report for user quotas on device /dev/vdc
Block grace time: 7days; Inode grace time: 7days
                        Block limits                File limits
User            used    soft    hard  grace    used  soft  hard  grace
----------------------------------------------------------------------
root      --      20       0       0              2     0     0
ben       +-   30720   20480   30720  7days       3     0     0
```

The sign `+-` after the name means above the soft limit for space, but not for files. In daily work you use `sudo edquota -u ben`, which opens the limits in an editor, `edquota -g` for groups, and `edquota -t` for the period of grace. Ben himself can ask with `quota`.

In older instructions, the account is kept in the files `aquota.user` and `aquota.group`. Then you add `usrquota,grpquota` to the options in `/etc/fstab`, mount again, count once with `quotacheck -cug /home` and switch on with `quotaon /home`. This still works, but the tools warn that it is deprecated for ext4 and recommend the feature `quota`. XFS always keeps the account itself. It wants the options `uquota` and `gquota`, and has the tool `xfs_quota`. It can also limit a directory instead of a user (*project quota*).

### Not waiting for Monday

A disk rarely fills up in a second. It takes weeks, and the only thing missing was somebody to look. Two measurements are enough for a forecast. If 412 GB were used a week ago and 433 GB are used today, the disk grows by 3 GB per day. With 62 GB left, there are $62/3 \approx 20$ days until the next Monday of this kind.

For one computer, a small script is enough, which says something only if there is something to say:

```console
$ cat <<'EOF' | sudo tee /etc/cron.daily/disk-space > /dev/null
> #!/bin/sh
> df --output=pcent,target -x tmpfs -x devtmpfs | awk '$1 + 0 >= 90 {print "almost full:", $2, $1}'
> EOF
$ sudo chmod +x /etc/cron.daily/disk-space
$ head -c 700M /dev/zero > filler
$ sudo run-parts --test /etc/cron.daily | grep disk
/etc/cron.daily/disk-space
$ sudo /etc/cron.daily/disk-space
almost full: /srv/data 99%
$ rm filler
```

What such a script prints, cron sends by mail, if the computer can send mail. See [Scheduled Tasks](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md). Do not call the file `disk-space.sh`. On Debian and Ubuntu, `run-parts` silently skips names with a dot.

For more than a few computers, you collect the numbers in one place. The usual set is Prometheus with Grafana. On each computer runs a small program, the *node exporter*, which shows its numbers as text at port 9100:

```console
$ curl -s localhost:9100/metrics | grep 'node_filesystem_avail_bytes.*vdb'
node_filesystem_avail_bytes{device="/dev/vdb",device_error="",fstype="ext4",mountpoint="/srv/data"} 7.4358784e+08
```

Prometheus asks for them regularly and stores them, and Grafana draws the curves. In `/etc/prometheus/prometheus.yml`, you list the computers under `scrape_configs`. Because the history is there, an alarm can do the calculation from above by itself. This rule takes the last 6 hours, draws a straight line through them, and warns if it reaches zero within four days:

```console
$ cat <<'EOF' | sudo tee /etc/prometheus/disk.yml > /dev/null
> groups:
>   - name: disk
>     rules:
>       - alert: DiskWillBeFull
>         expr: predict_linear(node_filesystem_avail_bytes{fstype!="tmpfs"}[6h], 4 * 24 * 3600) < 0
>         for: 30m
> EOF
$ promtool check rules /etc/prometheus/disk.yml
Checking /etc/prometheus/disk.yml
  SUCCESS: 1 rules found
```

It is better than a fixed limit such as "less than 10% free". 10% of a large disk may last for years, and a small one can be full in an hour. For Grafana there are ready-made dashboards for the node exporter, the best known has the number 1860.

### Exercises

**1.** Which kinds of files take the most space? Sum up the sizes by the ending of the name.

<details>
<summary>Answer</summary>

```console
$ find /srv/data -xdev -type f -printf '%b %f\n' | awk '{
>     n = split($0, part, "."); kind = n > 1 ? part[n] : "(none)"
>     sum[kind] += $1 / 2048
> } END {for (k in sum) printf "%6.1f MB %s\n", sum[k], k}' | sort -rn
 140.0 MB tar
  45.0 MB jpg
  11.7 MB (none)
```

`%b` is the number of blocks of 512 bytes, so 2048 of them are 1 MB. Many small files without an ending show up here just as a single large one does.

</details>

**2.** You want to know what grew since yesterday. How do you compare two states?

<details>
<summary>Answer</summary>

Save the output of `du` each day and compare:

```console
$ du -xm --max-depth=2 /srv/data | sort -k2 > /tmp/before
$ head -c 60M /dev/urandom > shop/images/film.mp4
$ du -xm --max-depth=2 /srv/data | sort -k2 > /tmp/after
$ join -1 2 -2 2 /tmp/before /tmp/after | awk '$3 > $2 {print "+" $3 - $2 " MB", $1}'
+60 MB /srv/data
+60 MB /srv/data/shop
+60 MB /srv/data/shop/images
```

Without `-h`, because one can calculate only with plain numbers. `join` stumbles over spaces in the names of directories, and there you would need a small program.

</details>

**3.** The system disk is at 100%, and you cannot delete anything, because the shell reports errors when you press Tab. Why does completing a name need space on the disk, and what can you do?

<details>
<summary>Answer</summary>

Bash sometimes creates temporary files, for example for a here-document or for programs that complete names, and this fails when `/tmp` is on the full disk. Set `TMPDIR=/dev/shm` for the moment, which is in memory. `sudo` often works, because root may use the reserve of 5%. `rm` itself needs no space. On Btrfs even deleting needs some, because it never overwrites, and there you empty a file with `truncate` first.

</details>

**4.** `du -sh /home/ada` says 12 GB, `du -sh /home/ben` 9 GB, and `du -sh /home` 16 GB. Is there an error?

<details>
<summary>Answer</summary>

Not necessarily. If both have hard links to the same files, each of the two separate calls counts them, but the common call counts them only once. 12 + 9 − 16 = 5 GB are then shared. A backup made with `rsync --link-dest` always looks like this.

</details>

**5.** A colleague suggests a nightly job, `find /var -mtime +30 -delete`, so that this never happens again. What do you say?

<details>
<summary>Answer</summary>

Please not. Age says nothing about whether a file is needed. In `/var/lib` there are the databases of the package manager and of the services, and many of these files have not changed for months. For temporary files, systemd has a careful mechanism with rules for each directory (`man tmpfiles.d`), and for logs there is `logrotate`. Delete only where you know who creates the files.

</details>
