## Networking

You type `curl http://shop.example/` and get an error. Or you get nothing, and after a while a timeout. Something between you and the shop is wrong, but what?

Before the first byte of a page can arrive, your computer has to answer four questions. Which address belongs to this name? Which way leads to that address? Which network card on this cable is the next stop? And which program over there wants the data? Each question has its own table, its own command to look into it, and its own error message when the answer is missing.

We go through them on a small network in which, at first, nearly nothing works.

![The computer lab sends a packet through the router called server to the computer shop. The IP addresses stay the same, the MAC addresses change at the router](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/networking_path.svg)

We sit at `lab`. The computer `server` is in the same office network. Behind it is a second network with the computer `shop`, which runs a web server. In the examples, `$` is a command on `lab`, and `server$` one on `server`.

```console
$ curl -sS http://shop.example/
curl: (6) Could not resolve host: shop.example
```

The first question, the one about the name, is not answered. We leave it for later, because a name is only useful when addresses work. (`-sS` hides the progress display of `curl`, but not its errors.)

### Cards and addresses

```console
$ ip -br link
lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>
enp0s2           UP             52:54:00:00:00:01 <BROADCAST,MULTICAST,UP,LOWER_UP>
enp0s4           UP             52:54:00:00:00:10 <BROADCAST,MULTICAST,UP,LOWER_UP>
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s2           UP             10.0.2.15/24 metric 100 fec0::5054:ff:fe00:1/64 fe80::5054:ff:fe00:1/64
enp0s4           UP             192.168.50.10/24 fe80::162c:65eb:ee63:d17b/64
```

`-br` means brief. Without it, both commands show several lines for each card.

`lo` is the *loopback* interface. It leads nowhere. With the address 127.0.0.1, or the name `localhost`, the computer talks to itself, which is how a web server and its database on the same machine often find each other. The other two are network cards. `enp0s2` leads to the internet and `enp0s4` to the office. The names look odd but have a plan: `en` is Ethernet, and `p0s4` is the place where the card sits, bus 0 and slot 4. You will also meet `eth0` in containers and on older systems, `wlp3s0` or `wlan0` for Wi-Fi, `docker0` for the network of Docker, and `tun0` or `wg0` for a VPN.

`UP` in the angle brackets says that the card is switched on, and `LOWER_UP` that it has a signal. If the cable is pulled out, you see `NO-CARRIER` instead, and no setting will help.

Each card has two kinds of addresses. The one like `52:54:00:00:00:10` is the *MAC address*. It has six bytes, comes with the card, and only matters on the local cable or Wi-Fi. The first half usually tells the maker (52:54:00 is used by virtual machines), but phones now often invent a random one for each Wi-Fi to avoid being tracked. The other one, `192.168.50.10/24`, is the *IP address*. It is given to the card by an administrator or by the network, and it says where in the world of networks the card is.

### Near or far?

The `/24` belongs to the address. It says that the first 24 bits name the network, and the rest the computer in it. To decide whether another computer is near, on the same cable, the kernel compares these first 24 bits:

![The first 24 bits of 192.168.50.10 and 192.168.50.20 are equal, those of 10.20.0.80 are not](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/networking_prefix.svg)

An IPv4 address has 32 bits, so 32 − 24 = 8 bits are left, and these make 2⁸ = 256 addresses, from 192.168.50.0 to 192.168.50.255. The first is the name of the network itself and the last is the *broadcast* address, which reaches everybody. That leaves 254 for computers. Older programs write the same thing as a *netmask*, 255.255.255.0. When the prefix does not end at a dot, let Python do the arithmetic:

```console
$ python3 -c '
> from ipaddress import ip_interface
> for a in "192.168.50.10/24", "192.168.50.10/26", "172.20.10.5/12":
>     n = ip_interface(a).network
>     print(a, "is in", n[0], "to", n[-1], "with", n.num_addresses - 2, "hosts")'
192.168.50.10/24 is in 192.168.50.0 to 192.168.50.255 with 254 hosts
192.168.50.10/26 is in 192.168.50.0 to 192.168.50.63 with 62 hosts
172.20.10.5/12 is in 172.16.0.0 to 172.31.255.255 with 1048574 hosts
```

