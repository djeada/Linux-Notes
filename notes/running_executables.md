## Running Executables

A friend sends Ada a small program that he has compiled on Alpine Linux. She saves it on her Debian machine and starts it:

```console
$ ls -l hello
-rwxrwxr-x 1 ada ada 17888 Dec 28 09:00 hello
$ ./hello
bash: ./hello: cannot execute: required file not found
```

A required file is not found. Older versions of Bash even say "No such file or directory", although `ls` has just shown the file.

Starting a program is a request to the kernel: replace what is running in this process by the contents of that file. The kernel looks at the first bytes to see what it has got. In most cases the file cannot run alone. It names a helper, and the kernel starts the helper. The message above is about the helper. To understand it, and most other errors of this kind, we follow a program from the command line to its first instruction.

### Copy, then replace

When you type `date`, the shell looks for a file with that name in the directories of `PATH`. This is work of the shell, and [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md) describes it. The kernel knows nothing of `PATH` and wants the path of a file. Then two system calls follow, and `strace` can show them:

```console
$ strace -f -e trace=clone,execve -o trace bash -c 'date; echo done'
Mon Dec 28 09:00:05 UTC 2026
done
$ grep -oE '^[0-9]+ +(clone|execve\([^]]*\])' trace
718   execve("/usr/bin/bash", ["bash", "-c", "date; echo done"]
718   clone
719   execve("/usr/bin/date", ["date"]
```

The first number is the process. Bash makes a copy of itself with `clone` (the older name, `fork`, is still what everybody calls it). The copy, which has a number of its own, calls `execve`, and from then on it is `date`. The first Bash waits until it has ended and goes on with `echo`.

![Bash copies itself, the copy is replaced by date, and the first Bash waits for its end](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/exec_fork.svg)

`execve` gets three things: the path of the file, the list of arguments, and the environment. The first argument is by custom the name of the program, so `ls -l /tmp` becomes `execve("/usr/bin/ls", ["ls", "-l", "/tmp"], ...)`. Without `-f`, `strace` follows only the first process and would have missed `date`.

`execve` does not create a process. It replaces the program in the present one. We can see this with a program that replaces itself:

```console
$ cat > swap.c <<'END'
> #include <stdio.h>
> #include <unistd.h>
> 
> int main(void) {
>     printf("before: process %d\n", getpid());
>     fflush(stdout);
>     execl("/bin/sh", "sh", "-c", "echo after:  process $$", (char *)NULL);
>     perror("exec");
>     return 1;
> }
> END
$ gcc -o swap swap.c
$ ./swap
before: process 739
after: process 739
```

The number is the same, and the line with `perror` was never reached. After a successful `execve` there is nobody left to return to. Code, memory and variables of the old program are gone. (This is what `fflush` is for. Text that still waits in the memory of the program would be lost.) What stays is what belongs to the process: its number, its parent, the user, the current directory, and the open files. Redirections work because of this. The copy of the shell opens the file first and then becomes the program, which finds it open.

The shell has a command for it, `exec`. Without a copy, the program takes the place of the shell. Scripts that only prepare something for another program should end this way, with `exec "$@"` or `exec /usr/bin/server`. Then no shell stands between the service manager and the program, and a signal reaches the right one.

### The first bytes decide

```console
$ head -c 4 /usr/bin/ls | od -c
0000000 177   E   L   F
0000004
$ head -c 11 /usr/bin/ldd | od -c
0000000   #   !   /   b   i   n   /   b   a   s   h
0000013
$ file -b hello /usr/bin/ldd
ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib/ld-musl-x86_64.so.1, with debug_info, not stripped
Bourne-Again shell script, ASCII text executable
```

A compiled program begins with the byte 0x7f and the letters `ELF`, the name of its format. A script begins with `#!`. The kernel does not care about the ending of the file name. You can call a program `photo.jpg`, and it runs.

For a script the kernel reads the rest of the first line, starts the program named there, and adds the path of the script. An unusual interpreter makes this visible:

```console
$ printf '#!/bin/echo hello\n' > show
$ chmod +x show
$ ./show a b
hello ./show a b
```

The kernel started `/bin/echo` with the arguments `hello`, `./show`, `a` and `b`. For `#!/bin/sh` the result is `/bin/sh ./script a b`, which is just what you could have typed. All of this happens inside one `execve`.

After the interpreter there is room for one argument, not for several. The kernel cuts the line only once:

```console
$ printf '#!/usr/bin/env python3 -u\nprint("hi")\n' > hi.py
$ chmod +x hi.py
$ ./hi.py
env: ‘python3 -u’: No such file or directory
env: use -[v]S to pass options in shebang lines
$ sed -i '1s/env/env -S/' hi.py
$ ./hi.py
hi
```

`env` is used here because the kernel wants a full path and does not search `PATH`. `env` does search it, so the line works wherever Python or Bash is installed. `env -S` splits the argument itself.

And now a script that was edited on Windows:

```console
$ printf '#!/bin/sh\r\necho hi\r\n' > win.sh
$ chmod +x win.sh
$ ./win.sh
bash: ./win.sh: cannot execute: required file not found
$ head -1 win.sh | cat -A
#!/bin/sh^M$
```

This is Ada's message again, and again the file exists. Windows ends its lines with two characters, and `^M` is the first of them. So the kernel looks for an interpreter called `/bin/sh^M`. `sed -i 's/\r$//' win.sh` repairs the file.

A text file without `#!` is refused by the kernel. If you start it from Bash, it runs all the same, because Bash then reads the file itself. Other programs give up:

```console
$ echo 'echo "running"' > bare
$ chmod +x bare
$ ./bare
running
$ python3 -c 'import subprocess; subprocess.run("./bare")' 2>&1 | tail -1
OSError: [Errno 8] Exec format error: './bare'
```

If a script works at the prompt and fails with "Exec format error" as a systemd service, it lacks its first line. The same words appear if a program was compiled for another processor, for example on a Raspberry Pi.

The list of formats can be extended while the system runs. This is how Windows programs start Wine, or programs for ARM start an emulator. For a small demonstration we tell the kernel to open files that end in `.list` with `cat`:

```console
$ echo ':list:E::list::/usr/bin/cat:' | sudo tee /proc/sys/fs/binfmt_misc/register
:list:E::list::/usr/bin/cat:
$ echo "buy milk" > shopping.list
$ chmod +x shopping.list
$ ./shopping.list
buy milk
$ echo -1 | sudo tee /proc/sys/fs/binfmt_misc/list > /dev/null
```

### May it run at all?

Before the kernel reads anything it checks the permission `x`. For a script this is only half of the story, because the interpreter has to read it:

```console
$ cp win.sh plain.sh
$ sed -i 's/\r$//' plain.sh
$ chmod 644 plain.sh
$ ./plain.sh
bash: ./plain.sh: Permission denied
$ sh plain.sh
hi
$ chmod 111 plain.sh
$ ./plain.sh
/bin/sh: 0: cannot open ./plain.sh: Permission denied
```

`sh plain.sh` needs no `x`, because there the program is `sh` and the script is only a file it reads. With `x` alone, the script starts, and `sh` cannot read it. A compiled program would run with these permissions, since only the kernel has to read it.

A whole filesystem can be mounted with the option `noexec`, as some people do with `/tmp`. Then nothing on it can be started, whatever its permissions. `sh /tmp/script` still works for the reason just given, so this is a hurdle and not a wall.

When a program cannot be started, the shell reports 127 for "not found" and 126 for "found, but it cannot be run":

| Message | Status | What it means |
| --- | --- | --- |
| `command not found` | 127 | no such name in `PATH` |
| `cannot execute: required file not found` | 127 | the interpreter or the loader named in the file is missing |
| `error while loading shared libraries` | 127 | the program has started, but one of its libraries is missing |
| `Permission denied` | 126 | no `x`, a filesystem with `noexec`, or a directory on the way that you may not enter |
| `cannot execute binary file: Exec format error` | 126 | made for another processor, or no known format |

