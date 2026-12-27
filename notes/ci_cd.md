## CI/CD Pipelines

On Friday afternoon Ada changes the price rule of the shop. She tries it on her own computer, copies `shop.py` to the server and restarts the service. The shop is down. The rule had moved into a second file, and she forgot to copy that one.

She was not careless. The way from a change to a running program has many small steps, and she had them all in her head. A *pipeline* is this way written down as a program. A computer runs it after every change, always from a fresh copy, and stops at the first step that fails.

Two names belong to it. *Continuous integration* (CI) means that everybody's changes go into the common branch soon, in small pieces, and that each one is checked when it arrives. *Continuous delivery* (CD) means that whatever has passed the checks can go to the server at any time, by the same scripts. We build a small pipeline from Git, Bash and ssh. GitHub Actions, GitLab and Jenkins are then only different places to write the same thing down.

### The steps as scripts

This is the shop. It has one rule, that every sixth loaf is free, and two tests for it:

```console
$ ls
ci
shop.py
test_shop.py
$ sed -n 5,11p shop.py
PRICE = 250  # cents


def total(loaves):
    """Every sixth loaf is free."""
    return PRICE * (loaves - loaves // 6)
$ python3 -m unittest
..
----------------------------------------------------------------------
Ran 2 tests in 0.000s

OK
```

The steps are scripts in a directory `ci`, and they belong to the project like the program itself. The first one checks. It looks for typical mistakes in the scripts with `shellcheck` and runs the tests:

```console
$ cat ci/check.sh
#!/bin/bash
set -euo pipefail
shellcheck ci/*.sh
python3 -m unittest
```

A pipeline knows only one thing about a step, its exit status. Zero means go on, and anything else means stop. The line `set -euo pipefail` makes sure that a script does not lie about it. `-e` ends the script when a command fails, instead of going on with the next one. `-u` does the same for a variable that is not set. And without `pipefail`, only the last command of a pipe counts:

```console
$ python3 -m unittest nothing 2>&1 | tail -1; echo "status $?"
FAILED (errors=1)
status 0
$ set -o pipefail
$ python3 -m unittest nothing 2>&1 | tail -1; echo "status $?"
FAILED (errors=1)
status 1
$ set +o pipefail
```

The tests failed both times. But `tail` was happy, and in the first line a pipeline would have gone on to deliver the program. Another common way to lose an error is `ssh server 'systemctl is-active shop && echo ok || echo failed'`. It prints "failed" and ends with 0, because the last `echo` worked.

The second script packs exactly one commit into one file, with the name of the commit in it. Such a result is called an *artifact*:

```console
$ cat ci/build.sh
#!/bin/bash
# Pack the commit into one file. This file and nothing else goes to the servers.
set -euo pipefail
version=shop-$(git rev-parse --short=8 HEAD)
git archive --prefix="$version/" -o "$version.tar.gz" HEAD
sha256sum "$version.tar.gz"
```

For a program in C this step would call the compiler, and for others build a container image. The rule behind it is always the same: build once. The file that was tested is the file that goes to the test server and later to the real one. If every stage builds again, a library that was updated in between makes them different, and you have tested something else.

### A pipeline of a dozen lines

Git can run a program when somebody pushes. It is called a *hook*. Ada makes an empty repository that takes the place of GitHub, and puts the pipeline into it:

```console
$ git init -q --bare ~/shop.git
$ cat > ~/shop.git/hooks/post-receive <<'END'
> #!/bin/bash
> # For every push: take a fresh copy of the commit and run the steps in it.
> unset GIT_DIR
> while read -r old commit branch; do
>     copy=$(mktemp -d)
>     git clone -q "$PWD" "$copy"
>     git -C "$copy" checkout -q "$commit"
>     for step in check build deploy; do
>         [ "$step" = deploy ] && [ "$branch" != refs/heads/main ] && continue
>         echo "== $step"
>         (cd "$copy" && "ci/$step.sh") || { echo "== $step failed, stopping here"; break; }
>     done
>     rm -rf "$copy"
> done
> END
$ chmod +x ~/shop.git/hooks/post-receive
$ git remote add origin ~/shop.git
```

That is all. Other branches are checked and packed, and only `main` is delivered. Now the first push. Everything that the hook prints comes back with `remote:` in front:

