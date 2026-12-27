## Linux Kernel

Here is a program with one forbidden instruction. `cli` tells the processor to ignore interrupts. If it worked, no key, no network card and no clock could get the processor's attention any more, and the program would own the computer until somebody pulls the plug.

```console
$ cat > cli.c <<'EOF'
> #include <stdio.h>
> int main(void) {
>     fputs("I take over the computer.\n", stderr);
>     __asm__("cli");
>     fputs("Mine!\n", stderr);
> }
> EOF
$ gcc -o cli cli.c
$ ./cli
I take over the computer.
bash:   702 Segmentation fault      ./cli
$ sudo ./cli
I take over the computer.
bash:   703 Segmentation fault      sudo ./cli
```

Nothing happens to the computer, and the program is dead. The second try shows that this is not a question of permissions, because root cannot do it either. The processor itself refuses. It has a mode in which everything is allowed, and only one program on your computer runs in this mode: the *kernel*. All the others have to ask it.

That is the whole idea, and most of this note follows from it: how programs ask, what it costs, how to add code to the kernel, and how to change its settings.

### Two modes

A processor of the x86 family has four modes, called *rings*, and Linux uses two of them. In ring 0, or *kernel mode*, every instruction works. In ring 3, *user mode*, a program can calculate, jump around in its own code and use its own memory. The dangerous instructions, such as switching off interrupts, talking to a disk or changing who sees which memory, end with an error. Your shell runs in user mode, and so do the browser, `sudo` and all of systemd.

So the processor changes to kernel mode only at a few doors, and behind each door stands the kernel's own code:

- The program asks for something. This is a *system call*.
- The program makes a mistake, such as our `cli`, a division by zero or a wrong address. The processor stops it and asks the kernel what to do. The answer is usually "Segmentation fault".
- The hardware reports something, for example an arrived network packet or a pressed key. This is an *interrupt*.

The third door explains why `cli` has to be forbidden. A clock interrupts the processor, 250 times a second in Debian's kernel, and each time the kernel can decide that another program should go on. A program with an endless loop cannot prevent this. Without interrupts it could. (How the kernel chooses the next one is told in [Processes](https://github.com/djeada/Linux-Notes/blob/main/notes/processes.md).)

### How a program asks

`cat` prints a file, but in user mode it can reach neither the disk nor the terminal. `strace` shows what it asks the kernel for:

```console
$ echo hello > note.txt
$ strace -o calls.txt cat note.txt
hello
$ grep -A 20 'note.txt", O_RDONLY' calls.txt
openat(AT_FDCWD, "note.txt", O_RDONLY)  = 3
fstat(3, {st_mode=S_IFREG|0664, st_size=6, ...}) = 0
fadvise64(3, 0, 0, POSIX_FADV_SEQUENTIAL) = 0
mmap(NULL, 270336, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0x7f8b518b0000
read(3, "hello\n", 262144)              = 6
write(1, "hello\n", 6)                  = 6
read(3, "", 262144)                     = 0
munmap(0x7f8b518b0000, 270336)          = 0
close(3)                                = 0
close(1)                                = 0
close(2)                                = 0
exit_group(0)                           = ?
+++ exited with 0 +++
```

![cat asks the kernel four times: openat returns 3, read returns 6, write returns 6, and exit_group does not return](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/kernel_border.svg)

Each line is one system call: the program puts a number and some values into registers, and one instruction (`syscall`) takes the processor through the door. The kernel checks the request, for example whether you may read this file, does the work, and goes back. `openat` returns the number 3, and `cat` uses it from then on for this file. `read` copies the six bytes into the memory of `cat`, and `write` copies them to the terminal. The next `read` returns 0, which means that the file has ended.

`cat` does not know whether the file is on a disk, on a USB stick or on a server at the other end of the building. It says `read`, and the kernel finds the driver. This is the second job of the kernel, beside keeping order: it hides the differences between devices, so that a program from 1995 can read a disk that was built last year.

### What it costs

