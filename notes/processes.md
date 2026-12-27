## Processes

You log in to a server over SSH, start a job that needs six hours, and close the laptop. In the morning the job is gone. A colleague starts the same job in the same way, but she types `exit` before she closes her laptop, and hers has finished.

To understand the difference we need three things: where a running program comes from, how it ends, and how other programs can disturb it in between. A program is a file on the disk. A *process* is one run of it. For each run the kernel keeps a record: the memory, the open files, the owner, the current directory, and a number, the PID (process ID). Every process is created by another one, its parent, and when it ends, it leaves a last message for this parent. Between birth and death it can receive *signals*, and one of them has ended your job.

### One program, two processes

```console
$ sleep 1000 &
[1] 703
$ sleep 2000 &
[2] 704
$ ps -o pid,ppid,user,tty,stat,start,args --ppid $$
    PID    PPID USER     TT       STAT  STARTED COMMAND
    703     700 ada      pts/0    S    09:00:07 sleep 1000
    704     700 ada      pts/0    S    09:00:07 sleep 2000
    705     700 ada      pts/0    R+   09:00:07 ps -o pid,ppid,user,tty,stat,start,args --ppid 700
```

The program `sleep` exists once on the disk and now runs twice, with two PIDs. (The `&` starts it in the background, so we get the prompt back.) The column PPID holds the parent, which is our shell. TTY is the terminal the process belongs to. STAT is what it is doing at this moment, and `S` means that it is waiting for something. These letters have a note of their own, [Task-State Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/task_state_analysis.md).

The kernel shows its record of every process as a directory in `/proc`. `ps`, `top` and the others only read these files and make them pretty:

```console
$ ls -l /proc/$!/cwd /proc/$!/exe
lrwxrwxrwx 1 ada ada 0 Dec 28 09:00 /proc/704/cwd -> /home/ada
lrwxrwxrwx 1 ada ada 0 Dec 28 09:00 /proc/704/exe -> /usr/bin/sleep
$ grep -E '^(State|PPid|Uid|VmRSS|Threads)' /proc/$!/status
State:  S (sleeping)
PPid:   700
Uid:    1000    1000    1000    1000
VmRSS:      1928 kB
Threads:        1
```

`$!` is the PID of the last background command. Two things in this record surprise people. The current directory belongs to each process, so a `cd` in a script does not move the shell that started the script. And the environment variables are a copy made at the start, so a change in your shell does not reach programs that already run.

### Finding a process

Without options, `ps` shows only the processes of your terminal. Two old habits show all of them, `ps aux` and `ps -ef`. The first has the memory and CPU columns, the second the parent:

```console
$ ps aux | head -3
USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root           1 10.3  1.3  23164 13860 ?        Ss   09:00   0:00 /sbin/init
root           2  0.0  0.0      0     0 ?        S    09:00   0:00 [kthreadd]
$ ps -ef | grep -E 'PID|sshd'
UID          PID    PPID  C STIME TTY          TIME CMD
root         579       1  0 09:00 ?        00:00:00 sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 s
root         688     579  0 09:00 ?        00:00:00 sshd-session: ada [priv]
ada          696     688  0 09:00 ?        00:00:00 sshd-session: ada@notty
ada          711     700  0 09:00 pts/0    00:00:00 grep -E PID|sshd
```

A `?` as the terminal is typical for a *daemon*, a service in the background that was started by the system and not by a shell (see [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md)). A name in square brackets, such as `[kthreadd]`, is a thread of the kernel itself and has no program file.

The last line is the `grep` we just typed. It finds itself, because its own command line contains the word. For this reason, and because it is shorter, use `pgrep` when you look for a name. `-a` adds the command line, `-l` the name, `-u ada` limits the search to a user, and `-n` takes the newest:

```console
$ pgrep -a sshd
579 sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups
688 sshd-session: ada [priv]
696 sshd-session: ada@notty
$ pgrep systemd-journald
pgrep: pattern that searches for process name longer than 15 characters will result in zero matches
Try `pgrep -f' option to match against the complete command line.
$ pgrep -af systemd-journald
284 /usr/lib/systemd/systemd-journald
```

The kernel keeps only 15 characters of the name, so the journal is called `systemd-journal` there. `-f` searches the whole command line instead.

In scripts, let `ps` print exactly what you need. `-o` chooses the columns, an equals sign removes the heading, `-p` takes a PID, `-u` a user, and `--sort` orders the lines:

```console
$ ps -o ppid= -p $$
    699
