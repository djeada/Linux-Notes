## LDAP: One Address Book for All Computers

The bakery has grown. There are five computers now, and Cleo has an account on each of them. When she changes her password, she does it five times. When she leaves, somebody has to remember five places, and the one that is forgotten stays open.

The way out is to write down people and groups once, in a *directory* on one server, and to let all the other computers ask. LDAP, the Lightweight Directory Access Protocol, is the language in which they ask. Many companies and universities work like this, also where it has another name: Microsoft's Active Directory and FreeIPA speak LDAP too.

A directory is a small database that is made for being read. For every change there are thousands of questions like "what is Cleo's number?". Three things are worth understanding: how entries are named, how you ask for them, and how a question becomes a login. We try them with OpenLDAP. The directory is on the machine `server`, and we sit at the computer `lab`.

### A tree of entries

Somebody has already put a few people into the directory. We ask for one of them:

```console
$ ldapsearch -x -LLL -H ldap://server -b "dc=bakery,dc=example" "(uid=cleo)"
dn: uid=cleo,ou=people,dc=bakery,dc=example
objectClass: inetOrgPerson
objectClass: posixAccount
uid: cleo
cn: Cleo Rye
sn: Rye
mail: cleo@bakery.example
telephoneNumber: +49 30 555 0142
uidNumber: 5001
gidNumber: 5000
homeDirectory: /home/cleo
loginShell: /bin/bash
```

`-H` is the server, `-x` a simple login, here without any name, and `-LLL` leaves out the comments. (`-b` and the last word follow in a moment.) What comes back is an *entry*, and each line of it is an *attribute* with a value. The first line, `dn`, is the *distinguished name*. It is the address of the entry, and no other entry has the same.

Read it from right to left, like the address on a letter, or like a path turned round. `dc=example` and `dc=bakery` are made from the domain `bakery.example`. In it is a branch for people, and in this branch is Cleo:

![The tree of the bakery: dc=bakery,dc=example with the branches ou=people and ou=groups and their entries](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/ldap_tree.svg)

`dc` stands for *domain component*, `ou` for *organizational unit*, `uid` for *user id* and `cn` for *common name*. They are ordinary attributes. The part before the first comma is the name within the branch, and by custom you take `uid` for people and `cn` for groups.

Which attributes an entry may have is not left to chance. The line `objectClass` says what kind of thing it is, and the *schema* of the server says what this kind must have and may have. An `inetOrgPerson` must have `cn` and `sn`, the surname, and may have `mail`, `telephoneNumber` and many more. A `posixAccount` must have what Linux needs for an account: `uid`, `uidNumber`, `gidNumber` and `homeDirectory`. One entry can be both at the same time, and Cleo is.

### Asking

The server and the top of the tree are the same in every command, so we write them into a file:

```console
$ cat > ~/.ldaprc <<'EOF'
> URI  ldap://server
> BASE dc=bakery,dc=example
> EOF
```

(For all users of a computer the file is `/etc/ldap/ldap.conf`, on RHEL `/etc/openldap/ldap.conf`.) A search has three parts. The *base* is the point in the tree from which on you search, and `-b` sets another one than the file. The *filter* in parentheses says which entries you want. After it you can name the attributes that you want to see:

```console
$ ldapsearch -x -LLL "(uid=c*)" cn telephoneNumber
dn: uid=cleo,ou=people,dc=bakery,dc=example
cn: Cleo Rye
telephoneNumber: +49 30 555 0142
$ ldapsearch -x -LLL "(&(objectClass=person)(!(telephoneNumber=*)))" cn
dn: uid=ben,ou=people,dc=bakery,dc=example
cn: Ben Flour
$ ldapsearch -x -LLL -b "ou=groups,dc=bakery,dc=example" "(memberUid=cleo)" cn gidNumber
dn: cn=bakers,ou=groups,dc=bakery,dc=example
cn: bakers
gidNumber: 5010
```

`*` stands for any text, and alone it means "has this attribute at all". The odd thing is that the operator stands in front of the parts that it joins:

| Filter | Finds |
| --- | --- |
| `(uid=cleo)` | the entry with exactly this value |
| `(mail=*)` | everything with a mail address |
| `(uidNumber>=5000)` | numbers from 5000 on |
| `(&(objectClass=person)(mail=*))` | both must be true |
| `(\|(uid=ben)(uid=cleo))` | one of them is enough |
| `(!(uid=ben))` | everything else |

