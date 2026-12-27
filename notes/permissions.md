## Permissions

Ben wants to add a recipe to a file that belongs to Ada, and gets "Permission denied". The first answer on the internet says `chmod 777`. It works, and from now on everybody on the computer can change the file, including every program that somebody manages to break into. The error is gone, and nobody has found out what was wrong.

The rules are simple enough to do better. Every file has an owner, a group, and nine bits. When a program wants to open the file, the kernel first decides *who you are* for this file: the owner, a member of the group, or somebody else. Then it looks at the three bits for this case, and only at these.

### Three times three letters

Ada, Ben and Cleo share a server. Ada and Ben are in the group `bakers`, Cleo is not. Ada has a recipe:

```console
$ echo "flour, water, salt" > bread.txt
$ sudo chgrp bakers bread.txt
$ chmod 640 bread.txt
$ ls -l bread.txt
-rw-r----- 1 ada bakers 19 Dec 28 09:00 bread.txt
```

After the first letter (`-` for a file, `d` for a directory) come three groups of three. They hold for the owner, the group and all others. `r` allows reading, `w` writing, `x` running the file as a program, and a dash means no.

![The decision for bread.txt: the owner gets rw-, a member of the group r--, anybody else nothing](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/permissions_classes.svg)

`sudo -u ben` runs a command as Ben, so we can try it:

```console
$ sudo -u ben cat bread.txt
flour, water, salt
$ sudo -u ben sh -c 'echo rye >> bread.txt'
sh: 1: cannot create bread.txt: Permission denied
$ sudo -u cleo cat bread.txt
cat: bread.txt: Permission denied
```

The questions are asked in this order, and the first "yes" decides. The bits are not added up. This has a strange consequence. We take everything from the owner and leave the group its `r`:

```console
$ chmod 040 bread.txt
$ cat bread.txt
cat: bread.txt: Permission denied
$ sudo -u ben cat bread.txt
flour, water, salt
```

Ada is a member of the group too, but she is the owner, so only the first three bits count for her. She can still help herself, because the owner may always change the permissions.

The administrator, `root`, is not asked at all and may read and write everything. Only to run a file, at least one of the three `x` must be set even for root.

### Changing permissions

`chmod` understands letters and numbers. With letters you say for whom (`u` user, that is the owner, `g` group, `o` others, `a` all), what to do (`+` add, `-` take away, `=` set exactly), and which permission:

```console
$ chmod u=rw,g=r,o= bread.txt
$ chmod g+w bread.txt
$ ls -l bread.txt
-rw-rw---- 1 ada bakers 19 Dec 28 09:00 bread.txt
```

With numbers you set all nine at once. `r` counts 4, `w` 2 and `x` 1, and each digit is the sum for one of the three:

| Digit | Letters | Typical use |
| --- | --- | --- |
| 7 | `rwx` | owner of a program or directory |
| 6 | `rw-` | owner of a document |
| 5 | `r-x` | others may run it or go in |
| 4 | `r--` | others may read it |
| 0 | `---` | nothing |

So `chmod 640` is `rw-r-----`, 754 is `rwxr-xr--`, and 644 is the same as `u=rw,go=r`. The letters are better for changing one thing, because `chmod g+w` leaves the rest as it is. Digits are better if you want to be sure of the result. (1, 2 and 3 exist too, but you hardly meet them on files.)

Only the owner and root may change permissions. Being allowed to write is not enough:

```console
$ sudo -u ben chmod 666 bread.txt
chmod: changing permissions of 'bread.txt': Operation not permitted
$ chown ben bread.txt
chown: changing ownership of 'bread.txt': Operation not permitted
```

The second line shows that the owner cannot give a file away either. `chown` needs root: `sudo chown ben bread.txt`, or `sudo chown ben:bakers bread.txt` for the owner and the group together. The group alone is changed with `chgrp`. You may do this with your own files, if you are a member of the new group.

