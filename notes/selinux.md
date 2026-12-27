## SELinux

Ada has written a web page in her home directory. She moves it to `/srv/shop`, tells nginx where it is, and checks the permissions: everybody may read it. The browser says "403 Forbidden".

On Debian this would have worked. On Fedora, Red Hat Enterprise Linux and their relatives there is a second guard at the door. The first answer on the internet is to send him home with `setenforce 0`. But he has seen something that is really there. In this note we find out what it is and repair it with one rule. Then we do the experiment that shows why he is worth his place: a web server that runs as root and has been told to publish the whole disk, and still does not hand out the passwords.

### The second guard

With the normal [permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md), the owner of a file decides who may use it, and a program may do everything that its user may do. So if somebody breaks into a program that runs as root, he has the whole computer. Nothing in the permissions says that a web server has no business in `/etc/shadow`.

SELinux (Security-Enhanced Linux) is a part of the kernel that knows rules of this kind. They do not come from the owners of the files. They come from a *policy* that is delivered with the distribution. The policy does not ask "who is the user?" but "what kind of program is this, and what kind of file?" Both guards must agree. SELinux can only take away what the permissions allow, and never add anything. (Textbooks call the first system *discretionary access control*, DAC, because the owner decides at his discretion, and the second one *mandatory access control*, MAC.)

![A request passes two checks: the permissions, which ask for user nginx and the mode, and the policy, which asks for httpd_t and the type of the file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/selinux_decision.svg)

To know the kind of a thing, the kernel needs a label on it. Many commands show the labels with the option `-Z`:

```console
$ getenforce
Enforcing
$ ls -Z /etc/shadow /usr/sbin/nginx
    system_u:object_r:shadow_t:s0 /etc/shadow
system_u:object_r:httpd_exec_t:s0 /usr/sbin/nginx
$ ps -eZ | grep -E 'crond|sshd'
system_u:system_r:sshd_t:s0-s0:c0.c1023 760 ?    00:00:00 sshd
system_u:system_r:crond_t:s0-s0:c0.c1023 792 ?   00:00:00 crond
system_u:system_r:sshd_session_t:s0-s0:c0.c1023 1130 ? 00:00:00 sshd-session
unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023 1133 ? 00:00:00 sshd-session
$ id -Z
unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023
```

`Enforcing` says that the second guard is on duty. A label, officially called a *context*, has four parts: a user, a role, a type and a level. For everyday work you need only the third, which ends in `_t`. The type of a running program is also called its *domain*. A rule then says, for example, that the domain `httpd_t` may read files of the type `httpd_sys_content_t`. (`sesearch` and `seinfo` are in the package `setools-console`.)

```console
$ sesearch --allow -s httpd_t -t httpd_sys_content_t -c file -p read | head -n 1
allow httpd_t httpd_content_type:file { getattr ioctl lock map open read };
$ seinfo | grep -E 'Types|Allow:'
  Types:              5159    Attributes:          254
  Allow:             65269    Neverallow:            0
```

`httpd_content_type` in this rule is a group of types, and ours is in it. The policy of this machine has 5159 types and more than 65 000 such rules. The domain is called `httpd_t` after the Apache server, but nginx runs in it too. What no rule allows is forbidden.

Not every program is watched so closely. The usual policy is called *targeted*. It has domains for the services, the programs that the system starts and that talk to the network. What you start yourself after the login runs as `unconfined_t`, and SELinux allows it nearly everything. (There is also `mls`, a much stricter policy, in which documents and people have levels of secrecy. It was made for places such as the military.)

### Why is the page forbidden?

We repeat what Ada did:

```console
$ mkdir shop
$ echo "Fresh bread, 2 euros" > shop/index.html
$ sudo mv shop /srv/shop
$ sudo systemctl start nginx
$ curl -s http://shop/ | head -n 2
<html>
<head><title>403 Forbidden</title></head>
$ sudo tail -n 1 /var/log/nginx/error.log
2026/12/28 09:00:08 [error] 1195#1195: *1 open() "/srv/shop/index.html" failed (13: Permission denied), client: 127.0.0.1, server: shop, request: "GET / HTTP/1.1", host: "shop"
$ sudo -u nginx cat /srv/shop/index.html
Fresh bread, 2 euros
```