Many programs that "support LDAP", from the wiki to the printer, want exactly these things in their settings: a server, a base and a filter. Try them with `ldapsearch` first, and you see what the program will see.

A search that finds nothing is not an error for LDAP. A base that does not exist is one. The difference is worth a look, because both feel like "it does not work":

```console
$ ldapsearch -x "(uid=nobody)" | tail -n 4
search: 2
result: 0 Success

# numResponses: 1
$ ldapsearch -x -b "dc=wrong,dc=example" "(uid=cleo)" | grep result
# search result
result: 32 No such object
```

### Changing something

Dan starts work at the counter. New entries are written in *LDIF*, a text format that looks like the answers above. To write into the directory, we have to log in to it, and the administrator of the directory is an entry too, with a name and a password:

```console
$ cat > dan.ldif <<'EOF'
> dn: uid=dan,ou=people,dc=bakery,dc=example
> objectClass: inetOrgPerson
> uid: dan
> cn: Dan Oat
> EOF
$ (umask 077; echo -n sourdough > ~/.adminpw)
$ admin="-x -D cn=admin,dc=bakery,dc=example -y $HOME/.adminpw"
$ ldapadd $admin -f dan.ldif
ldap_add: Object class violation (65)
        additional info: object class 'inetOrgPerson' requires attribute 'sn'
adding new entry "uid=dan,ou=people,dc=bakery,dc=example"
```

(`-D` is the name with which we log in. `-y` reads the password from a file, which must not end with a new line, hence `echo -n`. When you work by hand, take `-W`, and it asks you.)

The server refuses, and the message says why. ("adding new entry" only means that it was tried.) A person needs a surname. This is the schema at work, and it protects you from entries that no program can use later. We add the line:

```console
$ echo "sn: Oat" >> dan.ldif
$ ldapadd $admin -f dan.ldif
adding new entry "uid=dan,ou=people,dc=bakery,dc=example"
```

A change is written in LDIF as well. It names the entry, and says what to do with it:

```console
$ cat <<'EOF' | ldapmodify $admin
> dn: uid=dan,ou=people,dc=bakery,dc=example
> changetype: modify
> add: mail
> mail: dan@bakery.example
> -
> replace: cn
> cn: Daniel Oat
> EOF
modifying entry "uid=dan,ou=people,dc=bakery,dc=example"
$ ldapsearch -x -LLL "(uid=dan)"
dn: uid=dan,ou=people,dc=bakery,dc=example
objectClass: inetOrgPerson
uid: dan
sn: Oat
mail: dan@bakery.example
cn: Daniel Oat
```

The line with `-` stands between two changes of the same entry. `delete: mail` takes an attribute away, and `ldapdelete` followed by a name removes a whole entry. There is no undo, and no question whether you are sure.

### A login is a question too

How does another computer find out whether Cleo typed the right password? It does not fetch the password and compare. It tries to log in to the directory with her name, and looks whether that works. In LDAP this login is called *bind*. We give Cleo a password and try it with `ldapwhoami`, which does nothing but bind:

```console
$ cleo="uid=cleo,ou=people,dc=bakery,dc=example"
$ ldappasswd $admin -s rye-bread-1 "$cleo"
$ ldapwhoami -x -D "$cleo" -w rye-bread-1
dn:uid=cleo,ou=people,dc=bakery,dc=example
$ ldapwhoami -x -D "$cleo" -w rye-bread-2
ldap_bind: Invalid credentials (49)
$ ldapwhoami -x -D "uid=clara,ou=people,dc=bakery,dc=example" -w rye-bread-1
ldap_bind: Invalid credentials (49)
```

There is no Clara, but the server gives the same answer as for a wrong password. Otherwise somebody could find out by trying who works here.

What the server stores is a hash, as in `/etc/shadow` (why, is in [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md)). The administrator can see it. Without a login the attribute is simply missing from the answer, and so it is when Ben asks for the entry of Cleo:

```console
$ ldapsearch $admin -LLL "(uid=cleo)" userPassword | sed -n 's/^userPassword:: //p' | base64 -d; echo
{SSHA}ioqDfsFcOJ6Mzhg5tHIVLq1zejKbKTXs
$ ldapsearch -x -D "uid=ben,ou=people,dc=bakery,dc=example" -w wheat-bun-2 -LLL "(uid=cleo)" cn userPassword
dn: uid=cleo,ou=people,dc=bakery,dc=example
cn: Cleo Rye
```

`{SSHA}` is SHA-1 with a salt. It is the default of OpenLDAP for historical reasons and much too fast to calculate, so a stolen copy of the directory is easy to attack. OpenLDAP has a module for argon2, which is the better choice for a new directory.

Who may see and change what is decided by the rules of the server:

```console
server$ sudo ldapsearch -Q -LLL -Y EXTERNAL -H ldapi:/// -b cn=config "(olcDatabase={1}mdb)" olcAccess
dn: olcDatabase={1}mdb,cn=config
olcAccess: {0}to attrs=userPassword by self write by anonymous auth by * none
olcAccess: {1}to attrs=shadowLastChange by self write by * read
olcAccess: {2}to * by * read
```

This is an unusual sight at first. OpenLDAP keeps its own settings in a directory too, with the base `cn=config`, and root on the server may read it through a local socket (`ldapi:///`). The first rule that fits a request counts. A user may write his own password (`self`), somebody who is not logged in may use it for a login (`auth`) and nobody can read it. But look at the last rule. Everybody may read everything else, without any login. For the names and telephone numbers of the staff, this is a decision that you should make and not Debian. `by users read` instead of `by * read` asks for a login first.

### The password on the way

A simple login sends the password as it is. We listen while Cleo logs in, as every machine on the way could do:

```console
$ sudo timeout 4 tcpdump -i any -l -A port 389 > login.txt 2> /dev/null &
$ sleep 2; ldapwhoami -x -D "$cleo" -w rye-bread-1
dn:uid=cleo,ou=people,dc=bakery,dc=example
$ wait; grep -o 'uid=cleo.*' login.txt | head -n 1
uid=cleo,ou=people,dc=bakery,dc=example..rye-bread-1
```