### Inside a compiled program

We make a program that uses a library of its own, so that we see all parts:

```console
$ mkdir lib
$ echo 'const char *greeting(void) { return "hello"; }' > greet.c
$ cat > main.c <<'END'
> #include <stdio.h>
> const char *greeting(void);
> int main(void) { puts(greeting()); return 0; }
> END
$ gcc -shared -fPIC -o lib/libgreet.so greet.c
$ gcc -o greet main.c -Llib -lgreet
$ readelf -h greet | grep -E 'Class|Machine|Entry'
  Class:                             ELF64
  Machine:                           Advanced Micro Devices X86-64
  Entry point address:               0x1060
$ readelf -lW greet | grep -E 'Type|LOAD|INTERP|interpreter'
  Type           Offset   VirtAddr           PhysAddr           FileSiz  MemSiz   Flg Align
  INTERP         0x000394 0x0000000000000394 0x0000000000000394 0x00001c 0x00001c R   0x1
      [Requesting program interpreter: /lib64/ld-linux-x86-64.so.2]
  LOAD           0x000000 0x0000000000000000 0x0000000000000000 0x000670 0x000670 R   0x1000
  LOAD           0x001000 0x0000000000001000 0x0000000000001000 0x00016d 0x00016d R E 0x1000
  LOAD           0x002000 0x0000000000002000 0x0000000000002000 0x0000fc 0x0000fc R   0x1000
  LOAD           0x002dc0 0x0000000000003dc0 0x0000000000003dc0 0x000260 0x000268 RW  0x1000
```

The header says for which processor the program was made and where its first instruction is, the *entry point*. That is not `main` but a few lines of start-up code from the C library, which calls `main` later.

The lines with `LOAD` are parts of the file that the kernel places into memory. The flags `R`, `W` and `E` say what is allowed there: the machine code may be executed but not changed, the variables may be changed but not executed. Placing does not mean reading. The kernel only notes which part of the file belongs to which address, and a page is read from the disk when the program touches it for the first time. So a large program is not a slow one. We blew one up to 300 MB, and it started as quickly as before with 16 kB.

`INTERP` is the helper. For compiled programs it is called the *dynamic linker* or loader. The kernel puts it into memory next to the program and starts *it*. The loader finds the libraries, connects them, and then jumps to the entry point. Now look at Ada's file:

```console
$ readelf -l hello | grep interpreter
      [Requesting program interpreter: /lib/ld-musl-x86_64.so.1]
$ ls /lib/ld-musl-x86_64.so.1
ls: cannot access '/lib/ld-musl-x86_64.so.1': No such file or directory
```

Here is the missing file. Alpine Linux uses a small C library called musl with its own loader, and Debian uses glibc. Ada's friend can compile the program on Debian, or make a program that needs no helper, which we will do below.

### Finding the libraries

Our own program has the right loader, but it does not run either:

```console
$ ./greet
./greet: error while loading shared libraries: libgreet.so: cannot open shared object file: No such file or directory
$ readelf -d greet | grep NEEDED
 0x0000000000000001 (NEEDED)             Shared library: [libgreet.so]
 0x0000000000000001 (NEEDED)             Shared library: [libc.so.6]
$ ldd greet
        linux-vdso.so.1 (0x00007f6b25be5000)
        libgreet.so => not found
        libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f6b259dc000)
        /lib64/ld-linux-x86-64.so.2 (0x00007f6b25be7000)
```

The program contains only the names of its libraries. `ldd` shows what the loader finds for each name. (`linux-vdso.so.1` is not a file. The kernel puts it into every process to make some calls faster.) The directory `lib` is known to nobody, least of all to the loader. That gcc has seen the library when it built the program does not matter now.

You can tell the loader in three ways, and it looks in this order:

![The loader looks in LD_LIBRARY_PATH, then in the RUNPATH of the program, then in the cache, then in the standard directories](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/exec_search.svg)

The variable `LD_LIBRARY_PATH` is the quickest, and good for a test. Do not set it in `~/.profile`. It is valid for every program you start, and sooner or later one of them gets a wrong library from there.

```console
$ LD_LIBRARY_PATH=$PWD/lib ./greet
hello
```

The second way is a path inside the program, the `RUNPATH`. `$ORIGIN` stands for the directory of the program, so the two can be moved together. It is the usual way for software that brings its libraries along:

```console
$ gcc -o greet main.c -Llib -lgreet -Wl,-rpath,'$ORIGIN/lib'
$ readelf -d greet | grep RUNPATH
 0x000000000000001d (RUNPATH)            Library runpath: [$ORIGIN/lib]
$ ./greet
hello
$ cp -r greet lib /tmp
$ /tmp/greet
hello
```

(Old programs may have an `RPATH` instead. It does the same but comes before `LD_LIBRARY_PATH`, so you cannot try another library with the variable. Linkers have changed to `RUNPATH` for this reason.)

The third way is for the whole system. The loader does not search the disk. It looks into a list, `/etc/ld.so.cache`, which `ldconfig` makes from the standard directories and from those in `/etc/ld.so.conf.d/`:

```console
$ gcc -o greet main.c -Llib -lgreet
$ sudo mkdir /opt/greet
$ sudo cp lib/libgreet.so /opt/greet/
$ echo /opt/greet | sudo tee /etc/ld.so.conf.d/greet.conf
/opt/greet
$ ./greet
./greet: error while loading shared libraries: libgreet.so: cannot open shared object file: No such file or directory
$ sudo ldconfig
$ ./greet
hello
$ /usr/sbin/ldconfig -p | grep greet
        libgreet.so (libc6,x86-64) => /opt/greet/libgreet.so
```

Forgetting `ldconfig` is the usual mistake after installing a library by hand. Packages run it for you.

If the wrong library is found, or none, ask the loader itself. With `LD_DEBUG=libs` it reports each step:

```console
$ LD_DEBUG=libs ./greet 2>&1 | grep -A3 'find library=libgreet'
       839:     find library=libgreet.so [0]; searching
       839:      search cache=/etc/ld.so.cache
       839:       trying file=/opt/greet/libgreet.so
       839:
```

There is one exception. If a program runs with more rights than its user, as `passwd` does, the loader ignores `LD_LIBRARY_PATH`. Otherwise anybody could give it a library of his own and would have code running as root:

```console
$ sudo rm /etc/ld.so.conf.d/greet.conf && sudo ldconfig
$ cp greet special
$ sudo chown root special
$ sudo chmod u+s special
$ LD_LIBRARY_PATH=$PWD/lib ./greet
hello
$ LD_LIBRARY_PATH=$PWD/lib ./special
./special: error while loading shared libraries: libgreet.so: cannot open shared object file: No such file or directory
```

Be careful with `ldd` as well. It may start the file you want to examine, with the helper that the file names. For a program that you do not trust, take `readelf -d` or `objdump -p`, which only read.

One more error is common: ``version `GLIBC_2.38' not found``. The library was found, but it is older than the one the program was built with. Programs run with a newer glibc than the one they were built with, not with an older one. So build on the oldest system that you want to support.

### With or without libraries

With `-static` the linker copies the needed parts of the libraries into the program. There is no `INTERP`, and no helper:

```console
$ gcc -static -o greet-static main.c greet.c
$ gcc -o greet-dynamic main.c greet.c
$ ls -l greet-static greet-dynamic
-rwxrwxr-x 1 ada ada  16016 Dec 28 09:00 greet-dynamic
-rwxrwxr-x 1 ada ada 758488 Dec 28 09:00 greet-static
$ ldd greet-static
        not a dynamic executable
