## Data Streams: Pipes and Redirection

You let a backup run at night with `./backup.sh > backup.log`. In the morning the log looks perfect, but the backup is missing, and the error message that would explain it is not in the log. The next day you follow the log of a web server with `tail -f`, sent through `grep` and `cut` to keep only what matters. For minutes nothing appears, although you know that requests are coming in.

Neither is a bug. Both follow from the way a program is connected to the world. A program does not write "to the screen". It writes to a numbered channel, and somebody else has decided where that channel leads. Once you can see these connections, you can also change them, and that is most of what a shell does all day.

We use the access log of a small bakery's web site. Each line is one request:

```console
$ head -3 access.log
198.51.100.232 - - [26/Dec/2026:06:00:41 +0000] "GET / HTTP/1.1" 200 5120
198.51.100.198 - - [26/Dec/2026:06:01:31 +0000] "GET / HTTP/1.1" 304 0
198.51.100.30 - - [26/Dec/2026:06:04:07 +0000] "GET / HTTP/1.1" 304 0
```

### Three channels

Every program starts with three open channels, called *standard streams*. Channel 0 is *standard input* (stdin), where it reads. Channel 1 is *standard output* (stdout), for results. Channel 2 is *standard error* (stderr), for messages to the human: errors, warnings, progress. The numbers are called *file descriptors*, and Linux shows where they lead:

```console
$ ls -l /proc/self/fd
total 0
lrwx------ 1 ada ada 64 Dec 28 09:00 0 -> /dev/pts/0
lrwx------ 1 ada ada 64 Dec 28 09:00 1 -> /dev/pts/0
lrwx------ 1 ada ada 64 Dec 28 09:00 2 -> /dev/pts/0
lr-x------ 1 ada ada 64 Dec 28 09:00 3 -> /proc/713/fd
```

All three go to `/dev/pts/0`, the terminal in which this runs. (Channel 3 is the directory that `ls` is just reading.) So results and errors arrive on the same screen and look alike, until you send them to different places.

![A program on a terminal, and two programs connected by a pipe; the errors of both still go to the screen](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/pipes_streams.svg)

The program itself does not know what is at the other end, and usually does not care. That is why `grep` can read from a file, a keyboard or another program without a line of code for it.

### Redirection

The shell can connect a channel to a file before it starts the program. `>` does it with standard output:

```console
$ ls access.log missing.log > out.txt
ls: cannot access 'missing.log': No such file or directory
$ cat out.txt
access.log
```

The result went into the file, and the error still came to the screen, because `>` is short for `1>` and does not touch channel 2. This is the first puzzle. The script did report its error, but not on the channel that was saved. For errors there is `2>`:

```console
$ ls access.log missing.log 2> errors.txt
access.log
$ cat errors.txt
ls: cannot access 'missing.log': No such file or directory
$ ls access.log missing.log 2> /dev/null
access.log
```

`/dev/null` is a device that swallows everything. It is handy when a search like `find / -name core` drowns in "Permission denied". But every error goes there, also the one you did not expect, so in a script a file is the better place.

`>` empties a file that exists, and `>>` appends to it (`2>>` for errors). In the other direction, `<` connects a file to standard input:

```console
$ wc -l access.log
2711 access.log
$ wc -l < access.log
2711
```

In the second line `wc` prints no name, because it does not know one. It only sees a channel with data.

The shell opens the files *before* the program starts, and this has two consequences that everybody meets sooner or later. The first one costs data:

```console
$ cp access.log copy.log
$ sort copy.log > copy.log
$ wc -c copy.log
0 copy.log
```

When `sort` began to read, the shell had already emptied the file. Write to another file and rename it afterwards, or use the option that many programs have for this purpose, here `sort -o copy.log copy.log`. With `set -o noclobber`, the shell refuses to overwrite files with `>`, and you have to insist with `>|`.

The second one concerns `sudo`:

```console
$ sudo echo "Fresh bread from 6 am" > /etc/motd
bash: /etc/motd: Permission denied
$ echo "Fresh bread from 6 am" | sudo tee /etc/motd
Fresh bread from 6 am
```

In the first line only `echo` runs as root. The file is opened by your own shell, which may not do that. In the second line the program that opens the file is `tee`, and `tee` runs as root. We will meet it again.

### Both streams in one file

To save results and errors together, send channel 2 to where channel 1 goes. This is written `2>&1`, and it has to come last:

```console
$ ls access.log missing.log > out.txt 2>&1
$ cat out.txt
ls: cannot access 'missing.log': No such file or directory
access.log
$ ls access.log missing.log 2>&1 > out.txt
ls: cannot access 'missing.log': No such file or directory
$ cat out.txt
access.log
```

The difference is easier to see if you read `2>&1` as "make 2 a copy of what 1 is now", not as "tie 2 to 1". The shell works from left to right:

![The table of channels after each step: in the first order both end in the file, in the second the errors stay on the terminal](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/pipes_order.svg)

Bash has the short form `&> out.txt` for this, and `&>> out.txt` to append. Keep it out of scripts that start with `#!/bin/sh`. On Debian and Ubuntu that is a smaller shell, dash, which understands something else:

```console
$ dash -c 'ls access.log missing.log &> all.txt; wait'
ls: cannot access 'missing.log': No such file or directory
access.log
$ wc -c all.txt
0 all.txt
```

Dash has read `ls ... &`, a job in the background, and then `> all.txt`, which creates an empty file. There is no error message for that.

To redirect a whole script, put `exec > backup.log 2>&1` near its top. `exec` without a program changes the channels of the shell itself, and everything it starts afterwards inherits them.

### Pipes

The bar `|` connects the standard output of one program to the standard input of the next. Who are the most frequent visitors of the site? No program answers that, but five small ones do. Watch the text change from step to step:

```console
$ cut -d' ' -f1 access.log | head -4
198.51.100.232
198.51.100.198
198.51.100.30
198.51.100.57
$ cut -d' ' -f1 access.log | sort | head -4
192.0.2.10
192.0.2.10
192.0.2.10
192.0.2.10
$ cut -d' ' -f1 access.log | sort | uniq -c | head -4
     11 192.0.2.10
      2 192.0.2.101
      3 192.0.2.102
      2 192.0.2.103
$ cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head -4
    311 203.0.113.66
    106 198.51.100.74
     94 198.51.100.226
     81 198.51.100.225
```

`cut` takes the first field, where fields are separated by a space. `sort` brings equal lines together. This is necessary because `uniq` only compares each line with the one before it. `uniq -c` replaces each group by one line with its count, and the second `sort` orders by number (`-n`), largest first (`-r`). One address stands out. What did it want?

```console
$ grep '^203.0.113.66 ' access.log | cut -d' ' -f6,7,9 | sort | uniq -c
    311 "POST /wp-login.php 404
```

It tried to log in to a WordPress that is not there, 311 times. Build your own pipelines in the same way, one step at a time with `head` at the end, and look at what comes out before you add the next.

The programs in a pipeline do not run one after the other. They all start together, and each works on what has arrived so far:

```console
$ TIMEFORMAT='%0R s'
$ time sleep 1 | sleep 1 | sleep 1
1 s
```

Between them is a buffer in the memory of the kernel, normally of 64 kB. If it is empty, the reader waits. If it is full, the writer waits. Here a fast program writes into a pipe, and a slow one starts to read half a second later:

![The writer fills 64 kB at once, then stands still until the reader starts, and from then on goes at the speed of the reader](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/pipes_full.svg)

So a pipeline runs at the speed of its slowest part, and it can process a file of 100 GB without needing more memory than for a small one. (`sort` is an exception. It has to see the last line before it can print the first, and for large inputs it works with temporary files.)

What if the reader leaves early? `yes` prints the letter y for ever, and yet this ends at once:

```console
$ yes | head -2; echo "${PIPESTATUS[@]}"
y
y
141 0
```