nginx reports error 13, "Permission denied". But the *user* `nginx` can read the file, as the last line proves. When these two answers contradict each other, think of SELinux. Every refusal is written to `/var/log/audit/audit.log`, and `ausearch` finds it there. (`-ts recent` means the last ten minutes, and there are also `today` and `boot`. `fold` only breaks the long line.)

```console
$ sudo ausearch -m avc -ts recent | grep -o 'avc:.*' | tail -n 1 | fold -s -w 100
avc:  denied  { read } for  pid=1195 comm="nginx" name="index.html" dev="vda4" ino=8449584
scontext=system_u:system_r:httpd_t:s0 tcontext=unconfined_u:object_r:user_home_t:s0 tclass=file
permissive=0
```

This is the most important line of the whole topic, and it reads like a sentence. `denied { read }`: reading was refused. `comm="nginx"`: to this program. `scontext`, the source, is the label of the program, with the type `httpd_t`. `tcontext`, the target, is the label of the thing that it wanted, `user_home_t`. `tclass=file`: the thing is a file. (AVC is the *access vector cache*, where the kernel keeps its decisions.)

So a web server wanted to read a file from somebody's home directory. But the file is in `/srv`!

```console
$ ls -Z /srv/shop
unconfined_u:object_r:user_home_t:s0 index.html
$ matchpathcon /srv/shop/index.html /var/www/html/index.html
/srv/shop/index.html    system_u:object_r:var_t:s0
/var/www/html/index.html        system_u:object_r:httpd_sys_content_t:s0
```

The label was made in Ada's home directory, where every new file becomes `user_home_t`. `mv` only gave the file a new name and left the rest as it was, the label included. A copy would have been a new file with a label that fits the new place. This is why the same steps work on one day, with `cp`, and fail on another, with `mv`.

### Rules for paths, labels on files

`matchpathcon` has just told us which labels *belong* to these two places. This list of paths is something other than the labels on the files, and most confusion about SELinux comes from mixing up the two:

![The list of path rules on the left, the label on the file in the middle, the kernel on the right; restorecon copies from the list to the file, chcon writes to the file directly, and the kernel looks only at the file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/selinux_labels.svg)

The kernel looks only at the label on the file. It does not know the list. The list is for tools, and above all for `restorecon`, which gives files the label that belongs to their path:

```console
$ sudo restorecon -Rv /srv/shop
Relabeled /srv/shop from unconfined_u:object_r:user_home_t:s0 to unconfined_u:object_r:var_t:s0
Relabeled /srv/shop/index.html from unconfined_u:object_r:user_home_t:s0 to unconfined_u:object_r:var_t:s0
$ curl -s http://shop/ | head -n 2
<html>
<head><title>403 Forbidden</title></head>
```

In `/srv` this does not help yet, as `var_t` is a general type that the web server may not read either. (In `/var/www` we would be done now. If you put web pages there, `restorecon` is all you ever need.) We must add our own directory to the list, and then apply the list:

```console
$ sudo semanage fcontext -a -t httpd_sys_content_t '/srv/shop(/.*)?'
$ ls -Zd /srv/shop
unconfined_u:object_r:var_t:s0 /srv/shop
$ sudo restorecon -Rv /srv/shop
Relabeled /srv/shop from unconfined_u:object_r:var_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
Relabeled /srv/shop/index.html from unconfined_u:object_r:var_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
$ curl -s http://shop/
Fresh bread, 2 euros
```

The path is a regular expression for the whole path: the directory itself, and optionally a slash and anything after it. The first command has not changed a single file, as you see in the second. People often stop there and wonder.

You will also find `chcon`, which writes a label directly on the file. It works at once, and it is gone as soon as somebody runs `restorecon`, or the system is labelled anew:

```console
$ sudo mkdir /srv/news
$ sudo chcon -t httpd_sys_content_t /srv/news
$ ls -Zd /srv/news
unconfined_u:object_r:httpd_sys_content_t:s0 /srv/news
$ sudo restorecon -v /srv/news
Relabeled /srv/news from unconfined_u:object_r:httpd_sys_content_t:s0 to unconfined_u:object_r:var_t:s0
```

So `chcon` is for a quick test, and `semanage fcontext` for the solution. `sudo semanage fcontext -l -C` lists the rules that you have added yourself. And if a directory should be writable for the web server, for uploads for example, the type is `httpd_sys_rw_content_t`.

### What is it good for?

That was a lot of work for a page about bread. Now we make two bad mistakes. The web server runs as root, and through a slip in the configuration it serves the whole disk:

```console
$ sudo sed -i 's/^user nginx;/user root;/' /etc/nginx/nginx.conf
$ echo 'server { listen 81; root /; }' | sudo tee /etc/nginx/conf.d/mistake.conf
server { listen 81; root /; }
$ sudo systemctl restart nginx
$ ps -C nginx -o user,label,args
USER     LABEL                           COMMAND
root     system_u:system_r:httpd_t:s0    nginx: master process /usr/sbin/nginx
root     system_u:system_r:httpd_t:s0    nginx: worker process
root     system_u:system_r:httpd_t:s0    nginx: worker process
$ get() { for f; do curl -s -o /dev/null -w "%{http_code} $f\n" localhost:81$f; done; }
$ get /etc/hosts /etc/shadow /etc/ssh/ssh_host_ed25519_key /home/ada/.bashrc /var/log/messages
200 /etc/hosts
403 /etc/shadow
403 /etc/ssh/ssh_host_ed25519_key
403 /home/ada/.bashrc
403 /var/log/messages
```

Root may read all of these files. Without the second guard, the hashes of all passwords and the private key of the server would now be public. The type `httpd_t` stops it. To see the difference, we send the guard away for a moment:

```console
$ sudo setenforce 0
$ get /etc/hosts /etc/shadow /etc/ssh/ssh_host_ed25519_key /home/ada/.bashrc /var/log/messages
200 /etc/hosts
200 /etc/shadow
200 /etc/ssh/ssh_host_ed25519_key
200 /home/ada/.bashrc
200 /var/log/messages
$ sudo setenforce 1
$ sudo rm /etc/nginx/conf.d/mistake.conf
$ sudo sed -i 's/^user root;/user nginx;/' /etc/nginx/nginx.conf
$ sudo systemctl restart nginx
```

This is the price of `setenforce 0` for a page about bread. We then asked the kernel the same question for all 30 599 files of the machine, and for several services, as if each of them ran as root. 1351 of the files are private, that is, their permissions keep out other users:

![Without SELinux root can read 1351 private files and change all 30 599; as nginx it can read 36 and change 2](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/selinux_reach.svg)

An intruder in a web server with the rights of root could read 36 of the private files, `/etc/sudoers` among them, but no password and no key. Of all 30 599 files he could change two, the logs of nginx. Be clear about the limits, too. SELinux does not prevent the break-in, and it does not protect the data of the web server from the web server. Whoever has taken over nginx can read everything that is labelled as web content. And programs that you start yourself are not confined at all.

### Switches

Some things are right on one server and suspicious on another. Our shop has a second program, on port 5000, that knows how much bread is left, and nginx should pass on the questions for `/api/` to it:

```console
$ curl -s http://localhost:5000/stock
{"bread": 12, "cake": 3}
$ curl -s http://shop/api/stock | head -n 2
<html>
<head><title>502 Bad Gateway</title></head>
$ sudo ausearch -m avc -ts recent | grep -o 'avc:.*' | tail -n 1 | fold -s -w 100
avc:  denied  { name_connect } for  pid=1333 comm="nginx" dest=5000
scontext=system_u:system_r:httpd_t:s0 tcontext=system_u:object_r:commplex_main_port_t:s0
tclass=tcp_socket permissive=0
```

`name_connect` means opening a connection to another program. Most web servers never have to do it, and an intruder would like to do it very much. So it is off, but there is a switch, called a *boolean*. `audit2why` explains a refusal and knows the switches:

```console
$ sudo ausearch -m avc -ts recent | tail -n 1 | audit2why
type=AVC msg=audit(1798448409.567:310): avc:  denied  { name_connect } for  pid=1329 comm="nginx" dest=5000 scontext=system_u:system_r:httpd_t:s0 tcontext=system_u:object_r:commplex_main_port_t:s0 tclass=tcp_socket permissive=0

        Was caused by:
        The boolean httpd_can_network_connect was set incorrectly.
        Description:
        Allow httpd to can network connect

        Allow access by executing:
        # setsebool -P httpd_can_network_connect 1
$ sudo setsebool -P httpd_can_network_connect on
$ curl -s http://shop/api/stock
{"bread": 12, "cake": 3}
```

`-P` means *permanent*. Without it the switch goes back at the next start. `getsebool -a` lists all of them, and `semanage boolean -l` also gives an explanation, the present state and the permanent one:

```console
$ getsebool -a | wc -l
352
$ sudo semanage boolean -l | grep -E 'httpd_(can_network_connect_db|enable_homedirs|use_nfs) '
httpd_can_network_connect_db   (off  ,  off)  Allow httpd to can network connect db
httpd_enable_homedirs          (off  ,  off)  Allow httpd to enable homedirs
httpd_use_nfs                  (off  ,  off)  Allow httpd to use nfs
```

Take the narrowest one that is enough. If the web server only talks to a database, `httpd_can_network_connect_db` allows this and nothing else.

### Ports

Ports have types too. nginx should also listen on port 8085:

```console
$ sudo sed -i 's/listen 80;/listen 80; listen 8085;/' /etc/nginx/conf.d/shop.conf
$ sudo systemctl restart nginx
Job for nginx.service failed because the control process exited with error code.
See "systemctl status nginx.service" and "journalctl -xeu nginx.service" for details.
$ sudo journalctl -u nginx -o cat | grep emerg | tail -n 1
nginx: [emerg] bind() to 0.0.0.0:8085 failed (13: Permission denied)
$ sudo semanage port -l | grep -w http_port_t
http_port_t                    tcp      80, 81, 443, 488, 8008, 8009, 8443, 9000
http_port_t                    udp      80, 443
```

A web server may use the ports in this list, and 8085 is not among them. The denial in the log is `{ name_bind }`. This time do not follow the advice of the tool. Look at what `audit2why` says:

```console
$ sudo ausearch -m avc -ts recent | grep name_bind | tail -n 1 | audit2why
type=AVC msg=audit(1798448410.276:353): avc:  denied  { name_bind } for  pid=1385 comm="nginx" src=8085 scontext=system_u:system_r:httpd_t:s0 tcontext=system_u:object_r:unreserved_port_t:s0 tclass=tcp_socket permissive=0

        Was caused by:
        The boolean nis_enabled was set incorrectly.
        Description:
        Allow nis to enabled

        Allow access by executing:
        # setsebool -P nis_enabled 1
```

NIS is a very old system for user accounts. Its switch would solve the problem, because it allows more than 500 domains to listen on nearly any port. The tool finds *some* way to allow the access, and not a sensible one. The right way is to give the port the right type:

```console
$ sudo semanage port -a -t http_port_t -p tcp 8085
$ sudo systemctl restart nginx
$ curl -s http://shop:8085/
Fresh bread, 2 euros
```

If a port belongs to another type already, such as 8081, take `-m` (modify) in place of `-a` (add). A second port for [SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md) needs the type `ssh_port_t`.

### Your own rule, as the last choice

The bakery writes a line into `/var/log/bakery` every day, and the web server should show it under `/today`. You know the beginning by now:

```console
$ curl -s http://shop/today | head -n 2
<html>
<head><title>403 Forbidden</title></head>
$ sudo ausearch -m avc -ts recent | grep -o 'avc:.*' | tail -n 1 | fold -s -w 100
avc:  denied  { read } for  pid=1433 comm="nginx" name="bakery" dev="vda4" ino=8449581
scontext=system_u:system_r:httpd_t:s0 tcontext=unconfined_u:object_r:var_log_t:s0 tclass=file
permissive=0
```

