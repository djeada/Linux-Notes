## Package Managers

A colleague uses a handy program called `jq`. You copy the file from his computer to yours and start it:

```text
jq: error while loading shared libraries: libjq.so.1: cannot open shared object file: No such file or directory
```

So you copy this library too. Now `libonig.so.5` is missing. When everything is there, it works, and you forget about it. In spring a security hole is found in one of the three files. Nobody tells you, and you no longer know that they are there.

A *package* is the answer to this. It is an archive with the files of a program, plus a page of information: name, version, and above all what else it needs. A *package manager* reads this page, fetches the missing parts from a source that you trust, remembers every file it has put on your disk, and can therefore update or remove it all again. We will build a small package of our own and follow it through the system.

### What is in a package

Our program greets the user in the morning, with the help of the program `cowsay`. A directory with the files as they should lie on the disk, and a file `DEBIAN/control`, are enough:

```console
$ mkdir -p greet/DEBIAN greet/usr/bin
$ cat > greet/usr/bin/greet <<'END'
> #!/bin/sh
> echo "Good morning, $(id -un)" | /usr/games/cowsay
> END
$ chmod 755 greet/usr/bin/greet
$ cat > greet/DEBIAN/control <<'END'
> Package: greet
> Version: 1.0
> Architecture: all
> Maintainer: Ada <ada@example.com>
> Depends: cowsay (>= 3.0)
> Description: says good morning
> END
$ dpkg-deb --root-owner-group --build greet greet_1.0_all.deb
dpkg-deb: building package 'greet' in 'greet_1.0_all.deb'.
$ dpkg-deb --contents greet_1.0_all.deb
drwxrwxr-x root/root         0 2026-12-27 18:14 ./
drwxrwxr-x root/root         0 2026-12-27 18:14 ./usr/
drwxrwxr-x root/root         0 2026-12-27 18:14 ./usr/bin/
-rwxr-xr-x root/root        61 2026-12-27 18:14 ./usr/bin/greet
```

`dpkg-deb --info` shows the control file of any package. Real packages may also contain scripts that run before and after the installation, for example to create a user. They run as root. Keep this in mind for later.

### Two programs, one on top of the other

`dpkg` installs a package file. It checks what the package needs, but it does not know where to get it:

```console
$ sudo dpkg -i greet_1.0_all.deb
Selecting previously unselected package greet.
(Reading database ... 31883 files and directories currently installed.)
Preparing to unpack greet_1.0_all.deb ...
Unpacking greet (1.0) ...
dpkg: dependency problems prevent configuration of greet:
 greet depends on cowsay (>= 3.0); however:
  Package cowsay is not installed.

dpkg: error processing package greet (--install):
 dependency problems - leaving unconfigured
Errors were encountered while processing:
 greet
$ dpkg -l greet | tail -n 1
iU  greet          1.0          all          says good morning
```

The files are on the disk, but `greet` is not *configured*. In the list, `i` is what we wanted (install) and `U` what we have (unpacked). A finished package shows `ii`.

For the rest there is `apt`. It knows the *repositories*, servers with thousands of packages and a list of them, and works out which packages are needed in which order. Then it calls `dpkg` to do the installation. `-f` repairs what is incomplete:

```console
$ sudo apt-get install -y -f | grep -E '^(Unpacking|Setting up)'
Unpacking cowsay (3.03+dfsg2-8) ...
Setting up cowsay (3.03+dfsg2-8) ...
Setting up greet (1.0) ...
$ greet
 ___________________
< Good morning, ada >
 -------------------
        \   ^__^
         \  (oo)\_______
            (__)\       )\/\
                ||----w |
                ||     ||
```

![apt reads the lists of the repositories, works out what is needed, downloads and checks it. dpkg unpacks the files and keeps the database. In the Red Hat family these are dnf and rpm](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/packages_layers.svg)

If you had typed `sudo apt install ./greet_1.0_all.deb`, all this would have been one step. The `./` is important, because without it `apt` looks for a package with this name in the repositories. So `dpkg -i` is hardly ever needed.

All families have these two layers. In the Red Hat family they are `dnf` and `rpm`, and we will come to them. These are the commands for every day:

| Task | Debian, Ubuntu | RHEL, Fedora |
| --- | --- | --- |
| read the lists again | `apt update` | happens by itself |
| install the newer versions | `apt upgrade` | `dnf upgrade` |
| install, remove | `apt install`, `apt remove` | `dnf install`, `dnf remove` |
| search | `apt search word` | `dnf search word` |
| describe | `apt show name` | `dnf info name` |
| what is installed? | `apt list --installed`, `dpkg -l` | `dnf list --installed`, `rpm -qa` |
| which files are in it? | `dpkg -L name` | `rpm -ql name` |
| whose file is this? | `dpkg -S /path` | `rpm -qf /path` |
| in which package would I find it? | `apt-file search path` | `dnf provides path` |
| get only the file | `apt download name` | `dnf download name` |
| delete the downloaded files | `apt clean` | `dnf clean all` |

What changes the system needs `sudo`, searching does not. `apt` is made for people, and its output may change with the next version. In scripts use `apt-get` and `apt-cache`, which stay as they are.

### What else comes along

The relations between packages have different strengths. *Depends* is necessary. *Recommends* belongs to it for most people, and `apt` installs it too unless you say `--no-install-recommends`. *Suggests* is only mentioned. The difference is not small. We asked `apt` what it would install on our almost empty server:

![Number of new packages and megabytes on the disk with and without recommended packages for seven programs](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/packages_recommends.svg)

For `nginx` there is none at all. LibreOffice Writer grows from 122 packages to 496 and needs three times the space. On a small server or in a container image, `--no-install-recommends` is therefore worth the trouble. `apt` then prints what it has left out. Read this list, because sometimes the thing that you wanted is on it.

Packages can also exclude each other with *Conflicts* or *Breaks*. Then installing one means removing another:

```console
$ apt-get install -s chrony | grep -A 1 REMOVED
The following packages will be REMOVED:
  systemd-timesyncd
```

Both programs set the clock, and only one may do it. (`-s` only simulates.) So yes, `apt` sometimes removes something when you install something. It always says so and asks. Read this part of the answer before you type `Y`, above all when the list is long and contains your desktop. It is also the difference between `apt upgrade` and `apt full-upgrade`. The first never removes anything and leaves such packages alone ("kept back"), the second may remove.

When you remove `greet`, `cowsay` is still there. But `apt` has noted that nobody asked for it by name:

```console
$ apt-mark showauto | grep cowsay
cowsay
$ sudo apt-get remove -y greet | grep -E '^Removing'
Removing greet (1.0) ...
$ apt-get autoremove -s | grep '^Remv'
Remv cowsay [3.03+dfsg2-8]
```

`apt autoremove` deletes what came as a dependency and is no longer needed by anything. If you want to keep such a package, say `sudo apt-mark manual cowsay`.

`remove` leaves the configuration in `/etc`, in case you change your mind. `dpkg -l` then shows the state `rc` (removed, configuration left). `apt purge` deletes it too. Neither touches files in home directories. With a database server, read what `purge` asks you, because it may offer to delete the data as well.

### Where packages come from

The list of repositories is in `/etc/apt/sources.list.d` (and in the older file `/etc/apt/sources.list`):

```console
$ head -n 5 /etc/apt/sources.list.d/debian.sources
Types: deb deb-src
URIs: mirror+file:///etc/apt/mirrors/debian.list
Suites: trixie trixie-updates trixie-backports
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
```

The second line is the address. Here it is a file with a list of mirrors, and on most computers you see `https://deb.debian.org/debian` or something similar. *Suites* are the version of the distribution and its additions: `trixie-updates` for corrections, `trixie-security` for security updates, `trixie-backports` for newer versions of some programs. *Components* are the parts, on Debian `main` for free software, and `contrib` and `non-free` for the rest. Ubuntu has `main`, `universe` and others. In older systems the same is written on one line that starts with `deb`.

`apt update` fetches the lists of all packages from there. It does not install anything. Only `apt upgrade` does, and it can only see what is in the lists. Therefore the two always come in this order. If an installation ends with "404 Not Found", the lists are too old.