```

The static program is larger, and it runs on nearly any Linux with the same processor. It would have spared Ada the trouble. (With glibc there is a catch. To look up users or host names it still wants to load libraries. musl does not have this problem.) It starts faster too, because nothing has to be searched and connected:

![Time to start and end a static program, a dynamic one, one with many libraries, a shell script and a Python script](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/exec_start.svg)

Yet distributions build nearly everything dynamically. If a hole is found in OpenSSL, one package is replaced, and all programs are safe after a restart. Of static programs you would have to find and rebuild each one. A library in memory is also shared by all programs that use it. Static linking is good for a single tool that has to run anywhere, for containers without a system in them, and for the first program after booting.

### The first program of all

That last case makes a good experiment. When the kernel has started, there is one process, and it calls `execve` for a file named `/init` or `/sbin/init`. Nothing says that this has to be systemd. We pack our static program as the only file of a tiny filesystem and start the kernel of our machine with it in a virtual machine:

```console
$ cat > first.c <<'END'
> #include <stdio.h>
> #include <sys/reboot.h>
> #include <unistd.h>
> 
> int main(void) {
>     printf("hello from process %d\n", getpid());
>     sleep(1);
>     reboot(RB_POWER_OFF);
> }
> END
$ mkdir root
$ gcc -static -o root/init first.c
$ (cd root && echo init | cpio --quiet -o -H newc) > first.cpio
$ cp /boot/vmlinuz-$(uname -r) kernel
$ boot() {
>     timeout 120 qemu-system-x86_64 -accel tcg -m 256 -nographic -no-reboot -kernel kernel \
>         -initrd "$1" -append "console=ttyS0 quiet panic=-1" < /dev/null
> }
$ boot first.cpio | grep -o 'hello.*'
hello from process 1
```

(`-accel tcg` lets QEMU imitate the processor in software. This is slower but works everywhere. On a computer of your own, `-enable-kvm` uses the real processor instead.)

A complete Linux system with one program, and it has the number 1. Such an archive is called an *initramfs*, and your own system starts with one too (see [System Startup](https://github.com/djeada/Linux-Notes/blob/main/notes/system_startup.md)). Now the same with the dynamic program:

```console
$ gcc -o root/init first.c
$ (cd root && echo init | cpio --quiet -o -H newc) > second.cpio
$ boot second.cpio | tr -d '\r' | grep -oE '(Failed|Kernel panic).*'
Failed to execute /init (error -2)
Kernel panic - not syncing: No working init found.  Try passing init= option to kernel. See Linux Documentation/admin-guide/init.rst for guidance.
```

Error -2 is `ENOENT`, no such file. It is Ada's error once more: `/init` is there, its loader is not. This time nobody is left to print a friendly message, and the kernel gives up.

`/init` may also be a script, if its interpreter is there. For small systems people take *BusyBox*, a single static program that contains a shell and a few hundred commands:

```console
$ mkdir root/bin
$ cp /usr/bin/busybox root/bin/
$ cat > root/init <<'END'
> #!/bin/busybox sh
> echo "hello from a script, process $$"
> /bin/busybox poweroff -f
> END
$ (cd root && find . | cpio --quiet -o -H newc) > third.cpio
$ boot third.cpio | grep -o 'hello.*'
hello from a script, process 1
```

### Watching the kernel

The kernel can write down when certain functions of its own are called. We pick three that belong to `execve`, limit the record to our process, and then replace ourselves by the program:

```console
$ cat > watch.sh <<'END'
> cd /sys/kernel/tracing
> echo load_script load_elf_binary begin_new_exec > set_ftrace_filter
> echo $$ > set_ftrace_pid
> echo function > current_tracer
> echo > trace
> cd - > /dev/null
> exec "$@"
> END
$ sudo bash watch.sh /usr/bin/true
$ sudo grep -oE '[a-z_]+ <-[a-z_]+' /sys/kernel/tracing/trace
load_script <-bprm_execve
load_elf_binary <-bprm_execve
begin_new_exec <-load_elf_binary
$ chmod 755 plain.sh
$ sudo bash watch.sh ./plain.sh
hi
$ sudo grep -oE '[a-z_]+ <-[a-z_]+' /sys/kernel/tracing/trace
load_script <-bprm_execve
load_script <-bprm_execve
load_elf_binary <-bprm_execve
begin_new_exec <-load_elf_binary
$ echo nop | sudo tee /sys/kernel/tracing/current_tracer > /dev/null
```

Read `A <-B` as "A was called by B". There is a function for each format, and `bprm_execve` offers them the file one after the other. For `true`, `load_script` finds no `#!` and declines. `load_elf_binary` accepts, and with `begin_new_exec` the old program is given up. From this point there is no way back. For our script, `load_script` accepts and puts `/bin/sh` in its place. Then the round begins again with the new file. An interpreter may itself be a script for this reason, up to a depth of a few levels.