Some ranges are *private*. Everybody may use 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16 at home, and therefore they mean nothing on the internet: there are millions of computers with the address 192.168.1.2. A home usually has one *public* address, which belongs to its router. When a packet leaves, the router writes its own address in place of the private one, and when the answer comes back it does the reverse. This is called NAT, and [Firewalls](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md) shows how a Linux machine does it. It is also the reason why `ip addr` does not show you the address under which web sites see you.

IPv6, the second address family in the output above, solves the shortage in another way. Its addresses have 128 bits, enough to give every device a public one. Those that start with `fe80` exist on every card without any setup, but they are only valid on the local cable. The rest of this note works the same way with `ip -6`. Keep in mind that a computer may have both, and that a problem may concern only one of them.

### The next stop

`server` is near, so `lab` can send to it directly. But network cards do not understand IP addresses. They only look at MAC addresses. So `lab` first asks everybody on the cable: who has 192.168.50.20? The one who has it answers with its MAC address. This is the *Address Resolution Protocol*, ARP, and the answers are kept for a while in a table:

```console
$ ping -c 3 server
PING server (192.168.50.20) 56(84) bytes of data.
64 bytes from server (192.168.50.20): icmp_seq=1 ttl=64 time=0.390 ms
64 bytes from server (192.168.50.20): icmp_seq=2 ttl=64 time=0.357 ms
64 bytes from server (192.168.50.20): icmp_seq=3 ttl=64 time=0.450 ms

--- server ping statistics ---
3 packets transmitted, 3 received, 0% packet loss, time 2054ms
rtt min/avg/max/mdev = 0.357/0.399/0.450/0.038 ms
$ ip neigh show dev enp0s4
192.168.50.20 lladdr 52:54:00:00:00:20 REACHABLE
```

`ping` sends a small packet and asks for it back. `time` is the way there and back, the *round trip time*. Within a building it is below a millisecond, to another continent often 100 ms and more.

And if nobody has the address?

```console
$ ping -c 1 192.168.50.77
PING 192.168.50.77 (192.168.50.77) 56(84) bytes of data.
From 192.168.50.10 icmp_seq=1 Destination Host Unreachable

--- 192.168.50.77 ping statistics ---
1 packets transmitted, 0 received, +1 errors, 100% packet loss, time 0ms
$ ip neigh show 192.168.50.77
192.168.50.77 dev enp0s4 FAILED
```

Look at who reports the error. It is 192.168.50.10, our own computer. It asked three times, one second apart, and nobody answered. The other machine is switched off, has a different address, or is on a different cable (or in a different VLAN, a virtual cable inside a switch).

### The way to other networks

For everything that is not near, there is the table of routes:

```console
$ ip route
default via 10.0.2.2 dev enp0s2 proto dhcp src 10.0.2.15 metric 100
10.0.2.0/24 dev enp0s2 proto kernel scope link src 10.0.2.15 metric 100
10.0.2.2 dev enp0s2 proto dhcp scope link src 10.0.2.15 metric 100
10.0.2.3 dev enp0s2 proto dhcp scope link src 10.0.2.15 metric 100
192.168.50.0/24 dev enp0s4 proto kernel scope link src 192.168.50.10 metric 100
```

Read a line as "for these addresses, go this way". The line with `192.168.50.0/24` was made automatically together with our address. It says that this network is directly at `enp0s4`. The line `default` is for all addresses that no other line covers. Behind `via` is the *default gateway*, the router that knows more than we do.

If several lines match, the most specific one wins, the one with the longest prefix. The order in the table does not matter. You need not work it out by hand, because the kernel tells you what it would do:

```console
$ ip route get 192.168.50.20
192.168.50.20 dev enp0s4 src 192.168.50.10 uid 1000
    cache
$ ip route get 10.20.0.80
10.20.0.80 via 10.0.2.2 dev enp0s2 src 10.0.2.15 uid 1000
    cache
$ nc -zvw 2 10.20.0.80 80
nc: connect to 10.20.0.80 port 80 (tcp) timed out: Operation now in progress
```

There is the mistake. The packets for the shop go through `enp0s2` to the internet, where nobody knows our private network 10.20.0.0/24. They vanish, and nobody sends an error. All we see is a timeout. (`nc -zv` only tries to connect, and `-w 2` gives up after two seconds.)

