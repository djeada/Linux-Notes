## Shells and Bash Configuration

Ada likes the short command `ll`, so she adds one line to the file `~/.bashrc` on her server: `alias ll='ls -lh'`. She opens a new window, and it works. Then she tries it from her laptop, without logging in first:

```console
$ tail -1 ~/.bashrc
alias ll='ls -lh'
$ bash -ic ll
total 4.0K
-rw-rw-r-- 1 ada ada 9 Dec 28 09:00 list.txt
$ ssh localhost ll
bash: line 1: ll: command not found
```

The same user, the same machine, the same file, and yet the second shell has never heard of `ll`. The reverse happens as well. A program is found when you type its name and is missing when a script or a timer calls it.

The reason is that Bash has no single configuration file. When it starts, it asks two questions: is somebody logging in, and is somebody going to type? The answers decide which files it reads. Most of this note is about these two questions. First we need to know what a shell is, and which one we have.

### The window and the shell

Two programs are at work when you type a command. The *terminal* draws the window, turns key presses into characters, and shows the characters that come back. It has no idea what `ls` means. The *shell* is an ordinary program that reads the line, finds out what it means, starts other programs, and waits for them.

![The terminal passes characters through a terminal device to the shell, and the shell starts the programs](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/shells_terminal.svg)

Between them is a device file that the kernel makes for every window. You can see it, and you can even write to it like to any other file:

```console
$ tty
/dev/pts/0
$ echo "hello" > /dev/pts/0
hello
$ ps -o pid,ppid,tty,comm
    PID    PPID TT       COMMAND
    958     957 pts/0    bash
    982     958 pts/0    ps
```

The shell and the program it has started, `ps`, sit on the same terminal. The second column is the number of the parent, so `ps` is a child of `bash`. This separation is useful to know when something goes wrong. Fonts, colours, tabs, copy and paste belong to the terminal, and you find them in its menus. Aliases, the prompt and the history belong to the shell, and you find them in the files below.

You can combine any terminal with any shell. GNOME Terminal and Konsole come with the two large desktops (often on Ctrl+Alt+T), xterm is the old and small one, Terminator splits a window into a grid, and iTerm2 and Windows Terminal do the job on other systems. If you work on servers, `tmux` is worth learning. It is a terminal that runs on the server itself, so your shells survive when the connection breaks.

### Which shell do you have?

*Bash* is the login shell on most Linux distributions, and this note is about it. *Zsh* is close to Bash, with better completion and many themes, and it is the default on macOS. *Fish* is comfortable without any configuration but has a language of its own. *Ksh* and *tcsh* are older, and you meet them on Unix systems in companies. For scripts there is `sh`. This is not a program but a promise: a shell that understands at least the POSIX language. Which one keeps the promise differs:

```console
$ readlink -f /bin/sh
/usr/bin/dash
$ cat > check.sh <<'END'
> #!/bin/sh
> [[ $1 = yes ]] && echo "on"
> END
$ bash check.sh yes
on
$ sh check.sh yes
check.sh: 2: [[: not found
```

On Debian and Ubuntu `sh` is Dash, which is small and quick and knows none of the extensions of Bash, such as `[[ ]]` or arrays. On RHEL and Fedora `sh` is Bash itself, so there the same mistake goes unnoticed until somebody moves the script. If a script uses Bash, its first line should say so (see [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md)).

People often look at `$SHELL` to find out which shell they are in. That variable holds your *login* shell and does not change when you start another one. The process table does not lie:

```console
$ zsh -c 'ps -p $$ -o comm=; echo "SHELL is $SHELL"'
zsh
SHELL is /bin/bash
```

`$$` is the process ID of the shell that reads it. To try another shell, type its name, and `exit` or Ctrl+D brings you back. To change it for good there is `chsh -s /usr/bin/zsh`. It asks for your password and accepts only shells that are listed in `/etc/shells`, and it takes effect at the next login. (On RHEL 8 and 9 it is in the package `util-linux-user`. Root can also use `usermod -s`.)

The setting itself is only the last field of your line in `/etc/passwd`, and it can be any program:

```console
$ grep '^ada' /etc/passwd
ada:x:1000:1000:Ada:/home/ada:/bin/bash
$ sudo useradd -m -s /usr/bin/date guest
$ sudo su - guest
Mon Dec 28 09:00:08 UTC 2026
$ grep -c nologin /etc/passwd
25
```

The guest logs in, is shown the date, and is out again. Nobody needs that, but the same idea protects the accounts of services. Their login shell is `/usr/sbin/nologin`, a program that says no and ends.

### Who reads which file?

Now to the two questions. A *login shell* is the first shell of a session: at the console, after `ssh server`, after `su - ada` or `sudo -i`. By convention the program that starts it puts a dash in front of its name:

```console
$ sudo su - ada -c 'echo $0'
-bash
```

An *interactive shell* is one that has a person in front of it. It shows a prompt and expands aliases. The two properties are independent. A new terminal tab is interactive but not a login, because you have logged in to the desktop already. A command after `ssh server` is neither.

- A login shell reads `/etc/profile`, and then the first file it finds of `~/.bash_profile`, `~/.bash_login` and `~/.profile`. Only the first one, not all three. When it ends, it reads `~/.bash_logout`.
- An interactive shell that is not a login shell reads `~/.bashrc`. Debian's Bash reads `/etc/bash.bashrc` before it.
- A shell that is neither reads nothing.

You can watch this by letting the files speak. The option `-l` makes a login shell, `-i` an interactive one, and `:` is the command that does nothing:

```console
$ sed -i '1i echo "reading ~/.profile"' ~/.profile
$ sed -i '1i echo "reading ~/.bashrc"' ~/.bashrc
$ bash -c :
$ bash -ic :
reading ~/.bashrc
$ bash -lic :
reading ~/.profile
reading ~/.bashrc
```

By the rules, the last one should have read only `~/.profile`. But everybody wants the aliases in a login shell too, so the `~/.profile` that Debian gives to new users contains this:

```bash
if [ -f "$HOME/.bashrc" ]; then
    . "$HOME/.bashrc"
fi
```

The dot, which can also be written `source`, runs the lines of a file in the present shell. On RHEL and Fedora the same three lines are in `~/.bash_profile`, there is no `~/.profile`, and `/etc/bashrc` takes the place of `/etc/bash.bashrc`.

We put such a mark into every file and started a shell in all the usual ways. This is what Debian 13 did:

![Table of eleven ways to start a shell against five files, with the order in which the files were read](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/shells_files.svg)

The half-filled boxes answer Ada's question. Bash makes an exception for commands that come over ssh: although nobody will type, it does read `~/.bashrc`. But that file begins like this on Debian:

```console
$ sed -n '6,10p' ~/.bashrc
# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac
```

`$-` holds the options of the shell, and without the `i` for interactive the file is left at once. So the line with the alias, far below, is never reached. (Even if it were, only interactive shells expand aliases.) Remove these lines, and you can break things that you would not connect with a shell at all:

```console
$ scp localhost:notes/list.txt copy.txt
scp: Received message too long 1919246692

scp: Ensure the remote shell produces no output for non-interactive sessions.
```

`scp` starts its partner on the other side through your shell and expects to hear its protocol. Instead it hears our "reading ~/.bashrc" and takes the first four letters for the length of a message: 1919246692 is what the bytes of `read` mean as a number. A file that is read without a person must be silent. We take the marks out again:

```console
$ sed -i 1d ~/.bashrc ~/.profile
$ scp -q localhost:notes/list.txt copy.txt
$ ls
check.sh  copy.txt  list.txt
```

The table also shows what surprises people about scripts, cron jobs and services: they read none of these files. A script gets only what it inherits. If it needs a variable, set it in the script or in the configuration of whatever starts it, see [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md). `bash -l script` is a way out if you really want your login settings.

### What to put where

The two groups of files have two jobs. Variables are inherited by every program started later, so it is enough to set them once, at login: put them into `~/.profile`. Aliases, functions, shell options and the prompt are not inherited. Every shell has to define them again, so they belong in `~/.bashrc`. A line such as `PATH="$HOME/bin:$PATH"` in `~/.bashrc` works too, but it is added once more in every shell inside a shell.

For all users, add a file ending in `.sh` to `/etc/profile.d/`, which `/etc/profile` reads. Do not edit `/etc/profile` itself. An update may bring a new version of it, and then somebody has to merge the two by hand.

One trap deserves its own example. An installer, or a guide written for a Mac, adds a line to `~/.bash_profile`:

```console
$ echo 'PATH="$PATH:/opt/tool/bin"' >> ~/.bash_profile
$ bash -lic ll
bash: ll: command not found
```

The file did not exist before. Now it does, it comes first in the list, and `~/.profile` is not read any more, and with it neither is `~/.bashrc`. All your settings seem to be gone. Move the line to `~/.profile` and delete the new file:

```console
$ rm ~/.bash_profile
$ bash -lic ll
total 12K
-rw-rw-r-- 1 ada ada 38 Dec 28 09:00 check.sh
-rw-rw-r-- 1 ada ada  9 Dec 28 09:00 copy.txt
-rw-rw-r-- 1 ada ada  9 Dec 28 09:00 list.txt
```

Zsh has the same idea with other names, and it reads all that apply instead of the first. `~/.zshenv` is read by every Zsh, even for a script, `~/.zprofile` by login shells, `~/.zshrc` by interactive ones, and `~/.zlogin` by login shells at the end.