Now we publish version 1.1 of our program. A repository is nothing but a directory with packages, a list (`Packages`), and a table of contents (`Release`):

```console
$ sudo install -d -o ada /srv/repo; cd /srv/repo
$ sed -i 's/1.0/1.1/' ~/greet/DEBIAN/control
$ sed -i 's/Good morning/Hello/' ~/greet/usr/bin/greet
$ dpkg-deb --root-owner-group --build ~/greet greet_1.1_all.deb
dpkg-deb: building package 'greet' in 'greet_1.1_all.deb'.
$ apt-ftparchive packages . > Packages
$ apt-ftparchive -o APT::FTPArchive::Release::Origin=Ada release . > Release
$ cat <<'END' | sudo tee /etc/apt/sources.list.d/ada.sources > /dev/null
> Types: deb
> URIs: file:/srv/repo
> Suites: ./
> Signed-By: /etc/apt/keyrings/ada.asc
> END
$ sudo apt-get update | tail -n 1
E: The repository 'file:/srv/repo ./ Release' is not signed.
Reading package lists...
```

It is refused, and this is good.

### Why you can trust them

Packages are installed as root and come from mirrors that belong to universities and companies all over the world. What if one of them puts something in? The packages would have to be signed. But nobody signs seventy thousand of them for each version. Debian signs one file:

![The key on your disk checks the signature of InRelease, InRelease contains the checksum of the list Packages, and Packages contains the checksum of each deb file](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/packages_trust.svg)

Let us walk along this chain with a real package. The key came with the installation of the system. It checks the file `InRelease`:

```console
$ cd /var/lib/apt/lists
$ gpgv --keyring /usr/share/keyrings/debian-archive-keyring.gpg *_trixie_InRelease 2>&1 | grep Good | head -n 1
gpgv: Good signature from "Debian Archive Automatic Signing Key (12/bookworm) <ftpmaster@debian.org>"
$ grep -E '^ [0-9a-f]{64} .* main/binary-amd64/Packages$' *_trixie_InRelease
 2efd6103f013081f8118f4c9f228739bc97bff2e4e1de496f80458c7e72a24ac 56634892 main/binary-amd64/Packages
$ sha256sum *_trixie_main_binary-amd64_Packages | cut -c 1-64
2efd6103f013081f8118f4c9f228739bc97bff2e4e1de496f80458c7e72a24ac
$ cd; apt-get download -q cowsay
$ apt-cache show cowsay | grep SHA256
SHA256: 5b16f90ff97871aa0f442087abc1878940d00e310f74190ba854a097545204bf
$ sha256sum cowsay_*.deb
5b16f90ff97871aa0f442087abc1878940d00e310f74190ba854a097545204bf  cowsay_3.03+dfsg2-8_all.deb
```

The signature is good, the list has the checksum that is written in `InRelease`, and the package has the checksum that is written in the list. A mirror can change nothing without breaking one of the links. This is also why it makes no big difference whether the mirror uses `http` or `https`.

So our repository needs a key. We create one, give the public half to `apt`, and sign the table of contents:

```console
$ gpg -q --batch --passphrase '' --quick-gen-key 'Ada <ada@example.com>' 2> /dev/null
$ gpg --armor --export ada@example.com | sudo tee /etc/apt/keyrings/ada.asc > /dev/null
$ cd /srv/repo; gpg --clearsign -o InRelease Release
$ sudo apt-get update | tail -n 1
Reading package lists...
$ sudo apt-get install -y greet | grep '^Setting up'
Setting up greet (1.1) ...
$ greet | head -n 2
 ____________
< Hello, ada >
```

And if somebody changes a single byte in the package?

```console
$ printf X | dd of=greet_1.1_all.deb bs=1 seek=700 conv=notrunc status=none
$ sudo apt-get install -y --reinstall greet 2>&1 | grep '^E'
Err:1 file:/srv/repo ./ greet 1.1
E: Failed to fetch file:/srv/repo/./greet_1.1_all.deb  Hash Sum mismatch
E: Unable to fetch some archives, maybe run apt-get update or try with --fix-missing?
```

