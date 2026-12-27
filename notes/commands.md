## Basic Commands

You have opened a terminal or logged in to a server, and this is all you get:

```text
ada@lab:~$
```

There is no menu and no hint what to do next. But the line is not as silent as it looks. It is the *prompt*, and it is printed by a program called the *shell*, here Bash. It says who you are (`ada`), on which computer you are (`lab`), and in which directory (`~` is short for your home directory). The `$` says that the shell is waiting for you. When you work as the administrator, there is a `#` in its place.

The shell does the same thing all day. It reads a line, takes the first word as the name of a program, starts this program and hands it the other words. When the program has ended, it prints the next prompt. Most of what happens in a terminal follows from this loop.

Nobody knows all the commands. The system on which these examples were run has more than 700. People who seem to know them know a few dozen, and besides that they know how to look things up and how to avoid typing anything twice. That is what this note is about.

### The first lines

In these notes a `$` at the start of a line stands for the prompt. You type only what comes after it and press Enter. The lines without a `$` are the answer.

```console
$ whoami
ada
$ date
Mon Dec 28 09:00:07 UTC 2026
$ echo good morning
good morning
```

`echo` prints the words that it is given. That sounds useless, but it shows well what the shell passes on. Now a command with more parts. `ls` lists files:

```console
$ ls
garden
$ ls garden
photos
seeds.txt
to do.txt
water.csv
$ ls -l --human-readable garden
total 156K
drwxrwxr-x 2 ada ada 4.0K Aug  2 19:03 photos
-rw-rw-r-- 1 ada ada  173 Mar 14  2026 seeds.txt
-rw-rw-r-- 1 ada ada   15 Dec 20 17:45 to do.txt
-rw-rw-r-- 1 ada ada 141K Oct 31 08:30 water.csv
```

![The parts of a command line: the name of the program, two options and an argument, separated by spaces](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/commands_anatomy.svg)

An *argument* says what the program should work on, here the directory `garden`. An *option* changes how it does it. Options start with a dash. Many have a short form of one letter and a long form with two dashes, so `-h` and `--human-readable` are the same for `ls`. Short ones can be put together: `ls -lh garden` does exactly what the last command did. (What all the columns mean is explained in [Files and Directories](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md).)

Every program decides for itself what its options mean. `-r` reverses the order in `ls`, but makes `rm` delete whole directories. Do not guess an option from another program.

Spaces matter, because the shell splits the line at them. One of our files has a space in its name:

```console
$ cat garden/to do.txt
cat: garden/to: No such file or directory
cat: do.txt: No such file or directory
$ cat 'garden/to do.txt'
buy a new hose
```

`cat` prints files. The first time it received two names, `garden/to` and `do.txt`, and neither exists. Quotes keep the words together. Capital letters count as well: `Garden` and `garden` are different names.

Finally, do not be surprised if nothing happens:

```console
$ mkdir garden/plans
```

There is no "done". Most commands speak only when they have something to show or when something went wrong. Here a new directory was made, and the silence means success.

### When it does not work

Mistakes happen in every session, to everybody. The computer reports them in a line that is short but precise:

```console
$ dtae
bash: dtae: command not found
$ ls Garden
ls: cannot access 'Garden': No such file or directory
$ ls --sizes garden
ls: unrecognized option '--sizes'
Try 'ls --help' for more information.
$ cat /etc/shadow
cat: /etc/shadow: Permission denied
```

Read such a line from the left. First comes who is complaining, then about what, then why. In the first case it is Bash itself, because it did not find a program with this name. Either you have mistyped it, or it is not installed, or it is in a directory where Bash does not look (see [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md)). The other three messages come from `ls` and `cat`. They were found and started, and did not like the words that they were given.

"Permission denied" means that the file is protected from you. The administrator can read it, and `sudo` in front of a command runs it as administrator. It asks for *your* password and shows nothing while you type it, not even dots. Do not get into the habit of trying `sudo` whenever something fails. Without it, a mistake can hurt only your own files. With it, a mistake can hurt the whole system. [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md) explains who may use it.

Every program also leaves a number behind, which you can see with `echo $?`. Zero means success, and anything else is some kind of failure:

```console
$ ls Garden
ls: cannot access 'Garden': No such file or directory
$ echo $?
2
```

Sometimes the prompt does not come back at all. Then find out who is listening to your keyboard:

| What you see | What is going on | What to press |
| --- | --- | --- |
| a program runs and does not end | it is still working, or it runs forever | `Ctrl+C` stops it |
| an empty line, and what you type is only repeated | the program reads from the keyboard, as `cat` does without a file name | `Ctrl+D` says "end of input" |
| `>` instead of the prompt | you opened a quote and did not close it | close it, or `Ctrl+C` |
| a page of text, with `:` or `(END)` at the bottom | you are in the pager `less` | `q` |
| a column of `~` at the left | you are in the editor `vim` | `Esc`, then `:q!` and Enter |
| `[1]+  Stopped` | `Ctrl+Z` has paused the program | type `fg` to continue it |
| nothing you type appears | `Ctrl+S` has frozen the screen | `Ctrl+Q` |

Because `Ctrl+C` is taken, copying and pasting text in most terminal windows is `Ctrl+Shift+C` and `Ctrl+Shift+V`. If you paste a command from the internet, first make sure that you know what each part does.

### Looking things up

Almost every program explains its options when you ask for `--help`:

```console
$ mkdir --help | head -9
Usage: mkdir [OPTION]... DIRECTORY...
Create the DIRECTORY(ies), if they do not already exist.

Mandatory arguments to long options are mandatory for short options too.
  -m, --mode=MODE   set file mode (as in chmod), not a=rwx - umask
  -p, --parents     no error if existing, make parent directories as needed,
                    with their file modes unaffected by any -m option
  -v, --verbose     print a message for each created directory
  -Z                   set SELinux security context of each created directory
```

(The part `| head -9` shows only the first nine lines.) The line after "Usage" is a small language of its own. Square brackets mean that you may leave something out, and three dots mean that you may repeat it. Words in capitals stand for something of yours. So `mkdir` takes any number of options and needs at least one directory.

The complete description is in the manual, which is installed on the computer and works without a network:

```console
$ man ls | head -12
LS(1)                                      User Commands                                      LS(1)

NAME
       ls - list directory contents

SYNOPSIS
       ls [OPTION]... [FILE]...

DESCRIPTION
       List information about the FILEs (the current directory by default).  Sort entries alphabet‐
       ically if none of -cftuvSUX nor --sort is specified.
```

Type just `man ls`. The page then opens in `less`, a program for reading long texts, and these are the keys you need:

| Key | What it does |
| --- | --- |
| `Space`, `b` | one page forward, one page back |
| `Enter` | one line forward |
| `g`, `G` | to the beginning, to the end |
| `/time` and Enter | search forward for "time" |
| `?time` and Enter | search backward |
| `n`, `N` | next match, previous match |
| `q` | quit |

You do not read a manual page from top to bottom, you search in it. The word has to be one that the author used, and this takes some luck. A person who wants `ls` to show hidden files will search for `/hidden` and find nothing. The page says "do not ignore entries starting with ." Names that start with a dot are what everybody else calls hidden files, and the option is `-a`. When a search fails, try another word, or go to the examples near the end with `/EXAMPLES`, if the page has some.

The same name can have several pages. `whatis` prints their titles:

```console
$ whatis passwd
passwd (1)           - change user password
passwd (1ssl)        - OpenSSL application commands
passwd (5)           - the password file
```

The number in parentheses is the section of the manual. `man passwd` shows the first page, about the command that changes your password. `man 5 passwd` shows the page about the file `/etc/passwd`. This is how people refer to pages: passwd(5) means section 5.

| Section | Content |
| --- | --- |
| 1 | commands for everybody |
| 2 | system calls, the functions of the kernel |
| 3 | functions of the C library and others |
| 4 | device files |
| 5 | file formats and configuration files |
| 6 | games |
| 7 | overviews and conventions, for example `man 7 signal` |
| 8 | commands for administrators |

What if you know what you want to do, but not what the command is called? `apropos` searches the titles of all pages:

```console
$ apropos 'copy files'
cp (1)               - copy files and directories
cpio (1)             - copy files to and from archives
git-checkout-index (1) - Copy files from the index to the working tree
install (1)          - copy files and set attributes
$ apropos -a remove directories
rm (1)               - remove files or directories
rmdir (1)            - remove empty directories
```

It looks for a phrase if you quote it, and for pages with *any* of the words if you do not. `-a` asks for all of them, and `-s 1` limits the search to one section. If `apropos` finds "nothing appropriate" even for `ls`, its index is missing. `sudo mandb` builds it.

A few commands have no page at all:

```console
$ man cd
No manual entry for cd
$ type cd ls
cd is a shell builtin
ls is hashed (/usr/bin/ls)
$ help cd | head -3
cd: cd [-L|[-P [-e]] [-@]] [dir]
    Change the shell working directory.
```