```console
$ git add .
$ git commit -qm "The first version"
$ git push origin main
remote: == check
remote: ..
remote: ----------------------------------------------------------------------
remote: Ran 2 tests in 0.000s
remote:
remote: OK
remote: == build
remote: 5b2937e3deedc8a5d83e440f7a806aa3372d39274a3c01f23dcee38575d373e2  shop-f39a9f30.tar.gz
remote: == deploy
remote: shop-f39a9f30 is running
To /home/ada/shop.git
 * [new branch]      main -> main
$ curl -s server:8000/price/7
15.00 euros
```

Now Ada moves the rule into a file of its own, as she did on that Friday:

```console
$ (sed -n '/^PRICE/,/^    return/p' shop.py) > prices.py
$ sed -i -e '/^PRICE/,/^    return/d' -e 's/^import http.server/&\n\nfrom prices import total/' shop.py
$ python3 -m unittest
..
----------------------------------------------------------------------
Ran 2 tests in 0.000s

OK
$ git commit -qam "The rule gets its own file"
$ git push origin main 2>&1 | grep -E '==|Error'
remote: == check
remote: ======================================================================
remote: ImportError: Failed to import test module: test_shop
remote: ModuleNotFoundError: No module named 'prices'
remote: == check failed, stopping here
$ curl -s server:8000/price/7
15.00 euros
```

On her computer the tests pass, because `prices.py` is there. But `git commit -a` takes only files that Git already knows, so the commit does not have it. The pipeline works with the commit and sees what is missing. This is why it takes a fresh copy every time. The server has noticed nothing and goes on with the old version. The repair is one more commit:

```console
$ git status --short
?? prices.py
$ git add prices.py
$ git commit -qm "Add the forgotten file"
$ git push origin main 2>&1 | grep ==
remote: == check
remote: == build
remote: == deploy
```

### Step forward, step back

Passing the tests does not mean that the program runs on the server. The third script therefore does more than copying. It sends the package over and starts this script there:

```console
$ cat ci/switch.sh
#!/bin/bash
# Runs on the server: unpack the new version beside the old one, switch to it,
# ask it a question, and switch back if it does not answer.
set -euo pipefail
cd /srv/shop
old=$(readlink current || true)
new=releases/$1
tar -xzf "$new.tar.gz" -C releases

switch() {
    ln -sfn "$1" current
    sudo systemctl restart shop
}

switch "$new"
if curl -sf --retry 4 --retry-delay 1 --retry-connrefused http://localhost:8000/health > /dev/null; then
    echo "$1 is running"
else
    echo "$1 does not answer, back to $old"
    switch "$old"
    exit 1
fi
$ ssh deploy@server ls -l /srv/shop /srv/shop/releases
/srv/shop:
total 4
lrwxrwxrwx 1 deploy deploy   22 Dec 28 09:00 current -> releases/shop-5b1969a6
drwxr-xr-x 4 deploy deploy 4096 Dec 28 09:00 releases

/srv/shop/releases:
total 16
drwxrwxr-x 3 deploy deploy 4096 Dec 28 09:00 shop-5b1969a6
-rw-rw-r-- 1 deploy deploy 1505 Dec 28 09:00 shop-5b1969a6.tar.gz
drwxrwxr-x 3 deploy deploy 4096 Dec 28 09:00 shop-f39a9f30
-rw-rw-r-- 1 deploy deploy 1472 Dec 28 09:00 shop-f39a9f30.tar.gz
```

