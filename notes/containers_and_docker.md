## Containers and Docker

Ada starts a program in a container and looks at it from the inside. Then she looks for the same program from the outside:

```console
$ docker run -d --name oven alpine:3.22 sleep 600
82efbd99f09a3a418be8c5afa0f5f496a988164cdbcba4aca7756f701589dc1f
$ docker exec oven ps
PID   USER     TIME  COMMAND
    1 root      0:00 sleep 600
    7 root      0:00 ps
$ docker exec oven hostname
82efbd99f09a
$ ps -C sleep -o pid,user,args
    PID USER     COMMAND
   1046 root     sleep 600
```

Inside, `sleep` is the first process of a small computer with a strange name. Outside, it is one process among all the others, with a different number. Both views are of the same process at the same time.

There is no small computer. A container is an ordinary process to which the kernel gives different answers. It is told that it is alone, it is shown other files, and it gets a limited share of the memory. Docker did not invent this. It uses three abilities of the Linux kernel, and we can use them without Docker.

### Different answers: namespaces

A *namespace* is a set of names that a process can see. Normally all processes share one set. `unshare` starts a program with a new one. We begin with the simplest, the name of the computer:

```console
$ sudo unshare --uts bash -c 'hostname bakery; hostname'
bakery
$ hostname
lab
```

Inside, the computer was renamed, and outside nothing has happened. The same with the numbers of the processes, and with the network:

```console
$ sudo unshare --pid --fork --mount-proc ps -ef
UID          PID    PPID  C STIME TTY          TIME CMD
root           1       0  0 09:00 ?        00:00:00 ps -ef
$ sudo unshare --net ip -br link
lo               DOWN           00:00:00:00:00:00 <LOOPBACK>
$ ip -br link
lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>
enp0s2           UP             52:54:00:00:00:01 <BROADCAST,MULTICAST,UP,LOWER_UP>
docker0          UP             02:42:2e:1c:a4:f9 <BROADCAST,MULTICAST,UP,LOWER_UP>
veth6d1ec2b@if4  UP             fa:a6:eb:cc:ed:7e <BROADCAST,MULTICAST,UP,LOWER_UP>
```

`ps` thinks that it is process 1 and that nobody else exists. In the empty network there is only a loopback interface, and even that is switched off. There are eight kinds. Docker gives a container a new one of each, except for `user` and `time`:

| Namespace | What is separate |
| --- | --- |
| `mnt` | what is mounted, and so the whole tree of files |
| `pid` | the numbers of the processes |
| `net` | network cards, addresses, ports, firewall rules |
| `uts` | the name of the computer |
| `ipc` | shared memory and message queues |
| `user` | the numbers of the users: root inside, somebody else outside |
| `cgroup` | which control group the process sees as the top one |
| `time` | the time since the start of the system |

Now we put them together and add files. `tiny` is a directory with a single program, BusyBox, which can play `sh`, `ls` and many other commands:

```console
$ find tiny | sort | head -8
tiny
tiny/bin
tiny/bin/busybox
tiny/bin/cat
tiny/bin/hostname
tiny/bin/ls
tiny/bin/ps
tiny/bin/sh
$ sudo unshare --uts --pid --net --ipc --mount --fork --root=tiny --mount-proc \
>     /bin/sh -c 'hostname bakery; hostname; ls /; ps'
bakery
bin
proc
PID   USER     COMMAND
    1 0        {ps} /bin/sh -c hostname bakery; hostname; ls /; ps
```

This is a container. It has its own name, its own processes, its own network and its own root directory. It started in a few milliseconds, because nothing was started except one program.

### A limited share: cgroups

Namespaces decide what a process sees, and not how much it takes. For that there are the *control groups*, in short cgroups. They are directories in `/sys/fs/cgroup`. To make a group you create a directory, and the kernel fills it with files for the limits:

```console
$ sudo mkdir /sys/fs/cgroup/oven
$ echo 50M | sudo tee /sys/fs/cgroup/oven/memory.max
50M
$ echo 0 | sudo tee /sys/fs/cgroup/oven/memory.swap.max
0
$ sudo sh -c 'echo $$ > /sys/fs/cgroup/oven/cgroup.procs
>             python3 -c "x = bytearray(200 << 20)"; echo "status $?"'
Killed
status 137
$ grep oom /sys/fs/cgroup/oven/memory.events
oom 1
oom_kill 1
oom_group_kill 0
$ sudo rmdir /sys/fs/cgroup/oven
```

The shell puts itself into the group, and whatever it starts belongs to the group as well. Python wants 200 MB, the group may have 50, and the kernel kills it. The status 137 is 128 + 9, and 9 is the signal `KILL`. Remember this number. It is what you will see when a container has died of hunger.

For the processor the limit works differently. `cpu.max` holds two numbers, how many microseconds the group may calculate and in which period, for example 20000 of every 100000. Nobody is killed. When the 20 ms are used up, the whole group stands still until the next period begins:

![With a limit of half a CPU the program runs for 50 ms and stands still for 50 ms, with a fifth it runs for 20 ms and stands still for 80 ms](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/containers_cpu.svg)

So a limited program is not slowed down evenly. It runs at full speed and then has a pause. A web server with such a limit answers most requests as quickly as always, and a few of them up to a tenth of a second later. If you see such answers, look at `nr_throttled` in the file `cpu.stat` of the group. (systemd uses the same files for services, see [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md).)

### What Docker adds

The container of the beginning is still there. We stop it and start it again with limits, and look for the things that we have just made by hand:

```console
$ docker rm -f oven
oven
$ docker run -d --name oven --memory 64m --cpus 0.5 alpine:3.22 sleep 600
04fff4048b149861d097e2ac12ebde9b6e01366baff2c9a91013c5786073b756
$ pid=$(docker inspect -f '{{.State.Pid}}' oven)
$ sudo readlink /proc/$pid/ns/net /proc/$$/ns/net
net:[4026532229]
net:[4026531840]
$ group=/sys/fs/cgroup$(cut -d: -f3 /proc/$pid/cgroup)
$ cat $group/memory.max $group/cpu.max
67108864
50000 100000
$ docker exec oven uname -r
6.12.122+deb13-cloud-amd64
$ uname -r
6.12.122+deb13-cloud-amd64
```

Two different network namespaces, and a group with 64 MB and half a processor. And the last two lines agree, because there is only one kernel. Whatever the image is called, Ubuntu or Alpine, a container never brings a kernel. It cannot load a module for itself or run Windows. On a Mac or a Windows computer Docker therefore starts a small virtual machine with Linux, and the containers run in there.

That also explains the speed. We measured how long it takes until a program that does nothing has started and ended:

![A plain program takes about one millisecond, with namespaces two, with Podman 120 and with Docker 200, and a computer that has to boot almost five seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/containers_start.svg)

What Docker adds is convenience: a format for the files that a container needs (the *image*), a place to get them from (the *registry*), networks, and a service that looks after all of it. `docker` itself is only a small program. It sends your wish through the socket `/var/run/docker.sock` to the service `dockerd`, and that starts the container with the help of `containerd` and `runc`.

