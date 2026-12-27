## Encryption

Ada has a small bakery, and once a month she sends the wages of her people to Ben, her accountant. The mail passes through computers that belong to neither of them. What can go wrong on the way? Somebody can read the list. Somebody can turn a 1 into a 9. And one day there may be a mail that says "I have a new bank account, Ben", and Ben has not written it.

"Then encrypt it", people say. But these are three different problems, and encryption in the strict sense solves only the first one. The second needs a *hash* with a secret in it, and the third a *signature*. Good tools combine the three, and many accidents come from the belief that one of them does the work of the others. So we first take them apart. Then we put them together with the tools that you will really use: GnuPG for files, certificates for web sites, and LUKS for disks.

### One key for both sides

Here is the list. `openssl` is a toolbox with all the basic operations, and its command `enc` encrypts a file with one key, which it makes from a password:

```console
$ cat pay.txt
Cleo  1200 EUR
Dan   1000 EUR
$ openssl enc -aes-256-cbc -in pay.txt -out pay.enc -pass pass:sourdough
*** WARNING : deprecated key derivation used.
Using -iter or -pbkdf2 would be better.
$ openssl enc -aes-256-cbc -pbkdf2 -in pay.txt -out pay.enc -pass pass:sourdough
$ xxd pay.enc
00000000: 5361 6c74 6564 5f5f df31 fd87 fe8f 7efd  Salted__.1....~.
00000010: e6a2 736b f9c0 c319 8673 e640 1f49 5f3a  ..sk.....s.@.I_:
00000020: cd19 b1e7 6f64 5052 08f2 04ef 52ed 3a22  ....odPR....R.:"
$ openssl enc -d -aes-256-cbc -pbkdf2 -in pay.enc -pass pass:sourdough
Cleo  1200 EUR
Dan   1000 EUR
```

(Without `-pass` it asks for the password. On the command line it is visible in the list of processes and stays in your history, so do this only in examples.) The original is called the *plaintext* and the result the *ciphertext*. AES is the method, or *cipher*, that most of the world uses today. Both directions need the same key, and therefore this kind of encryption is called *symmetric*.

The warning after the first attempt is worth understanding. AES does not want a password but a key of 256 bits, so the program has to calculate one from the other. Whoever has stolen the file will try passwords, millions of them, and for each one he has to do this calculation. It should therefore be slow. Without an option `enc` calculates a single hash. With `-pbkdf2` it does this 10 000 times in a row, which you do not notice and he does. The eight bytes after `Salted__` are the *salt*. They are random and go into the calculation too, so the same password gives a different key each time, and nobody can prepare a table of keys in advance.

But look at what this encryption does not do. We use AES in another mode, CTR, in which it produces a stream of random-looking bytes from the key and combines them with the text by XOR. Many protocols work like this. Then somebody on the way changes one byte, without the key. He only knows how such a list looks:

```console
$ openssl enc -aes-256-ctr -pbkdf2 -in pay.txt -out pay.ctr -pass pass:sourdough
$ python3 - <<'END'
> data = bytearray(open("pay.ctr", "rb").read())
> data[16 + 6] ^= ord("1") ^ ord("9")
> open("pay.ctr", "wb").write(data)
> END
$ openssl enc -d -aes-256-ctr -pbkdf2 -in pay.ctr -pass pass:sourdough
Cleo  9200 EUR
Dan   1000 EUR
```

Cleo now gets 9200 euros, and there is no error. (16 is the length of the salt with its label, and 6 the position of the digit in the line.) The attacker still cannot read the list. He did not have to.

### A fingerprint of the content

A *hash function* turns a file of any size into a short number that depends on every bit of it. The usual one is SHA-256, with 256 bits, written as 64 hexadecimal digits:

```console
$ sha256sum pay.txt
ddd219520af6438faae0ef4bd5a82a9d59ab0147ef2b49418edd3c279e1de56e  pay.txt
$ sed s/1200/9200/ pay.txt | sha256sum
3e10a71f522bf6bdc6054675b97e7497d8fbb7239373706db4ea16adf8f79f3c  -
```

One character is different, and nothing in the result is similar. We tried this 10 000 times with a random text of 100 bytes and changed a single random bit each time. On average half of the 256 bits of the hash flipped, exactly as if somebody had thrown 256 coins:

![Histogram of the number of changed bits, centred on 128 with a spread of 8, together with the curve for throwing 256 coins](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/encryption_avalanche.svg)

There is no way back from the hash to the file, and there is nothing to "decrypt". There is no key. And nobody has ever found two files with the same SHA-256, although there must be some. For the old MD5 and SHA-1 people have found them, so do not use these against anybody who might cheat.

`sha256sum -c` compares files with a list that was made earlier:

```console
$ sha256sum pay.txt > SUMS
$ sha256sum -c SUMS
pay.txt: OK
$ echo "Eve   5000 EUR" >> pay.txt
$ sha256sum -c SUMS
pay.txt: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
$ sed -i '$d' pay.txt
```