The way to the shop leads through `server`:

```console
$ sudo ip route add 10.20.0.0/24 via 192.168.50.20
$ ip route get 10.20.0.80
10.20.0.80 via 192.168.50.20 dev enp0s4 src 192.168.50.10 uid 1000
    cache
$ nc -zvw 2 10.20.0.80 80
nc: connect to 10.20.0.80 port 80 (tcp) timed out: Operation now in progress
```

The route is right, and it still does not work. `server` gets the packets, but it throws them away, because they are not for itself. A Linux computer is not a router unless you say so:

```console
server$ sudo sysctl net.ipv4.ip_forward
net.ipv4.ip_forward = 0
server$ sudo sysctl -w net.ipv4.ip_forward=1
net.ipv4.ip_forward = 1
$ curl -sS http://10.20.0.80/
Fresh bread, 2 euros
```

This setting is gone after a reboot. To keep it, write `net.ipv4.ip_forward = 1` into a file such as `/etc/sysctl.d/90-router.conf`, which `sudo sysctl --system` loads at once. For IPv6 the name is `net.ipv6.conf.all.forwarding`.

Let us watch the router at work. `tcpdump` records packets, here on all cards (`-i any`) and into a file (`-w`). Then we read the file, with the MAC addresses (`-e`), and let `sed` shorten the lines:

```console
server$ sudo timeout 3 tcpdump -ni any -w /tmp/ping.pcap icmp 2> /dev/null &
$ sleep 1; ping -c 1 10.20.0.80 | head -2
PING 10.20.0.80 (10.20.0.80) 56(84) bytes of data.
64 bytes from 10.20.0.80: icmp_seq=1 ttl=63 time=0.354 ms
server$ wait; tcpdump -enr /tmp/ping.pcap 2> /dev/null | sed -E 's/^\S+ //; s/ethertype.*length [0-9]+: //; s/, id.*//'
enp0s4 In  ifindex 3 52:54:00:00:00:10 192.168.50.10 > 10.20.0.80: ICMP echo request
shop0 Out ifindex 4 52:54:00:00:00:21 192.168.50.10 > 10.20.0.80: ICMP echo request
shop0 In  ifindex 4 52:54:00:00:00:80 10.20.0.80 > 192.168.50.10: ICMP echo reply
enp0s4 Out ifindex 3 52:54:00:00:00:20 10.20.0.80 > 192.168.50.10: ICMP echo reply
```

The same packet appears twice, once coming in and once going out, and then the answer twice. The MAC address is that of the sender on each cable, so it changes on the way. The IP addresses are those of the two ends and stay.

The answer needs a way, too. `shop` can answer us because its default route points to `server`. Without it, our request would arrive, the reply would be lost, and we would see just another timeout. So when a route seems to be right, look at the route in the other direction.

`ttl=63` in the output of `ping` is another trace of the router. Every packet starts with a *time to live*, on Linux 64, and every router subtracts one. At zero the packet is thrown away and the router reports this to the sender, so that packets cannot run in circles forever. `traceroute` makes use of it. It sends packets with a time to live of 1, 2, 3 and so on, and each router on the way gives itself away by the error:

```console
$ traceroute -n 10.20.0.80
traceroute to 10.20.0.80 (10.20.0.80), 30 hops max, 60 byte packets
 1  192.168.50.20  0.365 ms  0.337 ms  0.331 ms
 2  10.20.0.80  0.325 ms  0.345 ms  0.339 ms
```

A line with `* * *` in the middle is a router that does not send these errors, which is common and harmless if later lines appear. `tracepath` does nearly the same and is often installed where `traceroute` is not.

### Names

Now for the first question. Programs do not ask DNS directly. They ask the system for an address, and the system looks at several places, in the order given by the line `hosts` in `/etc/nsswitch.conf`:

```console
$ grep hosts /etc/nsswitch.conf
hosts:          files myhostname resolve [!UNAVAIL=return] dns
$ getent hosts server
192.168.50.20   server
```

`files` comes first. It is the file `/etc/hosts`, a simple list that only counts on this computer, and `server` was found there. `getent hosts` asks in the same way as programs do.

