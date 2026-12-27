## Managing Users

On Monday Ben starts to work at the bakery. He needs an account on the server, access to the files of the team, and the right to restart one service, but no more than that. On Friday Cleo leaves. From then on she must not be able to log in, but her files are still needed.

All of this is easier once you know how little a user is. For the kernel, a user is a number. The name, the password, the home directory and the groups are lines in a few text files, and nearly every command in this note does nothing but change these lines. When something goes wrong, it is usually because a number and a line no longer fit together.

### A user is a number

```console
$ id
uid=1000(ada) gid=1000(ada) groups=1000(ada)
$ getent passwd ada
ada:x:1000:1000:Ada:/home/ada:/bin/bash
```

The number of the user is the *UID* and the number of a group the *GID*. Every running program carries them, and every file stores the numbers of its owner and its group, not the names. `ls -l` translates them for you, and `ls -ln` shows what is really there.

`getent passwd` prints lines from the file `/etc/passwd`. If your company keeps the accounts in a central directory, `getent` finds them there too, but the file does not contain them (see [LDAP](https://github.com/djeada/Linux-Notes/blob/main/notes/ldap.md)). A line has seven fields: name, a placeholder for the password, UID, GID of the main group, a comment (usually the full name), home directory, and the program that is started after login.

```console
$ getent passwd root sshd nobody
root:x:0:0:root:/root:/bin/bash
sshd:x:989:65534:sshd user:/run/sshd:/usr/sbin/nologin
nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin
```

UID 0 is `root`. It is the number that gives all the power and not the name. Below 1000 are the accounts of services. They exist so that a web server or a database runs with rights of its own, and nobody logs in to them. That is what `nologin` in the last field is for. People get numbers from 1000 on.

### A new colleague

```console
$ sudo useradd -m -s /bin/bash -c "Ben" ben
$ getent passwd ben
ben:x:1001:1001:Ben:/home/ben:/bin/bash
$ sudo ls -A /home/ben
.bash_logout
.bashrc
.profile
```

If you forget the `sudo` on Debian, you read "command not found", because `/usr/sbin` is not in the `PATH` of ordinary users. `-m` creates the home directory and fills it with a copy of `/etc/skel`. If you want every new user to have a certain file, put it there. `-s` chooses the shell. Give both, because the defaults differ. On Debian and Ubuntu `useradd` alone creates no home directory and sets the simple `/bin/sh`. On Fedora and RHEL you get a home directory and Bash. Ben can change his shell later with `chsh -s /bin/zsh`, if the new one is listed in `/etc/shells`.

Debian also has `adduser`, which asks for everything and has more comfortable defaults. It is good by hand and bad in scripts, because on Fedora and RHEL the same name is only a link to `useradd`.

Ben cannot log in yet, because he has no password. You set it with `sudo passwd ben`, which asks twice. Where nobody can type, `chpasswd` reads it:

```console
$ echo 'ben:rye-and-honey' | sudo chpasswd
$ sudo passwd -e ben
passwd: password changed.
$ sudo chage -l ben
Last password change                                    : password must be changed
Password expires                                        : password must be changed
Password inactive                                       : password must be changed
Account expires                                         : never
Minimum number of days between password change          : 0
Maximum number of days between password change          : 99999
Number of days of warning before password expires       : 7
$ sudo getent shadow ben
ben:$y$j9T$IImLo/DJ88VqGsUTXycKe.$lN40Xl4ChKXIZVMOy4LTNbtOcnppPvr/oTWjRmMpEb5:0:0:99999:7:::
```

`passwd -e` makes the password expire at once (`chage -d 0 ben` does the same), so that Ben has to choose his own at the first login. This is the way to hand over a password that you know. `chage` shows and sets the dates. It can also force a new password every 90 days, but NIST advises against this in its guideline SP 800-63B, because people then choose weaker ones.

The password is not in `/etc/passwd`, which everybody may read, but in `/etc/shadow`, which is for root. And it is not the password either. It is a *hash*, a value that can be calculated from the password but not back. At login the system calculates it again and compares.

![The lines of Ben in the files passwd, group and shadow: the UID and GID connect them](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/users_files.svg)

The hash is made of three parts, separated by `$`: the method (`y` for yescrypt), its settings together with the *salt*, a random text that makes equal passwords look different, and the result. The other fields count days, for example the day of the last change and the day on which the account ends. `!` or `*` in place of a hash fits no password at all.

Methods for passwords are slow on purpose. For you a hundredth of a second at login makes no difference. For somebody who has stolen the file and tries out millions of words, they do:

![Passwords that one processor core can try per second with SHA-256, md5crypt, sha512crypt and yescrypt](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/users_hashes.svg)

Take a list of 100 million passwords that have leaked elsewhere. With a plain checksum one core works through it in 13 seconds, with yescrypt in more than nine days, and because of the salt it has to start again for every user. On graphics cards the distance is even larger, since yescrypt also needs a lot of memory for each attempt. But no method helps a password that is near the top of the list.

There is an option `useradd -p`, and it is a trap. It expects the finished hash. `useradd -p Secret123 ben` writes the text `Secret123` into the place of the hash, and no password will ever fit it. It is also visible in the list of processes and in your history.

### Groups

Every user has one main group, which new files get, and any number of additional ones. On most systems the main group has the same name as the user and nobody else in it. Additional groups are for sharing, as in [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md), where you also find `chown` and `chgrp`.

```console
$ sudo groupadd bakers
$ sudo groupadd accounts
$ sudo usermod -aG bakers,accounts ben
$ id ben
uid=1001(ben) gid=1001(ben) groups=1001(ben),1002(bakers),1003(accounts)
$ getent group bakers
bakers:x:1002:ben
```

The last line shows how groups are stored in `/etc/group`: name, placeholder, GID, members. The members of a *main* group are not listed there, because this is already in `/etc/passwd`.

The `a` in `-aG` means append. Without it, the list that you give replaces the old one:

```console
$ sudo groupadd cashiers
$ sudo usermod -G cashiers ben
$ id -nG ben
ben cashiers
```

Ben has lost `bakers` and `accounts`. People have removed themselves from the group `sudo` in this way, on servers without another administrator. To take somebody out of one group on purpose, use `gpasswd -d`:

```console
$ sudo usermod -aG bakers ben
$ sudo gpasswd -d ben cashiers
Removing user ben from group cashiers
$ id -nG ben
ben bakers
```

One thing confuses everybody at first. You add yourself to a group, and it does not work:

```console
$ sudo usermod -aG bakers ada
$ id -nG ada
ada bakers
$ id -nG
ada
```

`id ada` reads the files, and there the change has arrived. `id` without a name asks the running shell, and that still has the groups it got at login. They are never updated in a running program. Log out and in again, on a desktop out of the whole session. For a single command there is `sg`:

```console
$ sg bakers -c 'id -nG'
bakers ada
```

### Working as somebody else

There are two commands for this. `su - ben` starts a shell as Ben and asks for *Ben's* password. `sudo` runs one command as another user, normally root, and asks for *your* password, if the rules allow you to use it. With `sudo`, nobody has to know the password of root, you do not work with full power longer than necessary, and there is a record of who did what:

```console
$ sudo -u ben whoami
ben
$ sudo journalctl -t sudo -o cat | grep USER=ben
     ada : PWD=/home/ada ; USER=ben ; COMMAND=/usr/bin/whoami
```

(On older Debian systems and with `rsyslog` the same lines are in `/var/log/auth.log`, on RHEL in `/var/log/secure`.)

`w` shows who is logged in at the moment and what they are running. `last` lists earlier logins. Debian 13 no longer has it and uses `wtmpdb last` from the package `wtmpdb`.

The dash in `su - ben` matters. It makes a *login shell*, which starts in Ben's home directory and with his settings. Without it you become Ben, but stay where you are and keep most of your own environment. (The first line stands for the new password that Ben has chosen. Until then, `su` refuses.)

```console
$ echo 'ben:honey-and-rye' | sudo chpasswd
$ sudo su ben -c 'pwd'
/home/ada
$ sudo su - ben -c 'pwd'
/home/ben
```

`sudo -i` does the same for root, and `sudo -u ben -i` for Ben. If you do not ask for this, `sudo` passes on only a few of your variables and uses its own `PATH`. `sudo -E` asks to keep all of them, if the rules permit it.

Who may use `sudo` for everything? On Debian and Ubuntu the members of the group `sudo`, on Fedora and RHEL those of `wheel`. So `sudo usermod -aG sudo ben` makes Ben an administrator after his next login. Ben, however, should only restart the oven.

### Allowing one thing

The rules for `sudo` are in `/etc/sudoers` and in the files of the directory `/etc/sudoers.d`. A mistake there can lock everybody out of `sudo`. Therefore you edit them only with `visudo`, which checks the text before it saves it, for example `sudo visudo -f /etc/sudoers.d/oven`. In a script, write the rule somewhere else first and check it:

```console
$ echo 'ben ALL=(root) NOPASSWD /usr/bin/systemctl restart oven' > rule
$ sudo visudo -cf rule
rule:1:56: syntax error
ben ALL=(root) NOPASSWD /usr/bin/systemctl restart oven
                                                       ^
$ echo 'ben ALL=(root) NOPASSWD: /usr/bin/systemctl restart oven' > rule
$ sudo visudo -cf rule
rule: parsed OK
$ sudo install -m 440 rule /etc/sudoers.d/oven
```

A colon was missing. Read the rule like this: ben may, on all computers (`ALL`; the same file is often used on many), as root, without a password, run this command. A name with a percent sign is a group, so `%wheel ALL=(ALL) ALL` lets everybody in `wheel` run everything as anybody. Without `NOPASSWD:` Ben would have to enter his password, which is better where a person sits at the keyboard.

`sudo -l` shows what you are allowed to do, and with `-U` an administrator sees it for others. Now Ben tries it:

```console
$ sudo -l -U ben
Matching Defaults entries for ben on lab:
    env_reset, mail_badpass, secure_path=/usr/local/sbin\:/usr/local/bin\:/usr/sbin\:/usr/bin\:/sbin\:/bin, use_pty

User ben may run the following commands on lab:
    (root) NOPASSWD: /usr/bin/systemctl restart oven
$ sudo -u ben sudo -n systemctl restart oven
$ sudo -u ben sudo -n systemctl stop oven
sudo: a password is required
```

(`-n` means that `sudo` should fail instead of asking for a password.) Restarting works and stopping does not, because the arguments are part of the rule. If the rule named only `/usr/bin/systemctl`, Ben could use all of it, and that is the same as being root.

This is the difficult part of such rules. Many harmless programs can start others. Suppose Ben may use `find` as root, to look for files:

```console
$ echo 'ben ALL=(root) NOPASSWD: /usr/bin/find' | sudo tee /etc/sudoers.d/find
ben ALL=(root) NOPASSWD: /usr/bin/find
$ sudo -u ben sudo -n find /etc/hostname -exec whoami \;
root
$ sudo rm /etc/sudoers.d/find
```

In place of `whoami` he could run a shell. The same goes for editors, for `less`, `tar`, `awk` and Python, and for any script that Ben may change himself. So allow exact command lines with full paths, or a small script that belongs to root and does only this one thing.

### Somebody leaves

Cleo has an account with a password and an SSH key, as most people do, and a program of hers is running:

```console
$ sudo useradd -m -s /bin/bash cleo
$ echo 'cleo:sesame-bun' | sudo chpasswd
$ sudo install -d -o cleo -g cleo -m 700 /home/cleo/.ssh
$ sudo install -o cleo -g cleo -m 600 cleo_key.pub /home/cleo/.ssh/authorized_keys
$ ssh -i cleo_key cleo@localhost whoami
cleo
$ ssh -i cleo_key cleo@localhost 'sleep 1000 > /dev/null 2>&1 &'
```

The command that everybody knows for this case locks the password:

```console
$ sudo usermod -L cleo
$ sudo passwd -S cleo
cleo L 2026-12-28 0 99999 7 -1
$ ssh -i cleo_key cleo@localhost whoami
cleo
```

The `L` says "locked", and still Cleo gets in, because a key needs no password. `usermod -L` and `passwd -l` only put a `!` in front of the hash. What closes the account is an end date in the past:

```console
$ sudo usermod -e 1 cleo
$ ssh -i cleo_key cleo@localhost whoami
Your account has expired; please contact your system administrator.
Connection closed by ::1 port 22
```

We tried it with every usual method, each time with a new account:

![Which ways in remain open after each command](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/users_locks.svg)

`nologin` as the shell looks convincing, but it stops only what needs a shell. Cleo could still use the server as a tunnel into your network. The end date closes all three ways. (`usermod -e ''` opens the account again.) And none of the commands touches what is running already, not even deleting the account. So the complete goodbye has a second step:

```console
$ pgrep -l -u cleo sleep
957 sleep
$ sudo pkill -KILL -u cleo
```

Look also for cron jobs (`sudo crontab -l -u cleo`) and at passwords and keys that she knew and others still use.

Do not confuse any of this with `passwd -d`. It is the opposite of locking. It deletes the password, and with Debian's settings `su cleo` then lets everybody in without asking for one.

### Deleting, and why to wait with it

`userdel` removes the lines from the files, and with `-r` also the home directory and the mailbox. Files in other places stay. They only have a number now, and numbers are used again. Cleo has left a file in `/srv`:

```console
$ echo "salaries 2026" | sudo tee /srv/salaries.txt
salaries 2026
$ sudo chown cleo:cleo /srv/salaries.txt
$ sudo chmod 600 /srv/salaries.txt
$ sudo userdel -r cleo
userdel: cleo mail spool (/var/mail/cleo) not found
$ ls -l /srv/salaries.txt
-rw------- 1 1002 1005 14 Dec 28 09:00 /srv/salaries.txt
$ sudo useradd -m dora
$ sudo -u dora cat /srv/salaries.txt
salaries 2026
$ ls -l /srv/salaries.txt
-rw------- 1 dora dora 14 Dec 28 09:00 /srv/salaries.txt
```

(The message about the mail spool only says that Cleo had no mailbox.) Dora is new, and the salaries belong to her. That is a good reason to keep old accounts closed but not deleted for a while. Before you delete one, find its files and give them to somebody else:

```console
$ sudo find / -xdev -user dora ! -path '/home/dora*'
/srv/salaries.txt
$ sudo find / -xdev -user dora ! -path '/home/dora*' -exec chown -h ada {} +
$ ls -l /srv/salaries.txt
-rw------- 1 ada dora 14 Dec 28 09:00 /srv/salaries.txt
```

`find / -xdev -nouser` finds the files that have already lost their owner.

The same happens when you change a number. `usermod -u 2001 ben` corrects the files in his home directory, but not those elsewhere, and `groupmod -g` corrects none at all. You need this when computers share files, because over the network usually only the numbers are sent, and the same person should have the same number everywhere (see [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md)).

### Exercises

**1.** Which accounts on your computer belong to people? And which accounts have the UID 0?

<details>
<summary>Answer</summary>

`getent passwd | awk -F: '$3 >= 1000 && $3 < 60000 {print $1}'` prints the first group. `nobody` has 65534 and is left out by the upper limit. `awk -F: '$3 == 0 {print $1}' /etc/passwd` should print only `root`. A second name with this number is a second root, and unless you made it yourself, somebody has broken in.

</details>

**2.** You have forgotten the `-a` in `usermod -aG` and do not know which groups Ben had before. Is there a way to find out?

<details>
<summary>Answer</summary>

The tools keep the previous version of each file, with a dash at the end of the name. `diff /etc/group- /etc/group` shows what the last command changed. Only the last one, so look before you try to repair anything. There are also `/etc/passwd-` and `/etc/shadow-`.

</details>

**3.** Ben should be able to read the logs, and somebody suggests `ben ALL=(root) NOPASSWD: /usr/bin/cat /var/log/*.log`. What is wrong with it, and what is better?

<details>
<summary>Answer</summary>

In the arguments of a rule the `*` matches everything, also spaces and slashes. `sudo cat /var/log/a.log /etc/shadow /var/log/b.log` fits the rule and prints the hashes of all passwords. Better is a group that may read the logs without `sudo`: on Debian `adm` for the files and `systemd-journal` for the journal.

</details>

**4.** You connect a disk from another computer, and its files belong to "dora", who has never seen them. Why?

<details>
<summary>Answer</summary>

The disk contains only numbers. The files belong to the UID that their owner had on the other computer, and on yours this number is Dora's. If nobody here had it, `ls -l` would show the number itself. Nothing is wrong with the disk. `chown` them if they stay, or mount the disk read only if you just want to look.

</details>

**5.** `www-data` has the shell `/usr/sbin/nologin`. What does `sudo su - www-data` do, and how can you still check whether this user can read a file?

<details>
<summary>Answer</summary>

It prints "This account is currently not available", because the program after the login is `nologin`, and that is all it does. `sudo -u www-data cat /srv/file` works, because `sudo` starts `cat` directly and does not need the shell. This is the quickest way to test the permissions of a service.

</details>
