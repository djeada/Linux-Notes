## Virtual Machines

All examples in these notes ran on a computer called `lab`. It has two processors, a disk of 20 GB and a network card. You can walk through the whole house and will not find it:

```console
$ lscpu | grep -E '^CPU\(s\)|^Hypervisor|^Virtualization'
CPU(s):                                  2
Hypervisor vendor:                       KVM
Virtualization type:                     full
$ cat /sys/class/dmi/id/sys_vendor
QEMU
$ systemd-detect-virt
kvm
```

It is a *virtual machine*, a computer whose hardware is played by a program. The program is called QEMU. It runs on an ordinary computer, the *host*, and the machine that it plays is the *guest*. The guest does not have to know about it. It starts its own kernel, has its own users and its own root, and when it crashes, nobody else notices.

That is what it is good for. Ada can try the upgrade of her server on a copy and throw the copy away. She can run Windows, or a Linux from ten years ago for the one program that needs it. And a company can put twenty small servers, each of which used to be bored, on one large computer. All of this follows from one idea: a computer that is only a program and a file can be copied, stopped, moved and deleted like any other program and file.

### A computer as a process

We start one by hand. As a guest we take a very small Linux: the kernel of our machine, and a file `guest.img` with BusyBox and a tiny web server in it. How such a file is made is shown in [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md). The disk is a file, too:

```console
$ ls -s --block-size=M
total 14M
 1M count.sh
 2M disk.qcow2
 2M guest.img
12M kernel
$ start() {
>     qemu-system-x86_64 -accel tcg -m 128 -nographic -no-reboot \
>         -kernel kernel -initrd guest.img -append "console=ttyS0 quiet" \
>         -drive file=disk.qcow2,if=virtio,discard=unmap \
>         -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:8000-:80 "$@"
> }
$ start < /dev/null > console.log 2>&1 &
$ curl -s --retry 30 --retry-delay 1 --retry-all-errors localhost:8000
Fresh bread. This is start number 1.
```

A computer has started, got an address, and served a page. What does the host see of it?

```console
$ ps -C qemu-system-x86_64 -o pid,user,nlwp,rss,comm
    PID USER     NLWP   RSS COMMAND
    857 ada         3 255796 qemu-system-x86
$ ls -l /proc/$(pgrep qemu-system)/fd | grep -o '[^/]*qcow2'
disk.qcow2
```

One process. It belongs to Ada, and no administrator was needed. The memory of the guest is a piece of the memory of this process (QEMU needs some more for itself), its processor is one of the threads (`nlwp` is their number), and its disk is an open file. You can look at it with `top`, slow it down with `nice`, and `kill` is like pulling out the plug:

```console
$ kill $(pgrep qemu-system)
```

### Who does the calculating?

The guest has a program full of instructions for a processor. There are two ways to carry them out.

The first is *emulation*. QEMU reads the instructions of the guest, translates them piece by piece into instructions that do the same to the pretended computer, and runs those. This works everywhere and for every processor. You can start a system for a Raspberry Pi on your PC. The price is speed. That is what `-accel tcg` means above, and it is the only way inside our test machine, which is a guest already. In one of our runs a small loop that counts to a million took 0.8 seconds on the host and 10 seconds in the guest.

The second way is *hardware virtualization*. If the guest and the host have the same kind of processor, why translate? The processor can simply run the code of the guest. The trouble is the few instructions that concern the whole computer, such as switching off the interrupts or changing the tables of the memory. Processors since about 2006 have a special mode for this, called VT-x by Intel and AMD-V by AMD. In this mode the guest calculates at full speed, and when it tries to do something that concerns the real computer, the processor stops it and wakes up the host. This is called an *exit*. The host does or pretends what was asked, and lets the guest go on.

In Linux this is the task of the kernel modules `kvm` and `kvm_intel` or `kvm_amd` (Kernel-based Virtual Machine). They offer it to programs as the file `/dev/kvm`. The work is divided. KVM lets the code of the guest run on the processor, and QEMU plays the devices, the disk, the network card and the firmware. To find out whether your computer can do it:

```console
$ grep -cwE 'vmx|svm' /proc/cpuinfo
0
$ ls /dev/kvm
ls: cannot access '/dev/kvm': No such file or directory
$ qemu-system-x86_64 -accel help
Accelerators supported in QEMU binary:
tcg
kvm
```

`vmx` stands for Intel, `svm` for AMD. In our guest there is neither, because we switched off virtualization inside of virtualization. On a real computer a zero usually means that it is switched off in the firmware settings. With it, write `-accel kvm` or `-enable-kvm`. If you leave out the option, QEMU emulates without a word, and a guest that is strangely slow is often a guest without KVM.

