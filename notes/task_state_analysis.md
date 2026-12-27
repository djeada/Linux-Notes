## Task-State Analysis

An application answers slowly. You open `top`, and the CPU is 90 % idle. The program does not have too much to calculate, so what is it doing all the time?

It is waiting. Most slow programs are slow in this way, and the CPU usage says nothing about it. But the kernel knows of every thread whether it runs or waits, and if it waits, in which function of the kernel. This note shows how to ask for that, first once and then many times in a row, because the second is what finds the reason.

### One letter for every thread

What the kernel schedules is called a *task*. A task is a thread. A program with a single thread is one task, and one with twenty threads is twenty, which share their memory and have the same PID but each have a thread ID (TID) of their own. At any moment each of them is in one state, and `ps` shows it as a letter.

![The states R, S, D, T and Z and what leads from one to the other](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/task_state_letters.svg)

`R` wants a CPU, and perhaps has one. `S` and `D` wait for something, and the difference is whether a signal can interrupt the waiting. `T` was stopped, and `Z` is dead but still listed. Kernel threads with nothing to do show an `I`, for idle.

The letters behind the first one are details: `s` is a session leader, `+` belongs to the foreground of a terminal, `l` has several threads, `<` and `N` have a higher or lower priority than normal.

Here is a machine that does nothing in particular, all threads counted:

```console
$ ps -eLo state= | sort | uniq -c
     63 I
      1 R
     63 S
```

(The equals sign removes the heading, which would be counted too.) Nearly everything sleeps, and this is how a healthy system looks. `S` is not a problem. The question is always whether a thread sleeps because nobody has asked it for anything, or because it wants to go on and cannot.

### Eight ways to be busy or not

To see the states side by side, we write a program with one thread for each kind of waiting. For the disk we need one that does not answer. `fsfreeze` stops all writing to a filesystem until further notice. Backup programs use it for a moment while they take a snapshot.

```console
$ sudo fsfreeze -f /srv/data
$ cat > threads.py <<'EOF'
> import ctypes, fcntl, os, socket, subprocess, threading, time
> 
> def start(name, work):
>     def run():
>         ctypes.CDLL(None).prctl(15, name.encode())  # gives the thread a name
>         work()
>     threading.Thread(target=run).start()
> 
> def compute():
>     while True:
>         pass
> 
> holder = open("/tmp/lock", "w")
> fcntl.flock(holder, fcntl.LOCK_EX)
> mutex = threading.Lock()
> mutex.acquire()
> reader, writer = os.pipe()
> server = socket.create_server(("127.0.0.1", 8080))
> child = subprocess.Popen(["sleep", "1000"])
> 
> start("compute", compute)
> start("timer", lambda: time.sleep(1000))
> start("pipe", lambda: os.read(reader, 1))
> start("network", server.accept)
> start("file-lock", lambda: fcntl.flock(open("/tmp/lock", "w"), fcntl.LOCK_EX))
> start("mutex", mutex.acquire)
> start("child", child.wait)
> start("disk", lambda: open("/srv/data/new", "w"))
> EOF
$ python3 threads.py &
[1] 770
$ sleep 1
$ ps -L -o pid,tid,stat,wchan:22,comm -p $!
    PID     TID STAT WCHAN                  COMMAND
    770     770 Sl   futex_wait_queue       python3
    770     773 Rl   -                      compute
    770     774 Sl   hrtimer_nanosleep      timer
    770     775 Sl   pipe_read              pipe
    770     776 Sl   inet_csk_accept        network
    770     777 Sl   locks_lock_inode_wait  file-lock
    770     778 Sl   futex_wait_queue       mutex
    770     779 Sl   do_wait                child
    770     780 Dl   percpu_rwsem_wait      disk
```

`-L` prints a line for each thread. The column WCHAN, the *wait channel*, is the kernel function in which the thread went to sleep. The names are for kernel developers and change a little from version to version, but they can be guessed. `hrtimer_nanosleep` is a timer. `pipe_read` waits until the other end of a pipe writes something, `inet_csk_accept` for a new network connection, `do_wait` for a child process, `locks_lock_inode_wait` for a lock on a file. `futex` is behind nearly all locks between threads, in every programming language. (The first line is the main thread. It has nothing left to do and waits for the others in the same way.) On servers you will also meet `ep_poll`, which means "waiting for any of my connections", the normal life of a web server.

One line has no wait channel, since it does not wait. That is `compute`.

You may ask for the wait channel of your own processes. For those of others you need `sudo`.

### R does not mean that it runs

`R` is a thread that could go on at once. Whether it has a CPU at this moment, the letter does not say. Let us put four endless loops on the two CPUs of our machine:

