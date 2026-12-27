## Xargs

A program has printed the names of two files that can be deleted. So we send them to `rm`:

```console
$ printf '%s\n' a.tmp b.tmp | rm
rm: missing operand
Try 'rm --help' for more information.
```

"Missing operand" means that `rm` got no file names. But we sent it two! The reason is that a program can receive something in two ways, and `rm` only looks at one of them. A pipe connects the *standard input*, a stream of text from which programs like `cat` and `sort` read their data. File names, however, are usually expected as *arguments*, the words after the command. `rm` never reads its standard input, and neither do `mkdir`, `cp`, `chmod` or `kill`.

`xargs` is the adapter between the two. It reads text from its standard input, makes words of it, and starts a command with these words as arguments:

```console
$ printf '%s\n' a.tmp b.tmp | xargs rm
$ ls
ben's cake.jpg
bread.jpg
old list.tmp
rye.jpg
summer cake.jpg
```

Here it ran `rm a.tmp b.tmp`. That is the whole idea. The rest of this note is about three questions: where one word ends and the next begins, how many words go into one command, and how many commands run at the same time.

### Where does a name end?

There is one file left to delete, and we let `find` look for it:

```console
$ find . -name '*.tmp' | xargs rm
rm: cannot remove './old': No such file or directory
rm: cannot remove 'list.tmp': No such file or directory
```

`xargs` splits at white space, so `./old list.tmp` became two names. Here we were lucky, because neither exists. If there had been a file called `list.tmp`, it would be gone now. Quotes are special to `xargs` too, and a single apostrophe is enough to stop it:

```console
$ printf '%s\n' *.jpg | xargs ls
xargs: unmatched single quote; by default quotes are special to xargs unless you use the -0 option
```

The character that would separate names safely is a new line, one might think. But a file name may contain even that. Only two bytes can never be in it, the slash and the zero byte. So there is an agreement among the tools to end each name with a zero byte. `find` does it with `-print0`, and `xargs` understands it with `-0`:

![The same two names, split at white space into four words, and split at zero bytes into two](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/xargs_split.svg)

```console
$ find . -name '*.tmp' -print0 | xargs -0 rm --
$ printf '%s\0' *.jpg | xargs -0 ls -s
12 ben's cake.jpg
40 bread.jpg
32 rye.jpg
20 summer cake.jpg
```

With `-0`, nothing is special any more, neither spaces nor quotes nor backslashes. Use the pair `-print0` and `-0` always, not only when you expect strange names. `grep -lZ`, `sort -z` and `git ls-files -z` speak the same language. If a list really has one item per line, for example a list of host names from a file, `xargs -d '\n'` splits only at the ends of lines.

And what is the `--` for? It belongs to `rm`, not to `xargs`, and it means "no more options from here on". A name can also begin with a minus sign:

```console
$ touch -- -l
$ printf '%s\0' * | xargs -0 ls
-rw-rw-r-- 1 ada ada 10000 Dec 28 09:00 ben's cake.jpg
-rw-rw-r-- 1 ada ada 40000 Dec 28 09:00 bread.jpg
-rw-rw-r-- 1 ada ada 30000 Dec 28 09:00 rye.jpg
-rw-rw-r-- 1 ada ada 20000 Dec 28 09:00 summer cake.jpg
$ printf '%s\0' * | xargs -0 ls --
-l
ben's cake.jpg
bread.jpg
rye.jpg
summer cake.jpg
$ rm -- -l
```

In the first listing `ls` took the file `-l` for its option. With `rm` and a file called `-rf` the joke would be less funny. (`find .` prints names that start with `./`, so there it cannot happen. It is still a good habit.)

### How many at once?

Without instructions, `xargs` puts as many words as it can into one command. `-n` sets a maximum:

```console
$ printf '%s\n' one two three four five | xargs echo
one two three four five
$ printf '%s\n' one two three four five | xargs -n 2 echo
one two
three four
five
```

This is more than cosmetics. The kernel limits how long a command line may be, normally to 2 MB. A pattern that fits too many files hits this limit:

```console
$ mkdir readings
$ seq 100000 | sed 's|.*|readings/sensor-&.txt|' | xargs touch
$ rm readings/*
bash: /usr/bin/rm: Argument list too long
$ printf '%s\0' readings/* | xargs -0 rm
$ rmdir readings
```

The shell has turned `readings/*` into 100 000 names and could not start `rm` with them. `xargs` knows the limit and starts as many commands as necessary, each with up to 128 kB of names. (`printf` had no problem, because it is built into the shell, and so no program was started.)

