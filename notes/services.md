## Services

Ada has written a small web shop. She starts it in a terminal, and it works. She closes the laptop, and the shop is gone. She starts it again, this time in the background. In the night a strange request makes it crash, and nobody is there to start it again. On Sunday the server restarts after an update, and the shop does not come back, because only Ada knew the command.

She is doing by hand what another program does better. Process number 1, on nearly every Linux *systemd*, starts everything else on the system and watches it. You do not start your program any more. You describe it in a small file: which program it is, as which user it runs, what it needs, and what should happen when it ends. systemd makes the description true and keeps it true. A program that is run in this way is a *service*. The older word for a program in the background is *daemon*, and that is where the `d` in `sshd` and `crond` comes from.

A service is always in one of a few states, and the rest of this note is about the arrows between them:

![A service goes from inactive to activating to active, and back when it is stopped. If it crashes it is failed, and Restart= leads back to activating](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/services_states.svg)

### Looking at a service

`systemctl` is the tool to talk to systemd. The server for `ssh` is a service that you have on most machines. It is called `ssh` on Debian and Ubuntu and `sshd` in the Red Hat family. Such differences are common (`cron` and `crond`, `apache2` and `httpd`), and `systemctl list-units --type=service` shows the names on your machine.

```console
$ systemctl status ssh
● ssh.service - OpenBSD Secure Shell server
     Loaded: loaded (/usr/lib/systemd/system/ssh.service; enabled; preset: enabled)
     Active: active (running) since Mon 2026-12-28 09:00:03 UTC; 655ms ago
 Invocation: 09333fae8de24328ad7c3533f589eb95
       Docs: man:sshd(8)
             man:sshd_config(5)
    Process: 567 ExecStartPre=/usr/sbin/sshd -t (code=exited, status=0/SUCCESS)
   Main PID: 585 (sshd)
      Tasks: 1 (limit: 1131)
     Memory: 8.8M (peak: 11M)
        CPU: 68ms
     CGroup: /system.slice/ssh.service
             └─585 "sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups"

Warning: some journal files were not opened due to insufficient permissions.
```

Read it from the top. *Loaded* names the file with the description and says whether the service is started at boot (`enabled`). *Active* is the state from the picture. *Main PID* is the process that counts: if it ends, the service has ended. *CGroup* lists all processes that belong to the service. systemd keeps them together in a *control group* of the kernel, which a process cannot leave by itself, so not even a forgotten grandchild gets lost. A web server with ten worker processes is still one service.

At the bottom you normally see the last lines of its log. They are missing here because Ada is an ordinary user. With `sudo` they are there.

### Your own service

This is the shop. It gives out the files in `/srv/shop`, and we will meet two mistakes in it later:

```console
$ cat /opt/shop/shop.py
"""A web shop: every file in /srv/shop is a page. It has mistakes."""
import http.server
import sys


class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/cake":
            sys.exit("cake is not implemented")
        page = open("/srv/shop" + self.path).read()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(page.encode())


http.server.HTTPServer(("", 8080), Shop).serve_forever()
```

It gets a user of its own, so that it cannot touch the files of anybody else, and a description, a *unit file*, in `/etc/systemd/system`:

```console
$ sudo useradd --system shop
$ cat <<'END' | sudo tee /etc/systemd/system/shop.service > /dev/null
> [Unit]
> Description=Bread shop
> 
> [Service]
> ExecStart=/usr/bin/python3 /opt/shop/shop.py
> User=shop
> 
> [Install]
> WantedBy=multi-user.target
> END
$ sudo systemctl daemon-reload
$ sudo systemctl start shop
$ sleep 1; curl -s localhost:8080/bread
2 loaves left
$ systemctl status shop | head -n 3
● shop.service - Bread shop
     Loaded: loaded (/etc/systemd/system/shop.service; disabled; preset: enabled)
     Active: active (running) since Mon 2026-12-28 09:00:04 UTC; 1s ago
```