Hash a text, not a line: `echo hello | sha256sum` includes the end of the line, `echo -n hello | sha256sum` does not, and the two results have nothing in common.

This finds a broken download. Does it also help against the person who changed the digit? No, because he can calculate the new hash as well and send that. The hash must contain something that he does not have. If both sides share a secret key, they can put it into the hash. This is called a *message authentication code*, and modern ciphers such as AES-GCM and ChaCha20-Poly1305 have one built in. `openssl enc` cannot use them, and this is the reason why it is a good tool to learn from and a bad one for your files. `gpg --symmetric` does it properly. It asks for a passphrase twice, in a window of its own that you do not see here. (We have also written `batch` and `yes` into `~/.gnupg/gpg.conf`. Without these lines `gpg` asks before it overwrites a file and at a few other places.)

```console
$ gpg --symmetric pay.txt
gpg: keybox '/home/ada/.gnupg/pubring.kbx' created
$ gpg --decrypt pay.txt.gpg
gpg: AES256.CFB encrypted data
gpg: encrypted with 1 passphrase
Cleo  1200 EUR
Dan   1000 EUR
$ python3 - <<'END'
> data = bytearray(open("pay.txt.gpg", "rb").read())
> data[-30] ^= 8
> open("bad.gpg", "wb").write(data)
> END
$ gpg --decrypt bad.gpg
gpg: AES256.CFB encrypted data
gpg: encrypted with 1 passphrase
Cleo  1200 EUR
D`n   1000 EUR
gpg: WARNING: encrypted message has been manipulated!
```

It has noticed the change. But look at the order: the damaged text is printed first, and the warning comes at the end, because only then `gpg` has seen everything. So a script must check the exit status before it uses the result.

For a file that only you and people who know the passphrase should read, for example a backup, this is all you need.

### Two keys instead of one

One question is still open. How does Ben learn the passphrase? In a second mail, it would travel the same way as the file. For a long time there was no good answer to this. Kings sent the key with a rider.

The answer is a pair of keys that belong together. What one of them locks, only the other can open, and you cannot calculate the second from the first. Ben gives the first one to everybody and keeps the second for himself. This is called *public key* or *asymmetric* encryption. It sounds impossible, so here it is with small numbers, in the way of RSA. Ben chooses two prime numbers, 61 and 53, and multiplies them: 3233. His public key is this product and the number 17. His private key is 2753. To send him the number 65, Ada calculates 65¹⁷ and keeps the remainder of the division by 3233:

```console
$ python3 -c 'print(pow(65, 17, 3233))'
2790
$ python3 -c 'print(pow(2790, 2753, 3233))'
65
```

Everybody knows 17 and 3233 and may see 2790. To get back you need 2753, and where does it come from? It is the number for which 17 · 2753 = 46 801 leaves the remainder 1 when divided by 60 · 52 = 3120. Ben can calculate this, because he knows 61 − 1 = 60 and 53 − 1 = 52. Everybody else would have to split 3233 into its factors first. With four digits that is easy. With the 925 digits of a real key, nobody knows how to do it in the lifetime of the universe. (Real programs also mix random bytes into the message. Without them, somebody could simply encrypt all likely wages and compare.) Newer methods such as X25519 use points on a curve in place of products of primes. They are just as hard to turn around with keys of only 256 bits.

There is a price. We measured how much one processor core can do per second:

![AES and ChaCha20 encrypt gigabytes per second, RSA decrypts less than one megabyte](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/encryption_speed.svg)

So nobody encrypts a file with a public key. The program invents a random symmetric key for this one file, encrypts the file with it, and locks only this *session key* with the public key of the receiver. Every tool in this note works like this, and so do HTTPS and [SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md):

![The file is encrypted with a random session key, the session key is encrypted with Ben's public key, and Ben opens both in the reverse order](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/encryption_hybrid.svg)

It also explains why a file for ten people is hardly larger than for one. There are ten locked copies of the session key and one encrypted file.

### A key pair with GnuPG

GnuPG, with the command `gpg`, is the common program for this on Linux. (The package is `gnupg` on Debian and `gnupg2` in the Red Hat family, and it is usually there already.) Ada makes a pair of keys:

```console
$ gpg --quick-generate-key 'Ada Baker <ada@bakery.example>'
gpg: /home/ada/.gnupg/trustdb.gpg: trustdb created
gpg: directory '/home/ada/.gnupg/openpgp-revocs.d' created
gpg: revocation certificate stored as '/home/ada/.gnupg/openpgp-revocs.d/D7E8D11D86EE6EE9696741EB9558E0634F10AD12.rev'
$ gpg --list-keys ada
gpg: checking the trustdb
gpg: marginals needed: 3  completes needed: 1  trust model: pgp
gpg: depth: 0  valid:   1  signed:   0  trust: 0-, 0q, 0n, 0m, 0f, 1u
gpg: next trustdb check due at 2029-12-27
pub   ed25519 2026-12-28 [SC] [expires: 2029-12-27]
      D7E8D11D86EE6EE9696741EB9558E0634F10AD12