### What an exit costs

Our own machine runs on KVM, so we can measure from the inside what the processor does at once and what makes it leave the guest:

![An addition takes 0.4 nanoseconds and a system call 125, an exit to KVM about 1400, and an exit to QEMU about 5500](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/vm_exits.svg)

Additions and system calls stay inside. The instruction `cpuid` asks the processor what it is. KVM has to answer it, because the guest may be shown another processor than the real one, and that takes as long as some thousand additions. The serial port exists only in QEMU. So the kernel of the host has to go back to an ordinary program, wait for its answer and return, and that takes four times as long.

Now think of a network card. A real one is operated through many small registers, and a driver may write to several of them for one packet. If QEMU plays such a card, each of these writes is an exit. So people gave up playing real cards. The *virtio* devices do not exist as hardware. Their driver knows that it is in a virtual machine, puts a whole list of requests into memory that guest and host share, and knocks once. This is called *paravirtualization*: the guest helps. (The word is older. Before processors could do it, Xen ran guests whose whole kernel had been changed in this way.) Linux has the drivers for virtio. Windows needs them from an additional disk, and without them its installer finds no disk at all.

So the rule for a new machine is: KVM for the processor, virtio for disk and network. You can see what a guest got:

```console
$ ls -d /sys/bus/virtio/drivers/*/virtio* | cut -d/ -f6-
virtio_blk/virtio0
virtio_net/virtio1
virtio_rng/virtio2
```

### Who is at the bottom

The program or kernel that lets the guests run is called a *hypervisor*. Books distinguish two types:

![Four stacks: a hypervisor on the hardware, KVM, a hypervisor as a program, and containers, which share one kernel](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/vm_stacks.svg)

*Type 1* sits directly on the hardware: VMware ESXi, Xen, Microsoft Hyper-V. *Type 2* is a program on a normal system: VirtualBox, VMware Workstation. The books then conclude that type 1 is faster. That was true when type 2 had to translate. Today both let the processor do the work, and what matters more is whether the devices are virtio or played. KVM does not fit into the scheme. It turns a complete Linux into the hypervisor, which is why your guests are processes with a PID. Google's cloud runs on it, and Amazon's newer servers on a relative of it.

The last picture is not a virtual machine. A [container](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md) has no kernel of its own and is a normal process that sees less. It starts faster and needs less memory, but it cannot run another kernel or another system, and the wall is thinner.

### A disk that grows

`disk.qcow2` claims to have 1 GB. Look at both sizes:

```console
$ qemu-img info disk.qcow2 | grep size
virtual size: 1 GiB (1073741824 bytes)
disk size: 1.63 MiB
cluster_size: 65536
    disk size: 1.63 MiB
$ qemu-img create -q -f qcow2 huge.qcow2 2T
$ du -h huge.qcow2
224K    huge.qcow2
```

The format *qcow2* stores only the blocks that were ever written. So the file grows, and it usually does not shrink by itself. When the guest deletes a file, it changes only its own list of free blocks, and the host does not learn of it. `fstrim` in the guest tells the disk which blocks are free, and with `discard=unmap` QEMU gives them back. Debian and Fedora do this once a week by a timer. The other side of growing is that you can promise more than you have. Ten guests with "100 GB" fit on a disk of 500 GB until they start to use it. Then the writes of all of them fail at once. Watch the disk of the host.

The same format can put a thin layer on top of another file. All changes go into the new file, and the old one is only read:

```console
$ qemu-img create -q -f qcow2 -b disk.qcow2 -F qcow2 test.qcow2
$ du -h --apparent-size disk.qcow2 test.qcow2
1.7M    disk.qcow2
193K    test.qcow2
```

That is how Ada makes ten test machines from one installed system in a second, and it is how our test machines are made. The lower file must never be written again, or the layers above it become rubbish.

### Machines with a name

Nobody wants to type such commands every day. *libvirt* is a service that remembers the machines, starts them after a reboot, and gives them networks. Its command is `virsh`, `virt-install` creates machines, and `virt-manager` is a window for the same things. (Debian: `libvirt-daemon-system`, `virtinst`, `virt-manager`. RHEL: `libvirt`, `virt-install`, and the web console Cockpit instead of the window.)