Next comes the *Domain Name System*, a large database that is spread over many servers. Your computer asks one server, the *resolver*. If the resolver does not know the answer, it asks from the top down: the root servers know who is responsible for `.org`, those know who is responsible for `debian.org`, and those know the address of `www.debian.org`. The resolver keeps the answer for as long as the owner allows.

In our office, 192.168.50.20 is a DNS server that knows the shop. `dig` can ask a certain server directly:

```console
$ dig @192.168.50.20 shop.example +noall +answer
shop.example.           300     IN      A       10.20.0.80
```

The number 300 is the *TTL*, the seconds for which the answer may be kept, and `A` means an IPv4 address (`AAAA` is IPv6, `MX` a mail server). So the server knows the answer, but `lab` does not ask it. Whom does it ask?

```console
$ grep -v '^#' /etc/resolv.conf
nameserver 127.0.0.53
options edns0 trust-ad
search .
$ resolvectl dns
Global:
Link 2 (enp0s2): 10.0.2.3
Link 3 (enp0s4):
```

`/etc/resolv.conf` is the traditional place for the DNS servers, one line `nameserver` for each. The line `search` holds domains that are tried with short names. On many systems the file is now written by a program, and your changes would be lost. Here it leads to 127.0.0.53, which is `systemd-resolved` on our own machine. That program asks the real servers, and `resolvectl` shows them. We add ours:

```console
$ sudo resolvectl dns enp0s4 192.168.50.20
$ sudo resolvectl domain enp0s4 example
$ curl -sS http://shop.example/
Fresh bread, 2 euros
$ ping -c 1 shop | head -1
PING shop.example (10.20.0.80) 56(84) bytes of data.
```

The page is there. And because `example` is now a search domain, `shop` alone is enough.

One trap deserves a demonstration. `dig` asks a DNS server, but it does not look into `/etc/hosts`. Somebody once wrote a line there for a test and forgot it:

```console
$ echo "10.20.0.81 shop.example" | sudo tee -a /etc/hosts
10.20.0.81 shop.example
$ dig +short shop.example
10.20.0.80
$ getent hosts shop.example
10.20.0.81      shop.example
$ curl -sS http://shop.example/
curl: (7) Failed to connect to shop.example port 80 after 3069 ms: Could not connect to server
$ sudo sed -i '/shop.example/d' /etc/hosts
```

`dig` shows the right address, and `curl` goes to the wrong one. If the two disagree, compare with `getent`. `host` and `nslookup` are like `dig` in this respect. Some browsers ask a DNS server of their own over HTTPS and may see a third answer.

### How long does a page take?

Now that it works, how fast is it? `curl` can report when each step was finished:

```console
$ curl -s -o /dev/null -w '
> name        %{time_namelookup}
> connected   %{time_connect}
> first byte  %{time_starttransfer}
> all         %{time_total}\n' http://shop.example/
name        0.002108
connected   0.002333
first byte  0.003379
all         0.003443
```

Everything is within milliseconds here, because the machines are neighbours. To see what happens over a long distance, we put an artificial delay of 100 ms for the round trip between two machines and fetched pages of different sizes.

![A page of 100 bytes needs three round trips of 100 ms. Above 14 kB, each further round trip carries twice as much as the one before](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/networking_rounds.svg)

Even 100 bytes take 300 ms. One round trip is needed to ask for the name, one to open the connection, and one to ask for the page. With HTTPS there is another one for the encryption, or two with an older version of TLS.

The steps on the right come from the caution of TCP. The sender does not know how much the line can carry, so it starts with 10 packets of 1448 bytes, waits for the confirmation, then sends 20, then 40. After n round trips it has sent

10 · 1448 · (1 + 2 + 4 + … + 2ⁿ⁻¹) = 14 480 · (2ⁿ − 1) bytes.

How long does a page of 96 kB take? We need 2ⁿ − 1 ≥ 96 000 / 14 480 = 6.6, so n = 3 round trips. Together with the two for the name and the connection that makes 5, or 500 ms. We measured 504. The dashed line is this formula. Above 200 kB the points lie higher, because the receiver accepts only as much as fits into its buffer, and this buffer has to grow first. With a large buffer from the beginning, they followed the line up to 900 kB.

