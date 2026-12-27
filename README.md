# Linux Notes

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Fifty notes that explain how Linux works, and not only which command to type. Each one starts with a situation: a disk that is full although the files are deleted, a script that works by hand and fails in cron, a server that nobody can reach. Then it tries things out until the reason is clear.

The output you see is real. A program starts a new virtual machine for every note, types nearly 3000 commands into them, restarts them, takes their disks away, and compares every line with the text.

![Eight ways to start a job, and whether it is still running after typing exit and after a lost connection](notes/resources/plots/processes_logout.svg)

*You start a long job over SSH and close the laptop. Is it still running tomorrow? Each way was tried on a real login. From [Processes](notes/processes.md).*

## Something Is Broken

| What happened | Where to look |
| --- | --- |
| The disk is full, and I cannot find the reason | [Disk Usage](notes/disk_usage.md#when-df-and-du-disagree) |
| It works in the terminal and not in cron | [Cron](notes/cron_jobs.md#why-it-works-in-the-terminal-and-not-in-cron) |
| "Permission denied", and the permissions look right | [Permissions](notes/permissions.md#when-it-is-still-denied) |
| "Address already in use" | [Ports](notes/ports.md) |
| The server is slow | [Performance Monitoring](notes/performance_monitoring.md#the-first-minute) |
| My service does not start | [Services](notes/services.md#when-it-does-not-work) |
| The computer does not start | [System Startup](notes/system_startup.md#when-it-does-not-start) |
| The network does not work | [Networking](notes/networking.md#when-it-does-not-work) |
| I cannot log in with my SSH key | [SSH and SCP](notes/ssh_and_scp.md#when-it-does-not-work) |
| I deleted a partition | [Partitions](notes/partitions.md#the-deleted-partition) |
| Something failed last night, and I was asleep | [Log Files and Journals](notes/log_files_and_journals.md#the-night-at-the-shop) |

## Measured, Not Claimed

| | |
| --- | --- |
| ![The time to touch a page of memory jumps up as soon as a part of it is in the swap](notes/resources/plots/performance_swap.svg) | ![Two hundred small files take seconds over NFS, one large file almost nothing](notes/resources/plots/nfs_requests.svg) |
| Five percent too little memory makes every access about eighty times slower. [Performance Monitoring](notes/performance_monitoring.md#when-the-memory-is-not-enough) | The same 800 kB, as many small files and as one large file. [NFS](notes/nfs.md#what-it-costs) |
| ![Firmware, boot loader, kernel, initramfs and systemd on a time line](notes/resources/plots/system_startup_relay.svg) | ![What each combination of permissions allows in a directory](notes/resources/plots/permissions_directory.svg) |
| Who is at work in the first seconds after the power button. [System Startup](notes/system_startup.md) | All eight permissions of a directory, tried one by one. [Permissions](notes/permissions.md#what-the-letters-mean-for-a-directory) |

## The Notes

If Linux is new to you, read the first four in order. After them, take what you need. Every note ends with exercises and their answers.

**First steps**

- [Introduction to Linux](notes/introduction.md): what it is, which distribution to take, and a safe place to practise
- [Basic Commands](notes/commands.md): the first hour in a terminal, and how to look things up
- [Files and Directories](notes/files_and_dirs.md): paths, copying, deleting, and patterns that do more than you meant
- [Permissions](notes/permissions.md): who may do what, and why `chmod 777` is not the answer

**Shell and text**

- [Pipes and Redirection](notes/pipe_and_redirect.md): connecting programs, and why sometimes nothing appears
- [Finding Files](notes/finding_files.md): `find` and `locate`
- [Grep and Regular Expressions](notes/grep.md): the one line that matters in a large log
- [Sed and Awk](notes/sed_and_awk.md): changing text and adding up columns
- [Xargs](notes/xargs.md): from a list of names to commands, also with strange names
- [Tar and Gzip](notes/tar_and_gzip.md): archives, and which compressor to take
- [Shells and Bash Configuration](notes/shells_and_bash_configuration.md): which startup file is read when
- [Environment Variables](notes/environment_variable.md): copies that only go down, `PATH`, and where to set what
- [Environment Modules](notes/environment_modules.md): several versions of a program on one machine
- [Utilities](notes/utilities.md): screenshots, recordings, bootable sticks and a virus scan

**Programs at work**

- [Processes](notes/processes.md): birth, signals, jobs, and what survives a logout
- [Running Executables](notes/running_executables.md): what happens between Enter and the first line of a program
- [Performance Monitoring](notes/performance_monitoring.md): CPU, memory, load, and finding the culprit
- [Task-State Analysis](notes/task_state_analysis.md): what a slow program is waiting for
- [Cron](notes/cron_jobs.md): jobs at fixed times, and why they fail in silence
- [Inotify](notes/inotify.md): being told when a file changes

**Disks**

- [Files and Filesystems](notes/file_system.md): where things are, and what a power failure does
- [Inodes and Links](notes/inodes_and_symlinks.md): names, hard links and symbolic links
- [Disk Usage](notes/disk_usage.md): what is filling the disk
- [Partitions](notes/partitions.md): tables, growing, and getting a deleted one back
- [Mounting](notes/mounting.md): the one tree, and `/etc/fstab` without surprises
- [Logical Volumes](notes/logical_volume_management.md): one volume over many disks, and snapshots
- [Disk I/O Analysis](notes/disk_io_analysis.md): latency, queues, and who is using the disk

**Running a system**

- [Managing Users](notes/managing_users.md): accounts, groups, `sudo`, and really closing an account
- [Package Managers](notes/package_managers.md): dependencies, repositories and signatures, with apt and dnf
- [Services](notes/services.md): writing, restarting and fencing in a systemd service
- [Log Files and Journals](notes/log_files_and_journals.md): what happened last night
- [System Startup](notes/system_startup.md): from the power button to the login, and repairs on the way
- [Hardware](notes/hardware.md): from the plug to the driver to a name in `/dev`
- [Linux Kernel](notes/kernel.md): system calls, modules, and building your own

**Network**

- [Networking](notes/networking.md): the four questions behind every connection
- [Ports](notes/ports.md): who is listening, and the life of a connection
- [Firewalls](notes/firewall.md): nftables, ufw and firewalld, without locking yourself out
- [SSH and SCP](notes/ssh_and_scp.md): keys, tunnels, copying, and closing the door
- [NFS](notes/nfs.md): directories on another computer
- [LDAP](notes/ldap.md): one address book for all computers

**Security**

- [Encryption](notes/encryption.md): keys, hashes, signatures and certificates, and a disk that a thief cannot read
- [SELinux](notes/selinux.md): the second guard, and how to work with it and not against it

**From one server to many**

- [Virtual Machines](notes/virtual_machines.md): a computer that is a process
- [Containers and Docker](notes/containers_and_docker.md): first by hand from namespaces and cgroups, then with Docker
- [Infrastructure as Code](notes/infrastructure_as_code.md): servers from text files, with Ansible and OpenTofu
- [CI/CD Pipelines](notes/ci_cd.md): a small pipeline built from scratch, then GitHub Actions and GitLab

**Certifications**

- [Overview](notes/linux_certification_overview.md): who offers what, and whether you need one
- [RHCSA](notes/rhcsa.md): a practice exam on AlmaLinux
- [LFCS](notes/lfcs.md): a practice exam on Debian

And one for the desktop: [dwm](notes/dwm.md), a window manager that you configure by changing its source.

## Quizzes and Scripts

There are fifteen multiple-choice quizzes with about 800 questions, each with an explanation. Take them [on the website](https://adamdjellouli.com/tools/quiz_app/?category=linux) or read them in [`quizzes/`](quizzes/).

[Basic Automation Scripts](scripts/basic_automation_scripts.md) is a small collection for backups, accounts and health checks, with the traps explained. [`fs_benchmark.py`](scripts/fs_benchmark.py) compares filesystems on a disk of your own.

## Trying It Yourself

Do not practise on a computer that you need. A virtual machine is free, and you can throw it away; the [introduction](notes/introduction.md#a-safe-place-to-practise) shows how to get one. Before you copy a command, replace the names: your disk is probably not `/dev/vdb`.

The examples were written on Debian 13, and those for SELinux and the RHCSA on AlmaLinux 10. Ubuntu behaves like Debian nearly everywhere. Commands that differ in the Red Hat family are shown for both.

To run the examples of the notes:

```bash
python tools/lab.py prepare           # once: download Debian and AlmaLinux, build the images
python tools/run_examples.py grep     # run one note and compare
python tools/run_examples.py          # run all notes, about an hour
python tools/check_notes.py           # follow the links between the notes
```

This needs Linux with KVM, QEMU, `genisoimage` and Python 3. Everything happens in virtual machines that are deleted afterwards, and nothing in your own system is changed. What could not run there, for example a pipeline on GitHub, is shown without output. The figures are drawn by the scripts in [`notes/resources/`](notes/resources/), from the measurements in its `data` folder.

## Further Reading

- [Arch Wiki](https://wiki.archlinux.org), the best reference for nearly every program, whatever distribution you use
- [Debian Administrator's Handbook](https://debian-handbook.info), a free book
- [The Linux Command Line](https://linuxcommand.org/tlcl.php), a free book by William Shotts for beginners
- [man7.org](https://man7.org/linux/man-pages/), the manual pages, by Michael Kerrisk
- [Red Hat documentation](https://docs.redhat.com), for RHEL, AlmaLinux and Rocky
- [Systems Performance](https://www.brendangregg.com/linuxperf.html), the tools and methods of Brendan Gregg

## Contributing

Corrections are welcome, as an [issue](https://github.com/djeada/Linux-Notes/issues) or a pull request. [`notes_template.md`](notes_template.md) shows how a note is built. If you change a command, `python tools/run_examples.py --write <note>` fills in its new output.

## License

[MIT](LICENSE)
