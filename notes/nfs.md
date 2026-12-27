## NFS: Files on Another Computer

Five people work on the same project, and everybody has a different version of the plan. So the plan moves to a server, into a directory that appears on every computer as if it were on its own disk. The *Network File System* does this, and the setup takes five minutes.

Then the questions begin. Why does it take so long to copy a folder of small files, when a film goes through in a moment? Why do Eva's files belong to Ben on the server? Why does a program hang, sometimes so that not even Ctrl+C helps, when the server is restarted?

One idea answers all three. The disk is not in your computer, so your kernel cannot read it. For every file you open, read, write or rename, it sends a request to the server and waits for the reply. Many requests take long. The server has to believe who is asking. And if nobody replies, the program waits.

### Two lines

The packages are called `nfs-kernel-server` for the server and `nfs-common` for the clients on Debian and Ubuntu. On Red Hat's family, `nfs-utils` is for both, and you start the server with `systemctl enable --now nfs-server`. In the examples, `server$` is the server and `$` the client `lab`, 192.168.50.10.

On the server, one line in `/etc/exports` says what is shared, with whom, and how:

```console
server$ sudo mkdir /srv/shared && sudo chown ada: /srv/shared
server$ echo "Monday: bread" > /srv/shared/plan.txt
server$ echo '/srv/shared 192.168.50.10(rw,sync,no_subtree_check)' | sudo tee /etc/exports
/srv/shared 192.168.50.10(rw,sync,no_subtree_check)
server$ sudo exportfs -ra
server$ sudo exportfs -s
/srv/shared  192.168.50.10(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squash)
```

`exportfs -ra` reads the file again, and a restart is not necessary. `exportfs -s` (or `-v`) shows what is shared now, with all the options you did not write. On the client, one command is enough:

```console
$ sudo mkdir /mnt/shared
$ sudo mount server:/srv/shared /mnt/shared
$ cat /mnt/shared/plan.txt
Monday: bread
$ echo "Tuesday: cake" >> /mnt/shared/plan.txt
server$ cat /srv/shared/plan.txt
Monday: bread
Tuesday: cake
```

There is only one file. Programs do not notice that it is somewhere else. `findmnt` tells you, and it also shows what the two machines have agreed on:

```console
$ findmnt -no SOURCE,FSTYPE /mnt/shared
server:/srv/shared nfs4
$ findmnt -no OPTIONS /mnt/shared | tr , '\n' | grep -E 'vers|size|hard|sec|proto'
vers=4.2
rsize=131072
wsize=131072
hard
proto=tcp
sec=sys
```

This is version 4.2 of the protocol, over TCP, with up to 128 kB in one request. Older guides recommend setting `rsize` and `wsize` by hand, often to 8192. Do not do that. The two sides choose the largest size that suits them, and a smaller one only makes more requests.

### Who may mount it

A line in `/etc/exports` is a directory followed by any number of clients. A client is an address, a network such as `192.168.50.0/24`, or a name. Its options follow in brackets, *without a space*. This is the most expensive space in the whole system:

```console
server$ echo '/srv/shared 192.168.50.99 (rw)' | sudo tee /etc/exports
/srv/shared 192.168.50.99 (rw)
server$ sudo exportfs -ra
exportfs: No options for /srv/shared 192.168.50.99: suggest 192.168.50.99(sync) to avoid warning
exportfs: No host name given with /srv/shared (rw), suggest *(rw) to avoid warning
server$ sudo exportfs -s | cut -c1-90
/srv/shared  192.168.50.99(sync,wdelay,hide,no_subtree_check,sec=sys,ro,secure,root_squash
/srv/shared  *(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squa
```

It should have said that 192.168.50.99 may write. What it says is that 192.168.50.99 gets the default options, which are read-only, and that *everybody else in the world* may write. `exportfs` does warn, but only if you read it. Here are the options you need most often:

| Option | Meaning |
| --- | --- |
| `ro`, `rw` | read only (the default), or read and write |
| `sync` | reply only when the data is on the disk (the default) |
| `async` | reply at once, and lose data if the server crashes |
| `root_squash` | root on the client becomes `nobody` (the default) |
| `no_root_squash` | root on the client is root here, too |
| `all_squash` | everybody becomes `nobody`, or the user given with `anonuid=` and `anongid=` |
| `no_subtree_check` | do not check for each file that it is below the directory (the default). The check causes trouble when files are renamed |