All three commands have `-R` for a whole directory tree, and there `chmod` has a trap. After `chmod -R 644 site` nobody can enter the directories any more, because they need `x`. After `chmod -R 755 site` every picture is a "program". A capital `X` sets `x` only for directories, and for files that are programs already:

```console
$ mkdir -p site/css
$ touch site/index.html site/css/main.css
$ chmod -R u=rwX,go=rX site
$ ls -l site
total 4
drwxr-xr-x 2 ada ada 4096 Dec 28 09:00 css
-rw-r--r-- 1 ada ada    0 Dec 28 09:00 index.html
```

`find site -type d -exec chmod 755 {} +` does it for directories only.

### What the letters mean for a directory

A directory is a list of names. If you remember this, its permissions explain themselves. `r` means reading the list, `w` changing the list, and `x` using it to get to the things in it. We created a directory with each of the eight combinations and tried six things in it:

![Table of the eight permissions and six actions: listing needs r, going in and reading files needs x, creating and deleting needs w and x](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/permissions_directory.svg)

Without `x` almost nothing works. With `r--` you see the names and cannot do anything with them:

```console
$ mkdir box
$ echo "secret ingredient: honey" > box/note.txt
$ chmod 744 box
$ sudo -u cleo ls -l box
ls: cannot access 'box/note.txt': Permission denied
total 0
-????????? ? ? ? ?            ? note.txt
$ chmod 711 box
$ sudo -u cleo ls box
ls: cannot open directory 'box': Permission denied
$ sudo -u cleo cat box/note.txt
secret ingredient: honey
```

With `--x` it is the other way round. Cleo cannot list the directory, but if she knows the name, she gets the file. In practice only three digits make sense for directories: 7, 5 and sometimes 1.

The last line of the table is the one that people do not expect. To delete a file you need no permission for the file. Deleting a name changes the list, so the permission of the *directory* decides:

```console
$ mkdir open
$ echo "do not touch" > open/rules.txt
$ chmod 444 open/rules.txt
$ chmod 777 open
$ sudo -u cleo rm -f open/rules.txt
$ ls open
```

And because a path leads through several directories, you need `x` on every one of them. This is the most frequent reason for "Permission denied" on a file whose own permissions are fine. `namei -l` shows all steps at once:

```console
$ echo "Our shop" > ~/page.html
$ chmod 644 ~/page.html
$ sudo -u ben cat /home/ada/page.html
cat: /home/ada/page.html: Permission denied
$ namei -l /home/ada/page.html
f: /home/ada/page.html
drwxr-xr-x root root /
drwxr-xr-x root root home
drwx------ ada  ada  ada
-rw-r--r-- ada  ada  page.html
```

Everybody may read `page.html`, but nobody gets past `/home/ada`.

### Where the permissions of a new file come from

A new file belongs to the person whose program creates it. That is true for copies as well, and it is why files made with `sudo` belong to root, even in your own home directory. But where do the nine bits come from? The program asks for some, and the system takes a few away. Programs usually ask for 666 for a file and 777 for a directory. What is taken away is the *umask*, a setting of every process:

```console
$ umask
0002
$ umask 027
$ touch file
$ mkdir dir
$ ls -ld file dir
drwxr-x--- 2 ada ada 4096 Dec 28 09:00 dir
-rw-r----- 1 ada ada    0 Dec 28 09:00 file
```

![For a file 666 is asked for and 640 remains, for a directory 777 is asked for and 750 remains](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/permissions_umask.svg)

It is tempting to subtract the numbers. This often gives the right result, but not always, because bits are removed and nothing is borrowed. With a umask of 033 a file gets 644 and not 633: the `x` that the umask forbids was never asked for.

```console
$ umask 033
$ touch file2
$ ls -l file2
-rw-r--r-- 1 ada ada 0 Dec 28 09:00 file2
$ umask 002
```

