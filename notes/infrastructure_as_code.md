## Infrastructure as Code

Two years ago Ben set up the web server of the shop. He installed packages, created a user, edited four files and corrected a fifth one some weeks later. On Friday night the disk of the server dies. The pages are in the backup. But what exactly had he done? The history of his shell was on the same disk.

The knowledge of how a server is made should not be in somebody's head, and not on the server either. *Infrastructure as code* means that it is written down in text files that a program can carry out. A new server is then one command, ten equal servers are the same command, and a question like "since when is this port open, and why?" is answered by Git.

In this note we do it twice, because there are two different jobs. *Ansible* sets up a computer that exists already. *OpenTofu* (or Terraform) creates things that do not exist yet: machines, networks, names.

### Why not a script?

The first idea is a shell script, and it is not a bad one. Ben writes down his commands and runs them:

```console
$ cat > setup.sh <<'END'
> useradd --create-home ben
> mkdir /srv/shop
> echo "Fresh bread" > /srv/shop/index.html
> echo "192.168.50.30 oven" >> /etc/hosts
> END
$ sudo bash setup.sh
```

Then he adds a line for another package and runs it again, as one does:

```console
$ sudo bash setup.sh
useradd: user 'ben' already exists
mkdir: cannot create directory ‘/srv/shop’: File exists
$ grep oven /etc/hosts
192.168.50.30 oven
192.168.50.30 oven
```

Two errors about things that are already there, and one line that is now in the file twice, without an error. A script describes *steps*, and steps are right only for one starting point. To make it safe, you would have to ask before every step whether it is needed: `id ben || useradd ben`, `mkdir -p`, `grep -q oven /etc/hosts || echo ...`.

The other way is to describe the *result*: there is a user ben, there is this directory, this line is in the file. A program looks at what is there and does only what is missing. You can run it as often as you like, and after the first time nothing happens any more. This property has the ugly name *idempotent*, and everything else in this note is built on it.

### Ansible: a server from a text file

Ansible needs no program of its own on the servers, only ssh and Python. You run it on your own computer. It opens an ssh connection, copies a small Python program for each task to the server, runs it there and deletes it again. First it has to know the servers. They are listed in the *inventory*:

```console
$ cd shop
$ cat inventory.ini
[shops]
server

[all:vars]
ansible_python_interpreter=/usr/bin/python3
$ ansible -i inventory.ini shops -m ping
server | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

The last lines of the inventory are a variable for all servers. Without it Ansible searches for a Python on each server and prints a warning every time. `ping` has nothing to do with the command of this name. It checks that Ansible can log in and finds Python. In a larger inventory there are several groups, and a group can consist of groups:

```ini
[shops]
north.example.org
south.example.org

[databases]
db1.example.org

[production:children]
shops
databases
```

What the servers should be like is in a *playbook*. It is written in YAML, where the indentation shows what belongs together:

```console
$ cat site.yml
- name: Set up the web shop
  hosts: shops
  become: true
  vars:
    offer: Fresh bread
  tasks:
    - name: The web server is installed
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true
        cache_valid_time: 86400

    - name: Ben can log in
      ansible.builtin.user:
        name: ben
        shell: /bin/bash

    - name: Ben has a directory for the pages
      ansible.builtin.file:
        path: /srv/shop
        state: directory
        owner: ben
        mode: "0755"

    - name: The front page is there
      ansible.builtin.template:
        src: index.html.j2
        dest: /srv/shop/index.html
        owner: ben
        mode: "0644"

    - name: The web server knows the shop
      ansible.builtin.template:
        src: shop.conf.j2
        dest: /etc/nginx/sites-enabled/default
        mode: "0644"
        follow: true
      notify: Reload the web server

    - name: The oven has a name
      ansible.builtin.lineinfile:
        path: /etc/hosts
        line: 192.168.50.30 oven

    - name: The web server runs, also after a restart
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true

  handlers:
    - name: Reload the web server
      ansible.builtin.service:
        name: nginx
        state: reloaded