```console
$ sudo virsh net-start default
Network default started
$ sudo cp kernel guest.img disk.qcow2 /var/lib/libvirt/images/
$ cd /var/lib/libvirt/images
$ sudo virt-install --name bakery --memory 128 --vcpus 1 --osinfo linux2022 \
>     --virt-type qemu --graphics none --noautoconsole --import \
>     --disk $PWD/disk.qcow2,bus=virtio --network network=default,model=virtio \
>     --boot kernel=$PWD/kernel,initrd=$PWD/guest.img,kernel_args="console=ttyS0 quiet"
WARNING  Requested memory 128 MiB is less than the recommended 2048 MiB for OS linux2022

Starting install...

Creating domain...                                          |         00:00
Domain creation completed.
$ sudo virsh list
 Id   Name     State
------------------------
 1    bakery   running
```

`--virt-type qemu` is needed only here, where there is no KVM. A real system comes from an installation disk (`--cdrom debian.iso`), or, quicker, from an image that the distribution has prepared for the cloud. We did not run this one, because such a system needs many minutes without KVM:

```bash
sudo virt-install --name web --memory 2048 --vcpus 2 --osinfo debian13 \
    --disk size=20,backing_store=/var/lib/libvirt/images/debian-13-genericcloud-amd64.qcow2 \
    --cloud-init ssh-key="$HOME/.ssh/id_ed25519.pub" \
    --network network=default --graphics none
```

The machine has an address of its own. libvirt gave it out, so libvirt knows it:

```console
$ sleep 12
$ sudo virsh domifaddr bakery
 Name       MAC address          Protocol     Address
-------------------------------------------------------------------------------
 vnet0      52:54:00:54:70:2c    ipv4         192.168.122.108/24
$ curl -s $(sudo virsh domifaddr bakery | grep -oE '[0-9.]+/' | tr -d /)
Fresh bread. This is start number 2.
```

Stopping it is a question of manners:

```console
$ sudo virsh shutdown bakery
Domain 'bakery' is being shutdown
$ sleep 5
$ sudo virsh list
 Id   Name   State
--------------------
$ sudo virsh list --all
 Id   Name     State
-------------------------
 -    bakery   shut off
```

`shutdown` presses the power button. The guest hears it and switches itself off, if it wants to. If it hangs or has no program that listens to the button, nothing happens. `virsh destroy` pulls the plug. The name frightens people, but it deletes nothing, and the machine can be started again. Two more words are easy to confuse. `virsh undefine` makes libvirt forget the machine and leaves the disk where it is, unless you add `--remove-all-storage`.

| Command | What it does |
| --- | --- |
| `virsh start NAME`, `autostart NAME` | start now, start with the host |
| `virsh console NAME` | the serial console, leave it with `Ctrl+]` |
| `virsh suspend`, `resume` | hold the processors; the memory stays occupied |
| `virsh save`, `restore FILE` | write the memory to a file and stop; go on later |
| `virsh edit NAME` | change the description of the machine, an XML file |
| `virsh domifaddr NAME` | the address, from the leases or from the guest agent |

### Four kinds of network

A guest is connected by a virtual cable to a virtual switch in the host. What this switch is connected to decides who can talk to whom:

![Four hosts with two machines each: NAT leads out under the address of the host, a bridge joins the LAN, host only and internal lead nowhere](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/vm_networks.svg)

| | the host | other guests | out to the Internet | in from the LAN |
| --- | --- | --- | --- | --- |
| NAT | yes | yes, in VirtualBox no | yes | only with port forwarding |
| bridged | yes | yes | yes | yes |
| host only | yes | yes | no | no |
| internal | no | yes | no | no |

*NAT* is the default everywhere. The host is a router for its guests and puts its own address on everything that leaves (how this works is described in [Firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md)). The guest can fetch updates, and nobody outside can start a connection to it. VirtualBox gives every guest a private router of its own, so that with plain NAT all of them have the address 10.0.2.15 and cannot see each other. There is a separate mode "NAT network" for that. If one port must be reachable, forward it, as we did above with `hostfwd`.

In *bridged* mode the switch is connected to the real network card, and the guest is one more computer on the LAN. It gets its address from the same router as the host. That is right for a server, and everybody on the LAN can knock at its door, so it needs updates and a firewall like a real one. You build the bridge, move the address of the host onto it, and give the guest the option `--network bridge=br0` (we did not test this to the end):

```bash
sudo ip link add br0 type bridge
sudo ip link set enp0s4 master br0
sudo ip addr flush dev enp0s4
sudo ip addr add 192.168.50.10/24 dev br0
sudo ip link set br0 up
```

