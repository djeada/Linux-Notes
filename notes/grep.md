## Grep and Regular Expressions

A customer calls the bakery. She ordered this morning, order 1079, and never got a confirmation. Somewhere in the 1264 lines of today's log is the reason. Nobody reads 1264 lines:

```console
$ grep 'order 1079' shop.log
2026-12-27 07:42:39 INFO  order 1079 received, 6 items, 17.50 EUR
2026-12-27 07:42:44 WARN  payment for order 1079: no answer from 10.0.0.12, trying again
2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12
2026-12-27 07:43:14 INFO  order 1079 put on hold, no confirmation sent
```

That is what `grep` does. It reads text line by line and prints the lines that contain what you describe. The description is called a *pattern*, and it can be a plain piece of text, as here, or a *regular expression*, a small language for saying things like "a time between 8:15 and 8:20". This note first shows how to search, then the language, and then where both have their limits. All examples use this log.

The strange name comes from the editor `ed`, where `g/re/p` means "globally find the regular expression and print". Ken Thompson turned the command into a program of its own in the early 1970s, and the original still works:

```console
$ printf 'g/1079 failed/p\n' | ed -s shop.log
2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12
```

### Too much and too little

How many errors were there today?

```console
$ grep -c ERROR shop.log
17
$ grep -c error shop.log
68
$ grep -ci error shop.log
85
```

Three answers to one question. `-c` prints the number of matching lines. Capital and small letters are different, unless you add `-i` (ignore case). To see why the numbers differ so much, let `grep` print only the part that matched (`-o`) and count the variants:

```console
$ grep -io 'error[a-z]*' shop.log | sort | uniq -c
     17 ERROR
     25 Error
     25 error
     43 errors
```

Only 17 lines are real failures. The others are harmless lines that mention errors, such as `0 errors`, and warnings of an oven. Note that `-c` counts lines, not matches. The sensor warnings contain the word twice, but count once. For the number of matches, use `grep -o ... | wc -l`.

A pattern matches anywhere, also inside a longer word. `-w` accepts only whole words and `-x` only whole lines. This matters most with numbers. One of the three payment servers is 10.0.0.1:

```console
$ grep -c '10.0.0.1' shop.log
530
$ grep -cw '10.0.0.1' shop.log
168
```

The first count includes 10.0.0.12 and 10.0.0.17. The dots are a second trap. In a pattern, a dot means "any character". Somebody asks for the orders of 13.50 EUR:

```console
$ grep '13.50' shop.log | tail -3
2026-12-27 13:50:08 DEBUG cache: 643 entries, 1 errors
2026-12-27 13:58:59 INFO  order 1384 received, 6 items, 13.50 EUR
2026-12-27 15:22:49 INFO  order 1457 received, 1 items, 13.50 EUR
$ grep -F '13.50' shop.log | tail -3
2026-12-27 13:44:10 INFO  order 1373 received, 4 items, 13.50 EUR
2026-12-27 13:58:59 INFO  order 1384 received, 6 items, 13.50 EUR
2026-12-27 15:22:49 INFO  order 1457 received, 1 items, 13.50 EUR
```

The first search has also found what the shop did at 13:50 o'clock. `-F` switches the language off and searches for the text exactly as it is. Use it whenever you look for a fixed text with special characters, such as an address, a price or a piece of code.

Sometimes it is easier to say what you do *not* want. `-v` prints the lines that do not match:

```console
$ grep -v INFO shop.log | grep -vc DEBUG
52
$ grep -e ERROR -e WARN shop.log | grep -c 'order'
27
```

`-e` introduces a pattern and can be repeated. A line is printed if any of them matches. For "both of them", in any order, send one `grep` into another. A long list of patterns can be kept in a file, one on each line, and given with `-f`.

### What happened around it?

The line with the error is often not the interesting one. `-B` (before), `-A` (after) and `-C` (context, both) print neighbouring lines too, and `-n` adds line numbers:

```console
$ grep -n -B 2 -A 1 '1079 failed' shop.log
198-2026-12-27 07:42:39 INFO  order 1079 received, 6 items, 17.50 EUR
199-2026-12-27 07:42:44 WARN  payment for order 1079: no answer from 10.0.0.12, trying again
200:2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12
201-2026-12-27 07:43:14 INFO  order 1079 put on hold, no confirmation sent
```

A colon after the number marks the line that matched, a minus sign the lines around it. Now the story is complete. The payment server 10.0.0.12 did not answer, and the order was put on hold without telling the customer. If there are several matches, groups that do not touch are separated by a line `--`.