You can also see why it does not simply start one command for each file. Starting a program costs about a millisecond, and for small tasks this is most of the work. We set the permissions of 5000 files, in groups of different sizes:

![Time for 5000 files against the number of files per command: one file per command takes seconds, a hundred files per command hundredths of a second](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/xargs_batches.svg)

From about a hundred files per command on, there is little left to gain. So use `-n 1` only if the command accepts just one name, or together with `-P`, which comes below.

### The name in the middle

`xargs` appends the words at the end. If they belong somewhere else, `-I` defines a placeholder, usually `{}`:

```console
$ printf '%s\n' web1 web2 | xargs -I {} echo ssh {} uptime
ssh web1 uptime
ssh web2 uptime
$ mkdir backup
$ printf '%s\0' *.jpg | xargs -0 -I {} cp -- {} backup/{}.old
$ ls backup
ben's cake.jpg.old
bread.jpg.old
rye.jpg.old
summer cake.jpg.old
```

With `-I`, one command is started for each item, and an item is then a whole line, spaces included. (Quotes stay special here too, unless you use `-0` or `-d`.) For copying many files into one directory you do not need it. `cp -t backup` takes the target first, and then `xargs -0 cp -t backup --` can handle all names in one go.

If you need a pipe or a variable for each item, you need a shell, and here is a trap that has opened security holes in real scripts. This looks reasonable:

```console
$ touch 'rolls$(touch HACKED).jpg'
$ find . -name 'rolls*' -print0 | xargs -0 -I {} sh -c 'echo "found {}"'
found ./rolls.jpg
$ ls
HACKED
backup
ben's cake.jpg
bread.jpg
rolls$(touch HACKED).jpg
rye.jpg
summer cake.jpg
```

`xargs` pasted the name into the *program text* of the shell, and the shell executed what was in it. Anybody who can create a file in this directory can run commands under your name. Hand the name over as an argument instead:

```console
$ rm HACKED
$ find . -name 'rolls*' -print0 | xargs -0 -n 1 sh -c 'echo "found $1"' _
found ./rolls$(touch HACKED).jpg
$ rm rolls*
```

The shell now gets the name in `$1`, as data. The `_` fills the place of `$0`, the name of the script.

### Several at the same time

`-P` allows a number of commands to run in parallel. Four jobs that each wait for one second:

```console
$ TIMEFORMAT='%0R s'
$ time printf '%s\n' 1 1 1 1 | xargs -n 1 sleep
4 s
$ time printf '%s\n' 1 1 1 1 | xargs -n 1 -P 4 sleep
1 s
```

The `-n 1` is needed here. Without it, `xargs` would put all words into a single command, and there would be nothing to run in parallel. How much you gain depends on what the jobs do. This was measured on a machine with two processors:

![Eight jobs that calculate do not get faster beyond two at a time, eight jobs that wait get faster with every step](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/xargs_parallel.svg)

Compressing files keeps a processor busy, so more than two jobs only get in each other's way: with four at a time each one takes twice as long. `nproc` prints the number of processors, and `-P "$(nproc)"` is a good choice for such work. Jobs that wait for a network, as `ssh` and `curl` do, hardly need a processor, and there 20 at a time can be sensible, if the other side does not mind.

Results come in the order in which the jobs finish, and long outputs can be mixed up:

```console
$ printf '%s\n' 3 1 2 | xargs -n 1 -P 3 sh -c 'sleep $1; echo "job $1 done"' _
job 1 done
job 2 done
job 3 done
```

If that matters, let each job write to its own file, or use GNU `parallel`, which collects the output of each job. And do not use `-P` when one job needs the result of another.

### Before and after

A mistake with `xargs rm` cannot be undone. So first let a harmless command take the place of the dangerous one:

```console
$ printf '%s\0' *cake.jpg | xargs -0 printf 'would remove: %s\n'
would remove: ben's cake.jpg
would remove: summer cake.jpg
```

`-t` prints each command just before it runs, and `-p` also asks for permission.

What happens if there is nothing to do? GNU `xargs` runs the command once anyway, without arguments. For `rm` that gives an error message, but there are commands for which "no arguments" means "everything here". `-r` prevents it:

```console
$ find . -name '*.nothing' -print0 | xargs -0 ls
backup
ben's cake.jpg
bread.jpg
rye.jpg
summer cake.jpg
$ find . -name '*.nothing' -print0 | xargs -0 -r ls
```

