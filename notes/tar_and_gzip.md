## Archives and Compression: tar and gzip

The bakery's web site is a directory with pages, a photo, a log, and a link. It has to go to another computer, exactly as it is, with its permissions, times and links. Copied file by file, that is slow and something always gets lost. It would be easier to send a single file.

This takes two different jobs. The first is to put many files into one, so that they can be taken out again unchanged. The result is called an *archive*, and the program for it is `tar`. The second is to make the result smaller, which is called *compression*, and `gzip` is one of several programs that do it. On Windows, `zip` does both at once. On Linux they are two steps, and this explains the double ending of `site.tar.gz` and much of what follows.

```console
$ find site | sort
site
site/access.log
site/cache
site/cache/0.tmp
site/cache/1.tmp
site/cache/2.tmp
site/pages
site/pages/bread.html
site/pages/index.html
site/photo.jpg
site/publish.sh
site/start.html
$ du -sh site
1.3M    site
```

### Pack, look, unpack

```console
$ tar -cf site.tar site
$ tar -tvf site.tar
drwxr-xr-x ada/ada           0 2026-12-24 18:00 site/
-rw-r--r-- ada/ada      938936 2026-12-24 18:00 site/access.log
drwxr-xr-x ada/ada           0 2026-12-24 18:00 site/cache/
-rw-r--r-- ada/ada       20000 2026-12-24 18:00 site/cache/0.tmp
-rw-r--r-- ada/ada       20000 2026-12-24 18:00 site/cache/1.tmp
-rw-r--r-- ada/ada       20000 2026-12-24 18:00 site/cache/2.tmp
drwxr-xr-x ada/ada           0 2026-12-24 18:00 site/pages/
-rw-r--r-- ada/ada          61 2026-12-24 18:00 site/pages/bread.html
-rw-r--r-- ada/ada          51 2026-12-24 18:00 site/pages/index.html
-rw-r--r-- ada/ada      300000 2026-12-24 18:00 site/photo.jpg
-rwxr-xr-x ada/ada          42 2026-12-24 18:00 site/publish.sh
lrwxrwxrwx ada/ada           0 2026-12-24 18:00 site/start.html -> pages/index.html
$ mkdir copy
$ tar -xf site.tar -C copy
$ diff -r site copy/site && echo "no difference"
no difference
```

Each command has exactly one letter for the action: `-c` creates an archive, `-t` lists its contents (*table*), `-x` extracts. `-f` is followed by the name of the archive, and `-C` changes to a directory first, here the one in which the files should appear. `-v` (*verbose*) shows more: in a list the permissions, owner, size and time, as `ls -l` does, and while packing or unpacking the name of each file. (Normally `tar` takes the files in the order in which the directory has them. For these examples we told it to sort them.)

`-f` takes the next word as the name, whatever it is. When letters are combined, it must therefore be the last one. Let us do it wrong:

```console
$ tar -cfz site.tar.gz site
tar: site.tar.gz: Cannot stat: No such file or directory
tar: Exiting with failure status due to previous errors
$ ls -l z
-rw-rw-r-- 1 ada ada 1310720 Dec 28 09:00 z
$ rm z
```

Now `z` was the name. `tar` made an uncompressed archive called `z` and looked in vain for a file `site.tar.gz` to put into it.

### What is in the archive

The name means *tape archive*. In the 1970s it was made for magnetic tapes, which are written from start to end, and it still looks that way. For each file there is a header of 512 bytes, then the content, filled up to a multiple of 512:

![An archive with two directories, two files and a link: one header block for each, and after it the content of the file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/tar_layout.svg)

The header is readable text. This is the one of the first page:

```console
$ tar -cf page.tar site/pages/index.html
$ head -c 512 page.tar | tr -s '\0' '\n'
site/pages/index.html
0000644
0001750
0001750
00000000063
15313256640
013156
 0
ustar
ada
ada
```

After the name come the mode, the user and group ID, the size, the time and a checksum, all as octal numbers. (63 in octal is 51, the size in bytes.) A link has only a header, because its target fits into it.

There is no list of contents anywhere. To show one, `tar` has to go through the whole archive, and to take out one file it reads until it has found it. In exchange, archives can be written into a pipe and read from one, and it is easy to add something at the end (`tar -rf`), as long as the archive is not compressed.

### Smaller

`tar` does not compress, rather the opposite, as the blocks show. For this there is `gzip`, which works on a single file and replaces it:

```console
$ cp site/access.log site/photo.jpg .
$ gzip access.log photo.jpg
$ gzip -l access.log.gz photo.jpg.gz
         compressed        uncompressed  ratio uncompressed_name
              72626              938936  92.3% access.log
             300078              300000  -0.0% photo.jpg
             372704             1238936  69.9% (totals)
$ gunzip photo.jpg.gz
$ zcat access.log.gz | head -1
198.51.100.16 - - [24/Dec/2026:06:00:03 +0000] "GET /photo.jpg HTTP/1.1" 200
```

`gzip` puts the ending `.gz` on the name, and `gunzip` (or `gzip -d`) takes it off and restores the file. With `-k` the original is kept. `gzip -l` shows the sizes. `zcat`, `zless` and `zgrep` read a compressed file without unpacking it on the disk.

The log has shrunk to 8 percent of its size, and the photo has even grown by 78 bytes. Compression uses two kinds of waste. The first is repetition. If a piece of text has occurred before, `gzip` writes something like "go back 78 bytes and copy 40" instead. The second is uneven use of characters: frequent ones get short codes, rare ones long codes. A log has plenty of both. A JPEG photo, a video, an encrypted file or another `.gz` has none left, so compressing it only costs time.

How far back may the repetition be? `gzip` remembers the last 32 kB, which was much when it appeared in 1992. We made files that contain the same 20 kB of random data twice, with more and more zeros in between:

![Up to a distance of 32 kB gzip needs 20 kB, beyond it 40 kB; xz needs 20 kB at all distances](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/tar_window.svg)

As soon as the first copy is too far away, `gzip` does not recognise the second one. `xz` looks back 8 MB with its normal settings. This is the main reason why it compresses large archives better, for example when many files begin with the same licence text.

Now both steps together. With `-z`, `tar` sends the archive through `gzip`:

```console
$ tar -czf site.tar.gz site
$ ls -l site.tar site.tar.gz
-rw-rw-r-- 1 ada ada 1310720 Dec 28 09:00 site.tar
-rw-rw-r-- 1 ada ada  434130 Dec 28 09:00 site.tar.gz
$ tar -tf site.tar.gz | head -3
site/
site/access.log
site/cache/
```

When reading, `tar` recognises the compression by itself, so `tar -xf` is enough for any archive. Only when the archive comes out of a pipe do you have to say it, for example `tar -xzf -`.

### Which compressor?

`gzip` is understood everywhere, but it is no longer the best. `tar` can also use bzip2 (`-j`, ending `.tar.bz2`), xz (`-J`, `.tar.xz`) and Zstandard (`--zstd`, `.tar.zst`). With `-a` it chooses by the ending, as in `tar -caf site.tar.zst site`. We packed 50 MB of source text and programs with several levels of each, on one processor:

![Size against time for packing and unpacking: zstd is faster than gzip at the same size, xz gives the smallest files, bzip2 is slow to unpack](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/tar_compressors.svg)

Further left is faster and further down is smaller. The picture gives simple advice. For daily work take zstd. With its default level 3 it needed 0.2 seconds where `gzip` needed 1.3, the result was a little smaller, and it unpacks five times faster. Take xz if a file is packed once and downloaded a thousand times. It took 13 seconds, but the result has 22 percent of the original size instead of 32, and nobody but you has to wait for it. Take gzip if you do not know what the other side has installed. There is hardly a reason left for bzip2, since `zstd -9` reaches the same size in less time.

The digit after the minus sign is the level, from fast to thorough. Note how little `gzip -9` gains over the default, which is 6. For large files, several processors help more: `tar -I 'zstd -T0' -cf site.tar.zst site` uses all of them (`-I` names any program to compress with).

### Only a part

`--exclude` leaves out files that match a pattern. It has to come *before* the directory:

```console
$ tar --exclude='site/cache/*' -czf small.tar.gz site
$ tar -tzf small.tar.gz | grep cache
site/cache/
$ tar -czf small.tar.gz site --exclude='site/cache/*'
tar: The following options were used after non-option arguments.  These options are positional and affect only arguments that follow them.  Please, rearrange them properly.
tar: --exclude ‘site/cache/*’ has no effect
tar: Exiting with failure status due to previous errors
```

The second attempt has an error message, and the archive contains the cache. The quotes keep the shell from filling in the names itself.

To take out a single file, name it exactly as it appears in the list. `-O` prints it instead of writing a file:

```console
$ tar -xf site.tar.gz site/pages/bread.html -O
<h1>Bread</h1>
<p>Rye, wheat and spelt, fresh from 6 am.</p>
$ tar -xf site.tar.gz --strip-components=1 -C copy site/pages
$ ls copy
pages
site
```