```console
$ kill $!
$ sudo fsfreeze -u /srv/data
[1]+  Terminated              python3 threads.py
$ (for i in 1 2 3 4; do timeout 5 sh -c 'while true; do :; done' & done)
$ sleep 1
$ ps -o pid,stat,comm -C sh
    PID STAT COMMAND
    792 R    sh
    793 R    sh
    794 R    sh
    795 R    sh
$ pid=$(pgrep -nx sh)
$ cat /proc/$pid/schedstat; sleep 2; cat /proc/$pid/schedstat
516289982 525655820 145
1601613500 1446166935 387
```

All four are `R`, and only two of them can have a CPU. The file `schedstat` tells how it is divided. Its first number is the time on a CPU and the second the time spent waiting for one, both in nanoseconds. In the two seconds between our two looks, each of them grew by about one second. This loop needs twice as long as it would alone, although it never sleeps.

### D: nobody can wake it

Now the thread that waited for the frozen disk. We do it again with a program of its own, and this time we try to kill it:

```console
$ sudo fsfreeze -f /srv/data
$ dd if=/dev/zero of=/srv/data/big bs=1M count=10 status=none &
[1] 807
$ sleep 0.5; ps -o pid,stat,wchan:22,comm -p $!
    PID STAT WCHAN                  COMMAND
    807 D    percpu_rwsem_wait      dd
$ kill -KILL $!
$ sleep 0.5; ps -o pid,stat,wchan:22,comm -p $!
    PID STAT WCHAN                  COMMAND
    807 D    percpu_rwsem_wait      dd
```

Not even `KILL` works. A thread in the state `D` is in the middle of something in the kernel that must not be left half done, so the signal has to wait. As soon as the disk answers, it is delivered:

```console
$ sudo fsfreeze -u /srv/data; sleep 0.5
[1]+  Killed                  dd if=/dev/zero of=/srv/data/big bs=1M count=10 status=none
$ ps -o pid,stat,comm -p $!
    PID STAT COMMAND
```

Usually the state lasts for some thousandths of a second, while a disk reads a block, and you see it only by luck. If you see the same process in `D` twice, some seconds apart, something is slow or broken: a dying disk, a network filesystem whose server is gone, a driver. Killing is not a solution then. Find the device. The kernel log has more, because the kernel reports every task that hangs in `D` for more than two minutes (`INFO: task dd:807 blocked for more than 120 seconds`, look for it with `journalctl -k`).

Threads in `D` count for the load average as if they were computing. So a server with a dead NFS mount can have a load of 50 and an idle CPU. This is explained in [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md).

### T: stopped, and by whom

