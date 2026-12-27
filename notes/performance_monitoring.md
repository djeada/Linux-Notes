## Performance Monitoring

"The server is slow." With this sentence somebody has given you a job, but hardly any information. The machine has two CPUs, a gigabyte of memory, a disk and a network card, and any of them could be the reason, or none.

It is tempting to start `top` and to look for something red. A better way is to ask the same three questions about each of these four resources. How busy is it? Is work waiting for it? Are there errors? The second question is the important one. A CPU at 100 % is a good thing if one long calculation is using it and nobody else wants it. Trouble begins when work has to queue. (Brendan Gregg has described this as the [USE method](https://www.brendangregg.com/usemethod.html), for utilization, saturation and errors.)

| | Busy? | Waiting? | Errors? |
| --- | --- | --- | --- |
| CPU | `us` and `sy` in `vmstat 1` | `r` in `vmstat 1` above the number of CPUs | rare |
| Memory | `available` in `free -h` | `si` and `so` in `vmstat 1` | `journalctl -k`, "Out of memory" |
| Disk | `%util` in `iostat -x 1` | `aqu-sz`, `r_await`, `w_await` | `journalctl -k`, "I/O error" |
| Network | `sar -n DEV 1` | `Send-Q` in `ss -tn` | `ip -s link`, `nstat` |

This note is about the first two rows and about finding the program that is responsible. For disks see [Disk I/O Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md), for the network [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md). If the disk is not slow but full, the right note is [Disk Usage](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_usage.md).

### The first minute

Four commands give a picture of the whole machine. This one is at rest. It is worth looking at a healthy system now and then, because later you will want to know what is normal.

```console
$ nproc
2
$ uptime
 09:00:10 up 0 min,  1 user,  load average: 0.00, 0.00, 0.00
$ free -h
               total        used        free      shared  buff/cache   available
Mem:           967Mi       185Mi       812Mi       468Ki        78Mi       782Mi
Swap:          1.0Gi          0B       1.0Gi
$ vmstat 1 3
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 1  0      0 832424   9880  70784    0    0  8446   422 1166   10  3  7 85  5  0  0
 0  0      0 832424   9880  70912    0    0     0    12   71   44  0  0 100  0  0  0
 0  0      0 832424   9880  70912    0    0     0     0   33   22  0  0 100  0  0  0
```

`nproc` says how many CPUs there are, and every other number about CPUs has to be compared with it. `uptime` has the load average, which we take apart below.

`vmstat 1` prints a line per second until you stop it. (Ignore the first one. It shows averages since the start of the machine. `iostat` does the same.) The columns to know:

- `r` tasks that run or want to run, `b` tasks that wait for a disk and cannot be interrupted
- `si`, `so` memory read back from the swap and written to it, in KiB per second
- `bi`, `bo` KiB per second read from disks and written to them
- `us`, `sy`, `id`, `wa`, `st` how the CPUs spent their time, in percent

`us` is the time in programs and `sy` in the kernel on their behalf. `id` is idle. `wa` is idle too, but at least one task on this CPU was waiting for a disk. So `wa` is not CPU time that is used up, and it can hide behind other work. A high `wa` tells you to look at the disk, and a low one does not prove that the disk is fine. `st`, stolen, matters in virtual machines: your machine wanted to run and the host gave the CPU to somebody else. No command inside the machine can repair this. (New versions have a last column, `gu`, for the time that went to virtual machines running on this one.)

### What the load average means

`uptime` shows three numbers, for example `load average: 4.20, 2.10, 1.00`. They count the tasks that run, that want to run, or that are stuck in the state `D`, which mostly means waiting for a disk, averaged over the last 1, 5 and 15 minutes. Compare them with the number of CPUs. On four CPUs, a load of 4 means that there is just enough work for all of them, and a load of 8 that each running task has another one waiting behind it. The three numbers together show a direction. In the example the load is rising.

It is not an average in the usual sense. Every 5 seconds the kernel counts the active tasks, $n$, and moves the old value a little towards it:

$$L_\text{new} = L_\text{old} e^{-5/60} + n \bigl(1 - e^{-5/60}\bigr)$$

(for the 1 minute value; the others have 300 and 900 in place of 60). If $n$ tasks start on a quiet machine and keep going, this adds up to

$$L(t) = n \bigl(1 - e^{-t/60}\bigr)$$

After one minute, the "1 minute average" of four tasks is not 4 but $4 (1-1/e) = 2.5$, and after five minutes it is 3.97. When the tasks end, it needs as long to come down. So the load is always late, and right after an incident it is a memory of it.

Linux counts tasks in `D`, too, and this surprises people who come from other systems. We froze a filesystem for two and a half minutes, with four programs that wanted to write to it:

![The load average rises to 4 as the formula says, while the CPU usage stays near zero](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/performance_load.svg)

The load rose towards 4 as calculated, and the CPUs did nothing. A high load says "much work is under way or stuck". Which of the two it is, `vmstat` tells you: with a full CPU `r` is high, with a stuck disk `b`.

### The CPU

Let us give the machine something to do and look again:

```console
$ timeout 8 python3 -c 'while True: pass' &
$ sleep 1; vmstat 1 3
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 2  0      0 821792   9940  75260    0    0  6690   317  914    8  6  5 85  4  0  0
 1  0      0 821792   9940  75260    0    0     0     0  293   36 50  0 50  0  0  0
 1  0      0 821792   9940  75260    0    0     0     0  273   22 50  0 50  0  0  0
$ mpstat -P ALL 1 1 | grep -v Average
Linux 6.12.122+deb13-cloud-amd64 (lab)  12/28/26        _x86_64_        (2 CPU)

09:00:15     CPU    %usr   %nice    %sys %iowait    %irq   %soft  %steal  %guest  %gnice   %idle
09:00:16     all   50.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00   50.00
09:00:16       0    0.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00  100.00
09:00:16       1  100.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00    0.00
```

The whole system is 50 % busy, which sounds comfortable. But `mpstat -P ALL` (from the package `sysstat`) shows one CPU at 100 % and one idle. The program has one thread and cannot use more than one CPU. On a server with 32 CPUs, the same program would show up as 3 % usage, while its users wait for it. So look at single CPUs (in `top`, press `1`), and at single threads (`H` in `top`, or `top -H -p PID`).

How busy may a CPU be, before the users notice? Longer than you might think, and then suddenly much. We wrote a small server that handles requests one after the other. Each takes 1 ms of work on average, and they arrive at random times. The points show how long a request took from its arrival to the answer:

![The time to answer a request grows slowly at first and explodes near 100 percent usage](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/performance_queue.svg)

Why does it look like this? If the CPU is busy for a share $\rho$ of the time, a new request finds others in front of it. In the long run there are $L$ requests in the system, each new one has to wait for all of these and for its own work, so the time is $T = (L + 1) S$ with $S = 1$ ms. And $L$ is the number of requests that arrive during $T$, which is $T\rho/S$. Put one into the other and you have

$$T = \frac{S}{1-\rho}$$

At 50 % usage a request takes twice its work, at 80 % five times, and at 90 % ten times. (The formula assumes that both the arrivals and the amounts of work are random. With equal work the waiting is half as long, but the shape is the same.) This is why servers that answer people are planned for 60 or 70 %, while a machine for calculations may run at 100 %.

Which program is it? `top` sorts by CPU usage. In a script, or for a log file, use its batch mode:

```console
$ top -b -n 1 | head -9
top - 09:00:16 up 0 min,  1 user,  load average: 0.16, 0.03, 0.01
Tasks: 112 total,   2 running, 110 sleeping,   0 stopped,   0 zombie
%Cpu(s): 47.6 us,  4.8 sy,  0.0 ni, 47.6 id,  0.0 wa,  0.0 hi,  0.0 si,  0.0 st
MiB Mem :    967.7 total,    802.5 free,    193.2 used,     83.4 buff/cache
MiB Swap:   1024.0 total,   1024.0 free,      0.0 used.    774.4 avail Mem

    PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
    760 ada       20   0   14432   8128   5344 R 100.0   0.8   0:04.19 python3
      1 root      20   0   23672  14812  10748 S   0.0   1.5   0:00.49 systemd
```

`%CPU` counts one CPU as 100 %, so a program with four busy threads shows 400 %. `ps aux --sort=-%cpu` looks like the same list, but its `%CPU` is something else, the CPU time divided by the whole life of the process. Here is a program that slept for eight seconds and has been busy for two:

```console
$ sh -c 'sleep 8; exec python3 -c "while True: pass"' &
$ sleep 10; ps -o pid,etimes,time,pcpu,comm -p $!
    PID ELAPSED     TIME %CPU COMMAND
    766      10 00:00:02 20.0 python3
$ top -b -n 1 -p $! | tail -1
    766 ada       20   0   14432   8204   5424 R 100.0   0.8   0:02.20 python3
$ kill $!
```

`ps` divides 2 seconds of work by 10 seconds of life and shows 20 %. `top` measures from one refresh to the next and shows that the program is using a whole CPU now. For "who is busy at the moment", trust `top`. (The first screen of `top -b` covers only a fraction of a second. For steadier numbers let it run for two rounds, `top -b -d 5 -n 2`, and read the second.)

And what is the program doing? If it is yours, or a program with symbols, `perf` tells you the function. It looks many times per second where the CPUs are and counts:

```console
$ cat > hot.c <<'EOF'
> #include <stdio.h>
> double divide(double x) { for (int i = 0; i < 400; i++) x = 1 / (x + 1); return x; }
> double halve(double x) { for (int i = 0; i < 400; i++) x = 0.5 * x + 1; return x; }
> int main(void) {
>   double sum = 0;
>   for (int i = 0; i < 300000; i++) sum += divide(i) + halve(i);
>   printf("%f\n", sum);
> }
> EOF
$ gcc -O1 -g -fno-inline hot.c -o hot
$ sudo perf record -q -o hot.data ./hot
785410.196625
$ sudo perf report -i hot.data --stdio 2> /dev/null | grep -v '^#' | grep hot | head -2
    76.17%  hot      hot                   [.] divide
    23.74%  hot      hot                   [.] halve
```

About three quarters of the time go to `divide`. If you make `divide` twice as fast, the program saves more than a third of its time. The same work on `halve` would save an eighth. Without such a measurement people often improve the wrong function. `sudo perf top` does the same live for the whole system.

### Memory

The first look at `free` on a healthy server frightens many people:

```console
$ head -c 300M /dev/urandom > big
$ sync; echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null
$ free -m
               total        used        free      shared  buff/cache   available
Mem:             967         165         850           0          42         802
Swap:           1023           0        1023
$ cat big > /dev/null
$ free -m
               total        used        free      shared  buff/cache   available
Mem:             967         201         556           0         337         766
Swap:           1023           0        1023
```

We have only read a file, and 300 MB of `free` memory are gone. They went to `buff/cache`. Linux keeps what it has read from the disk, in case somebody needs it again, since memory that is empty is of no use to anybody. If a program wants the memory, the cache is thrown away at once. This is why there is the column `available`, an estimate of what programs can still get. It has changed little. Look at `available` and forget `free`.

How much memory does a process use? There are two answers in `ps`, VSZ and RSS. This program prints both, after each of its steps:

```console
$ cat > grow.py <<'EOF'
> import mmap, os
> 
> def show(step):
>     lines = dict(line.split(":") for line in open("/proc/self/status"))
>     size, rss = (int(lines[name].split()[0]) // 1024 for name in ("VmSize", "VmRSS"))
>     print(f"{step:22} VSZ {size:4} MB   RSS {rss:4} MB")
> 
> show("at the start")
> memory = mmap.mmap(-1, 300 << 20, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
> show("300 MB reserved")
> for i in range(0, 100 << 20, 4096):
>     memory[i] = 1
> show("100 MB of it written")
> data = mmap.mmap(os.open("big", os.O_RDONLY), 0, prot=mmap.PROT_READ)
> show("the file mapped")
> for i in range(0, len(data), 4096):
>     data[i]
> show("the file read")
> EOF
$ python3 grow.py
at the start           VSZ   14 MB   RSS    8 MB
300 MB reserved        VSZ  314 MB   RSS    9 MB
100 MB of it written   VSZ  314 MB   RSS  109 MB
the file mapped        VSZ  614 MB   RSS  109 MB
the file read          VSZ  614 MB   RSS  409 MB
```

VSZ is the size of the address space, everything the process could touch. Reserving memory costs nothing, so this number is often gigabytes and says little. RSS, the *resident set size*, is what is really in the memory. But the last line shows that RSS has a trap as well. The 300 MB of the file are pages of the cache, which would have been there anyway, and if ten processes read the same file or use the same library, each of them counts the pages in full. The sum of all RSS can be larger than the memory of the machine. A fair number is PSS, which divides shared pages by the number of users. It is in `/proc/PID/smaps_rollup`.

`ps aux --sort=-rss | head` shows who uses the most.

### When the memory is not enough

If programs want more than there is, the kernel first gives up the cache. Then it moves pages that have not been used for a while to the swap, a reserved area on the disk. Swap that is *full* of such things is fine. Swap that is *busy* is not, and the difference is in the columns `si` and `so`. A program that may use 200 MB of memory touched random pages of a larger and larger area. The blue points are measured:

![Time to touch a random page, some nanoseconds up to 200 MB, then a steep rise to some thousands](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/performance_swap.svg)

As long as everything fits, touching a page takes about 15 ns. With 210 MB, only 5 % too much, it is 1250 ns, and with 400 MB nearly 11,000. There is no gentle transition. The reason is a short calculation. If the program uses $M$ megabytes and 200 of them can be in memory, a random page is missing with the probability $1 - 200/M$, and then it has to come from the disk. On this machine that takes about 23 µs. The average is

$$T = 15\ \text{ns} + \left(1 - \frac{200}{M}\right) \cdot 23{,}000\ \text{ns}$$

which is the orange line. For $M = 210$, one access in 21 goes to the disk, and these few make up nearly the whole time. (Real programs do not touch their memory at random. They use some pages often and most of them rarely, and this is why a little swapping of the rare ones does no harm. The disk of our virtual machine is also a quick one. With a hard disk, put 10 ms in place of the 23 µs.)

A machine in this state is called *thrashing*. Nearly all its time goes into carrying pages back and forth, the disk is busy, the load is high, and it may take a minute until you are logged in. The disk looks like the culprit, but what is missing is memory.

If there is no swap, or no more of it, the kernel has only one way out. It ends a process, usually the largest one. This is the work of the *OOM killer* (out of memory). We can watch it without risk by giving a service a limit and no swap:

```console
$ sudo systemd-run --wait -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = bytearray(200 << 20)'
Running as unit: run-p802-i1102.service; invocation ID: caa4ca6570784b6cbdf606f62f7ea15e
Finished with result: oom-kill
Main processes terminated with: code=killed, status=9/KILL
Service runtime: 69ms
CPU time consumed: 42ms
Memory peak: 50M (swap: 0B)
$ sudo journalctl -k -o cat | grep -E 'Killed process'
Memory cgroup out of memory: Killed process 803 (python3) total-vm:219236kB, anon-rss:50880kB, file-rss:5660kB, shmem-rss:0kB, UID:0 pgtables:164kB oom_score_adj:0
```

If a service disappears for no visible reason, with the exit status 137 or `status=9/KILL`, search the kernel log for this line. It names the victim, which need not be the guilty one.

### top, htop and pidstat

Most of the work is done with one of the first two, so it is worth learning a few keys of `top`: `M` sorts by memory and `P` by CPU, `1` shows each CPU, `H` threads, `c` the whole command line, `u` asks for a user, `k` sends a signal, `r` changes the nice value, `q` quits. With `W` you save your settings.

`htop` (a package of its own, on Red Hat systems from EPEL) is easier for the eye and shows its keys at the bottom. `F3` searches, `F4` hides everything that does not match, `F5` shows the tree, `F6` chooses the column to sort by, `F9` sends a signal. In its bars, green is normal programs, red the kernel, and blue those with a lower priority.

`pidstat 1`, from the package `sysstat`, prints a line per process and second, which is better than a screen if you want to keep the numbers. `-d` shows the reading and writing on disks (as `iotop` does live), `-r` the memory, `-t` threads, and `-w` how often a process had to give up the CPU.

### What happened last night

All these tools show the present. If the server was slow at three in the morning, you need somebody who took notes. `sysstat` can do it. A timer wakes up every ten minutes, collects the counters and keeps them for a week or a month. On Debian you switch it on once:

```console
$ sudo sed -i 's/^ENABLED="false"/ENABLED="true"/' /etc/default/sysstat
$ sudo systemctl enable --now -q sysstat sysstat-collect.timer
$ for i in 1 2 3; do sudo systemctl start sysstat-collect; sleep 2; done
$ sar -q
Linux 6.12.122+deb13-cloud-amd64 (lab)  12/28/26        _x86_64_        (2 CPU)

09:00:29     LINUX RESTART      (2 CPU)

09:00:29      runq-sz  plist-sz   ldavg-1   ldavg-5  ldavg-15   blocked
09:00:31            1       111      0.22      0.05      0.02         0
09:00:33            0       111      0.28      0.06      0.02         0
Average:            0       111      0.25      0.06      0.02         0
```

Afterwards `sar` prints the day so far. `sar -q` is the load, `sar -r` the memory, `sar -d` the disks, `sar -n DEV` the network, and `-f /var/log/sysstat/sa27` takes the file of the 27th (`/var/log/sa` on Red Hat). For more than a few servers, use a monitoring system that collects the numbers in one place, for example Prometheus with its node exporter. It also can call you, and it keeps the numbers of a server that has just died.

### Putting it together

A colleague reports that the nightly import, a service on our machine, needs hours instead of minutes. We start it and go through the questions.

```console
$ sudo systemctl start import; sleep 8
$ sudo journalctl -u import -o cat -n 2
500 MB of records checked in 0.75 s
500 MB of records checked in 0.75 s
$ vmstat 1 3
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 0  0 515084 215896   7592 361572 85270 90620 96169 98085 3374   31 14  6 75  4  0  0
 0  0 515084 215896   7592 361608 512404 499516 512404 499672 17240 33449  4 19 62 16  0  0
 0  0 515084 215896   7600 361608 512480 514552 512480 514576 17334 33571  3 17 64 16  0  0
$ free -m
               total        used        free      shared  buff/cache   available
Mem:             967         525         210           0         360         442
Swap:           1023         503         520
```

The CPUs are not full, and hardly anything is running. But look at `si` and `so`: half a gigabyte per second goes to the swap, and as much comes back. So this is about memory. And yet `free` says that a good part of it is available. Both cannot be true, unless somebody is not allowed to use what is there. Who is swapping? `pidstat -r` shows for each process the *major faults*, the accesses to a page that had to be fetched from the disk:

```console
$ pidstat -r 2 1 | grep -E 'majflt|import|python' | grep -v Average
09:00:45      UID       PID  minflt/s  majflt/s     VSZ     RSS   %MEM  Command
09:00:47        0       929 102219.40  14701.00  526520  306048  30.89  python3
$ systemctl show import -p MemoryCurrent -p MemoryMax
MemoryCurrent=314544128
MemoryMax=314572800
```

The service is limited to 300 MB, and it is at the limit. Its data need 500 MB. We raise the limit, for now only until the next reboot:

```console
$ sudo systemctl set-property --runtime import MemoryMax=700M
$ sleep 8; sudo journalctl -u import -o cat -n 2
500 MB of records checked in 0.02 s
500 MB of records checked in 0.02 s
$ vmstat 1 3
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 1  0 498700  71160   5116 315244 106555 106884 115029 112690 3977   37 12  6 77  4  0  0
 0  0 498700  71148   5124 315256    0    0     0    24  108   76  3  0 97  0  0  0
 0  0 498700  71148   5124 315256    0    0     0     0   89   48  3  0 97  0  0  0
$ grep -E '^Swap' /proc/meminfo
SwapCached:       496096 kB
SwapTotal:       1048572 kB
SwapFree:         549872 kB
$ sudo systemctl stop import
```

The same check now takes 0.02 seconds instead of 0.75, and `si` and `so` are zero. `swpd` is still high, but the program has all its pages back in memory. `SwapCached` tells what the rest is: copies that the kernel has left in the swap, so that it need not write them again. This is the swap that is full and not busy. (The first line of `vmstat` is again the average since the start.)

If we had stopped at the first observation, "the disk is very busy", we might have bought a faster disk. It would even have helped a little, and the reason would have stayed. To keep the new limit after a reboot, leave out `--runtime`.

Containers have such limits nearly always, and inside of them `free` shows the memory of the host, and `nproc` in most versions its CPUs. The limit for the CPU works in a similar way. A service with `CPUQuota=50%` gets its 50 ms in every 100 ms and is then put to sleep until the next period. It seems slow, while the machine is idle. `nr_throttled` in the file `cpu.stat` of its control group counts how often this has happened.

A last word about the order. Look first, change one thing, and look again with the same command. If the numbers have not changed, undo what you did. Otherwise you will have five "improvements" in the end and not know which of them did anything.

### Exercises

**1.** A server with 4 CPUs shows `load average: 8.10, 7.90, 7.50`, and `vmstat 1` has 8 in `r`, 0 in `b`, 95 in `us` and 0 in `id`. Another one with the same load has 1 in `r`, 7 in `b`, and 80 in `id`. What do you do in each case?

<details>
<summary>Answer</summary>

The first has too much work for its CPUs, twice as much as it can do at a time. `top` shows for whom, and then you make this program faster, move it to the night, or buy CPUs. The second is waiting for a disk, and CPUs would not help. `ps -eo state,wchan:24,comm | grep ^D` shows who waits, and `iostat -x 1` for which disk.

</details>

**2.** One minute after 6 busy tasks were started on a quiet machine, `uptime` shows a load of 3.8. Is that correct? When will it show 5.5?

<details>
<summary>Answer</summary>

$6 (1-e^{-1}) = 3.79$, so yes. For 5.5 we need $e^{-t/60} = 1 - 5.5/6 = 0.083$, so $t = 60 \ln 12$, about 149 seconds.

</details>

**3.** An answer of a server takes 20 ms on average at 80 % CPU usage. What will happen on a day with 15 % more visitors?

<details>
<summary>Answer</summary>

From $T = S/(1-\rho)$ the work itself is $20 \cdot 0.2 = 4$ ms. With 15 % more requests the usage is $0.8 \cdot 1.15 = 0.92$, and the time becomes $4/0.08 = 50$ ms. With 25 % more the server reaches 100 %, and the queue grows without end. The formula is a rough model, but the lesson is safe: at 80 % there is much less room than it looks.

</details>

**4.** A monitoring system sends an alarm because only 3 % of the memory of a database server is `free`. Is this a good alarm? Suggest a better one.

<details>
<summary>Answer</summary>

No. A server that has been running for some days has almost no free memory, because the rest is cache. Better is an alarm if `available` falls below some 10 %, and another one if `si` and `so` stay above zero for minutes. Where the kernel has it, `/proc/pressure/memory` is better still, because it measures the time that is lost through lack of memory.

</details>

**5.** Write a loop that saves a picture of the system every 10 seconds, but only while the load is above the number of CPUs. When would you use this instead of `sar`?

<details>
<summary>Answer</summary>

```bash
while sleep 10; do
    read -r load _ < /proc/loadavg
    if (( ${load%.*} >= $(nproc) )); then
        { date; top -b -n 2 -d 1 -w 200 | tail -n +8 | head -40; ps -eLo state,pid,wchan:24,comm | grep '^[RD]'; } >> /var/tmp/busy.log
    fi
done
```

`sar` stores totals for the whole system. It tells you that the disk was busy at 03:10, but not why. If a problem comes and goes, you want the list of processes from exactly that moment. Run it with `systemd-run`, so that it survives your logout, and do not forget it there.

</details>