Every version has a directory of its own, and `current` is a link to the active one. Changing a link takes no time and cannot be half done (see [Inodes and Links](https://github.com/djeada/Linux-Notes/blob/main/notes/inodes_and_symlinks.md)), and the old version stays beside the new one. Then comes the question that matters: does it answer? Asking `systemctl` is not enough. `systemctl restart` is satisfied when the program was started, even if it stops a moment later.

Let us see the way back. Ada adds a file with holidays, which exists only on her own computer:

```console
$ echo "closed on 31 December" > ~/holidays.txt
$ sed -i 's|^class|HOLIDAYS = open("/home/ada/holidays.txt").read()\n\n\n&|' shop.py
$ git commit -qam "Read the holidays"
$ git push origin main 2>&1 | grep -E '==|shop-'
remote: == check
remote: == build
remote: abd5cd872f497209db2d65e70fc4dc41e1ad82f611c120270a3cb0097a6e89fd  shop-6143634b.tar.gz
remote: == deploy
remote: shop-6143634b does not answer, back to releases/shop-5b1969a6
remote: == deploy failed, stopping here
$ curl -s --retry 3 --retry-connrefused server:8000/price/7
15.00 euros
server$ sudo journalctl -u shop -o cat | grep Error | tail -1
PermissionError: [Errno 13] Permission denied: '/home/ada/holidays.txt'
server$ readlink /srv/shop/current
releases/shop-5b1969a6
```

The new version did not answer, and four seconds later the old one was back. Four pushes, and this is how far they got:

![Two pushes reach the server, one stops at the check, and one is taken back after the health check](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/cicd_path.svg)

Look at the last one again. The check should have found this mistake too. It did not, because our pipeline runs on Ada's own computer, where the file exists. A fresh copy of the files is good, and a fresh *machine* is better. That is why the real systems run every job in a new virtual machine or in a new [container](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

And not everything can be taken back by a link. If the new version has changed the tables of a database, the old program may not understand them any more. People then do it in two deliveries. The first adds the new column and works with both forms. The second, some days later, removes the old one.

### Without a gap

While `switch.sh` restarts the service, nobody can buy bread. For a small shop that is fine. If there are several copies of the program behind a load balancer, there are better ways. We ran four copies of a program that needs one second to start behind nginx, asked it for a page fifty times a second, and changed the version in four ways:

![Timeline of the answers: stopping everything loses about a second of requests, the other three ways lose none](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/cicd_strategies.svg)

Stopping everything costs the time of a start. A *rolling* update changes one copy after the other, and nginx passes the questions to the others in the meantime. It needs no additional computers and is the default of systems like Kubernetes. *Blue-green* starts the new version completely beside the old one and then moves everybody at once. For a while it needs twice the memory, but going back is as quick as going there. A *canary* gives the new version to a few users first and waits. If the errors increase, only they have seen them.

The picture also shows the price of the rolling update and of the canary. For some seconds both versions answer, and one visitor may meet first the new and then the old one. So they must be able to live together, with the same database and the same cookies. If they cannot, a short announced pause is the honest solution.

### Who presses the button?

Our pipeline delivers every good push to the customers. This is called *continuous deployment*. With continuous *delivery* everything is prepared in the same way, but the last step waits until a person agrees. The abbreviation CD is used for both.

The person at the button feels safer, and has a price. Changes wait and collect. If something breaks after a delivery with thirty changes, you have thirty suspects, and after a delivery with one change you have one. The button makes sense where a law, a customer or a date decides about the moment. It does not replace tests, since nobody finds the missing `prices.py` by looking at a green tick. Deliver automatically when you trust your checks and your way back, and practise the way back before you need it.

### The same on GitHub

GitHub looks for YAML files in `.github/workflows/`. We could not run this one in our test machines, but we checked it with the program `actionlint`:

```yaml
name: shop
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - run: ./ci/check.sh
      - run: ./ci/build.sh
      - uses: actions/upload-artifact@v7
        with:
          name: shop
          path: shop-*.tar.gz

  deploy:
    needs: test
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    environment: production
    concurrency: production
    steps:
      - uses: actions/checkout@v7
      - uses: actions/download-artifact@v8
        with:
          name: shop
      - name: Deploy
        env:
          DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
          KNOWN_HOSTS: ${{ vars.KNOWN_HOSTS }}
        run: |
          install -d -m 700 ~/.ssh
          (umask 077; printf '%s\n' "$DEPLOY_KEY" > ~/.ssh/id_ed25519)
          printf '%s\n' "$KNOWN_HOSTS" > ~/.ssh/known_hosts
          ./ci/deploy.sh deploy@shop.example.org
```

A file is a *workflow*, and `on` says when it starts. It consists of *jobs*, and each job gets a new virtual machine, the *runner*. Jobs run side by side unless `needs` puts them in an order. A job consists of *steps*, either a command (`run`) or a ready-made *action* of somebody else (`uses`). Since the second job starts on an empty machine, the package has to travel as an artifact. `concurrency` prevents two deliveries at the same time. `environment: production` is the place for the button. In the settings of the repository you can demand that a person approves before a job with this environment starts.

The work is still done by our scripts, and that is on purpose. A script can be tried on your own computer. YAML can only be tried by pushing, waiting and reading the log.

GitLab reads `.gitlab-ci.yml`. The words are a little different. Jobs of the same *stage* run side by side, the stages one after the other, and `when: manual` is the button. (Also not run; we checked it against GitLab's schema for these files.)

```yaml
stages: [test, build, deploy]

default:
  image: python:3.13-slim

test:
  stage: test
  script:
    - ./ci/check.sh

build:
  stage: build
  script:
    - ./ci/build.sh
  artifacts:
    paths: ["shop-*.tar.gz"]
    expire_in: 1 week

deploy:
  stage: deploy
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
  environment: production
  resource_group: production
  before_script:
    - apt-get update && apt-get install -y openssh-client
    - install -d -m 700 ~/.ssh
    - cp "$KNOWN_HOSTS" ~/.ssh/known_hosts
    - install -m 600 "$DEPLOY_KEY" ~/.ssh/id_ed25519
  script:
    - ./ci/deploy.sh deploy@shop.example.org
```

Every job starts a container from the `image`, on a machine where the program `gitlab-runner` waits for work. An image contains only what it contains, so this one would also need `shellcheck` and `git` for the first two jobs. Most teams build an image of their own for that. In older files you will see `only: [main]` instead of `rules`. GitLab calls it deprecated.

Jenkins is older than both, and you run it yourself. It is a Java program that is installed as a service and listens on port 8080. On Debian the commands from its manual are these (not run by us; the key of the package source is replaced every few years, so look up the current name):

```bash
sudo apt install fontconfig openjdk-21-jre
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" |
    sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update && sudo apt install jenkins
sudo cat /var/lib/jenkins/secrets/initialAdminPassword   # for the first login
```

The pipeline is a file with the name `Jenkinsfile` in the repository (not run either):

```groovy
pipeline {
    agent { label 'linux' }
    options { timeout(time: 10, unit: 'MINUTES') }
    stages {
        stage('Check') {
            steps { sh './ci/check.sh' }
        }
        stage('Build') {
            steps {
                sh './ci/build.sh'
                archiveArtifacts artifacts: 'shop-*.tar.gz', fingerprint: true
            }
        }
        stage('Deploy') {
            when { branch 'main' }
            steps {
                sshagent(['deploy-key']) { sh './ci/deploy.sh deploy@shop.example.org' }
            }
        }
    }
}
```

An *agent* is what the others call a runner. `sshagent` comes from a plugin, as many things in Jenkins do. `when { branch 'main' }` works only in a project of the type *Multibranch Pipeline*. In a simple pipeline job it is never true, and the step is skipped without an error.

If your code is on GitHub or GitLab already, use what is there. Jenkins is worth its maintenance if you need special hardware, a closed network, or complete control. It has to be updated often, together with its plugins, because it holds the keys to everything.

### When it is slow, and when it lies

A pipeline helps only if people wait for it and believe it. Waiting is a question of order. Checks that take seconds come first: the style, the types, then the tests of single functions. Tests with a real database come after them, and a robot that clicks through the web page comes last. Somebody who forgot a bracket should not hear about it after twenty minutes. If the same packages are downloaded every time, the cache of the system helps, for example `actions/cache`. Keep to things that can be downloaded again, because a cache can be stale or gone.

Believing is harder. Some tests fail now and then without a reason, because they depend on the clock, the network or the order. A single one seems harmless. But if each of $n$ tests fails by chance with probability $p$, the whole pipeline passes only with probability $(1-p)^n$. With 200 tests that fail once in a thousand runs, this is $0.999^{200} = 0.82$:

![The share of pipelines that fail by chance grows quickly with the number of tests](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/cicd_flaky.svg)

So 18 % of all runs are red for no reason, and soon everybody presses "run again" without reading. Then the pipeline is worth nothing on the day when it is right. A test that sometimes fails must be repaired or taken out on the same day.

### It holds the keys

A pipeline may log in to your server and runs whatever is in the repository. Whoever can change the repository, or one of the actions you use, can do the same. A few habits keep that small.

Give it a user of its own that can do one thing. Ours owns `/srv/shop`, and as root it may only restart the shop:

```console
$ ssh deploy@server sudo systemctl restart shop
$ ssh deploy@server sudo cat /etc/shadow
sudo: a terminal is required to read the password; either use the -S option to read from standard input or configure an askpass helper
sudo: a password is required
```

Passwords and keys do not belong into the repository, not even for an hour, because Git keeps them for ever. All three systems have a store for them and give them to a job as variables or files: `secrets.NAME` on GitHub, the CI/CD variables on GitLab (mark them as *masked* and *protected*), and the credentials in Jenkins. They replace a secret in the log by `***`, but only if it appears literally. A `set -x` or a value in Base64 gets around that. What else can go wrong with secrets in variables is described in [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md). For the big clouds you do not need a stored key at all. The job proves with a signed token (OIDC) which repository it runs for, and gets a key that is valid for some minutes.

Check that the server is yours. The key of the host, `KNOWN_HOSTS` above, has to be fetched once and compared by hand. Many examples call `ssh-keyscan` in the pipeline itself. That accepts whoever answers at that moment, and is the same as not checking.

The actions of others run with your secrets. `@v7` is a tag, and its owner can move it to other code. In March 2025 somebody got hold of the popular action `tj-actions/changed-files` and moved nearly all of its tags to a version that wrote secrets into the log ([CVE-2025-30066](https://nvd.nist.gov/vuln/detail/CVE-2025-30066)). The full hash of a commit cannot be moved: `uses: actions/checkout@<40 characters>  # v7.0.1`. Since October 2026 GitHub can also write the hashes of all actions, including those that other actions call, into the file `.github/workflows/actions.lock` (`gh actions-lock`, see the [documentation](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles)).

A pull request from a stranger is a stranger's program. GitHub therefore starts `pull_request` for such requests without your secrets. The event `pull_request_target` has them and is meant for harmless jobs such as adding a label. Never check out and run the code of the request there. (In public repositories GitHub now blocks this event unless you allow it.) And never put text that others wrote directly into a command. The title of a pull request can be `$(curl ...)`. Pass it as a variable under `env:`, as we did with the key, and write `"$TITLE"` in the script.

Finally, protect `main`. The hook `post-receive` runs when the push is already in. On GitHub and GitLab you can demand that a branch is merged only after its checks have passed and another person has read it.

### Exercises

**1.** Build the pipeline of this note for a project of your own, with a hook in a bare repository on your computer. Start with `check` only. What do you have to change so that a bad commit is refused instead of only reported?

<details>
<summary>Answer</summary>

Use the hook `pre-receive`. It runs before the branches are changed, and if it ends with something other than 0, Git refuses the push. It gets the same lines on its input. Two things need care. The new commits are still in a kind of waiting room, so a `git clone` of the repository does not find them; `git archive "$commit" | tar -x -C "$copy"` does, because it runs with the variables that Git has set for the hook. And everybody has to wait until it has finished, so only quick checks belong there.

</details>

**2.** This step is always green, even when the shop is down. Find two reasons, and repair it.

```bash
ssh deploy@server '
    sudo systemctl restart shop
    sleep 2
    systemctl is-active shop && echo "running" || echo "failed"
'
```

<details>
<summary>Answer</summary>

The last command is `echo`, which always succeeds, and `ssh` returns the status of the last command. Even without the `echo`, `is-active` only says that a process exists after two seconds. It may still be loading its data, or answer every question with an error. Ask the program itself and let the status through: `curl -sf --retry 5 --retry-delay 1 --retry-connrefused http://localhost:8000/health`. The option `-f` makes `curl` fail for answers like 500.

</details>

**3.** A pipeline has 400 tests. It fails without a reason in about one of three runs. How often does a single test fail by chance, if all are equally bad? Somebody suggests repeating every failed test once. What does that change?

<details>
<summary>Answer</summary>

$(1-p)^{400} = 2/3$ gives $p = 1 - (2/3)^{1/400} \approx 0.001$. With one repetition a test has to fail twice in a row, which happens with $p^2 = 10^{-6}$, so only one run in 2500 is red for no reason. The number looks wonderful. But a real error that appears only sometimes, for example when two customers order at the same moment, is hidden in the same way. If you repeat, write down which tests needed it, and look at the list.

</details>

**4.** Every delivery leaves a directory and a package in `/srv/shop/releases`. Write a line for `switch.sh` that keeps the five newest and never removes the active one.

<details>
<summary>Answer</summary>

```bash
ls -1dt releases/*/ | tail -n +6 | grep -vxF "$(readlink current)/" | xargs -r rm -r
```

`ls -t` sorts by time, `tail -n +6` leaves out the first five, and `grep -v` protects the active one, which can be old after a step back. (The names are made by us and have no spaces, otherwise this would be dangerous.) Put it behind the health check, so that nothing is removed while you may still need it. The packages `*.tar.gz` can go right after unpacking.

</details>

**5.** Your team delivers every two weeks, with about forty changes. One delivery in three causes trouble. Somebody proposes to deliver every four weeks, to have more time for testing. What do you expect?

<details>
<summary>Answer</summary>

If each change is bad with probability $q$, then $(1-q)^{40} = 2/3$, so $q$ is about 1 %. With eighty changes the chance of trouble is $1 - 0.99^{80} \approx 0.55$, and there are eighty suspects instead of forty. Delivering each change alone gives trouble once in a hundred deliveries, and then you know at once which one it was. The number of bad changes is the same in all three cases. What differs is how long each one takes to find. This calculation assumes that a delivery costs little work and can be taken back, and exactly this is what the pipeline is for.

</details>
