## Inodes and Links

A server reports a full disk. You find a log file of 100 MB, delete it, and the disk is as full as before. On another server, `touch` complains about "No space left on device", and `df` shows that the disk is almost empty.

Both puzzles have the same root. What we call a file is really two things: a name, and the thing that has the name. The thing itself is called an *inode* (index node). It holds the owner, the permissions, the size, the times, and the information where the content is on the disk. It does not hold its name. Names are kept in directories, and a directory is little more than a list of names, each with the number of an inode.

![Three names in a directory lead to two inodes, and one of the inodes leads to the content](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inodes_names.svg)

This picture explains the rest of the note: why one file can have two names, why a deleted file can still fill the disk, and what a symbolic link does differently. We will build it step by step on a small ext4 disk of 256 MB.

### A name and a number

```console
$ echo "buy milk" > list.txt
$ ls -li
total 1
11 -rw-rw-r-- 1 ada ada 9 Dec 28 09:00 list.txt
$ stat list.txt
  File: list.txt
  Size: 9               Blocks: 2          IO Block: 1024   regular file
Device: 254,16  Inode: 11          Links: 1
Access: (0664/-rw-rw-r--)  Uid: ( 1000/     ada)   Gid: ( 1000/     ada)
Access: 2026-12-28 09:00:07.948000000 +0000
Modify: 2026-12-28 09:00:07.948000000 +0000
Change: 2026-12-28 09:00:07.948000000 +0000
 Birth: 2026-12-28 09:00:07.948000000 +0000
```

`ls -i` shows the number of the inode, here 11, and `stat` shows most of what is in it. Numbers are unique only within one filesystem. Another disk in the same computer has its own number 11.

Now rename the file:

```console
$ mv list.txt shopping.txt
$ ls -i
11 shopping.txt
```

The number is the same. Only the directory was changed, and no content was copied. That is why renaming a film of 10 GB takes no time. It is different if you move the film to another filesystem. There `mv` has to copy it into a new inode and delete the old one.

There are four times in an inode, and one of them is often misunderstood. *Access* is the last reading, *Modify* the last change of the content, and *Birth* the creation. *Change* is not the creation time, although its short name `ctime` invites that guess. It is the last change of the inode, for example of the permissions:

```console
$ sleep 2
$ chmod 600 shopping.txt
$ stat -c 'Modify: %y%nChange: %z' shopping.txt | cut -c1-27
Modify: 2026-12-28 09:00:08
```

You can set the first two with `touch`, but not the change time. So if somebody has made a file look old, `ctime` gives it away. The access time is not exact either. To save writes, Linux by default updates it only if it is older than the last modification or older than a day (the mount option `relatime`).

### Hard links: a second name

`ln` adds a name for an existing inode:

```console
$ ln shopping.txt today.txt
$ ls -li
total 2
11 -rw------- 2 ada ada 9 Dec 28 09:00 shopping.txt
11 -rw------- 2 ada ada 9 Dec 28 09:00 today.txt
$ echo "buy bread" >> today.txt
$ cat shopping.txt
buy milk
buy bread
```

Both lines show inode 11, and the number after the permissions has gone from 1 to 2. It counts the names. We wrote to one name and read the result under the other, because there is only one file. This is called a *hard link*, but neither name is the original and neither is the link. They are equals. Remove the older one and nothing is lost:

```console
$ rm shopping.txt
$ ls -li
total 1
11 -rw------- 1 ada ada 19 Dec 28 09:00 today.txt
```

This is also why the system call for deleting is named *unlink*. `rm` removes a name.

There is a trap. Many programs do not write into the old file when they save. They write a new file and give it the old name, so that a crash in the middle cannot leave half a file. `sed -i` does this, and so do several editors:

```console
$ ln today.txt keep.txt
$ sed -i 's/milk/oat milk/' today.txt
$ ls -li
total 2
11 -rw------- 1 ada ada 19 Dec 28 09:00 keep.txt
13 -rw------- 1 ada ada 23 Dec 28 09:00 today.txt
$ cat keep.txt
buy milk
buy bread
```

`today.txt` is now a different inode, and `keep.txt` still has the old list. The two names have come apart without a warning. So hard links are not a way to keep two configuration files equal. They are good for files that are never changed in place. Backup programs such as `rsync --link-dest` use them: every daily backup looks complete, but a file that has not changed is the same inode in all of them and needs its space once.

Two things are not possible. An inode number means nothing on another disk, so a hard link cannot leave its filesystem. And directories cannot be linked:

```console
$ ln today.txt ~/today.txt
ln: failed to create hard link '/home/ada/today.txt' => 'today.txt': Invalid cross-device link
$ mkdir plans
$ ln plans plans2
ln: plans: hard link not allowed for directory
```

