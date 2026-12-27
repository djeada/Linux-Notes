## Cron

You have written a script that makes a backup. In the terminal it works. You add a line to your crontab so that it runs every night at half past two, and go home. A month later you need the backup, and there is none. There was no error message either.

This happens to nearly everybody once, and it is no bad luck. It follows from the way cron works, which is quickly told. Cron is a service that wakes up once a minute, compares the clock with a table, and starts the commands whose line matches. It starts them without a terminal, with an almost empty environment, and nobody is watching. We will build the backup job again, see it fail for each of these reasons, and repair it.

### A first job

On servers cron is usually there. On small systems you install it, as the package `cron` on Debian and Ubuntu, and `cronie` on Red Hat systems, where the service is called `crond`.

Every user has a table of his own, the *crontab*. The command with the same name shows and changes it:

```console
$ crontab -l
no crontab for ada
$ echo '* * * * * date >> ticks.txt' | crontab -
$ crontab -l
* * * * * date >> ticks.txt
$ sleep 65; cat ticks.txt
Mon Dec 28 09:01:01 UTC 2026
```

`crontab -` reads the whole table from the standard input and replaces the old one. Normally you would type `crontab -e`, which opens the table in an editor. Both check the lines before they accept them, and cron notices the change by itself, so no restart is needed.

Be careful with `crontab -r`. It deletes the whole table without a question, and `r` is next to `e` on the keyboard. A good habit is to keep the table in a file, `~/my.cron`, together with your other notes and scripts, and to load it with `crontab ~/my.cron`. Then you also have a copy. (New versions of cronie keep the last table in `~/.cache/crontab` when you replace it.)

### Five fields

A line has five fields for the time, and the rest is the command.

| Field | Values | |
| --- | --- | --- |
| minute | 0-59 | |
| hour | 0-23 | |
| day of the month | 1-31 | |
| month | 1-12 | or `jan` to `dec` |
| day of the week | 0-7 | or `sun` to `sat`; 0 and 7 are both Sunday |

`*` is every value, `1,15` is a list, `1-5` a range, and `*/15` takes every 15th value of the range. So these are:

```text
30 2 * * *        every day at 02:30
30 7 * * 1-5      Monday to Friday at 07:30
0 8-16/2 * * *    at 8, 10, 12, 14 and 16 o'clock
*/15 * * * *      at minute 0, 15, 30 and 45 of every hour
15 22 1 * *       on the first of every month at 22:15
0 0 1 1 *         on New Year's Day at midnight
```

Read a line as a pattern for the clock, not as an interval. `*/15` does not mean "15 minutes after the last time". It means "whenever the minute can be divided by 15". This makes a difference as soon as the numbers do not fit. `*/40` runs at minute 0 and 40, and then at 0 again, 20 minutes later. For "every 40 minutes" you need another tool, a systemd timer with `OnUnitActiveSec=40min`.

The two fields for the day have a rule of their own. If you set both, the job runs when *either* of them matches. `0 9 13 * 5` is not Friday the 13th. We set the clock of a machine to every day of March 2027 and wrote down when Debian's cron really started a job:

![Calendars of March 2027 with the days on which four different lines ran](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/cron_days.svg)

The first line gives one day and the second the four Fridays. The third gives all five of them. The last line is the exception that nobody expects. `*/2` looks like a restriction, but the field begins with a star, and for this rule cron looks only at the first character. So both conditions must hold, and the job runs on the Fridays with an odd date, the 5th and the 19th.

If you need both conditions, let cron check one and the command the other: `0 9 13 * * [ $(date +\%u) = 5 ] && ...`.

There are names for the common cases: `@hourly`, `@daily`, `@weekly`, `@monthly`, `@yearly`, and `@reboot` for once after every start.

### Why it works in the terminal and not in cron

Now the backup. The script lies in `~/bin`, which is in our PATH, and gets the date as its argument:

```console
$ cat > bin/backup.sh <<'EOF'
> #!/bin/bash
> tar -czf "$HOME/backup-$1.tar.gz" -C "$HOME" notes
> EOF
$ chmod +x bin/backup.sh
$ export PATH=$HOME/bin:$PATH
$ backup.sh $(date +%F)
$ ls
backup-2026-12-28.tar.gz
bin
notes
ticks.txt
$ rm backup-*
```

In cron we let it run every minute for the test, so that we need not wait for the night:

```console
$ echo '* * * * * backup.sh $(date +%F)' | crontab -
$ sleep 65; ls
bin
notes
ticks.txt
```

Nothing. Did cron start it at all? It writes a line to the journal for every start. (On Red Hat systems the unit is `crond`, and the lines are also in `/var/log/cron`.)