$ ps -u ada -o pid,rss,etime,comm --sort=-rss | head -4
    PID   RSS     ELAPSED COMMAND
    659 12028       00:00 systemd
    696  7000       00:00 sshd-session
    716  3964       00:00 ps
```

To watch processes instead of listing them once, use `top` or `htop`. They are described in [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md).

### How a process is born

Linux has no system call "run this program". There are two calls, and each does half of the work. *fork* makes a copy of the process that calls it. *exec* replaces the program in the calling process by another one. A shell that runs `ls` first copies itself, and then the copy turns into `ls`. On Linux, `fork` is done by a system call named `clone`. We let `strace -f -ttt` write down the calls and their times:

![The shell copies itself, the copy becomes ls, the shell waits and gets the exit status](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/processes_spawn.svg)

The detour through a copy looks wasteful, but the memory is not really copied. Parent and child share it until one of them writes. And the detour has a purpose. Between the two calls the child is still under the control of the shell's code, and this is the moment in which the shell sets up a redirection such as `> out.txt`, changes the user, or lowers the priority. `ls` starts in a prepared world and knows nothing about it.

In C it looks like this:

```console
$ cat > spawn.c <<'EOF'
> #include <stdio.h>
> #include <stdlib.h>
> #include <sys/wait.h>
> #include <unistd.h>
> 
> int main(void) {
>   pid_t pid = fork();
>   if (pid == -1) {
>     perror("fork");
>     return EXIT_FAILURE;
>   }
>   if (pid == 0) {  /* only the child gets 0 */
>     execlp("ls", "ls", "/srv", "/nosuch", (char *)NULL);
>     perror("execlp");  /* reached only if exec failed */
>     _exit(127);
>   }
>   int status;
>   waitpid(pid, &status, 0);
>   printf("I am %d, my child %d ended with %d\n", getpid(), pid, WEXITSTATUS(status));
>   return EXIT_SUCCESS;
> }
> EOF
$ cc -Wall -Wextra spawn.c -o spawn
$ ./spawn
ls: cannot access '/nosuch': No such file or directory
/srv:
I am 730, my child 731 ended with 2
```

`fork` is called once and returns twice, in the parent with the PID of the child and in the child with 0. After a successful `exec` there is nothing to return to, because the old program is gone, but the PID stays. `system`, `popen` and `posix_spawn` wrap these steps for you, and so does `subprocess` in Python.

Not every command needs a new process. Builtins such as `cd` and `echo` are done by the shell itself, and `type cd` tells you whether a command is one of them.

The parents form a tree with one root, PID 1. The kernel starts this process itself, on most distributions it is `systemd`, and it starts the services. (The threads of the kernel hang below PID 2, `kthreadd`.) `pstree` draws the tree or a branch of it, and `ps fax` does it with more columns:

```console
$ pstree -p $$
bash(700)─┬─pstree(732)
          ├─sleep(703)
          └─sleep(704)
```

What if the parent ends first? We start a `sleep` in a subshell that ends at once:

```console
$ (sleep 500 & ps -o pid,ppid,comm -C sleep --sort=-pid | head -2)
    PID    PPID COMMAND
    734     733 sleep
$ sleep 0.2
$ ps -o pid,ppid,comm -C sleep --sort=-pid | head -2
    PID    PPID COMMAND
    734       1 sleep