The next step would be to stop the kernel there and look around with a debugger. For this you need a kernel built with debug information, and QEMU, which can be controlled by `gdb`. We did not run the following in our test machines, because building a kernel takes too long:

```bash
git clone --depth 1 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git
cd linux
make defconfig
scripts/config -e DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT -e GDB_SCRIPTS -d RANDOMIZE_BASE
make olddefconfig
make -j"$(nproc)"
make scripts_gdb

# -s: wait for gdb on port 1234, -S: stop before the first instruction
qemu-system-x86_64 -m 512 -nographic -s -S -kernel arch/x86/boot/bzImage \
    -initrd ../first.cpio -append "console=ttyS0"

# in a second terminal
gdb vmlinux -ex "target remote :1234" -ex "hbreak load_elf_binary" -ex continue
```

A normal kernel starts at a random address (KASLR), and then the breakpoints would miss. Without `RANDOMIZE_BASE` it stays where `vmlinux` says it is. How to configure and build a kernel is described in [Kernel](https://github.com/djeada/Linux-Notes/blob/main/notes/kernel.md).

### Exercises

**1.** Why can `cd` not be a program like `ls`?

<details>
<summary>Answer</summary>

The shell would start it in a copy of itself. The copy would change its current directory, which belongs to the process, and end. The shell would be where it was. So `cd` has to be a command inside the shell, a *builtin*. The same is true of `exec`, `export` and `ulimit`.

</details>

**2.** `/usr/bin/true` ends with status 0. Write a script `ok` whose only line is `#!/usr/bin/true`. What does `./ok` do, and what does `sh ok`?

<details>
<summary>Answer</summary>

`./ok` starts `/usr/bin/true ./ok`. `true` ignores its arguments, so it ends with status 0. `sh ok` starts the shell, for which the line is a comment. A script with nothing but comments also ends with 0. The results are equal, but the ways are not, as `strace -f -e trace=execve` shows.

</details>

**3.** Trace `bash -c 'ls | wc -l'` with `strace -f -e trace=execve`. How many processes are there, and how many calls of `execve`?

<details>
<summary>Answer</summary>

Three processes and three calls: Bash itself, and one copy for each side of the pipe, which become `ls` and `wc`. Without `-f` you see only the first. `strace -c` instead prints a table of all system calls with their number and time.

</details>

**4.** You remove all libraries from a container image to make it small, and copy only your program into it. Now it does not start: "no such file or directory". What are your two possibilities?

<details>
<summary>Answer</summary>

The image has the program but not its loader. Either copy the loader and the libraries that `ldd` lists, at the same paths, or link statically (`gcc -static`, or for Go `CGO_ENABLED=0`). Then the program is all that the image needs. If you want to look inside such an image, remember that it has no shell either.

</details>

**5.** Rename a running program, delete it, or compile it again while it runs. What happens?

<details>
<summary>Answer</summary>

The kernel has the file open, not its name, so renaming and deleting do no harm (see [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md)). Writing into the file is different: it is refused with "Text file busy", because its pages may still be needed. `gcc` therefore deletes the old file first and creates a new one. The running program goes on with the old version until it ends.

</details>