```console
$ sudo journalctl -u cron -o cat | grep CMD | tail -1
(ada) CMD (backup.sh $(date +)
```

It did, but look at what was started. The command ends in the middle of the date. In a crontab, `%` has a special meaning. The first one ends the command, and what follows is given to it as its input. If you want a percent sign, write `\%`.

And the error message? If a job prints something, cron sends it to the owner by mail, to the local mailbox on this machine:

```console
$ grep '^Subject' /var/mail/ada; tail -2 /var/mail/ada
Subject: Cron <ada@lab> backup.sh $(date +
/bin/sh: 1: Syntax error: end of file unexpected (expecting ")")
```

Here a mail server was installed together with cron. On many machines there is none. Debian's cron then writes "No MTA installed, discarding output" to the journal, and the message is gone. (Red Hat's cron puts the output itself into the journal in this case.) We will deal with that soon. First we repair the percent sign. And since we have to wait for a minute anyway, a second job writes down its whole environment:

```console
$ crontab - <<'EOF'
> * * * * * backup.sh $(date +\%F)
> * * * * * env > cron.env; pwd >> cron.env
> EOF
$ sleep 65; ls
bin
cron.env
notes
ticks.txt
$ grep 'not found' /var/mail/ada
/bin/sh: 1: backup.sh: not found
```

The next problem. In the terminal, `~/bin` is in the PATH because the shell has read its start files. Cron reads none of them, and there is not much in the environment of a job:

```console
$ cat cron.env
HOME=/home/ada
LOGNAME=ada
PATH=/usr/bin:/bin
LANG=C.UTF-8
SHELL=/bin/sh
PWD=/home/ada
/home/ada
```

The PATH has two directories. The shell is `/bin/sh`, which on Debian is not Bash, so `[[ ... ]]` and arrays do not work in the line itself. There is no `SSH_AUTH_SOCK`, no `VIRTUAL_ENV`, none of the variables from your `.bashrc`. The job starts in your home directory and not where the script lies.

You need not wait for cron to test a command under these conditions. `env -i` starts it with nothing but the variables you name:

```console
$ env -i HOME=$HOME PATH=/usr/bin:/bin /bin/sh -c 'cd; backup.sh today'
/bin/sh: 1: backup.sh: not found
$ env -i HOME=$HOME PATH=/usr/bin:/bin /bin/sh -c 'cd; $HOME/bin/backup.sh today'; ls
backup-today.tar.gz
bin
cron.env
notes
ticks.txt
```

With the full path it works. You can also set variables at the top of the crontab, such as `PATH=/home/ada/bin:/usr/bin:/bin` or `SHELL=/bin/bash`. There, cron takes the text as it is, so `$HOME` and `~` are not replaced.

### Where the messages go

A job that nobody watches must be able to complain. If mail works on the machine, use it. `MAILTO=ops@example.com` at the top of the crontab sends it to somebody who reads it, and `MAILTO=""` switches it off. For this to be useful, a job must be silent when all is well. A mail every night that says "backup finished" is no longer read after a week, and one day it says something else.

Without mail, write to a file, or better to the journal, which adds the time and limits its own size:

```console
$ crontab - <<'EOF'
> 30 2 * * * $HOME/bin/backup.sh $(date +\%F) >> $HOME/backup.log 2>&1
> * * * * * $HOME/bin/backup.sh $(date +\%F) 2>&1 | logger -t backup
> EOF
$ mv notes papers
$ sleep 65; sudo journalctl -t backup -o cat
tar: notes: Cannot stat: No such file or directory
tar: Exiting with failure status due to previous errors
$ mv papers notes
```