If a directory could be put inside itself, programs that walk through the tree would run in circles, and counting names would no longer tell when a directory may be freed. The only extra names of a directory are the ones the system makes: `.` in itself and `..` in each of its subdirectories. On ext4 you can count them:

```console
$ mkdir plans/{a,b,c}
$ stat -c '%h names: %n' plans
5 names: plans
```

Its name in the parent, its own `.`, and three times `..` make five. (Btrfs does not count this way and always shows 1.)

### When is a file really gone?

An inode and its content are freed when two things are true: no name leads to it, and no program has it open. This solves the first puzzle. We create a log file, and our shell opens it, as a running service would:

```console
$ dd if=/dev/zero of=big.log bs=1M count=100 status=none
$ exec 3< big.log
$ rm big.log
$ ls big.log
ls: cannot access 'big.log': No such file or directory
$ df -h .
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb        246M  101M  129M  44% /srv/small
```

The name is gone and the 100 MB are still in use. `lsof +L1` lists open files with fewer than one name:

```console
$ lsof -a +L1 /srv/small
COMMAND PID USER FD   TYPE DEVICE  SIZE/OFF NLINK NODE NAME
bash    697  ada 3r   REG 254,16 104857600     0   14 /srv/small/big.log (deleted)
$ exec 3<&-
$ df -h .
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb        246M   72K  229M   1% /srv/small
```

As soon as the program closed the file, the space was free. Here is the life of such a file, measured on a disk of 1 GB:

![The used space stays at 100 MB while there is a name or an open file, and drops to zero when both are gone](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inodes_freed.svg)

On a real server, restart the service that `lsof` shows, or tell it to open its log again. If you cannot do that, empty the file instead of deleting it. `truncate -s 0 big.log` frees the space at once, because the inode stays and only its content goes. Tools that rotate logs have to deal with exactly this, see [Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md).

The same rule has a pleasant side. You can upgrade a program while it runs. The package manager puts a new inode under the old name, and the running program keeps the old one until it ends.

### Running out of inodes

An ext4 filesystem gets a fixed number of inodes when it is created. Ours has 2048. Let us use them up with empty files:

```console
$ mkdir many
$ touch many/{1..2032}
touch: cannot touch 'many/2031': No space left on device
touch: cannot touch 'many/2032': No space left on device
$ df -h .
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb        246M  108K  229M   1% /srv/small
$ df -i .
Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/vdb         2048  2048     0  100% /srv/small
```

This is the second puzzle. The disk has plenty of room and still cannot take another file. `df -i` counts inodes instead of bytes. To find out where they went, count the entries of each directory:

```console
$ find . -xdev -printf '%h\n' | sort | uniq -c | sort -rn | head -2
   2030 ./many
      5 .
$ rm -r many
```

The usual suspects are caches, mail queues and session files that nobody deletes.

By default ext4 makes one inode for every 16 kB of space (on disks below 512 MB, one for every 4 kB). If your files are smaller on average, inodes are the first to run out. We filled a disk of 1 GB with files of different sizes until it refused:

![Number of files that fit on a disk of 1 GB against the size of the files, with a kink at 16 kB](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/inodes_limits.svg)

For millions of small files you can ask for more, for example with `mkfs.ext4 -i 4096`. This cannot be changed later, except that a growing filesystem gets more inodes in proportion. Each inode takes 256 bytes by default, so with `-i 4096` the inodes alone need a sixteenth of the disk. XFS and Btrfs create inodes when they need them, and there the problem hardly ever appears.

### Symbolic links: a name for a name

A *symbolic link* (symlink) is a small file of its own, with its own inode. It contains a path. When you open it, the system reads the path and goes there instead.

```console
$ ln -s today.txt latest
$ ls -li latest today.txt
14 lrwxrwxrwx 1 ada ada  9 Dec 28 09:00 latest -> today.txt
13 -rw------- 1 ada ada 23 Dec 28 09:00 today.txt
$ cat latest
buy oat milk
buy bread
```

The size of `latest` is 9 bytes, the length of `today.txt`. Such a short path fits into the inode itself and needs no block on the disk. The permissions `rwxrwxrwx` mean nothing, because those of the target count.

Because it only contains text, a symlink can point to directories, to other disks, and to things that do not exist. This last freedom is the price. Rename the target, and the link does not notice:

```console
$ mv today.txt tuesday.txt
$ cat latest
cat: latest: No such file or directory
$ find . -xtype l
./latest
```

`find -xtype l` lists such *dangling* links. Reading through one fails, but look at what writing does:

```console
$ echo "call Ben" > latest
$ ls
keep.txt
latest
plans
today.txt
tuesday.txt
```

The system followed the path and created a new `today.txt`.