Compared with a [virtual machine](https://github.com/djeada/Linux-Notes/blob/main/notes/virtual_machines.md) the wall is thinner. A guest that wants to break out has to get through its own kernel and then through the hypervisor. All containers talk to the same kernel, and one mistake in it is enough. For your own programs this is fine. For programs of strangers, take virtual machines, or put the containers into one. And if you need another kernel, there is no choice.

### An image is a stack

Now a real program. It is a page with a counter, written in Python. The recipe for its image is a file named `Dockerfile`:

```console
$ cd shop
$ cat shop.py
import flask
import redis

app = flask.Flask(__name__)
store = redis.Redis(host="store")


@app.get("/")
def page():
    return f"Fresh bread. You are visitor {store.incr('visits')}.\n"
$ cat requirements.txt
flask==3.1.2
redis==7.0.1
$ cat > Dockerfile <<'END'
> FROM python:3.13-slim
> WORKDIR /app
> COPY requirements.txt .
> RUN pip install --no-cache-dir -r requirements.txt
> COPY . .
> USER nobody
> EXPOSE 8000
> CMD ["flask", "--app", "shop", "run", "--host=0.0.0.0", "--port=8000"]
> END
$ docker build -q -t shop:1.0 . > /dev/null
$ docker history --format '{{.Size}} {{.CreatedBy}}' shop:1.0 | cut -c1-90
0B CMD ["flask" "--app" "shop" "run" "--host=0.…
0B EXPOSE map[8000/tcp:{}]
0B USER nobody
426B COPY . . # buildkit
16.3MB RUN /bin/sh -c pip install --no-cache-dir -r…
26B COPY requirements.txt . # buildkit
0B WORKDIR /app
...
```

`FROM` names the image to start with. `RUN` executes a command in it, `COPY` brings in files from the directory you have given to `docker build`, and `CMD` is the program that will run at the start. Read the output from below. (The dots stand for the lines of `python:3.13-slim`.) Every instruction that changes files makes a *layer*, a package with only these changes. The others, such as `EXPOSE` and `CMD`, are only notes about the image and have size 0. An image is the stack of its layers. When a container starts, the kernel shows the stack as one tree of files (with the filesystem `overlay`) and puts an empty layer on top, into which the container can write. Ten containers of the same image share all the layers below:

![The image of the shop: three read-only layers from below, and on top of them a thin writable layer for each container](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/containers_layers.svg)

This explains three things that surprise people.

First, the order matters. Docker keeps the layers and uses them again as long as nothing below has changed. We change a word in the program and build again:

```console
$ sed -i 's/Fresh bread/Fresh rye bread/' shop.py
$ docker build --progress=plain -t shop:1.1 . 2>&1 | grep -c CACHED
3
```

Three steps came from the store of old layers. The packages were not installed again, because `requirements.txt` is the same. Only `COPY . .` and what comes after it was done anew. If the recipe had a single `COPY . .` before `pip install`, every changed letter would install everything. So put first what changes seldom.

Second, deleting does not make an image smaller. The file is still in the layer below, and the new layer only says that it is not to be seen:

```console
$ printf 'FROM alpine:3.22\nRUN head -c 50000000 /dev/urandom > /big\nRUN rm /big\n' | docker build -q -t two-steps - > /dev/null
$ printf 'FROM alpine:3.22\nRUN head -c 50000000 /dev/urandom > /big && rm /big\n' | docker build -q -t one-step - > /dev/null
$ docker images --format 'table {{.Repository}}\t{{.Size}}' | grep -E 'step|alpine' | sort
alpine       8.3MB
one-step     8.3MB
two-steps    58.3MB
```

That is why recipes chain commands with `&&`: `RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*`. For the first two there is a second reason. On its own, `apt-get update` would be taken from the store of old layers for months, and a new package would be looked up in an old list. And a password that was copied into a layer is never gone, even if the next line deletes it. How to give a password to a build is shown in [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md).

Third, what a container writes is lost when the container is removed. It goes into the thin layer on top, and the next container of the same image starts with an empty one:

```console
$ docker run --name first alpine:3.22 sh -c 'echo rye > /order.txt; rm /etc/motd'
$ docker diff first | sort
A /order.txt
C /etc
D /etc/motd
$ docker run --rm alpine:3.22 cat /order.txt
cat: can't open '/order.txt': No such file or directory
$ docker rm first
first
```

`docker diff` shows this layer: `A` for added, `C` for changed, `D` for deleted.

### Smaller images

A compiler is needed to build a program and not to run it. A recipe can have several stages, and only the last one becomes the image. Here a C program is built with Alpine and then put into an image that is completely empty (`scratch`):

```console
$ cat > ../hello.c <<'END'
> #include <stdio.h>
> int main(void) { puts("two loaves, please"); }
> END
$ cat > ../Dockerfile <<'END'
> FROM alpine:3.22 AS builder
> RUN apk add --no-cache gcc musl-dev
> COPY hello.c /
> RUN gcc -static -o /hello /hello.c
> 
> FROM scratch
> COPY --from=builder /hello /hello
> CMD ["/hello"]
> END
$ docker build -q --target builder -t with-compiler .. > /dev/null
$ docker build -q -t hello .. > /dev/null
$ docker images --format 'table {{.Repository}}\t{{.Size}}' | grep -E 'compiler|hello' | sort
hello           76.5kB
with-compiler   181MB
$ docker run --rm hello
two loaves, please
```

An empty image also has no shell, so you cannot look around in it, and neither can an intruder. Between the two extremes are images like `python:3.13-slim` (Debian without extras) and `alpine`. Alpine is small because it uses the C library musl and BusyBox instead of the GNU tools. Most programs do not notice. But Python packages with C code need a special version for musl. If there is none, `pip` has to compile them, and that can take longer than everything you have saved.

Some instructions come in pairs that are easily confused. `COPY` takes files as they are. `ADD` also unpacks local archives and can download, so use `COPY` unless you want that. `CMD` is a default that is replaced by whatever you write after the name of the image. `ENTRYPOINT` stays, and what you write is added to it:

```console
$ printf 'FROM alpine:3.22\nENTRYPOINT ["echo", "bread:"]\nCMD ["rye"]\n' | docker build -q -t echo - > /dev/null
$ docker run --rm echo
bread: rye
$ docker run --rm echo spelt
bread: spelt
```

Write both as a list in brackets. As a plain text, `ENTRYPOINT echo bread:`, the command is run by a shell. This ignores `CMD` and your arguments, and the shell becomes process 1, which leads to the next problem.

And there is a file `.dockerignore`. With `COPY . .` everything in the directory goes into the image, also `.git` and the file `.env` with your passwords. What is listed in `.dockerignore` is not even sent to the builder.

### Starting and stopping

`docker run` makes a *new* container every time. `docker start` starts a stopped one again, and `docker exec` runs a second command in one that is running. These are the options that you need every day:

| Option | Meaning |
| --- | --- |
| `-d` | in the background; `docker logs -f NAME` shows the output |
| `-it` | with a terminal, for `docker run -it --rm alpine sh` |
| `--rm` | remove the container when it ends |
| `--name NAME` | otherwise Docker invents a name |
| `--restart unless-stopped` | start again after a crash and after a reboot |
| `-e NAME=value` | a variable for the program |

The container lives as long as its first process. If that ends, the container is stopped, and its status is that of the process:

```console
$ docker run --rm alpine:3.22 sh -c 'exit 3'; echo "status $?"
status 3
$ docker run --rm alpine:3.22 no-such-program 2> /dev/null; echo "status $?"
status 127
```

Docker itself uses 125 if it could not start the container at all, 126 if the program cannot be run, and 127 if it does not exist.

Stopping often takes ten seconds, and most people get used to it. Look at the reason:

```console
$ TIMEFORMAT='took %0R s'
$ time docker stop oven
oven
took 10 s
$ docker inspect -f '{{.State.ExitCode}}' oven
137
```

`docker stop` sends the signal `TERM`, waits ten seconds and then sends `KILL`, hence 137. `sleep` would normally end at once with `TERM`. But in the container it is process 1, and the kernel protects a process 1 from signals for which it has no handler of its own. So either the program handles `TERM` (web servers and databases do), or you put a tiny real process 1 in front of it, which passes the signals on:

```console
$ docker run -d --init --name oven2 alpine:3.22 sleep 600 > /dev/null
$ time docker stop oven2
oven2
took 0 s
$ docker rm oven oven2
oven
oven2
```

This is worth repairing. A database that is killed after ten seconds has to repair its files at the next start.

### Data that stays

What must survive the container belongs in a *volume*. That is a directory outside of the layers. Docker can manage it under a name, or you mount a directory of your own (a *bind mount*):

```console
$ docker run --rm -v orders:/data alpine:3.22 sh -c 'echo rye >> /data/orders.txt'
$ docker run --rm -v orders:/data alpine:3.22 cat /data/orders.txt
rye
$ docker volume inspect -f '{{.Mountpoint}}' orders
/var/lib/docker/volumes/orders/_data
$ mkdir ../pages
$ echo "Fresh bread" > ../pages/index.html
$ docker run --rm -v "$PWD/../pages:/pages:ro" alpine:3.22 sh -c 'cat /pages/index.html; touch /pages/new'
Fresh bread
touch: /pages/new: Read-only file system
```

The second container found what the first one had written. Take a named volume for the data of a program, for example a database, and a bind mount for files that you edit yourself. `:ro` makes it read-only.

They differ in one more point. If a volume is new and the image has files at this place, Docker copies them into the volume. A bind mount hides them:

```console
$ docker run --rm -v new:/etc/apk alpine:3.22 ls /etc/apk
arch
keys
protected_paths.d
repositories
world
$ docker run --rm -v "$PWD/../pages:/etc/apk" alpine:3.22 ls /etc/apk
index.html
```

Be careful with a typing error in the path of `-v`. If the directory does not exist, Docker creates it, empty and owned by root. The longer form `--mount type=bind,src=...,dst=...` reports an error instead. On systems with SELinux add `:Z` to the option, see [SELinux](https://github.com/djeada/Linux-Notes/blob/main/notes/selinux.md). Volumes are not removed together with the container, which is good for you and bad for the disk. `docker system df` shows what everything needs, and `docker system prune` removes what no container uses.

### How they find each other

Every container has its own network, so port 80 in it is not port 80 of your computer. `-p` connects them, first the port of the host, then that of the container:

```console
$ docker run -d --name web -p 127.0.0.1:8080:80 nginx:1.28-alpine > /dev/null
$ curl -s --retry 5 --retry-all-errors localhost:8080 | grep title
<title>Welcome to nginx!</title>
$ docker port web
80/tcp -> 127.0.0.1:8080
```

`EXPOSE` in a recipe does not do this. It is only a note for the reader. Without an address in front, as in `-p 8080:80`, the port is open to the whole world, and a rule in `ufw` does not help, because Docker changes the packets before `ufw` sees them (see [Firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md)).

All containers are connected to a virtual switch, `docker0`. They can reach each other by address, but the addresses change. In a network that you create yourself, Docker also answers questions for names:

```console
$ docker run --rm alpine:3.22 wget -qO- http://web | grep title
wget: bad address 'web'
$ docker network create bakery > /dev/null
$ docker network connect bakery web
$ docker run --rm --network bakery alpine:3.22 wget -qO- http://web | grep title
<title>Welcome to nginx!</title>
```

So always create a network. Two more kinds are useful. `--network none` gives only a loopback interface, for a job that must not talk to anybody. `--network host` leaves out the separation. The container then uses the network of the host directly, and `-p` has no effect. (There are two more for special cases: `macvlan` gives a container an address of its own in the LAN, and `overlay` connects the containers of several hosts.)

If something does not work, remember that it is all ordinary Linux. The image may have no tools, but you can take those of the host into the network of the container:

```console
$ sudo nsenter -t $(docker inspect -f '{{.State.Pid}}' web) -n ss -tln | grep -w 80
LISTEN 0      511          0.0.0.0:80         0.0.0.0:*
LISTEN 0      511             [::]:80            [::]:*
$ docker rm -f web > /dev/null
```

### Several containers

The counter of our shop needs a store for the number, Redis. We could type four long commands. *Docker Compose* takes them from a file instead:

```console
$ cat > compose.yaml <<'END'
> services:
>   web:
>     build: .
>     ports: ["127.0.0.1:8080:8000"]
>     depends_on:
>       store:
>         condition: service_healthy
>     restart: unless-stopped
>   store:
>     image: redis:8-alpine
>     command: redis-server --appendonly yes
>     volumes: ["visits:/data"]
>     healthcheck:
>       test: ["CMD", "redis-cli", "ping"]
>       interval: 2s
> volumes:
>   visits:
> END
$ docker compose up -d &> /dev/null
$ docker compose ps --format 'table {{.Service}}\t{{.Status}}'
SERVICE   STATUS
store     Up 2 seconds (healthy)
web       Up Less than a second
$ curl -s --retry 9 --retry-delay 1 --retry-all-errors localhost:8080
Fresh rye bread. You are visitor 1.
$ curl -s localhost:8080
Fresh rye bread. You are visitor 2.
```

Compose has made a network for the project, and each service has its name in it. That is why `shop.py` can simply connect to `store`. `depends_on` alone only waits until the other container was started. With `condition: service_healthy` it waits until the command under `healthcheck` succeeds. A health check is worth having anyway. That a process exists does not mean that it answers.

```console
$ docker compose down 2> /dev/null
$ docker compose up -d 2> /dev/null
$ curl -s --retry 9 --retry-delay 1 --retry-all-errors localhost:8080
Fresh rye bread. You are visitor 3.
$ docker compose down -v 2> /dev/null
```

`down` removes the containers and the network, and the counter goes on, because the volume stays. `down -v` removes the volumes as well. That is the most dangerous option of this note. (With Podman, `podman compose` passes the same file on to a Compose program that you have installed.) For one computer Compose is enough. If the containers should be spread over several, you need Kubernetes or something like it, which is another subject.

### Who is root here?

By default the processes in a container run as root, and it is the same root as outside. That it can do little harm is due to the namespaces and to the kernel, which takes most of its special rights away. So give a program a user of its own with `USER` in the recipe, as we did above, and do not take the wall down again. `--privileged` does that, and mounting `/` or the socket of Docker into the container does it too.

The same is true for the group `docker`. Many instructions tell you to add yourself to it, so that you need no `sudo`. Look at what everybody in this group can do without a password:

```console
$ head -1 /etc/shadow
head: cannot open '/etc/shadow' for reading: Permission denied
$ docker run --rm -v /:/host alpine:3.22 head -1 /host/etc/shadow
root:*:20804:0:99999:7:::
```

Being in the group `docker` is being root. On your own computer you may accept that. On a server with several users it is a hole.

*Podman* does it in another way. It understands the same commands and the same images, but there is no service in the background, and a container is simply a child of your own process. Without `sudo` it is *rootless*. In the container you are root, and outside you are still yourself:

```console
$ podman run --rm alpine:3.22 id -u
0
$ podman run --rm alpine:3.22 cat /proc/self/uid_map
         0       1000          1
         1     100000      65536
$ podman run --rm -v /:/host alpine:3.22 head -1 /host/etc/shadow
head: /host/etc/shadow: Permission denied
```

Read the second output as "inside, outside, how many". User 0 in the container is user 1000 outside, that is Ada, and the users from 1 on are numbers from a range that belongs to her (`/etc/subuid`). This is the last of the namespaces, `user`. Podman is the standard on Red Hat systems. Docker has a rootless mode too, but you have to set it up.

Since there is no service, somebody else has to start the containers after a reboot. That is a task for systemd. You describe the container in a file, and systemd makes a service of it (this is called *Quadlet*, and it replaces the older `podman generate systemd`):

```console
$ mkdir -p ~/.config/containers/systemd
$ cat > ~/.config/containers/systemd/web.container <<'END'
> [Container]
> Image=docker.io/library/nginx:1.28-alpine
> PublishPort=127.0.0.1:8080:80
> 
> [Service]
> Restart=always
> 
> [Install]
> WantedBy=default.target
> END
$ podman pull -q docker.io/library/nginx:1.28-alpine > /dev/null
$ systemctl --user daemon-reload
$ systemctl --user start web
$ systemctl --user is-active web
active
$ curl -s --retry 5 --retry-all-errors localhost:8080 | grep title
<title>Welcome to nginx!</title>
```

With `loginctl enable-linger ada` it also runs when Ada is not logged in.

### Images of others

`alpine:3.22` is short for `docker.io/library/alpine:3.22`, that is the registry Docker Hub, the official collection, a name and a *tag*. A tag is only a label, and its owner can move it. `latest` is the tag that you get if you write none. It does not mean "the newest", and next week it may be something else. Write a version. If it has to be the same to the last byte, write the checksum, which cannot be moved: `alpine@sha256:...`. It is shown by `docker images --digests`.

A fixed version is also one that gets no repairs. So build your images again regularly, even if your own program has not changed, and let a scanner such as `trivy image shop:1.1` or `docker scout cves shop:1.1` compare the packages in them with the lists of known holes. (We did not run these two.) Expect long lists. Look first at what can be reached from outside and what already has a repair. The fewer packages an image has, the shorter the list.

### Installing it

Debian and Ubuntu have the packages `docker.io` and `podman`, and we used them here. They are older than the ones from Docker (version 26 instead of 29, which prints some of the tables a little differently), and get security repairs with the system. For the current version Docker has its own package source. These commands are from its manual for Debian, and we have run them once:

```bash
sudo apt remove docker.io docker-compose docker-doc podman-docker containerd runc
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

On RHEL and Fedora `sudo dnf install podman` is all you need, and the package `podman-docker` adds a command `docker` that calls it.

### Exercises

**1.** You start `docker run -d debian:13`, and `docker ps` shows nothing. What happened, and how do you see it?

<details>
<summary>Answer</summary>

The default program of this image is `bash`. Without a terminal its input is empty, so it ends at once, and the container with it. `docker ps -a` also shows stopped containers, here with `Exited (0)`. `docker logs NAME` shows what the program has printed. Give it something to do, or a terminal with `-it`. Something like `sleep infinity` keeps a container alive for a look inside, but a container that needs this trick usually misses its real program.

</details>

**2.** A container with `--memory 256m` runs a program that looks at the size of the memory at its start and takes three quarters of it. The host has 16 GB. After some minutes the container has disappeared with status 137. Explain, and find the proof.

<details>
<summary>Answer</summary>

`/proc/meminfo` is not separated by a namespace. The program sees 16 GB and wants 12. When its group reaches 256 MB, the kernel kills it, and 137 is 128 + 9. `docker inspect -f '{{.State.OOMKilled}}' NAME` prints `true`, and the kernel has written a line into its log (`journalctl -k`). The program must read `/sys/fs/cgroup/memory.max` instead or be told the limit. Current versions of Java and Node.js do the first. A 137 without `OOMKilled` more often comes from `docker stop` after its ten seconds.

</details>

**3.** Build the image `shop` with the two `COPY` lines in one, change a word in `shop.py`, and compare the time of the second build with that of the version above. Then put `RUN date > /built` at the end. When does this line run again?

<details>
<summary>Answer</summary>

With a single `COPY . .` in front of `pip install`, any changed file changes this layer, and the packages are installed again, which takes seconds instead of a moment. `RUN date` runs only if something above it has changed. Docker compares the text of the command and the layers below, and cannot know that `date` prints something else every time. The same holds for `git clone` or `apt-get update`. With `docker build --no-cache` everything runs again.

</details>

**4.** Go into the network of a running container with `nsenter` and list its interfaces and routes, although the image has no `ip`. Then do the same with its files: what is `sudo ls /proc/PID/root`?

<details>
<summary>Answer</summary>

`sudo nsenter -t PID -n ip addr` and `sudo nsenter -t PID -n ip route`, where the PID comes from `docker inspect -f '{{.State.Pid}}' NAME`. `-n` enters only the network namespace, so the program `ip` still comes from the host. `/proc/PID/root` is the root directory as this process sees it, that is, the files of the container with all its volumes. You can copy something out of an image without a shell in this way. `docker cp NAME:/path .` does it more comfortably.

</details>

**5.** A colleague has the service `web` in `compose.yaml` connect to the database at `localhost:5432`. On his laptop, without containers, it worked. Now it is refused. Why, and what is the correct address? Does the database need `ports:`?

<details>
<summary>Answer</summary>

`localhost` is the container itself, because each has its own network namespace, and no database runs in it. The right name is that of the other service, for example `db:5432`. `ports:` is not needed for this. Containers of the same network reach all ports of each other. `ports:` opens a port on the host, and a database is better off without it. For a look from the host, `127.0.0.1:5432:5432` is enough.

</details>

**6.** Which of these three writes leaves 200 MB in the image: `RUN wget file.tar && tar xf file.tar && rm file.tar`, `COPY file.tar /` with a later `RUN tar xf /file.tar && rm /file.tar`, or `RUN --mount=type=bind,source=file.tar,target=/file.tar tar xf /file.tar`? The archive has 200 MB.

<details>
<summary>Answer</summary>

The second. `COPY` makes a layer with the archive, and the `rm` in the next one only hides it. In the first everything happens within one instruction, so only the unpacked files are left at its end. In the third the archive is visible during the command and never becomes part of a layer.

</details>
