## SSH and SCP

The web shop of Ada's bakery runs on a server in a data centre. She has never seen the machine. To restart a program or change a page, she has to get a shell on it from her laptop, through a network in which she trusts nobody. The first tool for this, `telnet`, sent every key press as it was, including those of the password. Anybody on the way could read along, and anybody could pretend to be the server.

SSH, the *secure shell*, answers three questions before the first character is sent. Which keys do we use to talk, so that nobody else understands us? Am I really connected to my server? And is this really Ada? If you know which question is being asked, you understand its prompts, its files and most of its error messages. All the rest, copying files or reaching a hidden database, are things that travel through this one connection.

In the examples, Ada sits at the machine `lab`, and her server is called `server`.

### The first connection

```console
$ ssh server hostname
The authenticity of host 'server (192.168.50.20)' can't be established.
ED25519 key fingerprint is SHA256:V70H3dN9fLMP5BXLevrRBfH073U+HwzMt8iQTg6zOu4.
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?  yes
Warning: Permanently added 'server' (ED25519) to the list of known hosts.
ada@server's password:
server
```

`ssh server` alone opens a shell on the server, and `exit` leaves it. With a command after the name, it runs only this command. The user name is the same as on your own computer, otherwise write `ssh ada@server` or `ssh -l ada server`.

The question in the middle appears once for each new server, and most people type `yes` without reading. What does it ask? Every server has a pair of keys, the *host key*, made when SSH was installed. (If you do not know how a pair of keys works, read [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md) first.) The server proves with a signature that it has the private key. But `ssh` has never seen this server, so it cannot know if the key is the right one. It shows the *fingerprint*, and you have to compare it with one that you got in another way: from the web console of your provider, from the person who has installed the server, or on the server itself:

```console
server$ ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
256 SHA256:V70H3dN9fLMP5BXLevrRBfH073U+HwzMt8iQTg6zOu4 root@server (ED25519)
```

They are the same, so nobody sits in between. You can also paste the fingerprint in place of `yes`, and `ssh` does the comparing. From now on the key is in the file `~/.ssh/known_hosts`, and there are no more questions, as long as the server shows the same key.

One day you may see this instead. We have given the server a new host key, as it happens when a machine is installed again:

```console
server$ sudo rm /etc/ssh/ssh_host_*
server$ sudo ssh-keygen -A
ssh-keygen: generating new host keys: RSA ECDSA ED25519
server$ sudo systemctl restart ssh
$ ssh server hostname
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
IT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!
Someone could be eavesdropping on you right now (man-in-the-middle attack)!
It is also possible that a host key has just been changed.
The fingerprint for the ED25519 key sent by the remote host is
SHA256:fBHWBawWWFsB1HPTXuk1Q4uMBXwspQPl6kprzcE7Eyo.
Please contact your system administrator.
Add correct host key in /home/ada/.ssh/known_hosts to get rid of this message.
Offending ECDSA key in /home/ada/.ssh/known_hosts:3
  remove with:
  ssh-keygen -f '/home/ada/.ssh/known_hosts' -R 'server'
Host key for server has changed and you have requested strict checking.
Host key verification failed.
```

There are two possible reasons, a new installation or somebody who pretends to be your server, and `ssh` cannot tell which. You can. If you know the reason and have compared the new fingerprint, remove the old key and connect again:

```console
$ ssh-keygen -R server
# Host server found: line 1
# Host server found: line 2
# Host server found: line 3
/home/ada/.ssh/known_hosts updated.
Original contents retained as /home/ada/.ssh/known_hosts.old
$ ssh server hostname
The authenticity of host 'server (192.168.50.20)' can't be established.
ED25519 key fingerprint is SHA256:fBHWBawWWFsB1HPTXuk1Q4uMBXwspQPl6kprzcE7Eyo.
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?  yes
Warning: Permanently added 'server' (ED25519) to the list of known hosts.
ada@server's password:
server
```

Do not delete the whole file, and do not switch the check off with `StrictHostKeyChecking=no`, as many answers on the internet suggest. For scripts there is `accept-new`, which accepts unknown servers and still refuses changed ones.

### How two strangers agree on a secret

The first question, the one about the keys, was answered before you saw anything, and the way is so nice that it is worth a minute. Laptop and server have never met. Everything that they say can be heard. How can they agree on a secret key?

