## Inotify

Customers upload files into the directory `inbox`, and a script should process each file when it has arrived. The first idea is a loop that looks every ten seconds whether there is something new. It works, but not well. Most of the time the loop looks in vain. A file can wait up to ten seconds. And sooner or later the loop finds a film of which only the first half has been written, and processes that.

The kernel knows better. Every creation, every write and every closing of a file goes through it, and since 2005 a program can ask to be told. The interface is called *inotify*. A program places a *watch* on a file or a directory and then sleeps until something happens there. File managers use it to refresh their windows, `tail -f` to print new lines, and development servers to reload a page when you save the source.

### Listening

The package `inotify-tools` (in EPEL for Red Hat systems) brings inotify to the shell. `inotifywait` places a watch and prints what it hears. With `-m`, for monitor, it goes on until it is stopped, and without it, it ends after the first event. We let it write to a file (with `>>`, so that we can empty the file later while it is still running) and create something:

```console
$ mkdir inbox
$ inotifywait -q -m inbox >> log &
$ sleep 0.5
$ echo hi > inbox/a.txt
$ sleep 0.2; cat log
inbox/ CREATE a.txt
inbox/ OPEN a.txt
inbox/ MODIFY a.txt
inbox/ CLOSE_WRITE,CLOSE a.txt
```

A simple `echo` is four events. The shell creates the file, opens it, writes and closes it. Here are the usual actions on files, with their events:

```console
$ : > log
$ cat inbox/a.txt
hi
$ mv inbox/a.txt inbox/b.txt
$ chmod 600 inbox/b.txt
$ rm inbox/b.txt
$ sleep 0.2; cat log
inbox/ OPEN a.txt
inbox/ ACCESS a.txt
inbox/ CLOSE_NOWRITE,CLOSE a.txt
inbox/ MOVED_FROM a.txt
inbox/ MOVED_TO b.txt
inbox/ ATTRIB b.txt
inbox/ DELETE b.txt
$ kill $!; sleep 0.1
```

Each line has the watched directory, the event, and the name in the directory. These are the events you will use:

| Event | Meaning |
| --- | --- |
| `CREATE`, `DELETE` | a name has appeared in the directory or was removed |
| `OPEN`, `ACCESS`, `MODIFY` | a file was opened, read, written |
| `CLOSE_WRITE` | a file that was open for writing was closed |
| `CLOSE_NOWRITE` | a file that was open only for reading was closed |
| `MOVED_FROM`, `MOVED_TO` | a name was renamed away, or renamed into the directory |
| `ATTRIB` | permissions, owner, times or the number of links have changed |
| `DELETE_SELF`, `MOVE_SELF` | the watched file or directory itself was deleted or renamed |

In C the names have an `IN_` in front. A rename within the directory gives two events, and `%c` in the output format of `inotifywait` prints a number, the *cookie*, that is the same for both. In this way a program can tell a rename from a file that left and another one that came. `IN_CLOSE` and `IN_MOVE` are short names for the two kinds of closing and of moving, and `IN_ALL_EVENTS` is everything.

If you do not want each event but a summary, `inotifywatch -t 60 DIRECTORY` counts for a minute and prints a table.

### Which event says "finished"?

Our script wants to know when a file is complete. `CREATE` is tempting, and wrong. We watched a slow upload of 10 MB and wrote down how large the file was at each event:

![The size of a file during a slow upload, zero at CREATE, growing with each MODIFY, complete at CLOSE_WRITE](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inotify_upload.svg)

At `CREATE` there is nothing in the file. `MODIFY` comes again and again, and none of them says that it is the last one. The right moment is `CLOSE_WRITE`, when the program that wrote the file has closed it.

This covers programs that write directly into the directory. Others write to a temporary place first and then rename the file, so that nobody ever sees half of it. For the directory this is a `MOVED_TO`, without any `CLOSE_WRITE`. A good script listens for both:

```console
$ cat > process.sh <<'EOF'
> #!/bin/bash
> inotifywait -q -m -e close_write -e moved_to --format '%f' inbox |
> while IFS= read -r file; do
>     echo "$file has $(stat -c %s "inbox/$file") bytes"
> done
> EOF
$ chmod +x process.sh
$ ./process.sh > processed &
$ sleep 0.5
$ (echo one; sleep 1; echo two) > "inbox/my order.txt"
$ echo three > /tmp/invoice.txt; mv /tmp/invoice.txt inbox/
$ sleep 0.2; cat processed
my order.txt has 8 bytes
invoice.txt has 6 bytes
$ pkill inotifywait; sleep 0.1
```

`--format '%f'` prints only the name, and `IFS= read -r` with the quotes keeps names with spaces in one piece.

One gap is left. Files that arrived while the script was not running give no event, because nobody was listening. So a careful script goes through the directory once at its start. It must do so *after* the watch is in place, otherwise a file could slip through between the two steps. If a file is then processed twice now and then, that has to be harmless, for example because the script moves finished files away.

### A watch holds on to the file, not to the name

You watch a configuration file, change it, and the watcher reports it. You change it a second time, and hear nothing:

```console
$ echo "color = red" > app.conf
$ inotifywait -q -m app.conf > log &
$ sleep 0.5
$ sed -i 's/red/blue/' app.conf
$ echo "color = green" > app.conf
$ sleep 0.2; cat log
app.conf OPEN
app.conf ACCESS
app.conf CLOSE_NOWRITE,CLOSE
app.conf ATTRIB
app.conf DELETE_SELF
$ kill $!; sleep 0.1
```

`sed -i` does not change the file. It writes a new one and gives it the old name, and many editors do the same. The watch belongs to the old inode, which was deleted (`DELETE_SELF`), and nobody watches the new one. (Why a file and its name are two things is explained in [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md).)

The remedy is to watch the directory and to pick out the name. Then the new file is a `MOVED_TO` under the name you wait for:

```console
$ inotifywait -q -m -e close_write -e moved_to --include '/app\.conf$' . > log &
$ sleep 0.5
$ sed -i 's/green/blue/' app.conf
$ echo "color = green" > app.conf
$ sleep 0.2; cat log
./ MOVED_TO app.conf
./ CLOSE_WRITE,CLOSE app.conf
$ kill $!; sleep 0.1
```

### Whole trees

A watch on a directory covers the entries of this directory and nothing below. `inotifywait -r` helps itself by placing a watch on every subdirectory, and by adding new ones when a directory is created. Between the creation and the new watch there is a small gap. A file that is created in this time may never be reported:

![Share of reported files against the time between mkdir and the file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inotify_race.svg)

For each point we created 150 directories and put a file into each of them a short time later. With a hundredth of a millisecond in between, `inotifywait` reported one file of the 150. With a tenth it was 16 %, and only from two milliseconds on, all of them. (On a busy machine it will take longer.)

Commands such as `cp -r`, `tar -x` and `git checkout` create a directory and fill it at once, so this is not a rare case. Whoever needs every file has to look into a new directory after placing the watch, as programs like `lsyncd` do.

### Limits

The number of watches and of inotify instances (roughly, of listening programs) is limited for each user. For each instance there is also a limit for the events that wait to be read:

```console
$ (cd /proc/sys/fs/inotify; grep . *)
max_queued_events:16384
max_user_instances:128
max_user_watches:8192
```

The kernel calculates the number of watches from the size of the memory, so that they can use up to one percent of it, and 8192 is the least it allows. The same system with 2.8 GB of memory had 22,247. When a big source tree has more directories than that, the program fails, and some programs describe it badly. The error of the kernel is `ENOSPC`, whose text is "No space left on device". If you read this and the disk is not full, think of the watches (or of the inodes). Here we set the limit to 100 and try to watch 200 directories:

```console
$ sudo sysctl -q fs.inotify.max_user_watches=100
$ mkdir -p tree/{1..200}
$ inotifywait -m -r tree
Setting up watches.  Beware: since -r was given, this may take a while!
Failed to watch tree; upper limit on inotify watches reached!
Please increase the amount of inotify watches allowed per user via `/proc/sys/fs/inotify/max_user_watches'.
$ echo 'fs.inotify.max_user_watches = 100000' | sudo tee /etc/sysctl.d/60-inotify.conf
fs.inotify.max_user_watches = 100000
$ sudo sysctl -q --system
$ cat /proc/sys/fs/inotify/max_user_watches
100000
```

A file in `/etc/sysctl.d` makes the setting permanent. (The old place, `/etc/sysctl.conf`, is no longer read by Debian 13.) We placed 50,000 watches and saw the kernel memory grow by 67 MB, so one watch costs about 1.3 kB, mostly because the inode has to stay in the memory. A higher limit costs nothing as long as nobody uses it.

The third limit is more unpleasant, because it does not fail loudly. Events wait in a queue until the program reads them. If it is busy with something else for too long, the queue is full, and the kernel drops what comes. We let a program create files in a directory and look at the events only afterwards. Each file makes three events, creation, opening and closing:

![Files a late reader hears about, all up to 5461, and never more than that](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inotify_overflow.svg)

The queue holds 16384 events, which is enough for 5461 files and the beginning of one more. What came later is lost. All the program gets is one last event, `Q_OVERFLOW`, and it means: your picture of the directory is no longer right, look at it again. In our script the slow part, the processing, should not happen in the loop that reads the events, if it can take long and many files come at once.

### What inotify does not hear

The events come from the kernel of this machine. If the directory is a network filesystem and a file is created on another computer, the local kernel knows nothing of it, and there is no event. The same holds for `/proc` and `/sys`, whose files do not really exist, and for changes that a program makes through memory mapping (`mmap`).

Inotify also does not say *who* did it. The event has a name and an action, but no process and no user. For this reason, and because events can get lost, it is no tool to prove what has happened on a server. That is the task of the audit system (`auditctl -w /etc/passwd -p wa`, then `ausearch -f /etc/passwd`).

Its younger brother *fanotify* fills some of the gaps. It can watch a whole filesystem with a single mark, it tells the PID, and it can even ask a program for permission before a file is opened. Virus scanners work this way. It needs root for most of this. The small tool `fatrace` uses it, and is a pleasant way to find out who is writing to the disk all the time:

```console
$ sudo timeout 3 fatrace -c -f W > trace &
$ sleep 1; echo "hello" > inbox/hello.txt; sleep 2.5; grep inbox trace
bash(694): CW  /home/ada/inbox/hello.txt
```

The name of the program, its PID, what it did (`O` for opening, `W` for writing, `C` for closing) and the full path of the file.

### Without a script

For a simple "if something arrives, do this", systemd can do the listening. A *path unit* watches a directory and starts a service:

```console
$ sudo tee /etc/systemd/system/inbox.path > /dev/null <<'EOF'
> [Path]
> DirectoryNotEmpty=/home/ada/inbox
> 
> [Install]
> WantedBy=multi-user.target
> EOF
$ sudo tee /etc/systemd/system/inbox.service > /dev/null <<'EOF'
> [Service]
> User=ada
> ExecStart=/bin/sh -c 'mkdir -p /home/ada/done; mv -v /home/ada/inbox/* /home/ada/done'
> EOF
$ sudo systemctl enable -q --now inbox.path
$ sleep 1; ls inbox done
done:
hello.txt
invoice.txt
my order.txt

