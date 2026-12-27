## Finding Files

Somewhere on this computer is the invoice for the heating. You saved it a year ago, the name had "invoice" in it, and that is all you remember. A little later you get a message that the disk is nearly full, and now you look for files again, this time without any idea of their names.

There are two ways to answer such questions. You can walk through all the directories and look at every file. That is `find`. Or you can look into a list of names that was made last night. That is `locate`. The first is slower, but it is never out of date and can ask about anything, for example size, age or owner. This note is mostly about `find`, because it is the one that you need to understand. At the end comes a third question that sounds similar, which program is started when you type a name.

### The first search

```console
$ find . -name 'invoice*'
./docs/2026/invoice 0417.pdf
./docs/2026/invoice-1103.pdf
./downloads/invoice-1103.pdf.part
$ find . -iname 'invoice*'
./docs/2025/Invoice-heating.pdf
./docs/2026/invoice 0417.pdf
./docs/2026/invoice-1103.pdf
./downloads/invoice-1103.pdf.part
```

`find` starts in the directory that you name first, here `.`, the current one, and goes down into every directory below it. `-name` compares the name with a pattern, and `-iname` does the same without regard to capital letters. There is the heating.

The pattern has to match the whole name, so `-name invoice` finds only something that is called exactly `invoice`. It is compared with the name alone, not with the path. For the path there is `-path '*2025*'`.

The quotes are not decoration. Look what happens without them:

```console
$ cd docs/2026
$ find . -name invoice*.pdf
find: paths must precede expression: `invoice-1103.pdf'
find: possible unquoted pattern after predicate `-name'?
$ cd
```

The shell replaces the pattern by the names that it finds in the current directory, before `find` starts (see [Files and Directories](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md)). Here there were two, and `find` did not know what to do with the second. This was the lucky case. With exactly one match, `find` would have searched for that one name and not told you that anything is wrong.

### A walk with questions

After the starting directory you can write as many tests as you like. For every entry `find` goes through them from left to right and stops at the first "no". What passes all of them is printed. This is how it looks for the large libraries in `/usr`, with `find /usr -type f -name '*.so*' -size +1M`:

![31 603 entries below /usr shrink to 24 403 files, 808 libraries and 34 large ones as they pass the tests](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/find_sieve.svg)

The tests that you need most often:

| Test | True for |
| --- | --- |
| `-type f`, `-type d`, `-type l` | files, directories, symbolic links |
| `-name '*.pdf'`, `-iname` | the name, the name without regard to case |
| `-size +10M` | more than 10 MB (`k`, `M`, `G`, and `c` for bytes) |
| `-mtime -7` | content changed in the last 7 days |
| `-mmin -60` | content changed in the last 60 minutes |
| `-newer other` | content changed later than that of the file `other` |
| `-user ben`, `-nouser` | owned by ben, owner has no account any more |
| `-perm /4000` | permissions, see [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md) |
| `-empty` | an empty file or directory |

So this finds what fills the disk:

```console
$ find . -type f -size +10M
./downloads/film.mkv
./old/backup.tar
```

And this finds what you worked on in the last week. `!` in front of a test reverses it:

```console
$ find . -type f -mtime -7 ! -path '*/node_modules/*'
./downloads/film.mkv
./projects/shop/build.log
./projects/shop/app.js
./projects/shop/style.css
```

With numbers, `+` means more than, `-` means less than, and no sign means exactly. That looks simple, but `find` compares whole units, and it rounds:

![Files of 1 MB and less match -size -2M, and files changed in the last 48 hours match -mtime -2](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/find_rounding.svg)

A size is rounded *up*. Every file that is not empty has at least 1 MB in this counting, and therefore `-size -1M` finds nothing but empty files:

```console
$ ls -lh projects/shop
total 904K
-rw-rw-r--  1 ada ada 3.1K Dec 27 16:40 app.js
-rw-rw-r--  1 ada ada 891K Dec 28 08:10 build.log
drwxrwxr-x 42 ada ada 4.0K Dec 28 09:00 node_modules
-rw-rw-r--  1 ada ada  910 Dec 23 11:05 style.css
$ find projects/shop -maxdepth 1 -type f -size -1M
$ find projects/shop -maxdepth 1 -type f -size -1024k
projects/shop/build.log
projects/shop/app.js
projects/shop/style.css
```

Use a smaller unit, as in the last line. Without a letter the unit is a block of 512 bytes, so `-size +2000` means more than about 1 MB. An age is rounded *down* to whole days. `-mtime +1` therefore means at least two days old, and `-mtime 0` means less than 24 hours.

If you think in dates, `-newermt` is easier. It takes a date or a time. This is everything from November:

```console
$ find . -newermt 2026-11-01 ! -newermt 2026-12-01
./docs/2026/invoice-1103.pdf
./docs/2026/taxes.ods
./downloads/invoice-1103.pdf.part
```

All these tests look at the last change of the content. There are the same ones for the last access (`-atime`, `-anewer`), but Linux does not record every access, so do not build on them. It cannot search by the time of creation on most systems. [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md) explains the different times.

### Or, and brackets

Tests that stand side by side must all be true. For "or" write `-o`. But "and" binds more strongly than "or", as multiplication binds more strongly than addition, and this leads to a mistake that is hard to see:

```console
$ find projects/shop -maxdepth 1 -name '*.css' -o -name '*.js' -size +2k
projects/shop/app.js
projects/shop/style.css
$ find projects/shop -maxdepth 1 \( -name '*.css' -o -name '*.js' \) -size +2k
projects/shop/app.js
```

We asked for style sheets and scripts of more than 2 kB. The first command also prints `style.css`, which has only 910 bytes, because the size belongs to `*.js` alone. Brackets around the "or" repair it. They need backslashes, because brackets mean something to the shell too. When a search with `-o` finds too much, look here first.

### Do something with the result

Without another word, `find` prints the paths. Other actions can take the place of this. `-ls` prints a line with all details. `-printf` prints what you choose, and that makes a list of the largest files:

```console
$ find . -type f -printf '%s %TY-%Tm-%Td %p\n' | sort -rn | head -3
131072000 2026-12-26 ./downloads/film.mkv
47185920 2026-02-11 ./old/backup.tar
912384 2026-12-28 ./projects/shop/build.log
```

`%s` is the size in bytes, `%T` the time of the change, and `%p` the path. Add `/` as the starting point, and you know what to do about the full disk. ([Disk Usage](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_usage.md) has more on that.)

`-exec` runs any command. `{}` stands for the path that was found:

```console
$ find docs -name '*.pdf' -exec echo found: {} \;
found: docs/2025/Invoice-heating.pdf
found: docs/2026/invoice 0417.pdf
found: docs/2026/invoice-1103.pdf
$ find docs -name '*.pdf' -exec echo found: {} +
found: docs/2025/Invoice-heating.pdf docs/2026/invoice 0417.pdf docs/2026/invoice-1103.pdf
```

With `\;` at the end the command is started once for every file. (The backslash keeps the shell from taking the semicolon for itself.) With `+`, which must follow directly after `{}`, it is started once and receives many files together. Use `+` whenever the command can take several names. Starting a program takes about a millisecond, and this adds up. Here is the time for 3000 files, together with a comparison that we will need further down:

![find needs 431 ms for a name on a small server and locate 3 ms; chmod for 3000 files takes 2.2 s one by one and 10 ms together](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/find_speed.svg)

