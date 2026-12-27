## Files and Directories

You are back from a trip and copy the card of your camera to your computer. Now the pictures have to be sorted into a directory for each city, two bad ones have to go, and the whole thing needs a copy on another disk. In a window full of icons this is an evening of dragging. In the shell it is about ten lines, if you know how files are named and what the shell does with the names before a program sees them.

Those two things are the centre of this note. The commands themselves (`ls`, `cp`, `mv`, `rm`) are easy. Most accidents happen with names and patterns, and we will have a few on purpose.

### One tree, two ways to name a file

There are no drive letters in Linux. Everything hangs in a single tree that starts at the *root directory*, written `/`. A second disk or a USB stick appears as a directory somewhere in this tree (see [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md)). Your own files are in your *home directory*, for the user ada `/home/ada`.

The shell is always *in* one directory, the current one. `pwd` prints it, `cd` changes it, and `ls` shows what is there:

```console
$ pwd
/home/ada
$ ls
card
trips
$ tree trips
trips
└── 2026
    ├── lisbon
    │   └── notes.txt
    └── route.csv

3 directories, 2 files
$ cd trips/2026/lisbon
$ pwd
/home/ada/trips/2026/lisbon
```

From here, the file `route.csv` can be named in two ways:

![The directory tree with two ways to route.csv: from the root down, or from the current directory one step up](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/files_paths.svg)

```console
$ head -n 2 /home/ada/trips/2026/route.csv
day,place,km
1,stop1,14
$ head -n 2 ../route.csv
day,place,km
1,stop1,14
$ cd -
/home/ada
```

A path that starts with `/` is *absolute*. It means the same wherever you are. Any other path is *relative* and starts from the current directory. `..` is the directory above, `.` is the current directory itself, and `~` at the beginning stands for your home directory. (The shell replaces `~` by the absolute path.) `cd` without anything takes you home, and `cd -` takes you back to where you were before.

At the keyboard, relative paths are shorter. In a script, a cron job or a configuration file write absolute ones, because there you do not know what the current directory will be.

### What is in a directory

```console
$ ls -l card
total 28576
-rw-rw-r-- 1 ada ada 1873535 Dec 18 11:21 IMG_0101.jpg
-rw-rw-r-- 1 ada ada 2047048 Dec 18 12:22 IMG_0102.jpg
-rw-rw-r-- 1 ada ada 2220561 Dec 19 13:23 IMG_0103.jpg
-rw-rw-r-- 1 ada ada 2394074 Dec 19 14:24 IMG_0104.jpg
-rw-rw-r-- 1 ada ada 2567587 Dec 19 15:25 IMG_0105.jpg
-rw-rw-r-- 1 ada ada 2741100 Dec 20 16:26 IMG_0106.jpg
-rw-rw-r-- 1 ada ada 2914613 Dec 20 17:27 IMG_0107.jpg
-rw-rw-r-- 1 ada ada 3088126 Dec 20 18:28 IMG_0108.jpg
-rw-rw-r-- 1 ada ada 9400000 Dec 21 20:05 MOV_0109.mp4
```

From left to right: the type and the permissions, the number of names, the owner, the group, the size in bytes, the time of the last change of the content, and the name. The first letter is the type, `-` for a file, `d` for a directory and `l` for a symbolic link. [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md) explains the nine letters after it, and [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md) explains why a file can have more than one name.

Something is missing in this list:

```console
$ ls -A card
.nomedia
IMG_0101.jpg
IMG_0102.jpg
IMG_0103.jpg
IMG_0104.jpg
IMG_0105.jpg
IMG_0106.jpg
IMG_0107.jpg
IMG_0108.jpg
MOV_0109.mp4
```

A name that starts with a dot is *hidden*. This is only an agreement. `ls` does not show such names unless you ask with `-a` or `-A` (`-a` also lists `.` and `..`), and there is no protection in it. Programs keep their settings in hidden files so that your home directory stays readable.

A few more letters are worth knowing. `-h` prints sizes as `1.8M`, `-t` sorts by time and `-S` by size, and `-r` reverses the order. `ls -ltr` puts the newest file at the bottom, next to your prompt.

The ending of a name, such as `.jpg`, is only an agreement as well. To find out what a file really is, look at its content with `file`:

```console
$ file card/IMG_0101.jpg trips/2026/route.csv
card/IMG_0101.jpg:    JPEG image data, JFIF standard 1.01, resolution (DPI), density 72x72, segment length 16
trips/2026/route.csv: CSV ASCII text
```

### Making, copying, moving

`mkdir` makes a directory. With `-p` it also makes the ones above it, and does not complain if they exist already:

```console
$ mkdir trips/2027/spring
mkdir: cannot create directory ‘trips/2027/spring’: No such file or directory
$ mkdir -p trips/2027/spring
```

`touch` creates an empty file, or, if the file exists, sets its time to now. `cp` copies and `mv` moves. In both, the last word is the target. If the target is a directory, the files go into it. Otherwise it is the new name:

```console
$ cp card/IMG_0101.jpg trips/2026/lisbon
$ mv trips/2026/lisbon/IMG_0101.jpg trips/2026/lisbon/tram.jpg
$ ls -l trips/2026/lisbon
total 1836
-rw-rw-r-- 1 ada ada      27 Dec 19 22:10 notes.txt
-rw-rw-r-- 1 ada ada 1873535 Dec 28 09:00 tram.jpg
```

So renaming is the same as moving. Look at the time of `tram.jpg`. A copy is a new file and gets the time of the copying, although the picture was taken on 18 December. `cp -p` keeps the time and the permissions.

For a directory with its content, `cp` wants the option `-r` (recursive), or better `-a` (archive), which also keeps times, permissions and symbolic links:

```console
$ cp trips/2026/lisbon lisbon-copy
cp: -r not specified; omitting directory 'trips/2026/lisbon'
$ cp -a trips/2026/lisbon lisbon-copy
$ ls lisbon-copy
notes.txt
tram.jpg
```

Now run the same command again:

```console
$ cp -a trips/2026/lisbon lisbon-copy
$ ls lisbon-copy
lisbon
notes.txt
tram.jpg
```

This time `lisbon-copy` existed, so the directory was copied *into* it. It is the same rule as before, but it surprises almost everybody once, usually in a backup script.

There is a worse surprise. `cp` and `mv` overwrite an existing target without a word:

```console
$ echo "buy batteries" > todo.txt
$ echo "call Ben" > today.txt
$ mv today.txt todo.txt
$ cat todo.txt
call Ben
```

The batteries are gone. The option `-i` asks before it overwrites, and `-n` never overwrites. `cp -u` copies only if the source is newer than the target. Many people put `alias cp='cp -i'` and `alias mv='mv -i'` into their `~/.bashrc`, and RHEL does it for root.

### Deleting

```console
$ rm todo.txt
$ rm lisbon-copy
rm: cannot remove 'lisbon-copy': Is a directory
$ rmdir lisbon-copy
rmdir: failed to remove 'lisbon-copy': Directory not empty
$ rm -r lisbon-copy
```

`rm` deletes files, `rmdir` deletes empty directories, and `rm -r` deletes a directory with everything in it. There is no trash. What `rm` has removed can come back only from a backup.

`-i` asks for every file. `-I` asks only once, before it deletes more than three files or a whole directory. `-f` does the opposite: it asks nothing and does not mention files that do not exist. You need it less often than you see it. If `rm -r` asks you something, there is usually a reason.

Most disasters with `rm` come from a line that says something else than it was meant to say. Compare `rm -r trips/old*` and `rm -r trips/old *`. The space makes the second line delete `trips/old` and everything in the current directory. In a script, `rm -r "$DIR"/*` with an empty variable starts at the root of the system. `rm` refuses the plain `rm -r /`, but not this. The best protection is a habit: run the line with `ls` first, look at the list, and then replace `ls` by `rm`.

### One pattern for many files

Such a check works because of a fact that is easy to overlook. `rm` does not know what `*` means. The shell replaces the pattern by the matching names, and the program receives only the names:

![Four command lines and the words that the program receives after the shell has replaced patterns and lists](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/files_words.svg)

You can see it with `echo`, which prints the words that it was given:

```console
$ echo card/IMG_010[1-3].jpg
card/IMG_0101.jpg card/IMG_0102.jpg card/IMG_0103.jpg
$ echo card/*.png
card/*.png
$ ls card/*.png
ls: cannot access 'card/*.png': No such file or directory
```

These patterns are called *globs*. `*` stands for any number of characters, also none, `?` for exactly one, `[12]` for one of the characters in the brackets, and `[!12]` for one that is not. None of them matches a `/` or the dot at the start of a hidden name. If nothing matches, the shell hands over the pattern as it is, and then `ls` complains that there is no file called `*.png`.

