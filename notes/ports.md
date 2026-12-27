## Ports

You start a web server, and it ends at once with "Address already in use". Who is using it, and what exactly is in use?

An IP address brings a packet to the right computer. But many programs run there, and the packet is meant for one of them. So every packet carries a second number, the *port*, and the kernel keeps a list of which program has asked for which number. This note is about that list: how a program gets into it, how one port can serve a thousand visitors at the same time, and how you find out what your computer offers to strangers.

In the examples there are two machines. `server$` is a command on the computer that offers something, `$` one on `lab`, another computer in the same network.

```console
server$ python3 -m http.server 8000 > /dev/null 2>&1 &
server$ sleep 1; python3 -m http.server 8000 2>&1 | tail -1
OSError: [Errno 98] Address already in use
server$ ss -tlnp 'sport = :8000'
State   Recv-Q  Send-Q   Local Address:Port   Peer Address:Port  Process
LISTEN  0       5              0.0.0.0:8000        0.0.0.0:*      users:(("python3",pid=730,fd=3))
```

The first web server has asked the kernel for port 8000 and got it. The second one asks for the same number and is refused. `ss` shows the list. The letters stand for TCP (`-t`), *listening* (`-l`), numbers in place of names (`-n`) and the program (`-p`), which here is `python3` with its process number. Without `sudo`, `-p` only shows your own programs. `lsof` answers the same question from the side of the programs:

```console
server$ sudo lsof -i :8000
COMMAND PID USER FD   TYPE DEVICE SIZE/OFF NODE NAME
python3 730  ada 3u  IPv4   5030      0t0  TCP *:8000 (LISTEN)
$ curl -sS http://server:8000/
Fresh bread, 2 euros
```

Now you can decide. Stop the program that holds the port, or give the new one another number.

### The numbers

A port has 16 bits, so the numbers go from 0 to 2¹⁶ − 1 = 65535. Certain numbers have become customary for certain services. A browser that is given `https://` goes to port 443 without asking, and that is the only reason why web servers listen there. The list is kept by an organisation called IANA, and a copy is on your computer:

```console
$ getent services 443 ssh 5432
https                 443/tcp
ssh                   22/tcp
postgresql            5432/tcp postgres
```

These are the ones you meet most often:

| Port | Service | Port | Service |
| --- | --- | --- | --- |
| 20, 21 | FTP | 143, 993 | IMAP, with encryption |
| 22 | SSH, also `scp` and SFTP | 161 (UDP) | SNMP, monitoring of devices |
| 23 | Telnet, not encrypted | 389, 636 | LDAP, with encryption |
| 25, 587 | SMTP between servers, from a mail program | 443 | HTTPS |
| 53 (UDP and TCP) | DNS | 631 | printing |
| 67, 68 (UDP) | DHCP | 2049 | NFS |
| 69 (UDP) | TFTP | 3306 | MySQL, MariaDB |
| 80 | HTTP | 5432 | PostgreSQL |
| 110, 995 | POP3, with encryption | 1433 | Microsoft SQL Server |

It is a custom and not a law. Something else may well be behind port 443, and SSH may be on 2222.

The numbers below 1024 are the *well-known* ports. An ordinary user cannot take them:

```console
server$ python3 -m http.server 80 2>&1 | tail -1
PermissionError: [Errno 13] Permission denied
```

The idea is from a time when many people shared a computer, and nobody was supposed to put a false login service on it. Today a service like nginx starts as root, opens port 80, and then continues as an ordinary user. From 1024 to 49151 are the *registered* ports, on which anyone may listen, and IANA leaves the ones from 49152 for short use.

TCP and UDP each have their own 65536 numbers. The same number can be used by both, at the same time and by different programs:

```console
server$ nc -dul 8000 > /dev/null &
server$ sleep 1; ss -tulnp 'sport = :8000'
Netid State  Recv-Q Send-Q Local Address:Port   Peer Address:Port Process
udp   UNCONN 0      0            0.0.0.0:8000        0.0.0.0:*     users:(("nc",pid=743,fd=3))
tcp   LISTEN 0      5            0.0.0.0:8000        0.0.0.0:*     users:(("python3",pid=730,fd=3))
```

