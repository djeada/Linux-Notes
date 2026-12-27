## LFCS (Linux Foundation Certified System Administrator)

Your first task is on a machine with Debian. The second one is on another machine, and `apt` does not exist there. Nobody has told you beforehand. This is the idea behind the LFCS: it does not ask how well you know one distribution, but whether you can find your way around on any Linux.

Like the [RHCSA](https://github.com/djeada/Linux-Notes/blob/main/notes/rhcsa.md) it is a practical exam. You get tasks and a terminal, and the result is checked. The two have a common half: users, storage, networks, services, logs. This note is about the other half, the things that the Linux Foundation asks for and Red Hat does not. There is a map of the subjects, and then a practice paper of eleven tasks with solutions that were run on two machines.

### The exam

The facts are from the [page of the exam](https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/) and the [instructions for candidates](https://docs.linuxfoundation.org/tc-docs/certification/instructions-lfcs-and-lfce), read on 27 December 2026. It takes two hours and has 17 to 20 tasks, so there are six to seven minutes for each. You need 67 % of the points. You sit at home, in a browser, and somebody watches you through the camera. It cost 445 US dollars, with a second try included if you fail, and two sessions in a simulator. The certificate is valid for two years.

Some rules are different from what you may expect:

- Every task names a host on which it has to be solved. You go there with `ssh`, and afterwards you go back. The machine where you start is called `base`, and nothing is solved on it.
- `sudo -i` gives you root everywhere.
- You must not restart `base`. This would end your exam.
- Do not block the ports 8080, 4505 and 4506 for incoming connections. They are used to look at your work. A firewall that you close completely locks out the examiner as well.
- You may use the manual pages, everything in `/usr/share`, and any package of the distribution. If you miss a tool or its documentation, install it.

You no longer choose a distribution. That was so until [May 2023](https://training.linuxfoundation.org/blog/updated-linux-foundation-certified-system-administrator-lfcs-exam/), and many texts on the internet still tell you to decide between Ubuntu and CentOS. They also list subjects that have gone, such as a mail server, a DNS zone, or a proxy for HTTP.

| Domain | Weight | Where it is in these notes |
| --- | ---: | --- |
| Operations Deployment | 25 % | [Kernel](https://github.com/djeada/Linux-Notes/blob/main/notes/kernel.md) (settings), [Processes](https://github.com/djeada/Linux-Notes/blob/main/notes/processes.md), [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md), [Cron](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md), [Package Managers](https://github.com/djeada/Linux-Notes/blob/main/notes/package_managers.md), [Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md), [Filesystems](https://github.com/djeada/Linux-Notes/blob/main/notes/file_system.md) (repair), [Virtual Machines](https://github.com/djeada/Linux-Notes/blob/main/notes/virtual_machines.md), [Containers](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md), [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md) |
| Networking | 25 % | [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md), [SSH and SCP](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md), [Firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md); bonds and load balancers below |
| Storage | 20 % | [LVM](https://github.com/djeada/Linux-Notes/blob/main/notes/logical_volume_management.md), [Filesystems](https://github.com/djeada/Linux-Notes/blob/main/notes/file_system.md), [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md), [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md), [Disk I/O](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_io_analysis.md); network block devices below |
| Essential Commands | 20 % | [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md), [Performance](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md), [Disk Usage](https://github.com/djeada/Linux-Notes/blob/main/notes/disk_usage.md), [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md) (certificates); Git below |
| Users and Groups | 10 % | [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md), [Environment](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md), [Permissions](https://github.com/djeada/Linux-Notes/blob/main/notes/permissions.md) (ACL), [LDAP](https://github.com/djeada/Linux-Notes/blob/main/notes/ldap.md); limits below |

The headings mislead a little. "Essential Commands" means Git, certificates and the search for faults, and not `ls` and `cp`.

### The paper

Two machines with Debian 13 are used, `lab` and `server`. The scripts [lfcs.sh](https://github.com/djeada/Linux-Notes/blob/main/examples/lfcs.sh) and [lfcs.server.sh](https://github.com/djeada/Linux-Notes/blob/main/examples/lfcs.server.sh) prepare two fresh ones; do not run them anywhere else.

![What the paper builds between lab and server: a repository, a load balancer, a forwarded port, a block device and a route](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/lfcs_lab.svg)

Take 75 minutes. Everything must also work after a restart of `lab`.

1. Clone the repository `/srv/git/shop.git` from `server`. Merge the branch `winter` into `main`. Rye costs 3.40 in the end. Push the result, with the tag `v1`.
2. In `~/certs`, which certificate belongs to `server.key`? Write its name to `~/match`. Which one ends within the next 30 days? Write its name to `~/soon`. Create a request for a new certificate with this key, for the names `shop.example` and `www.shop.example`, in `~/certs/new.csr`.
3. `oven.service` does not start. Find the reason and repair it. It has to run after a restart too.
4. In `~/web` there is a `Containerfile`. Build the image `bread` from it. Run it so that `http://lab:8081/` shows the directory `/srv/bread`, which the container must not change. It starts with the system.
5. `lab` forwards packets between its networks.
6. The network 10.30.0.0/24 is behind `server`. Set up the route.
7. Whoever connects to port 8088 of `lab` reaches port 8001 of `server`.
8. `http://lab/` distributes its visitors over the two copies of the shop on `server`, ports 8001 and 8002. If one of them fails, nobody notices.
9. Create the bond `bond0` from the cards `d0` and `d1`, with the address 10.40.0.1/24. One works, the other one takes over when it fails.
10. `server` offers the network block device `block`. Mount the filesystem on it at `/srv/block`.
11. `cleo` may have at most 50 processes and 200 open files. `ben` can read everything in `/srv/books`, also what comes later, but not change it. For all users who log in, the variable `EDITOR` is `nano`.

Two objectives are missing here because they need more room. Set up a virtual machine with `virsh` and make a machine ask a directory for its users; both are described step by step in [Virtual Machines](https://github.com/djeada/Linux-Notes/blob/main/notes/virtual_machines.md) and [LDAP](https://github.com/djeada/Linux-Notes/blob/main/notes/ldap.md).

### Git (1)

A Git repository is a directory together with its history. Every saved state is a *commit*, with an author, a date, a message, and the commit before it. A *branch* is a name for the newest commit of a line of work. `clone` fetches everything, not only the newest files:

```console
$ git clone -q server:/srv/git/shop.git
$ cd shop
$ git log --oneline --graph --all
* 617d96d Rye is more expensive
| * 7435670 Rye bread with nuts
| * e34b1f0 Stollen for the winter
|/
* 1e301c3 Prices of the autumn
```

The two lines of work have separated. `main` has changed the price of the rye, and so has `winter`, to another value. Git joins changes by itself if they are in different places. Here it cannot know which price is right, and asks:

```console
$ git merge origin/winter
Auto-merging prices.txt
CONFLICT (content): Merge conflict in prices.txt
Automatic merge failed; fix conflicts and then commit the result.
$ git status --short
UU prices.txt
$ cat prices.txt
<<<<<<< HEAD
rye 3.30
=======
rye 3.40
>>>>>>> origin/winter
spelt 3.90
oat 3.50
stollen 9.80
```

`UU` means changed on both sides. Between the marks you see your version and theirs. Edit the file until it looks as it should, without any marks, and then say that it is settled:

```console
$ printf 'rye 3.40\nspelt 3.90\noat 3.50\nstollen 9.80\n' > prices.txt
$ git add prices.txt
$ git commit -qm "Merge the winter prices"
$ git tag v1
$ git push -q origin main v1
$ git log --oneline --graph
*   d649a8c Merge the winter prices
|\
| * 7435670 Rye bread with nuts
| * e34b1f0 Stollen for the winter
* | 617d96d Rye is more expensive
|/
* 1e301c3 Prices of the autumn
$ cd
```

`git merge --abort` takes you back to the state before, if you get lost. A tag is not pushed by itself, you have to name it. The other commands that you should know: `git switch -c NAME` starts a branch, `git diff` shows what you have changed and not added yet, `git restore FILE` throws this away, and `git revert COMMIT` makes a new commit that undoes an old one, which is the right way if others have it already.

### Certificates (2)

A certificate contains a public key, and it belongs to the private key that has the same one inside:

```console
$ cd certs
$ openssl pkey -in server.key -pubout | sha256sum | cut -c1-16
570babd2ab34af13
$ for cert in ?.crt; do echo "$cert $(openssl x509 -in $cert -noout -pubkey | sha256sum | cut -c1-16)"; done
a.crt 9529d4c84681174c
b.crt 9bc01a7a5ce28829
c.crt 570babd2ab34af13
$ echo c.crt > ~/match
$ for cert in ?.crt; do openssl x509 -in $cert -noout -checkend $((30*86400)) > /dev/null || echo $cert; done | tee ~/soon
b.crt
$ openssl req -new -key server.key -subj /CN=shop.example -addext 'subjectAltName=DNS:shop.example,DNS:www.shop.example' -out new.csr
$ openssl req -in new.csr -noout -text | grep -A1 'Alternative Name'
                X509v3 Subject Alternative Name:
                    DNS:shop.example, DNS:www.shop.example
$ cd
```

Comparing the names would have misled you, because `a.crt` is for `shop.example` too. In older instructions, `openssl x509 -modulus` is compared. That works only for RSA.

### A service that does not start (3)

```console
$ sudo systemctl start oven; sleep 1
$ systemctl is-active oven
failed
$ sudo journalctl -u oven -o cat -n 3
oven.service: Failed at step EXEC spawning /usr/local/bin/oven: Permission denied
oven.service: Main process exited, code=exited, status=203/EXEC
oven.service: Failed with result 'exit-code'.
$ ls -l /usr/local/bin/oven
-rw-r--r-- 1 root root 120 Dec 28 09:01 /usr/local/bin/oven
```

`systemctl start` has said nothing, because for a simple service it does not wait to see what becomes of the program. So always ask afterwards. `203/EXEC` in the journal means that systemd could not even begin to run the file. Either the path is wrong, or, as here, the file is not executable.

```console
$ sudo chmod 755 /usr/local/bin/oven
$ sudo systemctl start oven; sleep 2
$ systemctl show oven -p Result -p MemoryMax
Result=oom-kill
MemoryMax=20971520
```

One mistake is repaired, and behind it is the next one. This is usual, in the exam as in life, so look again after each step. `oom-kill` says that the kernel has stopped the program because it wanted more memory than it may have. The limit is in the unit:

```console
$ sudo systemctl edit --stdin oven <<'EOF'
> [Service]
> MemoryMax=200M
> EOF
Successfully installed edited file '/etc/systemd/system/oven.service.d/override.conf'.
$ sudo systemctl enable --now oven; sleep 1
Created symlink '/etc/systemd/system/multi-user.target.wants/oven.service' → '/etc/systemd/system/oven.service'.
$ systemctl is-active oven
active
$ sudo journalctl -u oven -o cat -n 1
the oven is hot
```

(In older versions of systemd, `systemctl edit` has no `--stdin` and opens an editor.) Limits of this kind are what the objectives call "application and service specific constraints". They can be in the unit, in `limits.conf` (task 11), or in the kernel.

### A container that starts with the system (4)

```console
$ sudo podman build -q -t bread web
a38dce74d96e6a921d6a55ce0750e99ad4b5a42b1a01afda2d6c07b2e0108878
$ cat <<'EOF' | sudo tee /etc/containers/systemd/bread.container
> [Container]
> Image=localhost/bread
> PublishPort=8081:80
> Volume=/srv/bread:/www:ro
> 
> [Install]
> WantedBy=multi-user.target
> EOF
[Container]
Image=localhost/bread
PublishPort=8081:80
Volume=/srv/bread:/www:ro

[Install]
WantedBy=multi-user.target
$ sudo systemctl daemon-reload
$ sudo systemctl start bread
$ curl -s http://localhost:8081/
Bread of the day: rye
$ sudo podman ps --format '{{.Names}} {{.Image}} {{.Ports}}'
systemd-bread localhost/bread:latest 0.0.0.0:8081->80/tcp
```

Podman has no service in the background that could start containers again. systemd does it, and the file above, a *Quadlet*, tells it how: from `bread.container` it makes `bread.service`, with a container called `systemd-bread`. You will still find `podman generate systemd` in many places. It is the older way and no longer developed. You do not `enable` such a service, the section `[Install]` in the file is enough. With Docker you would write `docker run -d --restart unless-stopped ...`, and it is the service of Docker that starts the container.

On a system with SELinux, write `/srv/bread:/www:ro,Z`, or the container cannot read the directory. For a container of a normal user, the file goes to `~/.config/containers/systemd`, `systemctl --user` replaces `sudo systemctl`, and `loginctl enable-linger` keeps it running when the user is not logged in.

### Packets that pass through (5 to 7)

```console
$ echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/90-forward.conf
net.ipv4.ip_forward = 1
$ sudo sysctl -p /etc/sysctl.d/90-forward.conf
net.ipv4.ip_forward = 1
$ sudo nmcli con mod lan +ipv4.routes '10.30.0.0/24 192.168.50.20'
$ sudo nmcli con up lan > /dev/null
$ ip route get 10.30.0.5
10.30.0.5 via 192.168.50.20 dev enp0s4 src 192.168.50.10 uid 1000
    cache
$ ping -c 1 -W 2 10.30.0.5 | grep received
1 packets transmitted, 1 received, 0% packet loss, time 0ms
```

`sysctl -w` alone would change the setting for now, the file alone for later, `sysctl -p` with the file does both. It is the same with `ip route add` and `nmcli`. (On a system without NetworkManager, a route is written into the files of `netplan` or `systemd-networkd`, see [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md).)

```console
$ cat <<'EOF' | sudo tee -a /etc/nftables.conf > /dev/null
> table ip shop {
>     chain prerouting {
>         type nat hook prerouting priority dstnat;
>         tcp dport 8088 dnat to 192.168.50.20:8001
>     }
>     chain postrouting {
>         type nat hook postrouting priority srcnat;
>         ip daddr 192.168.50.20 tcp dport 8001 masquerade
>     }
> }
> EOF
$ sudo nft -c -f /etc/nftables.conf
$ sudo systemctl enable --now nftables
Created symlink '/etc/systemd/system/sysinit.target.wants/nftables.service' → '/usr/lib/systemd/system/nftables.service'.
server$ curl -s http://192.168.50.10:8088/
shop 8001, visitor 192.168.50.10
```

`dnat` gives the packet a new destination. Without the second chain it would arrive, but the answer would go directly to the visitor, who is waiting for one from `lab` and throws this one away. `masquerade` makes the packet come from `lab`, so the answer comes back the same way. The price is visible in the last line: the shop believes that `lab` itself is the visitor. You cannot test the rule on `lab` itself, because packets that a computer sends out on its own do not pass `prerouting`.

Now test task 4 once more:

```console
$ curl -s -m 3 http://localhost:8081/ || echo "no answer"
no answer
$ sudo podman network reload --all > /dev/null
$ curl -s -m 3 http://localhost:8081/
Bread of the day: rye
```

The first line of `/etc/nftables.conf` is `flush ruleset`. It has thrown away the rules that Podman had written for its container. At the next start the order is right, first `nftables` and then the container, but until then the page would be gone. This is a good reason to look at the older tasks again after each change in the network.

### A load balancer (8)

A *reverse proxy* takes the requests of the visitors and passes them on to a server behind it. If there are several servers and it chooses one each time, it is a load balancer. nginx is both:

```console
$ cat <<'EOF' | sudo tee /etc/nginx/conf.d/shop.conf > /dev/null
> upstream shop {
>     zone shop 64k;
>     server 192.168.50.20:8001;
>     server 192.168.50.20:8002;
> }
> server {
>     listen 80;
>     location / {
>         proxy_pass http://shop;
>         proxy_set_header Host $host;
>         proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
>     }
> }
> EOF
$ sudo nginx -t
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
$ sudo systemctl enable --now nginx
Synchronizing state of nginx.service with SysV service script with /usr/lib/systemd/systemd-sysv-install.
Executing: /usr/lib/systemd/systemd-sysv-install enable nginx
Created symlink '/etc/systemd/system/multi-user.target.wants/nginx.service' → '/usr/lib/systemd/system/nginx.service'.
$ for i in 1 2 3 4; do curl -s http://lab/; done
shop 8001, visitor 192.168.50.10
shop 8002, visitor 192.168.50.10
shop 8001, visitor 192.168.50.10
shop 8002, visitor 192.168.50.10
```

They take turns. (The visitor really is `lab` this time.) The two lines with `proxy_set_header` are easy to forget. Without them, the shop believes that all visitors come from `lab`. Now one copy fails:

```console
server$ sudo systemctl stop shop@8001
$ for i in 1 2 3 4; do curl -s -o /dev/null -w '%{http_code} ' http://lab/; done
200 200 200 200
server$ sudo systemctl start shop@8001
```

nginx notices that nobody answers at 8001, asks the other one, and leaves the first one alone for ten seconds. Then it tries again. Here are ten requests per second for 40 seconds, with one copy stopped after 10 and started again after 20:

![Requests over time: both copies answer in turns, after the stop only one, and shortly after the return both again. No request fails](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/lfcs_balance.svg)

400 requests, and not one of them failed. None took longer than 10 milliseconds, not even the one that found the first copy dead, because a computer that refuses a connection does so at once. When the first copy came back, it had to wait for the end of the ten seconds. Here that was soon; at worst it would have been idle for that long.

This works for a server that is gone. One that is there and answers with nonsense, or after a minute, is still used. For that, look at `proxy_next_upstream` and `proxy_read_timeout`.

### Two cards that work as one (9)

```console
$ sudo nmcli con add type bond ifname bond0 con-name bond0 bond.options mode=active-backup,miimon=100 ip4 10.40.0.1/24
Connection 'bond0' (3c674852-22f6-4bc4-950e-3cc12fecdb69) successfully added.
$ sudo nmcli con add type dummy ifname d0 con-name d0 master bond0
Connection 'd0' (66ad72b7-16d6-4196-abef-0b4d1c6e8421) successfully added.
$ sudo nmcli con add type dummy ifname d1 con-name d1 master bond0
Connection 'd1' (83daf7a0-638b-4f69-81d8-1783533d77b0) successfully added.
$ sudo nmcli con up d0 > /dev/null
$ sudo nmcli con up d1 > /dev/null
$ sleep 1
$ ip -4 -br addr show bond0
bond0            UP             10.40.0.1/24
$ grep -E 'Mode|Active' /proc/net/bonding/bond0
Bonding Mode: fault-tolerance (active-backup)
Currently Active Slave: d0
$ sudo ip link set d0 down
$ sleep 1
$ grep Active /proc/net/bonding/bond0
Currently Active Slave: d1
```

(`d0` and `d1` are only simulated cards here. With real ones, the type is `ethernet`.) `miimon=100` looks at the cable every 100 milliseconds; without it, a bond may never notice that a card is dead. The mode `active-backup` works with every switch. `802.3ad` uses both cards at the same time, but the switch has to be set up for it.

A *bridge* is built in the same way, with `type bridge`. It is something different, though. A bond makes one connection out of several cards, a bridge connects several networks like a switch. You need it to put virtual machines into the same network as their host.

### A disk from the network (10)

NFS shares files. A *network block device* (NBD) shares a disk: `lab` gets the blocks and brings its own filesystem. So only one machine at a time may mount it, or it is destroyed.

```console
$ echo 'nbd0 server block' | sudo tee -a /etc/nbdtab
nbd0 server block
$ echo nbd | sudo tee /etc/modules-load.d/nbd.conf
nbd
$ sudo modprobe nbd
$ sudo systemctl enable -q --now nbd@nbd0
$ sleep 1
$ lsblk -f /dev/nbd0
NAME FSTYPE FSVER LABEL UUID                                 FSAVAIL FSUSE% MOUNTPOINTS
nbd0 ext4   1.0   BLOCK f4104a50-f788-4c25-9168-67f2ee5b0287
$ sudo mkdir /srv/block
$ echo '/dev/nbd0 /srv/block ext4 _netdev,nofail,x-systemd.requires=nbd@nbd0.service 0 0' | sudo tee -a /etc/fstab
/dev/nbd0 /srv/block ext4 _netdev,nofail,x-systemd.requires=nbd@nbd0.service 0 0
$ sudo systemctl daemon-reload
$ sudo mount /srv/block
$ findmnt /srv/block
TARGET     SOURCE    FSTYPE OPTIONS
/srv/block /dev/nbd0 ext4   rw,relatime
```

The line in `/etc/fstab` says three things that a local disk does not need: wait for the network, start anyway if it is missing, and connect the device first. *iSCSI* does the same job in large companies; there, look at `iscsiadm`.

### Limits, rights, environment (11)

```console
$ printf 'cleo hard nproc 50\ncleo hard nofile 200\n' | sudo tee /etc/security/limits.d/cleo.conf
cleo hard nproc 50
cleo hard nofile 200
$ sudo su - cleo -c 'ulimit -u; ulimit -n'
50
200
$ sudo setfacl -R -m u:ben:rX,d:u:ben:rX /srv/books
$ echo "Income: 640" | sudo tee /srv/books/january.txt > /dev/null
$ sudo -u ben cat /srv/books/january.txt
Income: 640
$ echo 'export EDITOR=nano' | sudo tee /etc/profile.d/editor.sh
export EDITOR=nano
$ sudo su - ben -c 'echo $EDITOR'
nano
```

The limits are set at the login, by PAM, so they hold for new sessions and not for the one that is open. They do *not* hold for services, which have never logged in. For those the unit has `LimitNPROC=` and `LimitNOFILE=`. The entry with `d:` in the ACL is for files that come later.

### The restart

```console
$ cat > check <<'EOF'
> t() { if eval "$2" > /dev/null 2>&1; then echo "ok    $1"; else echo "NO    $1"; fi; }
> t "1  git"         'git -C shop fetch && git ls-remote --tags server:/srv/git/shop.git | grep v1 && git ls-remote server:/srv/git/shop.git main | grep "$(git -C shop rev-parse HEAD)" && grep "rye 3.40" shop/prices.txt'
> t "2  certs"       'grep -x c.crt match && grep -x b.crt soon && openssl req -in certs/new.csr -noout -text | grep www.shop.example'
> t "3  service"     'systemctl is-active oven'
> t "4  container"   'curl -sf http://localhost:8081/ | grep rye'
> t "5  forwarding"  '[ "$(cat /proc/sys/net/ipv4/ip_forward)" = 1 ]'
> t "6  route"       'ping -c 1 -W 2 10.30.0.5'
> t "7  port"        'ssh server curl -sf -m 3 http://192.168.50.10:8088/ | grep 8001'
> t "8  balancer"    '[ "$(for i in 1 2 3 4; do curl -s http://lab/; done | cut -c1-9 | sort -u | wc -l)" = 2 ]'
> t "9  bond"        'ip addr show bond0 | grep 10.40.0.1 && grep "Slave Interface: d1" /proc/net/bonding/bond0'
> t "10 disk"        'findmnt /srv/block'
> t "11 limits"      '[ "$(sudo su - cleo -c "ulimit -n")" = 200 ] && ! sudo -u ben tee -a /srv/books/january.txt < /dev/null && sudo su - ben -c "env" | grep EDITOR=nano'
> EOF
$ sudo reboot
$ systemctl is-system-running --wait
running
$ bash check
ok    1  git
ok    2  certs
ok    3  service
ok    4  container
ok    5  forwarding
ok    6  route
ok    7  port
ok    8  balancer
ok    9  bond
ok    10 disk
ok    11 limits
```

Eleven times "ok". Every one of them could have been a "NO" after one small omission: a route that was added with `ip route add` only, a container without the section `[Install]`, a service that was started and not enabled. And the page of the container is back without any `network reload`.

If this was easy, take the [RHCSA paper](https://github.com/djeada/Linux-Notes/blob/main/notes/rhcsa.md) next, and do it on Debian instead of AlmaLinux. Most tasks can stay as they are, and the names are different: `apt` for `dnf`, `apache2` for `httpd`, `cron` for `crond`, `update-grub` for `grub2-mkconfig`, AppArmor instead of SELinux. That is the best preparation for an exam that does not tell you where you will land.

| | Debian, Ubuntu | RHEL, AlmaLinux, Fedora |
| --- | --- | --- |
| install, search | `apt install`, `apt search` | `dnf install`, `dnf search` |
| which package has this file? | `dpkg -S`, `apt-file search` | `rpm -qf`, `dnf provides` |
| web server Apache | `apache2`, `/etc/apache2` | `httpd`, `/etc/httpd` |
| firewall program | `ufw` or `nft` | `firewall-cmd` |
| network settings | `netplan` (Ubuntu), `/etc/network/interfaces`, NetworkManager | NetworkManager, `nmcli` |
| usual filesystem | ext4 | XFS |
| additional access control | AppArmor | SELinux |
| administrators are in the group | `sudo` | `wheel` |
| log files | the journal, `/var/log/syslog` with `rsyslog` | the journal, `/var/log/messages` |

### Exercises

**1.** After a merge you find a line `<<<<<<< HEAD` in a file on the web server. What has happened, and how do you repair it without rewriting the history?

<details>
<summary>Answer</summary>

Somebody has added and committed the file without removing the marks. Git does not check this. Correct the file and make a new commit. `git diff --cached --check` finds forgotten marks before the commit. Make it a habit, or put it into a hook.

</details>

**2.** Change task 8 so that `8002` gets a visitor only if `8001` does not answer.

<details>
<summary>Answer</summary>

Write `server 192.168.50.20:8002 backup;`. This is right if the second machine is weaker, or if both write to the same database and only one may do so. Then `sudo nginx -t` and `sudo systemctl reload nginx`, which changes the settings without losing a connection.

</details>

**3.** You are on a machine of the exam, and the first command `apt install acl` says "command not found". What do you do next?

<details>
<summary>Answer</summary>

Look where you are: `cat /etc/os-release`. The line `ID_LIKE` names the family. With `rhel` or `fedora` it is `dnf`, with `suse` it is `zypper`. Then ask it for the command and not for the name of the package, which may be different: `dnf provides '*/setfacl'`.

</details>

**4.** The service `oven` opens many files and complains "Too many open files". You write `* hard nofile 65536` into `/etc/security/limits.conf` and restart the service. Nothing changes. Why?

<details>
<summary>Answer</summary>

This file is read by PAM when a user logs in, and a service of systemd does not log in. The unit needs `LimitNOFILE=65536`, and after `systemctl daemon-reload` and a restart, `cat /proc/PID/limits` shows whether it has arrived. More in [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md).

</details>