A list in braces looks similar but is something else. The shell writes out the words, whether such files exist or not. This is what you want when you create things:

```console
$ echo {A,B{1..3},C}
A B1 B2 B3 C
$ mkdir -p trips/2026/{porto,faro}
$ mv card/IMG_010[1-3].jpg trips/2026/lisbon
$ mv card/IMG_010[45].jpg trips/2026/porto
$ mv card/IMG_*.jpg trips/2026/faro
$ tree trips/2026
trips/2026
├── faro
│   ├── IMG_0106.jpg
│   ├── IMG_0107.jpg
│   └── IMG_0108.jpg
├── lisbon
│   ├── IMG_0101.jpg
│   ├── IMG_0102.jpg
│   ├── IMG_0103.jpg
│   ├── notes.txt
│   └── tram.jpg
├── porto
│   ├── IMG_0104.jpg
│   └── IMG_0105.jpg
└── route.csv

4 directories, 11 files
```

With `{01..12}` you get numbers with leading zeros. Two lists multiply, so `touch file{1..4}{a..f}` makes 24 files. And with an empty item in the list, `cp config.yml{,.bak}` becomes `cp config.yml config.yml.bak`, which is the quickest way to save a file before you edit it.

Do not mix up globs with *regular expressions*, which `grep` and `sed` use to search in text. The same signs mean different things there:

| Sign | In a glob | In a regular expression |
| --- | --- | --- |
| `*` | any characters | the item before it, any number of times |
| `?` | exactly one character | the item before it is optional |
| `.` | a dot | any one character |