uid           [ultimate] Ada Baker <ada@bakery.example>
sub   cv25519 2026-12-28 [E]
```

It asks for a passphrase again. This one protects the private key in `~/.gnupg`, in case somebody copies the file. (The directory should be closed for others, mode 700, otherwise `gpg` complains about "unsafe permissions".) `gpg --generate-key` asks for name and address, and `gpg --full-generate-key` also for the type, the size and the end date. The defaults are good.

Two keys were made. `pub` is the main key, for signing (`S`) and for certifying other keys (`C`). `sub` is a *subkey* for encryption (`E`). You may also meet `A`, for logging in somewhere. The long number is the *fingerprint*, the hash of the main key, and it is the real name of this key. "Ada Baker" is only a label that anybody can write on a key of his own.

`gpg --list-secret-keys` shows the private ones, with `sec` in place of `pub`. To give away the public key, export it as text (`--armor`):

```console
$ gpg --armor --export ada > ada.asc
$ head -n 4 ada.asc
-----BEGIN PGP PUBLIC KEY BLOCK-----

mDMEazIlGxYJKwYBBAHaRw8BAQdA/7IS4j2aQqd+ClHAe20nK99joNZKp7dwXaQx
vaBs9Hu0HkFkYSBCYWtlciA8YWRhQGJha2VyeS5leGFtcGxlPoiWBBMWCgA+FiEE
```

Ben has done the same and has sent us his. (He is a second user on our machine, with his own keys.) We import it and try to write to him:

```console
$ gpg --import ben.asc
gpg: key 38448F600DB6924A: public key "Ben Sum <ben@numbers.example>" imported
gpg: Total number processed: 1
gpg:               imported: 1
$ gpg --encrypt -r ben pay.txt
gpg: 8E13AF4685FC15D3: There is no assurance this key belongs to the named user
gpg: pay.txt: encryption failed: Unusable public key
```

`gpg` does not want to use this key, and it is right. The file came by mail. If somebody on the way has replaced it by a key of his own with Ben's name on it, then Ada will encrypt the wages for this person, and all the mathematics will not help her. (With its questions switched on, `gpg` lets you answer that you want to "use this key anyway".) This is the weak point of every system with public keys. The only remedy is to compare the fingerprint in another way, for example on the phone:

```console
$ gpg --fingerprint ben
pub   ed25519 2026-12-28 [SC] [expires: 2029-12-27]
      E90F 8F5E F73F BF6D F3ED  6B93 3844 8F60 0DB6 924A
uid           [ unknown] Ben Sum <ben@numbers.example>
sub   cv25519 2026-12-28 [E]
```

If the digits that Ben reads out are the same, Ada certifies the key, that is, she signs it with her own:

```console
$ fpr=$(gpg --with-colons --fingerprint ben | awk -F: '/^fpr/ { print $10; exit }')
$ gpg --quick-lsign-key $fpr
pub  ed25519/38448F600DB6924A
     created: 2026-12-28  expires: 2029-12-27  usage: SC
     trust: unknown       validity: unknown
 Primary key fingerprint: E90F 8F5E F73F BF6D F3ED  6B93 3844 8F60 0DB6 924A

     Ben Sum <ben@numbers.example>

This key is due to expire on 2029-12-27.

The signature will be marked as non-exportable.
$ gpg --list-keys ben
gpg: checking the trustdb
gpg: marginals needed: 3  completes needed: 1  trust model: pgp
gpg: depth: 0  valid:   1  signed:   1  trust: 0-, 0q, 0n, 0m, 0f, 1u
gpg: depth: 1  valid:   1  signed:   0  trust: 1-, 0q, 0n, 0m, 0f, 0u
gpg: next trustdb check due at 2029-12-27
pub   ed25519 2026-12-28 [SC] [expires: 2029-12-27]
      E90F8F5EF73FBF6DF3ED6B9338448F600DB6924A
uid           [  full  ] Ben Sum <ben@numbers.example>
sub   cv25519 2026-12-28 [E]
```

(The `l` stands for local. This signature stays on her computer. By hand you type the fingerprint, and `gpg` asks once more.) `[full]` means that the key is now considered valid. You will find another recipe on the internet, `gpg --edit-key ben`, then `trust`, then `5`. Do not follow it. It does not say "this is Ben's key" but "I believe everything that Ben says about the keys of others, as if it were me". This is meant for your own keys only.

Now it works:

```console
$ gpg --encrypt -r ben pay.txt
$ ls -l pay.txt*
-rw-rw-r-- 1 ada ada  30 Dec 28 09:00 pay.txt
-rw-rw-r-- 1 ada ada 187 Dec 28 09:00 pay.txt.gpg
$ gpg --decrypt pay.txt.gpg
gpg: encrypted with cv25519 key, ID 8E13AF4685FC15D3, created 2026-12-28
      "Ben Sum <ben@numbers.example>"