Here is the idea of Diffie and Hellman with small numbers. Both know a base, 5, and a prime number, 23, and so does everybody else. Ada invents a secret number, 6. The server invents 15. Each sends 5 to the power of the secret, but only the remainder after dividing by 23:

```console
$ python3 -c 'print(pow(5, 6, 23), pow(5, 15, 23))'
8 19
$ python3 -c 'print(pow(19, 6, 23), pow(8, 15, 23))'
2 2
```

Ada has sent 8 and the server 19. Now each takes the number of the other to the power of its own secret, and both get 2, because (5¹⁵)⁶ and (5⁶)¹⁵ are the same. The listener knows 5, 23, 8 and 19, and would have to find out which power of 5 leaves 8. With 23 you can try them all. With numbers of hundreds of digits, or with points on a curve as SSH uses them, you cannot.

From this secret both calculate the keys for the connection, and afterwards they forget it. That is why a stolen host key does not help to read connections that were recorded earlier. The host key only signs the exchange. It encrypts nothing. We can watch it with `-v`:

```console
$ ssh -v server true 2>&1 | grep -E 'Remote protocol|kex: algorithm|kex: server|host key:|Authenticated'
debug1: Remote protocol version 2.0, remote software version OpenSSH_10.0p2 Debian-7+deb13u4
debug1: kex: algorithm: mlkem768x25519-sha256
debug1: kex: server->client cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
debug1: Server host key: ssh-ed25519 SHA256:fBHWBawWWFsB1HPTXuk1Q4uMBXwspQPl6kprzcE7Eyo
Authenticated to server ([192.168.50.20]:22) using "password".
```

The name of the method, `mlkem768x25519`, has two parts. `x25519` is Diffie and Hellman on a curve. `mlkem768` is a newer method that a future quantum computer should not be able to break either. Using both costs nothing you would notice, and it protects what is being recorded today. OpenSSH has done something of this kind by default since version 9.0. If a server is so old that it cannot, versions from 10.1 on print a warning.

### A key instead of a password

The third question, "is this really Ada?", can be answered with a password. The server sees the password then, and so does everybody who guesses it. A server on the internet gets guesses all day long. It is better to use a pair of keys here as well:

```console
$ ssh-keygen -t ed25519 -C ada@laptop -f ~/.ssh/id_ed25519
Generating public/private ed25519 key pair.
Enter passphrase for "/home/ada/.ssh/id_ed25519" (empty for no passphrase):
Enter same passphrase again:
Your identification has been saved in /home/ada/.ssh/id_ed25519
Your public key has been saved in /home/ada/.ssh/id_ed25519.pub
The key fingerprint is:
SHA256:pnBAsFDtdeO6iR+FRzcfggRGgagzlgRQEa0vNEdSMbA ada@laptop
The key's randomart image is:
+--[ED25519 256]--+
|*oBX=+=o.        |
| oo+=o..o.       |
|..E=.. oo.+ .    |
|+o+ o. o.. + .   |
|.+ +. o.S   .    |
|  . .o.=         |
|   . .oo         |
|    . o.         |
|     ..          |
+----[SHA256]-----+
$ ls -l ~/.ssh
total 20
-rw------- 1 ada ada  85 Dec 27 13:24 authorized_keys
-rw------- 1 ada ada 444 Dec 28 09:00 id_ed25519
-rw-r--r-- 1 ada ada  92 Dec 28 09:00 id_ed25519.pub
-rw------- 1 ada ada 978 Dec 28 09:00 known_hosts
-rw------- 1 ada ada 142 Dec 28 09:00 known_hosts.old
```

Ed25519 is the default since OpenSSH 9.5 and the right choice. Use RSA (`-t rsa`, 3072 bits if you do not say otherwise) only for old devices that know nothing else. Always make a key on the computer on which you will use it. A web site that offers to generate one for you knows your private key.

The passphrase protects the file with the private key if somebody copies it. We come to the question of how often you have to type it. The server gets the *public* key, one line in the file `~/.ssh/authorized_keys` of the user as whom you want to log in. `ssh-copy-id` puts it there, and for this it needs your password a last time:

```console
$ ssh-copy-id server
/usr/bin/ssh-copy-id: INFO: Source of key(s) to be installed: "/home/ada/.ssh/id_ed25519.pub"
/usr/bin/ssh-copy-id: INFO: attempting to log in with the new key(s), to filter out any that are already installed
/usr/bin/ssh-copy-id: INFO: 1 key(s) remain to be installed -- if you are prompted now it is to install the new keys
ada@server's password:

Number of key(s) added: 1

Now try logging into the machine, with: "ssh 'server'"
and check to make sure that only the key(s) you wanted were added.
$ ssh server 'tail -n 1 ~/.ssh/authorized_keys'
Enter passphrase for key '/home/ada/.ssh/id_ed25519':
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJbm07EAUUAr0StezM7+KwlRpE4B9vpPmoiiR2mMm3I2 ada@laptop
```

What did Ada send to prove who she is? Not the private key, and not the passphrase, which only opens the file on her own laptop. She signed a text that contains a number from the key exchange of this very connection, and the server checked the signature with the public key. So a server that has been broken into learns nothing with which somebody could log in as Ada elsewhere. This is the great advantage over a password. The log of the server names the key that was used:

```console
server$ sudo journalctl -u ssh -o cat | grep Accepted | tail -n 1
Accepted publickey for ada from 192.168.50.10 port 55082 ssh2: ED25519 SHA256:pnBAsFDtdeO6iR+FRzcfggRGgagzlgRQEa0vNEdSMbA
```

Both sides are strict about permissions. `ssh` refuses a private key that others may read:

```console
$ chmod 644 ~/.ssh/id_ed25519
$ ssh -o PasswordAuthentication=no server hostname
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/home/ada/.ssh/id_ed25519' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/home/ada/.ssh/id_ed25519": bad permissions
ada@server: Permission denied (publickey,password).
$ chmod 600 ~/.ssh/id_ed25519
```

And the server silently ignores `authorized_keys` if somebody else could have written to it, that is, if the file, the directory `~/.ssh` or your home directory is writable for the group or for others. (The setting is called `StrictModes`.) On the client you see only "Permission denied". The reason is in the log of the server.

### The agent

Typing the passphrase for each connection would be so annoying that people leave it empty. The *agent* is a program that keeps the opened key in memory. You type the passphrase once:

```console
$ eval "$(ssh-agent)"
Agent pid 800
$ ssh-add
Enter passphrase for /home/ada/.ssh/id_ed25519:
Identity added: /home/ada/.ssh/id_ed25519 (ada@laptop)
$ ssh-add -l
256 SHA256:pnBAsFDtdeO6iR+FRzcfggRGgagzlgRQEa0vNEdSMbA ada@laptop (ED25519)
$ ssh server hostname
server
```

`ssh` does not get the key from the agent. It hands over what is to be signed and gets the signature back. On a desktop an agent usually runs from the login on, and you need only `ssh-add`, or not even that. `ssh-add -t 1h` forgets the key after an hour, and `ssh-add -D` at once.

With `ssh -A` you can take the agent along to the server, to go on from there to a third machine. But then root on the server can use your agent too, as long as you are connected. For this purpose there is a better way, `-J`, which we will meet below.

### A name for every server

Soon you have ten servers with different users, ports and keys. The file `~/.ssh/config` remembers them. (`HostName` can also be a number such as 192.168.50.20.)

```console
$ cat <<'END' > ~/.ssh/config
> Host shop
>     HostName server
>     User ada
>     Port 22
>     IdentityFile ~/.ssh/id_ed25519
> 
> Host *
>     ServerAliveInterval 60
> END
$ ssh shop hostname
server
$ ssh -G shop 2> /dev/null | grep -E '^(hostname|user|port|serveralive|identityfile)'
user ada
hostname server
port 22
serveralivecountmax 3
serveraliveinterval 60
identityfile ~/.ssh/id_ed25519
userknownhostsfile /home/ada/.ssh/known_hosts /home/ada/.ssh/known_hosts2
```

From now on `ssh shop` is enough, and `scp`, `sftp`, `rsync` and `git` know the name as well. `ssh -G` prints what would be used, without connecting.

One rule surprises everybody: for each setting, the *first* value that fits wins, not the last. So put the special cases at the top and `Host *` at the end. `ServerAliveInterval 60` asks the server every minute whether it is still there. This keeps connections open that a router would otherwise forget, and ends dead ones. Options on the command line count more than the file: `-p 2222` for another port, `-i FILE` for another key, `-F FILE` for another configuration, `-v` for messages.