After two lines `head` is done and closes its end. The next time `yes` writes, the kernel ends it with the signal SIGPIPE. Bash keeps the exit status of each part in `PIPESTATUS`, and 141 is 128 plus 13, the number of that signal.

The status of the pipeline as a whole is that of its *last* part, which hides failures:

```console
$ grep POST missing.log | sort; echo "status $?"
grep: missing.log: No such file or directory
status 0
$ set -o pipefail
$ grep POST missing.log | sort; echo "status $?"
grep: missing.log: No such file or directory
status 2
$ set +o pipefail
```

`sort` was happy to sort nothing. In scripts, `set -o pipefail` makes the pipeline fail if any part fails. The price is that `yes | head -2` then counts as failed too, with 141. So a script with `set -e` and `pipefail` can stop at a harmless `head` or `grep -q` in a pipeline.

A pipe carries only channel 1, as the picture above shows. To send the errors through it as well, write `2>&1 |`, or `|&` in Bash:

```console
$ ls access.log missing.log | wc -l
ls: cannot access 'missing.log': No such file or directory
1
$ ls access.log missing.log |& wc -l
2
```

### Keeping a copy

`tee` writes its input to a file and also passes it on, like a T-piece in a water pipe:

```console
$ cut -d' ' -f1 access.log | sort -u | tee visitors.txt | wc -l
421
$ head -2 visitors.txt
192.0.2.10
192.0.2.101
```

`tee -a` appends. The common use is to watch a long job and keep its log: `make |& tee build.log`. Here is what goes where:

| | screen shows | file gets |
| --- | --- | --- |
| `> file` | errors | output |
| `2> file` | output | errors |
| `> file 2>&1` or `&> file` | nothing | both |
| `\| tee file` | both | output |
| `\|& tee file` | both | both |

With `>>`, `2>>`, `&>>` and `tee -a` the file is extended instead of replaced.

### Why nothing appears

Now to the second puzzle. We send one line, wait two seconds, and send another one. The loop at the end prints when each line arrives:

```console
$ SECONDS=0
$ (echo first; sleep 2; echo second) | grep . | while read -r line; do echo "$SECONDS s: $line"; done
2 s: first
2 s: second
$ SECONDS=0
$ (echo first; sleep 2; echo second) | grep --line-buffered . | while read -r line; do echo "$SECONDS s: $line"; done
0 s: first
2 s: second
```

In the first run `grep` found "first" immediately and kept it to itself. Handing data to the kernel takes a system call, and one call for every line would be slow. So the C library collects the output. If channel 1 is a terminal, it passes on every finished line, because a human is waiting. If it is a pipe or a file, it waits until a block is full, here 4096 bytes, or the program ends. With a steady stream of lines it looks like this:

![With line buffering the lines arrive evenly, without it 56 lines arrive together about every 1.1 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/pipes_buffering.svg)

On a busy server you do not notice. With one request per minute, you wait for an hour. The last program in the pipeline writes to your terminal and is innocent. It is the ones in the middle that need the hint:

```text
tail -f access.log | grep --line-buffered POST | cut -d' ' -f1,7
```

`grep` has `--line-buffered`, `sed` has `-u`, Python has `python3 -u`, and in awk you call `fflush()` after `print`. For other programs, `stdbuf -oL cut ...` changes the setting from outside. It works only for programs that leave buffering to the C library, so not for Python or for statically linked programs. The last resort is to pretend that there is a terminal, which is what `script` can do:

```console
$ (echo first; sleep 2; echo second) | script -qc 'cut -c1-9' /dev/null | cat -A
first^M$
first^M$
second^M$
second^M$
```

Here `cut` believes in a terminal, but you also get what a terminal does. It shows the input again (as it does when you type), so each line appears twice, and each line ends with a carriage return, shown as `^M`. `/dev/null` is the place for the transcript that `script` would otherwise save.

### Filters