It is not installed. The line `Signed-By:` says that this key counts for this repository only. In old instructions you still find `apt-key add`, which trusted a key for *all* repositories, so that the owner of a small one could have replaced your kernel. `apt-key` has been removed from Debian 13.

This chain proves where a package comes from. It does not prove that the source is honest. A foreign repository can put anything on your system, with scripts that run as root, today and with every update. So take few of them, and only those of the makers themselves. A PPA on Ubuntu (`sudo add-apt-repository ppa:user/name`) is the private repository of one person.

### Which version, and how to keep it

If several repositories have the same package, `apt` takes the highest version. `apt policy` shows what there is to choose from:

```console
$ apt-cache policy greet
greet:
  Installed: 1.1
  Candidate: 1.1
  Version table:
 *** 1.1 500
        500 file:/srv/repo ./ Packages
        100 /var/lib/dpkg/status
```

The number behind each version is its *priority*, normally 500. (100 is for what is already installed, and for backports.) You can change it. This keeps a foreign repository from replacing packages of the distribution, while you can still install what only exists there:

```console
$ cat <<'END' | sudo tee /etc/apt/preferences.d/ada > /dev/null
> Package: *
> Pin: release o=Ada
> Pin-Priority: 100
> END
$ apt-cache policy greet cowsay | grep '\*\*\*'
 *** 1.1 100
 *** 3.03+dfsg2-8 500
```

(`o=` is the origin that we have written into `Release`. For a repository on the network you can also give the name of the server, `Pin: origin repo.example.com`.) Versions are compared number by number, so 1.10 is newer than 1.9. A `~` makes a version older than the one without it: `2.0~rc1` comes before `2.0`.

Sometimes an update must wait, because your application does not work with the new database yet. A *hold* freezes a package:

```console
$ sudo apt-mark hold greet
greet set on hold.
$ apt-mark showhold
greet
$ sudo apt-mark unhold greet
Canceled hold on greet.
```

`sudo apt install name=version` installs an older version, as long as a repository has it. Do not forget the hold. A frozen package gets no security updates either, and it can block others.

### Who has put this here?

The database of `dpkg` can answer questions about your system:

```console
$ dpkg -S /usr/bin/ls /etc/ssh/ssh_config
coreutils: /usr/bin/ls
openssh-client: /etc/ssh/ssh_config
$ dpkg -S /etc/hostname
dpkg-query: no path found matching pattern /etc/hostname
$ sudo sh -c 'echo "# changed" >> /etc/ssh/ssh_config'
$ dpkg -V openssh-client
??5?????? c /etc/ssh/ssh_config
$ grep -A 1 'install.*greet' /var/log/apt/history.log | tail -n 2
Commandline: apt-get install -y greet
Requested-By: ada (1000)
```

`/etc/hostname` belongs to no package. It was made during the installation. `dpkg -V` compares all files of a package with their checksums, and `5` means that the content is different, `c` that it is a configuration file. If a program has been damaged, `apt install --reinstall` brings back the original. If you have changed a file in `/etc` and the new version of the package has another one, the update stops and asks. Keeping yours is the safe answer, and the new one is then put next to it with the ending `.dpkg-dist`. (`rpm` does not ask. It leaves a file ending in `.rpmnew` or `.rpmsave` beside it, and you compare the two later.)

The last lines are from the history. `/var/log/apt/history.log` tells you what was installed on the day on which something stopped working.

### The same in the Red Hat family

You can try this on Debian too, in a container with AlmaLinux, a free distribution that is made to be compatible with RHEL:

```console
$ sudo podman run -dq --name alma docker.io/library/almalinux:10 sleep infinity > /dev/null
$ alma() { sudo podman exec alma "$@"; }
$ alma cat /etc/yum.repos.d/almalinux-baseos.repo | head -n 7
[baseos]
name=AlmaLinux $releasever - BaseOS
mirrorlist=https://mirrors.almalinux.org/mirrorlist/$releasever/baseos
# baseurl=https://repo.almalinux.org/almalinux/$releasever/BaseOS/$basearch/os/
enabled=1
gpgcheck=1
countme=1
```