A system call is much slower than a call inside a program, because the processor has to save its state, change the mode and come back. `dd` lets us try this. It reads and writes in pieces of the size `bs`:

```console
$ dd if=/dev/zero of=/dev/null bs=1 count=2000000
2000000+0 records in
2000000+0 records out
2000000 bytes (2.0 MB, 1.9 MiB) copied, 0.479698 s, 4.2 MB/s
$ dd if=/dev/zero of=/dev/null bs=1M count=2000
2000+0 records in
2000+0 records out
2097152000 bytes (2.1 GB, 2.0 GiB) copied, 0.0303959 s, 69.0 GB/s
```

The first command moved 2 MB, one byte at a time, and needed 4 million system calls. The second one moved a thousand times as much with 4000 calls, and was faster. One call costs roughly a tenth of a microsecond. That is nothing, unless you do it for every byte.

We can turn this into a formula. To read *N* bytes in pieces of *s* bytes, a program needs *N/s* calls. If a call costs *t* and copying one byte costs *c*, the time is

$$T = \frac{N}{s} t + N c$$

The first part shrinks when the pieces grow, the second does not. We measured it with a file of 16 MiB that was already in memory:

![Time to read 16 MiB against the size of the pieces: it falls in a straight line from 2.9 s at 1 byte to 4 ms at 1 KiB, and from 4 KiB on stays between 1 and 2 ms](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/kernel_chunks.svg)

With one byte per call, 16.8 million calls of 0.17 µs make 2.9 seconds. Up to a few hundred bytes every doubling halves the time. From 4 KiB on most of it is copying, and larger pieces do not help much. This is why programs collect their output in a buffer and why the standard buffer of C is 4096 bytes for a file. It is also the reason why a script that starts a new program for every line is so slow: starting a process takes something like half a millisecond, as long as a few thousand of these calls.

### Two halves of the memory

Every program sees its own memory. The address 4096 in one program has nothing to do with the address 4096 in another, because a part of the processor, the *memory management unit*, translates each address with a table that belongs to the running process. The kernel writes these tables. They also contain the kernel itself, in the upper half, but marked "only for kernel mode":

![The 256 TiB of addresses: the lower 128 TiB belong to the program, the upper 128 TiB to the kernel](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/kernel_memory.svg)

The lower half is different in every process, the upper half the same in all. A program can print the map of its own half:

```console
$ awk '/r-xp|heap|stack/ {print $1, $2, $6}' /proc/self/maps
55a7ccfa1000-55a7ccfbe000 r-xp /usr/bin/mawk
55a802e6e000-55a802e8f000 rw-p [heap]
7f7cef0a8000-7f7cef20b000 r-xp /usr/lib/x86_64-linux-gnu/libc.so.6
7f7cef285000-7f7cef302000 r-xp /usr/lib/x86_64-linux-gnu/libm.so.6
7f7cef36e000-7f7cef370000 r-xp [vdso]
7f7cef371000-7f7cef399000 r-xp /usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2
7ffd75182000-7ffd751a3000 rw-p [stack]
```

You see the code of the program and its data (`heap`) at the lower end, and the libraries and the `stack` near the upper one. All the numbers are smaller than 800000000000, which is the 128 TiB of the figure written in hexadecimal. There is no line for the kernel. If a program tries to read there anyway, the processor stops it as it stopped `cli`, and it gets a segmentation fault. Even the kernel's addresses are a secret, because an attacker could use them. They change at every start, and only root gets to see them:

```console
$ grep ' _text$' /proc/kallsyms
0000000000000000 T _text
$ sudo grep ' _text$' /proc/kallsyms
ffffffff92400000 T _text
```

On old computers with 32 bits there were only 4 GiB of addresses in total. The kernel had the last gigabyte, from 0xC0000000, and a program could use at most three. You still find this picture in many books.

### Which kernel is this?

```console
$ uname -r
6.12.122+deb13-cloud-amd64
$ ls /boot
System.map-6.12.122+deb13-cloud-amd64
config-6.12.122+deb13-cloud-amd64
efi
grub
initrd.img-6.12.122+deb13-cloud-amd64
vmlinuz-6.12.122+deb13-cloud-amd64
```