| Umask | New files | New directories | Meaning |
| --- | --- | --- | --- |
| 002 | 664 | 775 | the group may write; default for users on Debian |
| 022 | 644 | 755 | only the owner writes; default for root, and on RHEL |
| 027 | 640 | 750 | others get nothing |
| 077 | 600 | 700 | private |

A program can be stricter than your umask. `mktemp` asks only for 600, and `ssh-keygen` sets its own umask to 077 before it writes a private key. But no umask makes `touch` create a file that can be run, because nobody has asked for `x`.

The command `umask` changes only the current shell. For all sessions put it into `~/.profile`. `umask -S` prints the same in letters, but the other way round, namely what is *allowed*.

### A directory for a team

Now Ada and Ben want a directory in which both can work. A group with write permission seems to be enough:

```console
$ mkdir team
$ sudo chgrp bakers team
$ sudo chmod 775 team
$ sudo -u ben touch team/rye.txt
$ ls -l team
total 0
-rw-rw-r-- 1 ben ben 0 Dec 28 09:00 rye.txt
```

The new file belongs to the group `ben` and not to `bakers`. A new file gets the main group of the person who creates it, and on most systems every user has a main group of his own. What is needed is the *setgid* bit on the directory. Then new files take over the group of the directory:

```console
$ sudo chmod g+s team
$ sudo -u ben touch team/oat.txt
$ ls -l team
total 0
-rw-rw-r-- 1 ben bakers 0 Dec 28 09:00 oat.txt
-rw-rw-r-- 1 ben ben    0 Dec 28 09:00 rye.txt
$ ls -ld team
drwxrwsr-x 2 ada bakers 4096 Dec 28 09:00 team
```

The `s` in the place of the `x` for the group shows it. New subdirectories get the bit as well. As a number it is a fourth digit in front, 2775.

One problem is left. Ada can write into `oat.txt` only because Ben's umask was 002. With 022 the file would have been read only for the group. You cannot rely on everybody's umask, but there is a way to override it, which we come to in a moment.

There is also the opposite problem. In a directory where everybody may write, everybody may delete, as we have seen. `/tmp` is such a directory, and it has a protection against this, the *sticky bit*:

```console
$ ls -ld /tmp
drwxrwxrwt 8 root root 200 Dec 28 09:00 /tmp
$ touch /tmp/ada.txt
$ sudo -u ben rm -f /tmp/ada.txt
rm: cannot remove '/tmp/ada.txt': Operation not permitted
```

The `t` at the end means that only the owner of a file (or of the directory, or root) may remove or rename it. You set it with `chmod +t` or with a 1 in front, 1777.

### One more person: access control lists

Cleo helps out for a week and should be able to read the recipe. She is not the owner, and putting her into `bakers` would open everything else too. Owner, group and others are not enough here. An *access control list* (ACL) adds entries for single users and groups:

```console
$ chmod 640 bread.txt
$ setfacl -m u:cleo:r bread.txt
$ sudo -u cleo cat bread.txt
flour, water, salt
$ ls -l bread.txt
-rw-r-----+ 1 ada bakers 19 Dec 28 09:00 bread.txt
$ getfacl bread.txt
# file: bread.txt
# owner: ada
# group: bakers
user::rw-
user:cleo:r--
group::r--
mask::r--
other::---
```

(The commands are in the package `acl`.) The `+` after the permissions says that there is a list. `-m` adds or changes an entry, `u:` is for a user and `g:` for a group, `-x u:cleo` removes one entry, and `-b` removes them all.

The *mask* in the list needs an explanation. It is the most that all these additional entries can give, and also the owning group. The middle three letters in `ls -l` now show the mask and not the permissions of the group, and `chmod g=` changes the mask:

```console
$ chmod g= bread.txt
$ getfacl bread.txt
# file: bread.txt
# owner: ada
# group: bakers
user::rw-
user:cleo:r--   #effective:---
group::r--      #effective:---
mask::---
other::---
$ sudo -u cleo cat bread.txt
cat: bread.txt: Permission denied
$ chmod g=r bread.txt
```