So a faster line does nothing for small pages. What helps is a shorter distance, fewer new connections, and fewer pages to ask for.

### Who sets all this?

We have set a route and a DNS server by hand. Commands like `ip` and `resolvectl` only change the running system. As soon as the connection is started again, or after a reboot, the route is gone:

```console
$ sudo nmcli con up lan
Connection successfully activated (D-Bus active path: /org/freedesktop/NetworkManager/ActiveConnection/4)
$ ip route get 10.20.0.80 | head -1
10.20.0.80 via 10.0.2.2 dev enp0s2 src 10.0.2.15 uid 1000
```

At home you never set any of this, because the network tells every newcomer what to use. The protocol is called DHCP (*Dynamic Host Configuration Protocol*). `server` offers it as well. We only have to tell `lab` to ask:

```console
$ sudo nmcli con mod lan ipv4.method auto ipv4.addresses ""
$ sudo nmcli con up lan
Connection successfully activated (D-Bus active path: /org/freedesktop/NetworkManager/ActiveConnection/5)
$ ip -br addr show enp0s4
enp0s4           UP             192.168.50.115/24 fe80::162c:65eb:ee63:d17b/64
$ ip route show dev enp0s4
10.20.0.0/24 via 192.168.50.20 proto dhcp src 192.168.50.115 metric 100
192.168.50.0/24 proto kernel scope link src 192.168.50.115 metric 100
$ curl -sS http://shop.example/
Fresh bread, 2 euros
```

Address, route and DNS server arrived in one go. The log of the DHCP server shows the conversation:

```console
server$ sudo grep -o 'DHCP[A-Z]*(.*' /var/log/dnsmasq.log
DHCPDISCOVER(enp0s4) 52:54:00:00:00:10
DHCPOFFER(enp0s4) 192.168.50.115 52:54:00:00:00:10
DHCPREQUEST(enp0s4) 192.168.50.115 52:54:00:00:00:10
DHCPACK(enp0s4) 192.168.50.115 52:54:00:00:00:10 lab
```

The newcomer has no address yet, so it calls to everybody: is there a DHCP server (*discover*)? The server makes an *offer*. The newcomer asks for exactly this address (*request*), and the server confirms (*acknowledge*). The address is only lent, here for an hour. Halfway through, the client asks to keep it.

A printer or a server should always have the same address. Set it by hand on the device, or tell the DHCP server which address belongs to its MAC address. This is a *reservation*, and it keeps the list of all addresses in one place.

If no DHCP server answers, some systems give themselves an address that starts with 169.254. It only works on the local cable. When you see one, ask why DHCP did not answer.

### Settings that stay

Which program keeps the settings depends on the distribution, and this is what makes instructions from the internet so confusing.

| Program | Where you find it | Its settings |
| --- | --- | --- |
| NetworkManager | desktops, Fedora, RHEL and its relatives | `nmcli`, `nmtui`, files in `/etc/NetworkManager/system-connections/` |
| netplan | Ubuntu, cloud images of Debian | `/etc/netplan/*.yaml`, hands them to one of its neighbours in this table |
| systemd-networkd | small servers, containers | `/etc/systemd/network/*.network` |
| ifupdown | traditional Debian servers | `/etc/network/interfaces` |

`nmcli dev status` shows which cards NetworkManager takes care of, and `networkctl` does the same for systemd-networkd. A card should have only one master.

NetworkManager works with *connections*, which are sets of settings for a card. We used one called `lan`. Let us give it a fixed address again, this time with everything that belongs to it:

```console
$ sudo nmcli con mod lan ipv4.method manual ipv4.addresses 192.168.50.10/24 \
>     ipv4.routes "10.20.0.0/24 192.168.50.20" ipv4.dns 192.168.50.20
$ sudo nmcli con up lan
Connection successfully activated (D-Bus active path: /org/freedesktop/NetworkManager/ActiveConnection/6)
$ nmcli dev status
DEVICE  TYPE      STATE                   CONNECTION
enp0s4  ethernet  connected               lan
lo      loopback  connected (externally)  lo
enp0s2  ethernet  unmanaged               --
$ curl -sS http://shop.example/
Fresh bread, 2 euros
```