The server enforces these options, whatever the client asks for. Export it read-only, and the client still believes that it may write, until it tries:

```console
server$ echo '/srv/shared 192.168.50.10(ro,sync,no_subtree_check)' | sudo tee /etc/exports
/srv/shared 192.168.50.10(ro,sync,no_subtree_check)
server$ sudo exportfs -ra
$ findmnt -no OPTIONS /mnt/shared | cut -d, -f1
rw
$ echo "Wednesday: pie" >> /mnt/shared/plan.txt
bash: /mnt/shared/plan.txt: Read-only file system
```

And if the address is not in the list, the server does not let you in at all:

```console
server$ echo '/srv/shared 192.168.50.99(rw)' | sudo tee /etc/exports
/srv/shared 192.168.50.99(rw)
server$ sudo exportfs -ra
$ sudo umount /mnt/shared
$ sudo mount server:/srv/shared /mnt/shared
mount.nfs: access denied by server while mounting server:/srv/shared
```

"Access denied by server" is nearly always about `/etc/exports`: the wrong address, a misspelled directory, or a forgotten `exportfs -ra`. We put it right, for the whole office:

```console
server$ echo '/srv/shared 192.168.50.0/24(rw,sync,no_subtree_check)' | sudo tee /etc/exports
/srv/shared 192.168.50.0/24(rw,sync,no_subtree_check)
server$ sudo exportfs -ra
$ sudo mount server:/srv/shared /mnt/shared
```

### Who are you?

On the server there is a user `ben` with a private file. On the client there is no Ben, but there is an `eva`:

```console
server$ sudo useradd -u 1001 ben
server$ echo "I love Eva" | sudo tee /srv/shared/diary.txt > /dev/null
server$ sudo chown ben: /srv/shared/diary.txt; sudo chmod 600 /srv/shared/diary.txt
server$ ls -l /srv/shared
total 8
-rw------- 1 ben ben 11 Dec 28 09:00 diary.txt
-rw-rw-r-- 1 ada ada 28 Dec 28 09:00 plan.txt
$ sudo useradd -u 1001 eva
$ ls -l /mnt/shared
total 8
-rw------- 1 eva eva 11 Dec 28 09:00 diary.txt
-rw-rw-r-- 1 ada ada 28 Dec 28 09:00 plan.txt
$ sudo -u eva cat /mnt/shared/diary.txt
I love Eva
```

The permissions say that only the owner may read the diary. On the server the owner is Ben, and on the client it is Eva, because an [inode](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md) does not contain a name but only a number, 1001. Each computer looks up the name in its own `/etc/passwd`.

![Eva has the number 1001 on the client. The request carries only the number, and on the server 1001 is Ben](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/nfs_identity.svg)