gpg: public key decryption failed: No secret key
gpg: decryption failed: No secret key
$ sudo install -o ben -m 600 pay.txt.gpg /home/ben/
$ sudo -iu ben gpg --decrypt pay.txt.gpg
gpg: encrypted with cv25519 key, ID 8E13AF4685FC15D3, created 2026-12-28
      "Ben Sum <ben@numbers.example>"
Cleo  1200 EUR
Dan   1000 EUR
```

Even Ada cannot open the file that she has just made. The session key is locked for Ben and for nobody else. If you want to be able to read your own mails later, add yourself with a second `-r ada`. `-o NAME` chooses the name of the result, and `--armor` makes text that can be pasted into a mail.

### Signatures

Ben can read the list now. But does it come from Ada? Everybody has Ben's public key, so everybody can encrypt a list for him.

The pair of keys also works the other way round. Ada calculates something from the hash of the file with her private key, and everybody can check it with her public key. This is a *signature*. A separate file for it is the most practical form:

```console
$ gpg --detach-sign pay.txt
$ ls -l pay.txt.sig
-rw-rw-r-- 1 ada ada 119 Dec 28 09:00 pay.txt.sig
$ gpg --verify pay.txt.sig pay.txt
gpg: Signature made Mon Dec 28 09:00:16 2026 UTC
gpg:                using EDDSA key D7E8D11D86EE6EE9696741EB9558E0634F10AD12
gpg: Good signature from "Ada Baker <ada@bakery.example>" [ultimate]
$ sed s/1200/9200/ pay.txt | gpg --verify pay.txt.sig -
gpg: Signature made Mon Dec 28 09:00:16 2026 UTC
gpg:                using EDDSA key D7E8D11D86EE6EE9696741EB9558E0634F10AD12
gpg: BAD signature from "Ada Baker <ada@bakery.example>" [ultimate]
```

This is how programs are published: next to `program.tar.gz` there is `program.tar.gz.sig`, or a signed list of hashes. Your [package manager](https://github.com/djeada/Linux-Notes/blob/main/notes/package_managers.md) checks such signatures every time. If you do it by hand for a key that you have only just imported, it looks like this. We ask Ben, who has not compared any fingerprint:

```console
$ sudo install -o ben pay.txt pay.txt.sig /home/ben/
$ sudo -iu ben gpg --import < ada.asc
gpg: key 9558E0634F10AD12: public key "Ada Baker <ada@bakery.example>" imported
gpg: Total number processed: 1
gpg:               imported: 1
$ sudo -iu ben gpg --verify pay.txt.sig pay.txt
gpg: Signature made Mon Dec 28 09:00:16 2026 UTC
gpg:                using EDDSA key D7E8D11D86EE6EE9696741EB9558E0634F10AD12
gpg: checking the trustdb
gpg: marginals needed: 3  completes needed: 1  trust model: pgp
gpg: depth: 0  valid:   1  signed:   0  trust: 0-, 0q, 0n, 0m, 0f, 1u
gpg: next trustdb check due at 2029-12-27
gpg: Good signature from "Ada Baker <ada@bakery.example>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: D7E8 D11D 86EE 6EE9 6967  41EB 9558 E063 4F10 AD12
```

"Good signature" and "WARNING" do not contradict each other. The file and the key fit together. Whose key it is, `gpg` cannot know.

For the wages Ada wants both, secrecy and a signature, and she can have them in one step:

```console
$ gpg --sign --encrypt -r ben -o wages.gpg pay.txt
$ sudo install -o ben -m 600 wages.gpg /home/ben/
$ sudo -iu ben gpg --decrypt wages.gpg
gpg: encrypted with cv25519 key, ID 8E13AF4685FC15D3, created 2026-12-28
      "Ben Sum <ben@numbers.example>"
