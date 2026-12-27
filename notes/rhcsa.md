## RHCSA (Red Hat Certified System Administrator)

There are no questions in this exam. You get a computer, a list of things that it should do, and a few hours. Nobody looks over your shoulder to see how you do it. When the time is up, the computer is restarted, and a program checks what is there.

The restart is the most important part. Linux keeps many settings twice, once for now and once for the next start, and most commands change only one of the two. Somebody who works on a server every day hardly notices, because it runs for months. In the exam it decides about half of the points. We tried it with seven settings on a practice machine, first the quick way, then the lasting one:

![Seven settings, each changed in two ways, and what is left after a restart: the quick changes are gone, except for the SELinux label, and most of the lasting ones do not work before the restart](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/rhcsa_survival.svg)

On the left, everything works at once, and after the restart nearly all of it is gone. A service was started and not enabled, a port was opened without `--permanent`, a disk was mounted without a line in `/etc/fstab`. If you test only what you see now, each of these tasks looks finished.

The right side is the other half of the trap. `systemctl enable`, `firewall-cmd --permanent`, a new line in `/etc/fstab` and `nmcli con mod` write something down for later, and until then nothing happens. You test, it does not work, and you begin to look for a mistake that does not exist. Only `setsebool -P` does both at once.

The label of SELinux behaves in its own way. `chcon` changes it on the disk, so it survives the restart. But it contradicts the rules, and the next `restorecon` takes it back, as we saw afterwards. With `semanage fcontext` it is the reverse: the rule is there, and the files get the label only when `restorecon` runs, not at the restart.

This note is a practice exam. After some facts and a map of the subjects comes a paper with 19 tasks, about as many as you can expect, then the solutions, and at the end the restart. The explanations are in the other notes. Here you find only what is easy to do wrong.

### The exam