### Commands on the other side

`ssh` passes on the output, the input and the exit status of a command. So it works in pipes and scripts like any other program:

```console
$ ssh shop 'exit 3'
$ echo $?
3
$ tar -czf - site | ssh shop 'tar -tzf - | wc -l'
3
$ ssh shop "echo $HOSTNAME"
lab
$ ssh shop 'echo $HOSTNAME'
server
```

The last two lines differ only in the quotes. In double quotes your own shell replaces the variable before `ssh` starts. In single quotes the text arrives unchanged, and the shell on the server replaces it. There are always two shells at work, and this is the reason why file names with spaces need quoting twice. If the connection itself fails, the status is 255.

With a command, there is no terminal on the other side. Programs such as `top`, and `sudo` when it asks for a password, need one, and `-t` provides it: `ssh -t shop top`. Even programs with windows are possible. With `ssh -X` they run on the server and appear on your screen, slowly.

### Copying files

The three programs for this all use the same connection, the same keys and the same names from the configuration. `scp` is like `cp`. The colon makes the difference between a local file and one on the server:

```console
$ ls site
index.html
main.css
$ scp site/index.html shop:/tmp/
$ scp shop:/etc/hostname server-name.txt
$ scp -r site shop:/tmp/pages
$ scp -r site shop:/tmp/pages
$ ssh shop 'find /tmp/pages -type f | sort'
/tmp/pages/index.html
/tmp/pages/main.css
/tmp/pages/site/index.html
/tmp/pages/site/main.css
```

Upload, download, a whole directory. The last one we did twice, and now there is a `pages/site` inside `pages`. As with `cp -r`, it makes a difference if the target exists already. Another port is `-P 2222` with a capital letter, since `-p` keeps the times and permissions.

`sftp` is for looking around first. It has its own prompt with `ls`, `cd`, `mkdir`, `rm`, `rmdir`, `rename`, `chmod`, `get` to fetch and `put` to send. The same names with an `l` in front, such as `lcd` and `lls`, mean your own side. With `-b` it reads the commands from a file:

```console
$ sftp -b - shop <<'END'
> cd /tmp
> mkdir new
> put site/index.html new/start.html
> ls -l new
> END
sftp> cd /tmp
sftp> mkdir new
sftp> put site/index.html new/start.html
sftp> ls -l new
-rw-rw-r--    ? ada      ada            21 Dec 28 09:00 new/start.html
```

Graphical programs such as FileZilla, WinSCP and most file managers speak the same protocol, with an address like `sftp://ada@server`. In older texts `scp` is a protocol of its own. Since OpenSSH 9.0 the program `scp` uses SFTP underneath. You notice this only with old or tiny devices that have no SFTP, where `scp -O` brings back the old way.

`rsync` is for everything that you copy more than once. It compares both sides first and sends only what is different:

```console
$ rsync -av site/ shop:site/
sending incremental file list
created directory site
./
index.html
main.css

sent 228 bytes  received 84 bytes  624.00 bytes/sec
total size is 43  speedup is 0.14
$ echo "Cake, 3 euros" >> site/index.html
$ rsync -av site/ shop:site/
sending incremental file list
index.html

sent 183 bytes  received 41 bytes  448.00 bytes/sec
total size is 57  speedup is 0.25
```

Mind the slash after `site`. With it you mean the content of the directory, without it the directory itself. `rsync` has to be installed on both sides, and SSH options go into `-e`, for example `-e 'ssh -p 2222'`. More about it, such as `--delete` and `-n` for trying first, is in [Files and Directories](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md).

Does it matter which one you take? For one large file no, for many small ones very much. We copied up to 200 files of 1 kB over a line on which a packet needs 25 ms in each direction, so that an answer takes 50 ms:

![The time grows with every file for scp, and stays almost the same for rsync and for tar through ssh](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ssh_copy.svg)

200 files take 41 seconds with `scp`, and about one second with `rsync` or with `tar` through a pipe as above. `scp` opens, writes and closes each file and waits for the answer each time, four times 50 ms for each file. The amount of data does not matter here, only the number of questions. The other two send everything in one stream.