`[Unit]` is about the service and its relations to others, `[Service]` about the program, and `[Install]` about the boot. systemd keeps all units in memory, so it has to be told with `daemon-reload` that a file has changed. If you forget it, `systemctl` works with the old version and warns you.

`ExecStart=` looks like a command line, but no shell reads it. Pipes, `>`, `&&`, `*` and `~` mean nothing there, and `%` has to be written `%%`. If you need a shell, call one: `ExecStart=/bin/sh -c '...'`. The program also must not go to the background by itself. The output goes to the journal, so do not write `print()` lines to a file of your own. `journalctl -u shop` shows it, see [Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md).

### Now, and after the next boot

The status said `disabled`. `start` was for now, and it does not say anything about the next boot. That is a second question with a second command:

```console
$ sudo systemctl enable shop
Created symlink '/etc/systemd/system/multi-user.target.wants/shop.service' → '/etc/systemd/system/shop.service'.
$ ls -l /etc/systemd/system/multi-user.target.wants/shop.service
lrwxrwxrwx 1 root root 32 Dec 28 09:00 /etc/systemd/system/multi-user.target.wants/shop.service -> /etc/systemd/system/shop.service
$ sudo reboot
$ systemctl is-active shop
active
$ systemctl is-enabled shop
enabled
```

`enable` made a link, no more. `multi-user.target` is the point at which a server is up, and at boot everything in its directory `.wants` is started. This is what `WantedBy=` was for. (Targets are explained in [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md).)

| Command | Now | At the next boot |
| --- | --- | --- |
| `start`, `stop` | started, stopped | no change |
| `enable`, `disable` | no change | started, not started |
| `enable --now`, `disable --now` | started, stopped | started, not started |
| `mask` | keeps running, but cannot be started again | not started, not even if another unit wants it |

`mask` links the name of the unit to `/dev/null`, and `unmask` removes the link. It is for a service that comes back although you have disabled it, because something else starts it. It works for units from packages. For a file of your own in `/etc/systemd/system` the name is taken, and `mask` refuses. In lists you also see `static`. Such a unit has no `[Install]` section, so there is nothing to enable. Another unit starts it.

### When it crashes

Somebody asks for cake, which is the first of the two mistakes:

```console
$ curl -s localhost:8080/cake
$ sudo systemctl status shop
× shop.service - Bread shop
     Loaded: loaded (/etc/systemd/system/shop.service; enabled; preset: enabled)
     Active: failed (Result: exit-code) since Mon 2026-12-28 09:00:12 UTC; 12ms ago
   Duration: 772ms
 Invocation: 577e26c5c89843d28420f079bc8ecd59
    Process: 569 ExecStart=/usr/bin/python3 /opt/shop/shop.py (code=exited, status=1/FAILURE)
   Main PID: 569 (code=exited, status=1/FAILURE)
   Mem peak: 16.8M
        CPU: 41ms

Dec 28 09:00:11 lab systemd[1]: Started shop.service - Bread shop.
Dec 28 09:00:12 lab python3[569]: cake is not implemented
Dec 28 09:00:12 lab systemd[1]: shop.service: Main process exited, code=exited, status=1/FAILURE
Dec 28 09:00:12 lab systemd[1]: shop.service: Failed with result 'exit-code'.
$ systemctl --failed --no-legend
● shop.service loaded failed failed Bread shop
```

The program ended with exit status 1, so the service has `failed`. systemd remembers this until the service starts successfully or you type `sudo systemctl reset-failed shop`. To have it started again automatically, one line is enough:

```console
$ sudo sed -i '/^User=/a Restart=on-failure' /etc/systemd/system/shop.service
$ sudo systemctl daemon-reload
$ sudo systemctl start shop
$ sleep 1; curl -s localhost:8080/cake
$ sleep 1; curl -s localhost:8080/bread
2 loaves left
$ systemctl show -P NRestarts shop
1
```