```

The orphan is adopted by PID 1. (A process can also volunteer to adopt the orphans below it. On a desktop `systemd --user` does this, so there you may see its PID instead of 1.)

### How it ends

When a process ends, it leaves one number between 0 and 255, the *exit status*. 0 means success, and everything else some kind of failure. The shell keeps the last one in `$?`:

```console
$ ls /srv; echo $?
0
$ ls /nosuch; echo $?
ls: cannot access '/nosuch': No such file or directory
2
$ nosuch; echo $?
bash: nosuch: command not found
127
```

By convention 127 is "command not found", 126 is "found, but not allowed to run", and a value above 128 tells of a violent death, as we will see in a moment.

The parent has to collect the number with the call `wait`. Until it does, the kernel keeps the dead child in the process table. Such an entry is called a *zombie*, and it cannot be killed, because it is dead already. When a zombie is a problem and what to do about it is explained in [Task-State Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/task_state_analysis.md).

In the shell, `wait` does the same for background jobs. With a PID or a job it also returns the exit status, and this makes parallel scripts simple:

```console
$ (sleep 1; exit 0) & first=$!
[3] 743
$ (sleep 2; exit 7) & second=$!
[4] 745
$ wait $first; echo "first: $?"
[3]-  Done                    ( sleep 1; exit 0 )
first: 0
$ wait $second; echo "second: $?"
[4]+  Exit 7                  ( sleep 2; exit 7 )
second: 7
```

### Signals: asking and forcing

A *signal* is a number that the kernel delivers to a process, and that interrupts whatever the process is doing. For most signals a program can decide what happens then. Here is a script with a temporary file that it wants to remove in the end:

```console
$ cat > report.sh <<'EOF'
> #!/bin/bash
> tmp=/tmp/report.tmp
> trap 'rm $tmp; echo "cleaned up"; exit 1' TERM INT
> echo "half a report" > $tmp
> while true; do sleep 0.2; done
> EOF
$ chmod +x report.sh
$ ./report.sh &
[3] 749
$ sleep 0.5
$ kill $!
$ wait $!
cleaned up
[3]+  Exit 1                  ./report.sh
$ ls /tmp/report.tmp
ls: cannot access '/tmp/report.tmp': No such file or directory
```

`kill` is badly named. It sends a signal, by default `SIGTERM`, which asks a process to end. The script caught it (that is what `trap` does), removed its file and left. Now the hard way:

```console
$ ./report.sh &
[3] 758
$ sleep 0.5
$ kill -KILL $!
$ wait $!; echo $?
[3]+  Killed                  ./report.sh
137
$ ls /tmp/report.tmp
/tmp/report.tmp
```

`SIGKILL`, also written `kill -9`, never reaches the program. The kernel just ends it. Nothing is cleaned up, buffers are not written, a database has to repair itself at the next start. So the order is always the same: `kill`, wait some seconds, and only then `kill -9`. It is also what `systemctl stop` does, with 90 seconds in between by default.

The status 137 is 128 plus 9, the number of the signal. If you see 137 in the log of a service or container, somebody sent a `SIGKILL`, and often it was the kernel itself because the memory ran out. 143 is 128 plus 15, a `SIGTERM`.

These are the signals you will meet. `kill -l` lists all of them.

| Signal | Number | Sent by | Without a handler |
| --- | --- | --- | --- |
| `HUP` | 1 | the terminal, when it is closed | ends the process |
| `INT` | 2 | `Ctrl+C` | ends the process |
| `QUIT` | 3 | `Ctrl+\` | ends it with a core dump |
| `KILL` | 9 | you, the kernel | ends the process, cannot be caught |
| `TERM` | 15 | `kill`, `systemctl stop`, shutdown | ends the process |
| `CHLD` | 17 | the kernel, when a child has ended | ignored |
| `CONT` | 18 | `fg`, `bg` | continues a stopped process |
| `STOP` | 19 | you | stops the process, cannot be caught |
| `TSTP` | 20 | `Ctrl+Z` | stops the process |

`HUP` means "hang up" and goes back to telephone lines. A daemon has no terminal that could be closed, so many of them, such as nginx and sshd, use it for something else: read the configuration again.

`STOP` and `CONT` freeze a process and thaw it, for example to give way to something more urgent. A frozen process does not react to `TERM` either:

```console
$ sleep 3000 &
[3] 764
$ kill -STOP $!; sleep 0.1
[3]+  Stopped                 sleep 3000
$ kill $!
$ ps -o pid,stat,comm -p $!
    PID STAT COMMAND
    764 T    sleep
$ kill -CONT $!; sleep 0.2
[3]+  Terminated              sleep 3000
```

The `T` means stopped. The `TERM` was waiting all the time and was delivered as soon as the process ran again. Only `KILL` does not wait. (With a job number, `kill %3`, Bash sends the `CONT` for you.)

You may signal your own processes, and root may signal all of them. Signal 0 is not sent at all, but the check is made, so it answers the question "is it still there, and is it mine?":

```console
$ kill -0 1
bash: kill: (1) - Operation not permitted
$ kill -0 99999
bash: kill: (99999) - No such process
```

PID 1 is protected in a further way. The kernel gives it only those signals for which it has a handler. Not even root can remove it with `kill -9 1`.

`pkill` takes the same options as `pgrep` and sends a signal to everything it finds. Look first with `pgrep -a`, since `pkill -f report` also hits the editor in which you have `report.txt` open.

### Process groups, and what Ctrl+C hits

If you press `Ctrl+C` during `sort big | uniq -c | less`, all three programs get the signal. The shell puts the processes of a pipeline into one *process group*, and the terminal sends its signals to the group in the foreground:

```console
$ sleep 301 | sleep 302 &
$ ps -o pid,ppid,pgid,sid,stat,args -C sleep | grep -E 'PID|30[12]'
    PID    PPID    PGID     SID STAT COMMAND
    768     700     768     700 S    sleep 301
    769     700     768     700 S    sleep 302