The internet has a recipe for this. `audit2allow` makes a rule from the denial, and `semodule` installs it:

```console
$ sudo ausearch -m avc -ts recent | tail -n 1 | audit2allow -M bakery
******************** IMPORTANT ***********************
To make this policy package active, execute:

semodule -i bakery.pp
$ cat bakery.te
module bakery 1.0;

require {
        type var_log_t;
        type httpd_t;
        class file read;
}

#============= httpd_t ==============
allow httpd_t var_log_t:file read;
```

Read the last line before you go on. It does not say "the file `/var/log/bakery`", because the policy knows only types. It says that the web server may read *every* file of the type `var_log_t`, and among them are all the messages of the system:

```console
$ sudo find /var/log -type f -context '*:var_log_t:*' | head -n 5
/var/log/messages
/var/log/secure
/var/log/spooler
/var/log/bakery
```

There is a better question than "how do I allow it?", namely "why does this file have this type?" It is not a log for the administrator but content for the web. So it gets its own rule for the path, as before. Then nothing else is opened:

```console
$ sudo semanage fcontext -a -t httpd_sys_content_t /var/log/bakery
$ sudo restorecon -v /var/log/bakery
Relabeled /var/log/bakery from unconfined_u:object_r:var_log_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
$ curl -s http://shop/today
today: 12 loaves
```

A module of your own is right for a program that has a domain but for which nobody has thought of your case, and only after you have read every line of the `.te` file. Then install it with `sudo semodule -i bakery.pp`, and remove it with `sudo semodule -r bakery`. If you do it, there is another surprise. In enforcing mode a program stops at the first refusal, so you get a rule for `read`, then after the next attempt one for `open`, and so on. To see everything in one go, make only this domain *permissive* for a while. Everything is allowed to it then, and everything that would have been refused is still written down:

```console
$ sudo semanage permissive -a httpd_t
$ sudo semanage permissive -d httpd_t > /dev/null
```

(The second line ends it.) All other domains stay under control, which is much better than `setenforce 0`.

### Enforcing, permissive, disabled

`sestatus` shows the two places where the mode is kept:

```console
$ sudo setenforce 0
$ sestatus | grep -i mode
Current mode:                   permissive
Mode from config file:          enforcing
$ sudo setenforce 1
```

`setenforce` changes the running system until the next start. The file `/etc/selinux/config` decides what happens then, with `SELINUX=enforcing`, `permissive` or `disabled`. In permissive mode nothing is refused, but the refusals are logged, with `permissive=1` at the end of the line. That is good for one hour of searching and bad as a permanent state.

`disabled` is a decision with a long tail. While SELinux is off, new files get no labels. When you switch it on again, services cannot read their own files, and the system may not even start. Therefore the whole disk has to be labelled anew. This command prepares it for the next start, which can take minutes on a large disk:

```bash
sudo fixfiles -F onboot && sudo reboot
```

(The older form is `sudo touch /.autorelabel`. In [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md) we needed it after a rescue.) Go through permissive mode first, look at what the log says, and only then set `enforcing`. And since RHEL 9, `SELINUX=disabled` in the file does not switch SELinux off completely. The kernel starts it without a policy. To get rid of it for good, the kernel needs the parameter `selinux=0`. `setenforce 1` cannot bring it back from there without a restart.

### From the refusal to the repair

When a service gets "Permission denied", check the normal permissions first, all the way down the path with `namei -l`. SELinux is only asked if they have said yes. Then look for the denial with `ausearch -m avc -ts recent`, and compare:

| The denial says | It probably means | Repair |
| --- | --- | --- |
| `tcontext` with `user_home_t` or `tmp_t`, but the file is elsewhere | the file was moved with `mv` | `restorecon -Rv PATH` |
| `tcontext` with `var_t` or `default_t` | a directory that the policy does not know | `semanage fcontext -a`, then `restorecon` |
| `unlabeled_t` | SELinux was off for a time | label everything anew |
| `name_connect` | the service wants to call another one | `setsebool -P` |
| `name_bind` | an unusual port | `semanage port -a` or `-m` |
| something that the service has no reason to do | perhaps an intruder | find out before you allow anything |