*TCP* first sets up a connection and then takes care that everything arrives, and in the right order. *UDP* sends single packets and does not look back. It is used where a repeated packet would come too late, as in a call, or where a question and an answer fit into one packet each, as in DNS. A newer protocol, QUIC, builds its own connections on top of UDP, and with it HTTP/3 brings the web to UDP port 443.

### One port, many visitors

If only one program can have port 8000, how can two people visit it at the same time? We open two connections and leave them open. (Bash connects when it opens a file with the name `/dev/tcp/...`.)

```console
$ exec 3<> /dev/tcp/server/8000 4<> /dev/tcp/server/8000
$ ss -tn dst server
State       Recv-Q       Send-Q             Local Address:Port               Peer Address:Port
ESTAB       0            0                  192.168.50.10:41738             192.168.50.20:8000
ESTAB       0            0                  192.168.50.10:41754             192.168.50.20:8000
server$ ss -Htan 'sport = :8000' | sort
ESTAB          0           0                192.168.50.20:8000             192.168.50.10:59064
ESTAB          0           0                192.168.50.20:8000             192.168.50.10:59076
LISTEN         0           5                      0.0.0.0:8000                   0.0.0.0:*
TIME-WAIT      0           0                192.168.50.20:8000             192.168.50.10:54162
```

On the server we let `ss` show all states (`-a`) without the header (`-H`) and sorted them. There are two different things here. The line `LISTEN` belongs to the program that waits. Each line `ESTAB` is a connection, and a connection has four numbers: address and port on this side, address and port on the other side. Our own side has a port, too. The kernel picked a free one for each connection, and nobody needs to know it in advance. (`TIME-WAIT` is what remains of our visit with `curl`. We will come to that.)

![Three connections lead to port 8000 of the server. Each differs from the others in the address or the port of the client](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ports_connections.svg)

When a packet arrives, the kernel compares all four numbers. If a connection matches, the packet belongs to it. If none does, and the packet wants to open a new connection, the program that listens gets it. So the number of visitors is not limited by the ports of the server.

It can be limited by the ports of the visitor, though. For one and the same destination, three of the four numbers are fixed, and only the own port is left to make a difference. Linux takes it from this range:

```console
$ exec 3>&- 4>&-
$ cat /proc/sys/net/ipv4/ip_local_port_range
32768   60999
```

That is 60999 − 32768 + 1 = 28232 ports. You can see the limit if you make the range very small:

```console
$ sudo sysctl -w net.ipv4.ip_local_port_range="40000 40003"
net.ipv4.ip_local_port_range = 40000 40003
$ exec 3<> /dev/tcp/server/8000 4<> /dev/tcp/server/8000
$ exec 5<> /dev/tcp/server/8000 6<> /dev/tcp/server/8000
$ nc -zv server 8000
nc: connect to server (192.168.50.20) port 8000 (tcp) failed: Cannot assign requested address
$ nc -zv server 22
Connection to server (192.168.50.20) 22 port [tcp/ssh] succeeded!
$ exec 3>&- 4>&- 5>&- 6>&-
$ sudo sysctl -q -w net.ipv4.ip_local_port_range="32768 60999"
```

Four connections use up the four ports, and the fifth fails with "Cannot assign requested address". To another destination, here port 22, the same ports can be used again. A person never comes near 28232 connections. A proxy that passes on all its traffic to a single server does.

### The life of a connection

![The packets of a visit to the web server, with the states of both sides](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ports_states.svg)

Three packets open a connection. The client sends SYN, the server answers SYN and ACK, and the client confirms. To close it, each side says FIN when it has nothing more to send, and the other confirms. The words at the edge are the *states* that `ss` shows, and some of them are a diagnosis:

| State | What it tells you |
| --- | --- |
| `LISTEN` | a program waits for connections |
| `SYN-SENT` | we knocked and have no answer. If it stays, a firewall drops the packets or the computer is off |
| `ESTAB` | the connection is open, whether or not anything is sent |
| `CLOSE-WAIT` | the other side has finished, and *our* program has not closed. If these pile up, the program has a bug |
| `TIME-WAIT` | the connection is over, and the side that closed first keeps it in mind for a minute |