Cleo's entry is still there, but only the part that the mask allows is effective. So a harmless `chmod 600` switches off all the entries at once. The next `setfacl -m` calculates a new mask that lets everything through again.

A directory can also have a *default* ACL. It has no effect on the directory itself. New files and subdirectories inherit it, and in this case the umask is not used. That solves the problem of the team, even if Ben has the strictest umask:

```console
$ setfacl -d -m g:bakers:rw team
$ sudo -u ben sh -c 'umask 077; touch team/spelt.txt'
$ getfacl team/spelt.txt
# file: team/spelt.txt
# owner: ben
# group: bakers
user::rw-
group::rwx      #effective:rw-
group:bakers:rw-
mask::rw-
other::r--
```

(For subdirectories the group needs `x` too, so in real life take `rwX`.) Look at the last line of the output. Others may read the file, because the default list was filled up from the permissions of the directory. Only what the program asks for is still a limit. A program that asks for 600 gets a private file here too, but one that relies on the umask to keep a secret does not:

```console
$ ssh-keygen -q -t ed25519 -N '' -f team/key
$ ls -l team/key
-rw-r--r--+ 1 ada bakers 399 Dec 28 09:00 team/key
```

This is a *private* key, and everybody can read it. Do not create secrets in a directory with a default ACL. ACLs are easy to forget, since only a small `+` reminds you of them. Use groups as long as they are enough. And check your copies: `cp` alone loses the list, `cp -a` keeps it, and `rsync` needs `-A`.

### Programs that run with other rights

Ben can change his password, and the password is stored in `/etc/shadow`, which he can neither read nor write. How does this work?

```console
$ ls -l /etc/shadow /usr/bin/passwd
-rw-r----- 1 root shadow    779 Dec 28 09:00 /etc/shadow
-rwsr-xr-x 1 root root   121656 Dec 15 16:18 /usr/bin/passwd
```

The `s` in the place of the owner's `x` is the *setuid* bit. Normally a program has the rights of the person who starts it. With setuid it has the rights of the person who *owns* it, in this case root. The program `passwd` then has to make sure that Ben changes only his own password. We can see the effect with a copy of `id` that belongs to Ben:

```console
$ sudo install -o ben -m 4755 /usr/bin/id whoami-really
$ ls -l whoami-really
-rwsr-xr-x 1 ben root 51656 Dec 28 09:00 whoami-really
$ ./whoami-really
uid=1000(ada) gid=1000(ada) euid=1001(ben) groups=1000(ada)
```

Ada started it, but the *effective* user, `euid`, is Ben. On a program, setgid does the same with the group.

A mistake in a setuid program that belongs to root makes everybody root. That is why there are only a few of them and why it is worth knowing which ones:

```console
$ find /usr -type f -perm /6000 | sort
/usr/bin/chage
/usr/bin/chfn
/usr/bin/chsh
/usr/bin/expiry
/usr/bin/gpasswd
/usr/bin/mount
/usr/bin/newgrp
/usr/bin/passwd
/usr/bin/ssh-agent
/usr/bin/su
/usr/bin/sudo
/usr/bin/umount
/usr/lib/dbus-1.0/dbus-daemon-launch-helper
/usr/lib/openssh/ssh-keysign
/usr/lib/polkit-1/polkit-agent-helper-1
/usr/sbin/unix_chkpwd
```

`4000` is setuid, `2000` setgid, `1000` the sticky bit, and `-perm /6000` finds files with at least one of the first two. Compare the list now and then. A setuid program in a home directory is a bad sign. For filesystems that need no such programs, such as `/tmp` or a USB stick, the mount option `nosuid` switches the bit off.

Do not try to use setuid for your own scripts. Linux ignores the bit on anything that starts with `#!`, because a script with more rights than its user is too easy to trick. Allow the one command that is needed with `sudo` instead, see [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md). The bit is also becoming rarer. `ping` once had it and now works without any special rights.