$ kill -INT -- -$(pgrep -f 'sleep 301'); sleep 0.2
[3]+  Interrupt               sleep 301 | sleep 302
```

The PGID is the PID of the first process in the group. A negative number for `kill` means "the whole group", and `--` keeps `kill` from reading it as an option. Two more numbers are special, and both are dangerous. `kill 0` signals your own group, and `kill -- -1` everything you are allowed to signal, which as root is the whole system except PID 1.

The SID in the fourth column is the *session*, all groups that were started from one login. We will need it in a minute.

### Jobs: several programs in one terminal

A program in the foreground owns the keyboard. Put `&` behind a command, and it runs in the background as a *job* of this shell:

```console
$ jobs -l
[1]-   703 Running                 sleep 1000 &
[2]+   704 Running                 sleep 2000 &
$ sleep 5 &
[3] 774
$ kill -STOP %3; sleep 0.1
[3]+  Stopped                 sleep 5
$ jobs
[1]   Running                 sleep 1000 &
[2]-  Running                 sleep 2000 &
[3]+  Stopped                 sleep 5
```

We have sent `STOP` by hand here. Normally you press `Ctrl+Z` while the program is in the foreground, with the same result: it stops, and you have your prompt back. `bg` lets it go on in the background and `fg` brings it to the front:

```console
$ bg %3; sleep 0.1; jobs
[3]+ sleep 5 &
[1]   Running                 sleep 1000 &
[2]-  Running                 sleep 2000 &
[3]+  Running                 sleep 5 &
$ fg %3
sleep 5
$ kill %1; sleep 0.1
[1]-  Terminated              sleep 1000
$ jobs
[2]+  Running                 sleep 2000 &
```

`%3` is a job number and only this shell knows it. `kill %1` and `kill 1` are very different things. Without a number, `fg` and `bg` take the job with the `+`. Bash prefers a stopped job for it.

A job in the background can still write to your terminal, right into what you are typing, so give it a file: `./report.sh > report.log 2>&1 &`. It cannot read from the terminal. If it tries, it is stopped:

```console
$ cat &
[3] 778
$ sleep 0.2
[3]+  Stopped                 cat
$ kill -KILL %%; sleep 0.1
[3]+  Killed                  cat
```

If a background job shows up as "Stopped" for no visible reason, it probably wants to ask you something.

### After you have logged out

Back to the lost job. We logged in over SSH as a user `ben`, started a job in different ways and ended the login, once by typing `exit` and once by cutting the connection. 15 seconds later we looked whether the job was still there:

![Table of jobs that survive a logout or a lost connection](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/processes_logout.svg)

If the connection is lost, the terminal disappears, and the kernel sends `SIGHUP` to the shell. Bash passes it on to all its jobs and ends. That was your job. If you type `exit`, there is no signal. Bash just ends, and the jobs in the background become orphans and continue. (With `shopt -s huponexit`, a login shell sends `HUP` in this case too. By default it is off.)

You can protect a job in several ways. `nohup` starts it with `HUP` ignored, and writes its output to `nohup.out` if it would have gone to the terminal. `disown` removes a job that already runs from the list of the shell, which then does not signal it. `setsid` starts it in a session of its own. This is all right for something that runs once. For work that you want to look at again, use a terminal multiplexer, `tmux` or `screen`: it keeps the terminal alive on the server, and you attach to it from anywhere.

`systemd-run --user` starts the job as a service, with its output in the journal. But look at the picture. The services of a user are stopped some seconds after his last logout, unless an administrator has allowed them to stay with `loginctl enable-linger ben`. And a system with `KillUserProcesses=yes` in `/etc/systemd/logind.conf` ends everything at logout. Debian and Red Hat ship it with `no`.

If the job has to run every night, or must start again after a reboot, none of this is right. Write a service or a timer.

### Who gets the CPU

As long as there are free CPUs, priorities do nothing. They matter when more processes want to run than there are CPUs. Then the scheduler divides the time, and the *nice* value of each process says how modest it is, from 19 (takes what is left) to -20 (takes most of it). The default is 0.

```console
$ nice -n 10 sleep 600 &
[3] 781
$ sleep 0.1; ps -o pid,ni,comm -p $!
    PID  NI COMMAND
    781  10 sleep