The last one looks like a leftover, but it has a purpose. A packet of the old connection may still be on its way. If the same four numbers were used again at once, it could end up in the new connection. Linux waits for 60 seconds, and this time cannot be changed.

Usually nobody notices. But a program that opens a new connection for every small job, and closes it itself, uses up its ports. We gave a client only 1000 ports and let it open and close connections to one server as fast as it could:

![After 1000 connections within the first moment nothing works until the first ports come back after 60 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ports_timewait.svg)

The thousand were used up at once, and then every attempt failed for a minute. In the long run, there are 1000 / 60 = 17 connections per second. With the normal range it is 28232 / 60 = 470 per second to one destination. If you need more, the cure is to keep connections open and use them again, which web clients and database *connection pools* do. (There is also a setting, `net.ipv4.tcp_tw_reuse=1`, with which new outgoing connections may take over such ports early. Many guides recommend `tcp_fin_timeout` for this purpose, but that belongs to another state and changes nothing here.)

You meet the same state when you restart a server and it complains that the address is in use, although no program holds it. The old connections in `TIME-WAIT` block the port. Servers therefore tell the kernel that they accept this (the option `SO_REUSEADDR`), and most programs do so today.

### Who may knock?

A program chooses not only a port but also an address on which it listens. We start a second web server, for ourselves only:

```console
server$ python3 -m http.server -b 127.0.0.1 9000 > /dev/null 2>&1 &
server$ sleep 1; ss -Htln 'sport = :8000 or sport = :9000' | sort
LISTEN        0              5                        0.0.0.0:8000                 0.0.0.0:*
LISTEN        0              5                      127.0.0.1:9000                 0.0.0.0:*
server$ curl -sS http://127.0.0.1:9000/
Fresh bread, 2 euros
$ curl -sS http://server:9000/
curl: (7) Failed to connect to server port 9000 after 0 ms: Could not connect to server
```

`0.0.0.0` means all IPv4 addresses of the machine, and `[::]` all IPv6 addresses, which usually includes IPv4. On `127.0.0.1` only programs on the same machine can connect. Anyone else gets "Connection refused", the same as if there were no program.

This explains one of the most common puzzles: the service runs, a test on the server works, and nobody else can reach it. Look at the address in `ss -tln` before you look at the firewall. To change it, look for a setting such as `listen`, `bind` or `listen_addresses` in the configuration of the service.

It is also the simplest protection there is. A database that is only used by the web application on the same machine should listen on 127.0.0.1. Nobody can attack what cannot be reached.

### What does this computer offer?

Go through the list once on every server you are responsible for:

```console
server$ sudo ss -Htulnp | sort | sed -E 's/users:\(\("([^"]*)".*/\1/'
tcp LISTEN 0      128                [::]:22      [::]:* sshd
tcp LISTEN 0      128             0.0.0.0:22   0.0.0.0:* sshd
tcp LISTEN 0      4096               [::]:5355    [::]:* systemd-resolve
tcp LISTEN 0      4096            0.0.0.0:5355 0.0.0.0:* systemd-resolve
tcp LISTEN 0      4096         127.0.0.54:53   0.0.0.0:* systemd-resolve
tcp LISTEN 0      4096      127.0.0.53%lo:53   0.0.0.0:* systemd-resolve
tcp LISTEN 0      5               0.0.0.0:8000 0.0.0.0:* python3
tcp LISTEN 0      5             127.0.0.1:9000 0.0.0.0:* python3
udp UNCONN 0      0                  [::]:5355    [::]:* systemd-resolve
udp UNCONN 0      0               0.0.0.0:5355 0.0.0.0:* systemd-resolve
udp UNCONN 0      0               0.0.0.0:8000 0.0.0.0:* nc
udp UNCONN 0      0            127.0.0.54:53   0.0.0.0:* systemd-resolve
udp UNCONN 0      0         127.0.0.53%lo:53   0.0.0.0:* systemd-resolve
udp UNCONN 0      0      10.0.2.15%enp0s2:68   0.0.0.0:* systemd-network
```

(`sed` only shortens the last column here.) For each line that is not on a 127 address, ask three questions. What is it? Do we need it? Who has to reach it?