After a change, `source ~/.bashrc` applies it to the shell you are in. `bash ~/.bashrc` looks similar and does nothing for you, because it runs the file in a new process that ends right away. Sourcing only adds things. An alias that you have deleted from the file stays until you say `unalias` or start afresh with `exec bash`.

### Aliases and functions

An alias replaces the first word of a command by some text. `alias` lists all of them, and `type` tells what a name stands for:

```console
$ source ~/.bashrc
$ alias
alias ll='ls -lh'
alias ls='ls --color=auto'
$ type ll cd ls
ll is aliased to `ls -lh'
cd is a shell builtin
ls is aliased to `ls --color=auto'
$ type -a ls
ls is aliased to `ls --color=auto'
ls is /usr/bin/ls
ls is /bin/ls
```

Ubuntu and Debian redefine `ls` in this way. If you want the plain command once, write `\ls` or `command ls`. Aliases are good for options that you always want. As soon as you need the argument in the middle, or two commands, write a *function*. It is a small program that lives in the shell, and `$1` is its first argument:

```console
$ mkcd() { mkdir -p -- "$1" && cd -- "$1"; }
$ mkcd projects/rover
$ pwd
/home/ada/notes/projects/rover
$ cd ~/notes
$ backup() { cp -- "$1" "$1.bak"; }
$ backup list.txt
$ ls
check.sh  copy.txt  list.txt  list.txt.bak  projects
```

`mkcd` could not be a script. A script runs in a process of its own, changes *its* directory, and ends. A function runs in your shell, as an alias does. The `--` says that no options follow, so that a directory called `-p` does no harm, and the quotes keep a name with spaces together.

Scripts do not expand aliases, so `ll` in a script fails even if the script defines it. Functions work there. `declare -f mkcd` prints a function, and `unset -f mkcd` removes it.

### Prompt and history

The prompt is the variable `PS1`. Bash replaces the codes with a backslash each time before it shows it. `${PS1@P}` shows the result without waiting for the next prompt:

```console
$ PS1='\u@\h:\w\$ '
$ echo "${PS1@P}"
ada@lab:~/notes$
$ PS1='\t \W ($(ls | wc -l) files)\$ '
$ echo "${PS1@P}"
09:00:08 notes (5 files)$
```

`\u` is the user, `\h` the host up to the first dot, `\w` the directory and `\W` its last part, `\t` the time, `\n` a new line. `\$` is a `#` for root and a `$` for everybody else. The prompt can run commands, as the second one does. The usual example is the branch of a Git repository, but keep in mind that the command runs before every single prompt. Wrap colours in `\[` and `\]`, for example `\[\e[32m\]\u\[\e[0m\]`. Without them Bash counts the invisible characters as visible ones and breaks long lines in the wrong place. `PS1` needs no `export`, because only the shell itself uses it.

Bash remembers what you type. `HISTSIZE` is how many commands it keeps in memory, and `HISTFILESIZE` how many lines it leaves in `~/.bash_history` when it ends.

```console
$ echo "$HISTSIZE $HISTFILESIZE $HISTCONTROL"
1000 2000 ignoreboth
```

These values come from Debian's `~/.bashrc`. On its own, Bash keeps 500 of each and everything you type. `ignoreboth` leaves out repeated lines and all lines that begin with a space. The latter is a convenient way to keep a password out of the file, but check that it is set before you trust it. With several windows open, one that closes can overwrite the history of the others. `shopt -s histappend`, also in Debian's file, makes each of them add its lines. With `HISTTIMEFORMAT='%F %T '` the command `history` shows when you did something, which is worth a lot on a server. Ctrl+R searches backwards, `!!` is the last command (typically in `sudo !!`), and `!$` its last argument.

### Finding out where a setting comes from

Somewhere a file sets an alias that you did not ask for, and there are a dozen files. You could search the disk for names with `profile` in them. It is quicker to let the shell tell you. `-x` prints every command before it runs, and `PS4` is the text in front of it:

```console
$ PS4='+ $BASH_SOURCE:$LINENO: ' bash -lixc : 2>&1 | grep " alias "
++ /home/ada/.bashrc:78: alias 'ls=ls --color=auto'
++ /home/ada/.bashrc:114: alias 'll=ls -lh'
```

This lists file and line for everything a login shell does. The same trace finds what makes a shell slow. Nobody notices a few milliseconds, but people collect lines like `eval "$(tool init bash)"` for years, and each of them starts a program:

![Time to start different shells: about one millisecond without files, and much more with completion and with init lines](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/shells_start.svg)

Nearly all the time goes into the files, not into the shell. It is one more reason why scripts should not read them. The first two bars also show what Debian and Ubuntu gain by using Dash as `sh`. The difference is small, but a system runs thousands of small scripts.