So a directory needs TLS before the first real password goes through it. The server gets a key and a certificate, made as in [Encryption](https://github.com/djeada/Linux-Notes/blob/main/notes/encryption.md). The bakery has its own authority for this, which signed a certificate for the name `server`:

```console
server$ cat <<'EOF' | sudo ldapmodify -Q -Y EXTERNAL -H ldapi:///
> dn: cn=config
> changetype: modify
> add: olcTLSCertificateFile
> olcTLSCertificateFile: /etc/ldap/tls/server.crt
> -
> add: olcTLSCertificateKeyFile
> olcTLSCertificateKeyFile: /etc/ldap/tls/server.key
> EOF
modifying entry "cn=config"
$ ldapwhoami -x -ZZ
ldap_start_tls: Connect error (-11)
        additional info: error:0A000086:SSL routines::certificate verify failed (unable to get local issuer certificate)
```

With `-Z` the connection starts on the normal port 389, and both sides switch to TLS before anything secret is said. This is called *StartTLS*. The second `Z` means that we insist on it. It fails, because our computer does not know the authority of the bakery. The advice that you find for this message is `TLS_REQCERT never`. Then the error is gone, and with it the protection: the connection is encrypted, but nobody checks with whom. The repair is to make the authority known:

```console
$ sudo cp ca.crt /usr/local/share/ca-certificates/bakery.crt
$ sudo update-ca-certificates 2> /dev/null | tail -n 3
1 added, 0 removed; done.
Running hooks in /etc/ca-certificates/update.d...
done.
$ ldapwhoami -x -ZZ -D "$cleo" -w rye-bread-1
dn:uid=cleo,ou=people,dc=bakery,dc=example
```

(On RHEL the directory is `/etc/pki/ca-trust/source/anchors` and the command `update-ca-trust`.) There is a second way, *LDAPS*, which uses TLS from the first byte on and has a port of its own, 636. Both are equally safe if the client insists. LDAPS is easier to get right, because on port 636 nothing unencrypted is possible. On Debian you switch it on in the list of addresses:

```console
server$ sudo sed -i 's|^SLAPD_SERVICES=.*|SLAPD_SERVICES="ldap:/// ldaps:/// ldapi:///"|' /etc/default/slapd
server$ sudo systemctl restart slapd
$ ldapwhoami -x -H ldaps://server
anonymous
```

### From an entry to an account

Up to now the directory is a nice telephone book, and Linux knows nothing about it. On the computer `lab` the program `sssd` builds the bridge. It asks the directory, keeps the answers for a while and passes them on:

```console
$ getent passwd cleo
$ cat <<'EOF' | sudo tee /etc/sssd/sssd.conf > /dev/null
> [sssd]
> services = nss, pam
> domains = bakery
> 
> [domain/bakery]
> id_provider = ldap
> auth_provider = ldap
> ldap_uri = ldap://server
> ldap_search_base = dc=bakery,dc=example
> ldap_id_use_start_tls = true
> cache_credentials = true
> EOF
$ sudo chmod 600 /etc/sssd/sssd.conf
$ sudo systemctl restart sssd
$ getent passwd cleo
cleo:*:5001:5000:Cleo Rye:/home/cleo:/bin/bash
$ id cleo
uid=5001(cleo) gid=5000(staff) groups=5000(staff),5010(bakers)
```

Cleo has an account, and `/etc/passwd` does not contain her. `getent` is the right command to look for her, because it asks all places that are listed in `/etc/nsswitch.conf`, as `ls`, `id` and the login do:

```console
$ grep -E '^(passwd|group)' /etc/nsswitch.conf
passwd:         files sss
group:          files sss
$ grep -c cleo /etc/passwd
0
```

First the local files (`files`), then `sss`. So a local account wins against one of the same name in the directory, and root can log in when the directory is down. Keep it like this.

For the password a second system is responsible, *PAM*. The packages of Debian have put `sssd` into it, so Cleo can log in at once. She would type `su - cleo` and her password. We pass the password through a pipe here, only to show the result:

```console
$ echo rye-bread-1 | su - cleo -c pwd
Password: su: warning: cannot change directory to /home/cleo: No such file or directory
/home/ada
$ sudo pam-auth-update --enable mkhomedir 2> /dev/null
$ echo rye-bread-1 | su - cleo -c pwd
Password: /home/cleo
```

At the first attempt she has no home directory, because nobody has made one on this computer. The PAM module `mkhomedir` makes it at the first login. (On RHEL one command does all of this: `authselect select sssd with-mkhomedir`, with the service `oddjobd`.)

And Dan? He is in the directory, but this is not enough:

```console
$ id dan
id: ‘dan’: no such user
$ cat <<'EOF' | ldapmodify $admin
> dn: uid=dan,ou=people,dc=bakery,dc=example
> changetype: modify
> add: objectClass
> objectClass: posixAccount
> -
> add: uidNumber
> uidNumber: 5003
> -
> add: gidNumber
> gidNumber: 5000
> -
> add: homeDirectory
> homeDirectory: /home/dan
> -
> add: loginShell
> loginShell: /bin/bash
> EOF
modifying entry "uid=dan,ou=people,dc=bakery,dc=example"
$ sudo sss_cache -E
$ id dan
uid=5003(dan) gid=5000(staff) groups=5000(staff)
```

Dan was a person and not an account. The class `posixAccount` with its numbers makes the difference. `sss_cache -E` says that the stored answers are old. Without it, a change in the directory can take up to an hour and a half to be seen, and many a "LDAP does not work" is only this cache.

You have to choose the numbers yourself, and each one must be unique. If two people have the same `uidNumber`, they are the same person for the kernel. Take a range far from that of the local accounts, which start at 1000. Once files are written, never change a number, because on the disk the files belong to the number and not to the name.

### When the server is away

A central directory is a single point on which everything depends. We switch it off and look:

```console
server$ sudo systemctl stop slapd
$ ldapwhoami -x
ldap_sasl_bind(SIMPLE): Can't contact LDAP server (-1)
$ echo rye-bread-1 | su - cleo -c id
Password: uid=5001(cleo) gid=5000(staff) groups=5000(staff),5010(bakers)
$ id ben
id: ‘ben’: no such user
```

Cleo can still log in. `sssd` has kept her entry, and because of `cache_credentials` also a hash of her password from the last successful login. This is what makes laptops possible. Ben was never seen on this computer, so there is nothing to keep, and he does not exist today.

For a real installation a second server is needed. OpenLDAP copies all changes to it by itself (the setting is called `syncrepl`), and the clients get both names: `ldap_uri = ldap://server, ldap://server2`. A copy on a second server is not a backup, because a deleted branch is deleted there a moment later. The backup is a text file:

```console
server$ sudo systemctl start slapd
server$ sudo slapcat | grep -c '^dn:'
8
server$ sudo slapcat | sed -n '/^dn: uid=ben/,/^$/p' | head -n 5
dn: uid=ben,ou=people,dc=bakery,dc=example
objectClass: inetOrgPerson
objectClass: posixAccount
uid: ben
cn: Ben Flour
```

`slapcat` writes the whole directory as LDIF, also while the server is running, and `slapcat -n 0` writes the settings. `slapadd` reads both back into an empty, stopped server. The file contains the hashes of all passwords, so treat it like `/etc/shadow`.

### Who may log in here?

Everybody in the directory can now log in on every computer that uses it. Mostly this is too much. The computer in the bakehouse is for bakers:

```console
$ printf 'access_provider = simple\nsimple_allow_groups = bakers\n' | sudo tee -a /etc/sssd/sssd.conf
access_provider = simple
simple_allow_groups = bakers
$ sudo systemctl restart sssd
$ id ben
uid=5002(ben) gid=5000(staff) groups=5000(staff)
$ echo wheat-bun-2 | su - ben -c id
Password: su: Permission denied
$ echo rye-bread-1 | su - cleo -c id
Password: uid=5001(cleo) gid=5000(staff) groups=5000(staff),5010(bakers)
```

Ben exists and his password is right, but he may not come in. Existing, proving who you are, and being allowed to enter are three different questions, and when a login fails, you want to know which one was answered with no. `id` tests the first, `ldapwhoami` with his name the second, and the log of `sssd` tells about the third.

For the group we used a `posixGroup`, which lists login names in `memberUid`. Many applications look for the other kind, `groupOfNames`, which lists whole distinguished names in `member`. The filter `(member=uid=cleo,ou=people,dc=bakery,dc=example)` finds only groups of this second kind. If a program says that Cleo is in no group, compare what it asks for with what you have.

### When there are many people

With a handful of entries every search is fast. With many thousands it depends on the attribute. Without an index the server has to look at each entry. An index is a sorted list for one attribute, like the one at the end of a book. Debian makes indexes for `uid`, `cn`, `uidNumber` and `memberUid`, but not for `mail`. If a program logs people in by their mail address, add one:

```console
server$ cat <<'EOF' | sudo ldapmodify -Q -Y EXTERNAL -H ldapi:///
> dn: olcDatabase={1}mdb,cn=config
> changetype: modify
> add: olcDbIndex
> olcDbIndex: mail eq
> EOF
modifying entry "olcDatabase={1}mdb,cn=config"
```

`eq` helps for exact values. A filter with a star at the beginning, such as `(mail=*rye*)`, needs the type `sub`.

There is also a limit. The server gives at most 500 entries for one search and then stops with `Size limit exceeded (4)`. If a program shows exactly 500 of your 700 people, this is the reason. Many programs ask in pages, as `ldapsearch -E pr=100/noprompt` does, but by default the pages together stop at 500 as well. The setting `olcSizeLimit: size.soft=500 size.hard=unlimited` in `olcDatabase={-1}frontend,cn=config` opens the way for them.

### Finding the fault

LDAP answers with numbers, and a few of them explain most problems:

| Answer | What it means |
| --- | --- |
| `Can't contact LDAP server (-1)` | nobody answers: wrong name or port, firewall, server stopped, or TLS failed at once |
| `Connect error (-11)` | with `-ZZ`: the certificate was not accepted |
| `No such object (32)` | the server answers, but the base does not exist |
| `Invalid credentials (49)` | wrong password, or a wrong name after `-D` |
| `Insufficient access (50)` | the login was right, but the rules forbid it |
| `Object class violation (65)` | the schema: an attribute is missing or not allowed |
| `Already exists (68)` | there is an entry with this name |

If somebody cannot log in, go from the server towards the user. Does `ldapwhoami -x -ZZ` reach the server? Does `ldapsearch` find the entry, with `posixAccount`? Does `ldapwhoami` with his name accept the password? Does `getent passwd` find him on the computer? Each step needs the one before, so the first that fails is the place to look. For the last steps `sssd` can tell what it did:

```console
$ sudo sssctl user-checks ben | grep acct_mgmt:
pam_acct_mgmt: Permission denied

PAM Environment:
 - no env -
$ sudo sssctl domain-status bakery | head -n 5
Online status: Online

Active servers:
LDAP: server
```

### Which server?

We used OpenLDAP because it shows the protocol without much around it. It is a good choice for an address book or for a few applications. You build the rest yourself: replication, a web page for the users, and rules for passwords. (The module `ppolicy` can ask for a minimal length and lock an account after some wrong passwords. The right password then gives the same error 49 as a wrong one. Remember this when somebody swears that he typed it correctly, and remember that anybody can lock out a colleague in this way.) RHEL and its relatives do not contain the server any more since version 8, only the client tools.

If the goal is logins for many Linux computers, look at FreeIPA first. It joins a directory with Kerberos, which means one login for all services without sending the password, with its own certificate authority, rules for `sudo` and SSH keys, and a web page. In a company that already has Active Directory, the Linux computers can simply join it. Then `sssd` does the same work as here, and `realm join` writes its settings.

And for two or three computers a directory is too much. Accounts made by the same script on each of them are easier to understand, and nothing stops when one of them is off.

### Exercises

**1.** Write a filter for all people who have an account but no telephone number, and show only their names.

<details>
<summary>Answer</summary>

```console
$ ldapsearch -x -LLL "(&(objectClass=posixAccount)(!(telephoneNumber=*)))" cn
dn: uid=ben,ou=people,dc=bakery,dc=example
cn: Ben Flour

dn: uid=dan,ou=people,dc=bakery,dc=example
cn: Daniel Oat
```

</details>

**2.** What happens if you delete `ou=people,dc=bakery,dc=example` with one command? Think first, then read the answer. (Do not try it on a directory that somebody needs.)

<details>
<summary>Answer</summary>

```console
$ ldapdelete $admin "ou=people,dc=bakery,dc=example"
ldap_delete: Operation not allowed on non-leaf (66)
        additional info: subordinate objects must be deleted first
```

The server refuses, because there are still entries below, as `rmdir` refuses a directory that is not empty. `ldapdelete -r` would delete them all, like `rm -r`.

</details>

**3.** Eve is allowed to write into the directory. She makes an entry for herself with `uidNumber: 0`. Is she root on all computers now?

<details>
<summary>Answer</summary>

```console
$ sed -e 's/dan/eve/; s/Dan Oat/Eve/' dan.ldif > eve.ldif
$ printf '%s\n' 'objectClass: posixAccount' 'uidNumber: 0' 'gidNumber: 5000' 'homeDirectory: /root' >> eve.ldif
$ ldapadd $admin -f eve.ldif
adding new entry "uid=eve,ou=people,dc=bakery,dc=example"
$ id eve
id: ‘eve’: no such user
```

Not with `sssd`, which ignores the number 0. But she has other ways. She can add herself to a group that may use `sudo`, or give a new password to somebody who may. Who can write into the directory has power over all computers, so protect the password of the administrator like that of root.

</details>

**4.** Cleo leaves the bakery, and you delete her entry. Name three things that remain.

<details>
<summary>Answer</summary>

Sessions and programs that are already running go on. Computers without a connection still know her from the cache and let her in. Her name stays in `memberUid` of the groups, because nothing connects it with the entry, and if a new Cleo comes, she inherits the rights. Her files stay too. They belong to the number 5001 now, so do not give this number to anybody else. For the first days it is better to keep the entry and to take away the password and the shell.

</details>

**5.** `ldapsearch` finds Ben at once, but `id ben` says "no such user". Name four possible reasons.

<details>
<summary>Answer</summary>

The entry has no `posixAccount` or no `uidNumber`. `sssd` still has the old answer in its cache (`sudo sss_cache -E`). `sssd` does not run or searches with another base. Or it does not accept the certificate of the server, while your `ldapsearch` without `-ZZ` does not ask for one. The last one is easy to miss, so test with `ldapsearch -ZZ`.

</details>