(Settings made with `ip` last until the next start. For good, make the bridge with `nmcli` or in the files of your distribution, see [Networking](https://github.com/djeada/Linux-Notes/blob/main/notes/networking.md). The old command `brctl` does the same as `ip link` here.) A bridge usually fails on Wi-Fi, because the access point accepts only one hardware address per device. Use NAT there.

*Host only* and *internal* networks have no way out. They are for experiments that should not reach anybody, such as a second DHCP server or a program you do not trust.

### Going back in time

A *snapshot* remembers the state of a machine, the disk and, if it is running, the memory as well.

```console
$ sudo virsh start bakery
Domain 'bakery' started
$ sleep 5
$ sudo virsh snapshot-create-as bakery before --description "before the upgrade"
Domain snapshot before created
$ sudo virsh snapshot-revert bakery before
Domain snapshot before reverted
```

This is the best thing about virtual machines when you try something. Two warnings. A snapshot is not a backup. It lives in the same file or beside it, and is lost together with the disk. And going back means that everything afterwards is gone, also the orders that customers have sent in the meantime. The rest of the world does not go back with you. After a revert the clock of the guest is wrong until it has been set, and passwords or certificates that were changed since then are the old ones again.

A *clone* is a copy with a new name: `virt-clone --original bakery --name bakery2 --auto-clone`. It gets a new disk file and a new hardware address for the network. But inside it is the same system, with the same host name, the same keys for ssh, and the same `/etc/machine-id`, from which some networks derive the address. `virt-sysprep` cleans such things out of an image before you copy it.

Between two hosts a machine can even move while it runs (`virsh migrate --live`). The memory is copied while the guest goes on, then the pages that have changed in the meantime are copied again, and for the last few it has to stop for a moment. Both hosts must reach the same disk, and their processors must offer the same features. Otherwise a program that has looked at the processor at its start would meet an instruction that is suddenly missing. Clusters therefore show all guests an older, common processor instead of `host-passthrough`.

### Sharing one computer

The processors of a guest are threads, so you may give out more of them than there are, and it works as long as not everybody calculates at once. When they do, a guest waits although it has something to do. It can see this. The time is called *steal*, `st` in `top` and `vmstat`:

```console
$ vmstat 1 2 | awk '{print $13, $14, $15, $16, $17}'
us sy id wa st
8 1 67 1 24
44 1 44 0 11
```

If `st` stays at several percent, the fault is with the host, and nothing that you change in the guest will help. (What the other columns mean is described in [Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md).) More processors do not make a guest faster by themselves. Start with one or two and add more when it uses them.

Memory is less patient. QEMU takes it from the host only when the guest first uses a page, but the guest uses everything sooner or later, for its file cache. Plan so that the sum fits, and leave a gigabyte or two for the host. If the host has to swap, all guests become slow at the same time. With the *balloon* the host can ask for memory back. It is a driver in the guest that takes memory and does not use it, so that the host may:

```console
$ sudo virsh setmem bakery 96M --live
$ sudo virsh setmem bakery 1G --config
error: invalid argument: cannot set memory higher than max memory
$ sudo virsh setmaxmem bakery 1G --config
$ sudo virsh setmem bakery 1G --config
```

`--live` changes the running machine and `--config` the description for the next start. Nothing can go above the maximum, which was fixed when the machine started, so for more memory you raise the maximum first.

### VirtualBox and VMware

On a desktop with Windows or macOS, VirtualBox is a common choice, and with it the command `VBoxManage`. It does in a few lines what the window does. We checked these against the manual of version 7 but did not run them. (Debian does not have VirtualBox in its stable release.)

```bash
VBoxManage createvm --name=bakery --ostype=Debian_64 --register
VBoxManage modifyvm bakery --memory=2048 --cpus=2 --nic1=nat --nat-pf1=web,tcp,127.0.0.1,8080,,80
VBoxManage createmedium disk --filename=bakery.vdi --size=20000
VBoxManage storagectl bakery --name=SATA --add=sata
VBoxManage storageattach bakery --storagectl=SATA --port=0 --device=0 --type=hdd --medium=bakery.vdi
VBoxManage storageattach bakery --storagectl=SATA --port=1 --device=0 --type=dvddrive --medium=debian.iso
VBoxManage startvm bakery --type=headless
VBoxManage snapshot bakery take before
VBoxManage guestproperty get bakery /VirtualBox/GuestInfo/Net/0/V4/IP
VBoxManage controlvm bakery acpipowerbutton
```

The size is in megabytes. `--nic1=bridged --bridge-adapter1=eth0` changes to a bridge. `guestproperty` can tell the address only if the *Guest Additions* are installed in the guest. These are drivers and small services for the screen, the clipboard, shared folders and the clock. Other systems have the same under other names: `qemu-guest-agent` for KVM, `open-vm-tools` for VMware.

VMware Workstation Pro costs nothing since November 2024, also for companies. Its settings are in a text file `bakery.vmx` with lines such as `memsize = "4096"` and `numvcpus = "2"`, which you may change while the machine is off. For the command line there is `vmrun` (not run by us either):

```bash
vmrun start bakery.vmx nogui
vmrun getGuestIPAddress bakery.vmx -wait
vmrun snapshot bakery.vmx before
vmrun stop bakery.vmx soft
```

If the tool does not know the address, ask the guest itself, with `ip addr` on its console.

### Where the wall ends

A virtual machine is a strong wall. Whoever breaks into the guest is root of a computer that does not exist, and has to find a mistake in KVM or QEMU as well to get to the host. Such mistakes are rare, but they are found, so the host needs its updates more than anybody. The wall protects only in one direction. Whoever is root on the host can read the memory and the disk of every guest. And a hole that you make yourself is open: a shared folder, a common clipboard, a bridge into the office.

A guest also cannot do everything. Its clock runs unevenly when the host is busy, and needs NTP like a real one. A graphics card is available only if you hand over a whole one. And a virtual machine inside a virtual machine works only if the host allows it (*nested virtualization*), which many clouds do not. If you only want to keep the libraries of two programs apart, or start a program with a memory limit, all this is too much. Take a [container](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

### Exercises

**1.** You are logged in to a server and want to know whether it is real. Find three signs. Which of them could lie?

<details>
<summary>Answer</summary>

`systemd-detect-virt` prints the name of the hypervisor, or `none`. `lscpu` has a line "Hypervisor vendor", and `/proc/cpuinfo` the flag `hypervisor`. `/sys/class/dmi/id/sys_vendor` says QEMU, VMware or Amazon EC2 instead of Dell. And the devices tell a story: a disk called `vda`, a network card with the driver `virtio_net`. All of these are shown to the guest by the hypervisor, and it may show something else. Even the time that a `cpuid` takes, which is hard to hide, is only a strong hint.

</details>

**2.** A colleague installs Debian with QEMU. After an hour the installer is still copying files, and one processor of the host is at 100 %. What do you ask first?

<details>
<summary>Answer</summary>

Whether KVM is used at all. Without an option for it QEMU emulates. Look at the command of the process (`ps -C qemu-system-x86_64 -o args`) for `-accel kvm` or `-enable-kvm`, then at `/dev/kvm`. If the file is missing, virtualization is switched off in the firmware, or the host is a virtual machine itself. If it is there, the colleague may lack the right to open it: `sudo usermod -aG kvm NAME`, and a new login.

</details>

**3.** A guest has a virtual disk of 100 GB. In the guest `df` shows 20 GB in use, but the qcow2 file is 90 GB large. Why, and how do you get the space back?

<details>
<summary>Answer</summary>

The guest once wrote about 90 GB and deleted most of it. The host was never told. Run `sudo fstrim -av` in the guest, with the disk attached with `discard=unmap` (in libvirt `<driver ... discard='unmap'/>`). If that is not possible, fill the free space with zeros in the guest, delete that file, shut the guest down, and make a copy with `qemu-img convert -O qcow2 old.qcow2 new.qcow2`, which leaves out the blocks of zeros. If the file has snapshots, they hold their blocks too.

</details>

**4.** A web server runs in a guest with NAT. From the host `curl` works, from the laptop beside it does not. Name two solutions and one reason against each.

<details>
<summary>Answer</summary>

Forward a port of the host to port 80 of the guest. Then the server sees all visitors with the address of the host in some setups, and every further port needs a rule. Or connect the guest to a bridge, so that it has an address in the LAN. Then it is open to everybody there with all its ports, and it does not work over most Wi-Fi networks.

</details>

**5.** A service must be updated, and its host has 64 GB of memory and runs six guests with 8 GB each. Somebody wants to take a snapshot of all guests before every update and keep them "to be safe". What happens over the months?

<details>
<summary>Answer</summary>

From a snapshot on, the old blocks have to be kept, and every change needs new space. With six active guests the disk fills up, and when it is full, all six stop writing. Long chains of layers also make reading slower. Snapshots are for hours or days: take one, update, look, and delete it. For everything longer there is a backup on another computer, and you know that it works only after you have restored it once.

</details>