A repository is a section in a file in `/etc/yum.repos.d`. The name in brackets is its ID. `mirrorlist` is an address that returns a list of mirrors, and `baseurl` would be one fixed server. With `gpgcheck=1` the signature of every *package* is checked. This is the difference to Debian, where only the list is signed.

```console
$ alma sh -c 'dnf -q download httpd && rpm -K httpd-2*.rpm && rpm -ivh httpd-2*.rpm'
httpd-2.4.63-20.el10_3.1.x86_64.rpm: digests signatures OK
error: Failed dependencies:
        httpd-core = 0:2.4.63-20.el10_3.1 is needed by httpd-2.4.63-20.el10_3.1.x86_64
        libbrotlienc.so.1()(64bit) is needed by httpd-2.4.63-20.el10_3.1.x86_64
        system-logos(httpd-logo-ng) is needed by httpd-2.4.63-20.el10_3.1.x86_64
$ alma sh -c 'dnf -y install ./httpd-2*.rpm' 2>&1 | grep -E '^(Install +[0-9]|Complete)'
Install  14 Packages
Complete!
```

As before, the lower layer sees that something is missing, and the upper one fetches it. `dnf` reads the lists again by itself when they are too old, so there is no `dnf update` first. (`dnf update` is just another name for `dnf upgrade`.) `dnf check-update` only looks. Its exit status is 100 if there are updates, 0 if there are none, and 1 for an error, which confuses many a script.

`dnf` can find the package for a file that you do not have yet without an extra program. It can also take back a whole transaction, which `apt` has only learned in version 3.2 (`apt history-undo`):

```console
$ alma dnf -q provides /usr/sbin/semanage
policycoreutils-python-utils-3.11-1.el10.noarch : SELinux policy core python utilities
Repo        : appstream
Matched from:
Filename    : /usr/sbin/semanage
$ alma dnf history | head -n 3 | cut -c 1-68
ID     | Command line             | Date and time    | Action(s)
--------------------------------------------------------------------
     3 | -y install ./httpd-2.4.6 | 2026-12-27 19:25 | Install
$ alma dnf -y history undo last 2>&1 | grep -E '^(Remove +[0-9]|Complete)'
Remove  14 Packages
Complete!
```

`undo` needs the old versions to be still in the repositories. It is no substitute for a backup.

A few more things that you will need. `dnf repolist --all` shows all repositories. `--enablerepo=ID` switches one on for a single command, and `sudo dnf config-manager --set-disabled ID` changes it for good (`--set-enabled` is the opposite, and `--add-repo URL` adds one). The older command `yum-config-manager` from the package `yum-utils` does the same with `--disable`, `--enable` and `--add-repo`. In Fedora since version 41, `dnf` is DNF 5, and there it is `dnf config-manager addrepo --from-repofile=URL`. Many programs that RHEL does not have are in EPEL, a repository made by Fedora. On AlmaLinux and Rocky Linux `sudo dnf install epel-release` adds it. To hold a version, install `dnf-command(versionlock)` and say `sudo dnf versionlock add NAME`. With `rpm` itself, `-ivh` installs a file (install, verbose, with a progress bar of `#`), `-q NAME` says whether a package is installed, `-qi` describes it, `-qd` lists its documentation, `-qR` what it needs, `-V` checks it and `-e` removes it. And `yum`, which you find in all older texts, is now a link to `dnf` and understands nearly the same.

### From the source

If there is no package, you can compile the program yourself. Most of those that are written in C follow the same three steps:

```console
$ cd; curl -sLO https://ftp.gnu.org/gnu/hello/hello-2.12.2.tar.gz
$ tar -xzf hello-2.12.2.tar.gz; cd hello-2.12.2
$ ./configure --prefix=$HOME/.local > /dev/null
$ make > /dev/null 2>&1
$ make install > /dev/null 2>&1
$ ~/.local/bin/hello
Hello, world!
$ dpkg -S ~/.local/bin/hello
dpkg-query: no path found matching pattern /home/ada/.local/bin/hello
```

`configure` looks at your system and complains if a library is missing (you then need its package ending in `-dev`, or `-devel` in the Red Hat family). `make` compiles, and `make install` copies the results. Without `--prefix` they go to `/usr/local`, which needs `sudo`. This directory is reserved for you, no package writes there.