The exam has the number EX200 and is based on RHEL 10. The [page of Red Hat](https://www.redhat.com/en/services/training/ex200-red-hat-certified-system-administrator-rhcsa-exam) has the list of objectives, and it is worth printing. This is what it and the [questions and answers](https://www.redhat.com/en/services/training-and-certification/faq) said on 27 December 2026:

- You need no other certificate and no course.
- There is no internet, and you may bring nothing. The documentation that belongs to the product is available, so all manual pages are.
- All settings must survive a restart without anybody helping.
- You can take it in a test centre, or at home under the eyes of a camera.
- The result comes within three working days in the USA, as "pass" or "fail" with points for each area. If you fail, you may try once more without paying.
- The certificate is valid for three years.

The page does not name the length, the price or the points that you need. Books say about three hours and 210 of 300 points. You see the numbers that count when you book.

If you have an older book: containers were part of the exam for RHEL 8 and 9 and are not in the list for RHEL 10 any more. New are Flatpak, systemd timers and the filesystem VFAT. Containers are still worth learning, see [Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

| Area of the objectives | Notes |
| --- | --- |
| Essential tools | [Basic Commands](https://github.com/djeada/Linux-Notes/blob/main/notes/commands.md), [Files](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md), [Finding Files](https://github.com/djeada/Linux-Notes/blob/main/notes/finding_files.md), [Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md), [Redirection](https://github.com/djeada/Linux-Notes/blob/main/notes/pipe_and_redirect.md), [grep](https://github.com/djeada/Linux-Notes/blob/main/notes/grep.md), [tar](https://github.com/djeada/Linux-Notes/blob/main/notes/tar_and_gzip.md), [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md) |
| Software | [Package Managers](https://github.com/djeada/Linux-Notes/blob/main/notes/package_managers.md), Flatpak below |
| Shell scripts | [Shells and Bash](https://github.com/djeada/Linux-Notes/blob/main/notes/shells_and_bash_configuration.md) |
| Running systems | [Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md), [Processes](https://github.com/djeada/Linux-Notes/blob/main/notes/processes.md), [Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md), [SSH and SCP](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md) |
| Local storage, filesystems | [Partitions](https://github.com/djeada/Linux-Notes/blob/main/notes/partitions.md), [LVM](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md), [Filesystems](https://github.com/djeada/Linux-Notes/blob/main/notes/file_system.md), [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md), [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md) |
| Deploying and maintaining | [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md), [Cron](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md), [Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md) |
| Networking | [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md) |
| Users and groups | [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md) |
| Security | [Firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md), [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md), [SSH and SCP](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md) |

### The practice machines

You need two virtual machines with AlmaLinux 10 or another rebuild of RHEL 10. The first one, `lab`, is yours. The second, `server`, plays the network around it.

![The machine lab with two additional disks, and the machine server, which offers packages, Flatpaks, home directories and the time](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/rhcsa_lab.svg)

The two scripts [rhcsa.sh](https://github.com/djeada/Linux-Notes/blob/main/examples/rhcsa.sh) and [rhcsa.server.sh](https://github.com/djeada/Linux-Notes/blob/main/examples/rhcsa.server.sh) turn two fresh machines into this state. They change disks and services without asking, so run them only there. Take a snapshot afterwards, and you can take the exam as often as you like. The solutions below were run on exactly these machines.

### The paper

Set a clock to two and a half hours, use only the manual pages, and do not read on after this list.

1. `http://server/rpm` is a package repository. Its packages are not signed. Install `bakery-tools` from it.
2. `http://server/flatpak` is a Flatpak repository, also without signatures. Add it with the name `bakery` and install `org.example.Oven` for all users.
3. Create the group `bakers` and the users `ben` and `cleo`, who belong to it in addition to their own groups. Create `robot` with the user ID 3000, who cannot log in. Ben gets the password `Rye-bread-26`. He must change it at the first login and then every 90 days.
4. Members of `bakers` may restart `httpd` as root without a password, and nothing else.
5. In `/srv/recipes` the members of `bakers` can work together. Everything new belongs to the group, nobody else can look into it, and nobody can delete the files of another member.
6. Copy all files of the user `dora` below `/var/archive` that are larger than 1 MB to `/root/dora`. Owner and times stay as they are. Pack `/etc/ssh` into `/root/ssh.tar.bz2`.
7. Write the script `/usr/local/bin/members`. It takes names of groups and prints one line with the members of each. For a group that does not exist it prints a message to the error channel, and at the end it returns 1.
8. Divide `/dev/vdb` with a GPT: 1 GB for LVM, 512 MB for swap, 200 MB for a VFAT filesystem. The rest stays empty.
9. Create the volume group `data` with extents of 8 MB on the first partition, and in it the logical volume `flour` with 60 extents. It gets ext4 with the label `FLOUR` and is mounted by this label at `/srv/flour`. The swap partition is used in addition to what is there.
10. The VFAT filesystem is mounted by its UUID at `/srv/exchange`. Members of `bakers` can write to it, others have no access.
11. The logical volume `photos` in the group `shop` becomes 300 MB larger. The files in it are needed.
12. `server` exports `/srv/homes`. When somebody opens `/remote/ada`, `/srv/homes/ada` appears there, and the same holds for every other name.
13. The web server is configured for port 8090 and the directory `/srv/shop`, but it does not start. Make it work, also for visitors from outside, with SELinux enforcing. It must be allowed to show files from NFS too.
14. The clock is set by `server` and by nobody else.
15. `cleo` writes "oven on" to the log every working day at 5:30. A systemd timer with the name `cooling` writes "check the fridge" every ten minutes. Today at 23:00, `/var/tmp/old` is deleted, once.
16. The journal is kept over a restart. The tuning profile is `throughput-performance`.
17. The network card with the connection `lan` gets the additional addresses 192.168.50.11/24 and fd00:50::11/64. The name `repo.example.com` leads to `server`.
18. `ada` can log in to `server` without a password. Copy `/etc/fstab` to her home directory there.
19. The kernel is started with the argument `consoleblank=60`, the boot menu waits for three seconds, and the system starts without a graphical desktop. The process that uses the most memory is stopped.

One more thing cannot be practised over the network: you have lost the password of root and have to get in at the console. It is one of the objectives, so practise it until you can do it without notes. It is described in [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md).

### Software (1, 2)

A repository is a file in `/etc/yum.repos.d`. `dnf config-manager --add-repo` creates one too, but we need a line that it does not write:

```console
$ cat <<'EOF' | sudo tee /etc/yum.repos.d/bakery.repo
> [bakery]
> name=Bakery
> baseurl=http://server/rpm
> gpgcheck=0
> EOF
[bakery]
name=Bakery
baseurl=http://server/rpm
gpgcheck=0
$ sudo dnf -q -y install bakery-tools
Installed:
  bakery-tools-1.2-1.noarch
$ dough 1000
650 g of water
```

Without `gpgcheck=0`, `dnf` refuses the package, because it has no signature. In real life this refusal is right, and you would ask for a signed one.

Flatpak is a second way to install programs, made for applications with windows. A package from `dnf` uses the libraries of the system and has to fit to it. A Flatpak brings a *runtime* with it, a set of libraries that it shares with other Flatpaks, and it runs in a box from which it sees only part of your files. So the same package runs on every distribution, and it can be newer than the system. The price is space. A place to get them from is called a *remote*:

```console
$ sudo flatpak remote-add --no-gpg-verify bakery http://server/flatpak
$ flatpak remote-ls bakery
Oven    org.example.Oven                1
example platform        org.example.Platform            1
$ sudo flatpak install -y bakery org.example.Oven > /dev/null
$ flatpak list --columns=application,branch,installation
org.example.Oven                1       system
org.example.Platform            1       system
$ flatpak run org.example.Oven
The oven is at 230 degrees.
```

`sudo` installs for all users. With `--user`, and without `sudo`, both commands work for you alone, and a remote that was added with one of the two cannot be used with the other. The usual remote on the internet is Flathub: `flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo`. This file brings the key for the signatures along. `flatpak uninstall NAME` removes a program, and `flatpak uninstall --unused` the runtimes that nobody needs any more.

### Users, rights and files (3 to 7)

```console
$ sudo groupadd bakers
$ sudo useradd -G bakers ben
$ sudo useradd -G bakers cleo
$ sudo useradd -u 3000 -s /sbin/nologin robot
$ echo 'ben:Rye-bread-26' | sudo chpasswd
$ sudo chage -M 90 -d 0 ben
$ sudo chage -l ben | head -3
Last password change                                    : password must be changed
Password expires                                        : password must be changed
Password inactive                                       : password must be changed
```

`-d 0` says that the password was last changed in 1970, so it is too old. The order matters: `chpasswd` sets the date to today, and would undo `-d 0`.

```console
$ echo '%bakers ALL=(root) NOPASSWD: /usr/bin/systemctl restart httpd' | sudo tee /etc/sudoers.d/bakers
%bakers ALL=(root) NOPASSWD: /usr/bin/systemctl restart httpd
$ sudo chmod 440 /etc/sudoers.d/bakers
$ sudo visudo -c
/etc/sudoers: parsed OK
/etc/sudoers.d/90-cloud-init-users: parsed OK
/etc/sudoers.d/bakers: parsed OK
$ sudo -u cleo sudo -n systemctl stop httpd
sudo: a password is required
```

Always let `visudo -c` check the file. With a mistake in it, `sudo` may refuse to work for everybody.

```console
$ sudo mkdir /srv/recipes
$ sudo chgrp bakers /srv/recipes
$ sudo chmod 3770 /srv/recipes
$ ls -ld /srv/recipes
drwxrws--T. 2 root bakers 6 Dec 28 09:01 /srv/recipes
```

3770 is 2 (new files get the group) and 1 (only the owner deletes) in front of 770. First the group, then the bits, because `chgrp` can clear them.

```console
$ sudo mkdir /root/dora
$ sudo find /var/archive -user dora -type f -size +1M -exec cp -p -t /root/dora {} +
$ sudo ls -l /root/dora
total 5120
-rw-r--r--. 1 dora dora 2097152 Dec 28 09:00 cakes.tar
-rw-r--r--. 1 dora dora 3145728 Dec 28 09:00 films.tar
$ sudo tar -cjf /root/ssh.tar.bz2 -C / etc/ssh
$ sudo tar -tf /root/ssh.tar.bz2 | head -3
etc/ssh/
etc/ssh/moduli
etc/ssh/ssh_config.d/
```

`cp -p` keeps owner and times. Without it, everything in `/root/dora` would belong to root.

```console
$ cat <<'EOF' | sudo tee /usr/local/bin/members > /dev/null
> #!/bin/bash
> status=0
> for group in "$@"; do
>     if line=$(getent group "$group"); then
>         echo "$group: ${line##*:}"
>     else
>         echo "$group: no such group" >&2
>         status=1
>     fi
> done
> exit "$status"
> EOF
$ sudo chmod 755 /usr/local/bin/members
$ members bakers pirates wheel
bakers: ben,cleo
pirates: no such group
wheel:
$ echo $?
1
```

The scripts of the exam are of this kind: a loop over `"$@"`, an `if`, and the output of a command in a variable. `getent` is better than `grep` in `/etc/group`, because it also finds groups from a directory service, and because `grep bakers` would match `bakers2` as well.

### Storage (8 to 12)

```console
$ sudo parted -s /dev/vdb mklabel gpt mkpart lvm 1MiB 1025MiB mkpart swap linux-swap 1025MiB 1537MiB mkpart exchange fat32 1537MiB 1737MiB
$ sudo parted /dev/vdb set 1 lvm on
Information: You may need to update /etc/fstab.
$ lsblk /dev/vdb
NAME   MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
vdb    252:16   0    3G  0 disk
├─vdb1 252:17   0    1G  0 part
├─vdb2 252:18   0  512M  0 part
└─vdb3 252:19   0  200M  0 part
$ sudo vgcreate -q -s 8M data /dev/vdb1
  Physical volume "/dev/vdb1" successfully created.
  Volume group "data" successfully created
$ sudo lvcreate -q -l 60 -n flour data
  Logical volume "flour" created.
$ sudo mkfs.ext4 -q -L FLOUR /dev/data/flour
$ sudo mkswap /dev/vdb2
Setting up swapspace version 1, size = 512 MiB (536866816 bytes)
no label, UUID=d9c923a2-a131-4d90-9ed5-42a37627f5dd
$ sudo mkfs.vfat -n EXCHANGE /dev/vdb3
mkfs.fat 4.2 (2021-01-31)
```

Look at the difference between a small and a capital L: `-l 60` are 60 extents, together 480 MB, while `-L 60` would be 60 MB. In `fdisk` you do the same by hand. There, begin with `g`, or an empty disk gets an MBR table.

Now the lines in `/etc/fstab`:

```console
$ sudo mkdir /srv/flour /srv/exchange
$ cat <<EOF | sudo tee -a /etc/fstab
> LABEL=FLOUR /srv/flour ext4 defaults 0 2
> UUID=$(sudo blkid -s UUID -o value /dev/vdb2) none swap defaults 0 0
> UUID=$(sudo blkid -s UUID -o value /dev/vdb3) /srv/exchange vfat gid=bakers,umask=007 0 0
> EOF
LABEL=FLOUR /srv/flour ext4 defaults 0 2
UUID=7f308b8a-c7b7-48ee-8974-7c2e675624d5 none swap defaults 0 0
UUID=54D1-59A0 /srv/exchange vfat gid=bakers,umask=007 0 0
$ sudo systemctl daemon-reload
$ sudo findmnt --verify
Success, no errors or warnings detected
$ sudo mount -a
$ sudo swapon -a
$ ls -ld /srv/exchange
drwxrwx---. 2 root bakers 16384 Jan  1  1970 /srv/exchange
$ swapon --show
NAME      TYPE      SIZE USED PRIO
/dev/vdb2 partition 512M   0B   -2
```

VFAT knows no owners and no permissions. `chmod` cannot help there, so the rights are given as options for the whole filesystem. A mistake in `/etc/fstab` can stop the next start, and with it everything else that you have done. `findmnt --verify` and `mount -a` find it now.

```console
$ sudo lvextend -r -L +300M shop/photos
  File system xfs found on shop/photos mounted at /srv/photos.
  Size of logical volume shop/photos changed from 300.00 MiB (75 extents) to 600.00 MiB (150 extents).
...
  Extended file system xfs on shop/photos.
  Logical volume shop/photos successfully resized.
$ df -h /srv/photos
Filesystem               Size  Used Avail Use% Mounted on
/dev/mapper/shop-photos  536M   26M  511M   5% /srv/photos
$ ls /srv/photos
window.jpg
```

`-r` enlarges the filesystem together with the volume. If you forget it, `lsblk` shows the new size and `df` the old one. `+300M` means "more by" and `300M` "to", and that is the kind of word for which you should read the task twice.

For the home directories we use the automounter. One file says which directory it looks after, the second what to do there:

```console
$ echo '/remote /etc/auto.remote' | sudo tee /etc/auto.master.d/remote.autofs
/remote /etc/auto.remote
$ echo '* -rw server:/srv/homes/&' | sudo tee /etc/auto.remote
* -rw server:/srv/homes/&
$ sudo systemctl enable --now autofs
Created symlink '/etc/systemd/system/multi-user.target.wants/autofs.service' → '/usr/lib/systemd/system/autofs.service'.
$ ls /remote
$ cat /remote/ada/plan.txt
Monday: rye, spelt
```

`*` stands for any name, and `&` repeats it. An `ls /remote` shows nothing until somebody has asked for a name, and this is not an error. The first file must end in `.autofs`.

### A web server that does not start (13)

```console
$ sudo systemctl start httpd
Job for httpd.service failed because the control process exited with error code.
See "systemctl status httpd.service" and "journalctl -xeu httpd.service" for details.
$ sudo journalctl -u httpd -o cat | grep -i -m1 denied
(13)Permission denied: AH00072: make_sock: could not bind to address [::]:8090
```

Permission denied, although root starts it: this looks like SELinux. The port has no label that would allow it to a web server, and neither has the directory. The firewall comes on top of this:

```console
$ sudo semanage port -a -t http_port_t -p tcp 8090
$ sudo semanage fcontext -a -t httpd_sys_content_t '/srv/shop(/.*)?'
$ sudo restorecon -Rv /srv/shop
Relabeled /srv/shop from unconfined_u:object_r:var_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
Relabeled /srv/shop/index.html from unconfined_u:object_r:var_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
$ sudo setsebool -P httpd_use_nfs on
$ sudo firewall-cmd -q --permanent --add-port=8090/tcp
$ sudo firewall-cmd -q --reload
$ sudo systemctl enable --now httpd
Created symlink '/etc/systemd/system/multi-user.target.wants/httpd.service' → '/usr/lib/systemd/system/httpd.service'.
server$ curl -s http://lab:8090/
Fresh bread from six
```

These are five settings, and each of them has its own way of being only half done: `semanage fcontext` without `restorecon`, `setsebool` without `-P`, `firewall-cmd` with `--permanent` and without `--reload` (or the other way round), `start` without `enable`. Test from the other machine, because the firewall does not stop a visit from `lab` itself.

### Time, jobs, journal, tuning (14 to 16)

```console
$ sudo sed -i 's/^pool .*/server server iburst/' /etc/chrony.conf
$ sudo systemctl enable --now chronyd
Created symlink '/etc/systemd/system/multi-user.target.wants/chronyd.service' → '/usr/lib/systemd/system/chronyd.service'.
$ sleep 8
$ chronyc -n sources
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^* 192.168.50.20                 8   6    17     2   -217ns[  +12us] +/-  138us
```

The first `server` is the keyword and the second the name of our machine. What counts is the star in `^*`. It marks the source that `chronyd` has chosen.

```console
$ echo '30 5 * * 1-5 logger "oven on"' | sudo crontab -u cleo -
$ cat <<'EOF' | sudo tee /etc/systemd/system/cooling.service > /dev/null
> [Service]
> Type=oneshot
> ExecStart=/usr/bin/logger "check the fridge"
> EOF
$ cat <<'EOF' | sudo tee /etc/systemd/system/cooling.timer > /dev/null
> [Timer]
> OnCalendar=*:0/10
> 
> [Install]
> WantedBy=timers.target
> EOF
$ sudo systemctl daemon-reload
$ sudo systemctl enable --now cooling.timer
Created symlink '/etc/systemd/system/timers.target.wants/cooling.timer' → '/etc/systemd/system/cooling.timer'.
$ systemctl list-timers cooling.timer --no-pager | head -2
NEXT                        LEFT LAST PASSED UNIT          ACTIVATES
Mon 2026-12-28 09:10:00 UTC 8min -         - cooling.timer cooling.service
$ sudo systemctl enable --now atd
Created symlink '/etc/systemd/system/multi-user.target.wants/atd.service' → '/usr/lib/systemd/system/atd.service'.
$ echo 'rm -rf /var/tmp/old' | sudo at 23:00
warning: commands will be executed using /bin/sh
job 1 at Mon Dec 28 23:00:00 2026
```

You enable the *timer* and not the service. Careful with cron and a user like Ben, who must change his password first: his jobs do not run until he has done so, because cron asks PAM whether the account is in order.

```console
$ sudo mkdir -p /var/log/journal
$ sudo systemctl restart systemd-journald
$ sudo journalctl --flush
$ ls /var/log/journal | wc -l
1
$ sudo systemctl enable --now tuned
Created symlink '/etc/systemd/system/multi-user.target.wants/tuned.service' → '/usr/lib/systemd/system/tuned.service'.
$ sudo tuned-adm profile throughput-performance
$ tuned-adm active
Current active profile: throughput-performance
```

The journal has the setting `Storage=auto`. It means: write to the disk if `/var/log/journal` exists, otherwise only to memory. So a directory is the whole solution.

`tuned` sets a bundle of kernel settings for a purpose. `tuned-adm list` shows the profiles, and `tuned-adm recommend` the one that it finds suitable for this computer.

### Network, SSH, start (17 to 19)

```console
$ sudo nmcli con mod lan +ipv4.addresses 192.168.50.11/24
$ sudo nmcli con mod lan ipv6.method manual ipv6.addresses fd00:50::11/64
$ sudo nmcli con up lan > /dev/null
$ ip -br addr show eth1
eth1             UP             192.168.50.10/24 192.168.50.11/24 fd00:50::11/64 fe80::5054:ff:fe00:10/64
$ echo '192.168.50.20 repo.example.com' | sudo tee -a /etc/hosts
192.168.50.20 repo.example.com
$ getent hosts repo.example.com
192.168.50.20   repo.example.com
```

The `+` adds an address. Without it, the old one is replaced, and if you are connected through it, you are out. `con mod` writes the file and `con up` applies it. For a new name of the computer itself there is `hostnamectl set-hostname`.

```console
$ ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
$ ssh-copy-id server > /dev/null 2>&1
$ scp -q /etc/fstab server:
$ ssh server ls
fstab
```

`ssh-copy-id` asks once for the password on the other machine.

```console
$ sudo grubby --update-kernel=ALL --args=consoleblank=60
$ sudo grubby --info=DEFAULT | grep args
args="ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 $tuned_params consoleblank=60"
$ sudo sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=3/' /etc/default/grub
$ sudo grub2-mkconfig -o /boot/grub2/grub.cfg
Generating grub configuration file ...
Adding boot menu entry for UEFI Firmware Settings ...
done
$ sudo systemctl set-default multi-user.target
$ ps -eo pid,rss,comm --sort=-rss | head -2
    PID   RSS COMMAND
   1462 252176 python3
$ sudo pkill -o python3
```

`grubby` changes the entries of all installed kernels. The waiting time is in another file and needs `grub2-mkconfig`.

### The restart

Before you restart, write down how each task can be checked. An examiner has a list like this one, and it is a good habit for real servers too:

```console
$ cat > check <<'EOF'
> t() { if eval "$2" > /dev/null 2>&1; then echo "ok    $1"; else echo "NO    $1"; fi; }
> t "1  package"    'rpm -q bakery-tools'
> t "2  flatpak"    'flatpak info --system org.example.Oven'
> t "3  users"      'id -nG ben | grep -w bakers && id robot | grep 3000 && sudo chage -l ben | grep "must be changed"'
> t "4  sudo"       'sudo -u cleo sudo -n systemctl restart httpd'
> t "5  directory"  '[ "$(stat -c %a:%G /srv/recipes)" = 3770:bakers ]'
> t "6  files"      '[ "$(sudo ls /root/dora | wc -l)" = 2 ] && sudo tar -tjf /root/ssh.tar.bz2'
> t "7  script"     'members wheel && ! members pirates'
> t "8  partitions" '[ "$(lsblk -nlo NAME /dev/vdb | grep -c "^vdb[0-9]")" = 3 ]'
> t "9  volume"     'findmnt -no LABEL /srv/flour | grep FLOUR && swapon --show | grep vdb2'
> t "10 vfat"       'sudo -u cleo touch /srv/exchange/x && ! ls /srv/exchange'
> t "11 larger"     '[ "$(df --output=size -m /srv/photos | tail -1)" -gt 500 ] && [ -f /srv/photos/window.jpg ]'
> t "12 autofs"     'cat /remote/ada/plan.txt'
> t "13 web"        '[ "$(getenforce)" = Enforcing ] && ssh server curl -sf http://lab:8090/ && getsebool httpd_use_nfs | grep on'
> t "14 time"       'chronyc -n sources | grep "^^\* 192.168.50.20"'
> t "15 jobs"       'sudo crontab -l -u cleo && systemctl is-active cooling.timer && sudo atq | grep 23:00'
> t "16 journal"    '[ "$(journalctl --list-boots -q | wc -l)" -ge 2 ] && tuned-adm active | grep throughput'
> t "17 network"    'ping -c1 -I 192.168.50.11 repo.example.com && ip addr | grep fd00:50::11'
> t "18 ssh"        'ssh -o BatchMode=yes server ls fstab'
> t "19 start"      'grep consoleblank=60 /proc/cmdline && [ "$(systemctl get-default)" = multi-user.target ]'
> EOF
$ sudo reboot
$ systemctl is-system-running --wait
running
$ sleep 10
$ bash check
ok    1  package
ok    2  flatpak
ok    3  users
ok    4  sudo
ok    5  directory
ok    6  files
ok    7  script
ok    8  partitions
ok    9  volume
ok    10 vfat
ok    11 larger
ok    12 autofs
ok    13 web
ok    14 time
ok    15 jobs
ok    16 journal
ok    17 network
ok    18 ssh
ok    19 start
```

Nineteen times "ok", after a restart and without anybody having touched the machine. In your first attempt it will be fewer.

If something says NO, do not start again from the beginning. Find out which of the two halves is missing, the one for now or the one for later. Then go back to the snapshot, and next week take the paper again, against the clock.

### On the day

Read the whole paper first. Some tasks depend on others, and here it is wise to have the users before the directories. Do what you know, and mark what you do not. If you are stuck for ten minutes, go on; many tasks are short, and they count as well.

Restart the machine yourself, for the first time after about half of the tasks, when there is still time to repair something. A machine that does not start is worth nothing, however good the rest is. That is why `/etc/fstab` and the boot loader deserve a second look.

And copy names out of the task instead of typing them. A program compares them letter by letter.

### Exercises

**1.** The firewall lets the web server through, it runs, and everything works. After the restart, the page cannot be reached from outside, but `curl localhost:8090` on the machine works. Which command was wrong, and how do you find such cases before the restart?

<details>
<summary>Answer</summary>

`firewall-cmd --add-port=8090/tcp` without `--permanent`. The service itself was enabled, or `curl` on the machine would fail as well. Before the restart, compare the two lists: `diff <(sudo firewall-cmd --list-all) <(sudo firewall-cmd --permanent --list-all)`. If you had tested first and want to keep what works now, `sudo firewall-cmd --runtime-to-permanent` writes it down.

</details>

**2.** A task says: "The logical volume `flour` has a size of 1 GB. Reduce it to 700 MB without losing data." Would it work with ext4? And with the volume `photos`?

<details>
<summary>Answer</summary>

With ext4: `sudo lvreduce -r -L 700M data/flour`. The filesystem has to be unmounted for a moment, and `-r` takes care of the right order, first the filesystem, then the volume. The volume `photos` has XFS, and XFS cannot be made smaller. You would have to save the files, create it anew and copy them back.

</details>

**3.** Do the whole paper again, but now `server` is switched off when `lab` restarts. Which of the tasks can hurt you, and what is different if you mount `/srv/homes` with a line in `/etc/fstab` instead of the automounter?

<details>
<summary>Answer</summary>

With `autofs` the machine starts as usual, and only the access to `/remote/ada` waits and fails. The time cannot be set, but `chronyd` goes on trying. With a normal line for NFS in `/etc/fstab`, the start waits for a minute and a half and more for the server; the options `nofail` or `x-systemd.automount` prevent that ([Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md)).

</details>

**4.** Make tasks of your own. Take five lines of the official objectives that do not appear in the paper above, and write a task and a line for `check` for each of them.

<details>
<summary>Answer</summary>

Some that are missing here: create a hard link and a symbolic link to a file, find all lines with a certain word and write them to a file, set the umask of one user, change the priority of a running process, and switch SELinux to permissive and back. A line for the first could be `[ "$(stat -c %i a)" = "$(stat -c %i b)" ] && [ "$(readlink c)" = /root/a ]`. Writing the check is the better half of the exercise, because you have to say exactly what "done" means.

</details>