Cleo  1200 EUR
Dan   1000 EUR
gpg: Signature made Mon Dec 28 09:00:16 2026 UTC
gpg:                using EDDSA key D7E8D11D86EE6EE9696741EB9558E0634F10AD12
gpg: Good signature from "Ada Baker <ada@bakery.example>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: D7E8 D11D 86EE 6EE9 6967  41EB 9558 E063 4F10 AD12
```

There is one trap in the names. `gpg --sign pay.txt` writes a file `pay.txt.gpg` too, and it looks unreadable. But it is only packed and signed, and everybody can open it.

And there is one thing that no signature tells you: that the file is new. Whoever has kept the list of May can send it again in June, and the signature is good. So write the month *into* the file.

### When a key is lost

Two things can happen to a private key. If you lose it, everything that was encrypted for you is gone, for good. If somebody steals it together with the passphrase, he can read these files and sign in your name.

Against the first there is a copy: `gpg --export-secret-keys --armor ada > secret.asc`, on a medium that lies in a drawer. Against the second there is the *revocation certificate*, a signed message that says "do not use this key any more". You need the private key to make one, so `gpg` makes it in advance, together with the key:

```console
$ ls ~/.gnupg
gpg-agent.conf
gpg.conf
openpgp-revocs.d
private-keys-v1.d
pubring.kbx
pubring.kbx~
random_seed
tofu.db
trustdb.gpg
$ ls ~/.gnupg/openpgp-revocs.d
D7E8D11D86EE6EE9696741EB9558E0634F10AD12.rev
$ sed 's/^:---/---/' ~/.gnupg/openpgp-revocs.d/*.rev > revoked.asc
$ sudo -iu ben gpg --import < revoked.asc
gpg: key 9558E0634F10AD12: "Ada Baker <ada@bakery.example>" revocation certificate imported
gpg: Total number processed: 1
gpg:    new key revocations: 1
gpg: marginals needed: 3  completes needed: 1  trust model: pgp
gpg: depth: 0  valid:   1  signed:   0  trust: 0-, 0q, 0n, 0m, 0f, 1u
gpg: next trustdb check due at 2029-12-27
$ sudo -iu ben gpg --verify pay.txt.sig pay.txt
gpg: Signature made Mon Dec 28 09:00:16 2026 UTC
gpg:                using EDDSA key D7E8D11D86EE6EE9696741EB9558E0634F10AD12
gpg: Good signature from "Ada Baker <ada@bakery.example>" [unknown]
gpg: WARNING: This key has been revoked by its owner!
gpg:          This could mean that the signature is forged.
gpg: reason for revocation: No reason specified
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: D7E8 D11D 86EE 6EE9 6967  41EB 9558 E063 4F10 AD12
```

The file in this directory has a colon in front of its first line, so that nobody imports it by accident. We removed it and gave the result to Ben, and his `gpg` warns him from now on. Keep a printed copy, because whoever finds this file can put your key out of use. (`gpg --generate-revocation ada` makes another one.)

There is also an end date. Look at `[expires: ...]` in the list above. After this day nobody can encrypt for the key any more. That is a safety net for keys whose owner has vanished, and not a nuisance, since you can move the date at any time and send out the public key again:

```console
$ fpr=$(gpg --with-colons --fingerprint ada | awk -F: '/^fpr/ { print $10; exit }')
$ gpg --quick-set-expire $fpr 1y
$ gpg --quick-set-expire $fpr 1y '*'
$ gpg --list-keys ada
gpg: checking the trustdb
gpg: marginals needed: 3  completes needed: 1  trust model: pgp
gpg: depth: 0  valid:   1  signed:   1  trust: 0-, 0q, 0n, 0m, 0f, 1u
gpg: depth: 1  valid:   1  signed:   0  trust: 1-, 0q, 0n, 0m, 0f, 0u
gpg: next trustdb check due at 2027-12-28
pub   ed25519 2026-12-28 [SC] [expires: 2027-12-28]
      D7E8D11D86EE6EE9696741EB9558E0634F10AD12
uid           [ultimate] Ada Baker <ada@bakery.example>
sub   cv25519 2026-12-28 [E] [expires: 2027-12-28]
```

(The `*` means all subkeys.) Subkeys have the same purpose, to lose less. You can add one for daily signing with `gpg --quick-add-key $fpr ed25519 sign 1y`, or with `addkey` in `gpg --edit-key`, and keep the main key off the computer. If the laptop is stolen, you revoke the subkeys and make new ones, and your fingerprint, which people have checked, stays the same.

### Where keys and mails travel

Public keys can be published on *key servers*. These commands need the internet and a real address, so we have not run them:

```bash
gpg --keyserver hkps://keys.openpgp.org --send-keys FINGERPRINT
gpg --keyserver hkps://keys.openpgp.org --search-keys ben@numbers.example
gpg --keyserver hkps://keys.openpgp.org --refresh-keys
```

`keys.openpgp.org` at least sends a mail to the address in the key before it shows it. The older servers accept any name from anybody and never delete anything, so a key found there proves nothing. In both cases, compare the fingerprint. `--refresh-keys` fetches new end dates and revocations. It is worth doing now and then, because without it you will never hear that a key was stolen. (Old texts use `pgp.mit.edu`, and its relatives in the "SKS pool". Most of them are gone.)

For mails you do not type all this. Thunderbird has OpenPGP built in, and other programs have it as an addition. Remember that only the content is encrypted. Who writes to whom and when stays visible, and usually the subject too. And if somebody gets your private key in five years, he can read all the mails that he has collected until then. HTTPS, SSH and messengers such as Signal avoid this. They agree on new keys all the time and forget them afterwards, which is called *forward secrecy*. For conversations they are the better choice, and for a file that has to be stored, `gpg`.

If you only want to encrypt files, there is also `age`, which does this one thing, without lists of keys, end dates or signatures:

```console
$ age-keygen -o ada.key
Public key: age1y3akmw2zn2v758mmj5caf6gjegvk92sfcywumjsx9arvmkuheqpqstl2cl
$ age -r $(age-keygen -y ada.key) -o pay.age pay.txt
$ age -d -i ada.key pay.age
Cleo  1200 EUR
Dan   1000 EUR
```

### Certificates

A web shop has thousands of customers, and they cannot all call and compare fingerprints. Here somebody else does the comparing: a *certificate authority* (CA). It checks once that the key belongs to the shop, and signs a statement, "this public key belongs to shop.example, until the end of March". This statement is the *certificate*. Your computer knows the public keys of more than a hundred authorities and believes them.

We can play all the parts. First the authority. It is a key pair, with a certificate that it has signed itself:

```console
$ openssl req -x509 -newkey ed25519 -noenc -keyout ca.key -out ca.crt -days 3650 -subj '/CN=Our Test CA'
-----
```

(`-noenc` stores the private key without a passphrase. Older versions call this `-nodes`.) Now the shop. It makes a key and a *certificate signing request* (CSR), which contains the public key and the name. The private key stays where it is:

```console
$ openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -quiet -out shop.key
$ openssl req -new -key shop.key -subj '/CN=shop.example' -addext 'subjectAltName=DNS:shop.example' -out shop.csr
```

The authority checks that the name really belongs to the person who asks, and signs:

```console
$ openssl x509 -req -in shop.csr -CA ca.crt -CAkey ca.key -days 90 -copy_extensions copy -out shop.crt
Certificate request self-signature ok
subject=CN=shop.example
$ openssl x509 -in shop.crt -noout -subject -issuer -dates -ext subjectAltName
subject=CN=shop.example
issuer=CN=Our Test CA
notBefore=Dec 28 09:00:18 2026 GMT
notAfter=Mar 28 09:00:18 2027 GMT
X509v3 Subject Alternative Name:
    DNS:shop.example
```

The names that count are those under `Subject Alternative Name`. Browsers have not looked at `CN` for years. A small server and a visitor:

```console
$ mkdir www
$ echo "Fresh bread, 2 euros" > www/index.html
$ (cd www; setsid -f openssl s_server -accept 8443 -cert ../shop.crt -key ../shop.key -WWW > /dev/null 2>&1; sleep 1)
$ curl -sS https://shop.example:8443/index.html
curl: (60) SSL certificate problem: unable to get local issuer certificate
More details here: https://curl.se/docs/sslcerts.html

curl failed to verify the legitimacy of the server and therefore could not
establish a secure connection to it. To learn more about this situation and
how to fix it, please visit the webpage mentioned above.
$ curl -sS --cacert ca.crt https://shop.example:8443/index.html
Fresh bread, 2 euros
$ curl -sS --cacert ca.crt https://www.shop.example:8443/index.html
curl: (60) SSL: no alternative certificate subject name matches target hostname 'www.shop.example'
More details here: https://curl.se/docs/sslcerts.html

curl failed to verify the legitimacy of the server and therefore could not
establish a secure connection to it. To learn more about this situation and
how to fix it, please visit the webpage mentioned above.
$ openssl verify -CAfile ca.crt -attime $(date -d 2027-06-01 +%s) shop.crt
CN=shop.example
error 10 at 0 depth lookup: certificate has expired
error shop.crt: verification failed
```

These are the errors that you will meet in practice: an unknown authority, a name that is not in the certificate, and a certificate that has expired (we asked `openssl` how it would see things on the first of June). Do not get used to `curl -k`, which switches the check off. You then have an encrypted connection to you do not know whom.

`openssl s_client` shows what a server sends, and it goes on even if the check fails. `Verify return code` tells you the result:

```console
$ openssl s_client -connect shop.example:8443 -servername shop.example < /dev/null 2>/dev/null | grep -E '^(subject|issuer|Verif)'
subject=CN=shop.example
issuer=CN=Our Test CA
Verification error: unable to verify the first certificate
Verify return code: 21 (unable to verify the first certificate)
$ openssl s_client -connect shop.example:8443 -servername shop.example < /dev/null 2>/dev/null | openssl x509 -noout -enddate
notAfter=Mar 28 09:00:18 2027 GMT
```

`-servername` sends the name that you want, which matters if a server has several sites and you connect to its address. The second command is good for monitoring. `openssl x509 -checkend 604800` answers with its exit status whether the certificate is still good in a week.

If an authority is only for your own computers, install its certificate as a trusted one: on Debian copy it to `/usr/local/share/ca-certificates/NAME.crt` and run `sudo update-ca-certificates`, in the Red Hat family to `/etc/pki/ca-trust/source/anchors/` and run `sudo update-ca-trust`. For a public site take a public authority. Let's Encrypt gives certificates for free, and a program such as `certbot` proves that the name is yours and fetches a new one in time. Do not do it by hand. The permitted lifetime is falling, from 200 days in 2026 to 47 days in 2029.

### A stolen laptop

The file permissions on Ada's laptop help against other users. They do not help when somebody takes out the disk. LUKS encrypts a whole partition, below the filesystem, so that all programs work as before. `luksFormat` makes a new, empty container. Everything that was on `/dev/vdb` is lost:

```console
$ sudo cryptsetup luksFormat -q --pbkdf-memory 262144 /dev/vdb <<< sourdough
$ sudo cryptsetup open /dev/vdb payroll <<< sourdough
$ sudo mkfs.ext4 -q /dev/mapper/payroll
$ sudo mkdir /mnt/payroll
$ sudo mount /dev/mapper/payroll /mnt/payroll
$ sudo cp pay.txt /mnt/payroll/
$ lsblk /dev/vdb
NAME      MAJ:MIN RM  SIZE RO TYPE  MOUNTPOINTS
vdb       254:16   0  256M  0 disk
└─payroll 253:0    0  240M  0 crypt /mnt/payroll
```

(Without `-q` and `<<<`, it warns you and asks for the passphrase in the terminal. Do it like that with a real one. `--pbkdf-memory` is there only because our test machine is small. Leave it out, and we will soon see why.) `open` creates a new device, `/dev/mapper/payroll`. What is written there is encrypted and goes to the disk, and reading goes the other way. Does it work? We search for Cleo in both:

```console
$ sudo sync
$ sudo grep -c 'Cleo  1200' /dev/mapper/payroll
1
$ sudo grep -c 'Cleo  1200' /dev/vdb
0
```

Locking it needs the reverse order. As long as something is mounted, it stays open:

```console
$ sudo cryptsetup close payroll
Device payroll is still in use.
$ sudo umount /mnt/payroll
$ sudo cryptsetup close payroll
```

Your passphrase does not encrypt the disk. When LUKS was set up, it invented a random *volume key* for the data, and the passphrase only encrypts a copy of this key, in a *keyslot* at the beginning of the disk. It is the idea of the session key once more. So a second passphrase, for example for a colleague or for an emergency, takes seconds, no matter how large the disk is:

```console
$ sudo cryptsetup luksAddKey --pbkdf-memory 262144 /dev/vdb <<< $'sourdough\nemergency rye 7'
$ sudo cryptsetup luksDump /dev/vdb | grep -E 'offset: |: luks2|PBKDF|cost|Memory'
        offset: 16777216 [bytes]
  0: luks2
        PBKDF:      argon2id
        Time cost:  7
        Memory:     915406
  1: luks2
        PBKDF:      argon2id
        Time cost:  7
        Memory:     873680
```

![The header with two keyslots, each of which leads from a passphrase to the same volume key, and the data area](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/encryption_luks.svg)

`luksRemoveKey` removes a passphrase, and `luksChangeKey` changes one. The dump also shows how LUKS protects a weak passphrase. `argon2id` needs about two seconds for every attempt, and a lot of memory, which makes it expensive to try many passwords side by side. We have limited it to 256 MB. Without the option a test chooses the values when the passphrase is added, up to 1 GB on a computer with enough memory. A disk that was prepared there can then be impossible to open on a very small machine.

The picture also shows the weak point. If the first megabytes are overwritten, the volume key is gone, and with it all the data, with or without the passphrase:

```console
$ sudo cryptsetup luksHeaderBackup /dev/vdb --header-backup-file header.img
$ sudo cryptsetup luksErase -q /dev/vdb
$ sudo cryptsetup open /dev/vdb payroll <<< sourdough
No usable keyslot is available.
$ sudo cryptsetup luksHeaderRestore -q /dev/vdb --header-backup-file header.img
$ sudo cryptsetup open /dev/vdb payroll <<< sourdough
$ ls /dev/mapper
control
payroll
```

So keep a copy of the header in another place. Turned round, this is a gift: to make a disk unreadable before you sell it, `luksErase` takes a second. (Only if no copy of the header is left anywhere, as you have just seen.)

To open the disk at every start, it gets a line in `/etc/crypttab`, and the filesystem one in [`/etc/fstab`](https://github.com/djeada/Linux-Notes/blob/main/notes/mounting.md):

```text
# /etc/crypttab: name, device, key file (none = ask), options
payroll  UUID=...  none  luks
```

For the system disk itself, tick the box in the installer of your distribution. A server without a keyboard can open a disk with a key file, a random file in place of a passphrase. Lying on the same computer it protects nothing. It can be on a USB stick, or encrypted with `gpg`. Then the open version should never reach a disk. We make it in `/dev/shm`, a directory that exists only in memory, and later it goes straight from `gpg` into `cryptsetup`:

```console
$ head -c 64 /dev/urandom > /dev/shm/disk.key
$ sudo cryptsetup luksAddKey --pbkdf-memory 262144 /dev/vdb /dev/shm/disk.key <<< sourdough
$ gpg --encrypt -r ada -o disk.key.gpg /dev/shm/disk.key
$ rm /dev/shm/disk.key
$ sudo cryptsetup close payroll
$ gpg -qd disk.key.gpg | sudo cryptsetup open /dev/vdb payroll --key-file -
$ ls /dev/mapper
control
payroll
```

(This takes a few seconds, because `cryptsetup` tries one keyslot after the other until the key fits. `--key-slot 2` goes straight to the right one.)

If you do write such a key to a file, do not rely on `shred` to remove it. It overwrites the file in place, and an SSD, a snapshot, a copy-on-write filesystem or a backup may keep the old blocks.

Be clear about what disk encryption does. It protects a computer that is switched *off*. While it runs, the disk is open, and an intruder sees the files as you do. A laptop that only sleeps has the key in its memory. And whoever can touch the unencrypted boot partition may replace the program that asks for your passphrase, which is what Secure Boot tries to prevent.

### Which tool?

| You want to | Use |
| --- | --- |
| see whether a file has arrived intact | `sha256sum -c` |
| know that it comes from a certain person | `gpg --verify`, with a checked fingerprint |
| store a file or backup so that only you can read it | `gpg --symmetric`, `age -p` |
| send a file to somebody | `gpg --sign --encrypt -r` |
| protect a lost laptop or disk | LUKS |
| protect the way to a web site | a certificate |
| protect the way to a server | [SSH](https://github.com/djeada/Linux-Notes/blob/main/notes/ssh_and_scp.md) |
| store passwords of users | none of these, but a slow hash, see [Managing Users](https://github.com/djeada/Linux-Notes/blob/main/notes/managing_users.md) |

In all of them the ciphers are the strong part. What breaks is a passphrase that is easy to guess, a fingerprint that nobody has compared, a key without a copy, or a private key that somebody has put into a shared directory.

### Exercises

**1.** A thief has Ada's encrypted file, and he knows that the password is made of 8 random lower-case letters. Assume that one processor core calculates 8 million SHA-256 hashes per second. How long does he need for all passwords if the key is made with a single hash, with 10 000 rounds, and with a LUKS keyslot that takes 2 seconds?

<details>
<summary>Answer</summary>

There are 26⁸ = 209 billion passwords. With a single hash he needs 209 · 10⁹ / 8 · 10⁶ = 26 000 seconds, about 7 hours. With 10 000 rounds it takes 10 000 times as long, about 8 years. With 2 seconds for each attempt it is 13 000 years. He can use many cores, and he will find the password after half of the time on average. A graphics card calculates simple hashes thousands of times faster, while argon2id also needs a lot of memory for each attempt, which graphics cards do not have. But for a password from a list of the million most common ones, 2 seconds each make only 23 days.

</details>

**2.** You find an old file `wages.gpg` and no longer know for whom it was encrypted. Can you find out without a private key? What does this mean for somebody who watches your mails?

<details>
<summary>Answer</summary>

```console
$ gpg --list-only --list-packets wages.gpg | grep pubkey
:pubkey enc packet: version 3, algo 18, keyid 8E13AF4685FC15D3
$ gpg --list-keys --with-subkey-fingerprint --keyid-format long ben | grep -A 1 sub
sub   cv25519/8E13AF4685FC15D3 2026-12-28 [E]
      B325BB1BE52B3CB9CD9B6C1A8E13AF4685FC15D3
```

The file says which key can open it, so that the receiver knows which one to take. Anybody who watches sees who gets a message. `-R` in place of `-r` leaves this out, and then the receiver has to try all his keys.

</details>

**3.** `curl https://shop.example` works on your laptop, and on an old server it says "unable to get local issuer certificate". The certificate has not expired. What are the likely reasons?

<details>
<summary>Answer</summary>

The server does not know the authority. Either its list of authorities is old (update the package `ca-certificates`), or the web site does not send the whole chain. Most authorities do not sign with their main key but with an *intermediate* one, and the site has to send that certificate along. Browsers often find it by themselves, `curl` does not. `openssl s_client -connect shop.example:443 -servername shop.example -showcerts` shows what is sent. The third suspect for all errors about certificates is the clock.

</details>

**4.** A colleague who knew the passphrase of an encrypted server disk, and was root there, leaves the company. You remove his keyslot. Is he locked out?

<details>
<summary>Answer</summary>

From this header, yes. But as root he could have copied the header, which still contains his keyslot, or the volume key itself. With one of them and the disk he can read everything. If that matters, the disk needs a new volume key, and then every block has to be written again: `cryptsetup reencrypt /dev/vdb`. It works while the disk is in use and takes hours. Have a backup before you start.

</details>

**5.** Encrypt the same file twice with `gpg --symmetric` and the same passphrase, and compare the results. Are they equal? Why would it be bad if they were?

<details>
<summary>Answer</summary>

```console
$ gpg --symmetric -o one.gpg pay.txt
$ gpg --symmetric -o two.gpg pay.txt
$ cmp one.gpg two.gpg | cut -d, -f1
one.gpg two.gpg differ: byte 7
```

They differ, because the salt and the session key are random each time. If they were equal, an observer who cannot read anything would still learn something: that the wages in June are the same as in May.

</details>