A program that reads standard input, changes something and writes standard output is called a *filter*. Most of them are small, and their strength is in the combination. Two have their own notes: [grep](https://github.com/djeada/Linux-Notes/blob/main/notes/grep.md) selects lines, [sed and awk](https://github.com/djeada/Linux-Notes/blob/main/notes/sed_and_awk.md) edit text and calculate with columns. The others are quickly explained:

| | does | often used |
| --- | --- | --- |
| `sort` | orders lines | `-n` as numbers, `-r` reversed, `-u` each line once, `-t: -k3,3` by field 3, separated by colons |
| `uniq` | merges equal neighbours | `-c` with their number, `-d` only repeated ones, `-u` only single ones |
| `cut` | takes columns | `-d: -f1,3` fields, `-c1-10` characters |
| `tr` | replaces characters | `tr a-z A-Z`, `-d` deletes them, `-s` squeezes repeated ones into one |
| `wc` | counts | `-l` lines (more exactly, newline characters), `-w` words, `-c` bytes, `-m` characters |
| `head`, `tail` | first and last lines | `-n 20`, `tail -n +2` from line 2 on, `tail -f` keeps waiting for more |
| `paste` | puts files side by side | `-d,` with a comma, `-s` everything in one line |

`cut` counts every separator, so two spaces in a row make an empty field. Squeeze them first with `tr -s ' '`, or use awk, which treats any amount of white space as one gap.

With `sort` there are two surprises. It compares text unless you tell it otherwise, and what the order of text is depends on your language settings:

```console
$ printf '%s\n' 9 10 100 | sort | paste -sd' '
10 100 9
$ printf '%s\n' 9 10 100 | sort -n | paste -sd' '
9 10 100
$ printf '%s\n' error Bread bread Error | LC_ALL=C sort | paste -sd' '
Bread Error bread error
$ printf '%s\n' error Bread bread Error | LC_ALL=en_US.UTF-8 sort | paste -sd' '
bread Bread error Error
```

As text, 100 comes before 9, because 1 comes before 9. In the C locale capitals come before all small letters, and in English they are mixed as in a dictionary. If a script depends on the order, set `LC_ALL=C`. Then the result is the same everywhere, and it is faster too: for 3 million lines `sort` needed 1.2 seconds instead of 6.6.

### A command in the place of a file

A pipe has one entrance. But `diff` and `comm` want two files. *Process substitution* `<(command)` runs a command and puts a file name in its place, from which its output can be read:

```console
$ echo <(true)
/dev/fd/63
$ grep 26/Dec access.log | cut -d' ' -f1 | sort -u | wc -l
305
$ comm -12 <(grep 26/Dec access.log | cut -d' ' -f1 | sort -u) <(grep 27/Dec access.log | cut -d' ' -f1 | sort -u) | wc -l
233
```

`comm -12` prints the lines that two sorted files share, so this is the number of visitors who came on both days. In the same way, `diff <(ssh web1 cat /etc/hosts) /etc/hosts` compares a file with that of another computer, without a temporary file. The name leads to a pipe, so it can be read only once and from start to end. A program that jumps around in its input, such as `unzip`, does not accept it.

The other direction is `>(command)`, a file name for writing. With `tee` it distributes one stream over several programs:

```console
$ tee < access.log >(grep '" 404 ' > notfound.txt) >(grep '" 500 ' > broken.txt) > /dev/null
$ sleep 1
$ wc -l notfound.txt broken.txt
  389 notfound.txt
   13 broken.txt
  402 total
```

Why the `sleep`? The shell does not wait for programs in `>( )`. Without it, `wc` might look at files that are not finished.

Process substitution also solves an old riddle. A loop at the end of a pipe forgets its variables:

```console
$ n=0
$ grep '" 500 ' access.log | while read -r line; do n=$((n + 1)); done
$ echo $n
0
$ while read -r line; do n=$((n + 1)); done < <(grep '" 500 ' access.log)
$ echo $n
13
```

In Bash each part of a pipeline runs in a process of its own, and a variable set there is gone when the process ends. In the second form the loop runs in your shell. Process substitution exists in Bash, zsh and ksh, but not in `sh`.

### Text in the script itself

For a few lines of input you need no file. A *here-document* takes everything up to a line with a word of your choice, usually `EOF`:

```console
$ day=Sunday
$ cat <<EOF > notice.txt
> Closed on $day.
> $(grep -c bread.html access.log) visits to our bread page so far.
> EOF
$ cat notice.txt
Closed on Sunday.
448 visits to our bread page so far.
$ cat <<'EOF'
> A literal $day
> EOF
A literal $day
```

The shell fills in variables and commands, except when the word is quoted. Quote it whenever the text contains `$` or backticks of its own, for example a script or an nginx configuration. With `<<-EOF`, tabs at the start of the lines are removed, so that the text can be indented. For a single line there is the *here-string*, `wc -w <<< "$day"`.

Programs that send something read it from standard input as well, for example `date | mail -s "Still alive" ada@example.org` on a machine with a mail system.

### Where pipes stop being right

What travels through a pipe is bytes, and the filters agree only on "lines with fields". File names may contain spaces and even newlines, and then a list of names in lines breaks (see [Xargs](https://github.com/djeada/Linux-Notes/blob/main/notes/xargs.md)). `cut -d,` does not know that a comma in quotes belongs to the text, so real CSV files need a CSV parser, and JSON needs `jq`. A pipeline of more than about six parts, or one that needs a second look at its data, is usually easier to read as a small Python script.

### Exercises

**1.** Which are the five most frequent words in `/usr/share/common-licenses/GPL-3`? Capital and small letters should count as the same.

<details>
<summary>Answer</summary>

Make small letters, turn everything that is not a letter into a newline, and count as before:

```console
$ tr A-Z a-z < /usr/share/common-licenses/GPL-3 | tr -cs a-z '\n' | sort | uniq -c | sort -rn | head -5
    345 the
    221 of
    192 to
    184 a
    151 or
```

`-c` means the complement, all characters except these, and `-s` squeezes several newlines into one.

</details>

**2.** Which login shells in `/etc/passwd` are used by exactly one account? The shell is the seventh field, separated by colons.

<details>
<summary>Answer</summary>

```console
$ cut -d: -f7 /etc/passwd | sort | uniq -u
/bin/false
/bin/sync
```

`uniq -u` prints the lines that have no equal neighbour. With `uniq -c` you see all shells and how often each is used.

</details>

**3.** List the `.conf` files directly in `/etc`, the shortest name first.

<details>
<summary>Answer</summary>

Put the length in front, sort by it, and remove it again:

```console
$ (cd /etc && printf '%s\n' *.conf) | awk '{ print length($0), $0 }' | sort -n | cut -d' ' -f2- | head -4
gai.conf
pam.conf
ucf.conf
host.conf
```

This trick of adding a key, sorting and removing the key works for any order that `sort` does not know.

</details>

**4.** You want to search the *errors* of a program with `grep`, but not its output. `prog | grep x` searches the output. What does `prog 2>&1 > /dev/null | grep x` do, and why is this order right here?

<details>
<summary>Answer</summary>

It does what you want. The pipe is connected first, so at the start channel 1 leads into the pipe. `2>&1` makes channel 2 a copy of that, and then channel 1 is sent to `/dev/null`. Only the errors remain in the pipe:

```console
$ ls access.log missing.log 2>&1 > /dev/null | grep -c missing
1
```

</details>

**5.** `./deploy.sh | tee deploy.log && echo "Done"` prints "Done" although the deployment failed. Why, and what can you do?

<details>
<summary>Answer</summary>

`&&` looks at the status of the pipeline, which is that of `tee`, and `tee` had no problem. With `set -o pipefail` before it, the failure of `deploy.sh` counts. Without changing the setting, look at `${PIPESTATUS[0]}` directly after the pipeline. Error messages are missing in `deploy.log` too, unless you write `|&`.

</details>