So for a shared directory, the same person needs the same number everywhere. In a small network you can take care of that when you create the users (`useradd -u`). In a larger one, a central directory such as [LDAP](https://github.com/djeada/Linux-Notes/blob/main/notes/ldap.md) gives out the numbers.

There is a more serious lesson in this example. Nobody checked whether Eva is really number 1001. The client said so, and the server believed it. Anyone who is root on a client can create a user with any number and read that person's files. This is the normal mode, `sec=sys`, and it is only right where you trust the administrators of all the clients.

The server has one precaution. It does not believe root:

```console
$ sudo touch /mnt/shared/from-root.txt
touch: cannot touch '/mnt/shared/from-root.txt': Permission denied
server$ sudo chmod 1777 /srv/shared
$ sudo touch /mnt/shared/from-root.txt
$ ls -l /mnt/shared/from-root.txt
-rw-r--r-- 1 nobody nogroup 0 Dec 28 09:00 /mnt/shared/from-root.txt
```

With `root_squash`, the number 0 is replaced by that of `nobody`, who may do very little. With `no_root_squash`, root on a client can put a program with the setuid bit into the directory, and a normal user on the server becomes root with it. Some guides recommend the option when something does not work. Find out what does not work.

If the clients cannot be trusted, you need *Kerberos*, where a user proves who he is with a ticket. In `/etc/exports` you then write `sec=krb5` (proof of identity), `sec=krb5i` (nobody can change the requests on the way) or `sec=krb5p` (also encrypted). It needs a Kerberos server and is a project of its own. Since Linux 6.5 there is also encryption with TLS (`xprtsec=tls`), which protects the line but does not prove who the user is. Without one of these, everything crosses the network in plain text. So never offer NFS to the internet. Use a VPN.

NFS version 4 can send names like `ben@example.com` in place of numbers, and a service called `idmapd` translates them. Many guides tell you to set the `Domain` in `/etc/idmapd.conf` when files belong to `nobody`. On Linux this only matters together with Kerberos. With `sec=sys` both sides send plain numbers, unless somebody has changed this setting:

```console
$ cat /sys/module/nfs/parameters/nfs4_disable_idmapping
Y
```

There, `nobody` usually comes from one of the squash options.

### What it costs

How much slower is a disk that is in another room? We copied 800 kB to an NFS directory, once as a single file and once as 200 files of 4 kB, and made the way to the server longer and longer with an artificial delay:

![One file takes less than 0.2 seconds at any distance. 200 small files take 9 seconds at a round trip of 10 milliseconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/nfs_requests.svg)

The amount of data is the same. The number of requests is not. The client keeps count, and for each small file we find four of them:

`OPEN` (create the file), `WRITE` (the content), `CLOSE`, and `SETATTR` (the permissions).

`cp` sends one, waits for the answer, and sends the next. So the time is

200 files · 4 requests · 10 ms = 8 seconds,

and we measured 8.6, the middle one of three attempts. The large file needs only a few requests, and they are on their way at the same time. This also tells you what helps and what does not. A faster line does not help, because the line is empty most of the time. What helps is fewer requests, or not waiting for each: put many small files into one `tar` archive, run several copies at the same time, or log in to the server and do the work there. Programs that touch thousands of small files, such as compilers, `git` and `npm install`, belong on a local disk.

You can count the requests of your own programs with `sudo nfsstat -c`, and `nfsiostat 5` shows every five seconds how long the replies take.

To save requests, the client keeps what it has seen. It asks again when a file is opened, but for the size and the times it relies on its memory for some seconds:

```console
$ stat -c %s /mnt/shared/plan.txt
28
server$ echo "Wednesday: pie" >> /srv/shared/plan.txt
$ stat -c %s /mnt/shared/plan.txt
28
$ tail -1 /mnt/shared/plan.txt
Wednesday: pie
$ stat -c %s /mnt/shared/plan.txt
43
```

The second `stat` still shows the old size. Then `tail` opens the file, the client asks the server, and all is right. The promise of NFS is this: when one person has closed a file and another one opens it *after that*, the second sees everything. If two write to the same file at the same time, there is no promise, unless both programs use locks.

### When the server is away

We stopped the service for twelve seconds while a program on the client wrote a number every tenth of a second:

![The last number before the pause is 40. Thirteen seconds later the program goes on with 41](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/nfs_outage.svg)

The program stood still and then continued as if nothing had happened. Nothing was lost, and it never got an error. This is what the option `hard` means, which is the default. The client repeats its request until the server is back, for days if necessary.

For the person in front of the screen, it looks like this:

```console
server$ sudo systemctl stop nfs-server
$ cat /mnt/shared/plan.txt > /dev/null 2>&1 &
$ sleep 2; ps -o stat,wchan:20,cmd -C cat
STAT WCHAN                CMD
D    rpc_wait_bit_killabl cat /mnt/shared/plan.txt
```

The state `D` means that the program waits inside the kernel (see [Task States](https://github.com/djeada/Linux-Notes/blob/main/notes/task_state_analysis.md)). Ctrl+C ends a simple program like `cat`. But a program that wants to handle Ctrl+C itself, such as Python or `dd`, never gets to do it, because it is not running. Then only `kill -9` helps. Everything that touches the directory gets stuck in the same way, even `df` and `ls /mnt`. This is a frequent reason for a computer that seems half dead. If the server stays away for many minutes, the log of the kernel says `nfs: server server not responding, still trying`. In our three minutes without the server there was no message at all, so do not wait for one.

With the option `soft` the client gives up after some attempts, and the program gets an error:

```console
$ pkill -9 cat
bash:   859 Killed                  cat /mnt/shared/plan.txt > /dev/null 2>&1
server$ sudo systemctl start nfs-server
$ sudo umount /mnt/shared
$ sudo mount -o soft,timeo=10,retrans=2 server:/srv/shared /mnt/shared
server$ sudo systemctl stop nfs-server
$ cat /mnt/shared/plan.txt
cat: /mnt/shared/plan.txt: Input/output error
server$ sudo systemctl start nfs-server
```

That sounds better and is dangerous. Many programs do not check whether every write was successful, and then a file has a hole and nobody knows. Take `soft` only for directories from which you read.

If you stop the service on Debian 13 for a longer time, look at `top` afterwards. A helper called `nfsdcld` and the log kept nearly two processors busy in our tests until the server was started again. `sudo systemctl stop nfsdcld` ends it, and with the server it starts again.

### Mounting at every start

A line in `/etc/fstab` mounts the directory when the computer starts (more about this file in [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md)). But what if the server is switched off, or the laptop is in a train? Without precautions, the start waits for the server. These options avoid it:

```console
$ sudo umount /mnt/shared
$ echo 'server:/srv/shared /mnt/shared nfs _netdev,nofail,x-systemd.automount 0 0' | sudo tee -a /etc/fstab
server:/srv/shared /mnt/shared nfs _netdev,nofail,x-systemd.automount 0 0
```

`_netdev` says that the network is needed first. `nofail` says that the start should go on if it does not work. And `x-systemd.automount` does not mount at the start at all, but at the moment when somebody enters the directory. We switch off the server and restart the client:

```console
server$ sudo systemctl stop nfs-server
$ sudo reboot
$ systemctl is-system-running --wait
running
$ systemctl list-units --type=automount --plain --no-legend | grep shared
mnt-shared.automount              loaded active waiting mnt-shared.automount
server$ sudo systemctl start nfs-server
$ ls /mnt/shared
diary.txt
from-root.txt
plan.txt
$ findmnt -t nfs4 -no TARGET,SOURCE
/mnt/shared server:/srv/shared
```

The client started without trouble, although the server was away. The first `ls` mounted the directory. If you try a new line without a restart, run `sudo systemctl daemon-reload` and `sudo systemctl start mnt-shared.automount`. (The name of the unit is the path with a dash in place of each slash.)

### Versions and the firewall

NFS exists since the eighties, and two versions are in use.

| | Version 3 | Version 4 |
| --- | --- | --- |
| ports | 2049, 111, and several that change | only TCP 2049 |
| locks | separate services | built in |
| the server remembers open files | no | yes |
| Kerberos | possible | intended from the start |

Version 2 is history, and a current server does not offer it any more. Version 3 consists of several services. A client asks `rpcbind` on port 111 where they are, and most of them take a random port:

```console
server$ rpcinfo -p | awk '$3 == "tcp" {print $5, $4}' | sort -u
mountd 42261
mountd 50575
mountd 50767
nfs 2049
nfs_acl 2049
nlockmgr 32825
portmapper 111
status 33199
$ sudo showmount -e server
Export list for server:
/srv/shared 192.168.50.0/24
```

`mountd`, `nlockmgr` (the locks) and `status` get other numbers at every start. `showmount -e` lists what a server shares. It asks `mountd`, one of the old services. If a firewall lets only port 2049 through, `showmount` hangs for two minutes and fails, and yet mounting works. Unless you have very old clients, switch version 3 off:

```console
server$ printf '[nfsd]\nvers3=n\n' | sudo tee /etc/nfs.conf.d/only-v4.conf
[nfsd]
vers3=n
server$ sudo systemctl restart nfs-server
server$ sudo cat /proc/fs/nfsd/versions
-3 +4 +4.1 +4.2
```

Then one open port is enough. The old services still run, so let the firewall open only this one: `sudo ufw allow from 192.168.50.0/24 to any port 2049 proto tcp`, or with firewalld `sudo firewall-cmd --permanent --add-service=nfs` and `--reload`. For version 3 you would also need the services `mountd` and `rpc-bind`. See [Firewalls](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md).

### Reading the errors

| What you see | Usual cause |
| --- | --- |
| `access denied by server while mounting` | the client is not in `/etc/exports`, the path is wrong, or `exportfs -ra` was forgotten |
| `mount` hangs and ends with a timeout | the service is stopped or a firewall drops the packets. Check with `nc -zvw 2 server 2049` |
| `Permission denied` | the numbers of the users differ, or `root_squash`. Compare `ls -ln` on both sides |
| `Read-only file system` | the server exports it with `ro` |
| files belong to `nobody` | `root_squash` or `all_squash`, with Kerberos also `idmapd.conf` |
| `Stale file handle` | the directory was replaced or is no longer exported |
| `device is busy` with `umount` | somebody is in the directory. `sudo fuser -vm /mnt/shared` shows who |

The stale handle needs an explanation. The client does not remember files by name but by a *handle*, a kind of inode number from the server. Watch what happens when somebody on the server replaces the directory by a new one with the same name:

```console
$ cd /mnt/shared
server$ sudo mv /srv/shared /srv/old; sudo cp -a /srv/old /srv/shared; sudo exportfs -ra
$ ls
ls: cannot open directory '.': Stale file handle
$ cd ~; sudo umount /mnt/shared
$ ls /mnt/shared
diary.txt
from-root.txt
plan.txt
```

The handle leads to the old directory, which is no longer exported. The name does not help, because the client never asks for it again. After unmounting, the automount from above fetched the new one. If `umount` refuses since programs are in the way, `sudo umount -l` takes the directory out of the tree at once and cleans up when they have finished.

On Red Hat's family, there is one more suspect. SELinux forbids some services to use NFS, for example a web server that shows files from there. `sudo setsebool -P httpd_use_nfs on` allows it, see [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md).

Is NFS the right tool at all? For Linux computers in one building, it is simple and fast. If Windows computers take part, Samba is the better choice. To fetch a few files from a distant server, [`scp`](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md) or `sshfs` need no setup and are encrypted. And a shared directory is not a backup. A file deleted by one is deleted for all.

### Exercises

**1.** Delete a file that is still open: `exec 3< /mnt/shared/plan.txt; rm /mnt/shared/plan.txt; ls -A /mnt/shared`. What do you find in the place of the file, and why? What happens after `exec 3<&-`?

<details>
<summary>Answer</summary>

A file with a name like `.nfs0000000000021c5400000001`. On a local disk, an open file goes on living without a name. But another computer has the disk here, and the server would really delete the content. So the client only renames the file and deletes it when the last program closes it. If you find old files of this kind, the client crashed before it could clean up, and you may delete them. If they are still in use, they come back under a new name.

</details>

**2.** A colleague's program unpacks an archive with 5000 small files into an NFS directory over a VPN with a round trip of 20 ms. How long do you expect it to take? She suggests buying a line with twice the speed. What do you tell her?

<details>
<summary>Answer</summary>

About 5000 · 4 · 0.02 s = 400 seconds, nearly seven minutes. The line has nothing to do for most of this time, so a faster one would change nothing. She should copy the archive as one file and unpack it on the server over SSH. Then only one large file has to cross the VPN.

</details>

**3.** The export has the options `rw,all_squash,anonuid=1000,anongid=1000`. Who owns the files that Eva (1001) and root create on the client? What is such an export good for?

<details>
<summary>Answer</summary>

All of them belong to the user 1000 of the server. It makes a shared box into which everybody can put something and in which everybody can change everything, without any agreement about numbers. In return, you no longer know who did what, and nobody has private files.

</details>

**4.** Ben is a member of the group `project` on the client, and a directory on the server belongs to this group with the permissions `drwxrws---`. The group has the same number on both machines, and still Ben gets "Permission denied". On the server, `id ben` does not show the group. Look into `/etc/nfs.conf` on a Debian server and explain.

<details>
<summary>Answer</summary>

There is `manage-gids=y` in the section `[mountd]`. A request of the simple kind has room for only 16 groups. To get around this limit, the server ignores the list of groups in the request and looks up which groups the user has *on the server*. So Ben must be a member there. If the users come from LDAP, this is right by itself.

</details>

**5.** A web server delivers its pages from an NFS directory. The NFS server is down for ten minutes. How does the web server behave with `hard`, and how with `soft`? Which one would you take?

<details>
<summary>Answer</summary>

With `hard`, every process that wants to read a page waits. Soon all of them are waiting, and then the web server does not answer at all, not even for pages that do not need NFS. After ten minutes it goes on. With `soft`, the visitors get an error page for ten minutes, and the web server stays alive. For reading, `soft` (or `softerr`, which reports a clearer error) with `ro` is defensible here. Better still is a copy of the pages on the local disk, so that the web server does not depend on a second machine.

</details>
