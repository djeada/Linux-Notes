## Log Files and Journals

Tuesday morning, eight o'clock. A customer writes: "Your shop was broken last night, at about three." The shop works. Nobody was awake at three. What happened?

Computers have an advantage here over most witnesses. Every program that does something important writes a line about it, with the time, whether or not anybody is reading. These lines are the *log*. The difficulty is not to have them, but to find the five that matter among some hundred thousand. For this you need to know where the messages go, how to ask for the right ones, and how long they are kept.

This is the night of our small shop. We will find out step by step what the picture shows:

![The access log of nginx shows errors from three o'clock on, the kernel killed the shop in the same second, and the journal shows that it started again 8 seconds later](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/log_night.svg)

### The night at the shop

The shop is a program that runs as the service `shop`. In front of it stands the web server nginx, which takes the requests and passes them on. nginx writes one line per request into a text file of its own:

```console
$ sudo tail -n 2 /var/log/nginx/access.log
203.0.113.8 - - [29/Dec/2026:03:07:23 +0000] "GET / HTTP/1.1" 200 17 "-" "curl/8.14.1"
203.0.113.9 - - [29/Dec/2026:03:07:56 +0000] "GET /cake HTTP/1.1" 200 18 "-" "curl/8.14.1"
```

First the address of the visitor, then the time, the request, the status and the number of bytes. 200 means that all went well. Codes from 500 on mean that the server had a problem. The status is the ninth word, so we can count:

```console
$ sudo awk '{print $9}' /var/log/nginx/access.log | sort | uniq -c
     42 200
      1 404
      6 502
$ sudo awk '$9 >= 500 {print $1, $4, $7, $9}' /var/log/nginx/access.log
127.0.0.1 [29/Dec/2026:03:00:00 /report?year=2026 502
203.0.113.8 [29/Dec/2026:03:00:02 / 502
203.0.113.8 [29/Dec/2026:03:00:02 /bread 502
203.0.113.8 [29/Dec/2026:03:00:02 /bread 502
203.0.113.8 [29/Dec/2026:03:00:03 / 502
203.0.113.8 [29/Dec/2026:03:00:03 /cake 502
```

The customer is right. Six requests failed, all within four seconds, and the first one was not from a customer but from this machine itself, `127.0.0.1`. 502 means "bad gateway": nginx is fine, but the program behind it did not answer. (503 would be "I am overloaded", 504 "it took too long".) nginx has a second file for its own problems:

```console
$ sudo grep -o 'error.*client: [0-9.]*' /var/log/nginx/error.log | head -n 2
error] 902#902: *63 upstream prematurely closed connection while reading response header from upstream, client: 127.0.0.1
error] 902#902: *65 connect() failed (111: Connection refused) while connecting to upstream, client: 203.0.113.8
```

At the first request the shop hung up in the middle, and after that nobody was there any more. So we ask for the messages of the shop. They are not in a file but in the *journal*, the log of systemd, and `journalctl` is the tool to read it:

```console
$ sudo journalctl -u shop --since "2026-12-29 02:59" --until "2026-12-29 03:05"
Dec 29 03:00:00 lab python3[873]: report: loading all orders into memory
Dec 29 03:00:00 lab systemd[1]: shop.service: A process of this unit has been killed by the OOM killer.
Dec 29 03:00:00 lab systemd[1]: shop.service: Main process exited, code=killed, status=9/KILL
Dec 29 03:00:00 lab systemd[1]: shop.service: Failed with result 'oom-kill'.
Dec 29 03:00:00 lab systemd[1]: shop.service: Consumed 82ms CPU time, 100M memory peak.
Dec 29 03:00:08 lab systemd[1]: shop.service: Scheduled restart job, restart counter is at 1.
Dec 29 03:00:08 lab systemd[1]: Started shop.service - Bread shop.
Dec 29 03:00:08 lab python3[1396]: shop is open
```

This tells nearly everything. Somebody asked for a report, the shop loaded all orders into memory, and the *OOM killer*, which is the kernel's answer to a lack of memory, ended it. Eight seconds later systemd started it again. The kernel has more details:

```console
$ sudo journalctl -k -g 'out of memory' -o cat
Memory cgroup out of memory: Killed process 873 (python3) total-vm:335212kB, anon-rss:102008kB, file-rss:8988kB, shmem-rss:0kB, UID:999 pgtables:280kB oom_score_adj:0
```

About 100 MB were in use, and that is exactly the limit that this service has. And who wants a report at three in the morning? systemd writes a line when it starts something:

```console
$ sudo journalctl -t systemd -g "^Starting" --since "2026-12-29 02:59" --until "2026-12-29 03:01" -o cat
Starting report.service - Report of the year...
$ systemctl cat report.timer | grep OnCalendar
OnCalendar=*-*-* 03:00
```

A timer. Tomorrow at three it will happen again, unless the report needs less memory or the shop gets more. No single log had the whole story. nginx knew who was affected, the shop knew what it was doing, the kernel knew the cause, and the clock connected them. Work in this order: first the time and the symptom, then all logs at this time.

### Where messages go

![Programs, services and the kernel send their messages to journald, which writes the journal and passes them on to rsyslog, which writes text files or sends them to another machine. nginx writes its own files](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/log_paths.svg)

There is one collecting point. `systemd-journald` gets what services print, what programs send to the system log, and what the kernel says. It stores each message together with things that it has found out itself. `-o verbose` shows them:

```console
$ sudo journalctl -u shop -n 1 -o verbose | grep -E ' (PRIORITY|_PID|_UID|_EXE|_SYSTEMD_UNIT|_TRANSPORT|MESSAGE)='
    PRIORITY=6
    _TRANSPORT=stdout
    MESSAGE=shop is open
    _UID=999
    _EXE=/usr/bin/python3.13
    _SYSTEMD_UNIT=shop.service
    _PID=1396
```

The fields that begin with `_` come from journald and not from the program. A program can lie in its message, but not about who it is.

On many systems a second program, `rsyslog`, gets a copy of every message and writes the classic text files in `/var/log`. Ubuntu and RHEL install it. Fedora does not, and neither does Debian since version 12, so do not be surprised if there is no `/var/log/syslog`. We have added it to our machine to be able to show both. And some large programs, such as nginx, Apache and most databases, keep their own files.

| Messages about | Debian, Ubuntu | RHEL, Fedora | In the journal |
| --- | --- | --- | --- |
| everything | `/var/log/syslog` | `/var/log/messages` | `journalctl` |
| logins, `sudo` | `/var/log/auth.log` | `/var/log/secure` | `-u ssh` (`-u sshd`), `-t sudo` |
| kernel | `/var/log/kern.log` | in `messages` | `-k` |
| cron | in `syslog` or `cron.log` | `/var/log/cron` | `-u cron` (`-u crond`) |
| packages | `/var/log/dpkg.log`, `/var/log/apt/` | `/var/log/dnf.log` | |
| web servers | `/var/log/nginx/`, `/var/log/apache2/` | `/var/log/nginx/`, `/var/log/httpd/` | only starts and stops |
| databases | `/var/log/postgresql/`, `/var/log/mysql/` | `/var/lib/pgsql/`, `/var/log/mariadb/` | `-u postgresql`, `-u mariadb` |
| containers | `docker logs NAME` | `podman logs NAME` | `-u docker` for Docker itself |

### Asking the journal

Without options, `journalctl` shows everything from the oldest message on. That is hardly ever what you want. Each option takes something away, and you can combine them:

| Option | Shows only |
| --- | --- |
| `-u shop` | this service, together with what systemd says about it |
| `-t backup` | messages with this name in front, for example from `logger -t backup` |
| `-k` | the kernel, since the last boot |
| `-b`, `-b -1` | the current boot, the one before |
| `--since`, `--until` | a time: `"2026-12-29 03:00"`, `yesterday`, `"10 min ago"` |
| `-p warning`, `-p warning..err` | this priority and worse, or a range |
| `-g 'out of memory'` | text that matches a pattern |
| `_PID=853`, `_COMM=sshd` | a field with this value |
| `-n 20`, `-f`, `-r`, `-e` | the last 20 lines; wait for new ones; newest first; jump to the end |

Different conditions must all hold. Only two values for the same field are an "or": `_COMM=sshd _COMM=sudo` shows both programs. `journalctl -f -u shop` in a second terminal is the best way to see what happens while you try something.

An ordinary user sees only his own messages. Members of the group `adm` or `systemd-journal` see all of them without `sudo`: `sudo usermod -aG systemd-journal ada`.

The kernel also keeps its latest messages in a small buffer in memory, and `dmesg` reads that. `sudo dmesg -T` shows the time of day, which can be wrong after a laptop has slept. The buffer is empty after a restart, so for yesterday's crash you need `journalctl -k -b -1`.

### What is an error?

Every message has a *priority* from 0 to 7: `emerg`, `alert`, `crit`, `err` (3), `warning` (4), `notice` (5), `info` (6), `debug`. A *smaller* number is worse. `journalctl -b -p err` is a good first look at a strange machine. But the filter is only as good as the programs, and many of them do not take part:

```console
$ sudo systemd-run --quiet --wait --unit=baker sh -c 'echo "ERROR: no flour"; echo "<3>no sugar"'
$ sudo journalctl -u baker -t sh -o json --output-fields=PRIORITY,MESSAGE | jq -c '[.PRIORITY, .MESSAGE]'
["6","ERROR: no flour"]
["3","no sugar"]
$ sudo journalctl -u baker -p err -o cat
no sugar
```

What a service prints counts as `info`, even if it says `ERROR` in capital letters. The first line is therefore not found with `-p err`. Only a number in angle brackets at the beginning of the line changes the priority. So the absence of errors in this list proves nothing, and `journalctl -u NAME -g 'error|fail'` is a useful second question.

In scripts, `logger` sends a message to the journal. Without `-p` the priority is `notice`:

```console
$ logger -t backup "started"
$ logger -t backup -p user.err "disk is full"
$ journalctl -q -t backup -p err -o cat
disk is full
```

### Counting instead of reading

In a long log, first count, then read. Who has tried to log in here tonight with wrong passwords?

```console
$ sudo journalctl -u ssh -o cat -g '^Failed password for (invalid user admin|ada)' | tail -n 2
Failed password for invalid user admin from 198.51.100.23 port 46611 ssh2
Failed password for ada from 192.0.2.10 port 47463 ssh2
$ sudo journalctl -u ssh -o cat -g '^Failed password' | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn
     12 198.51.100.23
      3 203.0.113.99
      1 192.0.2.10
```

`$(NF-3)` is the fourth word from the end. Counting from the end is right for both lines, although one has two words more in the middle. Twelve attempts from one address and three from another are nothing special. Programs search the whole internet for machines with weak passwords. The single one from `192.0.2.10` is Ada, who has mistyped her password. Compare it with the lines that begin with `Accepted`. As long as no stranger appears there, nobody has guessed a password. If the server accepts only keys, guessing is hopeless ([SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md)).

With `-o json` each message is one line of JSON, and `jq` takes it apart. Who writes most?

```console
$ sudo journalctl -b -o json | jq -r '.SYSLOG_IDENTIFIER' | sort | uniq -c | sort -rn | head -n 2
    550 kernel
    258 systemd
```

For text files, [`grep`](https://github.com/djeada/Linux-Notes/blob/main/notes/grep.md) and [`awk`](https://github.com/djeada/Linux-Notes/blob/main/notes/sed_and_awk.md) are enough, and `zgrep` also reads the compressed ones: `zgrep -i error /var/log/syslog.*.gz`. If you often work with log files, try `lnav`, which mixes several files into one by time.

### Text files and rsyslog

An old message has not only a priority but also a *facility*, which says what kind of program it comes from: `kern`, `auth` and `authpriv` (logins), `cron`, `mail`, `daemon`, `user`, and `local0` to `local7` for your own use. The rules of rsyslog choose with these two and send the message to a file:

```console
$ grep -E '^(\*|auth|kern|mail)' /etc/rsyslog.conf
*.*;auth,authpriv.none          -/var/log/syslog
auth,authpriv.*                 /var/log/auth.log
kern.*                          -/var/log/kern.log
mail.*                          -/var/log/mail.log
*.emerg                         :omusrmsg:*
```

Read `mail.*` as "facility mail, every priority". `mail.info` would mean "info and worse", and `mail.=info` only `info`. In the first line, `auth,authpriv.none` leaves out the logins, which get a file of their own in the second. A dash before the name lets the system write to the disk later, which is faster.

Your own rules go into `/etc/rsyslog.d`. The newer notation can also ask for the name of the program:

```console
$ cat <<'END' | sudo tee /etc/rsyslog.d/30-backup.conf > /dev/null
> if $programname == 'backup' then /var/log/backup.log
> & stop
> END
$ sudo rsyslogd -N1
rsyslogd: version 8.2504.0, config validation run (level 1), master config /etc/rsyslog.conf
rsyslogd: End of config validation run. Bye.
$ sudo systemctl restart rsyslog
$ logger -t backup "finished"
$ sleep 1; sudo cat /var/log/backup.log
2026-12-29T08:00:00.233710+00:00 lab backup: finished
$ sudo grep -c 'backup: finished' /var/log/syslog
0
```

`& stop` means: the same messages, and then do not look at further rules. So the line is not in `syslog` as well. `rsyslogd -N1` checks the configuration before you need it.

### One place for many machines

If somebody breaks into a machine, the log is the first thing he cleans up. If a machine does not start any more, you cannot read its log. Both are reasons to send the messages to another machine as they are written, and with ten servers you do not want to look in ten places anyway. rsyslog can do this. On the machine that collects:

```console
server$ cat <<'END' | sudo tee /etc/rsyslog.d/10-collect.conf > /dev/null
> module(load="imtcp")
> template(name="PerHost" type="string" string="/var/log/remote/%HOSTNAME%.log")
> ruleset(name="remote") { action(type="omfile" dynaFile="PerHost") }
> input(type="imtcp" port="514" ruleset="remote")
> END
server$ sudo systemctl restart rsyslog
```

And on every machine that sends:

```console
$ cat <<'END' | sudo tee /etc/rsyslog.d/90-forward.conf > /dev/null
> *.* action(type="omfwd" target="server" port="514" protocol="tcp"
>            queue.type="LinkedList" queue.filename="forward" action.resumeRetryCount="-1"
>            queue.saveOnShutdown="on")
> END
$ sudo systemctl restart rsyslog
$ logger -t shop "hello from the shop"
```

```console
server$ sleep 2; sudo grep hello /var/log/remote/lab.log
2026-12-29T08:00:01+00:00 lab shop: hello from the shop
```

The settings of the queue are worth the trouble. If the collecting machine is away, the messages wait in memory, and on the disk if there are many or if rsyslog is stopped, and are sent later. In older configurations you see the short form `*.* @@server:514`. Two `@` are TCP, one is UDP, which loses messages without a word. All of this is unencrypted, and everybody who reaches the port can write whatever he likes. So keep it in an internal network, or set up TLS.

For large installations there are systems that also make the logs searchable. A small program on each machine (Fluent Bit, Vector, Grafana Alloy, Filebeat) reads the journal and the files, and a server (Loki, Elasticsearch, OpenSearch, Splunk) stores them, shows them and sends an alarm. (Promtail, which you find in many instructions for Loki, has not been maintained since March 2026. Alloy is its successor.)

### Files that grow

A text file only grows. `logrotate` puts an end to this. Once a day it renames the file, starts a new one, compresses the old ones and deletes the oldest. The rules are in `/etc/logrotate.d`, one file per program, and most packages bring their own. Our shop has a service `orders`, which writes a line into `/var/log/shop/orders.log` five times per second, and needs one:

```console
$ sudo systemctl start orders; sleep 2
$ cat <<'END' | sudo tee /etc/logrotate.d/orders > /dev/null
> /var/log/shop/orders.log {
>     daily
>     rotate 7
>     compress
>     delaycompress
>     missingok
>     notifempty
>     create 0640 shop adm
> }
> END
```

Keep 7 old files, compress them, but not the newest one, do not complain if there is no file or it is empty, and create the new one with these permissions. `logrotate -d` only says what it would do, `-f` does it now:

```console
$ sudo logrotate -d /etc/logrotate.d/orders 2>&1 | grep 'log does'
  log does not need rotating (log has already been rotated)
$ sudo logrotate -f /etc/logrotate.d/orders
$ sleep 1; sudo wc -l /var/log/shop/orders.log{,.1}
  0 /var/log/shop/orders.log
 15 /var/log/shop/orders.log.1
 15 total
$ sleep 1; sudo wc -l /var/log/shop/orders.log{,.1}
  0 /var/log/shop/orders.log
 21 /var/log/shop/orders.log.1
 21 total
```

The new file stays empty, and the *old* one keeps growing. The program has opened a file, not a name, and the file is now called `orders.log.1` (see [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md)). After a week it is deleted, and the program writes into a file that nobody can find, but that fills the disk. So the program has to be told to open its log again. Most servers do so when they get the signal `HUP`, which is often what `systemctl reload` sends:

```console
$ sudo sed -i '/create/a \    postrotate\n        systemctl reload orders\n    endscript' /etc/logrotate.d/orders
$ sudo systemctl reload orders; sleep 1
$ sudo logrotate -f /etc/logrotate.d/orders
$ sleep 1; sudo wc -l /var/log/shop/orders.log{,.1}
  5 /var/log/shop/orders.log
  5 /var/log/shop/orders.log.1
 10 total
$ sudo ls /var/log/shop
orders.log
orders.log.1
orders.log.2.gz
```

We reload once by hand, because the program is still writing into the old file. From now on `logrotate` does it, and the new file grows. The oldest one has been compressed. If a program knows no such signal, there is `copytruncate`. It copies the file and then empties the original, so the program need not know anything. The price is that lines which are written between the two steps are in neither file. We let a program write numbered lines at four speeds, rotated its log ten times each, and looked for the missing numbers:

![Lines lost in ten rotations: none with create and reload, with copytruncate 2 at 100 lines per second and about 2000 at 100000 lines per second](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/log_rotate.svg)

With `create` and a signal, none of more than a million lines was missing. With `copytruncate`, one or two milliseconds of every rotation were lost. For a quiet program that is less than one line, for a busy one it is hundreds.

On most systems a systemd timer runs it every day (`systemctl list-timers logrotate.timer`, on older ones `/etc/cron.daily`), and `/var/lib/logrotate/status` holds the date of the last rotation of each file.

If a log has filled the disk already, do not delete it. The program still has it open, so the space does not come back. `sudo truncate -s 0 /var/log/huge.log` empties it at once.

### How long the journal remembers

The journal looks after its size by itself. It takes at most 10 % of the filesystem and never more than 4 GB, and then throws away the oldest messages. If you want another limit, write it into a file of your own:

```console
$ sudo journalctl --disk-usage
Archived and active journals take up 16M in the file system.
$ sudo mkdir -p /etc/systemd/journald.conf.d
$ printf '[Journal]\nSystemMaxUse=500M\nMaxRetentionSec=3month\n' | sudo tee /etc/systemd/journald.conf.d/size.conf
[Journal]
SystemMaxUse=500M
MaxRetentionSec=3month
$ sudo systemctl restart systemd-journald
```

To clean up once, use `sudo journalctl --rotate --vacuum-size=100M` or `--vacuum-time=14d`. The vacuum only removes *archived* files, never the ones that are being written, and that is why `--rotate` stands before it. It closes the current files first.

It is more important to know whether the journal survives a restart. By default (`Storage=auto`) it does so only if the directory `/var/log/journal` exists. Otherwise it lives in `/run`, in memory, and after a crash it is gone together with the reason for the crash. Debian and Ubuntu create the directory. RHEL and its relatives, up to version 10, do not. There, do it yourself with `sudo mkdir /var/log/journal` and restart `systemd-journald`. Then this works:

```console
$ ls -d /var/log/journal
/var/log/journal
$ sudo reboot
$ sudo journalctl --list-boots | tail -n 2
 -1 dabd114bfe2a45a6a161341aa29ed18c Mon 2026-12-28 09:00:03 UTC Tue 2026-12-29 08:00:10 UTC
  0 7341e6b09f554dd59aa8c3566a2cfbcc Tue 2026-12-29 08:00:14 UTC Tue 2026-12-29 08:00:16 UTC
$ sudo journalctl -b -1 -n 1 -o cat
Journal stopped
```

`-b -1` is the boot before this one. After an unexpected restart, look at its end. An orderly shutdown ends with a line like this one. If the messages just stop in the middle, it was a power cut, a crash of the kernel, or somebody who held the button.

Two limits can surprise you. First, journald protects itself against programs that write without end. We had a service print 50 000 lines at once, and 35 000 of them arrived. By default 10 000 messages in 30 seconds are allowed for each service, times a factor that depends on the free space (here 3.5). The rest is dropped with a remark about the number of "suppressed" messages. Second, the journal needs room. The same 50 000 lines of a web server took 2.1 MB as text, 0.3 MB compressed with `gzip`, and 27 MB in the journal, because of all the fields. For a web server with millions of requests per day, a text file is the better place.

### Messages from your own programs

A service need not know anything about files and dates. It prints, and the journal does the rest. In Python the module `logging` adds the priority and the name:

```console
$ cat > report.py <<'END'
> import logging
> 
> logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
> log = logging.getLogger("report")
> 
> log.info("reading %d orders", 3)
> try:
>     print(240 / 0)
> except ZeroDivisionError:
>     log.exception("cannot compute the average")
> END
$ python3 report.py
INFO report: reading 3 orders
ERROR report: cannot compute the average
Traceback (most recent call last):
  File "/home/ada/report.py", line 8, in <module>
    print(240 / 0)
          ~~~~^~~
ZeroDivisionError: division by zero
```

`log.exception` writes the *traceback* too, the place where it happened. `log.error(f"Error: {e}")` would only have written "division by zero", and you would have to search the whole program. Outside of systemd, add `%(asctime)s` to the format, and let `RotatingFileHandler` or `TimedRotatingFileHandler` limit the files.

A good message answers the question that you will have at three in the morning. "Failed" does not. "Cannot connect to db.example.com:5432 for order 1042: connection refused" does. If other programs are to read the messages, write JSON with one object per line.

And think about who can read the log. Passwords, keys, session cookies and card numbers do not belong there, because logs are copied to other machines, kept for years and sent to other people with a question. That includes addresses in URLs such as `/login?password=...`, which end up in the access log without anybody having intended it.

### Exercises

**1.** Which command shows the kernel messages of the boot before the last one? Which one shows only warnings, but no errors? And which one everything that `sshd` and `sudo` have said since yesterday?

<details>
<summary>Answer</summary>

`journalctl -k -b -2`, `journalctl -p warning..warning`, and `journalctl -t sshd -t sshd-session -t sudo --since yesterday`. Several `-t` are an "or", because they ask for the same field. (New versions of OpenSSH write most messages under the name `sshd-session`, so a search for `sshd` alone finds only the smaller part.)

</details>

**2.** A script contains `python3 job.py >> /var/log/job.log`, and it runs in cron. The job crashes every Friday, but `job.log` contains no error. Why, and what would you change?

<details>
<summary>Answer</summary>

`>>` only takes the normal output. The traceback goes to the error output, which cron sends by mail, if there is a mail server. `2>&1` at the end would help. Better is `python3 job.py 2>&1 | logger -t job`, because then each line has a time, and nobody has to rotate a file.

</details>

**3.** `rotate 4`, `weekly`, `compress` and `delaycompress` are set for a log of 200 MB per week, and `gzip` makes it ten times smaller. How much space do the files need at most? What changes if you leave out `delaycompress`?

<details>
<summary>Answer</summary>

The current file grows to 200 MB. The newest old one is not compressed yet, another 200 MB, and the other three have 20 MB each: 460 MB. Without `delaycompress` it would be 280 MB. But then a program that still writes into the renamed file for a while would lose these lines, because `gzip` deletes it after compressing. With a clean `postrotate` you can do without it.

</details>

**4.** Your web server got slower between ten and eleven. Write a command that counts the requests per minute in this hour from `access.log`.

<details>
<summary>Answer</summary>

```bash
awk -F'[][]' '$2 ~ /2026:10:/ {print substr($2, 13, 5)}' access.log | sort | uniq -c
```

The brackets separate the fields here, so the second one is `29/Dec/2026:10:07:31 +0000`, and the five characters from the 13th are `10:07`. With `sort -rn` at the end the busiest minute is at the top.

</details>

**5.** Can a running program stop working because you delete its log file?

<details>
<summary>Answer</summary>

Usually not. It has the file open and continues to write into it, only nobody can read it any more, and the space is not freed. The trouble comes later: when the program is restarted, it wants to create the file again, and if it does not run as root, it may not be allowed to do so in `/var/log`. Some programs then refuse to start. So empty the file with `truncate` instead, and let `logrotate` with a line `create` do it in the future.

</details>