One warning before you edit these files on a remote machine. Check them with `bash -n ~/.bashrc`, which looks for syntax errors without running anything, and keep the old session open until a second login has worked.

### From a line to a script

A script is a file with the same commands you would type. There are differences in what happens when something goes wrong. At the prompt you see an error and stop. A script goes on with the next line:

```console
$ cat > report.sh <<'END'
> #!/usr/bin/env bash
> cd "$1"
> echo "$(ls | wc -l) files in $1" | tee /tmp/report.txt
> END
$ bash report.sh /no/such/place
report.sh: line 2: cd: /no/such/place: No such file or directory
6 files in /no/such/place
```

It reports a number, and the number is wrong. Imagine `rm` instead of `ls`. So many scripts start with a line that makes Bash strict:

```console
$ sed -i '2i set -euo pipefail' report.sh
$ bash report.sh /no/such/place; echo "status $?"
report.sh: line 3: cd: /no/such/place: No such file or directory
status 1
```

`-e` ends the script when a command fails, `-u` makes a variable that is not set an error, and `-o pipefail` lets a pipeline fail if any part of it fails, where normally only the last counts. Take the three as a net with holes, though. `-e` is switched off wherever Bash asks for the result: in a condition after `if`, and to the left of `&&` and `||`, and there also inside the functions that are called. And it can end a script for no good reason:

```console
$ bash -c 'set -e; n=0; ((n++)); echo "n is $n"'; echo "status $?"
status 1
$ bash -c 'set -e; f() { false; echo "still here"; }; f || echo "f failed"'
still here
```

`((n++))` has the value 0, which counts as failure. `n=$((n + 1))` does not have this problem. For everything that matters, test the result yourself.

Three more habits save trouble. Pass arguments on as `"$@"`, which keeps every argument a word of its own, while `"$*"` glues them into one. Clean up with `trap 'rm -f "$tmp"' EXIT`, which also runs when the script fails or is interrupted (but not after `kill -9`). And when a script does something strange, run it with `bash -x script.sh` and read what it really does. Quotes and variables are explained in [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md), and redirections in [Working with Data Streams](https://github.com/djeada/Linux-Notes/blob/main/notes/pipe_and_redirect.md).

### Exercises

**1.** Predict which files Bash reads in these three cases, and then check it with marks as above: `bash -lc :`, `sudo -i`, and typing `bash` inside a running shell.

<details>
<summary>Answer</summary>

`bash -lc :` is a login shell without a person. It reads `/etc/profile` and `~/.profile`, which in turn calls `~/.bashrc`, but that one returns at the check for `i`. `sudo -i` is an interactive login shell of *root*, so it reads `/etc/profile` and the files in `/root`, not yours. A plain `bash` is interactive and no login: `/etc/bash.bashrc` and `~/.bashrc`.

</details>

**2.** On a remote server you add the word `exit` as the first line of `~/.bashrc` by mistake and log out. Can you repair it with `ssh server 'sed -i 1d ~/.bashrc'`? Try it in a virtual machine.

<details>
<summary>Answer</summary>

No. Commands over ssh read `~/.bashrc` too, so the shell ends before it gets to `sed`, without an error message and with status 0. `scp` and `sftp` need the same shell and fail as well. Somebody has to repair the file from another account or as root. Had the word come *after* the check for an interactive shell, only logins would be broken, and the `sed` would have worked.

</details>

**3.** Old collections of settings contain a function `extract` with a long `case`: `tar xzf` for `.tar.gz`, `tar xjf` for `.tar.bz2`, and so on. Write a shorter one that handles tar archives with any compression, and zip files.

<details>
<summary>Answer</summary>

`tar xf` recognises the compression by itself, so one line is enough for all of them:

```bash
extract() {
    case $1 in
        *.zip) unzip -- "$1" ;;
        *)     tar xf "$1" ;;
    esac
}
```

It has to be a function because it looks at its argument. As an alias it could not.

</details>

**4.** `alias rm='rm -i'` is a popular protection: `rm` then asks before it deletes. Why is it a bad habit to rely on it?

<details>
<summary>Answer</summary>

It exists only in interactive shells of accounts that have the line. In a script, over `ssh server rm ...`, with `sudo rm`, or on somebody else's machine, the same word deletes without asking. `sudo` does not know your aliases, because it is a program and gets the word `rm` as an argument. A name of your own, such as `alias del='rm -i'`, fails visibly where it does not exist.

</details>

**5.** Add `set -e` to your `~/.bashrc`, open a new shell, and mistype a command. What happens, and why is it no good idea there?

<details>
<summary>Answer</summary>

The shell ends, and the window closes with it. `-e` applies to the shell you type into as it would to a script, and a mistyped name is a command that fails (with status 127). Even a `grep` that finds nothing would throw you out.

</details>