`con mod` only writes the settings down, and `con up` puts them to use. In most networks you would add `ipv4.gateway` for the default route. With DHCP, `ipv4.ignore-auto-dns yes` keeps your own DNS servers in place of the ones that are offered. If you edit the files by hand, `nmcli con reload` reads them again. `nmtui` offers the most important settings in a menu.

The card to the internet is under netplan on this machine, and its file is short:

```console
$ sudo cat /etc/netplan/50-cloud-init.yaml
network:
  version: 2
  ethernets:
    enp0s2:
      match:
        macaddress: "52:54:00:00:00:01"
      dhcp4: true
      dhcp6: true
      set-name: "enp0s2"
```

A fixed address would have lines `addresses:`, `routes:` and `nameservers:` instead of `dhcp4: true`. `sudo netplan try` applies the file and takes it back after two minutes if you do not confirm.

That is a good habit in general. A mistake in the network of a distant server also cuts your own SSH session. [Firewalls](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md) shows how to arrange that a change is taken back by itself.

### When it does not work

The error message already says which of the four questions was not answered. Here they are side by side:

```console
$ curl -sS http://shoop.example/
curl: (6) Could not resolve host: shoop.example
$ sudo unshare --net ping -c 1 10.20.0.80
ping: connect: Network is unreachable
$ nc -zvw 5 192.168.50.77 80
nc: connect to 192.168.50.77 port 80 (tcp) failed: No route to host
$ nc -zvw 5 10.20.0.80 81
nc: connect to 10.20.0.80 port 81 (tcp) failed: Connection refused
$ nc -zvw 2 10.99.0.1 80
nc: connect to 10.99.0.1 port 80 (tcp) timed out: Operation now in progress
```

(`unshare --net` starts a program in an empty network without any route.)