With `-m 1`, `grep` stops after the first match, and with `--color=auto` it highlights what matched. Many distributions set an alias for the colour, so you may see it without asking.

### Regular expressions

We want all timeouts between 7:40 and 7:49. The times are different, but they have a form in common, and a regular expression describes the form:

```console
$ grep -E '^2026-12-27 07:4[0-9].* ERROR .*timeout' shop.log
2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12
```

Read it piece by piece. Most characters stand for themselves. `^` is the start of the line, `[0-9]` is one digit, and `.*` is any number of any characters, that is, "something".

![Each piece of the pattern and the part of the log line that it matches](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/grep_anatomy.svg)

There are only three kinds of things to learn: what a single character may be, how often it may come, and where it must be.

| | matches | |
| --- | --- | --- |
| `.` | any one character | what |
| `[aeiou]`, `[0-9a-f]` | one character from the set or range | |
| `[^0-9]` | one character that is *not* in the set | |
| `\w`, `\s` | a letter, digit or underscore; white space | |
| `[[:alpha:]]`, `[[:digit:]]`, `[[:upper:]]` | a letter, a digit, a capital | |
| `*` | the thing before it, any number of times, also not at all | how often |
| `+`, `?` | at least once; once or not at all | |
| `{3}`, `{2,}`, `{,5}`, `{3,6}` | exactly 3, at least 2, at most 5, from 3 to 6 times | |
| `^`, `$` | start and end of the line | where |
| `\b`, `\<`, `\>` | edge of a word, its start, its end | |
| `(...)` | makes one thing of several | grouping |
| `a\|b` | either side | |
| `\` | takes the special meaning from the next character | |

The most frequent misunderstanding is the star. In file names, `*` means "anything". In a pattern it means "the thing before it, repeated". So `hello*` matches hell, hello and hellooo, and what the shell calls `*` is `.*` here.

The second is that a pattern has no opinion about the rest of the line. It says what must be there, not that nothing else may be there:

```console
$ printf '%s\n' 12345 hello123 no_digits > words.txt
$ grep '[^0-9]' words.txt
hello123
no_digits
$ grep '^[^0-9]*$' words.txt
no_digits
```

The first pattern asks for one character that is not a digit, anywhere, and `hello123` has five of them. To say "no digit at all", describe the whole line from `^` to `$`. In the same way, `[a-z]{4}` finds four letters inside a longer word, and only `\b[a-z]{4}\b` finds words of four letters:

```console
$ echo 'one tray of rolls, four loaves of dark bread' | grep -oE '\b[a-z]{4}\b'
tray
four
dark
$ echo 'one tray of rolls, four loaves of dark bread' | grep -oE '\b[a-z]{,3}\b'
one
of
of
```

A pattern takes as much as it can get. This is called *greedy*, and it explains many surprises with `-o`:

```console
$ echo '<b>rye</b> and <b>wheat</b>' | grep -o '<b>.*</b>'
<b>rye</b> and <b>wheat</b>
$ echo '<b>rye</b> and <b>wheat</b>' | grep -o '<b>[^<]*</b>'
<b>rye</b>
<b>wheat</b>
```

`.*` ran to the last `</b>` in the line. The cure is to say more exactly what may be in between, here anything but `<`.

Parentheses group. `(abc){2}` is abcabc, and `colou?r|gr[ae]y` finds both spellings of two words. A group also remembers what it matched, and `\1` stands for the same text again. This finds words that were typed twice:

```console
$ echo 'the oven is is hot' | grep -oE '\b(\w+) \1\b'
is is
```

### Two dialects

`grep` without options uses the older dialect, *basic* regular expressions. There, `+`, `?`, `|`, `()` and `{}` are ordinary characters, and the special meaning needs a backslash. In *extended* expressions, `grep -E`, it is the other way round:

```console
$ grep -c 'ERROR|WARN' shop.log
0
$ grep -c 'ERROR\|WARN' shop.log
52
$ grep -cE 'ERROR|WARN' shop.log
52
```

The first one looks for a line with a real bar in it. No message tells you that this is not what you meant. Use `-E` as soon as the pattern has any of these characters. (The commands `egrep` and `fgrep` are old names for `grep -E` and `grep -F`. Some systems, such as AlmaLinux, print a warning when you use them.)

`grep -P` switches to the dialect of Perl, which most programming languages have adopted. It adds shortcuts such as `\d` for a digit, *lazy* repetition `.*?`, which takes as little as possible, and conditions on the surroundings. `\K` means "match everything up to here, but do not print it", which is handy with `-o`:

```console
$ grep -oP 'timeout after .*server \K[0-9.]+' shop.log | sort | uniq -c
      1 10.0.0.1
      4 10.0.0.12
      5 10.0.0.17