`cd` is not a program but a part of Bash. A separate program could only change its own directory and not that of your shell. `type` tells you which kind a command is, and `help` is the manual for the ones that are built in.

### Let the shell type

Type the beginning of a name and press `Tab`. If only one name fits, the shell completes it. If several fit, it completes as far as they agree, and a second `Tab` lists them. This works for commands, files and, with the package `bash-completion`, also for options, subcommands of `git` or `systemctl`, and names of packages and services.

You rarely need more than a few letters:

![Number of commands that still fit after each typed letter, falling from more than 700 to one within three to seven letters](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/commands_completion.svg)

After `mkd` only `mkdir` is left, and `jou` is enough for `journalctl`. With `systemctl` you meet the other case. After `sys` and `Tab` you get `system` and no further, because 29 commands start like this, most of them with `systemd-`. One more letter, the `c`, decides it.

Speed is not even the best reason to use it. Whatever `Tab` completes exists, and is spelled correctly. If nothing happens when you press it, then you have mistyped something earlier in the line, or you are not in the directory where you think you are. You learn this before you press Enter, and not after.

### Moving in the line

You have typed a long command and the mistake is at the beginning. The arrow keys get you there, but slowly. These keys do it in one step:

![Where Ctrl+A, Alt+B, Alt+F and Ctrl+E take the cursor, and what Ctrl+U, Ctrl+W and Ctrl+K delete](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/commands_keys.svg)

A is the beginning of the alphabet and E the end of the line. `Alt+B` and `Alt+F` go back and forward by one word, and here a word ends at every dash, dot or slash. `Ctrl+W` sees it differently and deletes back to the last space. If that is too much, as in a long path, `Alt+Backspace` deletes only to the last dash, dot or slash.

What you delete with these keys is not lost. `Ctrl+Y` puts it back, wherever the cursor is now. And `Ctrl+L` clears the screen without touching the line.

You do not have to go to the end of the line before you press Enter. Start with `Ctrl+A`, `Ctrl+E` and `Ctrl+U`, and take on the others when you miss them.

### Running it again

The shell keeps a list of what you typed:

```console
$ history 4
   21  man cd
   22  type cd ls
   23  help cd | head -3
   24  history 4
```

The up arrow goes back in this list, line by line. This is best for the last few commands. For everything older there is `Ctrl+R`. Press it and type any part of the command. With every letter the shell shows the latest command that contains what you typed:

```text
(reverse-i-search)`':
(reverse-i-search)`h': history 4
(reverse-i-search)`hu': ls -l --human-readable garden
```

Two letters were enough to find the long `ls` from the beginning. Press `Ctrl+R` again for the next older match. Enter runs the line that is shown. `Esc` or an arrow key ends the search but keeps the line, so that you can change it first. `Ctrl+G` gives up and brings back the line as it was.

There is also a shorthand for parts of earlier commands, which starts with an exclamation mark. The shell replaces it before it runs the line, and prints the result. `!!` is the whole last command. It is mostly used after a forgotten `sudo`:

```console
$ mkdir /srv/garden
mkdir: cannot create directory ‘/srv/garden’: Permission denied
$ sudo !!
sudo mkdir /srv/garden
```

`!$` is the last word of the last command:

```console
$ mkdir -p garden/plans/2027
$ cd !$
cd garden/plans/2027
$ cd
```

And `^old^new` repeats the last command with one correction:

```console
$ echo Hello wrold
Hello wrold
$ ^wrold^world
echo Hello world
Hello world
```

There is more of this kind: `!*` stands for all arguments of the last command, `!:2` for the second one, `!42` for command number 42 in the list, `!42:2` for its second word, and `!ls` for the latest command that began with `ls`. Be careful with the last ones. They run at once, and you see only afterwards what it was. `!rm` is a gamble. With `shopt -s histverify` in your `~/.bashrc` the shell shows the replaced line and waits for another Enter. For the last word there is also a key, `Alt+.`, which inserts it directly and goes further back each time you press it.

This is also the reason for a strange error. If you write `echo "wow!yes"`, Bash looks for a command that began with `yes` and reports `!yes: event not found`. In single quotes the exclamation mark is harmless.

If a command has become long, edit it in an editor. `fc` opens the last command (`fc 42` number 42, `fc 10 20` a whole range), and `Ctrl+X Ctrl+E` opens the line that you are typing. As soon as you leave the editor, the shell runs what is in the file. If you have changed your mind, delete all the text and save the empty file. Then nothing is run.

### What the history remembers

While you work, the list is only in memory. When the shell ends, it writes the list to the file `~/.bash_history`, and the next shell reads it from there. So two terminals that are open at the same time do not know each other's commands. Each adds its lines to the end of the file when it is closed. That is thanks to a setting, `histappend`, which Debian and RHEL switch on for you. Bash without it replaces the file, and the terminal that is closed last wins.

The defaults are small, and a long history costs nothing. Settings for Bash belong at the end of the file `~/.bashrc`, which it reads when it starts:

```console
$ cat <<'EOF' >> ~/.bashrc
> HISTSIZE=50000
> HISTFILESIZE=100000
> HISTCONTROL=ignoreboth
> HISTTIMEFORMAT='%F %T  '
> PROMPT_COMMAND='history -a'
> EOF
```

(This command adds the lines between the two `EOF` to the file. You can do the same with an editor such as `nano`.) `HISTSIZE` is the number of commands in memory and `HISTFILESIZE` the number of lines in the file. Debian's own values are 1000 and 2000. `HISTTIMEFORMAT` shows when each command was run, which you will want to know after something broke. The last line writes every command to the file at once and not only at the end. Then nothing is lost when a window is killed, and each new terminal knows what you did in the others.

`HISTCONTROL=ignoreboth` leaves out two things, a line that repeats the one before it, and every line that begins with a space. The space is meant for commands that should not be remembered. Other lines can be excluded by a pattern, for example with `HISTIGNORE='ls:cd:exit'`.

The new settings hold for terminals that you open from now on. In an old one, type `source ~/.bashrc`.

Do not rely on the space to protect a password. While a command runs, every user of the computer can see its complete line in the list of processes. Let the program ask for the password, or give it a file that only you can read. If a secret has already slipped into the history, `history` shows its number, `history -d 57` deletes line 57 from memory, and `history -w` then replaces the file by what is in memory. `history -c` clears the whole list, but only in memory, so it needs `history -w` too if the file should be empty.

### Exercises

**1.** Use only the manual to find out how `ls` sorts files by size, with the largest at the end. Try it on `/etc`.

<details>
<summary>Answer</summary>

`man ls` and then `/sort` leads to `-S` (by size, largest first) and `/reverse` to `-r`. Together: `ls -lSr /etc`. The largest file is now directly above your prompt, where you can see it without scrolling.

</details>

**2.** You have typed a long command. Before you press Enter, you remember that you first have to create a directory. How do you avoid typing the line again?

<details>
<summary>Answer</summary>

Press `Ctrl+E` and `Ctrl+U` to delete the whole line, run `mkdir`, and get the line back with `Ctrl+Y`. Another way is `Ctrl+A`, then `#` and Enter. The shell ignores everything after a `#`, but it keeps the line in the history, where the up arrow finds it.

</details>

**3.** You type `sort`, press Enter, and nothing happens. What is it waiting for? Use it to sort three words.

<details>
<summary>Answer</summary>

Without a file name, `sort` reads what you type. It cannot print anything before it has seen the last line, because this could be the first in the order. Type the three words, each followed by Enter, and then `Ctrl+D` on an empty line. The sorted words appear. With `Ctrl+C` you would have stopped it without a result.

</details>

**4.** `man printf` says nothing about an option `-v`, but a script that you found uses `printf -v name`, and it works. Why?

<details>
<summary>Answer</summary>

There are two commands with this name. `type -a printf` lists first a shell builtin and then `/usr/bin/printf`, and the shell takes the first. The manual page describes the program, and `help printf` describes the builtin, which has `-v`. The same is true of `echo`, `test` and `kill`.

</details>

**5.** You ran a complicated command in one terminal an hour ago. The terminal is still open. In a second one, `Ctrl+R` does not find the command. What can you do?

<details>
<summary>Answer</summary>

The first shell still has it only in memory. Type `history -a` there, which appends its new commands to the file, and then `history -n` in the second terminal, which reads the lines that are new in the file. With `PROMPT_COMMAND='history -a'` the first step happens by itself, and any terminal opened later has the command.

</details>

**6.** There is a file in your home directory, and you wonder which command created it. Can the system tell you?

<details>
<summary>Answer</summary>

Not from the file. It records when it was created (`stat`, the line "Birth"), but not by what. With this time you can look into your history, if it has times. The history contains only what was typed into a shell, though, so a script or a graphical program does not appear there. If you need the answer in the future, the audit system can record it (`auditctl -w /some/directory -p w`), but it has to be switched on before the file is written.

</details>