A process in `T` was stopped by a signal, by `Ctrl+Z` or by `kill -STOP`, and goes on after `kill -CONT` (see [Processes](https://github.com/djeada/Linux-Notes/blob/main/notes/processes.md)). A small `t` means that a debugger or `strace` holds it. Then `CONT` has no effect, and you have to look for the debugger. `TracerPid` in `/proc/PID/status` names it.

### Z: only the name is left

When a process ends, its memory and its files are given back at once. What remains is a line in the process table with the exit status, until the parent has read it. This rest is the *zombie*. A parent that never asks is easily written:

```console
$ cat > parent.py <<'EOF'
> import os, time
> if os.fork() == 0:
>     os._exit(3)
> time.sleep(1000)
> EOF
$ python3 parent.py &
[1] 819
$ sleep 0.5
$ ps -o pid,ppid,stat,rss,args --ppid $!
    PID    PPID STAT   RSS COMMAND
    821     819 Z        0 [python3] <defunct>
$ kill -KILL $(pgrep -P $!)
$ ps -o pid,ppid,stat,rss,args --ppid $!
    PID    PPID STAT   RSS COMMAND
    821     819 Z        0 [python3] <defunct>
```

The zombie uses no memory (RSS is 0) and no CPU, and a signal cannot reach it. It has ended already. The one to talk to is the parent, in the column PPID. If the parent ends, PID 1 adopts the zombie and reads its status at once:

```console
$ zombie=$(pgrep -P $!)
$ kill $!; sleep 0.5
[1]+  Terminated              python3 parent.py
$ ps -o pid,stat,args -p $zombie
    PID STAT COMMAND
```

A few zombies do no harm. A growing number is an error in the parent program, and in the end there are no free PIDs left, or the limit of processes for the service is reached. Restarting the parent helps for today. A common case is a container whose main program was not written to be PID 1 and never collects the orphans it is given. `docker run --init` puts a small PID 1 in front that does it.

### Who has the thing it waits for?

The wait channel gives the kind of waiting. Often you want the name, too: which file, which lock, which server? For a lock on a file, `lslocks` lists who holds it and who waits:

```console
$ flock /tmp/report.lock sleep 1000 &
[1] 828
$ sleep 0.2
$ flock /tmp/report.lock echo "my turn" &
[2] 831
$ sleep 0.2
$ ps -o pid,stat,wchan:22,args -C flock
    PID STAT WCHAN                  COMMAND
    828 S    do_wait                flock /tmp/report.lock sleep 1000
    831 S    locks_lock_inode_wait  flock /tmp/report.lock echo my turn
$ lslocks | grep -E 'PID|report'
COMMAND   PID  TYPE SIZE MODE   M START END PATH
flock     831 FLOCK      WRITE* 0     0   0 /tmp/report.lock
flock     828 FLOCK      WRITE  0     0   0 /tmp/report.lock
```

The line with the star in MODE is the one that waits, and the other one, with the same path, holds the lock. For everything else there is `strace -p`, which prints the system call in which the process sits:

```console
$ sudo timeout 1 strace -q -o trace -p $!; cat trace
flock(3, LOCK_EX <detached ...>
$ ls -l /proc/$!/fd/3
lr-x------ 1 ada ada 64 Dec 28 09:00 /proc/831/fd/3 -> /tmp/report.lock
$ kill %1; sleep 0.2
my turn
[1]-  Terminated              flock /tmp/report.lock sleep 1000
[2]+  Done                    flock /tmp/report.lock echo "my turn"
```

The first argument of most calls is a number, a *file descriptor*, and `/proc/PID/fd` tells what is behind it: a file, a pipe, or a socket, whose other end you find with `ss -tnp`. Two warnings. `strace` stops the process at every system call and can slow it down very much, so on a busy server use it for seconds only. And it shows the data, passwords included.

### Counting instead of looking once

One look with `ps` is a snapshot. It may hit the one moment in which the program did something unusual. If you look 200 times, the picture becomes clear: a thread that is in `D` in 60 of 200 looks spends about 30 % of its life there.

On our machine runs a service with three workers. They read from a table on `/srv/data`, and users say it has become slow.

```console
$ sudo systemctl start app; sleep 20
$ top -b -d 2 -n 2 | grep '%Cpu' | tail -1
%Cpu(s):  5.2 us,  9.0 sy,  0.0 ni, 36.3 id, 48.3 wa,  0.0 hi,  1.2 si,  0.0 st
$ for i in $(seq 200); do ps -o stat=,wchan:24= -C worker; sleep 0.01; done > samples
$ sort samples | uniq -c | sort -rn | head -3
    341 S    locks_lock_inode_wait
    199 D    iomap_dio_rw
     60 R    -
```

The CPUs are mostly idle, as expected. More than half of the samples show `locks_lock_inode_wait`, a lock. A third shows `iomap_dio_rw`, and the `dio` in the middle stands for direct I/O: a read from the disk. Only one sample in ten finds a worker computing.

At first this looks like a problem with the lock, and somebody will propose to start more workers. But a lock is only as slow as the one who holds it, so the next question is what the holder does.

Here is what the workers did in one second, read from `/proc` every 5 milliseconds:

![Three workers over one second, one in D at a time while the others wait for the lock](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/task_state_timeline.svg)

Whoever has the lock is in `D`. He holds it while he reads, and the reading is slow, a tenth of a second for a single page. The disk is the reason, and the lock only spreads the waiting to everybody. More workers would make the green parts longer and nothing faster. (In this case we know why the disk is slow. We have limited the service to ten reads per second.)

How many samples do you need? If the true share is $p$, then the share in $n$ independent looks scatters around it with the standard deviation

$$\sigma = \sqrt{\frac{p(1-p)}{n}}$$

For $p = 1/3$ and $n = 200$ this is $\sqrt{0.22/200}$ = 3.3 %, so the result is within 7 % in 95 of 100 cases. That is good enough to see where the time goes, and a hundred times more samples would make it only ten times better. The looks should not follow each other too quickly, though. If you look twice during the same wait, you have learned nothing new.

![Estimated share against the number of samples, the points lie in a funnel around the true value](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/task_state_samples.svg)

### Pressure: the same question for the whole system

The kernel can do this counting itself, without gaps, for all tasks together. It is called *pressure stall information* (PSI), and there is one file for each of CPU, memory and disk:

```console
$ sleep 10; cat /proc/pressure/io
some avg10=47.30 avg60=21.29 avg300=5.46 total=18002587
full avg10=45.73 avg60=20.59 avg300=5.28 total=17247904
```

`some avg10` is the share of the last 10 seconds in which at least one task was held up by the disk, in percent. `full` is the share in which nobody could work, because everybody who wanted to was held up. The next two columns are averages over 1 and 5 minutes, and `total` is a counter in microseconds. (The kernel keeps these times for each CPU and then takes an average. This is why we see about 50 % on our two CPUs, although one worker waits for the disk at nearly every moment.)

This says something that neither the CPU usage nor the load can say: how much time is *lost*. A CPU that is 100 % busy with one program has no pressure, because nobody waits. We compare the counter `total` before and after three seconds, first with two endless loops on our two CPUs, then with four:

```console
$ sudo systemctl stop app
$ stalled() { awk -F= '/some/ {print $NF}' /proc/pressure/cpu; }
$ (for i in 1 2; do timeout 5 sh -c 'while true; do :; done' & done); sleep 1
$ old=$(stalled); sleep 3; echo "$(( ($(stalled) - old) / 30000 )) %"
0 %
$ sleep 2
$ (for i in 1 2 3 4; do timeout 5 sh -c 'while true; do :; done' & done); sleep 1
$ old=$(stalled); sleep 3; echo "$(( ($(stalled) - old) / 30000 )) %"
100 %
```

In both cases the CPUs are 100 % busy, and `top` would show the same. But two loops do not disturb each other, and with four there is always somebody who waits.

Each control group has such files too, so you can ask for one service: `/sys/fs/cgroup/system.slice/app.service/io.pressure`. On Red Hat systems PSI is switched off, and the directory `/proc/pressure` does not exist until you add `psi=1` to the kernel command line.

### Where to go from here

| Most samples show | The program | Look at |
| --- | --- | --- |
| `R` | computes, or waits for a free CPU | `top -H`, `perf top`, `schedstat` |
| `D` | waits for a disk or a network filesystem | `iostat -x 1`, `iotop`, `journalctl -k` |
| `S` in `futex...` or `locks...` | waits for a lock | who holds it, and what *that* one waits for |
| `S` in `ep_poll`, `accept`, `...nanosleep` | has nothing to do | the program in front of it |
| `S` in `tcp_recvmsg`, `sk_wait_data` | waits for an answer from the network | the server at the other end |
| `T` | was stopped | `kill -CONT`, or the debugger |

The tools for CPU and memory are in [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md), those for disks in [Disk I/O Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md).

The method has its limits. It sees where a thread waits, but not why it was sent there. If a program asks the database a thousand times instead of once, all its samples say "network", and the network is innocent. And modern servers often have few threads and many requests. A program built on an event loop, such as nginx or Node.js, always waits in `ep_poll`, no matter which of its thousand connections is late. There you need the logs or the tracing of the application itself.

### Exercises

**1.** `ps` shows a web server with 50 threads, all in `S` with the wait channel `ep_poll` or `futex_wait_queue`. Is it overloaded?

<details>
<summary>Answer</summary>

Probably it is just idle. An overloaded server would have threads in `R`, or in `D`, or waiting for locks and answers while requests are open. The state alone does not decide it. Compare with a busy moment, or ask whether requests are waiting: `ss -ltn` shows in `Recv-Q` how many connections nobody has accepted yet.

</details>

**2.** Write a one-line command that lists all tasks in `D` with their wait channel, and run it until something appears while you copy a large file.

<details>
<summary>Answer</summary>

```bash
while sleep 0.2; do ps -eLo state=,pid=,wchan:24=,comm= | grep ^D; done
```

During a big copy you will mostly see kernel threads that write to the disk, with names such as `kworker` and `jbd2`, and sometimes `cp` itself. Without `sudo` the wait channel of processes that are not yours stays empty.

</details>

**3.** A program was in `D` in none of 100 samples. Can you say that it never waits for the disk?

<details>
<summary>Answer</summary>

No, only that it does so rarely. If the true share were 3 %, the chance of missing it in 100 looks would be $0.97^{100}$, about 5 %. So with 95 % certainty the share is below 3 %, which is often all you want to know. (The general rule is $3/n$.) Short waits are not a problem for the method. It misses single events, but the total time comes out right.

</details>

**4.** After an update you find 300 zombies, all with the same PPID 812. `kill -9` on the zombies has no effect, of course. What do you do, now and later?

<details>
<summary>Answer</summary>

`ps -o args= -p 812` shows whose children they are. Restart this service at a good moment, and PID 1 will clean up. Later report the error: the program starts children and never calls `wait`. The updated version probably lost a signal handler for `SIGCHLD`.

</details>

**5.** The load of a server with 8 CPUs is 40, and the CPU is 95 % idle. Which command do you type first?

<details>
<summary>Answer</summary>

`ps -eLo state,pid,wchan:24,comm | grep ^D`, with `sudo`. A high load with an idle CPU means many tasks in `D`. If they all have the same wait channel, for example one with `nfs` or `rpc` in its name, you have found the culprit in one step.

</details>