These are the three additional bits in one place. If the letter is a capital, `S` or `T`, then the `x` below it is missing, which is nearly always a mistake:

| Bit | Number | In `ls -l` | On a program | On a directory |
| --- | --- | --- | --- | --- |
| setuid | 4 | `rws------` | runs with the rights of the owner | no effect |
| setgid | 2 | `---rws---` | runs with the rights of the group | new files get the group of the directory |
| sticky | 1 | `------rwt` | no effect | only owners may delete |

### When it is still denied

Go through this list in order, and you will find the reason without 777:

1. Who is the program really running as? A web server is `www-data` or `apache` and not you. `ps -o user= -p PID` tells you.
2. Can this user get through all directories on the way? `namei -l /the/path`
3. Which of the three cases applies, and what do its bits say? Is there a `+` at the end?
4. Was the user added to the group a minute ago? A session keeps the groups that it had at login. `id` shows the ones that count.
5. Is the filesystem mounted read only (`ro`) or without the right to run programs (`noexec`)? `findmnt -T /the/path`
6. Is the file protected in another way? `lsattr` shows the attribute `i` (immutable), which stops even root. On RHEL and Fedora, [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md) has its own rules in addition to all of this.

Permissions also have a limit that no `chmod` can move. They protect files against other *users*, and not against your own programs. Any program that you start can read everything that you can read.

### Exercises

**1.** What do these stand for: `chmod 700 ~/.ssh`, `chmod 2775 /srv/project`, `chmod o-rwx notes.txt`, `chmod 1777 /srv/exchange`?

<details>
<summary>Answer</summary>

700: only the owner may go in, list and change; `ssh` insists on this for keys. 2775: owner and group may do everything, others may look, and new files get the group of the directory. `o-rwx`: others lose everything, while owner and group keep what they have. 1777: everybody may create files, but only their owners can delete them, like in `/tmp`.

</details>

**2.** A file has the permissions `-r--r--r--` and belongs to root. It is in your home directory. Can you change its content? Think about it before you try `sudo touch ~/x; sudo chmod 444 ~/x`.

<details>
<summary>Answer</summary>

You cannot write into the file. But the directory is yours, so you can delete it and create a new one with the same name and any content. An editor often does exactly that; in `vim`, `:w!` replaces the file, and it belongs to you afterwards. To protect a file from somebody, make sure that this person cannot write to its directory.

</details>

**3.** With a umask of 037, what are the permissions of a new file and of a new directory?

<details>
<summary>Answer</summary>

640 and 740. For the file, 666 loses `w` for the group and everything for others. The `x` in the umask makes no difference, because it was not asked for. The directory is 777 without `wx` for the group, `rwxr-----`. That is a poor choice, because the group can list the names but not go in.

</details>

**4.** You remove the setgid bit with `chmod 0775 team`, and `ls -ld team` still shows the `s`. Why, and what does work?

<details>
<summary>Answer</summary>

GNU `chmod` keeps the setgid bit of a directory if a number does not say clearly that it should go, because losing it by accident is a common mistake. `chmod g-s team` removes it, and so does the number with five digits, `chmod 00775 team`.

</details>

**5.** `find / -perm /2000 -type f -o -type d` should list all setgid files and directories. What does it list, and how is it written correctly?

<details>
<summary>Answer</summary>

It lists setgid files and *every* directory, because "and" binds more strongly than "or". Correct is `find / \( -type f -o -type d \) -perm /2000`. See [Finding Files](https://github.com/djeada/Linux-Notes/blob/main/notes/finding_files.md).

</details>

**6.** Ada was added to the group `bakers` a moment ago. In the same session she types `chmod 2775 team` for a directory of her own with this group. There is no error, but the `s` does not appear. What happened?

<details>
<summary>Answer</summary>

Her session does not have the new group yet. The kernel does not let you set the setgid bit for a group that you are not a member of, and it drops the bit without an error. After a new login it works. The habit of looking at the result with `ls -ld` finds such things.

</details>
