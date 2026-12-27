## Introduction to Linux

You have decided to learn Linux. You look for the download button, and there is none. Instead there are Debian, Ubuntu, Fedora, Mint, Arch and a few hundred others, and everybody recommends a different one. Your phone, somebody says, runs Linux already. And before you have understood what it is, the first instructions want you to delete Windows.

You need not delete anything, and the choice matters less than it seems. All these systems are built around the same part, and this part alone is called Linux. This note explains what it is, how it came about, what the others add to it, and how you get a computer of your own on which you may break everything.

### One name for two things

A program that wants to save a file does not know what kind of disk you have. It asks another program, which knows the disk, and also decides which of the running programs gets the processor next, who may read whose files, and which data from the network belongs to whom. This program is the *kernel*. It is the first one in memory when the computer starts, and it stays until you switch it off. Linux, in the strict sense, is a kernel. How programs talk to it is a story of its own, told in [Kernel](https://github.com/djeada/Linux-Notes/blob/main/notes/kernel.md).

With a kernel alone you cannot do anything. It shows no windows and understands no commands. You need a program that reads what you type, others that copy files, a way to install more of them, and somebody who takes care that they all fit together and get repaired when a hole is found. Such a collection, with Linux in the middle, is a *distribution*.

![Programs and libraries above the kernel, the parts of the computer below it. Kernel, libraries and programs together are the distribution](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/intro_layers.svg)

In everyday language both are called Linux, in these notes too. Usually it is clear what is meant. If you want to know what a computer has, there are two questions to ask, and they have two answers:

```console
$ uname -sr
Linux 6.12.122+deb13-cloud-amd64
$ grep PRETTY_NAME /etc/os-release
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
```

The first is the kernel and the second the distribution. That they are really separate can be shown. (You need not try this yet. The line after the `$` is what was typed, the rest is what the computer answered.) We take the files of another distribution, Alpine, put them into a directory, and start a program in there that sees only this directory:

```console
$ curl -sSf -o alpine.tar.gz https://dl-cdn.alpinelinux.org/alpine/v3.25/releases/x86_64/alpine-minirootfs-3.25.1-x86_64.tar.gz
$ mkdir alpine
$ sudo tar -xzf alpine.tar.gz -C alpine
$ sudo chroot alpine grep PRETTY_NAME /etc/os-release
PRETTY_NAME="Alpine Linux v3.25"
$ sudo chroot alpine uname -sr
Linux 6.12.122+deb13-cloud-amd64
$ sudo du -sh alpine
8.7M    alpine
```

In this directory we are in Alpine, with its own programs, and the kernel is still the one of Debian. It does not care where the programs come from. Containers, which you may have heard of, are built on this idea ([Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md)). It also explains your phone. Android uses the Linux kernel, but hardly anything else that you will meet in these notes.

### Who made it?

In 1969 two programmers at Bell Labs, Ken Thompson and Dennis Ritchie, began to write a small operating system. They had worked on a large one before, Multics, which was meant to do everything and never seemed to be ready. The new one was called Unix, as a joke about the old. Its idea was that small programs do one thing each and can be joined together, and that a file is a sequence of bytes without further rules. Nearly all of this is still there. When you type `ls | sort` today, you use ideas that are more than fifty years old.

Unix became a product that cost money, in many versions that did not quite fit together. (The standard *POSIX* later wrote down what they have in common.) Two people did not like this, for different reasons. Richard Stallman announced in 1983 that he would write a free replacement, called GNU, which stands for "GNU's not Unix". Free means free to use, to study, to change and to pass on. By 1990 there was a compiler, a shell, an editor and most of the small programs. What was missing was the kernel.

In 1991 Linus Torvalds, a student in Helsinki, wanted to know how his new PC worked. He had a small teaching system called MINIX and began to write a kernel of his own. In August he asked in a newsgroup what people would like to see in it, and added that it was just a hobby and would not be big and professional like GNU. Others took this kernel, put the programs of GNU around it, and had a complete system. This is why some people insist on the name GNU/Linux.

![Unix, GNU and Linux, and the distributions that came out of Linux, on a time line from 1969 to today](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/intro_family.svg)

Is Linux a Unix, then? It behaves like one, but contains none of the original code. macOS does descend from a Unix, by way of BSD, which is why its terminal feels familiar, and it has nothing to do with Linux.

How much of a system is really the kernel? We asked a Debian machine, the one on which most examples in these notes were run, for the size of all its packages:

![Sizes of the installed packages of a small Debian machine: kernel, GNU and everything else](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/intro_sizes.svg)

The kernel is 4 % of it. (This is a small one, made for virtual machines. A laptop gets one with many more drivers.) More than a third comes from GNU, and most of that is the compiler. The rest is the work of more than 150 other projects, and most of the people in them have never met. What holds this together is a legal trick. In 1992 Torvalds put the kernel under the *General Public License* (GPL) of the GNU project. You may use it for anything, change it and sell it. But if you give a changed version to others, you must give them the source code too, under the same license. So a company that improves Linux for its own products cannot lock the improvement away. Today most of the changes are made by people who are paid for it, by companies that compete with each other everywhere else. If you only use Linux, the license asks nothing of you.

By the way, do not read much into version numbers. A new kernel comes out every nine or ten weeks, and when the second number gets near 20, Torvalds raises the first one. The jump from 6.19 to 7.0 in April 2026 meant nothing more than that, and 3.0 was the same in 2011.

### Where you meet it

You use Linux every day, mostly without seeing it. It runs on the majority of web servers, on every one of the [500 fastest computers](https://www.top500.org/statistics/details/osfam/1/) in the world, on Android phones, and in routers, televisions and cars. On the desks of private people it is rare. This says something about its strengths. It costs nothing per computer, it can be cut down to a few megabytes or spread over thousands of machines, and everything in it can be done with commands, so it can be automated. This is also the reason to learn it. Whoever works with servers, networks, science or programs will meet it sooner or later.

It is not the best choice for everything. Some programs exist only for Windows or macOS, among them the products of Adobe and many games with protection against cheating. A few devices have no driver. And although Linux has a good name for security, this is no property of the kernel that you get for free. It comes from habits: programs come from one signed source and not from web sites, updates cover the whole system, and people do not work as administrator all day. Give up these habits, and the protection is gone.

### Which one?

Most of the hundreds of distributions are variations of a few families. Within a family, packages, commands and the places of files are nearly the same:

| Family | Members | Installs with | Character |
| --- | --- | --- | --- |
| Debian | Debian, Ubuntu, Linux Mint, Raspberry Pi OS | `apt` | the largest family, on servers and desktops |
| Red Hat | Fedora, RHEL, AlmaLinux, Rocky Linux | `dnf` | common in companies; Fedora is where new things are tried first |
| SUSE | openSUSE, SUSE Linux Enterprise | `zypper` | companies, above all in Europe |
| Arch | Arch Linux, Manjaro, SteamOS | `pacman` | always the newest versions; you set up everything yourself |
| Alpine | Alpine | `apk` | tiny, popular in containers |

They differ mostly in one question: how old may a program be? A new version of Debian comes about every two years, and in between, programs get only repairs. This is dull, and that is what you want from a server. Arch gives you the new version days after it has appeared, and now and then something breaks. Fedora lies in between with two versions a year.

And how long will somebody repair it? An Ubuntu with "LTS" in its name gets updates for five years, RHEL and its free twins AlmaLinux and Rocky for ten, a version of Fedora for about 13 months. A system without updates should not be connected to the internet, so look at this date before you install one.

Nearly all of them cost nothing. RHEL and SUSE Linux Enterprise are sold as a subscription. You do not pay for the software, which is free, but for the updates, for years of care, and for somebody who answers the phone.

So, which one? For learning, take Debian or Ubuntu. Most instructions on the internet are written for them, and most examples in these notes were run on Debian 13. If you want an ordinary desktop, look at Linux Mint or Ubuntu. If your work or an [exam](https://github.com/djeada/Linux-Notes/blob/main/notes/linux_certification_overview.md) is about Red Hat, take AlmaLinux. After a few months you will find your way around in the others too. Nine out of ten things are the same everywhere.

Download it only from the project itself, such as `debian.org`, `ubuntu.com` or `almalinux.org`. Beside the file you find a checksum, which tells you that it has arrived undamaged. How to check it, and how to write the file to a USB stick, is in [Utilities](https://github.com/djeada/Linux-Notes/blob/main/notes/utilities.md).

### A safe place to practise

You learn by trying, and you only try freely when mistakes cost nothing. There are several ways to get there:

| | What you need | What can go wrong |
| --- | --- | --- |
| virtual machine | a program such as VirtualBox (Windows, Linux), UTM (Mac) or GNOME Boxes (Linux), 2 GB of memory and 20 GB of disk to spare | nothing outside of it |
| WSL | Windows 10 or 11: `wsl --install` in PowerShell as administrator | it can reach your Windows files under `/mnt/c`, and `rm` there is real |
| live system | a USB stick of 8 GB from which the computer starts | little, as long as you do not start the installer; everything you do is forgotten at the next start |
| an old computer | half an hour | everything on it is deleted |
| a rented server | a few euros a month | it is on the internet from the first second, and attackers try passwords at once |

We recommend the virtual machine. It is a computer that exists only as a window and a few files on your disk ([Virtual Machines](https://github.com/djeada/Linux-Notes/blob/main/notes/virtual_machines.md)). Install the distribution in it from the downloaded file, as you would on a real computer, and the installer will ask you for a language, a name and a password. If it asks about the disk, "use the entire disk" is right, because it means the disk of the machine and not yours.

Then do one more thing before you begin: take a *snapshot*. The program remembers the whole state of the machine, and one click brings it back. From now on there is no mistake that costs more than a minute. All examples in these notes were run in such throwaway machines. If you have Linux with KVM already, `tools/lab.py` in this repository starts one in ten seconds.

A live system is the second best idea, and the best one if you want to install Linux on a real computer. It shows you beforehand whether the wireless card, the sound and the screen work. If they do not, you have lost nothing.

### The first ten minutes

Log in and open a terminal. (A server shows nothing else anyway.) Who are you, and what is here?

```console
$ whoami
ada
$ ls /
bin
boot
dev
etc
home
...
tmp
usr
var
```

`/` is the place where everything begins. There are no drives with letters, just this one tree ([Files and Directories](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md)). Now something that you would never do on your own computer, and that is why we have this one. The command `ls` is a file like any other, so it can be deleted. `sudo` in front of a command means "as administrator", and the administrator is not asked whether he is sure:

```console
$ sudo rm /usr/bin/ls
$ ls /
bash: /usr/bin/ls: No such file or directory
```

It is gone. But most of the system does not mind, because it consists of so many separate parts, and it can even be asked where the missing part came from:

```console
$ dpkg -S /usr/bin/ls
coreutils: /usr/bin/ls
$ sudo apt-get -qq install --reinstall coreutils
...
Preparing to unpack .../coreutils_9.7-3_amd64.deb ...
Unpacking coreutils (9.7-3) over (9.7-3) ...
Setting up coreutils (9.7-3) ...
...
$ ls -d /home
/home
```

The package manager has a list of all files and knows from which package they come. It fetched this one again, and everything is as before. (This is the way of Debian and Ubuntu. In the Red Hat family, it is `rpm -qf` and `dnf reinstall`.)

This small accident contains a good part of what makes Linux what it is. Programs are files. The administrator may do anything, also what is wrong. Nothing is hidden from you, and what is broken can be examined and repaired. If you had deleted something worse, the snapshot would have helped.

Switch the machine off with `sudo poweroff`, not with the window's close button.

### When you are stuck

You will be stuck often, everybody is. The computer itself has a manual for nearly every command, and the next note, [Basic Commands](https://github.com/djeada/Linux-Notes/blob/main/notes/commands.md), shows how to read it. For everything else, start with the documentation of your distribution. The [Arch Wiki](https://wiki.archlinux.org/) is the best collection of all, and most of it is true for other distributions too. For questions there are [Unix & Linux Stack Exchange](https://unix.stackexchange.com/) and the forums of the distributions. Ask with three things: what you wanted, what you typed, and the exact text of the error.

Read a command before you run it, no matter whether it comes from a forum, from a blog or from an AI. If it starts with `sudo`, or if it has the form `curl ... | sh`, you give somebody else the power over your computer. In the virtual machine you can afford to try it.

### Exercises

**1.** A colleague says: "I have Linux 13." Another one says: "Our server has Linux 6.12." What do they mean?

<details>
<summary>Answer</summary>

The first one means the version of his distribution, probably Debian 13. There is no Linux 13, the kernel is at 7. The second one means the kernel. It says little about the programs on this server: Debian 13 has this kernel, and so has RHEL 10 with a different collection of programs.

</details>

**2.** Get yourself a virtual machine, take a snapshot, and delete `/etc/passwd` with `sudo rm /etc/passwd`. What still works? Try `whoami`, `ls -l /home` and `sudo ls`. Then go back to the snapshot.

<details>
<summary>Answer</summary>

`whoami` says that it cannot find a name for user ID 1000, and `ls -l` shows the number 1000 in the place of your name. The system thinks in numbers, and the file was the list that turns them into names. `sudo` refuses to work, because "you do not exist in the passwd database". So you cannot repair it from here, and the snapshot is the quick way out.

</details>

**3.** A company changes the kernel for its routers and sells them. A second company changes it for the servers in its own building. Who has to publish the changes?

<details>
<summary>Answer</summary>

The first one, and only to its customers: they have received the changed program and can demand the source code. In practice this means that everybody can get it. The second company has given nothing to anybody and may keep its changes. Many send them to the kernel project anyway, because otherwise they would have to carry them over into every new version themselves.

</details>

**4.** You put a small server into the cellar. It shall run for years, and you want to look after it as little as possible. Which of these fits: Arch Linux, Fedora, Debian? What will you have to do in any case?

<details>
<summary>Answer</summary>

Debian. Its versions are repaired for about five years, counting the time of the long-term support, and in between nothing changes its behaviour. With Fedora you would have to go to a new version every year, and Arch wants attention every few weeks. But no choice frees you from the updates. Let the server install the security updates by itself, and look at it now and then ([Package Managers](https://github.com/djeada/Linux-Notes/blob/main/notes/package_managers.md)).

</details>