`--strip-components=1` cuts off the first part of each path. This is useful for source packages in which everything is in a directory like `program-2.4.1/`.

### Unpacking what others have packed

Look first, with `tar -tf`. A polite archive has one directory at the top. An impolite one throws a hundred files into the directory where you happen to be. The best habit is a new, empty directory for each unknown archive.

`tar` overwrites existing files without asking:

```console
$ echo "my changes" > copy/site/pages/bread.html
$ tar -xkf site.tar -C copy site/pages/bread.html
tar: site/pages/bread.html: Cannot open: File exists
tar: Exiting with failure status due to previous errors
$ cat copy/site/pages/bread.html
my changes
$ tar -xf site.tar -C copy site/pages/bread.html
$ head -1 copy/site/pages/bread.html
<h1>Bread</h1>
```

`-k` (`--keep-old-files`) refuses to do so and reports an error, and `--skip-old-files` leaves existing files alone without an error.

Against malicious archives GNU tar has some protection. It removes the slash at the start of `/etc/passwd`, so that the file lands below the current directory, and it refuses names with `..` in them. Many other programs and libraries that unpack archives have had security holes at this point. Unpack foreign archives as an ordinary user, never as root.

### Owners and permissions

The archive contains the owner, the group and the permissions of each file. What you get back depends on who you are. Only root may give files to somebody else, so if you unpack an archive as an ordinary user, all files belong to you, whoever owned them before. The permissions are restored minus the *umask*, the ones that you do not want to give to new files:

```console
$ sudo tar -czf hosts.tar.gz -C /etc hosts shadow
$ tar -tvf hosts.tar.gz
-rw-r--r-- root/root       148 2026-12-28 09:00 hosts
-rw-r----- root/shadow     728 2026-12-27 13:24 shadow
$ tar -xf hosts.tar.gz -C copy
$ ls -l copy/hosts copy/shadow | cut -d' ' -f1,3,4
-rw-r--r-- ada ada
-rw-r----- ada ada
```

With `-p` the umask is ignored. If root unpacks, owners and permissions are restored exactly. That is right for a backup of a system, and wrong for something from the internet. For such backups add `--acls --xattrs` (and `--selinux` where it is used), both when packing and when unpacking, because `tar` does not store these by default. See [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md).

By the way, look at the last archive again. It contains the password hashes of the system, and any user of the computer who can read the archive can now read them. An archive gets the permissions of a new file, not those of its contents.

### Through a pipe

If the name after `-f` is `-`, the archive goes to standard output or comes from standard input. Together with `ssh` this copies a directory from another computer, and one to it, without a temporary file on either side. (In our test, `server` was a second user on the same machine.)

```console
$ ssh server 'tar -czf - -C /srv site' > server.tar.gz
$ tar -tzf server.tar.gz | sort
site/
site/hours.txt
site/index.html
$ tar -czf - site | ssh server 'mkdir backup && tar -xzf - -C backup'
$ ssh server ls backup/site
access.log
cache
pages
photo.jpg
publish.sh
start.html
```

For a directory that you copy again and again, `rsync` is the better tool, because it sends only what has changed (see [SSH and SCP](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md)).

Sometimes a file is too large for a mail or a USB stick. `split` cuts it into pieces, and `cat` puts them together:

```console
$ split -b 200K site.tar.gz part_
$ ls -s part_*
200 part_aa
200 part_ab
 24 part_ac
$ cat part_* | cmp - site.tar.gz && echo "the same"
the same
$ cat part_* | tar -tzf - | tail -1
site/start.html
```

The pieces are called `part_aa`, `part_ab` and so on, so the shell puts them into the right order. Send a checksum along (`sha256sum site.tar.gz`), so that the receiver can see whether something is missing.

### Backups

With `-g` and the name of a small file, `tar` remembers what it has seen, and the next time it packs only what is new. This is an *incremental* backup:

```console
$ tar -czf full.tar.gz -g state site
$ sleep 1
$ echo "<h1>Rolls</h1>" > site/pages/rolls.html
$ rm site/pages/bread.html
$ tar -czf monday.tar.gz -g state site
$ tar -tzf monday.tar.gz
site/
site/cache/
site/pages/
site/pages/rolls.html
```

The second archive contains all directories, but only one file. To restore, unpack the full one and then each increment, in order:

```console
$ mkdir back
$ tar -xzf full.tar.gz -g /dev/null -C back
$ tar -xzf monday.tar.gz -g /dev/null -C back
$ ls back/site/pages
index.html
rolls.html
```