The first command listed the whole directory. `-r`, `-0` and `-print0` were extensions for a long time. Since 2024 they are part of the POSIX standard, so you will find them on nearly every system.

If one of the commands fails, `xargs` still does the others and reports 123 at the end. A command that ends with 255 stops it at once:

```console
$ printf '%s\0' bread.jpg missing.jpg rye.jpg | xargs -0 -n 1 ls; echo "status $?"
bread.jpg
ls: cannot access 'missing.jpg': No such file or directory
rye.jpg
status 123
```

### Do you need it?

Often there is a simpler way. If the shell can describe the files with a pattern, `rm -- *.tmp` is all you need. The often seen `ls | grep .tmp | xargs rm` does the same with three programs and fails with spaces. If `find` has selected the files, it can also start the command:

| | |
| --- | --- |
| `find . -name '*.tmp' -delete` | for deleting, no other program at all |
| `find . -name '*.html' -exec chmod 644 {} +` | many names per command, like `xargs` |
| `find . -name '*.html' -exec chmod 644 {} \;` | one command per file, slow as shown above |

All three are safe for any name, and with no results they do nothing. Then `xargs` remains for two cases: when you want `-P`, and when the names come from something other than `find`. If you want to do several things with each file, a loop is easier to read:

```console
$ find . -maxdepth 1 -name '*.jpg' -print0 | sort -z | while IFS= read -r -d '' photo; do
>     echo "$photo: $(wc -c < "$photo") bytes"
> done
./ben's cake.jpg: 10000 bytes
./bread.jpg: 40000 bytes
./rye.jpg: 30000 bytes
./summer cake.jpg: 20000 bytes
```

`IFS=` keeps spaces at the ends of a name, `-r` keeps backslashes, and `-d ''` reads up to a zero byte. One thing to know about this loop: commands in it share its standard input. An `ssh` in there reads the rest of your list and the loop ends after the first round. Give it `ssh -n` or `< /dev/null`. `xargs` does this for its commands by itself.

More about searching is in [Finding Files](https://github.com/djeada/Linux-Notes/blob/main/notes/finding_files.md).

### Exercises

**1.** Without running it: what does `echo "a b c" | xargs -I {} echo "[{}]"` print, and what does `echo "a b c" | xargs -n 1 echo` print? Then try it.

<details>
<summary>Answer</summary>

```console
$ echo "a b c" | xargs -I {} echo "[{}]"
[a b c]
$ echo "a b c" | xargs -n 1 echo
a
b
c
```

With `-I` an item is a whole line. Otherwise it is a word.

</details>

**2.** Compute the SHA-256 sums of all photos, two at a time, and save them in a file sorted by name.

<details>
<summary>Answer</summary>

```console
$ find . -maxdepth 1 -name '*.jpg' -print0 | xargs -0 -n 1 -P 2 sha256sum | sort -k 2 > sums.txt
$ cut -c1-8,65- sums.txt
b3ef05ce  ./ben's cake.jpg
b907c7b5  ./bread.jpg
f45ba18b  ./rye.jpg
4eda0e62  ./summer cake.jpg
```

The sorting is necessary because the jobs may finish in any order.

</details>

**3.** `git branch --merged | grep -v main | xargs git branch -d` deletes old branches. What happens if there are none?

<details>
<summary>Answer</summary>

`xargs` runs `git branch -d` once without a name, and git complains that a branch name is required. With `xargs -r` nothing happens. Here it is only ugly, but with a command that does something without arguments it would be an error.

</details>

**4.** A list `users.txt` contains one name per line. Why is `xargs -n 1 -P 8 ./create-user.sh < users.txt` a bad idea if the script does "read the highest ID, add one, write the new user"?

<details>
<summary>Answer</summary>

Two scripts can read the same highest ID at the same time and create two users with one ID. Parallel jobs must be independent of each other. What they share has to be protected, for example with `flock`.

</details>

**5.** A colleague uses `xargs wc -l` to count the lines of all his source files, and takes the number in the last line, "total". For large projects the number is much too small. Why?

<details>
<summary>Answer</summary>

The names did not fit into one command, so `xargs` started `wc` several times, and each one printed a total of its own. The last line is only the sum of the last group. This is the price of the automatic splitting: a command that summarises all its arguments may be started more than once. `find ... -print0 | xargs -0 cat | wc -l` gives the true sum.

</details>