The most common mistake with symlinks concerns relative paths. A relative path starts from the directory *of the link*, not from where you are when you create it:

```console
$ ln -s today.txt plans/latest
$ cat plans/latest
cat: plans/latest: No such file or directory
$ ln -sf ../today.txt plans/latest
$ cat plans/latest
call Ben
```

`ln -sr` does the calculation for you. An absolute path avoids it too, but breaks when the whole tree is moved, or when you look at it from outside, for example at a mounted backup.

To see where a link leads, use `readlink`. Alone it prints the text of the link, and with `-f` it follows everything to the end:

```console
$ readlink plans/latest
../today.txt
$ readlink -f plans/latest
/srv/small/today.txt
```

### Changing a link

A typical use is a link that selects one of several versions. `/usr/bin/python3` is often one, and many web applications are deployed this way: every release has its own directory, and `current` points to the active one.

```console
$ mkdir v1 v2
$ ln -s v1 current
$ ln -sf v2 current
$ readlink current
v1
$ ls v1
v2
```

The link still points to `v1`, and there is a strange new link *in* `v1`. `ln` followed `current`, found a directory, and put the new link into it, as `cp` would. The option `-n` tells it to treat the link as a file:

```console
$ rm v1/v2
$ ln -sfn v2 current
$ readlink current
v2
```

Is there a moment without a link, in which a visitor of the web site would get an error? We can watch the system calls:

```console
$ strace -e trace=symlinkat,renameat,unlinkat ln -sfn v1 current
symlinkat("v1", AT_FDCWD, "current")    = -1 EEXIST (File exists)
symlinkat("v1", AT_FDCWD, "CuBCMNZQ")   = 0
renameat(AT_FDCWD, "CuBCMNZQ", AT_FDCWD, "current") = 0
+++ exited with 0 +++
```

GNU `ln` first tries the simple way, which fails because the name is taken. It then creates the new link under a random name and renames it. A rename replaces the old name in a single step, so there is no gap. Older versions and BusyBox delete the old link first. There you can do the same by hand: `ln -s v1 new`, then `mv -T new current`.

### Which one to use?

| | Hard link | Symbolic link |
| --- | --- | --- |
| is | another name for the same inode | a small file that contains a path |
| the other name is removed | the content stays | the link dangles |
| the target is replaced by a new file | keeps the old content | shows the new content |
| to a directory or another filesystem | no | yes |
| recognised by | equal numbers in `ls -i` | the `l` and the arrow in `ls -l` |

Take a symbolic link unless you have a reason not to. Everybody can see it and see where it leads. Take a hard link if the content must survive the removal of any one name, and if nothing edits it in place.

Copying needs some care with both. `cp` follows symlinks when it copies single files and copies the content. `cp -a` keeps the links as they are, hard links included. `tar` keeps both kinds too, but `rsync -a` keeps hard links only if you add `-H`.

### Exercises

**1.** `du -sh a` and `du -sh b` both say 100 MB, but `du -sh a b` says 100 MB for `a` and nearly nothing for `b`. What do you conclude, and how do you check it?

<details>
<summary>Answer</summary>

The two directories contain hard links to the same files. `du` counts each inode once per run and attributes it to the first place where it meets it. `ls -li a b` shows equal inode numbers, and `find a -samefile b/film.mp4` finds the other names of a single file.

</details>

**2.** You want to delete a file whose name is so garbled that you cannot type it. How can the inode help?

<details>
<summary>Answer</summary>

`ls -i` shows its number, say 4711. Then `find . -maxdepth 1 -inum 4711 -delete` removes it without the name. Run it without `-delete` first and look at what it finds.

</details>

**3.** What happens with `ln -s b a; ln -s a b; cat a`?

<details>
<summary>Answer</summary>

`cat` reports "Too many levels of symbolic links". The kernel follows at most 40 links in one path and then gives up. So symlinks to directories may form circles without harm, which is the reason they are allowed and hard links to directories are not. A program that walks the tree must still be careful. `find` does not follow symlinks unless you ask it to with `-L`.

</details>

**4.** A service writes to `app.log`. You run `mv app.log app.log.1` and create an empty `app.log`. Which file does the service write to now?

<details>
<summary>Answer</summary>

`app.log.1`. The service has the inode open and does not look at names again. It goes on writing there until it closes the file and opens `app.log` anew. This is why log rotation ends with a signal to the service.

</details>

**5.** Ada may write to a directory, but a file in it belongs to root and has the permissions `-rw-------`. Can she delete the file? Can she read it?

<details>
<summary>Answer</summary>

She can delete it, because that only changes the directory. She cannot read it, because this depends on the inode. In a shared directory such as `/tmp` this would be a problem, so it has the sticky bit, which lets only the owner of a file remove its name. See [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md).

</details>