```

Read it aloud, and it is nearly the text that Ben should have left behind. Each *task* calls a *module* (`apt`, `user`, `template`), which knows how to look at one kind of thing and how to change it. `become: true` means: use `sudo` on the server. The files with `.j2` are templates, in which `{{ ... }}` is replaced:

```console
$ head templates/*
==> templates/index.html.j2 <==
{{ offer }} from {{ ansible_facts.hostname }}

==> templates/shop.conf.j2 <==
server {
    listen 80;
    root /srv/shop;
}
```

`notify` calls a *handler*. It runs at the end, and only if the task has changed something. So nginx is asked to read its settings again when they are new, and not every time. Now the first run:

```console
$ ansible-playbook -i inventory.ini site.yml
PLAY [Set up the web shop] *****************************************************

TASK [Gathering Facts] *********************************************************
ok: [server]

TASK [The web server is installed] *********************************************
changed: [server]

TASK [Ben can log in] **********************************************************
changed: [server]

TASK [Ben has a directory for the pages] ***************************************
changed: [server]

TASK [The front page is there] *************************************************
changed: [server]

TASK [The web server knows the shop] *******************************************
changed: [server]

TASK [The oven has a name] *****************************************************
changed: [server]

TASK [The web server runs, also after a restart] *******************************
ok: [server]

RUNNING HANDLER [Reload the web server] ****************************************
changed: [server]

PLAY RECAP *********************************************************************
server                     : ok=9    changed=7    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
$ curl -s server
Fresh bread from server
```

`Gathering Facts` is a task that Ansible adds itself. It collects what is known about the server, such as its name, its system and its addresses, and you can use these facts in templates. Now the same command again:

```console
$ ansible-playbook -i inventory.ini site.yml | tail -2
server                     : ok=8    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`changed=0`. Every task has looked and found everything as it should be.

### When somebody helps by hand

Some weeks later somebody has "only quickly" changed something on the server. We do three things: a line in the settings, another text on the front page, and a file that nobody knows of:

```console
server$ echo "# faster?" | sudo tee -a /etc/nginx/sites-enabled/default
# faster?
server$ echo "Closed" | sudo tee /srv/shop/index.html
Closed
server$ echo "Old offers" | sudo tee /srv/shop/old.html
Old offers
$ ansible-playbook -i inventory.ini site.yml --check --diff
...
TASK [The front page is there] *************************************************
--- before: /srv/shop/index.html
+++ after: /home/ada/.ansible/tmp/ansible-local-95471ha01_n/tmp_e05t8sf/index.html.j2
@@ -1 +1 @@
-Closed
+Fresh bread from server

changed: [server]

TASK [The web server knows the shop] *******************************************
--- before: /etc/nginx/sites-enabled/default
+++ after: /home/ada/.ansible/tmp/ansible-local-95471ha01_n/tmpyhhwenml/shop.conf.j2
@@ -2,4 +2,3 @@
     listen 80;
     root /srv/shop;
 }
-# faster?

changed: [server]

...
server                     : ok=9    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`--check` changes nothing and only says what would be done, and `--diff` shows the lines. This slow drifting apart of the description and the reality is called *drift*. Here it is visible, and running the playbook without `--check` repairs it:

```console
$ ansible-playbook -i inventory.ini site.yml | tail -2
server                     : ok=9    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
$ curl -s server
Fresh bread from server
$ curl -s server/old.html
Old offers
```

But the third file is still there. Ansible knows only what is in the playbook. It does not know what else is on the server, and it does not know what *was* in the playbook last week. If you delete the task that creates Ben, Ben stays. You have to say it: `state: absent`. After some years nobody can be sure that a server is really what its playbook says. The safe test is to make a new one from nothing. Some teams go one step further and never change a server at all. For each new version they build a fresh image and replace the machine (*immutable infrastructure*). Containers have made this a habit, see [Containers and Docker](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md).

### Two traps

The modules are careful, but there are also modules that run any command you like. Ansible cannot know what that does:

```console
$ cat > traps.yml <<'END'
> - name: Three commands
>   hosts: shops
>   gather_facts: false
>   tasks:
>     - name: Write a line
>       ansible.builtin.shell: echo "one more" >> /tmp/count
>     - name: Only if the file is not there
>       ansible.builtin.shell: date > /tmp/stamp
>       args:
>         creates: /tmp/stamp
>     - name: Only a question
>       ansible.builtin.command: uptime
>       changed_when: false
> END
$ ansible-playbook -i inventory.ini traps.yml | grep -E 'TASK|server'
TASK [Write a line] ************************************************************
changed: [server]
TASK [Only if the file is not there] *******************************************
changed: [server]
TASK [Only a question] *********************************************************
ok: [server]
server                     : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
$ ansible-playbook -i inventory.ini traps.yml | grep -E 'TASK|server'
TASK [Write a line] ************************************************************
changed: [server]
TASK [Only if the file is not there] *******************************************
ok: [server]
TASK [Only a question] *********************************************************
ok: [server]
server                     : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The first one does its work every time and reports "changed" every time. With `creates` or `removes` you say how to see that it is done already, and with `changed_when: false` that it only asks. Before you write a command, look whether there is a module. For nearly everything in these notes there is one:

| Task | By hand | Module |
| --- | --- | --- |
| packages | `apt install`, `dnf install` | `apt`, `dnf`, or `package` for both |
| services | `systemctl enable --now` | `service`, `systemd_service` |
| users and groups | `useradd`, `usermod` | `user`, `group` |
| ssh keys | `ssh-copy-id` | `ansible.posix.authorized_key` |
| files, directories, permissions | `cp`, `mkdir`, `chmod` | `copy`, `template`, `file` |
| one line in a file | `sed -i` | `lineinfile`, `blockinfile` |
| timed jobs | `crontab -e` | `cron` |
| mounts | `/etc/fstab` | `ansible.posix.mount` |
| firewall | `ufw`, `firewall-cmd` | `community.general.ufw`, `ansible.posix.firewalld` |

(Those without a prefix belong to `ansible.builtin`.)

The second trap is the order of variables. `offer` stands in the playbook. It could also stand in the inventory, in a file `group_vars/shops.yml`, or on the command line, and there is a list of more than twenty places that says who wins. On the command line it always wins:

```console
$ ansible-playbook -i inventory.ini site.yml -e offer=Cake --check --diff | grep -A7 '^--- '
--- before: /srv/shop/index.html
+++ after: /home/ada/.ansible/tmp/ansible-local-1196_zgn36bh/tmpvgz6b05w/index.html.j2
@@ -1 +1 @@
-Fresh bread from server
+Cake from server

changed: [server]
```

Do not use the whole list. Put the values that differ between servers into `group_vars` and `host_vars`, and everything else into one place.

### Many servers

A task runs on several servers at the same time, by default on five (`-f` or `forks` changes it). And a playbook is worked through line by line: the next task begins when *all* servers have finished the last one. We gave eight servers two tasks of one second. For one of them the first task takes four seconds:

![Eight servers with five at a time: three wait for a place, and all wait for the slow one before the second task begins](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/iac_forks.svg)

On the left you see the usual way. `web6` to `web8` wait for a free place, and then seven servers stand idle for two or three seconds because `web2` is slow. With `strategy: free`, on the right, each server goes on at its own speed, and the whole playbook needs five seconds instead of six. The common beginning is often useful, though. A mistake in a playbook is made on all servers equally quickly. With `serial: 2` in the playbook only two servers are changed at a time, and if it fails on both, the others are left as they are.

When playbooks grow, you put what belongs together into a *role*, a directory with fixed names (`roles/web/tasks/main.yml`, `templates/`, `handlers/`), and the playbook only says `roles: [common, web]`. Many roles are ready-made on Ansible Galaxy. Read them before you use them, they run as root on your servers.

### Passwords

The text files belong into Git, and passwords do not. `ansible-vault` encrypts a file, so that it can stay with the others:

```console
$ mkdir -p group_vars/shops
$ echo "db_password: hunter2" > group_vars/shops/vault.yml
$ echo sourdough > ~/.vault-pass
$ ansible-vault encrypt --vault-password-file ~/.vault-pass group_vars/shops/vault.yml
$ head -2 group_vars/shops/vault.yml
$ANSIBLE_VAULT;1.1;AES256
38333963613564353063666162656333313930343363623566623765323265353235613161313662
$ cat > secret.yml <<'END'
> - name: The password of the database
>   hosts: shops
>   become: true
>   gather_facts: false
>   tasks:
>     - name: The shop knows the password
>       ansible.builtin.copy:
>         content: "password={{ db_password }}\n"
>         dest: /etc/shop.secret
>         mode: "0600"
> END
$ ansible-playbook -i inventory.ini secret.yml --vault-password-file ~/.vault-pass --check --diff | grep '^[-+]'
--- before
+++ after: /etc/shop.secret
+password=hunter2
```

The file is encrypted, and the password is on the screen all the same, and in the log of every pipeline that runs this. The vault protects the file and not what is done with its content. For such a task add `no_log: true`.

### OpenTofu: things that do not exist yet

A server in a cloud, a network, a name in the DNS: none of these is a computer that you could log in to. They are entries at a provider, and you create them through its interface. Here another kind of tool is common. *Terraform* is the best known. Its company changed the licence in 2023, and since then there is *OpenTofu*, a free continuation. For what follows the two are the same. Replace `tofu` by `terraform`.

We have no cloud in our test machine, so our "servers" are small files, made with the provider `local`. The rules are the same as for real ones, and it costs nothing:

```console
$ mkdir ~/infra
$ cd ~/infra
$ cat > main.tf <<'END'
> terraform {
>   required_providers {
>     local = {
>       source  = "hashicorp/local"
>       version = "~> 2.5"
>     }
>   }
> }
> 
> variable "shops" {
>   type    = map(number)
>   default = { north = 2, south = 1 }
> }
> 
> resource "local_file" "shop" {
>   for_each = var.shops
>   filename = "shops/${each.key}.txt"
>   content  = "${each.value} ovens\n"
> }
> END
$ tofu init -no-color | grep -E 'Installed|success'
- Installed hashicorp/local v2.9.1 (signed, key ID 0C0AF313E5FD9F80)
OpenTofu has been successfully initialized!
$ tofu plan -no-color
...
  # local_file.shop["north"] will be created
  + resource "local_file" "shop" {
      + content              = <<-EOT
            2 ovens
        EOT
...
      + filename             = "shops/north.txt"
      + id                   = (known after apply)
    }

  # local_file.shop["south"] will be created
...
Plan: 2 to add, 0 to change, 0 to destroy.
...
```

A `resource` is one thing that should exist. `for_each` makes one for each entry of the map. `init` has fetched the *provider*, the part that knows how to talk to a certain service, and there are providers for all clouds and for hundreds of other things. `plan` changes nothing. It is the most important command, so read its output each time. `+` means create, `~` change, `-` delete, and `-/+` delete and create again. This last one is harmless for a file and a catastrophe for a database.

```console
$ tofu apply -no-color -auto-approve | tail -1
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
$ head shops/*
==> shops/north.txt <==
2 ovens

==> shops/south.txt <==
1 ovens
```

(Without `-auto-approve` it asks before it begins.)

### The third thing

Ansible compares the text with the server. OpenTofu has a third thing, the *state*. In the file `terraform.tfstate` it writes down what it has created:

```console
$ tofu state list
local_file.shop["north"]
local_file.shop["south"]
$ grep -E '"(index_key|filename)"' terraform.tfstate
          "index_key": "north",
            "filename": "shops/north.txt",
          "index_key": "south",
            "filename": "shops/south.txt",
```

It needs this memory, because the description alone cannot answer an important question. If a server exists and is not in the text, is it an old one of ours that should go, or does it belong to somebody else? With the state it is clear. We tried all the combinations:

![Table: what is in the text, in the state and in reality, and what the plan proposes in each case](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/iac_plan.svg)

(A file that somebody has changed is simply written again by this provider. For a server the plan would usually say `~` and change the setting back.) So here deleting a line really deletes the thing. And something made by hand is not seen at all, as with Ansible. The last case is the bad one. When the state is lost, OpenTofu believes that nothing exists. It wants to create everything a second time, and nobody pays attention to the old servers, except the bill. You then have to introduce them one by one with `tofu import`.

Let us change the text. One shop gets more ovens, one closes and one is new:

```console
$ sed -i 's/north = 2, south = 1/north = 5, west = 3/' main.tf
$ tofu plan -no-color | grep -E '^  #|^Plan'
  # local_file.shop["north"] must be replaced
  # local_file.shop["south"] will be destroyed
  # (because key ["south"] is not in for_each map)
  # local_file.shop["west"] will be created
Plan: 2 to add, 0 to change, 2 to destroy.
$ tofu apply -no-color -auto-approve | tail -1
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
$ ls shops
north.txt
west.txt
```

Why is `north` replaced and not changed? Because the provider cannot change the content of a file. Every provider has such rules. For a server the size can often be changed, but another image means a new server. That is what you look for in a plan. `lifecycle { prevent_destroy = true }` in a resource makes the plan fail instead.

Three habits follow for the state. It must not be on one laptop when two people work, so it is stored in a common place, a *backend*, which also locks it while somebody applies. It must have a backup. And it does not belong into Git, because it contains everything in plain text, passwords too:

```console
$ cat >> main.tf <<'END'
> 
> resource "random_password" "db" {
>   length = 12
> }
> END
$ tofu init -no-color > /dev/null
$ tofu apply -no-color -auto-approve | grep -A3 '+ resource'
  + resource "random_password" "db" {
      + bcrypt_hash = (sensitive value)
      + id          = (known after apply)
      + length      = 12
$ grep -m1 '"result"' terraform.tfstate
            "result": "=KvIi8n)L%hG",
$ tofu destroy -no-color -auto-approve | tail -1
Destroy complete! Resources: 3 destroyed.
```

The plan writes `(sensitive value)`, and the file has the password. OpenTofu can encrypt its state (`encryption` in the block `terraform`). In any case, whoever can read the state knows the passwords.

### A real server

With a real cloud only the resources are different. This example creates a server at Amazon in a network of its own, open for HTTPS. We did not run it, because it needs an account and costs money, but `tofu validate` accepts it:

```hcl
terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  backend "s3" {
    bucket       = "bakery-tofu-state"
    key          = "shop/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = "eu-central-1"
}

data "aws_ami" "debian" {
  most_recent = true
  owners      = ["136693071363"] # the Debian project
  filter {
    name   = "name"
    values = ["debian-13-amd64-*"]
  }
}

resource "aws_vpc" "shop" {
  cidr_block = "10.20.0.0/16"
}

resource "aws_internet_gateway" "shop" {
  vpc_id = aws_vpc.shop.id
}

resource "aws_route_table" "shop" {
  vpc_id = aws_vpc.shop.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.shop.id
  }
}

resource "aws_subnet" "shop" {
  vpc_id                  = aws_vpc.shop.id
  cidr_block              = "10.20.1.0/24"
  map_public_ip_on_launch = true
}

resource "aws_route_table_association" "shop" {
  subnet_id      = aws_subnet.shop.id
  route_table_id = aws_route_table.shop.id
}

resource "aws_security_group" "shop" {
  name   = "shop"
  vpc_id = aws_vpc.shop.id
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  security_group_id = aws_security_group.shop.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_vpc_security_group_egress_rule" "all" {
  security_group_id = aws_security_group.shop.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_instance" "shop" {
  ami                    = data.aws_ami.debian.id
  instance_type          = "t3.micro"
  subnet_id              = aws_subnet.shop.id
  vpc_security_group_ids = [aws_security_group.shop.id]
  key_name               = "ada"
}

output "address" {
  value = aws_instance.shop.public_ip
}
```

The names in the lines connect the resources. `aws_subnet.shop.id` can be known only after the subnet exists, so OpenTofu finds the order by itself, and creates at the same time what does not depend on each other. The image is not written as a fixed number, because each region has its own and they are replaced every few weeks. `data` asks for the newest one.

And what about the software on the server? The machine comes from the cloud with an ssh key and nothing else. Often a short text for `cloud-init` does the first steps at the first boot (the attribute `user_data`), and Ansible does the rest. OpenTofu can start commands on a server too (`provisioner`), but its own manual advises against it, because such steps are not in the plan. So the usual division is: OpenTofu for what you order, Ansible for what you set up, and a [pipeline](https://github.com/djeada/Linux-Notes/blob/main/notes/ci_cd.md) for your own programs, which change every day.

### Other tools

*Puppet* and *Chef* are older than Ansible and work the other way round. A small program runs on each server, asks a central one every half hour what it should be like, and repairs what is different. So nobody can change something by hand for long, but there is one more service to look after. *Salt* can do both. *CloudFormation* does the work of OpenTofu for Amazon only. With *Pulumi* you write the description in Python or TypeScript instead of a language of its own. *NixOS* goes the furthest. There the whole system is built from one description, and what is not in it does not exist.

Which one matters less than one rule: if there is a description, all changes go through it. A server that is half described and half made by hand is worse than either, because the next run destroys what somebody has repaired in the night. So put the files into Git, let a colleague read a change before it is applied, and let the pipeline run the cheap tests: `ansible-playbook --syntax-check` and `ansible-lint`, `tofu fmt -check` and `tofu validate`, and `--check` or `plan` with the result shown to the reader. *Molecule* starts a container or a virtual machine and tries out a role in it.

And do not begin with everything. One server that you set up only once in your life does not need Ansible, and a page of notes is enough for it. When you make the second one, write the playbook while you do it.

### Exercises

**1.** Take a server or a virtual machine that you have set up by hand, and write a playbook for it, one package or file at a time. After every task run it with `--check --diff`. How do you notice that you are finished, and what can this test not tell you?

<details>
<summary>Answer</summary>

When `--check` reports `changed=0`, everything in the playbook agrees with the server. It says nothing about things that are on the server and not in the playbook. You find these only by running the playbook against a new, empty machine and comparing the two, for example the lists of packages (`apt-mark showmanual`), of enabled services (`systemctl list-unit-files --state=enabled`), and `/etc` with `diff -r`.

</details>

**2.** A task runs `ansible.builtin.shell: curl -s https://example.org/install.sh | bash` and is "changed" in every run. Improve it in two steps.

<details>
<summary>Answer</summary>

First the small one: `args: creates: /usr/local/bin/tool`, so that it runs only if the program is missing. This does not help when a new version should be installed. Better is to say what you want: `ansible.builtin.get_url` with a fixed version in the address, a `checksum:` and `dest:`, or a real package. Then a change of the version is a change of one line in Git, and nobody runs a program from the Internet as root that may be another one tomorrow.

</details>

**3.** Somebody has deleted `shops/north.txt` by hand, and at the same time you have removed `north` from the variable. What does `tofu plan` propose? Think first, then try it.

<details>
<summary>Answer</summary>

Nothing has to be done. Before planning, OpenTofu looks whether the things in its state still exist. It sees that the file is gone, and in the text it is not wanted either. The plan says "No changes". If you had removed only the file, it would create it again.

</details>

**4.** Three servers are written with `count = 3` and have the names `web[0]`, `web[1]` and `web[2]`. You remove the first name from the list from which they are made. What does the plan say, and why is `for_each` better here?

<details>
<summary>Answer</summary>

With `count` the state knows the servers by their number. When the first name disappears, the other two move up. Number 0 should now have the name of number 1, number 1 that of number 2, and number 2 is no longer wanted. The plan changes or replaces two servers and deletes the third, although you wanted to get rid of one. With `for_each` the servers are known by their key, and only the one with the missing key is deleted.

</details>

**5.** A playbook contains this task, which is supposed to block everything that is not allowed. What is wrong with it?

```yaml
- name: Deny all other incoming traffic
  ansible.posix.firewalld:
    zone: public
    state: enabled
    permanent: true
    immediate: true
```

<details>
<summary>Answer</summary>

It does nothing and reports "ok". The module enables or disables something: a service, a port, a rule. Nothing of this kind is named here, so there is nothing to do, and no error either. In fact nothing is needed, because the zone `public` rejects by default what is not allowed (see [Firewall](https://github.com/djeada/Linux-Notes/blob/main/notes/firewall.md)). If you want the packets dropped without an answer, the option is `target: DROP` with `state: present`. The lesson is a general one. "ok" means that the module was content, and not that the server does what the name of the task promises. Test it from outside, for example with `ansible.builtin.wait_for` on a port that should be closed.

</details>