inbox:
$ echo late > inbox/late.txt
$ sleep 1; ls done
hello.txt
invoice.txt
late.txt
my order.txt
```

This has two advantages over our script. It starts again after a reboot, and `DirectoryNotEmpty` also finds the files that were there before. But it knows nothing about half-written files, so the senders have to rename them into place. More on units is in [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md). For running tests or a build whenever a source file is saved there is `entr`, and to copy a tree to another machine as it changes, `lsyncd`.

And to follow a log file you need none of this. `tail -F app.log | grep --line-buffered ERROR` reads every line, while a script that calls `tail -n 1` after each `MODIFY` misses some, since two quick writes can arrive as one event.

### In a program

Most languages have a library for it, for example `watchdog` in Python. In C it is three system calls. `inotify_init1` opens a queue that is read like a file, `inotify_add_watch` places a watch, and `read` waits for events:

```console
$ cat > watch.c <<'EOF'
> #include <stdio.h>
> #include <stdlib.h>
> #include <sys/inotify.h>
> #include <unistd.h>
> 
> int main(int argc, char **argv) {
>   if (argc != 2) {
>     fprintf(stderr, "usage: %s directory\n", argv[0]);
>     return EXIT_FAILURE;
>   }
>   int queue = inotify_init1(IN_CLOEXEC);
>   if (queue == -1 || inotify_add_watch(queue, argv[1], IN_CLOSE_WRITE | IN_MOVED_TO) == -1) {
>     perror(argv[1]);
>     return EXIT_FAILURE;
>   }
>   _Alignas(struct inotify_event) char buffer[4096];
>   ssize_t length;
>   while ((length = read(queue, buffer, sizeof buffer)) > 0) {
>     for (char *p = buffer; p < buffer + length;) {
>       struct inotify_event *event = (struct inotify_event *)p;
>       if (event->mask & IN_Q_OVERFLOW)
>         puts("events were lost, read the directory again");
>       else if (event->len > 0)
>         printf("ready: %s\n", event->name);
>       p += sizeof *event + event->len;
>     }
>     fflush(stdout);
>   }
>   return EXIT_FAILURE;
> }
> EOF
$ cc -Wall -Wextra watch.c -o watch
$ ./watch tree > log &
$ sleep 0.2; touch tree/x; mv tree/x tree/y; sleep 0.2; cat log
ready: x
ready: y
$ kill $!; sleep 0.1
```

One `read` can return several events, and they have different lengths, because each carries a name. That is why the inner loop moves forward by the size of the event plus `len`. Since the queue is a normal file descriptor, it can also be handed to `poll`, together with network connections.

### Exercises

**1.** Watch a directory with `inotifywait -m`, open a file in it with your favourite editor, change it and save. Which events do you see, and what does this tell you about the way the editor saves?

<details>
<summary>Answer</summary>

It depends on the editor, and this is the point. If you see `MODIFY` and `CLOSE_WRITE` for the name of the file, the editor writes into the old file. Vim, for example, usually makes a backup by renaming and then creates the file anew. You see several names, `MOVED_FROM`, `MOVED_TO` and `CREATE`, and a watch on the file itself would be lost.

</details>

**2.** You want to rebuild a project when a source file changes. The build writes its result into the same tree. What goes wrong, and how do you avoid it?

<details>
<summary>Answer</summary>

The build causes events, which start the next build, and so on without end. Leave out the directory with the results, for example `inotifywait -r --exclude '/build/' src`, or watch only names that end in `.c` and `.h` with `--include`. A second problem is that one "save all" in the editor gives many events. Read the events until it has been quiet for a moment, `read -t 0.5` in a loop, and then build once.

</details>

**3.** `tail -F` prints the message "inotify cannot be used, reverting to polling: Too many open files", although hardly any files are open. Which limit is it?

<details>
<summary>Answer</summary>

`fs.inotify.max_user_instances`, by default 128 per user. The kernel answers `EMFILE` here, whose text is misleading. `tail` still works, but it looks for new lines once a second instead of being told. On machines with many containers that run under one user, this limit is reached easily.

</details>

**4.** Count how many watches each process on your machine has placed. (Every watch is a line that begins with `inotify` in `/proc/PID/fdinfo/N`.)

<details>
<summary>Answer</summary>

```bash
sudo grep -c '^inotify' /proc/[0-9]*/fdinfo/* 2> /dev/null | grep -v ':0$' | sort -t: -k2 -rn | head
```

The number in the path is the PID, and `ps -p` gives the name. On a desktop, editors for programmers and programs that synchronise files are usually at the top.

</details>

**5.** Somebody proposes to watch `/etc/shadow` with inotify and to send a mail at each change, as a protection against break-ins. What do you answer?

<details>
<summary>Answer</summary>

The file is replaced by a new one when a password changes, so one would have to watch `/etc`. The mail would say that something has changed, but not who did it and with which program. An intruder with root rights would simply end the watcher first. As a reminder for honest administrators it may be useful. For anything more, use the audit system, and send its log to another machine.

</details>