So all names that end in `.jpg` are `*.jpg` for the shell and `.*\.jpg$` for `grep`. See [Grep](https://github.com/djeada/Linux-Notes/blob/main/notes/grep.md).

### Looking into a file

`cat` prints a whole file. That is right for ten lines and wrong for ten thousand. For longer files there is `less`, which shows one page at a time and does not have to read the file to its end first. You move with `Space` and `b`, search forward with `/word` and backward with `?word`, and leave with `q`. On small systems you may find only its ancestor `more`, which mostly goes forward: Enter for a line, Space for a page.

Often the beginning or the end is enough. `head` and `tail` print ten lines, or as many as you say with `-n`. With several files they add a title to each:

```console
$ head -n 2 trips/2026/route.csv trips/2026/lisbon/notes.txt
==> trips/2026/route.csv <==
day,place,km
1,stop1,14

==> trips/2026/lisbon/notes.txt <==
Pasteis de Belem, go early
$ tail -n 2 trips/2026/route.csv
59,stop59,21
60,stop60,12
```

With a plus sign, `tail` counts from the beginning and starts *at* this line. `tail -n +2` leaves out the header of a table, and together with `head` you can cut a piece out of the middle:

```console
$ tail -n +50 trips/2026/route.csv | head -n 3
49,stop49,19
50,stop50,10
51,stop51,1
$ wc -l trips/2026/route.csv
61 trips/2026/route.csv
```

`tail -f` stays and prints new lines as they are written, which is how people watch a log (see [Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md)). Do not print pictures or programs with `cat`. Some of their bytes are commands for the terminal, and it may show only strange signs afterwards. `reset` repairs it.

### Keeping a copy up to date

For the second copy of the pictures `cp -a` would do, once. But next week there are twenty new pictures, and `cp` would copy all the old ones again. `rsync` compares the two sides first:

```console
$ rsync -av trips/ backup/
sending incremental file list
created directory backup
./
2026/
2026/route.csv
2026/faro/
2026/faro/IMG_0106.jpg
...

sent 21,727,171 bytes  received 297 bytes  43,454,936.00 bytes/sec
total size is 21,720,956  speedup is 1.00
$ rsync -av trips/ backup/
sending incremental file list

sent 445 bytes  received 18 bytes  926.00 bytes/sec
total size is 21,720,956  speedup is 46,913.51
```

The second run found nothing to do and sent only a list of the files. `-a` is the archive mode, as in `cp`. `-v` prints the names. A file counts as unchanged if its size and time are the same on both sides. This is quick and nearly always right. With `-c`, `rsync` reads and compares the content instead, which takes as long as reading everything.

![Data copied by cp and rsync for a first copy, no change, a new photo and a small change in a large file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/files_rsync.svg)

We measured this with 600 MB of files. For the green bars the machine connected to itself over SSH, as if it were a second computer. The last group shows the trick for which `rsync` was invented. We changed 13 bytes in a file of 200 MB. When the other side is a different computer, `rsync` compares checksums of the pieces and sends only the pieces that differ, 174 kB together with the checksums. Within one computer it copies the whole file, because reading both versions to find the pieces would usually take longer than writing the new one.

Another computer is given as `user@host:path`, and the connection goes over [SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md). (This line is only an example, because it needs a second computer.)

```bash
rsync -avz --partial trips/ ada@backup.example.com:trips/
```

`-z` compresses the data on the way, which is good for text and useless for JPEG pictures, because they are compressed already. `--partial` keeps a half finished file when the connection breaks, so that the next run can go on from there. `-P` does this and also shows the progress.

Note the slash at the end of `trips/`. It means "the content of trips". Without it, `rsync` copies the directory itself, and you get `backup/trips`. The slash makes a difference only at the source.

By default `rsync` only adds and updates. If you delete a picture, its copy stays. With `--delete` the target becomes an exact mirror, and everything that is not in the source disappears. Used with the wrong directory, this deletes a lot, so look first with `-n` (`--dry-run`), which only prints what would happen:

```console
$ rm trips/2026/lisbon/IMG_0102.jpg
$ rsync -avn --delete trips/ backup/
sending incremental file list
deleting 2026/lisbon/IMG_0102.jpg
...
$ rsync -a --delete trips/ backup/
$ ls backup/2026/lisbon
IMG_0101.jpg
IMG_0103.jpg
notes.txt
tram.jpg
```

`--exclude='*.mp4'` leaves files out. The quotes keep the pattern away from the shell, because this time `rsync` should see it.

A mirror is not yet a backup. If you destroy a file today and `rsync` runs tonight, the copy is destroyed too. A backup keeps older versions. `rsync --link-dest` can do that with hard links, and programs like restic or BorgBackup are made for it.

### Exercises

**1.** You are in `/home/ada/trips/2026/lisbon` and want to copy `MOV_0109.mp4` from `/home/ada/card` to where you are. Write the command once with relative and once with absolute paths.

<details>
<summary>Answer</summary>

`cp ../../../card/MOV_0109.mp4 .` and `cp /home/ada/card/MOV_0109.mp4 /home/ada/trips/2026/lisbon`. In the first line, three steps up lead to `/home/ada`, and the dot at the end is the current directory. In practice you would mix them: `cp ~/card/MOV_0109.mp4 .`

</details>

**2.** Run `rm -r card/*` in a copy of the example, then `rmdir card`. It fails with "Directory not empty", although `ls card` shows nothing. What is in there, and how do you delete it all?

<details>
<summary>Answer</summary>

The hidden file `.nomedia`. The pattern `*` does not match names that start with a dot, and `ls` does not show them. `ls -A card` does. `rm -r card` would have deleted the directory with everything in it, without any pattern.

</details>

**3.** There are exactly two files in a directory, `a.txt` and `b.txt`. You want to move both and forget the target: `mv *.txt`. What happens?

<details>
<summary>Answer</summary>

The shell turns the line into `mv a.txt b.txt`. That is a perfectly good command. It replaces the content of `b.txt` by that of `a.txt`, and one of your files is lost without a message. With three files you would have been lucky, because `mv` then insists that the last one is a directory. `mv -i` would have asked. `mv -t target *.txt` names the target first, and then you cannot forget it.

</details>

**4.** Somebody has created a file with the name `-rf`. Why is `rm *` dangerous in this directory? How do you delete the file?

<details>
<summary>Answer</summary>

After the replacement `rm` receives `-rf` as one of its words and takes it for options. Now it also deletes directories and asks nothing. `rm -- -rf` works, because `--` says that no more options follow. So does `rm ./-rf`, because this word does not start with a dash. For the same reason `rm ./*` is safer than `rm *`.

</details>

**5.** Which files does `ls -d ?????` list, and what is the `-d` for?

<details>
<summary>Answer</summary>

Those whose names have exactly five characters, for example `a.txt` or the directory `trips`. The dot counts as a character like any other, as long as it is not the first. Without `-d`, `ls` would show the content of `trips` instead of its name, because it received the name of a directory.

</details>