```

### Quotes

Put patterns in single quotes. The shell reads the line first, and it has its own ideas about `*`, `$`, `|` and spaces:

```console
$ touch errors-monday.txt
$ grep -c err[a-z]* shop.log
0
$ grep -c 'err[a-z]*' shop.log
68
$ rm errors-monday.txt
$ echo 'use -v for more' | grep -- -v
use -v for more
```

There was a file whose name fits `err[a-z]*`, so the shell put that name in the place of the pattern, and `grep` searched for the text "errors-monday.txt". Yesterday, without that file, the same command worked. The last line shows another special case. A pattern that begins with a minus sign looks like an option, and `--` says that no more options follow (`-e` works too).

### Searching a whole tree

Which file sets the timeout of 30 seconds? `-r` goes through a directory with everything in it:

```console
$ grep -rn 'timeout' shop --include='*.conf' --include='*.py' | sort
shop/config/mail.conf:1:#timeout = 10
shop/config/oven.conf:2:timeout = 5
shop/config/payment.conf:6:timeout = 30
shop/orders.py:1:def pay(order, timeout=30):
$ grep -rl 'timeout' shop | sort
shop/config/mail.conf
shop/config/oven.conf
shop/config/payment.conf
shop/logs/2026-12-27.log
shop/orders.py
$ grep -rL 'server' shop/config | sort
shop/config/mail.conf
shop/config/oven.conf
```

`--include` and `--exclude` choose files by name, and `--exclude-dir=.git` leaves out a directory. The quotes are for the shell again. (`grep` takes the files in the order in which the directory lists them, hence the `sort`.) `-l` prints only the names of files with a match, and `-L` those without any. The file name in front of each line can be switched off with `-h`, and forced with `-H` if there is just one file.

`-r` does not follow symbolic links that it meets on the way, `-R` does. In directories such as `/var/log` or `/proc`, add `2> /dev/null` to hide the files you may not read, or better, use `sudo`. For conditions other than the name, let `find` choose the files. This searches only logs smaller than 1 MB:

```console
$ find shop -name '*.log' -size -1024k -exec grep -Hn '1079 failed' {} +
shop/logs/2026-12-27.log:200:2026-12-27 07:43:14 ERROR payment for order 1079 failed: timeout after 30 s, server 10.0.0.12
```

Old logs are usually compressed. `zgrep` searches `.gz` files directly. And on many systems the logs are not text files at all but in the journal, where `journalctl --grep` takes a pattern (see [Log Files and Journals](https://github.com/djeada/Linux-Notes/blob/main/notes/log_files_and_journals.md)).

One more pattern belongs to daily life: the active lines of a configuration file, without comments and empty lines.

```console
$ grep -Ev '^\s*(#|$)' /etc/ssh/sshd_config
Include /etc/ssh/sshd_config.d/*.conf
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM yes
X11Forwarding yes
PrintMotd no
AcceptEnv LANG LC_* COLORTERM NO_COLOR
Subsystem       sftp    /usr/lib/openssh/sftp-server
ClientAliveInterval 120
```

### Yes or no

In a script you often want no text, only an answer. `grep` ends with status 0 if it found something, 1 if not, and 2 if there was an error. `-q` keeps it quiet and lets it stop at the first match:

```console
$ if grep -q '^ada:' /etc/passwd; then echo "there is a user ada"; fi
there is a user ada
$ grep -q ERROR words.txt; echo "status $?"
status 1
$ grep -q ERROR nowhere.txt; echo "status $?"
grep: nowhere.txt: No such file or directory
status 2
```

The `^` and the colon are important. Without them, the line would also be found for a user `adam`, or because "ada" is part of a home directory. And with `set -e`, a script ends when `grep` finds nothing, even if that is good news. Write `grep ... || true` if both answers are fine.

The famous riddle of `grep` finding itself has to do with the other side of the pipe:

```console
$ ps aux | grep 'sleep [3]00'
$ sleep 300 &
$ ps aux | grep 'sleep [3]00'
ada          766  0.0  0.1   3012  1916 ?        S    09:00   0:00 sleep 300
$ kill %1
```

With the simple pattern `sleep 300` there would always be a result, because the list of processes contains the `grep` command itself. The pattern `sleep [3]00` matches "sleep 300", but not its own text. `pgrep -a sleep` avoids the problem.

### Speed

It is often said that `grep -F` is faster. We searched a log of 250 MB for words that are not in it:

![Time for a file of 250 MB: ordinary patterns need 0.2 to 0.4 seconds, a back reference 16 seconds](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/grep_speed.svg)

For a fixed text there is no difference, because `grep` notices by itself that nothing in the pattern is special. In general, `grep` turns the pattern into a table that says, for each state and each next character, where to go. It looks at each character about once, however complicated the pattern is. The exception is a back reference like `\1`. No such table can remember an arbitrary text, so `grep` has to try possibilities, line by line.

Trying is what `-P` and most programming languages do for *every* pattern, and here lies a real danger. `^(a+)+$` describes a line that consists only of the letter a, in a clumsy way. We give it a line that almost fits, some letters a and an exclamation mark at the end:

![Time against the number of letters: grep -E stays at a few milliseconds, Python doubles its time with every letter](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/grep_backtracking.svg)

There are many ways to split n letters into groups, and with each additional letter there are twice as many. Python tries them all before it says no. `grep -P` gives up at some point with "exceeded PCRE's backtracking limit", and then it does not search the rest of the file either. `grep -E` does not notice that anything was difficult. If a pattern comes from users, or is applied to text from users, prefer a program without backtracking, and avoid a repetition inside a repetition.

### Where grep stops being the right tool

`grep` knows lines, nothing else. "The third column is pending" can be written as a pattern, but awk says it better, see [Sed and Awk](https://github.com/djeada/Linux-Notes/blob/main/notes/sed_and_awk.md). JSON, HTML and program code have a nested structure that no regular expression can follow, so use `jq` or a parser. Things that extend over several lines are out of reach, except with tricks. In files with zero bytes, such as programs, `grep` only says "binary file matches". It says the same about old text files in Latin-1, because their accented letters are not valid UTF-8. `-a` treats all files as text.

For large source trees, `git grep` searches only files under version control, and `ripgrep` (`rg`) uses all processors and skips what `.gitignore` lists. The patterns are nearly the same.

### Exercises

**1.** Extract all IPv4 addresses from `shop.log` and count how often each appears. Would your pattern accept 999.1.1.1?

<details>
<summary>Answer</summary>

```console
$ grep -oE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' shop.log | sort | uniq -c
    168 10.0.0.1
    187 10.0.0.12
    175 10.0.0.17
```

It would. A regular expression sees digits, not numbers, and "at most 255" has to be spelled out as `(25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])` for each part. In a log this is rarely worth it. To check user input, use a library that knows addresses.

</details>

**2.** The file `data.csv` has lines like `1042,rye bread,pending`. Find the lines whose *third* column is `pending`, with `grep` alone.

<details>
<summary>Answer</summary>

Describe what comes before it: two times "anything but commas, and a comma".

```console
$ printf '%s\n' '1042,rye bread,pending' '1043,pending cake,paid' '1044,rolls,pending' > data.csv
$ grep -E '^([^,]*,){2}pending(,|$)' data.csv
1042,rye bread,pending
1044,rolls,pending
```

`awk -F, '$3 == "pending"' data.csv` says the same in a form that you can still read next year. Both fail if a column contains a comma in quotes.

</details>

**3.** Print the lines of `shop.log` in which an oven reports 240 degrees or more. The temperatures have three digits.

<details>
<summary>Answer</summary>

```console
$ grep -cE 'oven [0-9]+: (2[4-9]|[3-9][0-9])[0-9] C' shop.log
7
```

240 or more means: a 2 followed by 4 to 9, or a first digit from 3 to 9, and then any digit. Comparing numbers with patterns is possible but clumsy. `awk '$4 == "oven" && $6 >= 240'` really compares.

</details>

**4.** What does `grep '' file` print, and what does `grep -v '' file` print? What about `grep 'x*' file`?

<details>
<summary>Answer</summary>

The empty pattern is contained in every line, so the first prints everything and the second nothing. `x*` means "any number of x, also none", so it matches every line too. A blank line in a file for `grep -f` is such an empty pattern, and suddenly everything matches.

</details>

**5.** Find the places in `shop/` that still contain a `TODO`, with file name and line number, but do not search the directory `logs`.

<details>
<summary>Answer</summary>

```console
$ grep -rn --exclude-dir=logs TODO shop
shop/orders.py:2:    # TODO: tell the customer when the payment fails
```

</details>