Names with spaces are safe in both forms, because no shell looks at them again. If you send the names through a pipe instead, they are not, and you need `-print0`. [Xargs](https://github.com/djeada/Linux-Notes/blob/main/notes/xargs.md) shows how.

### Deleting what was found

This is the most useful and the most dangerous action. Always run the search without it first and read the list:

```console
$ find downloads -name '*.part'
downloads/invoice-1103.pdf.part
$ find downloads -name '*.part' -delete
```

`-delete` is an action, and actions are also carried out from left to right. In the wrong place it does not wait for the tests:

```console
$ mkdir practice
$ touch practice/{a.bak,b.txt,c.txt}
$ find practice -delete -name '*.bak'
$ ls practice
ls: cannot access 'practice': No such file or directory
```

Everything is gone, even the directory, because `-delete` came before the question about the name. It belongs at the very end.

If you want to decide for each file, use `-ok` in place of `-exec`. It shows the command and waits for a `y`:

```console
$ find old -name '*.tar' -ok rm -- {} \;
< rm ... old/backup.tar > ?
```

(Nobody has answered here, so nothing was deleted.) The `--` tells `rm` that no options follow. It is not needed as long as every path starts with `./` or a directory name, but it does no harm.

### Where not to look

A search outside your home directory meets directories that you may not read:

```console
$ find /etc/ssl -name '*.cnf'
/etc/ssl/openssl.cnf
find: ‘/etc/ssl/private’: Permission denied
```

Such a line is not a result but an error, and errors go to a separate channel. In a search from `/` there can be hundreds of them. `2> /dev/null` throws them away, and `sudo find` avoids them. If you throw them away, remember that you did, because "not found" then only means "not found where I was allowed to look".

You can also save time. `-maxdepth 2` goes down only two levels. `-xdev` stays on one filesystem, which keeps a search from `/` out of `/proc`, network disks and backup disks. And `-prune` skips a directory with everything in it:

```console
$ find . -name node_modules -prune -o -name '*.js' -print
./projects/shop/app.js
```

Read it as a sentence: if the name is `node_modules`, do not go in, or else, if the name ends in `.js`, print it. The `-print` has to be written here. Without it `find` would print whatever the whole expression accepts, and that includes the skipped directory itself. `! -path '*/node_modules/*'`, which we used above, gives the same result, but it walks through all of it and throws it away.

### locate: ask the list

`locate` does not look at the disk at all. The program `updatedb` walks through the disk once a day and writes all paths to a database, and `locate` searches in this. It is often not installed. The package is called `plocate`, on older systems `mlocate`. It brings a systemd timer that starts `updatedb`, and you can start it yourself:

```console
$ sudo updatedb
$ locate -i invoice
/home/ada/docs/2025/Invoice-heating.pdf
/home/ada/docs/2026/invoice 0417.pdf
/home/ada/docs/2026/invoice-1103.pdf
```

It takes 3 ms where `find` took 58 ms or, when nothing was in memory yet, 431 ms. The larger the disk, the larger the difference.

It searches in the whole path, so any part of any directory name counts. `-b` limits it to the last part. With a pattern, the pattern has to match completely, and this gives a trick for exact names. The backslash is a pattern character without any effect:

```console
$ locate -b '\invoice-1103.pdf'
/home/ada/docs/2026/invoice-1103.pdf
$ locate -r '/docs/.*pdf$'
/home/ada/docs/2025/Invoice-heating.pdf
/home/ada/docs/2026/invoice 0417.pdf
/home/ada/docs/2026/invoice-1103.pdf
$ locate -c invoice
2
```

`-r` takes a regular expression, `-c` only counts, and `-l 5` stops after five results.

The price is that the list is old:

```console
$ mv docs/2026/taxes.ods docs/2026/taxes-final.ods
$ locate taxes
/home/ada/docs/2026/taxes.ods
$ locate -e taxes
```

The new name is not found and the old one still is. `-e` checks whether the files still exist, but it cannot know about new ones. Some places are never in the list, and this is a frequent reason for a search without a result:

```console
$ grep PRUNEPATHS /etc/updatedb.conf
PRUNEPATHS="/tmp /var/spool /media /var/lib/os-prober /var/lib/ceph /home/.ecryptfs /var/lib/schroot"
```

Files in `/tmp` and on USB sticks, which appear below `/media`, are left out. Another line, `PRUNEFS`, excludes network disks. `locate` also does not show you files in directories that you may not read.

### Which program is it?

When you type `ls`, the shell looks for a program with this name in the directories that are listed in the variable `PATH`. If a program behaves strangely after an update, or you have two versions of Python, you want to know which one is used:

```console
$ type -a ls
ls is /usr/bin/ls
ls is /bin/ls
$ type -a echo
echo is a shell builtin
echo is /usr/bin/echo
echo is /bin/echo
$ type cd
cd is a shell builtin
```

`type` is part of the shell, so it knows everything that the shell knows: aliases, functions, commands that are built in, and files in `PATH`. The first line is the one that is used. `-a` shows the others too. (`/bin` is the same directory as `/usr/bin` on current systems, hence the two lines.) In scripts, `command -v ls` does the same and works in every shell.

Many people use `which`. It is a separate program, sees only files in `PATH`, and says nothing about `cd`. (Fedora and RHEL set it up so that it knows your aliases and functions too.)

```console
$ which ls
/usr/bin/ls
$ which cd
$ which useradd
$ whereis useradd
useradd: /usr/sbin/useradd /usr/share/man/man8/useradd.8.gz
```

The last example is typical for Debian. `useradd` exists, but in `/usr/sbin`, a directory for administrators, which is not in the `PATH` of an ordinary user. `whereis` looks in a fixed list of directories and finds the program and its manual page. [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md) has more about `PATH`.

### Exercises

**1.** Which text files in your home directory contain the word "linux"? Do it once with `find` and once without.

<details>
<summary>Answer</summary>

`find ~ -type f -name '*.txt' -exec grep -il linux {} +`. Here `find` chooses the files and `grep -l` prints the names of those that contain the word. `grep` can also walk through directories itself: `grep -ril --include='*.txt' linux ~`. `find` is worth it when you have more conditions, such as size or age.

</details>

**2.** A file was changed 30 hours ago. Which of `-mtime -1`, `-mtime 1` and `-mtime +1` finds it? Check your answer with `touch -d '30 hours ago' test`.

<details>
<summary>Answer</summary>

Only `-mtime 1`. 30 hours are one day and a quarter, and rounded down this is 1. It is not less than 1 and not more than 1. If you want everything older than 24 hours, `-mmin +1440` says so without surprises.

</details>

**3.** You want to delete temporary files and run `find . -name '*.tmp' -o -name '*.bak' -delete`. What is deleted?

<details>
<summary>Answer</summary>

Only the `.bak` files. "And" binds more strongly than "or", so `-delete` belongs to the second name. For a `.tmp` file the first test is already true, and `find` has nothing left to do. With brackets it works: `find . \( -name '*.tmp' -o -name '*.bak' \) -delete`.

</details>

**4.** A nightly job cleans up with `find /srv/upload -mtime +30 -delete`. What else, besides old files, can it delete? How would you write it?

<details>
<summary>Answer</summary>

Empty directories. The time of a directory is the last time a name in it was added or removed, so a directory that has been empty for a month matches, perhaps even `/srv/upload` itself. Then the next upload fails. (A directory that still has something in it is safe, `find` only reports "Directory not empty".) Add `-type f`, and `-mindepth 1` if you do want old empty directories to go, but not the top one.

</details>

**5.** You see a file with `ls`, but `locate` does not find it. Name three possible reasons.

<details>
<summary>Answer</summary>

It was created or renamed after the last run of `updatedb`. Or it is in a place that `updatedb.conf` excludes, such as `/tmp` or a network disk. Or you wrote it with small letters and the name has a capital one, which needs `-i`. `find` has only the last of these problems.

</details>