`on-failure` means: after an exit status other than 0, a crash, or a timeout. `always` starts it again also after a normal end. After `systemctl stop` neither does. Be careful with one case. A program that ends because of a `SIGTERM` has done what it was told, and systemd counts this as a clean end. If somebody types `kill` with the number of the process, `on-failure` leaves the shop closed. For a service that should always be there, take `always`.

But what if it cannot start at all, because the database is away for a minute? We took a program that crashes a fifth of a second after each start, and noted the starts for 45 seconds:

![With the defaults there are five starts in two seconds and then the service has failed, with RestartSec=2 there is a start every 2.5 seconds, with RestartSteps the pauses grow from 1 to 16 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/services_restart.svg)

With the default settings, systemd waits only 100 ms before the next try, and it gives up after 5 starts within 10 seconds. So after less than three seconds it was all over, and the service would have stayed down even if the database had come back a minute later. The journal says "Start request repeated too quickly". This is a protection against programs that would keep the machine busy with starting. It never strikes if the sixth start comes more than 10 seconds after the first, so a pause of 2 seconds is just enough. With `RestartSec=5` you are on the safe side. The last row uses `RestartSteps=` and `RestartMaxDelaySec=` (since systemd 254), which let the pause grow.

A restart is a bandage. It hides a program that crashes ten times a day, and you have to look at `NRestarts` or into the journal to notice it.

### Who comes first?

The shop is to get a database. It takes three seconds until it can answer. We write a unit for it, and one for a small program that connects to it once:

```console
$ cat <<'END' | sudo tee /etc/systemd/system/db.service > /dev/null
> [Service]
> ExecStart=/usr/bin/python3 /opt/shop/db.py
> END
$ cat <<'END' | sudo tee /etc/systemd/system/ask.service > /dev/null
> [Unit]
> Wants=db.service
> After=db.service
> 
> [Service]
> Type=oneshot
> ExecStart=/usr/bin/curl -sS telnet://127.0.0.1:5432
> END
$ sudo systemctl daemon-reload
$ sudo systemctl start ask
Job for ask.service failed because the control process exited with error code.
See "systemctl status ask.service" and "journalctl -xeu ask.service" for details.
$ sudo journalctl -u ask -o cat -g '^curl'
curl: (7) Failed to connect to 127.0.0.1 port 5432 after 0 ms: Could not connect to server
```

The unit says *after* the database, and still nobody answered. After what, exactly? As long as systemd knows nothing else, a service counts as started as soon as its process exists. This is `Type=simple`, the default. Our database had only begun to load. A better database tells systemd when it is ready, and the unit says that it will do so:

```console
$ sudo sed -i '/^\[Service\]/a Type=notify' /etc/systemd/system/db.service
$ sudo systemctl daemon-reload
$ sudo systemctl stop db
$ sudo systemctl start ask && echo connected
connected
```

![With simple, ask starts immediately and fails while the database is still loading for 3 seconds. With notify, ask starts after 3 seconds and succeeds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/services_ready.svg)

So `Type=` answers the question when the arrow from *activating* to *active* is taken:

| `Type=` | The service counts as started when |
| --- | --- |
| `simple` | its process exists, even if the program cannot be found |
| `exec` | the program is really running |
| `notify` | the program says that it is ready (`ssh` and `rsyslog` on Debian do this) |
| `forking` | the first process has ended and left another one in the background, as old daemons do |
| `oneshot` | the program has *finished*. For jobs that do something and end |
| `dbus`, `idle` | its name appears on D-Bus; the other start jobs are done |

For your own programs take `exec` instead of `simple`. It costs nothing, and `systemctl start` then reports a wrong path, which it otherwise does not.

And why does the unit need both `Wants=` and `After=`? Because they answer different questions. `Wants=` and `Requires=` say *whether* the other unit is started too. `After=` and `Before=` say *in which order*, if both are to be started. We tried all combinations with an `app` and the database `db`:

| In the unit of `app` | `systemctl start app` | If `db` cannot start | If you stop or restart `db` | If `db` crashes |
| --- | --- | --- | --- | --- |
| nothing, or only `After=` | starts only `app` | `app` does not notice | `app` runs on | `app` runs on |
| `Wants=` | both at the same time | `app` runs without it | `app` runs on | `app` runs on |
| `Wants=` and `After=` | first `db`, then `app` | `app` runs without it | `app` runs on | `app` runs on |
| `Requires=` | both at the same time | `app` runs without it | `app` too | `app` runs on |
| `Requires=` and `After=` | first `db`, then `app` | `app` is not started | `app` too | `app` runs on |
| `BindsTo=` and `After=` | first `db`, then `app` | `app` is not started | `app` too | `app` is stopped |

Two lines are surprising. `After=` alone never starts anything, so a unit with only this line works as long as somebody else starts the database. And `Requires=` alone does not wait, so `app` is already running when the database fails. Normally you take `Wants=` with `After=`. A good program can wait a moment and try again, and it then also survives a restart of the database. `Requires=` is for a service that makes no sense without the other one. `systemctl list-dependencies app` shows what a unit pulls in, and with `--reverse` who needs it.

A frequent case is the network. A program that wants to connect to another machine as soon as it starts needs `Wants=network-online.target` and `After=network-online.target`. The similar `network.target` is reached before the machine has an address.

### Changing a unit that is not yours

The unit of `ssh` is in `/usr/lib/systemd/system` and belongs to its package. The next update would overwrite your changes. So leave the file alone and add a second one with only the lines that you want to change, a *drop-in*. `sudo systemctl edit ssh` opens an editor for this and reloads systemd afterwards. In a script, `--stdin` takes the text from the input:

```console
$ sudo systemctl edit --stdin ssh <<'END'
> [Service]
> Restart=always
> RestartSec=5
> END
Successfully installed edited file '/etc/systemd/system/ssh.service.d/override.conf'.
$ systemctl cat ssh | tail -n 5
# /etc/systemd/system/ssh.service.d/override.conf
[Service]
Restart=always
RestartSec=5
$ systemctl show ssh -p Restart -p RestartUSec -p FragmentPath
Restart=always
RestartUSec=5s
FragmentPath=/usr/lib/systemd/system/ssh.service
```

`systemctl cat` shows the unit with all its drop-ins, and `systemctl show` the values that are in effect, also all those that nobody has written down. `sudo systemctl revert ssh` removes your changes. If there are whole files with the same name, `/etc/systemd/system` (yours) wins over `/run/systemd/system` (until the next boot), and this one over `/usr/lib/systemd/system` (packages).