The name `6.12.122+deb13-cloud-amd64` has several parts. 6.12 is the version from the kernel developers, 122 counts the corrections they made to it afterwards, and the rest comes from Debian: for release 13, the variant for virtual machines, for processors with 64 bits. The four files in `/boot` belong together:

| File | What it is |
| --- | --- |
| `vmlinuz-...` | the kernel, compressed, 12 MB |
| `initrd.img-...` | a small system that helps with the start, see [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md). RHEL calls it `initramfs-....img` |
| `config-...` | the options with which this kernel was built |
| `System.map-...` | addresses of the functions, for people who search for errors. Debian leaves only a hint here where to get it |

After an update you will find two sets, because the old kernel stays installed. This is on purpose. If the new one does not work with your computer, you choose the old one in the boot menu, which is explained in System Startup too. `dpkg -l 'linux-image*'` lists the installed kernels on Debian and Ubuntu, `rpm -q kernel` on RHEL and Fedora. An installed kernel is not yet the running one. That takes a reboot, and `uname -r` tells you whether it has happened.

A new version appears every nine or ten weeks. The first number has no meaning of its own: 5.19 was followed by 6.0 only because the second number had become large. Most versions are cared for until the next one is out. About one per year is a *longterm* version and gets corrections for years. In December 2026 [kernel.org](https://www.kernel.org/category/releases.html) lists 6.6, 6.12, 6.18 and 7.3 among them. If you ask whether a feature is there, these are some of the milestones:

| Since | Feature |
| --- | --- |
| 3.18 (2014) | overlayfs, on which container images are built, and the first part of eBPF |
| 4.5 (2016) | version 2 of control groups, which limit [containers](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md) |
| 5.1 (2019) | io_uring: programs hand over many requests with one call |
| 5.6, 5.7 (2020) | WireGuard, exFAT |
| 5.15 (2021) | a driver that can write NTFS properly |
| 6.1 (2022) | the first support for drivers written in Rust |
| 6.6 (2023) | the scheduler EEVDF |
| 6.12 (2024) | real-time scheduling, without patches |

The version alone does not tell you everything. Distributions keep one version for years and carry over corrections, and Red Hat carries over features and drivers too. A `6.12.0-264.el10` from RHEL has little in common with the 6.12.0 of November 2024. So "this kernel is old and must have that hole" is often wrong. The security pages of the distribution know the answer.

### Modules

This kernel can read Btrfs, but you do not find Btrfs in memory. Most drivers are *modules*, files that are loaded when they are needed:

```console
$ find /lib/modules/$(uname -r) -name '*.ko*' | wc -l
1138
$ lsmod | wc -l
49
$ lsmod | grep btrfs
$ sudo modprobe -v btrfs
insmod /lib/modules/6.12.122+deb13-cloud-amd64/kernel/lib/libcrc32c.ko.xz
insmod /lib/modules/6.12.122+deb13-cloud-amd64/kernel/lib/raid6/raid6_pq.ko.xz
insmod /lib/modules/6.12.122+deb13-cloud-amd64/kernel/crypto/xor.ko.xz
insmod /lib/modules/6.12.122+deb13-cloud-amd64/kernel/crypto/blake2b_generic.ko.xz
insmod /lib/modules/6.12.122+deb13-cloud-amd64/kernel/fs/btrfs/btrfs.ko.xz
$ lsmod | grep -E '^(btrfs|xor|raid6_pq) '
btrfs                2162688  0
xor                    20480  1 btrfs
raid6_pq              122880  1 btrfs
```

You asked for one module, and `modprobe` loaded several. Btrfs uses functions from `xor`, `raid6_pq` and others, and `modprobe` knows this from the file `modules.dep`. The last column of `lsmod` shows the same thing from the other side: `1 btrfs` behind `xor` means that one module uses it, namely `btrfs`. As long as this is so, `xor` cannot go:

```console
$ sudo rmmod xor
rmmod: ERROR: Module xor is in use by: btrfs
$ sudo modprobe -r btrfs
$ lsmod | grep -c btrfs
0
```

`modprobe -r` removes a module together with the ones that nobody needs any more. There is an older pair of commands, `insmod` and `rmmod`, which do exactly one thing with one file and do not look at dependencies:

```console
$ cp $(sudo modinfo -n btrfs) .
$ unxz btrfs.ko.xz
$ sudo insmod btrfs.ko
insmod: ERROR: could not insert module btrfs.ko: Unknown symbol in module
$ sudo dmesg | grep 'btrfs: Unknown' | head -n 2
[    5.433182] btrfs: Unknown symbol raid6_datap_recov (err -2)
[    5.433735] btrfs: Unknown symbol xor_blocks (err -2)
```

"Unknown symbol" means that a function is missing which another module should provide. `insmod` is useful for a module that you have just built, and we will need it soon.

You rarely load a module by hand. When the kernel finds a device or needs a filesystem, it asks for the module itself ([Hardware](https://github.com/djeada/Linux-Notes/blob/main/notes/hardware.md) shows how it finds the right one). To have one loaded at every start, write its name into a file such as `/etc/modules-load.d/my.conf`. `modinfo` tells you what a module is, who wrote it, and which parameters it has. (On Debian `modinfo`, `modprobe` and `sysctl` are in `/usr/sbin`, where a normal user's shell does not look. Therefore the `sudo`, or write the full path.)

```console
$ sudo modinfo dummy | head -n 6
filename:       /lib/modules/6.12.122+deb13-cloud-amd64/kernel/drivers/net/dummy.ko.xz
alias:          rtnl-link-dummy
description:    Dummy netdevice driver which discards all packets sent to it
license:        GPL
depends:
intree:         Y
$ sudo modinfo -p dummy
numdummies:Number of dummy pseudo devices (int)
```

Parameters of a module are given when it is loaded, as in `modprobe dummy numdummies=2`, or once and for all in `/etc/modprobe.d/`. The current values of a loaded module are in `/sys/module/<name>/parameters/`.

### Keeping a module out

Sometimes you want the opposite. The free driver `nouveau` must stay away if you use the one from NVIDIA, or a rarely used protocol has a security hole. The usual advice is a `blacklist` line, and it does less than its name says. We try it with `dummy`, a network card that does not exist. When you create one, the kernel asks for the module:

```console
$ echo "blacklist dummy" | sudo tee /etc/modprobe.d/dummy.conf
blacklist dummy
$ sudo ip link add test0 type dummy
Error: Unknown device type.
$ sudo modprobe dummy
$ lsmod | grep dummy
dummy                  12288  0
```

The automatic way is blocked, but whoever asks for the module by its name still gets it. Also another module that depends on it would load it. If it has to stay out, tell `modprobe` to run something else instead of loading:

```console
$ sudo modprobe -r dummy
$ echo "install dummy /bin/false" | sudo tee -a /etc/modprobe.d/dummy.conf
install dummy /bin/false
$ sudo modprobe dummy
modprobe: ERROR: Error running install command '/bin/false' for module dummy: retcode 1
modprobe: ERROR: could not insert 'dummy': Invalid argument
```

One more trap: drivers for graphics and disks are loaded very early, from the initramfs, and this contains a copy of the settings. Rebuild it after a change, with `sudo update-initramfs -u` on Debian and Ubuntu or `sudo dracut -f` on RHEL and Fedora.

### A module of your own

A module is a C file with a function for loading and one for unloading. It is not linked to the C library, because that is made of system calls, and the kernel cannot ask itself. So there is no `printf`. There is `pr_info`, which writes to the kernel's log. You need a compiler and the header files of exactly your kernel (`linux-headers-amd64` on Debian, `linux-headers-generic` on Ubuntu, `kernel-devel` on RHEL; for our virtual machine `linux-headers-cloud-amd64`).

```console
$ mkdir hello
$ cd hello
$ cat > hello.c <<'EOF'
> #include <linux/module.h>
> 
> static char *name = "world";
> module_param(name, charp, 0644);
> MODULE_PARM_DESC(name, "whom to greet");
> 
> static int __init hello_start(void)
> {
>     pr_info("hello, %s\n", name);
>     return 0;
> }
> 
> static void __exit hello_stop(void)
> {
>     pr_info("goodbye, %s\n", name);
> }
> 
> module_init(hello_start);
> module_exit(hello_stop);
> MODULE_DESCRIPTION("Says hello");
> MODULE_LICENSE("GPL");
> EOF
$ echo 'obj-m := hello.o' > Makefile
$ make -C /lib/modules/$(uname -r)/build M=$PWD modules
make: Entering directory '/usr/src/linux-headers-6.12.122+deb13-cloud-amd64'
  CC [M]  /home/ada/hello/hello.o
  MODPOST /home/ada/hello/Module.symvers
  CC [M]  /home/ada/hello/hello.mod.o
  CC [M]  /home/ada/hello/.module-common.o
  LD [M]  /home/ada/hello/hello.ko
  BTF [M] /home/ada/hello/hello.ko
make: Leaving directory '/usr/src/linux-headers-6.12.122+deb13-cloud-amd64'
$ sudo insmod hello.ko name=Ada
$ cat /sys/module/hello/parameters/name
Ada
$ sudo rmmod hello
$ sudo journalctl -k -o cat -n 4
hello: loading out-of-tree module taints kernel.
hello: module verification failed: signature and/or required key missing - tainting kernel
hello, Ada
goodbye, Ada
```

`make -C` goes to the build system of the kernel, and `M=` tells it where our module is. The log contains two complaints before the greeting. The kernel is now *tainted*, stained: code from outside is running in it, and nobody has signed it. If you report an error of this kernel, the developers will first ask you to repeat it without the foreign module.

On a computer with Secure Boot the second complaint is an error, and the module is not loaded until you sign it with a key that the firmware knows. Modules that are not part of the kernel, such as ZFS or the one from NVIDIA, also have to be built again for every new kernel. The tool DKMS does this at each update.

### When kernel code fails

In a program, writing to the address 0 costs you the program. What does it cost in the kernel? We replace the greeting by this mistake:

```console
$ sed 's/pr_info("hello.*/WRITE_ONCE(*(int *)NULL, 1);/' hello.c > crash.c
$ echo 'obj-m := crash.o' > Makefile
$ make -s -C /lib/modules/$(uname -r)/build M=$PWD modules
$ sudo insmod crash.ko
bash:  1370 Killed                  sudo insmod crash.ko
$ sudo journalctl -k -o cat | grep -A 1 -E '^BUG|^Oops'
BUG: kernel NULL pointer dereference, address: 0000000000000000
#PF: supervisor write access in kernel mode
--
Oops: Oops: 0002 [#1] PREEMPT SMP NOPTI
CPU: 1 UID: 0 PID: 1372 Comm: insmod Tainted: G           OE      6.12.122+deb13-cloud-amd64 #1  Debian 6.12.122-1
$ lsmod | grep crash
crash                  12288  1
$ sudo rmmod crash
rmmod: ERROR: Module crash is in use
```

This is an *oops*. The kernel ends the process that was running, here `insmod`, writes a report into the log and goes on. But it goes on injured. The module is stuck, because its start never finished, and if it had held a lock, everybody who needs this lock would now wait forever. After an oops, save your work and reboot.

If the error happens in a place where the kernel cannot go on at all, it stops the computer. That is a *panic*. AlmaLinux and RHEL turn every oops into a panic (`kernel.panic_on_oops` is 1 there and 0 on Debian), because for a server a quick restart is better than wrong data. Both outcomes show the other side of kernel mode: a bug in a driver is not stopped by anything. For small additions there is a safer way, eBPF, in which the kernel checks a program before it runs it. Tools such as `bpftrace` are built on it.

### Settings of a running kernel

The kernel has about a thousand settings that you can change while it runs. They look like files under `/proc/sys`, and `sysctl` is a comfortable way to read and write them. The name is the path with dots instead of slashes:

```console
$ cat /proc/sys/vm/swappiness
60
$ sudo sysctl vm.swappiness
vm.swappiness = 60
$ sudo sysctl vm.swappiness=10
vm.swappiness = 10
```

(`sysctl -w` does the same as the last line.) After a reboot the value is 60 again. To keep it, write it into a file in `/etc/sysctl.d/`. These files are read at every start, and `sysctl --system` reads them now:

```console
$ echo "net.ipv4.ip_forward = 1" | sudo tee /etc/sysctl.d/90-router.conf
net.ipv4.ip_forward = 1
$ sudo sysctl --system | tail -n 2
kernel.pid_max = 4194304
net.ipv4.ip_forward = 1
$ ls /etc/sysctl.conf
ls: cannot access '/etc/sysctl.conf': No such file or directory
```

Most instructions on the internet use `/etc/sysctl.conf` and `sysctl -p`. Debian 13 has no such file any more and does not read it at boot if you create it. `sysctl -p` reads this one file only and never the directory. With a file of your own in `/etc/sysctl.d/` and `--system` you are right everywhere.

Always look at the result, because a setting can be accepted and still have no effect. Here is a line that you find in most lists for safer servers. It should make the computer ignore *redirects*, messages in which a stranger offers a "better route":

```console
$ sudo sysctl net.ipv4.conf.all.accept_redirects=0 net.ipv4.conf.default.accept_redirects=0
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
$ sudo sysctl net.ipv4.conf.enp0s2.accept_redirects
net.ipv4.conf.enp0s2.accept_redirects = 1
```

`default` is meant for network cards that come later, and our card was there already, so it still has a 1. And on a computer that is not a router, it is enough for *one* of `all` and the card to say yes. The redirects are still accepted. A star reaches all cards, now and at the next start:

```console
$ echo "net.ipv4.conf.*.accept_redirects = 0" | sudo tee /etc/sysctl.d/60-redirects.conf
net.ipv4.conf.*.accept_redirects = 0
$ sudo sysctl --system > /dev/null
$ sudo sysctl net.ipv4.conf.enp0s2.accept_redirects
net.ipv4.conf.enp0s2.accept_redirects = 0
```

These are other settings that people do change:

| Setting | Default | Meaning |
| --- | --- | --- |
| `net.ipv4.ip_forward` | 0 | 1 passes on packets for others: needed for a router, a VPN server, containers |
| `vm.swappiness` | 60 | 0 to 200: does the kernel, when memory is short, rather drop cached files (low) or swap out programs (high)? |
| `kernel.sysrq` | 438 | which emergency functions of the SysRq key work |
| `kernel.panic` | 0 | seconds until the restart after a panic. 0 waits forever |
| `kernel.dmesg_restrict` | 1 | only root may read the kernel log |

Be careful with collections of "performance settings". Many were written for kernels of 2005 and make things worse today. Three examples that you still meet everywhere:

```console
$ sudo sysctl fs.file-max kernel.shmmax net.ipv4.tcp_syncookies kernel.randomize_va_space
fs.file-max = 9223372036854775807
kernel.shmmax = 18446744073692774399
net.ipv4.tcp_syncookies = 1
kernel.randomize_va_space = 2
```

The advice says "raise `fs.file-max` to 100000" for busy web servers. Here that would *lower* the limit from practically infinite to 100000 for the whole system. The error "Too many open files" nearly always comes from the limit of the single process, which is often 1024 (`ulimit -n`, or `LimitNOFILE=` in the unit of a service). It is the same with `kernel.shmmax` for databases. And SYN cookies, which protect against floods of half-open connections, and the random addresses of programs (value 2) have been switched on for many years.

### One setting with numbers

One of these recommendations is right in some cases, and we can calculate in which. Suppose you copy large files to a server on another continent. An answer needs *r* = 100 ms. TCP may have only a limited amount of data on the way, at most what fits into the receiver's buffer. Then it has to wait for a confirmation. So at most one window *W* arrives per round trip:

$$\text{rate} \le \frac{W}{r}$$

`net.ipv4.tcp_rmem` holds three numbers, the smallest, the first and the largest size of this buffer. The kernel lets it grow as needed, up to the third:

```console
$ sudo sysctl net.ipv4.tcp_rmem
net.ipv4.tcp_rmem = 4096        131072  6291456
```

With 6 MiB and 100 ms this makes at most 63 MB/s, however fast the line is. We tried it on an imitated line with a round trip of 50 ms and buffers of different sizes:

![Rate against the size of the receive buffer: from 1.9 MB/s at 128 KiB it rises in a nearly straight line to 73 MB/s at 6 MiB and 93 MB/s at 8 MiB, always below the line of buffer divided by round trip](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/kernel_window.svg)

Twice the buffer, twice the rate, as the formula says. But the points are 25 to 46 % below the limit, because the kernel needs a part of the buffer for its own notes about the packets. So plan with about half of it. To fill a line of 1 Gbit/s (125 MB/s) with a round trip of 100 ms, 12.5 MB have to be on their way, and a buffer of 32 MiB is a reasonable maximum. In a file in `/etc/sysctl.d/`, on both sides:

```text
net.ipv4.tcp_rmem = 4096 131072 33554432
net.ipv4.tcp_wmem = 4096 16384 33554432
```

`tcp_wmem` is the buffer of the sender, at most 4 MiB by default, and it limits the rate in the same way. In your own building, where a round trip takes 1 ms or less, the default is enough for several gigabytes per second, and larger numbers bring nothing. They do not help either if packets get lost on the way, because then TCP slows down by itself.

### Building a kernel

You hardly ever have to build one. The distribution's kernel has modules for almost everything, and a smaller kernel does not make a normal computer noticeably faster. There remain good reasons: hardware that needs a newer version or a patch, a tiny device, the search for the change that broke something, and curiosity. Before you start, look whether a newer kernel exists as a package. Debian offers one in its *backports*, Ubuntu calls it *HWE*.

A build needs at least 12 GB of space and keeps all processors busy, from some minutes to hours. The following commands were therefore not run for this note. They follow the [guide in the kernel documentation](https://docs.kernel.org/admin-guide/quickly-build-trimmed-linux.html). Take the version from [kernel.org](https://www.kernel.org/):

```bash
sudo apt install bc binutils bison dwarves flex gcc git make openssl perl-base libssl-dev libelf-dev libncurses-dev
wget https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.tar.xz
tar -xf linux-6.18.tar.xz
cd linux-6.18
cp /boot/config-$(uname -r) .config                 # start from options that work
scripts/config --set-str SYSTEM_TRUSTED_KEYS ''     # Debian and Ubuntu: a file you do not have
make olddefconfig                                   # defaults for everything that is new
make menuconfig                                     # change something, if you want
make -j$(nproc)
sudo make modules_install                           # to /lib/modules/6.18.0
sudo make install                                   # to /boot, with initramfs and boot menu
```

The options are the interesting part. There are thousands, and each has one of three values. `menuconfig` writes them as `[*]` or `<*>` for "part of the kernel", `<M>` for "a module", and `[ ]` for "not at all". Space changes the value, `/` searches, `?` explains. The configuration of your running kernel looks like this:

```console
$ grep -c '=y' /boot/config-$(uname -r)
1805
$ grep -c '=m' /boot/config-$(uname -r)
1139
$ grep -E '^CONFIG_(EXT4_FS|BTRFS_FS|VIRTIO_BLK|HZ)=' /boot/config-$(uname -r)
CONFIG_HZ=250
CONFIG_VIRTIO_BLK=m
CONFIG_EXT4_FS=y
CONFIG_BTRFS_FS=m
```

What must be there before any module can be loaded needs some thought. The root filesystem here is ext4, which is built in, but the driver of the disk, `virtio_blk`, is a module. So this kernel cannot start without an initramfs that brings this module along. If you build a kernel and forget it, you will meet the message "VFS: Unable to mount root fs" (System Startup shows it).

`make localmodconfig` instead of `olddefconfig` keeps only the modules that are loaded at the moment. This shortens the build a lot, and next month the kernel does not know your new USB microphone. The last command, `make install`, calls the scripts of the distribution, which create the initramfs and add an entry to the boot menu. If they are missing, run `update-initramfs -c -k <version>` and `update-grub` yourself. On Debian and Ubuntu, `make bindeb-pkg` builds packages instead, and these can be removed cleanly later. In every case keep the old kernel.

If you only want to look around, the source is worth a visit even without building. `kernel/` contains the core with the scheduler, `mm/` the memory management, `fs/` the filesystems, `net/` the network protocols, `arch/` everything that depends on the processor, and `drivers/` far more code than all the others together. The driver of a very common network card, for example, is in `drivers/net/ethernet/realtek/r8169_main.c`.

### Exercises

1. Find out how many system calls `ls /usr/bin` makes and which one is most frequent.

<details>
<summary>Answer</summary>

`strace -c ls /usr/bin > /dev/null` prints a table with the number of calls of each kind. With `ls -l` the number grows a lot, because `ls` then has to ask about every single file (`statx`), and with a few thousand files in the directory that is a few thousand calls more.
</details>

2. A program reads a sensor through a file and calls `read` for one byte at a time, 50 million times per day. A colleague wants to rewrite it with larger reads "because system calls are expensive". What do you say?

<details>
<summary>Answer</summary>

Calculate first. 50 million calls of 0.15 µs are 7.5 seconds per day, or less than 0.01 % of one processor. The rewrite is not worth it. If the same program read a file of 10 GB this way, it would need 25 minutes instead of a few seconds, and then it would be.
</details>

3. `sudo modprobe btrfs` works with your kernel. You build the same module from a source with another version and get "Invalid module format". Why is the kernel so strict?

<details>
<summary>Answer</summary>

A module calls functions of the kernel and uses its data structures directly. If a structure has one more field in the other version, the module would read and write at the wrong places, and nothing would stop it. So the kernel compares the version in the module (`modinfo -F vermagic`) and refuses. For programs in user mode it is different: the system calls stay compatible, and programs from twenty years ago still run.
</details>

4. In a virtual machine that you can afford to lose, make the kernel panic: `echo c | sudo tee /proc/sysrq-trigger`. What is on the screen, what do you find in the log after the restart, and how do you get a restart without a person?

<details>
<summary>Answer</summary>

The console shows "Kernel panic - not syncing: sysrq triggered crash" with a list of the functions that were active. The journal has nothing about it, because nobody could write to the disk any more. Servers use `kdump` for this: a second small kernel waits in memory, is started by the panic and saves the memory of the first. With `kernel.panic = 10` in `/etc/sysctl.d/` the computer starts again after ten seconds.
</details>

5. Sound worked with kernel 6.12 and is dead with 6.13. Suppose there are 14 000 changes between the two. How many kernels do you have to build at most to find the guilty one?

<details>
<summary>Answer</summary>

Fourteen. You test the one in the middle, and depending on the result the change is in the first or the second half. Each test halves the number, and 2 to the power of 14 is 16384. `git bisect start v6.13 v6.12` does the bookkeeping: it checks out the middle, you build and try it, and say `git bisect good` or `git bisect bad`.
</details>

6. Your computer has two installed kernels, and `uname -r` shows the older one, although the update was last week. Name two possible reasons.

<details>
<summary>Answer</summary>

Most often the computer has not been restarted since the update. On Debian and Ubuntu the file `/var/run/reboot-required` reminds you, if the package `unattended-upgrades` or `update-notifier-common` is installed. Otherwise the boot menu may be set to a fixed entry, for example `GRUB_DEFAULT` in `/etc/default/grub`, or the package that always points to the newest kernel (`linux-image-amd64`) is not installed.
</details>
