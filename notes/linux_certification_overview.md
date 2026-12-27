## Linux Certification Overview

Ben has looked after three servers for a year, learned everything on the way, and now applies for a job. The advertisement says "RHCSA, LFCS or LPIC-1 desirable". He has never heard of any of them. What do these letters stand for, does he need them, and if so, which?

The letters are names of exams, and the exams are of two different kinds. In one kind you are asked questions. In the other you get a computer and have to put it in order. This difference matters more than the name of the company behind it, so we start there. All dates, numbers and rules in this note were read on the pages of the providers on 27 December 2026. They change, so follow the links before you pay for anything.

### Asked or put to work

This is how the same piece of knowledge is tested in the two kinds. A question:

> Which file lists the filesystems that are mounted when the system starts? (a) `/etc/mtab` (b) `/etc/fstab` (c) `/proc/mounts` (d) `/etc/filesystems`

And a task:

> There is an empty disk `/dev/vdb`. Create a partition of 500 MB on it with an ext4 filesystem that is available under `/data`, also after a restart.

For the question it is enough to recognise a name. For the task you need five commands in the right order, and if you mistype the line in `/etc/fstab`, the computer does not start any more, and you will have to repair that as well. Nobody asks which commands you used. Only the result is looked at.

So the preparation is different too. Questions can be learned from a book on a train. Tasks have to be done with your own hands, again and again, until you no longer have to think about the order. And a certificate of the second kind tells an employer something that a certificate of the first kind does not.

### Who offers what

![The exams by provider and level. Red Hat and the Linux Foundation have practical exams, LPI, CompTIA and SUSE ask questions](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/certification_paths.svg)