The deleted page is gone too, since each directory in the archive has a list of what belongs in it. (The simpler option `--newer=2026-12-27` packs what has changed since a date, but it knows nothing about deleted files.) `tar` works with `-g /dev/null` here because it needs the option, but no memory.

A backup that nobody has tested is a hope. `tar -d` compares an archive with the files on the disk, and `gzip -t` checks whether the compressed file is intact. The second matters more than you may think. We change a single byte in the middle:

```console
$ cp site.tar.gz damaged.tar.gz
$ printf X | dd of=damaged.tar.gz bs=1 seek=50000 conv=notrunc status=none
$ gzip -t damaged.tar.gz
gzip: damaged.tar.gz: invalid compressed data--crc error
$ mkdir rest
$ tar -xf damaged.tar.gz -C rest
gzip: stdin: invalid compressed data--crc error
tar: Child returned status 1
tar: Error is not recoverable: exiting now
$ cmp -l site/access.log rest/site/access.log | wc -l
3275
```

One changed byte has become thousands of wrong bytes in the log, because later pieces were copied from the damaged one. And `tar` has not said which file is wrong. The only sign is the checksum error at the end, so do not overlook it. (In an uncompressed archive only that one byte would be wrong, but nobody would tell you, because `tar` has checksums for its headers only.) If the end of a compressed archive is missing, after a broken download for instance, everything from that point on is lost.

So for one directory, now and then, `tar` is a good backup. For a daily one of a whole computer, use a program that was made for it, such as `restic` or `borg`. They store equal pieces only once, encrypt, verify, and can show you any single day. `tar` itself does not encrypt at all, see [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md).

### Exercises

**1.** Pack `site` three times: as it is, with `-z`, and with `-J`. Compare the sizes with `du -sb site`. Why is the uncompressed archive larger than the sum of the files, and why do the compressed ones hardly differ?

<details>
<summary>Answer</summary>

```console
$ tar -cf a.tar site; tar -czf a.tar.gz site; tar -cJf a.tar.xz site
$ stat -c '%s %n' a.tar a.tar.gz a.tar.xz
1310720 a.tar
434115 a.tar.gz
413260 a.tar.xz
```

The archive has a header for each file, fills up the last block, and ends with zeros. Most of the compressed size is the photo and the cache, which no compressor can make smaller.

</details>

**2.** `gzip -r logs` and `tar -czf logs.tar.gz logs` both compress a directory. What is the difference, and when would you want the first?

<details>
<summary>Answer</summary>

`gzip -r` goes through the directory and replaces every file in it by its own `.gz`. There is no archive. This is what you want for old logs that should stay where they are and be searched with `zgrep`. For a thousand tiny files it brings little, because each one is compressed without knowledge of the others.

</details>

**3.** You see `tar czf - /data | ssh backup 'cat > data.tar.gz'` in a script. The disk of the backup server was full last night. Does the script notice?

<details>
<summary>Answer</summary>

Yes, `cat` fails on the server, `ssh` passes on its exit status, and it is the last command in the pipeline. The other way round it would not: if `tar` cannot read some files, only `set -o pipefail` shows it, see [Pipes and Redirection](https://github.com/djeada/Linux-Notes/blob/main/notes/pipe_and_redirect.md).

</details>

**4.** Write a loop that makes one archive for each subdirectory of `site`, named after it.

<details>
<summary>Answer</summary>

```console
$ for dir in site/*/; do name=$(basename "$dir"); tar -czf "$name.tar.gz" -C site "$name"; done
$ ls cache.tar.gz pages.tar.gz
cache.tar.gz
pages.tar.gz
$ tar -tzf pages.tar.gz
pages/
pages/index.html
pages/rolls.html
```

`site/*/` fits only directories. Thanks to `-C site`, the paths in the archive start at `pages/` and not at `site/`.

</details>

**5.** Two archives of the same unchanged directory, made on two computers, have different checksums. Name some reasons.

<details>
<summary>Answer</summary>

The archive contains more than the contents: times, names and IDs of the owners, and the order of the files, which is that of the directory on the disk. The version and level of the compressor matter too. For archives that anyone can reproduce, fix all of it:

```console
$ tar --sort=name --mtime='2026-01-01' --owner=0 --group=0 --numeric-owner -cf same.tar site
$ tar -tvf same.tar | head -2
drwxr-xr-x 0/0               0 2026-01-01 00:00 site/
-rw-r--r-- 0/0          938936 2026-01-01 00:00 site/access.log
```

</details>