### Tunnels

The shop has a page with all orders. It listens only on the server itself, on `localhost:8080`, and that is a good thing, because it asks for no password. How does Ada see it from her laptop?

```console
$ curl -sS --max-time 3 http://server:8080/
curl: (7) Failed to connect to server port 8080 after 0 ms: Could not connect to server
$ ssh -f -N -L 9000:localhost:8080 shop
$ curl -s http://localhost:9000/
17 orders today
```

`-L 9000:localhost:8080` says: open port 9000 here, and whatever arrives there, take it through the connection and deliver it to `localhost:8080`, *as seen from the server*. (`-N` means no command, and `-f` goes into the background.) For the program on the server, the visitor comes from the server itself. The second part can also be another machine that only the server can reach, `-L 9000:database:5432`.

![Four ways through one connection: -L opens a port on the laptop, -R opens one on the server, -D asks for the goal each time, and -J goes on to a second machine](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ssh_tunnels.svg)

`-R` is the opposite direction. The port is opened on the server and leads to the laptop. So a colleague on the server can look at a draft that exists only on Ada's laptop, although nobody can reach the laptop from outside:

```console
$ ssh -f -N -o ExitOnForwardFailure=yes -R 3000:localhost:3000 shop
server$ curl -s http://localhost:3000/
Christmas cake, 9 euros
```

(Without `ExitOnForwardFailure`, `ssh` goes into the background before the port on the server is open, and it stays there even if the port was taken already. In scripts you want to know that.)

`-D 1080` opens a port that speaks SOCKS, a protocol in which the browser says for each connection where it wants to go. With this setting in the browser, you surf as if you were sitting at the server:

```console
$ ssh -f -N -D 1080 shop
$ curl -s --socks5-hostname localhost:1080 http://localhost:8080/
17 orders today
$ ss -tln | grep -E ':(9000|1080) ' | sort
LISTEN       0            128                        [::1]:1080                     [::]:*
LISTEN       0            128                        [::1]:9000                     [::]:*
LISTEN       0            128                    127.0.0.1:1080                  0.0.0.0:*
LISTEN       0            128                    127.0.0.1:9000                  0.0.0.0:*
$ pkill -f 'ssh -f -N'
```

The list of ports shows that both listen on `127.0.0.1` only. Your colleagues in the same network cannot use them, which is what you want in most cases. (`-L 0.0.0.0:9000:...` opens it to all. For `-R` the server decides, with the setting `GatewayPorts`, which is off.)

The fourth kind is the one that you will need most often. In many companies the interesting machines cannot be reached from outside, only one *jump host* can. Behind our server there is a machine `vault`:

```console
$ ssh -o ConnectTimeout=3 vault hostname
ssh: Could not resolve hostname vault: Name or service not known
$ ssh -J shop vault hostname
The authenticity of host 'vault (<no hostip for proxy command>)' can't be established.
ED25519 key fingerprint is SHA256:d5IcG5t/A2dvZewszbgZqMfYthKYfNG1GdMn8kKLGW0.
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?  yes
Warning: Permanently added 'vault' (ED25519) to the list of known hosts.
vault
```

`-J` connects to the jump host and from there on to the goal. But the second connection starts at your laptop and goes *through* the first. The jump host passes on encrypted packets and sees neither the content nor your keys. In the configuration it is one line, `ProxyJump shop`.

Tunnels are so practical that they also make holes. Whoever may log in can lead a port from inside to the outside, past every firewall. Ask before you do that at work.

### Closing the door

Robots search the internet for SSH servers all day long, and they try the names `root` and `admin` with common passwords. We play such a robot, with a second address of our laptop. It tries five passwords at the same time and then a sixth:

```console
$ for i in 1 2 3 4 5; do ssh -b 192.168.50.66 -o NumberOfPasswordPrompts=1 root@server true 2> /dev/null & done; wait
$ ssh -b 192.168.50.66 root@server true 2>&1 | tail -n 1
Connection closed by 192.168.50.20 port 22
server$ sudo journalctl -u ssh -o cat | grep penalty | tail -n 1
drop connection #0 from [192.168.50.66]:37897 on [192.168.50.20]:22 penalty: failed authentication
```