The last line shows the price. The package manager knows nothing about it. It will not update the program, and it cannot remove it. That is your job now, and you have to follow the security news of the project yourself. So look first whether there is another way: a newer version in backports, a repository of the makers, or a Flatpak, Snap or container image, which bring their own libraries along and do not touch the system. For Python programs use `pipx` and not `sudo pip`, because `pip` would write over files that belong to `apt`.

### Staying up to date

When an update is published, everybody can read which hole it closes, also those who want to use the hole. So do not wait for weeks, and on servers let the machine do it. On Debian and Ubuntu, `unattended-upgrades` installs the security updates every day. `dnf-automatic` only does so after you have set `apply_updates = yes` and `upgrade_type = security` in `/etc/dnf/automatic.conf`. Security updates normally contain only the correction and keep the version as it was, so they rarely break anything.

An update replaces files, but not the programs that are already running. They go on with the old library until they are started again. `sudo needrestart` lists them, `dnf needs-restarting` does the same, and for a new kernel you have to restart the computer. On Ubuntu the file `/var/run/reboot-required` reminds you.

The other families work in the same way with other words:

| | install | update everything | remove | whose file? |
| --- | --- | --- | --- | --- |
| Arch: `pacman` | `pacman -S name` | `pacman -Syu` | `pacman -Rs name` | `pacman -Qo path` |
| openSUSE: `zypper` | `zypper install name` | `zypper update` | `zypper remove name` | `rpm -qf path` |
| Alpine: `apk` | `apk add name` | `apk upgrade -U` | `apk del name` | `apk info -W path` |

### Exercises

**1.** `sudo apt install ./tool.deb` ends with "tool : Depends: libfoo2 (>= 2.4) but 2.1 is to be installed". What does this tell you about the package, and what can you do?

<details>
<summary>Answer</summary>

It was built for a newer version of the distribution, or for another one. Look for a file for your version first, then in backports. Do not install the newer `libfoo2` by hand from the other distribution. It needs newer libraries itself, in the end the C library, and half of your system hangs on that. A container or a Flatpak brings its own versions and is the clean way out.

</details>

**2.** A server has no connection to the internet. How do you install `greet` with everything it needs?

<details>
<summary>Answer</summary>

On a machine with the same distribution, version and set of packages, `sudo apt-get install --download-only greet` puts all missing files into `/var/cache/apt/archives`. (`dnf download --resolve NAME` does it in the Red Hat family.) Copy them, and on the server `sudo apt install ./*.deb` installs them together. If there are many servers, make a repository of your own, as we did above, on a machine that all of them can reach.

</details>

**3.** You have found an RPM file of a program and use Debian. The tool `alien` can convert it into a deb. Why is this a last resort?

<details>
<summary>Answer</summary>

The files are converted, but the relations are not. Package names differ between the families, so `alien` leaves out the dependencies, and `apt` cannot see what is missing. Scripts for the installation often assume other paths. And there will be no updates. It may work for a single program without libraries. Look for a deb, a container image or the source first.

</details>

**4.** Sort these versions from old to new: `1.9`, `1.10`, `1.10~beta`, `1:0.5`, `1.10-1`. Check with `dpkg --compare-versions A lt B && echo yes`.

<details>
<summary>Answer</summary>

`1.9`, `1.10~beta`, `1.10`, `1.10-1`, `1:0.5`. Numbers are compared as numbers, `~` sorts before the end of the word, and `-1` is the first Debian version of 1.10. The number before the colon is the *epoch* and counts before everything else. It is used when a project changes its way of numbering.

</details>

**5.** After `sudo apt upgrade`, a web server still has the security hole that the update has closed. The new version is installed, `dpkg -l` shows it. What was forgotten?

<details>
<summary>Answer</summary>

The program still runs with the old library, which has been deleted from the disk but not from memory. `sudo lsof +L1` or `sudo needrestart` finds such programs, and `sudo systemctl restart nginx` solves it. Many packages restart their own service, but if only a library like OpenSSL has changed, nobody may have done it.

</details>
