## Environment Variables

Ada writes a small script that sets a variable. She runs it, and her shell still has the old value:

```console
$ cat > setup.sh <<'END'
> #!/bin/bash
> export COLOR=red
> echo "in the script: $COLOR"
> END
$ chmod +x setup.sh
$ export COLOR=blue
$ ./setup.sh
in the script: red
$ echo "in the shell: $COLOR"
in the shell: blue
```

A week later the opposite happens. A script that works in her terminal fails at night, when cron runs it, because a command is not found.

Both puzzles have one answer. Every program is given a list of texts of the form `NAME=value` at the moment it starts. This list is its *environment*. It is a copy of the list of the program that started it, and copies only travel in this direction. The script got a copy, changed it, and took it along when it ended. Cron started the other script with a list of its own, in which much of Ada's was missing.

### A copy that only goes down

![The shell gives a copy of its environment to the script, which gives a copy to its own child, and no change comes back](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/env_copies.svg)

When the shell runs a program, it first makes a copy of itself, and the copy then replaces itself by the program and hands over the list. (The two system calls, `fork` and `execve`, are described in [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md).) The kernel remembers what every process was given. `$$` is the shell itself:

```console
$ tr '\0' '\n' < /proc/$$/environ | grep -E '^(HOME|LANG|SHELL|USER)='
SHELL=/bin/bash
HOME=/home/ada
LANG=C.UTF-8
USER=ada
$ tr '\0' '\n' < /proc/$$/environ | grep ^COLOR
$ bash -c 'tr "\0" "\n" < /proc/$$/environ | grep ^COLOR'
COLOR=blue
```

The second command finds nothing, although `COLOR` is set. The file shows the list at the start of the shell, and `COLOR` came later. The new Bash in the third command was started afterwards and has it. So a program that is already running never notices that you change a variable somewhere. Restart the service, and open a new terminal. For the same reason two terminal windows do not see each other's variables. Neither has started the other.

If a file is meant to change *your* shell, do not run it but *source* it. Then no process is started, and the shell reads the lines as if you had typed them:

```console
$ source setup.sh
in the script: red
$ echo "in the shell: $COLOR"
in the shell: red
```

A dot does the same: `. setup.sh`. This is also why `cd` and `export` have to be part of the shell. As programs they would change their own directory or their own list, and end.

Sometimes the shell makes a copy of itself without being asked for a program. Commands in round brackets run in such a *subshell*, while braces only group them. And each part of a pipeline is a subshell too:

```console
$ ( COLOR=green ); echo "$COLOR"
red
$ { COLOR=green; }; echo "$COLOR"
green
$ echo "yellow" | read COLOR; echo "$COLOR"
green
$ read COLOR < <(echo "yellow"); echo "$COLOR"
yellow
```

The third line is a classic trap. `read` did set `COLOR` to yellow, in a shell that no longer exists. In the last line `read` runs in the main shell, and only the `echo` is outside.

### Shell variables and exported ones

Not every variable is on the list. A plain assignment belongs to the shell alone. `export` puts it on the list for everything the shell starts from now on:

```console
$ count=5
$ echo "$count"
5
$ printenv count
$ export count
$ printenv count
5
$ LEVEL=debug printenv LEVEL
debug
$ echo "[$LEVEL]"
[]
```

`echo "$count"` always works, because the shell puts in the value before `echo` starts. So `echo` is no test of whether a program will see a variable. `printenv` is a program of its own, and it is.

| | this shell | programs it starts |
| --- | --- | --- |
| `count=5` | yes | no |
| `export count=5` | yes | yes, from now on |
| `count=5 command` | no | only this command |

The last form is the best one for a single run: `TZ=Asia/Tokyo date`, `DEBUG=1 ./app`. It leaves nothing behind.

`printenv` or `env` without arguments prints the list. `set` prints all variables of the shell, exported or not, and the functions as well. `declare -p` shows one of them with its properties, where `-x` stands for exported. `unset` removes a variable, and `readonly` protects it for the life of the shell:

```console
$ declare -p count
declare -x count="5"
$ unset count
$ readonly MAX=3
$ MAX=4
bash: MAX: readonly variable
$ unset MAX
bash: unset: MAX: cannot unset: readonly variable
```

With `env -i` a program starts with an empty list. It is a quick way to find out whether a script secretly depends on your settings, before cron does it for you. (Bash itself then sets only a few, such as `PWD` and `SHLVL`.)

```console
$ cat > job.sh <<'END'
> echo "saving to $BACKUP_DIR/today"
> END
$ export BACKUP_DIR=/srv/backup
$ bash job.sh
saving to /srv/backup/today
$ env -i bash job.sh
saving to /today
```

The list is for short texts. One entry may have 128 kB, and if you exceed that, the error message points in a strange direction. Somebody puts a large file into a variable, and suddenly nothing works any more:

```console
$ export REPORT=$(head -c 200000 /dev/zero | tr '\0' 'x')
$ date
bash: /usr/bin/date: Argument list too long
$ unset REPORT
```

"Argument list" means arguments and environment together. The kernel copies both for the new program and refuses if they are too long. For everything together the limit is usually 2 MB (`getconf ARG_MAX`).

### How PATH finds a program

`PATH` is a list of directories, separated by colons. If you type a name without a slash, the shell goes through them from left to right and takes the first file with this name that is executable. Ada has two versions of a program `greet`:

```console
$ PATH="$HOME/tools:$PATH"
$ greet
version 1
$ PATH="$HOME/bin:$PATH"
$ greet
version 2
$ type -a greet
greet is /home/ada/bin/greet
greet is /home/ada/tools/greet
```

![The name greet is looked up as alias, function and builtin, then in the directories of PATH from left to right](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/env_path.svg)

We did not have to write `export`, because `PATH` is on the list already and a variable keeps this property. `type -a` shows all matches in their order. `which` knows only files, not aliases or builtins, so `type` or `command -v` gives the better answer. Whether you put a directory in front or at the end is a decision. In front, your `ls` replaces that of the system, for you and for everything you start. At the end, a program of yours is found only if there is no other with this name.

To save time, Bash remembers where it found a program. That can go wrong when the file disappears:

```console
$ rm ~/bin/greet
$ greet
bash: /home/ada/bin/greet: No such file or directory
$ hash -r
$ greet
version 1
```

There is another `greet`, but Bash went straight to the old place. `hash -r` makes it forget everything. It also forgets when `PATH` is changed.

The present directory is not searched, which is why you have to write `./setup.sh`. This protects you: in a directory where others can write, somebody could leave a program called `ls`. An empty entry counts as the present directory, so a colon too many at the beginning or the end, as in `PATH=/usr/bin:`, opens this door without a sign. It typically happens with `PATH="$PATH:$EXTRA"` when `EXTRA` is empty.

And `PATH=~/tools` without the old value throws away all the rest. Then even `ls` is not found. Nothing is damaged: `/usr/bin/ls` still works, and a new shell has its `PATH` again.

### Variables that programs look at

The kernel gives no meaning to any of these names. They work because programs agree to look at them.

`HOME` is where programs look for your settings, and what `~` stands for. `PWD` and `OLDPWD` are the present and the previous directory, and `cd -` goes back to the latter. If you came through a symbolic link, `PWD` keeps the way you took, and `pwd -P` shows the real place. `EDITOR` and `VISUAL` choose the editor for `git commit` or `crontab -e`. `TZ` sets the time zone for one program. `HOSTNAME` is a surprise. You can use it in every Bash, but on Debian it is not exported:

```console
$ echo "$HOSTNAME"
lab
$ printenv HOSTNAME
$ TZ=Asia/Tokyo date; date
Mon Dec 28 18:00:09 JST 2026
Mon Dec 28 09:00:09 UTC 2026
```

`LANG` sets the language, the encoding, and the order of letters. `LC_ALL` overrides it for everything. This changes the result of commands, not only their messages:

```console
$ unset LC_ALL
$ printf '%s\n' b A a B > letters
$ LANG=en_US.UTF-8 sort letters | tr '\n' ' '
a A b B
$ LANG=C.UTF-8 sort letters | tr '\n' ' '
A B a b
```

A script that compares sorted files should therefore set `LC_ALL=C` itself. A language works only if it is installed (`locale -a` lists them). If not, programs complain or fall back to plain English. `C.UTF-8` is the safe choice for servers and containers, because it is always there in current distributions.

### Where to set a variable

An `export` at the prompt lasts as long as the shell. To make it permanent, you have to put it where the program that needs it gets its list from. There are several such places, and none reaches everybody. We set a different variable in each and asked in six situations which ones had arrived:

![Table of six places to set a variable against six kinds of programs, measured on Debian 13](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/env_places.svg)

(AlmaLinux 10 differs in a few points. There a command over ssh reads `~/.bashrc` and `/etc/profile.d` as well, and `sudo` passes on what is in `/etc/environment`. Its `~/.profile` is not read, because new users get a `~/.bash_profile`.)

For yourself, `~/.profile` is the usual place. Which startup file is read when is the subject of [Shells and Bash Configuration](https://github.com/djeada/Linux-Notes/blob/main/notes/shells_and_bash_configuration.md). The files of the shell reach nobody who does not start from a login shell, and this is what broke Ada's script at night. Cron has a `PATH` of only `/usr/bin:/bin`. Set the variables in the crontab, above the jobs, or write full paths (see [Cron Jobs](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md)).

`/etc/environment` reaches the most, because the login system PAM reads it for every new session. It looks like a shell file and is none:

```console
$ echo 'TOOLS=$HOME/tools' | sudo tee -a /etc/environment
TOOLS=$HOME/tools
$ sudo su - ada -c 'echo "$TOOLS"'
$HOME/tools
$ sudo sed -i '/TOOLS/d' /etc/environment
```

Nothing is replaced in it. Write whole values and no `export`. The files in `~/.config/environment.d/` are for the services that systemd runs for you as a user.

Services of the system see none of these files. They get their variables from their unit: `Environment=` for single ones, `EnvironmentFile=` for a file with such lines. `systemctl show -p Environment name` tells what is set. See [Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md).

`sudo` throws away most of your list on purpose, since a `PATH` or a library path of yours should not decide what root runs. Name what you want to pass on:

```console
$ sudo printenv COLOR
$ sudo COLOR=blue printenv COLOR
blue
$ sudo printenv PATH
/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
```

The `PATH` comes from `secure_path` in the settings of `sudo`. A program in your own `bin` is therefore not found after `sudo`, unless you write its full path.

### Using values safely

The shell puts in the value of a variable first and then looks at the line again. Without quotes it splits the value at spaces. This turns one file into two:

```console
$ name="my list.txt"
$ touch "$name"
$ rm $name
rm: cannot remove 'my': No such file or directory
rm: cannot remove 'list.txt': No such file or directory
$ rm "$name"
```

So write `"$name"`, with double quotes, unless you know why not. Single quotes keep everything as it is, including the dollar sign. The characters at which Bash splits are in the variable `IFS`: space, tab and newline. Set it for one command only, which is useful to take a line apart:

```console
$ IFS=, read -r first second rest <<< "red,green,blue,yellow"
$ echo "$second / $rest"
green / blue,yellow
```

An unset variable is an empty text, without a warning. Think of `rm -r "$DIR/cache"`. These forms help:

```console
$ unset DIR
$ echo "${DIR:-/tmp}"
/tmp
$ bash -c 'echo "${DIR:?please set DIR}"; echo "not reached"'
bash: line 1: DIR: please set DIR
$ bash -uc 'echo "$DIR"'
bash: line 1: DIR: unbound variable
```

`:-` gives a default for this one place, and `:=` also stores it. `:?` ends a script with a message. For values that a script cannot do without, put `: "${API_KEY:?API_KEY is required}"` at its top. The first colon is the command that does nothing, and the shell still has to look at its argument. `set -u` at the top of a script, or here the option `-u`, treats every unset variable as an error.

A variable is a poor memory. It ends with the process, and changes of a child never return. What must survive, a counter for example, belongs in a file.

### A virtual environment is a changed PATH

Python's virtual environments look like magic and are a good test of what we know. Every project gets its own directory with its own packages:

```console
$ python3 -m venv .venv
$ ls .venv/bin
Activate.ps1
activate
activate.csh
activate.fish
pip
pip3
pip3.13
python
python3
python3.13
$ env | sort > before
$ source .venv/bin/activate
$ env | sort | diff before -
11c11,12
< PATH=/home/ada/bin:/home/ada/tools:/usr/local/bin:/usr/bin:/bin
---
> PATH=/home/ada/work/.venv/bin:/home/ada/bin:/home/ada/tools:/usr/local/bin:/usr/bin:/bin
> PS1=(.venv)
19a21,22
> VIRTUAL_ENV=/home/ada/work/.venv
> VIRTUAL_ENV_PROMPT=.venv
```

That is all that `activate` does to the environment. It puts one directory in front of `PATH`, so that `python`, `pip` and every tool you install are found there first, and it notes the name for the prompt. It also defines a function `deactivate`, which puts everything back. Now it is clear why you have to source this file. Run as a script it would change a copy.

```console
$ type python3
python3 is /home/ada/work/.venv/bin/python3
$ deactivate
$ type python3
python3 is /usr/bin/python3
$ .venv/bin/python -c 'import sys; print(sys.prefix)'
/home/ada/work/.venv
```

The last command shows that you do not need `activate` at all. The interpreter in `.venv/bin` finds its packages by its own location. In cron jobs and services simply write its full path. If `pip` and `python` seem to belong to different installations, use `python -m pip install ...`, which always takes the `pip` of this very interpreter. A virtual environment separates Python packages and nothing else. System libraries, files and the network are shared as before.

### Containers: the same list, at two moments

A container is a process too, and it gets its list when it starts. What confuses people is that there is an earlier moment, when the image is built. `ARG` is a variable for the time of building. `ENV` is stored in the image and becomes the start of the list later. `-e` adds to it or replaces it. We use Podman here, and Docker understands the same commands. `tiny` is a small image with nothing but BusyBox:

```console
$ cat > Dockerfile <<'END'
> FROM tiny
> ARG VERSION
> ARG TOKEN
> ENV MODE=production
> RUN echo "version $VERSION, fetched with $TOKEN" > /built
> CMD ["env"]
> END
$ podman build -q --build-arg VERSION=1.2 --build-arg TOKEN=hunter2 -t shop . > /dev/null
$ podman run --rm shop | grep -E 'MODE|VERSION'
MODE=production
$ podman run --rm -e MODE=test shop | grep -E 'MODE|VERSION'
MODE=test
```

`VERSION` is gone, and `MODE` has a default that can be changed. This is a good pattern: build the image once, and configure it when you start it. If the program should know its version, copy it with `ENV VERSION=$VERSION`.

But the token is not gone. Whoever has the image can read it:

```console
$ podman history --no-trunc --format '{{.CreatedBy}}' shop | grep hunter2
|2 TOKEN=hunter2 VERSION=1.2 /bin/sh -c echo "version $VERSION, fetched with $TOKEN" > /built
```

A later `ENV TOKEN=` or `RUN rm` does not help, because the earlier layers stay in the image. For a password that is needed while building, there are secrets. They appear as a file during one `RUN` and leave no trace in the image:

```console
$ cat > Dockerfile <<'END'
> FROM tiny
> RUN --mount=type=secret,id=token wc -c /run/secrets/token
> END
$ export TOKEN=hunter2
$ podman build --secret id=token,env=TOKEN -t shop2 . | grep /run
STEP 2/2: RUN --mount=type=secret,id=token wc -c /run/secrets/token
7 /run/secrets/token
$ podman history --no-trunc shop2 | grep -c hunter2
0
```

Another confusion comes from Compose, which uses the name `.env` in two ways. The file `.env` next to `compose.yaml` fills in the `${...}` of that file. It does not reach the containers, unless you ask for it with `env_file`:

```console
$ printf 'TAG=1.2\nPASSWORD=hunter2\n' > .env
$ cat > compose.yaml <<'END'
> services:
>   web:
>     image: shop:${TAG}
>   worker:
>     image: shop:${TAG}
>     env_file: .env
> END
$ docker-compose config | grep -vE 'network|default'
name: work
services:
  web:
    image: shop:1.2
  worker:
    environment:
      PASSWORD: hunter2
      TAG: "1.2"
    image: shop:1.2
```

`web` knows nothing of the password, `worker` does. Such a file belongs neither in Git nor in the image, so list it in `.gitignore` and `.dockerignore`. More about images is in [Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

### Passwords in variables

Many programs take their passwords from the environment, and it is better than writing them into the code. Know its limits. Everything the program starts gets a copy too. Whoever may look at the process can read it, that is you and root:

```console
$ DB_PASSWORD=hunter2 sleep 60 & sleep 1
$ tr '\0' '\n' < /proc/$!/environ | grep DB_
DB_PASSWORD=hunter2
$ sudo -u nobody cat /proc/$!/environ
cat: /proc/1528/environ: Permission denied
```

Other users cannot. The usual leaks are different ones: a log that prints all variables after a crash, `podman inspect`, a line in the history of the shell. A file that only the service may read is safer. The secrets of Docker and Kubernetes can be mounted as files, and systemd has `LoadCredential=` for it. For pipelines, see [CI/CD](https://github.com/djeada/Linux-Notes/blob/main/notes/ci_cd.md).

### Exercises

**1.** What does this print, and which processes hold which value?

```bash
export MODE=dev
bash -c 'MODE=prod; exec sh -c "echo child: \$MODE"'
echo "parent: $MODE"
```

<details>
<summary>Answer</summary>

`child: prod` and `parent: dev`. The inner Bash has its own copy and changes it. No `export` is needed, because `MODE` came in as an exported variable and stays one. `exec` replaces the program but not the process, so `sh` takes over this copy. The first shell never learns about it.

</details>

**2.** `PATH=/usr/local/bin:/usr/bin ls` works, but `PATH=/nowhere ls` prints "command not found". Yet `FILE=letters cat $FILE` hangs instead of showing the file. Explain both.

<details>
<summary>Answer</summary>

Bash uses the `PATH` in front of a command already for finding that command, so with `/nowhere` there is nothing to find. `$FILE` is different. The shell puts in all values before it makes the assignment, and at that time `FILE` is unset. `cat` gets no argument and waits for the keyboard. `cat` would see `FILE` in its environment, but it does not look for it.

</details>

**3.** You run `sudo echo "$HOME"` and `sudo sh -c 'echo "$HOME"'`. Why do they differ?

<details>
<summary>Answer</summary>

In the first line your own shell puts in the value before `sudo` starts, so it prints your home. The single quotes in the second line leave the text alone. The `sh` that runs as root replaces it, and `sudo` has set `HOME` to `/root` for it.

</details>

**4.** A program was started an hour ago. You need to know which value `LANG` had for it, and you want to change it to `C.UTF-8` without a restart. Which of the two is possible?

<details>
<summary>Answer</summary>

Only the first: `tr '\0' '\n' < /proc/PID/environ | grep LANG`, as the same user or as root. The list was copied when the program started, and nobody but the program itself can change it afterwards. You have to start it again.

</details>

**5.** Write a script that counts how often it was run. Why does `RUNS=$((RUNS + 1)); export RUNS` always print 1?

<details>
<summary>Answer</summary>

Each run is a new process that gets the list of your shell, where `RUNS` is not set. The increased value disappears with it. Keep the number in a file:

```bash
file=~/.runs
runs=$(( $(cat "$file" 2>/dev/null || echo 0) + 1 ))
echo "$runs" | tee "$file"
```

</details>