$ renice -n 15 -p $!
781 (process ID) old priority 10, new priority 15
$ renice -n 5 -p $!
renice: failed to set priority for 781 (process ID): Permission denied
$ sudo renice -n -5 -p $!
781 (process ID) old priority 15, new priority -5
```

`nice` starts a new program and `renice` changes one that runs. You may only become nicer. The way back is closed for normal users, even for their own processes, because it needs the privilege `CAP_SYS_NICE`, which root has.

What does a step mean? The kernel gives each process a weight, 1024 for nice 0, and divides it by about 1.25 for every step up. Two busy processes with the weights $w_1$ and $w_2$ on one CPU get the time in this proportion. If the first has nice 0 and the second nice $n$, the second gets

$$\frac{w_2}{w_1+w_2} = \frac{1}{1+1.25^n}$$

For $n=5$ this is $1/(1+3.05)$, or 25 %, and for $n=19$ it is 1.4 %. We measured it with two endless loops on one CPU:

![CPU share of a nice process, in one login it follows the curve, in two logins it stays at 50 percent](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/processes_nice.svg)

The blue points lie on the curve. The orange ones may surprise you. The same two loops, started from two different SSH logins, get about half of the CPU each, whatever their nice values are. The reason is that `systemd` puts every login, and every user, into its own control group. The kernel divides the CPU between the groups first, in equal parts, and looks at nice only inside a group. So `nice` helps against your own other work in the same terminal. It does not protect the web server from your backup, and it does not protect you from other users.

Between groups there is a weight too, and for a service you can set it, for example `CPUWeight=20`. Against the default of 100 this gives a sixth of a contested CPU. `CPUQuota=30%` is a hard limit, 30 % of one CPU, even if nobody else wants it. How to change the settings of a service is described in [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md).

There are also *real-time* policies, which you set with `chrt`. A process with `SCHED_FIFO` runs before all normal processes, for as long as it likes. Audio and control software needs this, but one endless loop with such a policy can make a machine unusable. For the disk there is `ionice`, see [Disk I/O Analysis](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md).

### Exercises

**1.** This program prints "start" once. Why is it there twice when you send the output through a pipe?

```console
$ cat > start.c <<'EOF'
> #include <stdio.h>
> #include <unistd.h>
> 
> int main(void) {
>   printf("start\n");
>   fork();
>   return 0;
> }
> EOF
$ cc start.c -o start
$ ./start
start
$ ./start | cat
start
start
```

<details>
<summary>Answer</summary>

`fork` copies the memory, and with it the output that `printf` has collected but not written yet. On a terminal the C library writes at the end of every line, so the buffer is empty at the `fork`. Into a pipe it writes only when the buffer is full or the program ends. Then both processes have "start" in their buffer, and both write it. The remedy is `fflush(stdout)` before the `fork`.

</details>

**2.** Why must `cd` be a builtin of the shell? What would a program `/usr/bin/cd` do?

<details>
<summary>Answer</summary>

It would run in a child process, change the current directory of this child, and end. The directory of the shell would be the same as before, because each process has its own. For the same reason a script cannot set a variable in the shell that calls it, unless you run it with `source`.

</details>

**3.** Write a loop that starts three `sleep` commands with different times in parallel, waits for all of them and prints how long it took. What do you expect for 1, 2 and 3 seconds?

<details>
<summary>Answer</summary>

```bash
SECONDS=0
for n in 1 2 3; do sleep $n & done
wait
echo "$SECONDS seconds"
```

About 3 seconds, the time of the longest one. `wait` without an argument waits for all children, but always returns 0. If you need to know which one failed, keep the PIDs and wait for each of them.

</details>

**4.** A program does not react to `Ctrl+C`, and not to `kill` either. Name three possible reasons and how to tell them apart.

<details>
<summary>Answer</summary>

`ps -o stat -p PID` separates them. With `T` the process is stopped, and the signal waits until you send `CONT`. With `D` it waits in the kernel, usually for a disk or a network filesystem, and takes no signal until that is over. With `S` or `R` it probably ignores or catches the signals. `grep Sig /proc/PID/status` shows this, as a bit mask in `SigIgn` and `SigCgt`. Only in this last case, and for `T`, does `kill -9` help at once.

</details>

**5.** You started a long job in the foreground over SSH, and now you have to leave. How do you save it without starting again?

<details>
<summary>Answer</summary>

`Ctrl+Z`, `bg`, then `disown`. The job survives now even if the connection is cut. Its output still goes to the old terminal and is lost. If the job writes a lot, it may end with an error when it writes to a terminal that does not exist any more. Next time start `tmux` first.

</details>