One trap is waiting here. Some settings are lists, and a drop-in adds to a list. A second `ExecStart=` is refused, because a normal service can only have one. You have to empty the list first:

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 /opt/shop/shop.py --verbose
```

Before you restart something important, let the unit be checked. A misspelled setting is ignored, and nothing but this and a line in the journal tells you:

```console
$ sudo sed -i 's/^Restart=/ReStart=/' /etc/systemd/system/shop.service
$ systemd-analyze verify shop.service
/etc/systemd/system/shop.service:7: Unknown key 'ReStart' in section [Service], ignoring.
$ sudo sed -i 's/^ReStart=/Restart=/' /etc/systemd/system/shop.service
$ sudo systemctl daemon-reload
```

### What a service may use

Because every service has its own control group, the kernel can count what it uses, and limit it. This one calculates without end, and we give it a fifth of a CPU:

```console
$ sudo systemd-run --quiet --unit=spin -p CPUQuota=20% sh -c 'while :; do :; done'
$ sleep 5; systemctl show -P CPUUsageNSec spin
1019633000
$ sudo systemctl stop spin
```

After five seconds it has had about one second of CPU time. `systemd-run` makes a service out of any command, without a file, and `-p` takes any setting that you could write under `[Service]`. The ones you will need:

| Setting | Effect |
| --- | --- |
| `CPUQuota=20%` | at most a fifth of one CPU. `CPUWeight=` only counts if several want it |
| `MemoryMax=300M` | the kernel kills the service if it wants more |
| `MemoryHigh=250M` | above this it is slowed down |
| `TasksMax=100` | at most so many processes and threads |
| `LimitNOFILE=65536` | open files for each process, the cure for "Too many open files" |
| `TimeoutStopSec=30` | patience when stopping |

`systemd-cgtop` shows who uses how much at the moment. What the limits do to a program is measured in [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md) and [Processes](https://github.com/djeada/Linux-Notes/blob/main/notes/processes.md).

The last line of the table is about the end of a service. `systemctl stop` sends `SIGTERM` to all its processes, waits 90 seconds, and then sends `SIGKILL`. If a stop always takes exactly 90 seconds, the program ignores the signal. `systemctl restart` is a stop and a start. `systemctl reload` lets the program run and asks it to read *its own* configuration again, with the command in `ExecReload=`. Not every service has one, and `reload-or-restart` takes what is there. Do not confuse it with `daemon-reload`, which makes systemd read the *units* again.

### What a service may see

Here is the second mistake in the shop. It opens the path that the visitor sends, and the visitor may send `..`:

```console
$ curl -s --path-as-is localhost:8080/../../home/ada/diary.txt
Dear diary, the shop has a hole.
```

Such holes are found in serious programs every week. You cannot prevent them all, but you can decide what a hole is worth. A shop that sells bread does not need `/home`. It does not need to write to `/usr`, to load kernel modules, or to become root. systemd can take all of this away, and the program does not have to be changed:

```console
$ sudo systemctl edit --stdin shop <<'END'
> [Service]
> ProtectHome=yes
> ProtectSystem=strict
> PrivateTmp=yes
> PrivateDevices=yes
> NoNewPrivileges=yes
> CapabilityBoundingSet=
> SystemCallFilter=@system-service
> END
Successfully installed edited file '/etc/systemd/system/shop.service.d/override.conf'.
$ sudo systemctl restart shop; sleep 1
$ curl -s localhost:8080/bread
2 loaves left
$ curl -s --path-as-is localhost:8080/../../home/ada/diary.txt
$ sudo journalctl -u shop -o cat -g '^PermissionError'
PermissionError: [Errno 13] Permission denied: '/srv/shop/../../home/ada/diary.txt'
```

The hole is still there, but it leads nowhere. This service cannot even open `/home`. `ProtectSystem=strict` makes the whole filesystem read-only for it. If it has data to keep, `StateDirectory=shop` creates `/var/lib/shop`, gives it to the user and leaves it writable. `systemd-analyze security` gives points for all this, from 10 (everything is possible) to 0. We added the settings one after the other:

![The exposure of the service falls from 9.6 with no settings to 2.6 with twelve settings](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/services_exposure.svg)

The number says what a broken service *could* do. It says nothing about whether the program is good. Add the lines one by one and try the service after each, because a program that really needs one of these things fails in strange ways. The first lines are the most useful and hardly ever harm.

### Services that are started by something else

A service need not run all the time. Other kinds of units start it when it is needed. A *timer* does it at a certain time, as cron does. You need two files with the same name, the job and the timer:

```console
$ cat <<'END' | sudo tee /etc/systemd/system/backup.service > /dev/null
> [Service]
> Type=oneshot
> ExecStart=/usr/bin/tar -czf /var/backups/shop.tar.gz -C /srv shop
> END
$ cat <<'END' | sudo tee /etc/systemd/system/backup.timer > /dev/null
> [Timer]
> OnCalendar=*-*-* 02:30
> RandomizedDelaySec=10min
> Persistent=true
> 
> [Install]
> WantedBy=timers.target
> END
$ sudo systemctl daemon-reload
$ sudo systemctl enable -q --now backup.timer
$ systemctl list-timers backup.timer
NEXT                        LEFT LAST PASSED UNIT         ACTIVATES
Tue 2026-12-29 02:35:16 UTC  17h -         - backup.timer backup.service