The sixth attempt is not even asked for a password. (The client says `closed` or `reset`, depending on who is faster.) Since OpenSSH 9.8 the server does this by default. Each failure costs an address five seconds, and from 15 seconds on nobody is let in from there until the time is over. (The setting is `PerSourcePenalties`. On older systems the program `fail2ban` reads the log and blocks such addresses in the [firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md).)

This slows a robot down, but there are many robots, and each has its own address. The most useful step is not to accept passwords any more. The settings of the server are in `/etc/ssh/sshd_config`, with a `d` for *daemon*. (`ssh_config` without the `d` is for the client.) Do not change this file, but add your own in the directory next to it:

```console
server$ cat <<'END' | sudo tee /etc/ssh/sshd_config.d/00-bakery.conf
> PermitRootLogin no
> PasswordAuthentication no
> KbdInteractiveAuthentication no
> AllowUsers ada
> END
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers ada
server$ sudo sshd -t && sudo systemctl reload ssh
```

Root has to log in as somebody else first and use `sudo`, so that the log shows who it was. (The default is `prohibit-password`, which lets root in with a key. `sshd` also calls it `without-password`.) Passwords are off, and with them the *keyboard interactive* method, which on many systems asks for the same password under another name. `AllowUsers` is a list of those who may log in at all. On the client it looks like this:

```console
$ ssh -o PubkeyAuthentication=no shop true
ada@server: Permission denied (publickey).
$ ssh root@server true
root@server: Permission denied (publickey).
```

A mistake here can lock you out, and there is no way back without a console. Three habits protect you. Run `sshd -t` before the reload, which finds typing errors. Keep the session open in which you have made the change, because existing sessions stay alive. And try a new login from a second window before you close the first.

`sshd -T` prints what really counts:

```console
server$ sudo sshd -T | grep -E '^(permitroot|passwordauth|kbdinter|allowusers|maxauth)'
maxauthtries 6
permitrootlogin no
passwordauthentication no
kbdinteractiveauthentication no
allowusers ada
```

This is more than a formality, because here too the first value wins. The main file reads the directory at its beginning, in alphabetical order. If `50-cloud-init.conf` says `PasswordAuthentication yes`, a `no` in a file `60-mine.conf` or at the end of the main file changes nothing, and you will not get an error. That is why ours starts with `00`.

A key can be allowed to do less than its owner. Ada's laptop makes a backup of the pages every night, with a key that has no passphrase, because nobody is there to type one. If it is stolen, it should not open a shell. In `authorized_keys`, options in front of the key take care of that:

```console
$ ssh-keygen -q -t ed25519 -N '' -C backup -f ~/.ssh/backup
$ echo "restrict,command=\"tar -czf - site\" $(cat ~/.ssh/backup.pub)" | ssh shop 'cat >> ~/.ssh/authorized_keys'
$ ssh -F none -o IdentityAgent=none -i ~/.ssh/backup ada@server 'rm -rf site' | tar -tzf -
site/
site/index.html
site/main.css
```

She asked for `rm -rf site` and got the archive. Whatever is asked with this key, the server runs only the command in the file, and `restrict` switches off tunnels and all the other extras. For users who should only exchange files there is something similar for the whole account:

```text
Match Group customers
    ChrootDirectory /srv/customers/%u
    ForceCommand internal-sftp
    AllowTcpForwarding no
```

(`%u` is the name of the user. The directory must belong to root, and nobody else may write to it, otherwise `sshd` refuses the login. The user gets a directory of his own inside.)