Files that a container is supposed to use need the type `container_file_t`. The option `:Z` of `podman` and `docker` sets it, see [Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md). There the fourth part of the label is also used. Each container gets its own pair of numbers such as `c12,c345`, and so one container cannot read the files of another although both have the same type.

If a service fails and there is no denial at all, three things are possible. It is not SELinux. You check that quickly by trying again after `setenforce 0`, and switching back at once. Or the audit service is not running, and then the messages are in `journalctl -k`. Or the policy contains a `dontaudit` rule, which refuses silently, because the case is common and harmless. `sudo semodule -DB` makes these visible, and `sudo semodule -B` hides them again. A friendlier version of all messages comes from `sealert -a /var/log/audit/audit.log` in the package `setroubleshoot-server`. Read its suggestions as critically as those of `audit2why`.

Debian and Ubuntu use another system for the same purpose, AppArmor. It has no labels. A profile for each program lists the paths that it may use. That is easier to read, and it does not notice when a file has been moved.

### Exercises

**1.** You copy your web pages with `cp -a site /srv/shop/`, and the web server cannot read them. A colleague does the same with `cp -r` and has no problem. Why?

<details>
<summary>Answer</summary>

`-a` keeps everything, including the label, so the files stay `user_home_t`. `cp -r` makes new files, and new files usually take their type from the directory in which they are created. `restorecon -Rv /srv/shop` repairs the first case. `mv -Z` and `cp -Z` set the right label while moving or copying.

</details>

**2.** You want `sshd` to listen on port 2222 on AlmaLinux. `sshd -t` finds no mistake, and the service starts, but nobody can connect to the port. Where do you look, and what do you change?

<details>
<summary>Answer</summary>

```console
$ printf 'Port 22\nPort 2222\n' | sudo tee /etc/ssh/sshd_config.d/port.conf
Port 22
Port 2222
$ sudo systemctl restart sshd
$ sudo journalctl -u sshd -o cat | grep 2222 | tail -n 1
error: Bind to port 2222 on :: failed: Permission denied.
$ sudo semanage port -a -t ssh_port_t -p tcp 2222
$ sudo systemctl restart sshd
$ ss -tln | grep -c 2222
2
```

The log of the service says that it could not bind to the port, and `ausearch` shows `name_bind`. It is easy to miss, because `sshd` goes on with the port that did work. The firewall must allow the port as well, see [Ports](https://github.com/djeada/Linux-Notes/blob/main/notes/ports.md).

</details>

**3.** You write a script `/home/ada/scripts/backup.sh` and a systemd service that starts it. By hand it works. The service fails with `status=203/EXEC`, although the script is executable. What is the reason, and which two repairs are there?

<details>
<summary>Answer</summary>

The service is started by systemd, in the domain `init_t`, and that may not execute files of the type `user_home_t`. The denial says `{ execute }`. The better repair is to move the script to where programs belong: `sudo install -m 755 backup.sh /usr/local/bin/`. Files there have the type `bin_t`. The other one is a rule with `semanage fcontext -a -t bin_t` for this path. By hand it worked because your shell is not confined.

</details>

**4.** A denial says `scontext=...:httpd_t:s0 tcontext=...:shadow_t:s0 tclass=file { read }`. `audit2allow` turns it into a rule without complaint. What do you do?

<details>
<summary>Answer</summary>

Not install it. No web server has a reason to read `/etc/shadow`. Either an application on it is badly made and wants to check passwords itself (it should ask PAM), or somebody is trying to get at the passwords through it. Look at the time of the denial and at the access log of the web server for the same second.

</details>

**5.** `sudo semanage export` prints a list of short lines. Try it after the examples of this note. What could you use it for?

<details>
<summary>Answer</summary>

It prints all your own changes, path rules, ports and booleans, in a form that `semanage import` can read. You can set up a second server in the same way with it, or keep the file in version control. It is also the quickest answer to the question "what have we changed on this machine?"

</details>