The order in the first line matters. `>> file 2>&1` sends the output to the file and then the errors to the same place. The other way round, `2>&1 >> file`, the errors would still go to the mail (see [Data Streams and Filters](https://github.com/djeada/Linux-Notes/blob/main/notes/pipe_and_redirect.md)).

All this tells you about jobs that fail. It does not tell you about a job that never started, because the machine was off or somebody deleted the crontab. For something as important as a backup, let another machine check whether the result is there and how old it is.

### When a job is not finished before the next one

Cron does not care whether the last run has ended. This goes well for months, while the job takes 50 seconds, and the data grow. We took a job that reads 79 MB, limited its disk to 1 MB per second, so that it needs 80 seconds, and started it every minute, once as it is and once with a lock:

![Without a lock the runs pile up and each takes longer, with flock every second start is skipped and each run takes 80 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/cron_overlap.svg)

Every bar is one run. Without the lock, the first run took 102 seconds, the second 160 and the third 200, because they share the disk. After six minutes three of them were working at the same time (the arrows are those that had not finished when we stopped looking). It cannot get better by itself. Each minute brings 79 MB of new work, and the disk can do 60, so 19 MB are left over every time. In the end there are hundreds of processes, and the server stands still. With the lock, every second start was skipped, and each run took its 80 seconds.

`flock -n FILE COMMAND` takes a lock on the file and runs the command. If the lock is taken, it gives up at once, and this start is skipped. When the command ends, for whatever reason, the kernel releases the lock, so there is no stale lock file after a crash. In a crontab it looks like this:

```text
* * * * * flock -n /run/lock/report.lock $HOME/bin/report.sh
```

If all machines of a company start their backup at 02:00, there is a different kind of pile, on the backup server. Choose an odd minute, or put `sleep $((RANDOM \% 600))` in front of the command (with `SHELL=/bin/bash`, since `RANDOM` is unknown to `sh`).

### Tables of the system

Jobs of the system do not belong into the crontab of root, where nobody finds them. There are two better places. A file in `/etc/cron.d` has lines like a crontab, with one more field, the user who runs the command:

```console
$ echo '15 3 * * * backup /usr/local/bin/backup.sh' | sudo tee /etc/cron.d/backup
15 3 * * * backup /usr/local/bin/backup.sh
$ grep -v '^#' /etc/crontab
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

17 *    * * *   root    cd / && run-parts --report /etc/cron.hourly
25 6    * * *   root    test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.daily; }
47 6    * * 7   root    test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.weekly; }
52 6    1 * *   root    test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.monthly; }
```

`/etc/crontab` has this format, too. (If you copy such a line into your own crontab, cron tries to run a program called `root`.) A package or a tool like Ansible can place a file there and remove it again, without touching anything else.

The lines in `/etc/crontab` on Debian show the second place. Scripts in `/etc/cron.hourly`, `cron.daily`, `cron.weekly` and `cron.monthly` are started by `run-parts` once per hour, day, week or month. The time is chosen by the system. You only put a script there and make it executable. But there is a trap in the name:

```console
$ sudo cp bin/backup.sh /etc/cron.daily/backup.sh
$ sudo cp bin/backup.sh /etc/cron.daily/backup
$ run-parts --test /etc/cron.daily
/etc/cron.daily/0anacron
/etc/cron.daily/apt-compat
/etc/cron.daily/backup
/etc/cron.daily/dpkg
/etc/cron.daily/exim4-base
/etc/cron.daily/man-db
```

`backup.sh` is not in the list. On Debian and Ubuntu, `run-parts` ignores all files with a dot in their name, so that leftovers such as `backup.dpkg-old` are not executed. Red Hat has its own `run-parts`, which would start `backup.sh`. A name without a dot is right everywhere.

Who may use `crontab` is regulated by two files. If `/etc/cron.allow` exists, only the users listed there may. If only `/etc/cron.deny` exists, all but the users in it. Without either, everybody may on Debian. This is about the command only. A table that is already there continues to run.

### Computers that are not always on

Cron does not look back. If the machine is off at 02:30, the job of this day does not take place. For a laptop, `/etc/cron.daily` would mean "nearly never". This is what *anacron* is for. It does not know times, only days. For each job it notes the date of the last run, and when it is started, it runs the jobs for which too many days have passed.

Each line of its table has the period in days, a delay in minutes after the start of anacron, a name, and the command. We write a small table of our own and look at five mornings on which the machine was switched on:

```console
$ mkdir spool
$ cat > my.tab <<'EOF'
> 1 0 backup   echo "$(date +%F) backup" >> $HOME/days.txt
> 7 0 cleaning echo "$(date +%F) cleaning" >> $HOME/days.txt
> EOF
$ for day in 01 02 05 06 20; do
>     sudo date -s "2027-03-$day 08:00:00" > /dev/null
>     /usr/sbin/anacron -d -n -t $PWD/my.tab -S $PWD/spool 2> /dev/null
> done
$ sort days.txt
2027-03-01 backup
2027-03-01 cleaning
2027-03-02 backup
2027-03-05 backup
2027-03-06 backup
2027-03-20 backup
2027-03-20 cleaning
$ head spool/*
==> spool/backup <==
20270320

==> spool/cleaning <==
20270320
```

The backup ran on each of the five days, and the cleaning on the first and on the 20th. The days in between are not made up for: after two weeks off, the job runs once and not fourteen times. (`-n` ignores the delays, `-f` would run everything, due or not, `-s` one job after the other, and `-u` only writes down today's date. The jobs start in the directory `/`, therefore the full path to `days.txt`.)

The real table is `/etc/anacrontab`, the dates are in `/var/spool/anacron`, and the jobs are the directories `cron.daily`, `cron.weekly` and `cron.monthly`. On Red Hat systems anacron is normally installed and does this work also on servers, at a random time in the early morning. On Debian you install it on laptops, and `/etc/crontab` steps back when it finds it, as you have seen above.

### The night in which the clock changes

Twice a year there is an hour that does not exist, or one that comes twice. In central Europe the clock jumps from 02:00 to 03:00 in March, and in October the time from 02:00 to 03:00 passes twice. What happens with a job at 02:30? We set the clocks of a Debian and an AlmaLinux machine to these nights and tried two lines, one with a fixed time and one with a star. Both systems did the same:

| | `30 2 * * *` | `*/30 * * * *` |
| --- | --- | --- |
| March, 02:30 does not exist | runs at 03:00, as soon as the clock has jumped | goes on with 03:00 |
| October, 02:30 comes twice | runs the first time only | runs both times |

So a daily job is neither lost nor done twice. (The manual page of cronie says otherwise, but this is what it did.) You cannot rely on this everywhere, though. Other versions of cron, such as the small one in BusyBox, need not be so careful.

If you want to have no surprises, keep the clocks of servers on UTC, or do not plan anything between two and three o'clock. The time zone is the one of the system. In cronie a line `CRON_TZ=Asia/Tokyo` changes it for the lines below. Debian's cron does not know this.

### Cron or a systemd timer?

On a system with systemd, timers can do everything cron does, and some things it cannot. A timer starts a service, so the output is in the journal under its name, two runs never overlap, limits for memory and CPU are possible, `systemctl list-timers` shows the last and the next run, and `Persistent=true` catches up on a missed one, as anacron does. The price is two files instead of one line. My advice: for a small job of your own take cron, and for a service of a server take a timer. How to write one is in [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md). Its notation for times is different, and `systemd-analyze` explains it:

```console
$ systemd-analyze calendar 'Mon..Fri 07:30' | head -3
  Original form: Mon..Fri 07:30
Normalized form: Mon..Fri *-*-* 07:30:00
    Next elapse: Mon 2027-03-22 07:30:00 UTC
```

For something that should happen only once, there is `at` (a package of its own): `echo "$HOME/bin/backup.sh now" | at 23:00`.

### Exercises

**1.** When do these run? `0 0 1 */3 *`, `0 22 * * 1-5`, `5,35 * * * *`, `0 12 * * 0,6`

<details>
<summary>Answer</summary>

At midnight on the first of January, April, July and October. At 22:00 from Monday to Friday. Twice in every hour, at five past and at 25 to. At noon on Saturday and Sunday.

For the first one, remember that `*/3` counts from the beginning of the range. Months start with 1, so the values are 1, 4, 7 and 10. Hours start with 0, and `*/3` there is 0, 3, 6 and so on.

</details>

**2.** Write a job that warns when the root filesystem is more than 80 % full, every hour, and says nothing otherwise.

<details>
<summary>Answer</summary>

```bash
#!/bin/bash
used=$(df --output=pcent / | tail -1 | tr -dc 0-9)
if (( used > 80 )); then
    echo "/ on $(hostname) is $used % full. The largest directories:"
    du -xh --max-depth=2 / 2> /dev/null | sort -h | tail -5
fi
```

With the line `7 * * * * /usr/local/bin/disk-check` for root and `MAILTO` set, you get a mail only when there is something to do. If you put these lines directly into the crontab, the percent sign would need its backslash. In a script it does not. Do you want one mail per hour for a whole weekend? If not, the script has to remember that it has already warned, for example with a file in `/run`.

</details>

**3.** A colleague's job is `0 4 1,15 * * /usr/bin/apt update && /usr/bin/apt upgrade -y` in his own crontab. Find at least two problems.

<details>
<summary>Answer</summary>

It is not the crontab of root, so both commands fail for lack of permission. `apt` is made for people and warns that its output may change, and scripts should use `apt-get`. An upgrade can also ask questions about changed configuration files, and here nobody answers. The package `unattended-upgrades` solves exactly this task, with security updates every day instead of twice a month.

</details>

**4.** A job is to run on the last day of every month. The day may be 28, 29, 30 or 31. How do you write this?

<details>
<summary>Answer</summary>

Let cron start it on all candidates and check whether tomorrow is the first: `0 23 28-31 * * [ "$(date -d tomorrow +\%d)" = 01 ] && $HOME/bin/report.sh`. If the condition is false, the line ends silently.

</details>

**5.** After a reboot, the line `@reboot $HOME/bin/tunnel.sh` starts a script that cannot reach the network, although it works by hand. Why?

<details>
<summary>Answer</summary>

`@reboot` means "when the cron service starts", and at this moment the network may not be ready. You could put `sleep 30` in front, which is a guess. A systemd service with `After=network-online.target` and `Wants=network-online.target` waits for the right thing, and `Restart=on-failure` starts the tunnel again when it breaks.

</details>
