## Disk I/O Analysis

The processors are idle, there is enough memory, and still every click takes seconds. In a case like this the programs are usually waiting for a disk. But "the disk is slow" is not yet an answer. Is it broken? Is it simply too much work? Who produces the work, and does it have to be done now?

A disk can be described by surprisingly few numbers: how long one request takes, how many it can work on at the same time, and how many arrive. This note explains these numbers, shows where to read them, and then looks for the culprit. For the experiments we need a disk that behaves the same every time. Our virtual machine has two imitated ones (the [setup file](https://github.com/djeada/Linux-Notes/blob/main/examples/disk_io_analysis.sh) shows how):

- `/dev/slow` handles one request at a time and needs 5 ms for each, like a good hard disk. It is mounted at `/srv/data`.
- `/dev/fast` handles up to 32 at the same time and needs 0.1 ms for each, like a simple SSD.

### Does it reach the disk at all?

We write a file of 100 MB to the slow disk:

```console
$ cd /srv/data
$ time dd if=/dev/urandom of=film bs=1M count=100
100+0 records in
100+0 records out
104857600 bytes (105 MB, 100 MiB) copied, 0.179122 s, 585 MB/s

real    0m0.191s
user    0m0.000s
sys     0m0.180s
$ grep '^Dirty' /proc/meminfo
Dirty:            106016 kB
$ time sync
real    0m4.361s
user    0m0.001s
sys     0m0.000s
```

A fraction of a second, and `dd` says it is done. It is not. The data is only in memory, in the *page cache*, and marked as *dirty*, which means that it still has to be written. `sync` waits until this has happened, and that took more than ten times as long. Reading works in the same way:

```console
$ echo 3 | sudo tee /proc/sys/vm/drop_caches
3
$ time cat film > /dev/null
real    0m6.137s
user    0m0.000s
sys     0m0.061s
$ time cat film > /dev/null
real    0m0.008s
user    0m0.000s
sys     0m0.009s
```

The first line empties the cache. (Do this only for experiments. On a server it makes everything slow for a while.) After that the first `cat` really has to go to the disk, and the second one finds everything in memory. So before you measure anything, ask whether you measure the disk or the memory. The kernel uses all free memory for this cache, and it is the best cure for a slow disk that exists.

For writing the cache has a price. By default data stays in memory for up to 30 seconds before the kernel writes it. If the power fails in between, it is gone. A program that cannot accept this calls `fsync`, and gets the answer only when the data is on the disk. Here is a shop that notes 100 orders:

```console
$ cat > orders.py <<'EOF'
> import os, sys, time
> start = time.time()
> with open("orders.txt", "w") as file:
>     for number in range(100):
>         print("order", number, file=file, flush=True)
>         if "safe" in sys.argv:
>             os.fsync(file.fileno())
> print(f"{time.time() - start:.3f} s for 100 orders")
> EOF
$ python3 orders.py
0.000 s for 100 orders
$ python3 orders.py safe
1.528 s for 100 orders
```

The second run is slower by a factor of more than a thousand. Each order costs about 15 ms, three requests of 5 ms: the line itself and two for the journal of the filesystem ([Files and Filesystems](https://github.com/djeada/Linux-Notes/blob/main/notes/file_system.md) explains it). This is why databases are so sensitive to slow disks, and why they put many changes into one transaction.

### Three numbers

*Latency* is the time for one request. *IOPS* is the number of requests per second. *Throughput* is the number of bytes per second. People often name only one of them, usually the largest. We ask the slow disk for blocks at random places, in three sizes. `fio` is a program that produces such load, and `--direct=1` goes past the page cache:

```console
$ fio --name=t --filename=film --rw=randread --bs=4k --direct=1 --runtime=2 --time_based | grep IOPS
  read: IOPS=197, BW=791KiB/s (810kB/s)(1584KiB/2002msec)
$ fio --name=t --filename=film --rw=randread --bs=64k --direct=1 --runtime=2 --time_based | grep IOPS
  read: IOPS=196, BW=12.3MiB/s (12.9MB/s)(24.6MiB/2005msec)
$ fio --name=t --filename=film --rw=randread --bs=1M --direct=1 --runtime=2 --time_based | grep IOPS
  read: IOPS=21, BW=21.8MiB/s (22.9MB/s)(44.0MiB/2015msec)
```

With 4 KiB and 64 KiB there are about 200 requests per second, which is one every 5 ms. The larger blocks bring sixteen times as many bytes in the same time. At 1 MiB the number falls, because the kernel cuts such a block into pieces that this disk can take.

A real disk adds the time for the transfer. If a request takes *t* before the first byte comes and the disk then delivers *B* bytes per second, a block of *s* bytes needs

$$T = t + \frac{s}{B}$$

With this formula and rounded typical values we can calculate how long it takes to read one gigabyte, once in one piece and once in 250 000 blocks of 4 kB from random places, one after the other:

| | *t* | *B* | in one piece | in random blocks |
| --- | --- | --- | --- | --- |
| hard disk | 8 ms | 200 MB/s | 5 s | 33 min |
| SSD at the SATA port | 0.1 ms | 550 MB/s | 1.8 s | 27 s |
| NVMe SSD | 0.05 ms | 5000 MB/s | 0.2 s | 13 s |

The same disk, the same amount of data, and a factor of four hundred. On a hard disk a head has to move to the right track and then wait until the right place comes around. An SSD has no head, but it also has to start a new request each time. So a backup that reads files from beginning to end is easy work even for an old disk, and a database that looks up single rows is hard work. In our slow disk only the first part of the formula counts, which makes the effect very visible with small files:

```console
$ mkdir many
$ for i in $(seq 1000); do echo "$i" > many/$i; done
$ sync
$ echo 3 | sudo tee /proc/sys/vm/drop_caches
3
$ time cat many/* > /dev/null
real    0m5.120s
user    0m0.000s
sys     0m0.071s
```

These thousand files contain 4 kB of text altogether, and reading them took about as long as the film with its 100 MB. A thousand files are at least a thousand requests. Compilers, package managers and mail servers live with this every day. It helps to put the files into one archive, or to buy an SSD.

### The queue

What happens if several programs want something at the same time? We let `fio` keep 1, 2, 4 and up to 128 requests on their way, and count:

![Requests per second and time per request against the number of requests in flight. The fast disk rises to about 200 000 per second at 32 and then stays. The slow disk stays at 200 per second, and the time per request grows from 5 ms to about 500 ms](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/disk_io_analysis_queue.svg)

The fast disk can work on 32 requests at once. Up to that point more requests mean more work done, and nobody has to wait longer. After that the additional ones only stand in line. The slow disk is at its limit with the first request. Whatever we add makes the waiting longer and nothing else.

The two diagrams belong together. If *L* requests are on their way, and *X* are finished per second, each of them takes

$$W = \frac{L}{X}$$

This is *Little's law*, and it holds for every queue, also in a supermarket. For the slow disk with 8 requests: 8 / 197 = 0.041 s, and 40 ms is what `fio` measured. It is useful in both directions. If somebody promises you a disk with "one million IOPS", ask for the queue. With one program that asks for one block after the other, *L* is 1, and a latency of 0.05 ms gives 20 000.

### Reading iostat

Now we let a program with 8 requests at a time work on the slow disk, and look at it from outside. `iostat` is in the package `sysstat`. It prints more than 20 columns, and we choose a few with `awk`:

```console
$ fio --name=db --filename=film --rw=randread --bs=4k --direct=1 --runtime=25 --time_based --ioengine=libaio --iodepth=8 > /dev/null &
$ sleep 2
$ iostat -dxy 1 1 slow | awk 'NF > 9 {print $1, $2, $3, $6, $7, $(NF-1), $NF}' | column -t
Device  r/s     rkB/s   r_await  rareq-sz  aqu-sz  %util
slow    199.00  796.00  5.02     4.00      1.00    99.60
```

| Column | Meaning |
| --- | --- |
| `r/s`, `w/s` | requests per second, for reading and writing |
| `rkB/s`, `wkB/s` | kilobytes per second |
| `r_await`, `w_await` | milliseconds per request, with the time in the queue (`await` in older versions, for both together) |
| `rareq-sz`, `wareq-sz` | average size of a request in kB |
| `aqu-sz` | average number of requests in the queue and at the disk |
| `%util` | share of the time in which at least one request was on its way |

The size tells you what kind of work it is. 800 kB/s with 200 requests per second makes 4 kB per request, so these are small random reads. A backup would show a few hundred requests and a hundred times as many bytes. The time per request tells you whether anybody suffers. 5 ms are normal for a hard disk, and suspicious for an SSD.

One number does not seem to fit. The program keeps 8 requests on their way, so by Little's law each of them takes 8 / 199 = 0.040 s, and not 5 ms. `iostat` counts from the moment in which a request gets a place in the queue of the disk, and it matters how many places there are:

```console
$ cat /sys/block/slow/queue/nr_requests
1
```

The other seven are waiting in front of the door, where `iostat` does not see them. Real disks have many more places, and there the waiting is part of `r_await`. But the rule remains: what the program feels can be worse than what the disk reports. Only the program itself, or a tool such as `fio`, knows the whole time.

Usually you type `iostat -xz 1` and watch. `-z` hides the disks that do nothing. Ignore the first block of numbers. It shows the average since the start of the computer, and only the next ones show the present (`-y` leaves the first one out).

`%util` misleads people more than any other column. We give the fast disk one request at a time, and then 32:

```console
$ wait
$ fio --name=t --filename=/dev/fast --rw=randread --bs=4k --direct=1 --runtime=4 --time_based --ioengine=libaio --iodepth=1 > /dev/null 2>&1 &
$ sleep 1
$ iostat -dxy 1 1 fast | awk 'NF > 9 {print $1, $2, $6, $NF}' | column -t
Device  r/s      r_await  %util
fast    9515.00  0.10     95.20
$ wait
$ fio --name=t --filename=/dev/fast --rw=randread --bs=4k --direct=1 --runtime=4 --time_based --ioengine=libaio --iodepth=32 > /dev/null 2>&1 &
$ sleep 1
$ iostat -dxy 1 1 fast | awk 'NF > 9 {print $1, $2, $6, $NF}' | column -t
Device  r/s        r_await  %util
fast    228354.00  0.10     97.20
$ wait
```

Both times the disk is "busy" nearly all the time, and the second time it does more than twenty times as much. For a disk that does one thing at a time, 100 % means that it is full. For SSDs and for RAID it only means that there was always something to do. There the time per request is the better witness: if it rises when the load rises, the limit is reached.

### Who is it?

`iotop` lists the programs, and `-o` only those that are doing something at the moment. (Without the other options it fills the screen and refreshes itself like `top`.) `pidstat -d` from `sysstat` does the same as a simple list:

```console
$ fio --name=db --filename=film --rw=randread --bs=4k --direct=1 --runtime=20 --time_based > /dev/null &
$ sleep 1
$ sudo iotop -boqqqn 2 -d 1 | grep fio | tail -n 1 | cut -c 1-90
    862 be/4 ada       793.98 K/s    0.00 B/s  0.00 % 99.51 % fio --name=db --filename=fil
$ pidstat -d 1 1 | grep -E '^Average.*(UID|fio)'
Average:      UID       PID   kB_rd/s   kB_wr/s kB_ccwr/s iodelay  Command
Average:     1000       862    792.00      0.00      0.00      99  fio
$ ps -eo pid,stat,wchan:22,comm | awk '$2 ~ /^D/'
    862 Ds   iomap_dio_rw           fio
```

The column before the command in `iotop` is the share of time in which the program waits for the disk. If you see `?unavailable?` there, the kernel is not counting. This has been so by default since Linux 5.14. Switch it on with `sudo sysctl kernel.task_delayacct=1`. It works for programs that start afterwards.

`ps` shows the same program in state `D`: it waits in the kernel and cannot even be killed. For a moment this is normal. [Task-State Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/task_state_analysis.md) tells what to do if it stays like this.

Sometimes neither tool names the culprit. Data that was written into the page cache is brought to the disk later, by a worker of the kernel, `kworker/...`. Then look for the program that fills the cache, with `pidstat -d` (`kB_wr/s`) or in `/proc/<pid>/io`. And if the problem was last night, `sar -d` shows the disks in the past, provided that `sysstat` was collecting ([Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md)).

### The strange number called iowait

`top`, `vmstat` and `iostat` show a value `wa` or `%iowait`. Our reader is still running:

```console
$ iostat -c -y 1 1 | grep -A 1 iowait
avg-cpu:  %user   %nice %system %iowait  %steal   %idle
           0.00    0.00    0.50   49.75    0.00   49.75
```

Our machine has two CPUs, and one of them seems to be busy with waiting. Now we start two endless loops as well. The reader goes on reading as before:

```console
$ timeout 4 sh -c 'while :; do :; done' &
$ timeout 4 sh -c 'while :; do :; done' &
$ sleep 1
$ iostat -c -y 1 1 | grep -A 1 iowait
avg-cpu:  %user   %nice %system %iowait  %steal   %idle
         100.00    0.00    0.00    0.00    0.00    0.00
$ iostat -dxy 1 1 slow | awk 'NF > 9 {print $1, $2, $6, $NF}' | column -t
Device  r/s     r_await  %util
slow    200.00  5.00     100.00
```

The iowait has disappeared, and the disk has exactly as much to do as before. The value does not measure disks. It is *idle time* of a CPU during which some request of that CPU was still open. If the CPU finds other work, it is no longer idle, and the value drops. On a machine with 64 CPUs one waiting program moves it by 1.5 %. So a high iowait is a hint, and a low one proves nothing.

`vmstat 1` helps to tell the cases apart. The column `b` counts tasks that wait for a disk, and `bi` and `bo` are kilobytes read and written per second. `si` and `so` are the part of it that belongs to the swap. If these two stay high, the disk is only the victim: there is not enough memory, and a faster disk would hide the problem at best.

### Letting somebody go first

Every night a backup runs, and everybody who still works complains. The backup needs the disk, but it is in no hurry. Can it step aside?

Between the filesystem and the disk there is a *scheduler*, which decides which request comes next. It became famous with hard disks. Suppose the head stands on track 20, and there are requests for the tracks 10, 22, 20, 35, 2 and 40. In the order of arrival the head runs back and forth. If it works like an elevator, first all the way up and then all the way down, it needs about half the distance:

![In order of arrival the head crosses 110 tracks, as an elevator 58](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/disk_io_analysis_elevator.svg)

Today the kernel has several to choose from, and the active one is in brackets:

```console
$ wait
$ sudo modprobe bfq
$ echo mq-deadline | sudo tee /sys/block/slow/queue/scheduler
mq-deadline
$ cat /sys/block/slow/queue/scheduler
none bfq [mq-deadline]
$ cat /sys/block/slow/queue/iosched/read_expire
500
```

`none` passes everything on as it comes, which is right for fast SSDs, because they sort by themselves. `mq-deadline`, the usual choice for hard disks, sorts by place, but takes a read out of turn when it has waited for 500 ms. `bfq` shares the time of the disk between programs. (`kyber` exists too, but Debian and RHEL do not include it. In old texts you find `noop`, `deadline` and `cfq`, which are gone since 2019.) The setting lasts until the next start. To keep it, write a [udev rule](https://github.com/djeada/Linux-Notes/blob/main/notes/hardware.md) with `ATTR{queue/scheduler}="mq-deadline"`.

`ionice` tells the scheduler how important a program is. There are three classes: 1 *real time*, which goes before everybody else and can starve them, 2 *best effort* with levels from 0 (first) to 7, the normal case, and 3 *idle*, which gets the disk only if nobody else wants it. `ionice -c 3 rsync ...` starts a program in the idle class, `ionice -c 3 -p PID` changes a running one.

We gave the slow disk a queue with 64 places, as real disks have, and measured how long a person has to wait for one small block while a backup reads as fast as it can:

![Waiting times for one block of 4 KiB: 5 ms without a backup, about 550 ms with a backup and mq-deadline, and about 10 ms if the backup runs with ionice, or with bfq or none](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/disk_io_analysis_priority.svg)

With `mq-deadline` it is more than half a second for every single block. The backup always has sixteen requests waiting, each directly behind the last one on the disk, and a scheduler that wants to spare the head finds nothing better than to go on there. Only the deadline saves the lonely request. When the backup runs in the idle class, the person waits 10 ms: 5 ms for the request that the disk is working on, and 5 ms for the block itself. The backup pays little for it, 173 requests per second instead of 196.

With `bfq` the waiting is short even without `ionice`, because it sees two programs and serves them in turn. `none` looks as good here, but do not conclude too much from that. Our imitated disk takes one request at a time, so nothing can pile up inside it. A real hard disk accepts 32 and puts them into its own order. And `none` does not care about classes: with `ionice -c 3` for the backup we measured the same times as without. Many guides still say that only `bfq` listens to `ionice`. The [kernel documentation](https://docs.kernel.org/block/ioprio.html) names `mq-deadline` as well, and our measurement agrees.

If you want a firm limit, independent of the scheduler, use the control groups of systemd. The process gets a fixed number of requests or bytes per second:

```console
$ sudo systemd-run --pipe --wait -q -p "IOReadIOPSMax=/dev/slow 50" fio --name=t --filename=/srv/data/film --rw=randread --bs=4k --direct=1 --runtime=3 --time_based | grep IOPS
  read: IOPS=50, BW=200KiB/s (205kB/s)(604KiB/3013msec)
```

In the unit of a service you write the same line under `[Service]`. The limit holds even if the disk has nothing else to do, so the backup takes longer than necessary. (Writes through the page cache are only assigned to the right program on some filesystems, among them ext4, XFS and Btrfs.)

### What helps

Once you know who asks for what, the solution is usually plain:

| What you found | What helps |
| --- | --- |
| `si` and `so` are high | more memory, or fewer programs |
| a backup, a search index, an update | another time of day, `ionice -c 3`, a limit |
| many small random reads by a database | more memory for its cache, a missing index, an SSD |
| many small writes with `fsync` | several changes per transaction, an SSD |
| large files, and the disk delivers its full rate | nothing is wrong. Spread the work over more disks |
| long times with little load | errors. Look into `journalctl -k` and at `smartctl` ([Hardware](https://github.com/djeada/Linux-Notes/blob/main/notes/hardware.md)) |

Some advice from old tuning guides brings little today. `noatime` used to save a write for every read file. The default `relatime` does so already for nearly all of them, by recording the access only once a day. The option `data=writeback` of ext4 writes less carefully, and after a crash old garbage can appear in new files. For SSDs, deleted blocks should be reported to the disk (*trim*). Debian and Ubuntu do this once a week with `fstrim.timer`, which disturbs less than the mount option `discard`. With several disks, RAID 0 and 10 add up the speed, and RAID 5 and 6 make small writes slower, because each one also changes the parity ([Logical Volumes](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md)).

When you test a disk with `fio`, keep three things in mind. Give it a file and never a device with data on it, because a write test to `/dev/sda` destroys everything there. Use `--direct=1`, or a file much larger than the memory. And let it run for some minutes, because many SSDs have a fast part that is full after a few gigabytes. Then they show their real speed.

### Exercises

1. `iostat` shows for a disk: `r/s` 12, `w/s` 310, `wkB/s` 158 000, `w_await` 28, `aqu-sz` 9. What kind of work is this, and does the last number fit the others?

<details>
<summary>Answer</summary>

158 000 / 310 = 510 kB per request, so somebody writes large files from beginning to end, for example a backup or a copy. Little's law: 322 requests per second, each taking about 0.028 s, gives 322 · 0.028 = 9. It fits. With a hard disk these 158 MB/s are close to what it can do.
</details>

2. A program reads 20 000 small records from random places, one after the other. On a hard disk it needs three minutes. The programmer starts four copies at the same time, each with a quarter of the work. What do you expect on a hard disk, and on an SSD?

<details>
<summary>Answer</summary>

20 000 · 8 ms = 160 s. The hard disk has one head and gets hardly faster, perhaps a little, because with four requests to choose from the elevator can save some way. An SSD works on all four at once and needs about a quarter of the time. Try it with `fio --iodepth=4` on both of our disks.
</details>

3. `time cp film /media/usb/` needs 2 seconds for 4 GB, and the program for removing the stick then says "do not unplug" for two minutes. Explain, and find a command that shows how much is left.

<details>
<summary>Answer</summary>

`cp` was finished when everything was in the page cache. Unmounting has to write it all to the slow stick. `grep -E 'Dirty|Writeback' /proc/meminfo` shows the rest shrinking. `cp film /media/usb/ && sync /media/usb/film` gives you the honest time.
</details>

4. On a server with 32 CPUs, `%iowait` is 0.4 and the users of the database complain. A colleague says that the disk cannot be the reason. Is this right?

<details>
<summary>Answer</summary>

No. One process that waits for the disk all the time adds at most 100 / 32 = 3 %, and less if the CPUs have other work to do. Look at `r_await` and `w_await` with `iostat -x`, at `pidstat -d` for the database, and at `/proc/pressure/io`.
</details>

5. Measure how many requests per second your own disk handles for 4 KiB blocks at queue depths of 1 and 32, using a file. Then calculate the latency with Little's law and compare it with the line `clat` from `fio`.

<details>
<summary>Answer</summary>

`fio --name=t --filename=test --size=1G --rw=randread --bs=4k --direct=1 --ioengine=libaio --iodepth=32 --runtime=10 --time_based`, and the same with 1. An SSD at the SATA port typically gives something like 10 000 at depth 1 (0.1 ms) and 80 000 to 100 000 at 32, which is 0.3 to 0.4 ms. So the queue multiplies the work by eight or ten and the waiting by three or four. Delete the file afterwards.
</details>