What about another port than 22? It keeps the simple robots away, and the log becomes shorter. It does not make anything safer, see [Ports](https://github.com/djeada/Linux-Notes/blob/main/notes/ports.md) for how to do it and for what is different on Ubuntu and in the Red Hat family. On those, by the way, the service is called `sshd` and not `ssh`. If there is none, install `openssh-server`, and `sudo systemctl enable --now ssh`.

### When it does not work

The text of the error says how far you got:

```console
$ ssh -o ConnectTimeout=3 192.168.50.99 true
ssh: connect to host 192.168.50.99 port 22: Connection timed out
$ ssh -p 2222 server true
ssh: connect to host server port 2222: Connection refused
$ ssh nowhere true
ssh: Could not resolve hostname nowhere: Name or service not known
```

| Message | How far | Look at |
| --- | --- | --- |
| `Could not resolve hostname` | no address | the name, `~/.ssh/config`, DNS |
| `Connection timed out`, `No route to host` | no answer | the address, a firewall, is the machine on? |
| `Connection refused` | machine answers, no program on this port | the port, `systemctl status ssh` |
| `Host key verification failed` | the key is new or has changed | the fingerprint, see above |
| `Permission denied (publickey)` | the server does not accept you | user name, key, permissions |

For the last one, ask both sides. `ssh -v` shows which keys were offered. The log of the server, `sudo journalctl -u ssh`, shows why they were refused, for example `bad ownership or modes`, or that the user is not in `AllowUsers`. The client is not told, on purpose, because it could be an attacker.

### Other ways to move files

FTP is older than SSH and sends name, password and files unencrypted. You still find it on old devices. *FTPS* is FTP with TLS, and in spite of the name it has nothing to do with SFTP. SMB, the shared folders of Windows, and [NFS](https://github.com/djeada/Linux-Notes/blob/main/notes/nfs.md) are for something else: a directory on a server that many people use as if it were on their own disk. On Linux you mount an SMB share with `mount -t cifs`. Between your own machines, with a line that you do not trust, stay with SSH. If you miss the directory, `sshfs shop:/srv /mnt` mounts one over SFTP, which is good for editing a few files and slow for everything else.

### Exercises

**1.** There is a file `price list.txt` on the server. `ssh shop cat "price list.txt"` complains about two files that do not exist. Why, and how is it written correctly?

<details>
<summary>Answer</summary>

```console
$ ssh shop 'echo "Rye 3, wheat 2" > "price list.txt"'
$ ssh shop cat "price list.txt"
cat: price: No such file or directory
cat: list.txt: No such file or directory
$ ssh shop 'cat "price list.txt"'
Rye 3, wheat 2
```

Your own shell removes the quotes. `ssh` joins the words with spaces and sends `cat price list.txt`, and the shell on the server divides this into three words. The outer quotes are for the first shell, the inner ones for the second.

</details>

**2.** Ada's laptop is stolen. The key on it has a passphrase. What does she have to do, and how much time does she have?

<details>
<summary>Answer</summary>

She removes the line with this key from `~/.ssh/authorized_keys` on every server where it is, and also from services such as GitHub. Then she makes a new key on the new computer. She finds the right line by its comment, `ada@laptop`, which is a good reason for having one key for each computer and not one for all. The passphrase gives her time, because the thief has to try them one after the other. If the laptop was only asleep with the key in the agent, she has none.

</details>

**3.** `ssh -L 5433:db.internal:5432 shop` leads to a database behind the server. Which part of the way is encrypted, and what does the database think where the connection comes from?

<details>
<summary>Answer</summary>

Only the part between the laptop and the server is in the tunnel. From there on it is a normal connection to `db.internal`, encrypted only if the database does it itself. For the database it comes from the address of the server. So its log and its access rules see the server and not Ada.

</details>

**4.** A script with `ssh shop ...` works when you start it, and fails with "Permission denied (publickey)" when `cron` does. The key has a passphrase. What is missing, and what is the clean solution?

<details>
<summary>Answer</summary>

Your shell knows the agent through the variable `SSH_AUTH_SOCK`, and `cron` starts the script without it. So `ssh` would need the passphrase, and nobody is there to type it. The clean solution is a second key without a passphrase for this one job, which can do nothing else because of `restrict,command="..."` on the server. Add `-o BatchMode=yes` in scripts. Then `ssh` never asks anything and fails at once instead of waiting.

</details>

**5.** A program calls `ssh shop true` a hundred times. Over a slow line each call takes a good part of a second, although nothing is transferred. Try these lines in `~/.ssh/config` under `Host shop` and measure with `time` before and after: `ControlMaster auto`, `ControlPath ~/.ssh/master-%C`, `ControlPersist 10m`.

<details>
<summary>Answer</summary>

The first call opens the connection and leaves it open for ten minutes, and the others go through it, without a new key exchange and login. On the slow line of the figure above, a call took 0.66 seconds before and 0.10 seconds afterwards. `ssh -O exit shop` closes the connection early. Whoever can use the file in `ControlPath` can use the connection, so it belongs into a directory that is closed for others, like `~/.ssh`.

</details>
