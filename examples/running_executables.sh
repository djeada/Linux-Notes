# packages: busybox-static cpio file musl-tools qemu-system-x86
# memory: 2048
# varies: time
# varies: /process \d+/
# varies: /^ *\d+(:| +(clone|execve))/
# varies: /\(0x[0-9a-f]+\)/
mkdir -p work && cd work
# a program from Alpine Linux: linked with musl, whose loader is not on this system
printf '#include <stdio.h>\nint main(void) { puts("hello from Alpine"); return 0; }\n' > a.c
musl-gcc -o hello a.c
rm a.c
sudo mv /lib/ld-musl-x86_64.so.1 /root/