1 timers listed.
Pass --all to see loaded but inactive timers, too.
$ sudo systemctl start backup
$ systemctl status -n 0 backup
○ backup.service
     Loaded: loaded (/etc/systemd/system/backup.service; static)
     Active: inactive (dead) since Mon 2026-12-28 09:00:23 UTC; 5ms ago
 Invocation: 84fd26abd20f4e8488648c00ee227cac
TriggeredBy: ● backup.timer
    Process: 1009 ExecStart=/usr/bin/tar -czf /var/backups/shop.tar.gz -C /srv shop (code=exited, status=0/SUCCESS)
   Main PID: 1009 (code=exited, status=0/SUCCESS)
   Mem peak: 1.8M
        CPU: 4ms
```

We enable the *timer*, not the service, and then start the job once by hand to see whether it works. It is `inactive` afterwards, and for a `oneshot` that is right: `status=0/SUCCESS` says that it has done its work. (With `RemainAfterExit=yes` it would stay `active`, which is useful for a job that switches something on.) `Persistent=true` makes up for a run that was missed because the machine was off. `RandomizedDelaySec=` spreads the start, so that a hundred servers do not all begin at 02:30. For times relative to something else there are `OnBootSec=10min` (after the boot) and `OnUnitActiveSec=1h` (after the last run). A timer may be up to a minute late, unless you set `AccuracySec=`, because systemd likes to wake up the machine once for several timers. `systemd-analyze calendar '*:0/15'` explains an expression and tells when it comes next. When cron is the better choice is discussed in [Cron](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md).

A *socket* unit opens a port and starts the service when somebody connects. A *path* unit waits for a file, see [Inotify](https://github.com/djeada/Linux-Notes/blob/main/notes/inotify.md). The disks from `/etc/fstab` become *mount* units, and *targets* group others. All of them can stand after `After=` and `Wants=`.

And every user has a small systemd of his own, `systemctl --user`, with units in `~/.config/systemd/user`. It needs no `sudo`, and it ends with your last session unless `sudo loginctl enable-linger ada` lets it stay.

### When it does not work

| What you see | What it usually means |
| --- | --- |
| `Unit x.service could not be found` | the package is missing, the name is different, or `daemon-reload` was forgotten |
| `status=203/EXEC` | the program cannot be started: wrong path, no `x` permission, no `#!` line |
| `status=217/USER`, `200/CHDIR` | the user in `User=` or the directory in `WorkingDirectory=` does not exist |
| another `status=` | the program itself has ended, and the reason is in the journal |
| `Address already in use` in the journal | the port is taken. `sudo ss -tlnp` shows by whom, see [Ports](https://github.com/djeada/Linux-Notes/blob/main/notes/ports.md) |
| `Start request repeated too quickly` | look further up in the journal for the first error, then `reset-failed` |
| `A dependency job for x.service failed` | the culprit is another unit, `systemctl --failed` |
| active, but not reachable | it listens only on 127.0.0.1, or a firewall is in between |
| works by hand, but not as a service | another user, another directory, and hardly any environment variables |
| works, but not after a boot | not enabled, or it starts before the network or a disk is there |

The first two commands are always the same, `systemctl status NAME` and `sudo journalctl -u NAME -b`. Scripts ask with `systemctl is-active --quiet NAME`, which prints nothing and has the exit status 0 only if the service is active. Many servers can check their configuration before you restart them: `sudo sshd -t`, `sudo nginx -t`, `sudo apachectl configtest`. Do it, or a typing mistake turns a restart into a failure.

On old machines, and in old instructions, you find scripts in `/etc/init.d` that are started with `service httpd start` and enabled with `chkconfig httpd on`. Where the command `service` still exists, it only calls `systemctl`. In RHEL 10 neither of the two is installed any more. Some distributions without systemd, such as Alpine, use OpenRC with `rc-service` and `rc-update`.

### Exercises

**1.** Write a unit for `python3 -m http.server 8000` that shows the files in `/srv`, runs as the user `nobody`, always comes back five seconds after it has ended, and starts at boot. How do you check each of the four?

<details>
<summary>Answer</summary>

```ini
[Service]
Type=exec
ExecStart=/usr/bin/python3 -m http.server 8000
WorkingDirectory=/srv
User=nobody
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

After `sudo systemctl daemon-reload` and `sudo systemctl enable --now web`: `curl localhost:8000` shows the files, `ps -o user= -p $(systemctl show -P MainPID web)` the user. After `sudo kill -9` with this number, `curl` fails for five seconds and then works again. `systemctl is-enabled web` answers the last question, and only a reboot really proves it.

</details>

**2.** Two services want the same port. Start the second one while the first is running, with `Type=simple` and without `Restart=`. What do `systemctl start` and `echo $?` tell you? Where do you find the reason?

<details>
<summary>Answer</summary>

`start` reports nothing, and the exit status is 0, because the process did exist for a moment. A second later `systemctl is-active` says `failed`. The reason is in the journal, `OSError: [Errno 98] Address already in use`, and `sudo ss -tlnp 'sport = 8000'` shows who has the port. A script that starts a service should therefore not rely on the exit status of `start`, but ask the service itself, for example with `curl`.

</details>

**3.** A colleague's unit contains `After=postgresql.service` and nothing else about the database. On the test machine it works. On a new server the program starts without a database. Why? He changes it to `Requires=postgresql.service` as well. What happens the next time somebody restarts PostgreSQL?

<details>
<summary>Answer</summary>

`After=` only sets the order in case both are started. On the test machine PostgreSQL was enabled, on the new server it was not, or not even installed. With `Requires=` the database is started too, but every restart of it now also restarts his program. Often `Wants=` with `After=` is better, together with a program that connects again when the connection is lost.

</details>

**4.** Install a server that you have never used, for example `vsftpd`, on a test machine. Find out which unit it brought, whether it is running and enabled, on which port it listens, where its configuration is, and where it writes its log.

<details>
<summary>Answer</summary>

`dpkg -L vsftpd | grep -E 'service|/etc'` (or `rpm -ql`) lists the unit and the configuration, `/etc/vsftpd.conf` on Debian and `/etc/vsftpd/vsftpd.conf` in the Red Hat family. `systemctl status vsftpd` shows that Debian has started and enabled it at once. The Red Hat family does neither, there you need `enable --now`. `sudo ss -tlnp` shows port 21. After the first attempt to connect, for example with `curl ftp://localhost/`, there is a new file `/var/log/vsftpd.log`. Look at `anonymous_enable` and `write_enable` before you let anybody in, and remember that FTP sends passwords in clear text. SFTP, which every SSH server can do, is nearly always the better choice.

</details>

**5.** `systemd-analyze security ssh` gives the SSH server 9.6 points, "UNSAFE". Is it a good idea to add `ProtectHome=yes`?

<details>
<summary>Answer</summary>

No. Everything that you do after logging in is started by this service and inherits its view of the filesystem. We tried it: every login ended with "Could not chdir to home directory /home/ada: Permission denied". The points say how much a service *may* do, and a login server has to be able to do nearly everything. Protect it in other ways, with keys instead of passwords. The settings are for services with one narrow task.

</details>

**6.** A backup runs with `OnCalendar=daily` and `Persistent=true` on a laptop that was switched off for a week. How many backups are made when it is switched on again, and when?

<details>
<summary>Answer</summary>

One, soon after the start. systemd keeps the time of the last run in `/var/lib/systemd/timers`, sees that at least one date was missed, and starts the job once. If the program is heavy, add `RandomizedDelaySec=` so that it does not start in the same minute in which you want to work.

</details>