| Message | What it means | Where to look |
| --- | --- | --- |
| Could not resolve host, Name or service not known | the name has no address | `resolvectl status`, `getent hosts`, `dig` |
| Network is unreachable | no route matches, not even a default | `ip route`, `ip -br addr` |
| No route to host | nobody at the next stop has this address, or a firewall refuses | `ip neigh` |
| Connection refused | the computer was reached, but no program listens on this port | `ss -tln` over there, see [Ports](https://github.com/djeada/Linux-Notes/blob/main/notes/ports.md) |
| timed out | the packet or its answer got lost | `ip route get`, [firewalls](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md), `tcpdump` |

"Connection refused" is almost good news, because everything up to the other computer works.

If there is no clear message, go from near to far. Is the card up and does it have an address (`ip -br addr`)? Does the gateway answer `ping`? Does an address on the internet answer, such as 8.8.8.8? Does a name? The first step that fails shows the place. If the gateway answers and 8.8.8.8 does not, look at the default route and at the router. If 8.8.8.8 answers and names fail, it is DNS. Then compare `dig debian.org` with `dig @8.8.8.8 debian.org`. If only the second one works, your resolver is the problem. One caveat: some machines do not answer `ping` on purpose, so a missing answer alone proves little.

A timeout is the worst case, since it tells you nothing. Then record what really happens, on both ends if you can. Is the request leaving? Does it arrive? Does an answer leave? Here is a complete visit to the shop, seen from `lab`:

```console
$ sudo timeout 3 tcpdump -pni enp0s4 -w /tmp/web.pcap port 53 or port 80 2> /dev/null &
$ sleep 1; sudo resolvectl flush-caches; curl -sS http://shop.example/
Fresh bread, 2 euros
$ wait; tcpdump -qnr /tmp/web.pcap 2> /dev/null | cut -d' ' -f3- | cut -c1-90
192.168.50.10.44376 > 192.168.50.20.53: UDP, length 41
192.168.50.10.34188 > 192.168.50.20.53: UDP, length 41
192.168.50.20.53 > 192.168.50.10.44376: UDP, length 57
192.168.50.20.53 > 192.168.50.10.34188: UDP, length 41
192.168.50.10.51560 > 10.20.0.80.80: tcp 0
10.20.0.80.80 > 192.168.50.10.51560: tcp 0
192.168.50.10.51560 > 10.20.0.80.80: tcp 0
192.168.50.10.51560 > 10.20.0.80.80: tcp 76
10.20.0.80.80 > 192.168.50.10.51560: tcp 0
10.20.0.80.80 > 192.168.50.10.51560: tcp 185
...
10.20.0.80.80 > 192.168.50.10.51560: tcp 0
```

First come the two questions to DNS, one for each kind of address, and their answers. Then the connection is opened with three empty packets. The request has 76 bytes, and the answer follows, ending with some empty packets that close the connection. In a broken case one of these lines is missing, and it tells you who did not answer.

You can combine the filters: `host 192.168.50.20 and port 443`, or `not port 22` to leave out your own SSH session. `-c 100` stops after 100 packets. A file written with `-w` can also be opened in Wireshark, which explains every field. Captures contain what people do and sometimes their passwords, so only record on networks where you are allowed to.

If you follow older instructions, you will meet commands that many systems no longer install:

| Old | Now |
| --- | --- |
| `ifconfig` | `ip addr`, `ip link`, `ip -s link` for the counters |
| `route -n` | `ip route` |
| `arp -n` | `ip neigh` |
| `netstat -tulpn` | `ss -tulpn` |

### Exercises

**1.** A host has these routes. Where does it send packets for 10.20.5.9, for 10.20.9.9 and for 8.8.8.8?

```text
default via 192.168.1.1 dev eth0
10.20.0.0/16 via 192.168.1.2 dev eth0
10.20.5.0/24 via 192.168.1.3 dev eth0
192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.10
```

<details>
<summary>Answer</summary>

To 192.168.1.3, to 192.168.1.2 and to 192.168.1.1. The first address matches three lines (`default` matches everything), and the longest prefix, /24, wins. The second does not match 10.20.5.0/24, so /16 is the longest. The last one is only covered by the default route.

</details>

**2.** By mistake, a computer was given 192.168.50.10/16 instead of /24. Which addresses does it now think are near, and what happens when it wants to talk to 192.168.7.5, which is really behind the router?

<details>
<summary>Answer</summary>

It takes 192.168.0.0 to 192.168.255.255 for its own cable. So it does not send the packets to the router but asks by ARP who has 192.168.7.5. Nobody on the cable answers, and after three seconds you get "No route to host". Its own network and the internet still work, which makes this mistake hard to find. `ip route get 192.168.7.5` shows it at once, because `via` is missing.

</details>

**3.** SSH to a server works, but `scp` of a large file hangs, and some web pages load only halfway. A VPN is in between. Try `ping -c 1 -M do -s 1472 server` and then the same with 1473. What do you see, and what does it have to do with the problem?

<details>
<summary>Answer</summary>

The first one is answered, the second one fails with "Message too long". `-M do` forbids cutting the packet into pieces. 1472 bytes of data plus 8 bytes for ICMP and 20 for IP are 1500, the largest packet on Ethernet, its *MTU*. A VPN needs some bytes of each packet for itself, so less fits through, for example 1420. Normally a router reports a packet that is too large, and the sender uses smaller ones. If a firewall blocks these reports, small packets pass and large ones disappear without a word. Look for the largest size that still works, and set the MTU of the VPN accordingly. Better still, allow the ICMP messages.

</details>

**4.** `lab` and `shop` can reach each other. Now you run `sudo ip link set enp0s4 down` and right after that `up`. Which of the settings survive? Think of the address, the route to 10.20.0.0/24 that was added with `ip route add`, and the MAC address.

<details>
<summary>Answer</summary>

The MAC address belongs to the card and stays. The IPv4 address stays, too, and with it the route to the own network, which comes back. The other route is deleted by the kernel when the card goes down, and does not return by itself. If NetworkManager or another program looks after the card, it starts the connection again and sets everything it has written down. This is a good reason to put routes there and not into a script with `ip route add`.

</details>

**5.** You move a web site to a new address and change the entry in DNS. The TTL was 86400. How long do you have to keep the old server running, and what could you have done two days earlier?

<details>
<summary>Answer</summary>

86400 seconds are a day. A resolver that asked just before the change may give out the old address for that long, so keep the old server for at least a day, and better longer, because some programs remember addresses without looking at the TTL. Two days earlier you could have lowered the TTL to 300. After a day everybody would have had the entry with the short time, and the move itself would have been over in five minutes.

</details>
