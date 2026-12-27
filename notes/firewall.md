## Firewalls

A server in an office does three jobs. It shows a web page to everybody, it keeps a database that only one computer needs, and it lets the administrator in over SSH. But the network knows nothing about these intentions. Whoever can reach the server can knock at every door:

```console
$ curl -sS http://server/
Fresh bread, 2 euros
$ curl -sS http://server:5432/
all our customers
```

The second door leads to the customers, and it is open to the whole building.

A *firewall* is a list of rules in the kernel. The kernel holds every packet against the list, from top to bottom, and the first rule that decides wins: let it in, or throw it away. What remains is to know where the list is placed, what happens when no rule fits, how the kernel remembers connections, and how you avoid throwing yourself out.

One thing comes before all rules. A program that you do not need should not run, and one that is only used on the same machine should listen on 127.0.0.1, see [Ports](https://github.com/djeada/Linux-Notes/blob/main/notes/ports.md). The firewall is for what is left.

The part of the kernel that does the work is called *nftables*, and its command is `nft`. You will also meet `ufw` on Ubuntu, `firewalld` on Red Hat's family, and the older `iptables`. They are different ways to write the same list. We learn how it works with `nft` and then look at the others. In the examples, `server$` is the server, and `$` is the computer `lab` with the address 192.168.50.10, the one that may use the database. `lab` also has a second address, 192.168.50.11, so that it can play a stranger.

### The first list

The rules are in a file. Debian and Ubuntu use `/etc/nftables.conf`, Red Hat's family `/etc/sysconfig/nftables.conf`.

```console
server$ cat <<'EOF' | sudo tee /etc/nftables.conf > /dev/null
> #!/usr/sbin/nft -f
> flush ruleset
> 
> table inet filter {
>     chain input {
>         type filter hook input priority filter; policy drop;
> 
>         ct state established,related accept
>         iifname "lo" accept
>         meta l4proto { icmp, ipv6-icmp } accept
>         tcp dport { 22, 80 } accept
>         ip saddr 192.168.50.10 tcp dport 5432 accept
>     }
> }
> EOF
server$ sudo nft -c -f /etc/nftables.conf && sudo nft -f /etc/nftables.conf
```

`nft -f` loads the file, all of it or, if there is an error, nothing. With `-c` it only checks. Now both addresses of `lab` try the doors:

```console
$ nc -zvw 2 server 80
Connection to server (192.168.50.20) 80 port [tcp/http] succeeded!
$ nc -zvw 2 server 5432
Connection to server (192.168.50.20) 5432 port [tcp/postgresql] succeeded!
$ nc -zvw 2 -s 192.168.50.11 server 80
Connection to server (192.168.50.20) 80 port [tcp/http] succeeded!
$ nc -zvw 2 -s 192.168.50.11 server 5432
nc: connect to server (192.168.50.20) port 5432 (tcp) timed out: Operation now in progress
```

The stranger sees the web page but not the database. Let us read the file from the outside to the inside.

A *table* is a box for rules, and `inet` says that they are for IPv4 and IPv6 together. That matters. A list for IPv4 alone leaves the side door of IPv6 open. A *chain* is a list, and the line `type filter hook input` puts it at the place where packets for this machine come by. `policy drop` answers the question what happens at the end of the list: whatever no rule has accepted is dropped. So you write down what is allowed, and forgetting something makes the server too closed and not too open.

Then come the rules. Each one has conditions, and at the end a verdict. The last one reads: if the source address is 192.168.50.10, and it is TCP to port 5432, accept. Curly brackets hold several values. `iifname "lo"` is the loopback interface, on which the programs of the server talk to each other.

The rule for ICMP lets in `ping`, but this is not the main reason. ICMP also carries the error messages of the network, for example "your packet is too large for this line", and IPv6 cannot even find its neighbours without it. If you block all of it, you get connections that work for small things and hang for large ones. If you do not want to answer `ping`, block only that one message with `icmp type echo-request drop` in front.

### The first match decides

Someone wants to close the web page for a while and adds a rule at the end:

```console
server$ sudo nft add rule inet filter input tcp dport 80 drop
$ curl -sS http://server/
Fresh bread, 2 euros
```

Nothing has changed. The packet was accepted further up, and nobody reads on. The rule has to come before the other one. `insert` puts it at the top:

```console
server$ sudo nft insert rule inet filter input tcp dport 80 counter drop
$ curl -sSm 2 http://server/
curl: (28) Connection timed out after 2002 milliseconds
server$ sudo nft -a list chain inet filter input
table inet filter {
        chain input { # handle 1
                type filter hook input priority filter; policy drop;
                tcp dport 80 counter packets 2 bytes 120 drop # handle 10
                ct state established,related accept # handle 2
                iifname "lo" accept # handle 3
                meta l4proto { icmp, ipv6-icmp } accept # handle 5
                tcp dport { 22, 80 } accept # handle 7
                ip saddr 192.168.50.10 tcp dport 5432 accept # handle 8
                tcp dport 80 drop # handle 9
        }
}
```

`counter` counts the packets that got to this rule, which is the simplest way to see whether a rule is used at all. More than one packet came from a single `curl`, because the client tried again. With `-a` you see a number for each rule, its *handle*, and with this number you can delete it:

```console
server$ sudo nft delete rule inet filter input handle 10
$ curl -sSm 2 http://server/
Fresh bread, 2 euros
```

For anything permanent, change the file and load it again. It begins with `flush ruleset`, so the result is always exactly what the file says. (On a machine with Docker or libvirt this line also deletes *their* rules. Write `destroy table inet filter` there, which only removes our own table.)

### The memory

The first rule of the list looks unimportant and is the one that everything depends on. Take it away and let the server itself fetch something:

```console
server$ curl -sSm 2 http://lab/
firmware 1.7
server$ sudo nft delete rule inet filter input handle 2
server$ curl -sSm 2 http://lab/
curl: (28) Connection timed out after 2002 milliseconds
server$ sudo nft -f /etc/nftables.conf
```

The question went out, and the answer was dropped on its way in. It comes from port 80 of the other machine to some random port of ours, and no rule allows that port. We cannot open all of them.

So the kernel keeps a list of the connections it has seen (*connection tracking*, `conntrack`). A packet that belongs to one of them has the state `established`, and `related` is something like an error message about one of them. The first rule accepts these, so all the others only have to decide about the first packet of a connection. The list can be looked at:

```console
server$ sudo conntrack -L -d 192.168.50.10 2> /dev/null | tr -s ' ' | cut -d' ' -f1-8
tcp 6 117 TIME_WAIT src=192.168.50.20 dst=192.168.50.10 sport=34238 dport=80
```

The number before the state says for how many more seconds the kernel keeps the entry.

There is a consequence that surprises many people. A new rule that forbids something does not end the connections that already exist. If you block an attacker who is already inside, cut his connection too, with `sudo conntrack -D -s ADDRESS`.

### Drop or reject

`drop` throws the packet away and says nothing. `reject` sends an error back. For the other side, the difference is large. We measured what a client does in both cases:

![A rejected client knows it within a millisecond. A dropped one asks eleven times and gives up after 134 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/firewall_drop_reject.svg)

The rejected client has its answer at once. The other one believes that its packet was lost, asks again after one second, five times in a row, and then waits 2, 4, 8, 16, 32 and at last 64 seconds. That is 134 seconds in which a user looks at an empty window. (Kernels before 6.5 begin to double at once and give up after 1 + 2 + 4 + … + 64 = 127 seconds.)

In your own network, `reject` is kinder, because a mistake shows at once and with a clear message. Towards the internet, `drop` is common. It sends nothing to forged addresses and slows down scanners. It does not make you invisible, though. `nmap` calls such a port *filtered*.

`reject` alone answers with the ICMP message "port unreachable", and programs say "Connection refused". `nmap`, when it runs as root, can still tell the difference and calls the port filtered. After `reject with tcp reset`, the port looks exactly like one on which nobody listens.

### Do not lock yourself out

You work on a distant server over SSH, load a new list, and the session freezes. Everybody does this once. The accident below is a classic. Somebody wants to start again from an empty list and types `nft flush chain`, which deletes all rules and leaves the policy, `drop`.

The remedy is to arrange the rescue *before* the change. `systemd-run` starts a command after some time. If all went well, you cancel it, and if you are locked out, you only have to wait:

```console
server$ sudo systemd-run --unit=undo --on-active=8s --timer-property=AccuracySec=1s nft flush ruleset
Running timer as unit: undo.timer
Will run service as unit: undo.service
server$ (sleep 1; sudo nft flush chain inet filter input) &
$ sleep 2; nc -zvw 2 server 22
nc: connect to server (192.168.50.20) port 22 (tcp) timed out: Operation now in progress
$ sleep 8; nc -zvw 2 server 22
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
```

After eight seconds the door is open again. In real life take five minutes, and use `sudo systemctl stop undo.timer` to cancel. Check the new rules with a *second* session. The old one proves nothing, since it is an established connection. If your provider offers a console in the browser, find out where it is before you need it.

### Too many, and who was it?

SSH has to be open for the administrator, and so robots try passwords there all day long. A limit helps. nftables works with a bucket of tokens. Each packet takes one, new ones drop in at a constant rate, and the size of the bucket is the *burst*. We sent 40 packets per second against `limit rate 10/second burst 20 packets`:

![Of 40 packets per second the first 26 pass, then exactly 10 per second](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/firewall_limit.svg)

After t seconds, 20 + 10t tokens have been there and 40t packets have come. The bucket is empty when 20 + 10t = 40t, which gives t = 0.67 seconds and 26 packets. After that, 10 per second pass. In the measurement it was 26 as well.

Such a limit counts everybody together, so a single robot can use up all tokens and lock out the administrator. It is better to count per address. For this, nftables fills a *set* by itself. Here is the complete list for our server, with a limit for SSH and a log:

```console
server$ cat <<'EOF' | sudo tee /etc/nftables.conf > /dev/null
> #!/usr/sbin/nft -f
> flush ruleset
> 
> table inet filter {
>     set knocking { type ipv4_addr; flags dynamic; timeout 1m; }
> 
>     chain input {
>         type filter hook input priority filter; policy drop;
> 
>         ct state established,related accept
>         iifname "lo" accept
>         meta l4proto { icmp, ipv6-icmp } accept
>         tcp dport 80 accept
>         ip saddr 192.168.50.10 tcp dport 5432 accept
> 
>         tcp dport 22 add @knocking { ip saddr limit rate over 4/minute burst 4 packets } reject
>         tcp dport 22 accept
> 
>         limit rate 10/minute log prefix "denied: "
>     }
> }
> EOF
server$ sudo nft -f /etc/nftables.conf
$ for i in 1 2 3 4 5 6; do nc -zvw 1 server 22; done
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
nc: connect to server (192.168.50.20) port 22 (tcp) failed: Connection refused
nc: connect to server (192.168.50.20) port 22 (tcp) failed: Connection refused
$ nc -zvw 1 -s 192.168.50.11 server 22
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
```

After four attempts 192.168.50.10 is turned away, while the other address can still get in. For an attacker with ten thousand addresses this is no obstacle, and it does not replace good [keys for SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md). It takes away the noise.

The last rule has no verdict. `log` writes a line and the packet moves on, here to the end of the list, where the policy drops it. The limit is needed there as well, or a scanner fills your disk with messages. The lines are in the log of the kernel:

```console
$ nc -zw 1 -s 192.168.50.11 server 5432
server$ sudo journalctl -k -o cat | grep 'denied.*DPT=5432' | tail -1 | tr ' ' '\n' | grep -E '^(IN|SRC|DST|PROTO|SPT|DPT)='
IN=enp0s4
SRC=192.168.50.11
DST=192.168.50.20
PROTO=TCP
SPT=55819
DPT=5432
```

`SPT` and `DPT` are the ports of the source and the destination.

### Five places

So far all our rules were at the place `input`. The kernel has five places at which a chain can stand:

![A packet for this machine passes prerouting and input, one that is passed on goes through prerouting, forward and postrouting, and one from a local program through output and postrouting](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/firewall_hooks.svg)

`input` only sees packets for the machine itself. What is passed on to another machine goes through `forward`. This is about routers, but also about containers and virtual machines, which live in a small network inside your computer. A rule in `input` does not protect them.

`output` is for packets from local programs. Most servers let everything out. If you want to forbid something, it looks the same:

```console
server$ sudo nft add chain inet filter output '{ type filter hook output priority filter; }'
server$ sudo nft add rule inet filter output ip daddr 192.168.50.10 tcp dport 80 reject
server$ curl -sSm 2 http://lab/
curl: (7) Failed to connect to lab port 80 after 0 ms: Could not connect to server
```

Rules know addresses and not names. You may write a name into a rule, but `nft` looks it up once, when the rule is loaded, and a large web site has many addresses that change. To block web sites by name, use a DNS server or a proxy that filters.

### Changing addresses on the way

At `prerouting` and `postrouting`, addresses can be rewritten. This is NAT, *network address translation*. Behind our server is a small network with a printer, 10.30.0.5. The printer wants to get an update from `lab`, but `lab` has no idea where 10.30.0.5 is and cannot answer. (The server forwards packets, see [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md). In the examples, `printer` stands for `sudo ip netns exec printer`, which runs a command there.)

```console
server$ printer curl -sSm 2 http://192.168.50.10/
curl: (28) Connection timed out after 2002 milliseconds
server$ cat <<'EOF' | sudo nft -f -
> table ip nat {
>     chain postrouting {
>         type nat hook postrouting priority srcnat;
>         ip saddr 10.30.0.0/24 oifname "enp0s4" masquerade
>     }
>     chain prerouting {
>         type nat hook prerouting priority dstnat;
>         iifname "enp0s4" tcp dport 8080 dnat to 10.30.0.5:80
>         tcp dport 8000 redirect to :80
>     }
> }
> EOF
server$ printer curl -sSm 2 http://192.168.50.10/
firmware 1.7
$ tail -1 /tmp/access.log
192.168.50.20 - - [28/Dec/2026 09:00:38] "GET / HTTP/1.1" 200 -
```

`masquerade` puts the address of the server in place of the printer's, and `lab` sees a visitor from 192.168.50.20 in its log. When the answer comes back, the server finds the connection in its memory and restores the old address. This is what your router does at home, where one public address serves the whole family. If the outer address never changes, `snat to ADDRESS` does the same with less work.

The other chain works in the opposite direction. `dnat` passes a port of the server on to another machine, and `redirect` to another port of the same one:

```console
$ curl -sS http://server:8080/
printer: ready
$ curl -sS http://server:8000/
Fresh bread, 2 euros
```

The first is known as *port forwarding*. It opens a door to a machine that could not be reached before, so allow it in `forward` only for those who need it. Note that the rewriting takes place before `input` and `forward`. A rule there sees the new address and the new port, 80 and not 8080.

### After a reboot

Rules live in the kernel, and after a reboot they are gone. The service `nftables` loads the file when the system starts:

```console
server$ sudo systemctl enable nftables
Created symlink '/etc/systemd/system/sysinit.target.wants/nftables.service' → '/usr/lib/systemd/system/nftables.service'.
```

If you made changes by hand and want to keep them, `sudo nft list ruleset` prints everything in the format of the file.

### ufw

On Ubuntu you will usually find `ufw`, the *uncomplicated firewall*. It writes a good list for you, with the memory, the loopback and the ICMP rules already in it. You only name the ports. We clear our own rules, and describe the same server again:

```console
server$ sudo nft flush ruleset; sudo systemctl disable --quiet nftables
server$ sudo ufw allow 22/tcp
Rules updated
Rules updated (v6)
server$ sudo ufw allow http
Rules updated
Rules updated (v6)
server$ sudo ufw allow from 192.168.50.10 to any port 5432 proto tcp
Rules updated
server$ sudo ufw default deny incoming
Default incoming policy changed to 'deny'
(be sure to update your rules accordingly)
server$ sudo ufw --force enable
Firewall is active and enabled on system startup
server$ sudo ufw status numbered
Status: active

     To                         Action      From
     --                         ------      ----
[ 1] 22/tcp                     ALLOW IN    Anywhere
[ 2] 80/tcp                     ALLOW IN    Anywhere
[ 3] 5432/tcp                   ALLOW IN    192.168.50.10
[ 4] 22/tcp (v6)                ALLOW IN    Anywhere (v6)
[ 5] 80/tcp (v6)                ALLOW IN    Anywhere (v6)
```

The order of these commands is deliberate. SSH is allowed *before* the firewall is switched on. (`--force` leaves out the question whether you are sure.) `ufw` keeps the rules over a reboot.

Here, too, the first match decides, and new rules go to the end. So if you want to keep 192.168.50.11 out of the web page, `deny` alone is not enough. It has to come before `allow`:

```console
server$ sudo ufw deny from 192.168.50.11 to any port 80 proto tcp
Rule added
$ curl -sSm 2 --interface 192.168.50.11 http://server/
Fresh bread, 2 euros
server$ sudo ufw delete deny from 192.168.50.11 to any port 80 proto tcp
Rule deleted
server$ sudo ufw insert 1 deny from 192.168.50.11 to any port 80 proto tcp
Rule inserted
$ curl -sSm 2 --interface 192.168.50.11 http://server/
curl: (28) Connection timed out after 2002 milliseconds
```

`ufw deny` drops the packet, and `ufw reject` answers with an error. `sudo ufw delete 1` removes a rule by its number, after which the others move up. `sudo ufw limit ssh` turns an address away from its sixth attempt within 30 seconds on. `sudo ufw deny out to ADDRESS` is for the other direction. Blocked packets are in the log of the kernel with the prefix `[UFW BLOCK]`.

A warning for users of Docker. A port that you publish with `docker run -p` is rewritten and forwarded before `ufw` sees it, so it is open to everybody although `ufw status` says otherwise. Publish it as `-p 127.0.0.1:8080:80` if it is only for this machine. See [Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

### firewalld

Fedora, RHEL and AlmaLinux use `firewalld`. (It also exists for Debian, where we run it here. Use only one manager at a time.) Its idea is that a computer lives in several networks and trusts them differently. A *zone* is a degree of trust with a list of what is allowed. Every packet belongs to exactly one zone, chosen by its source address or by the card at which it arrived, and otherwise it falls into the default zone.

```console
server$ sudo ufw disable
Firewall stopped and disabled on system startup
server$ sudo systemctl start firewalld
server$ sudo firewall-cmd --list-all | grep -vE ': *$'
public (default, active)
  target: default
  ingress-priority: 0
  egress-priority: 0
  icmp-block-inversion: no
  services: dhcpv6-client ssh
  forward: yes
  masquerade: no
$ nc -zvw 2 server 80
nc: connect to server (192.168.50.20) port 80 (tcp) failed: No route to host
```

Only SSH and the DHCP client of IPv6 are allowed. `firewalld` does not drop but rejects, and with a message that `nc` reports as "No route to host". Remember this, or you will look for the fault in the routes.

There are two lists, the one that is active now (*runtime*) and the one on the disk (*permanent*). This is where most mistakes happen:

```console
server$ sudo firewall-cmd --add-service=http
success
$ nc -zvw 2 server 80
Connection to server (192.168.50.20) 80 port [tcp/http] succeeded!
server$ sudo firewall-cmd --reload
success
$ nc -zvw 2 server 80
nc: connect to server (192.168.50.20) port 80 (tcp) failed: No route to host
```

Without `--permanent` the change works at once and is gone after a reload or a reboot. With `--permanent` it is written to the disk and does *not* work until you reload:

```console
server$ sudo firewall-cmd --permanent --add-service=http
success
server$ sudo firewall-cmd --list-services
dhcpv6-client ssh
server$ sudo firewall-cmd --reload
success
server$ sudo firewall-cmd --list-services
dhcpv6-client http ssh
```

A good way to use both is to try something without `--permanent` and, if it works, to keep it with `sudo firewall-cmd --runtime-to-permanent`. With `--timeout=5m`, a rule removes itself again, which is a protection against locking yourself out.

A *service* is a name for one or more ports, and `--add-port=8443/tcp` takes the number directly. For the database we make a zone for the one computer that may use it:

```console
server$ sudo firewall-cmd --permanent --new-zone=office
success
server$ sudo firewall-cmd --permanent --zone=office --add-source=192.168.50.10
success
server$ sudo firewall-cmd --permanent --zone=office --add-service=ssh --add-service=http
success
server$ sudo firewall-cmd --permanent --zone=office --add-port=5432/tcp
success
server$ sudo firewall-cmd --reload
success
server$ sudo firewall-cmd --get-active-zones
office
  sources: 192.168.50.10
public (default)
$ nc -zvw 2 server 5432
Connection to server (192.168.50.20) 5432 port [tcp/postgresql] succeeded!
$ nc -zvw 2 -s 192.168.50.11 server 5432
nc: connect to server (192.168.50.20) port 5432 (tcp) failed: No route to host
```

`ssh` and `http` had to be repeated. A packet from 192.168.50.10 is now in the zone `office`, and what `public` allows no longer counts for it.

For a single exception, a *rich rule* is shorter: `--add-rich-rule='rule family="ipv4" source address="10.0.0.0/8" service name="https" accept'`. Such a rule only adds a permission. If the zone also has the service `https`, everybody can still get in, so you must remove the service there.

The predefined zones go from `drop` (no answer to anybody) and `block` (rejects everything) through `public`, `external`, `dmz`, `work`, `home` and `internal` to `trusted` (everything is allowed). `external` also does the masquerading for a router. With `--zone=internal --change-interface=eth1` you put a card into a zone.

### iptables

For many years, the command for all this was `iptables`, and you will find it in countless instructions and scripts. The ideas are the same: chains, rules, first match decides. The chains are called `INPUT`, `FORWARD` and `OUTPUT`, and they exist from the start.

```console
server$ sudo systemctl stop firewalld; sudo nft flush ruleset
server$ sudo iptables -V
iptables v1.8.11 (nf_tables)
server$ sudo iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
server$ sudo iptables -A INPUT -p tcp --dport 5432 -j DROP
server$ sudo iptables -I INPUT 2 -p tcp -s 192.168.50.10 --dport 5432 -j ACCEPT
server$ sudo iptables -L INPUT -n --line-numbers
Chain INPUT (policy ACCEPT)
num  target     prot opt source               destination
1    ACCEPT     all  --  0.0.0.0/0            0.0.0.0/0            ctstate RELATED,ESTABLISHED
2    ACCEPT     tcp  --  192.168.50.10        0.0.0.0/0            tcp dpt:5432
3    DROP       tcp  --  0.0.0.0/0            0.0.0.0/0            tcp dpt:5432
```

`-A` appends a rule, `-I INPUT 2` inserts it as the second one, `-D INPUT 2` deletes it, and `-P INPUT DROP` sets the policy. `-p` is the protocol, `-s` the source, `--dport` the port of the destination, and `-j` the *target*, which is what we have called the verdict. `-L -v` also shows the counters. `LOG` is a target after which the packet moves on to the next rule, as with `log` in nftables.

Look at the version, `nf_tables`. On current systems, `iptables` is only a translator, and its rules end up in nftables:

```console
server$ sudo nft list ruleset
# Warning: table ip filter is managed by iptables-nft, do not touch!
table ip filter {
        chain INPUT {
                type filter hook input priority filter; policy accept;
                ct state related,established counter packets 5 bytes 536 accept
                ip saddr 192.168.50.10 tcp dport 5432 counter packets 0 bytes 0 accept
                tcp dport 5432 counter packets 0 bytes 0 drop
        }
}
server$ sudo iptables-translate -t nat -A PREROUTING -p tcp --dport 8080 -j DNAT --to-destination 10.30.0.5:80
nft 'add rule ip nat PREROUTING tcp dport 8080 counter dnat to 10.30.0.5:80'
```

`iptables-translate` is a good help if you want to move old rules to a new system. Two things to remember with old instructions. `iptables` only covers IPv4, and everything has to be repeated with `ip6tables`. And the rules are gone after a reboot unless you save them, on Debian with the package `iptables-persistent`, which loads what `iptables-save` has written to `/etc/iptables/rules.v4`.

Which one should you use? Take what your distribution comes with: `ufw` on Ubuntu, `firewalld` on Red Hat's family. Both are enough for a normal server. Take `nft` with a file if you want to see and control every rule, on a router for example. Do not mix them. Each one is unaware of the others, and a packet has to be accepted by all of them.

### Is it the firewall?

A service runs, and nobody can reach it. Before you change rules, find out whether they are to blame.

First, does the program listen, and on which address? `sudo ss -tlnp` tells you. With 127.0.0.1 the firewall is innocent. Second, what does the client see? "Connection refused" mostly means that nobody listens, and a timeout speaks for a firewall. Third, does the packet arrive at all? `sudo tcpdump -ni any port 5432` sees packets before the firewall does. If nothing appears there, the obstacle is on the way, perhaps the firewall of the cloud provider (a *security group*), which none of the tools on your machine can show.

If it arrives and vanishes, let the packet itself tell you what happened. nftables can *trace* it:

```console
server$ sudo nft -f /etc/nftables.conf
server$ sudo nft add chain inet filter spy '{ type filter hook prerouting priority -350; }'
server$ sudo nft add rule inet filter spy tcp dport 5432 meta nftrace set 1
server$ sudo timeout 4 nft monitor trace > /tmp/trace.txt &
$ sleep 1; nc -zw 1 -s 192.168.50.11 server 5432
server$ wait; grep -E 'rule|policy' /tmp/trace.txt | cut -d' ' -f4-
inet filter spy rule tcp dport 5432 meta nftrace set 1 (verdict continue)
inet filter spy policy accept
inet filter input rule limit rate 10/minute burst 5 packets log prefix "denied: " (verdict continue)
inet filter input policy drop
```

Read it from top to bottom. The packet was marked by our own rule, passed the chain `input` where only the rule with `log` matched, and ended at the policy `drop`. So no rule accepts it, and now you know in which chain something is missing. This also works with the rules of `ufw`, `firewalld` and Docker, however many there are.

If SELinux is active, it can also keep a service from opening a port or a connection. That has nothing to do with the firewall and is described in [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md).

### Exercises

**1.** `sudo ufw status numbered` shows this. Can 203.0.113.25 connect with SSH? How do you repair it?

```text
     To        Action      From
     --        ------      ----
[ 1] 22/tcp    DENY IN     Anywhere
[ 2] 22/tcp    ALLOW IN    203.0.113.25
```

<details>
<summary>Answer</summary>

No, the first rule matches everybody. Delete it with `sudo ufw delete 1`. If the default is to deny, it is not needed at all. Otherwise put the exception first, with `sudo ufw insert 1 allow from 203.0.113.25 to any port 22 proto tcp`. And think about what happens when your provider gives you another address tomorrow.

</details>

**2.** After `sudo ufw deny 631/tcp`, `ss -tln` still shows `0.0.0.0:631` in the state `LISTEN`. Is the firewall broken? How do you test it?

<details>
<summary>Answer</summary>

No. The program listens as before, and the firewall only decides which packets reach it. A test on the server itself also proves nothing, since packets over `lo` are always allowed. Test from another machine with `nc -zvw 2 server 631`. If nobody needs the service, stop it with `systemctl disable --now` in place of the rule.

</details>

**3.** Write the rule for nftables that lets the whole network 192.168.50.0/24, except 192.168.50.99, use NFS (TCP port 2049). Where in our list does it go?

<details>
<summary>Answer</summary>

```text
ip saddr 192.168.50.0/24 ip saddr != 192.168.50.99 tcp dport 2049 accept
```

Several conditions in one rule must all be true. It can go anywhere after the line with `established` and before the line with `log`. The policy takes care of 192.168.50.99 and all the others.

</details>

**4.** With `limit rate 10/second burst 20 packets`, a client sends 15 packets per second for one minute. How many get through? After what time is the first one dropped?

<details>
<summary>Answer</summary>

The bucket loses 15 − 10 = 5 tokens per second, so it is empty after 20 / 5 = 4 seconds. Until then all 60 packets have passed. In the remaining 56 seconds 10 per second pass, 560 in total. Altogether that makes 620 of 900. Or, faster: 20 + 10 · 60 = 620.

</details>

**5.** On a server with firewalld you run `sudo firewall-cmd --permanent --add-port=8443/tcp`. The command says `success`, but the port stays closed. Your colleague runs it without `--permanent`, and it works, until the next morning. Explain both.

<details>
<summary>Answer</summary>

With `--permanent`, only the file on the disk was changed, and `--reload` is missing. Your colleague changed only the runtime list. During the night the server was restarted or something reloaded the rules, and the permanent list, without the port, was loaded. `--permanent` followed by `--reload` is right, or without it and then `--runtime-to-permanent`.

</details>