| | Kind | Length | To pass | Valid for |
| --- | --- | --- | --- | --- |
| [RHCSA](https://www.redhat.com/en/services/training/ex200-red-hat-certified-system-administrator-rhcsa-exam) (Red Hat, exam EX200) | tasks on RHEL 10 | not on the public page | not on the public page | 3 years |
| [LFCS](https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/) (Linux Foundation) | 17 to 20 tasks | 2 hours | 67 % | 2 years |
| [LPIC-1](https://www.lpi.org/our-certifications/lpic-1-overview/) (LPI, exams 101 and 102, version 5.0) | twice 60 questions | twice 90 minutes | | 5 years |
| [Linux+](https://www.comptia.org/en-us/certifications/linux/) (CompTIA, exam XK0-006) | at most 90 questions, some of them small simulated tasks | 90 minutes | 720 on a scale from 100 to 900 | 3 years |
| [SCA](https://www.suse.com/training/exam/sca_sles16/) (SUSE, for SLES 16) | 70 questions | 90 minutes | 70 % | |

None of the five requires another certificate or a course. An empty field means that the page does not say it. Books and forums name 210 of 300 points and about three hours for the RHCSA; you will see the real numbers when you book. We give prices only where the provider shows one to everybody: the LFCS costs 445 US dollars and the SCA 149. The others depend on the country, and vouchers and discounts are common.

"Valid for" does not mean that you forget everything on the last day. But the certificate is then listed as expired, and with Red Hat you have to start again from the bottom. Before that day you can extend it. With Red Hat, any exam of the same or a higher level renews everything below it. The Linux Foundation wants you to pass the same exam again. CompTIA accepts [points](https://www.comptia.org/en-us/resources/ce/learn/comptia-continuing-education-program-faq/) for courses and other exams, 50 of them within the three years.

Above the first level it goes on. Red Hat reorganised its program on 11 May 2026. There are now [five fields](https://www.redhat.com/en/blog/validate-targeted-expertise-major-updates-red-hat-certification), among them Enterprise Linux, Ansible and OpenShift. Whoever is an RHCSA and also passes the *advanced* exam of a field is an RHCE (Red Hat Certified Engineer) in this field. For Enterprise Linux this is EX342, about finding and repairing faults, and for Ansible EX294. With three more special exams you become an RHCA, an architect. Older texts describe the RHCE simply as "the Ansible exam".

LPI has [LPIC-2 and LPIC-3](https://www.lpi.org/our-certifications/summary-of-lpi-certifications/), and each requires the one before. Its smallest exam is Linux Essentials, with 40 questions, and this one never expires. The Linux Foundation had an advanced exam called LFCE. It was [withdrawn on 1 May 2022](https://training.linuxfoundation.org/lfcecert-inactive/), but many lists still contain it. Its other practical exams today are about Kubernetes, first of all the CKA.

### What they ask

A large part is the same everywhere: files and permissions, users, processes, services, packages, partitions and LVM, mounting, networks, logs, planned jobs. The differences are at the edges, and there they are clear:

| Topic | RHCSA | LFCS | LPIC-1 | Linux+ |
| --- | --- | --- | --- | --- |
| SELinux | yes | yes | no | yes |
| Shell scripts | yes | no | yes | yes, and some Python |
| Containers | no, since RHEL 10 | yes | only the idea | yes |
| Virtual machines | no | yes | only as a guest | yes |
| Git | no | yes | no | yes |
| Ansible | no | no | no | yes |
| Certificates (TLS) | no | yes | no | yes |
| LDAP | no | yes | no | yes |
| Load balancer, reverse proxy | no | yes | no | no |
| Flatpak | yes | no | no | no |
| Printers, mail, graphical desktops | no | no | yes | no |

"No" means that the topic is not named in the published objectives. It can still help you.

The Linux Foundation and CompTIA publish how much each part counts:

![Weights of the domains: LFCS 25, 25, 20, 20 and 10 percent, Linux+ 23, 22, 20, 18 and 17 percent](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/certification_weights.svg)

The names hide something. In the LFCS, "Essential Commands" contains Git, certificates and finding faults in services, and not `cp` and `ls`. Read the list of objectives itself and not only the headings. It is the most useful document of the whole preparation, and it is free.

### Red Hat or not?

The RHCSA is about one family of distributions. The LFCS says that it is about none in particular, and you do not choose one when you register. How much of what you learn on one side is worth something on the other? We compared the commands of our two practice machines, Debian 13 and AlmaLinux 10, both a small server installation:

![Of all the commands on the two machines, most exist on both](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/certification_commands.svg)

560 names exist on both, and among them is nearly everything that a normal day needs, from `ls`, `tar` and `mount` to `ip`, `useradd` and `systemctl`. The two outer pieces look large, but most of what is in them says only what happened to be installed. More than a hundred of the commands of AlmaLinux are for the security chip on the mainboard, and `nano` or `rsync` can be added to either machine in a moment.

What really separates the families is a short list. The packages are handled by `apt` and `dpkg` on one side and by `dnf` and `rpm` on the other. The start of the system is changed with `update-grub` and `update-initramfs`, or with `grub2-mkconfig`, `grubby` and `dracut`. And the additional access control is AppArmor or SELinux, with different tools and different thinking. Learn these three things twice, and the rest once. The [LFCS](https://github.com/djeada/Linux-Notes/blob/main/notes/lfcs.md) note has a table with the names from both sides.

### Do you need one?

A certificate cannot replace experience, and people who hire know it. It helps most in three situations. You have the knowledge and nothing to prove it with, like Ben. You want to get into a company that lists it, or that needs a certain number of certified people, as partners of Red Hat do. Or you know that you learn only with a date in front of you. The list of objectives then has another advantage: it leads you through subjects that you would have avoided. Many people have run servers for years with SELinux switched off, until an exam made them understand it.

If you have worked with Linux for years and can show what you have done, you can save the money.

And which one? If the job advertisements where you live name one, take that. Otherwise:

- For work with servers in companies, the RHCSA. It is practical, it is known everywhere, and it leads on to others.
- If you work with Debian or Ubuntu, or with many different systems, the LFCS. It is just as practical, and covers more of what surrounds a server today, from containers to load balancers.
- If you are at the beginning and want a goal for the first half year, LPIC-1, or Linux+ in countries where CompTIA is common, above all in the USA. Their questions cover a wide field and need no practice machine, but use one anyway.

There is no need to collect them all. The first practical exam says the most about you, the second one much less.

### Finding things without the internet

In the two practical exams you have no search engine and no notes. But you have the documentation that is installed on the machine, and Red Hat and the Linux Foundation both allow it. So practise with it from the first day. It is also the skill that remains when the certificate has expired.

Suppose you have to open a port for the web server in SELinux and remember only the word:

```console
$ man -k semanage
semanage (8)         - SELinux Policy Management tool
semanage-boolean (8) - SELinux Policy Management boolean tool
...
semanage-fcontext (8) - SELinux Policy Management file context tool
...
semanage-port (8)    - SELinux Policy Management port mapping tool
...
$ man semanage-port | grep -A4 '^EXAMPLE'
EXAMPLE
       List all port definitions
       # semanage port -l
       Allow Apache to listen on tcp port 81 (i.e. assign tcp port 81 label http_port_t, which apache is allowed to listen on)
       # semanage port -a -t http_port_t -p tcp 81
```

`man -k` searches the names and short descriptions of all pages. (If it finds nothing at all, the index is missing, and `sudo mandb` builds it.) Then go straight to the examples at the end of the page. Some pages consist of nothing else:

```console
$ man -k example | grep nmcli
nmcli-examples (7)   - usage examples of nmcli
$ man nmcli-examples | grep 'nmcli con add type'
           $ nmcli con add type bond ifname mybond0 mode active-backup
           $ nmcli con add type ethernet ifname eth1 controller mybond0
           $ nmcli con add type ethernet ifname eth2 controller mybond0
           $ nmcli con add type team con-name Team1 ifname Team1 config team1-controller-json.conf
           $ nmcli con add type ethernet con-name Team1-port1 ifname em1 controller Team1
           $ nmcli con add type ethernet con-name Team1-port2 ifname em2 controller Team1
           $ nmcli con add type bridge con-name TowerBridge ifname TowerBridge
           $ nmcli con add type ethernet con-name br-port-1 ifname ens3 controller TowerBridge
           $ nmcli con add type ethernet con-name br-port-2 ifname ens4 controller TowerBridge
           $ nmcli con add type ethernet con-name EthernetPF ifname em1
```

And if you know the program, but not where its documentation is, ask the package:

```console
$ rpm -qd chrony | grep -v license
/usr/share/doc/chrony/FAQ
/usr/share/doc/chrony/NEWS
/usr/share/doc/chrony/README
/usr/share/doc/chrony/chrony.keys.example
/usr/share/man/man1/chronyc.1.gz
/usr/share/man/man5/chrony.conf.5.gz
/usr/share/man/man8/chronyd.8.gz
$ rpm -qc chrony
/etc/chrony.conf
/etc/chrony.keys
/etc/logrotate.d/chrony
/etc/sysconfig/chronyd
```

`-d` lists the documentation and `-c` the configuration files, which often explain themselves in comments. On Debian, `dpkg -L chrony` lists all files, and much is in `/usr/share/doc`. More about `man` is in [Basic Commands](https://github.com/djeada/Linux-Notes/blob/main/notes/commands.md).

### How to prepare

Get two virtual machines, not one. Shared directories, SSH keys and firewalls need somebody on the other side. For the RHCSA install AlmaLinux 10 or Rocky Linux 10. They are free and made to behave like RHEL. RHEL itself is also free for [up to 16 machines](https://developers.redhat.com/articles/faqs-no-cost-red-hat-enterprise-linux) for personal use, if you register as a developer. For the LFCS take one machine from each family. Add two empty disks to one of them, and take a snapshot before every session ([Virtual Machines](https://github.com/djeada/Linux-Notes/blob/main/notes/virtual_machines.md)).

Then go through the objectives from top to bottom. For every line ask: can I do this now, without looking? If not, read the note, close it, and do it in the machine. Come back to it after a week. Doing it three times on three days is worth more than ten times on one.

When most lines are done, work against the clock. The LFCS leaves about six minutes for a task. A task that you can solve in twenty is not solved there. Skip what does not move and come back at the end.

The mistakes that cost most points have little to do with knowledge:

- The task was read too quickly. The name of the volume was `data1` and not `data`, and whoever checks it is a program.
- It worked, but only until the restart. This is so common that the note on the [RHCSA](https://github.com/djeada/Linux-Notes/blob/main/notes/rhcsa.md) begins with it.
- Forty minutes went into one task.

Two of our notes are practice courses with tasks and solutions: [RHCSA](https://github.com/djeada/Linux-Notes/blob/main/notes/rhcsa.md) and [LFCS](https://github.com/djeada/Linux-Notes/blob/main/notes/lfcs.md). They also say which note belongs to which objective. For LPIC-1 and Linux+ you can use the same table and add what is only there.

There are web sites that sell "real exam questions". Using them breaks the agreement that you sign, and the certificate can be taken away. The larger damage is the first week in the new job.

### Exercises

**1.** Ben works with Ubuntu servers and containers, and the advertisement names RHCSA, LFCS and LPIC-1. Which one would you advise, and what would change your mind?

<details>
<summary>Answer</summary>

The LFCS fits what he does already: it is practical, contains containers, and does not depend on Red Hat. If the company itself runs RHEL (ask, or look at their other advertisements), the RHCSA is the better choice, and most of what he knows is of use there too. LPIC-1 would be right if he had less practice, or if he wants a certificate that lasts for five years.

</details>

**2.** Take the task from the beginning of this note, the partition of 500 MB under `/data`, and do it in a virtual machine without the internet. Measure the time. Which manual pages have helped you?

<details>
<summary>Answer</summary>

One way: `fdisk /dev/vdb` (g, n, +500M, w), `mkfs.ext4 /dev/vdb1`, `mkdir /data`, a line in `/etc/fstab` with the UUID that `blkid` shows, `mount -a`, and a restart. `man fstab` explains the six fields. With some practice it takes three minutes. If it took you fifteen, you know what you gain by doing it again tomorrow. See [Partitions](https://github.com/djeada/Linux-Notes/blob/main/notes/partitions.md) and [Mounting](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md).

</details>

**3.** A friend passed the RHCSA in January 2024. In December 2026 she passes EX294. What does she have, and until when?

<details>
<summary>Answer</summary>

The RHCSA was valid until January 2027, so it is still current in December 2026. Together with EX294 she is an RHCE in the field of Ansible. The higher exam renews the lower one, so both now last until December 2029. If she had waited until February, the RHCSA would have expired, and she would have to pass it again.

</details>

**4.** Without the internet: which option of `useradd` sets the day on which an account expires, and in which format is the date given? Find it with `man` and note the way you went.

<details>
<summary>Answer</summary>

`man useradd`, then `/expire` and Enter to search, and `n` for the next match: `-e, --expiredate EXPIRE_DATE`, in the format YYYY-MM-DD. If you had forgotten the command too, `man -k 'user account'` or `apropos -a user create` leads to it. The answer takes 20 seconds, and that is fast enough for any exam.

</details>
