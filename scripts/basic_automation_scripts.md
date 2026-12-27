## Basic Automation Scripts

A command that you type is watched: you see the error, and you stop. A script runs at three in the morning and nobody sees anything. So the difference between a line that works and a script that you can rely on is mostly the answer to one question: what does it do when something is missing?

The scripts below are small on purpose. Each one does a job that comes up on almost every server, and each has a place where the obvious solution goes wrong. They have some habits in common:

- They take their input as arguments and do not ask with `read`, so cron or another script can run them. `${1:?usage: ...}` stops with this text if the argument is missing.
- `set -euo pipefail` stops the script when a command fails, when a variable is not set, and when a command in the middle of a pipe fails. Without it, a backup script says "done" after `tar` has failed.
- All variables are in quotes, because of file names with spaces.
- Errors go to the error channel (`>&2`), results to the normal one.

All of them pass [shellcheck](https://www.shellcheck.net/), which finds missing quotes and many other mistakes. Run it on your own scripts too. The scripts for files, users and services were run on Debian 13. What was tried with less than that is said below.

### Files to practise on

```bash
#!/bin/bash
# make-files DIRECTORY [COUNT]: create COUNT empty files (10 if not given)
set -euo pipefail
dir=${1:?usage: make-files DIRECTORY [COUNT]}
mkdir -p "$dir"
for ((i = 1; i <= ${2:-10}; i++)); do
    touch "$dir/$i.txt"
done
```

A loop with `{1..$2}` would not work, because Bash expands the braces before it knows the variable.

### Moving all files of one kind

```bash
#!/bin/bash
# move-files FROM TO [ENDING]: move all files with this ending (txt if not given)
set -euo pipefail
from=${1:?usage: move-files FROM TO [ENDING]}
to=${2:?usage: move-files FROM TO [ENDING]}
shopt -s nullglob
files=("$from"/*."${3:-txt}")
if ((${#files[@]} == 0)); then
    echo "nothing to move in $from"
    exit
fi
mkdir -p "$to"
mv --backup=numbered -- "${files[@]}" "$to/"
echo "moved ${#files[@]} files to $to"
```

`nullglob` makes a pattern without a match disappear; otherwise `mv` would look for a file with the name `*.txt`. If the target has a file of the same name, plain `mv` replaces it without a word. With `--backup=numbered` the old one stays, as `list.txt.~1~`.

### A backup, here and elsewhere

```bash
#!/bin/bash
# backup DIRECTORY TARGET: pack DIRECTORY into an archive in TARGET and print its name
set -euo pipefail
dir=$(realpath "${1:?usage: backup DIRECTORY TARGET}")
target=${2:?usage: backup DIRECTORY TARGET}
archive=$target/$(basename "$dir")-$(date +%F-%H%M%S).tar.gz
mkdir -p "$target"
tar -czf "$archive.part" -C "$(dirname "$dir")" "$(basename "$dir")"
mv "$archive.part" "$archive"
echo "$archive"
```

The archive gets its real name only when it is complete. So whatever ends in `.tar.gz` can be trusted, even if the disk was full or the power failed.

To restore, unpack it in an *empty* directory, look at it, and copy what you need: `mkdir back; tar -xzf NAME.tar.gz -C back`. Never let a script unpack an old backup straight over the running system. It would replace today's files with last week's.

A backup on the same disk dies with the disk. This script takes the archive to another computer and compares the checksums on both sides:

```bash
#!/bin/bash
# send-backup FILE USER@HOST:DIRECTORY: copy with scp and check what has arrived
set -euo pipefail
file=${1:?usage: send-backup FILE USER@HOST:DIRECTORY}
target=${2:?usage: send-backup FILE USER@HOST:DIRECTORY}
scp -q "$file" "$target/"
here=$(sha256sum < "$file")
there=$(ssh "${target%%:*}" 'read -r name; sha256sum < "$name"' <<< "${target#*:}/$(basename "$file")")
if [[ $here != "$there" ]]; then
    echo "$file has not arrived complete" >&2
    exit 1
fi
```

It needs a login with a key, see [SSH and SCP](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md). For large directories that change little, `rsync` is the better tool, because it sends only the differences ([Files and Directories](https://github.com/djeada/Linux-Notes/blob/main/notes/files_and_dirs.md)).

### Is the computer all right?

```bash
#!/bin/bash
# health [LIMIT]: time, CPU, memory and disk in percent as a CSV line; a warning above LIMIT
set -euo pipefail
limit=${1:-80}
cpu=$(vmstat 1 2 | awk 'END {print 100 - $15}')
memory=$(free | awk '/^Mem:/ {printf "%.0f", 100 * ($2 - $7) / $2}')
disk=$(df --output=pcent / | tr -dc 0-9)
echo "$(date +%FT%T),$cpu,$memory,$disk"
for what in cpu memory disk; do
    if ((${!what} > limit)); then
        echo "$what: ${!what} %" >&2
    fi
done
```

Append the output to a file, and you have a table that a spreadsheet can read: `health >> health.csv`. In [cron](https://github.com/djeada/Linux-Notes/blob/main/notes/cron_jobs.md) only the warnings are left then, and cron sends them by mail.

Two numbers are easy to get wrong. The first line of `vmstat` is the average since the start of the computer, so the script takes the second one. And "used" memory is not what matters, because Linux fills free memory with copies of files. The column `available` counts ([Performance Monitoring](https://github.com/djeada/Linux-Notes/blob/main/notes/performance_monitoring.md)).

If the disk is the problem, this finds the largest files:

```bash
#!/bin/bash
# largest [DIRECTORY] [COUNT]: the largest files on this filesystem
find "${1:-.}" -xdev -type f -printf '%s\t%p\n' |
    sort -rn | head -n "${2:-5}" | numfmt --field=1 --to=iec
```

`-xdev` keeps `find` out of `/proc` and other disks. Here `pipefail` is missing on purpose. `head` closes the pipe after five lines, `sort` is stopped by this, and the script would count it as an error.

### Who tried to get in?

```bash
#!/bin/bash
# failed-logins [COUNT]: addresses with more than COUNT wrong SSH passwords since yesterday
set -euo pipefail
journalctl --unit=ssh --unit=sshd --since=yesterday --output=cat |
    awk -v limit="${1:-3}" '
        /^Failed password/ {n[$(NF - 3)]++}
        END {for (address in n) if (n[address] > limit) print n[address], address}' |
    sort -rn
```

The line in the journal looks like `Failed password for ben from 192.168.50.20 port 50514 ssh2`. The script counts the fields from the end. Counting from the start is a trap, because the name is chosen by the attacker, and it may contain spaces and addresses.

Do not build your own blocking on this. A [firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md) can limit the attempts, and logins with keys make them pointless. Who is connected at the moment is shown by `ss -tn state established '( sport = :ssh )'`.

### Many accounts at once

```bash
#!/bin/bash
# add-users FILE: an account for every name in FILE; prints the first passwords
set -euo pipefail
file=${1:?usage: add-users FILE}
while read -r name || [[ -n $name ]]; do
    if id "$name" &> /dev/null; then
        echo "$name exists already" >&2
    elif useradd --create-home --shell /bin/bash "$name"; then
        password=$(openssl rand -base64 12)
        chpasswd <<< "$name:$password"
        chage --lastday 0 "$name"
        echo "$name $password"
    fi
done < "$file"
```

Everybody gets a different password and has to change it at the first login. With one common password, the first of them to log in could take over the accounts of all the others. `|| [[ -n $name ]]` is for a file whose last line has no line end; `read` reports "end of file" there although it has read a name.

```bash
#!/bin/bash
# remove-users FILE [--really]: delete the accounts in FILE; without --really only say so
set -euo pipefail
file=${1:?usage: remove-users FILE [--really]}
while read -r name || [[ -n $name ]]; do
    if ! uid=$(id -u "$name" 2> /dev/null); then
        echo "$name: no such user" >&2
    elif ((uid < 1000 || uid > 60000)); then
        echo "$name: an account of the system, not touched" >&2
    elif [[ ${2:-} == --really ]]; then
        userdel --remove "$name"
        echo "$name: deleted"
    else
        echo "$name: would be deleted, with $(getent passwd "$name" | cut -d: -f6)"
    fi
done < "$file"
```

A script that deletes should show first what it is going to do. Both need root. Often it is better to lock an account than to delete it, see [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md).

### Do the services run?

```bash
#!/bin/bash
# check-services NAME...: name the services that do not run
set -euo pipefail
status=0
for name in "$@"; do
    if ! state=$(systemctl is-active "$name"); then
        echo "$name: $state"
        status=1
    fi
done
exit "$status"
```

It only reports. To start a crashed service again, you need no script: `Restart=on-failure` in its unit does it within a second ([Services](https://github.com/djeada/Linux-Notes/blob/main/notes/services.md)).

There is no script here that deletes old logs either. It would delete files that a service still has open, and then the space is not even free ([Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md)). This job belongs to `logrotate` and to the journal ([Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md)).

### Containers

Most of what people put into scripts for Docker is a single command: `docker ps` lists what runs, `docker system df` shows the space, `docker image prune` deletes layers that belong to no image. Careful with `docker image prune -a`: it deletes every image without a container, also those that you need tomorrow.

The backup is different. `docker commit` and `docker save` are often recommended for it, but they save the image and not the volumes, and the volumes hold the data. This packs one volume with the help of a small container (tried with Podman, which takes the same options):

```bash
#!/bin/bash
# backup-volume VOLUME DIRECTORY: pack a Docker volume into DIRECTORY
set -euo pipefail
volume=${1:?usage: backup-volume VOLUME DIRECTORY}
dir=$(realpath "${2:?usage: backup-volume VOLUME DIRECTORY}")
docker run --rm --volume "$volume:/from:ro" --volume "$dir:/to" docker.io/library/alpine \
    tar -czf "/to/$volume-$(date +%F).tar.gz" -C /from .
```

Stop a database before you do this, or use its own tool (`pg_dump`, `mysqldump`). A copy of its files taken while it writes may be useless.

### Kubernetes

Which pods and which nodes are not healthy?

```bash
#!/bin/bash
# sick-pods: pods that do not run, or run and are not ready, and nodes with a problem
set -euo pipefail
kubectl get pods --all-namespaces --no-headers | awk '
    $4 != "Completed" && $4 != "Succeeded" {
        split($3, ready, "/")
        if ($4 != "Running" || ready[1] != ready[2]) print $1 "/" $2 ": " $4 ", " $3 " ready"
    }'
kubectl get nodes --no-headers | awk '$2 != "Ready" {print "node " $1 ": " $2}'
```

For the nodes, `grep -v Ready` looks simpler, and it never finds anything: a broken node is `NotReady`, and this contains `Ready`. (This script was tested with saved output of `kubectl` and not on a cluster.)

To restart an application, use `kubectl rollout restart deployment NAME`. It replaces one pod after the other. `kubectl delete pods --all --force` is found in many collections of scripts, and it takes all of them down at the same moment.

### Cloud and Jenkins

These need an account, so they were checked against the documentation and not run. The instances of an AWS account, with their names:

```bash
aws ec2 describe-instances --output table \
    --query "Reservations[].Instances[].[InstanceId, State.Name, PublicIpAddress, Tags[?Key=='Name'] | [0].Value]"
```

A directory is copied to S3 with `aws s3 sync /backup s3://my-backup-bucket`. Think before you add `--delete`. It removes from the bucket what is missing in the directory, so a file that you delete by mistake is gone from the backup the next night. If you need it, switch on versioning for the bucket first.

The last script starts a job in Jenkins and waits for the result. It was run against a small program that answers like Jenkins:

```bash
#!/bin/bash
# jenkins-build JOB: start a build, wait for its end and print the result
# needs JENKINS_URL, JENKINS_USER and JENKINS_API_TOKEN in the environment
set -euo pipefail
job=${1:?usage: jenkins-build JOB}

jenkins() {
    curl --silent --show-error --fail --config - "$@" <<< "user = \"$JENKINS_USER:$JENKINS_API_TOKEN\""
}

wait_for() { # URL FILTER: ask every 5 seconds until the answer has this field, an hour at most
    for ((i = 0; i < 720; i++)); do
        if answer=$(jenkins "${1%/}/api/json" | jq -er "$2"); then
            echo "$answer"
            return
        fi
        sleep 5
    done
    return 1
}

item=$(jenkins --request POST --output /dev/null --write-out '%header{location}' "$JENKINS_URL/job/$job/build")
build=$(wait_for "$item" .executable.url)
result=$(wait_for "$build" .result)
echo "$result"
[[ $result == SUCCESS ]]
```

Without `--fail`, `curl` is content with any answer, even with "401 Unauthorized", and the script would report a success. The token is handed over on the input and not as `--user`, because everybody on the computer can read the arguments of a running program with `ps`.

### Exercises

**1.** `backup` runs every night. After a year there are 365 archives. Which line removes all but the newest seven, and what can go wrong with it?

<details>
<summary>Answer</summary>

`ls -1 "$target"/site-*.tar.gz | head -n -7 | xargs -r -d '\n' rm --`. The date in the names sorts them, so the last seven are the newest. Two dangers: if the backup has failed for a week, the line must not delete the good old ones. It does not, because it counts archives and not days, which is the reason not to use `find -mtime +7 -delete` here. And it must run only after the new backup has succeeded, which `set -e` takes care of.

</details>

**2.** `health` runs from cron every five minutes, and the disk is 81 % full. How many mails do you get by tomorrow? How could the script be quieter?

<details>
<summary>Answer</summary>

288. Nobody reads the second one. The script could write its warnings to a file, compare it with the one of the last run, and print only what is new: `diff --changed-group-format='%>' --unchanged-group-format='' old new`, or simply `cmp -s old new || cat new`. A monitoring system does the same with more comfort.

</details>

**3.** What happens in `add-users` with the names `ben smith`, `-r` and an empty line?

<details>
<summary>Answer</summary>

`useradd` refuses `ben smith` ("invalid user name") and also the empty name, and because it stands in an `elif`, `set -e` does not stop the script, so the next name follows. With `-r`, `id -r` complains, and `useradd` takes it for an option and prints its help. No account is created. To be on the safe side, write `useradd ... -- "$name"`; the two dashes end the options.

</details>