8000 and 22 are ours. Port 68 is the DHCP client. But what is 5355? We did not ask for it. The process says `systemd-resolve`, and the port belongs to LLMNR, a way to find names in a local network without a DNS server. A server does not need that. Switch it off at the source:

```console
server$ sudo mkdir -p /etc/systemd/resolved.conf.d
server$ printf '[Resolve]\nLLMNR=no\n' | sudo tee /etc/systemd/resolved.conf.d/no-llmnr.conf
[Resolve]
LLMNR=no
server$ sudo systemctl restart systemd-resolved
server$ ss -tuln 'sport = :5355'
Netid     State     Recv-Q      Send-Q           Local Address:Port           Peer Address:Port
```

If a whole service is not needed, `sudo systemctl disable --now NAME` stops it and keeps it from starting again. This is better than closing its port in the firewall. A firewall rule leaves the program running, and one day somebody changes the rule. Take away what is not needed, let the rest listen only where it must, and use the [firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md) for what remains.

One surprise is possible. If `systemd` itself holds a port, a *socket unit* is at work. It listens in place of the service and starts it with the first visitor. Then you have to stop the `.socket` and not only the `.service`.

### The view from outside

What `ss` shows is the view from inside. What a stranger can reach may be less, because of firewalls in between. For a single port, ask `nc`:

```console
$ nc -zv server 8000
Connection to server (192.168.50.20) 8000 port [tcp/*] succeeded!
$ nc -zv server 9000
nc: connect to server (192.168.50.20) port 9000 (tcp) failed: Connection refused
$ nc -zvw 2 server 5432
nc: connect to server (192.168.50.20) port 5432 (tcp) timed out: Operation now in progress
```

These are the three possible answers. Somebody opened the door. Nobody lives there, and the kernel said so at once. Or there is silence, because a firewall dropped our packet.

`nmap` tries many ports in one go and calls the three cases *open*, *closed* and *filtered*:

```console
$ nmap server
Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-28 09:00 UTC
Nmap scan report for server (192.168.50.20)
Host is up (0.00043s latency).
Not shown: 997 closed tcp ports (conn-refused)
PORT     STATE    SERVICE
22/tcp   open     ssh
5432/tcp filtered postgresql
8000/tcp open     http-alt

Nmap done: 1 IP address (1 host up) scanned in 1.22 seconds
```

It has tried the 1000 most common ports, and `-p-` tries all. For `filtered`, nmap cannot tell whether a program is behind it. The names in the last column are only looked up in the list of customary ports. If you want to know what is really there, `-sV` talks to the programs:

```console
$ nmap -sV -p 22,8000 server
Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-28 09:00 UTC
Nmap scan report for server (192.168.50.20)
Host is up (0.00027s latency).

PORT     STATE SERVICE VERSION
22/tcp   open  ssh     OpenSSH 10.0p2 Debian 7+deb13u4 (protocol 2.0)
8000/tcp open  http    SimpleHTTPServer 0.6 (Python 3.13.5)
Service Info: OS: Linux; CPE: cpe:/o:linux:linux_kernel

Service detection performed. Please report any incorrect results at https://nmap.org/submit/ .
Nmap done: 1 IP address (1 host up) scanned in 6.16 seconds
```

An attacker sees the same, with versions. Compare them with the security updates of your distribution, which often repair a program without changing its version number.

| Option | What it does |
| --- | --- |
| `-sn 192.168.50.0/24` | only find out which computers are there |
| `-sT` | complete connections, the default for ordinary users |
| `-sS` | send only the first packet of a connection, the default for root |
| `-sU` | UDP ports, slow, because silence may also mean open |
| `-O` | guess the operating system, needs root |
| `-A` | versions, operating system, scripts and the way there |
| `-oN file` | write the result to a file |

Scan only machines that belong to you or whose owner has agreed. In many countries anything else can bring you into trouble with the law, and providers notice it.

### Moving a service to another port

SSH is often moved from 22 to another port. As an example of how to move anything without locking yourself out, let it listen on both for a while:

```console
server$ printf 'Port 22\nPort 2222\n' | sudo tee /etc/ssh/sshd_config.d/port.conf
Port 22
Port 2222
server$ sudo sshd -t && sudo systemctl restart ssh
server$ ss -Htln 'sport = :22 or sport = :2222' | sort
LISTEN         0              128                       [::]:22                      [::]:*
LISTEN         0              128                       [::]:2222                    [::]:*
LISTEN         0              128                    0.0.0.0:22                   0.0.0.0:*
LISTEN         0              128                    0.0.0.0:2222                 0.0.0.0:*
$ nmap -sV -p 2222 server | grep open
2222/tcp open  ssh     OpenSSH 10.0p2 Debian 7+deb13u4 (protocol 2.0)
```

`sshd -t` checks the configuration before anything is restarted, and sessions that are already open stay alive. Now allow 2222 in the firewall, try `ssh -p 2222 server` from a second window, and only then remove the line `Port 22`. Three things differ between systems. On Red Hat's family the service is called `sshd`, and SELinux must be told about the new port, see [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md). On Ubuntu since 22.10, `systemd` holds the port with a socket unit, so you need `sudo systemctl daemon-reload` and `sudo systemctl restart ssh.socket`.

Is it worth it? The log becomes quieter, because the simplest robots only try 22. But look at the last output. `nmap` recognises SSH on any port in a few seconds. Keys in place of passwords protect you, a new number does not. See [SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md).

### Exercises

**1.** `sudo ss -tlnp` shows PostgreSQL on `127.0.0.1:5432`. A colleague cannot connect to it from her computer and asks you to open the port in the firewall. Will that help?

<details>
<summary>Answer</summary>

No. The database only listens on the loopback address, so packets from outside find no program there, with or without a firewall. PostgreSQL would have to listen on another address (`listen_addresses`), and the firewall should then let in only her computer. Often it is better to leave everything as it is and use an SSH tunnel, `ssh -L 5432:localhost:5432 server`, which ends on the server and connects from there.

</details>

**2.** A program asks for port 0. Try it: `python3 -c 'import socket; s = socket.socket(); s.bind(("", 0)); print(s.getsockname())'`. What do you get, and what is it good for?

<details>
<summary>Answer</summary>

A free port from the range in `ip_local_port_range`, another one each time. Zero is not a real port but a request to the kernel to choose. Test programs use it, because many of them can run at the same time without a conflict. The program then has to tell the others which number it got.

</details>

**3.** On a web server, `ss -tan` shows 4000 connections in `CLOSE-WAIT`, and the number grows. Whose fault is it: the visitors, the network, or the application on the server?

<details>
<summary>Answer</summary>

The application's. `CLOSE-WAIT` means that the other side has closed, the kernel has told the program, and the program has not closed its own end. It probably forgets to do so after an error. Each of them holds an open file, so at some point the application reaches its limit and accepts no more visitors. Restarting helps for a while. The repair has to be made in the program.

</details>

**4.** Start a server that accepts nobody, with `python3 -c 'import socket, time; s = socket.create_server(("", 7000), backlog=2); time.sleep(600)'`. Open five connections to it with `nc server 7000 &` and look at `ss -tln 'sport = :7000'`. What do the columns `Recv-Q` and `Send-Q` mean here?

<details>
<summary>Answer</summary>

For a listening program, `Send-Q` is the length of the waiting line that it asked for (2), and `Recv-Q` is how many connections are waiting to be accepted. You will see 3, because Linux lets in one more than the limit. The kernel has opened these connections without help from the program, so for `nc` they look successful. The rest are not let in. On the client you find them in `SYN-SENT`, trying again. (If several arrive at the same moment, one more may look open on the client although the server has not accepted it.) If you see `Recv-Q` near `Send-Q` on a real server, the program is too slow or stuck.

</details>

**5.** `ss -tuln` on your laptop shows a UDP line with `0.0.0.0:68` and the state `UNCONN`. Why is it not `LISTEN`, and should you worry?

<details>
<summary>Answer</summary>

UDP has no connections, so there is nothing to listen for in the sense of TCP. A UDP program that waits for packets is shown as `UNCONN`, not connected. Port 68 is the side of the DHCP client, which receives the address of your computer from the network. It is normal on every machine that gets its address automatically.

</details>
