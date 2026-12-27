## Sed and Awk

The bakery writes its orders into a text file:

```console
$ cat orders.txt
date       customer item  number price
2026-12-21 Ben      rye        2  3.80
2026-12-21 Mia      wheat      1  2.90
2026-12-22 Ben      rolls     12  0.45
2026-12-22 Zoe      rye        1  3.80
2026-12-23 Mia      cake       1 24.00
2026-12-24 Ben      cake       2 24.00
2026-12-24 Zoe      rolls     30  0.45
```

Two requests arrive. The miller now delivers spelt instead of rye, so `rye` has to become `spelt`, here and in forty similar files. And the owner would like to know how much each customer has spent. An editor could do the first, and a spreadsheet the second, but both need a human who clicks. `sed` and `awk` do such work on the command line, and so also in scripts, at night, and for files with millions of lines.

Both read a text line by line and do something with each line. `sed`, the *stream editor*, changes text. `awk` splits each line into columns and calculates. Both come from Bell Labs in the 1970s. `sed` was written by Lee McMahon, and `awk` has its name from Alfred Aho, Peter Weinberger and Brian Kernighan.

### Sed: change every line

```console
$ sed 's/rye/spelt/' orders.txt
date       customer item  number price
2026-12-21 Ben      spelt        2  3.80
2026-12-21 Mia      wheat      1  2.90
2026-12-22 Ben      rolls     12  0.45
2026-12-22 Zoe      spelt        1  3.80
2026-12-23 Mia      cake       1 24.00
2026-12-24 Ben      cake       2 24.00
2026-12-24 Zoe      rolls     30  0.45
$ grep -c rye orders.txt
2
```

The file itself is unchanged, as `grep` shows. `sed` prints the edited text, and you can look at it before you decide to keep it.

It works in a fixed cycle. It reads a line into its working memory, called the *pattern space*, runs all commands on it, prints what is left, and goes on with the next line. Several commands are separated by a semicolon:

![Four lines pass through the script s/rye/spelt/ and /Mia/d; the line of Mia is deleted before it can be printed](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/sed_awk_cycle.svg)

The command `s/old/new/` (substitute) is the one you will use most. It replaces the *first* match in each line. Letters after the last slash change that: `g` replaces all matches, a number only that one, and `I` ignores case.

```console
$ echo 'rye rolls and Rye bread and rye flour' | sed 's/rye/spelt/'
spelt rolls and Rye bread and rye flour
$ echo 'rye rolls and Rye bread and rye flour' | sed 's/rye/spelt/gI'
spelt rolls and spelt bread and spelt flour
$ echo 'concatenate cat' | sed 's/cat/dog/g; s/dog$/bird/'
condogenate bird
```

The last example is a warning. `sed` looks for characters, not for words, so `concatenate` was changed too. With `\bcat\b` only the whole word fits. The left side is a regular expression, in the same dialects as in [grep](https://github.com/djeada/Linux-Notes/blob/main/notes/grep.md), and here too `-E` chooses the extended one.

On the right side, `&` stands for what was matched, and `\1`, `\2` for what the first and second pair of parentheses matched. This hides all but the last digits of a phone number, and turns a date around:

```console
$ sed -nE 's/[0-9]{3}-[0-9]{3}-([0-9]{4})/xxx-xxx-\1/p' shop.conf
phone = xxx-xxx-1234
$ echo 2026-12-24 | sed -E 's/(.*)-(.*)-(.*)/\3.\2.\1/'
24.12.2026
$ echo 'open 6:00' | sed -E 's/[0-9:]+/<&>/'
open <6:00>
```

If you need a real `&` or a backslash there, write `\&` or `\\`. And if the text is full of slashes, take another character as the delimiter. `sed` accepts whatever follows the `s`:

```console
$ sed 's|/usr/local|/opt|' shop.conf | head -3
# settings of the shop
data = /opt/shop/data
logs = /opt/shop/logs
```

Always put the script in single quotes, so that the shell does not touch `$`, `*` or `\`. To use a shell variable you need double quotes, `sed "s/rye/$new/"`, and this breaks as soon as the variable contains a slash or an `&`.

### Sed: choose lines

In front of a command you can write an *address*, which says for which lines it is meant. It can be a number, `$` for the last line, or a pattern, and two of them with a comma make a range:

```console
$ sed '1d; /Ben/d' orders.txt
2026-12-21 Mia      wheat      1  2.90
2026-12-22 Zoe      rye        1  3.80
2026-12-23 Mia      cake       1 24.00
2026-12-24 Zoe      rolls     30  0.45
$ sed -n '2,3p' orders.txt
2026-12-21 Ben      rye        2  3.80
2026-12-21 Mia      wheat      1  2.90
$ sed -n '/begin hours/,/end hours/p' shop.conf
# begin hours
open  = 6:00
close = 18:00
# end hours
```

`d` deletes the line, and `p` prints it. As `sed` prints every line anyway, `p` alone would show lines twice. Therefore it usually comes with `-n`, which switches the automatic printing off. The phone number above was printed in this way, with `-n` and a `p` at the end of the `s` command, which prints only lines in which something was replaced.

An exclamation mark reverses an address, so `sed '/Ben/!d'` keeps only Ben. Addresses work with all commands, for example `/^close/s/18/20/` replaces only in lines that start with `close`. These are the others that are worth knowing:

| | does | example |
| --- | --- | --- |
| `i\`, `a\` | insert a line before, append one after | `1i\# do not edit` |
| `c\` | change the whole line | `/^phone/c\phone = none` |
| `y` | replace character by character, like `tr` | `y/abc/ABC/` |
| `=` | print the line number | `$=` counts lines |
| `q` | quit | `20q` shows 20 lines and stops reading |

```console
$ sed '1i\# do not edit
> /^$/d; /^#/d; /^close/a\break = 12:00' shop.conf
# do not edit
data = /usr/local/shop/data
logs = /usr/local/shop/logs
open  = 6:00
close = 18:00
break = 12:00
phone = 555-010-1234
```

`/^$/` is an empty line and `/^#/` a comment, both are gone here. The new first line survives because `i` prints it at once and it never enters the pattern space. (The text after `i`, `a` and `c` goes to the end of the line, so the next command needs a line of its own. The short form with the text on the same line is a GNU extension.) Longer scripts belong in a file, `sed -f clean.sed shop.conf`.

### Sed: change the file

`-i` (in place) writes the result back to the file, and with a suffix it keeps the old version:

```console
$ sed -i.bak 's/rye/spelt/' orders.txt
$ diff orders.txt.bak orders.txt
2c2
< 2026-12-21 Ben      rye        2  3.80
---
> 2026-12-21 Ben      spelt        2  3.80
5c5
< 2026-12-22 Zoe      rye        1  3.80
---
> 2026-12-22 Zoe      spelt        1  3.80
$ mv orders.txt.bak orders.txt
```

Get into the habit of running the command without `-i` first. The obvious alternative, `sed ... orders.txt > orders.txt`, destroys the file, because the shell empties it before `sed` starts (see [Pipes and Redirection](https://github.com/djeada/Linux-Notes/blob/main/notes/pipe_and_redirect.md)).

"In place" is not quite true. `sed` writes a new file and gives it the old name. For a symbolic link this has an unpleasant effect:

```console
$ ln -s shop.conf current.conf
$ sed -i 's/6:00/5:30/' current.conf
$ ls -l current.conf | cut -c1-10
-rw-rw-r--
$ grep open shop.conf current.conf
shop.conf:open  = 6:00
current.conf:open  = 5:30
```

The link has been replaced by an ordinary file, and the real `shop.conf` still says 6:00. Use `--follow-symlinks`, or edit the target. On macOS and BSD, `-i` always wants a suffix, so there you write `sed -i '' 's/...'`.

### Sed: several lines at once

A pattern normally cannot reach over the end of a line, because `sed` only has one line at a time. `n` prints it and takes the next line in its place, and `N` appends the next one, with `\n` in between. This swaps neighbouring lines:

```console
$ seq 5 | sed -E '$!N; s/(.*)\n(.*)/\2\n\1/' | paste -sd' '
2 1 4 3 5
```

For text that must be remembered until later there is a second memory, the *hold space*. `h` copies the pattern space into it and `g` copies it back. The capitals `H` and `G` append instead of replacing, and `x` swaps the two. The classic example prints a file from the last line to the first:

```console
$ printf '%s\n' rye wheat cake | sed -n '1!G; h; $p'
cake
wheat
rye
```

![Pattern space and hold space after each command: every new line gets the lines before it appended below](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/sed_awk_hold.svg)

You should be able to read this, but you need not write it. As soon as something has to be remembered, awk is easier. (And for this job there is `tac`.)

### Awk: columns

Now to the second request. For awk a line is a *record*, and it consists of *fields*. A program is a list of rules of the form `pattern { action }`. For every line, awk checks each pattern, and where it is true, it runs the action:

```console
$ awk '$2 == "Ben" { print $3, $4 * $5 }' orders.txt
rye 7.6
rolls 5.4
cake 48
```

`$2` is the second field. Any amount of spaces and tabs counts as one separator, so the columns may be aligned as in our file.

![One line is split into five fields, the pattern compares the second one, and the action prints two values](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/sed_awk_fields.svg)

Either part of a rule can be missing. Without a pattern the action runs for every line, and without an action the line is printed:

```console
$ awk '$5 > 20' orders.txt
date       customer item  number price
2026-12-23 Mia      cake       1 24.00
2026-12-24 Ben      cake       2 24.00
$ awk '{ print NR, NF, $NF }' orders.txt | head -3
1 5 price
2 5 3.80
3 5 2.90
```

`NR` is the number of the current record and `NF` the number of fields in it, so `$NF` is the last field. `$0` is the whole line.

But the first command has printed the header line. Is "price" greater than 20? Fields have no type. If both sides look like numbers, awk compares numbers. Otherwise it compares text, and there letters come after digits. A header is usually skipped with `NR > 1`. Conditions can be combined with `&&`, `||` and `!`, and `~` asks whether a field matches a regular expression:

```console
$ awk 'NR > 1 && $5 > 20' orders.txt
2026-12-23 Mia      cake       1 24.00
2026-12-24 Ben      cake       2 24.00
$ awk '$3 ~ /^r/ && $2 !~ /Ben/' orders.txt
2026-12-22 Zoe      rye        1  3.80
2026-12-24 Zoe      rolls     30  0.45
```

This is the great difference to `grep`. A pattern for `grep` sees the line as a whole, and awk can say "in the third column".

### Awk: sums

Variables need no declaration. They start as zero, or as empty text. The special pattern `END` is true once, after the last line, and `BEGIN` once before the first:

```console
$ awk 'NR > 1 { sum += $4 * $5; n++ } END { if (n) print n, "orders", sum, "EUR, mean", sum / n }' orders.txt
7 orders 105.2 EUR, mean 15.0286
```

The `if (n)` protects against an empty file. A division by zero ends gawk with an error, and mawk, the awk of Debian, prints `inf` or `nan` and goes on as if nothing had happened.

For the totals of each customer we need one sum per name. Awk has *associative arrays*, whose index can be any text:

```console
$ awk 'NR > 1 { spent[$2] += $4 * $5 }
>      END    { for (name in spent) printf "%-5s %7.2f\n", name, spent[name] }' orders.txt | sort -k2 -rn
Ben     61.00
Mia     26.90
Zoe     17.30
```

This is the answer for the owner, and at the same time the most useful pattern in all of awk. Replace the action by `count[$1]++` and it counts how often each value appears. The loop `for (name in spent)` goes through the names in no particular order, so sort afterwards.

`print` puts a space between its arguments and a new line at the end. `printf` does neither, but gives control over the form: `%-5s` is text, padded to 5 characters and aligned to the left, `%7.2f` a number with 2 decimals in 7 places, and `%d` an integer.

### Awk: other separators

`-F` sets the separator for the input, and the variable `OFS` the one that `print` puts between fields:

```console
$ awk -F: '$3 >= 1000 { print $1, $3, $7 }' /etc/passwd
nobody 65534 /usr/sbin/nologin
ada 1000 /bin/bash
$ echo 'x:y:z' | awk -F: -v OFS=, '{ print $1, $3 }'
x,z
$ echo 'x:y:z' | awk -F: -v OFS=, '{ print }'
x:y:z
$ echo 'x:y:z' | awk -F: -v OFS=, '{ $2 = toupper($2); print }'
x,Y,z
```

In the third command the colons are still there. Awk builds the line anew only when a field has been changed, so the idiom `$1 = $1` is used to force it. The same happens to nicely aligned columns: change one field, and all gaps become single spaces.

`-v` is also the safe way to hand over a shell variable. Inside single quotes the shell does not fill in anything, and awk would take `$limit` as a field:

```console
$ limit=5
$ awk -v min="$limit" 'NR > 1 && $4 > min { print $2, $3, $4 }' orders.txt
Ben rolls 12
Zoe rolls 30
```

With `-F,` awk reads simple CSV files, but not those with commas inside quotes:

```console
$ echo '1042,"rolls, dark",30' | awk -F, '{ print $2 }'
"rolls
```

The new gawk 5.3 has the option `--csv` for them. It is in AlmaLinux 10, but not in Debian 13, where you better use Python.

### Awk as a language

Awk is a small programming language with `if`, `while`, `for` and functions of your own. Longer programs go into a file and are run with `awk -f report.awk orders.txt`. The usual functions are there:

| | gives |
| --- | --- |
| `length(s)`, `toupper(s)`, `tolower(s)` | length, capitals, small letters |
| `substr(s, 3, 2)` | 2 characters, from the third on (counting starts at 1) |
| `index(s, "x")` | where `x` is in `s`, or 0 |
| `split(s, parts, "-")` | fills the array `parts` and returns how many there are |
| `sub(/re/, "new", s)`, `gsub(...)` | replace the first match or all, in `s` itself, and return how many |
| `int(x)`, `sqrt(x)`, `rand()` | integer part, square root, random number from 0 to 1 |

```console
$ cat > report.awk <<'EOF'
> function bar(x,    s) { while (x-- >= 1) s = s "#"; return s }
> NR == 1 { next }
> { split($1, day, "-"); sum[day[3]] += $4 * $5 }
> END { for (d = 21; d <= 24; d++) print d, bar(sum[d] / 2), sum[d] }
> EOF
$ awk -f report.awk orders.txt
21 ##### 10.5
22 #### 9.2
23 ############ 24
24 ############################## 61.5
```

`next` goes to the next line without looking at the other rules. Text is joined by writing it side by side, `s "#"`. The additional parameter `s` of the function is the usual way to make a local variable, since all others are global.

Awk can also combine two files. The bakery wants to change its prices, and the new ones are in a second file:

```console
$ printf '%s\n' 'spelt 4.20' 'cake 26.00' 'rolls 0.50' > new.txt
$ awk 'NR == FNR { price[$1] = $2; next }
>      $3 in price { print $3, $5, "->", price[$3] }' new.txt orders.txt | sort -u
cake 24.00 -> 26.00
rolls 0.45 -> 0.50
```

`FNR` counts the lines of the current file and `NR` those of all files. They are equal only while the first file is read, so the first rule fills the array and the second one looks things up.

`awk` is not the same program everywhere. Debian and Ubuntu install the small mawk, AlmaLinux and Fedora the larger GNU awk. Everything above works in both. But mawk counts bytes where gawk counts characters:

```console
$ echo Brötchen | mawk '{ print length($0), toupper($0) }'
9 BRöTCHEN
$ echo Brötchen | gawk '{ print length($0), toupper($0) }'
8 BRÖTCHEN
```

If your texts are not in English, install gawk.

### Which tool?

For a replacement or for deleting lines, take sed. As soon as columns, conditions or numbers are involved, take awk. You can combine them in a pipeline, but look whether awk can do all of it: `sed '/^$/d' | awk '{ s += $1 }'` is just `awk 'NF { s += $1 }'`.

What you should not do is write a loop in the shell for this. We added up a column of whole numbers in five ways:

![Lines per second for adding up a column: mawk, gawk and Python handle millions, a loop in Bash far fewer, and a loop that starts a program for each line about a thousand](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/sed_awk_speed.svg)

Awk gets through about ten million lines per second, a `while read` loop in Bash through 250 000, and the loop can only add integers. Worst is a loop that starts a program for every line, because starting a program takes about a millisecond, however little it does.

On the other side, both have their limits. JSON, HTML and nested configuration files have no lines and columns in the sense of these tools. `sed` will happily replace a word inside a string, a comment or another word. And if your awk program is longer than a screen, somebody will be grateful for Python.

### Exercises

**1.** Remove the third character from each line of a file, with `sed`.

<details>
<summary>Answer</summary>

```console
$ echo abcdef | sed -E 's/^(..)./\1/'
abdef
```

The parentheses keep the first two characters, the dot after them is the third, and only the group is put back.

</details>

**2.** Swap the columns `item` and `customer` in `orders.txt`, and print them separated by tabs.

<details>
<summary>Answer</summary>

```console
$ awk -v OFS='\t' '{ print $1, $3, $2, $4, $5 }' orders.txt | head -3
date    item    customer        number  price
2026-12-21      rye     Ben     2       3.80
2026-12-21      wheat   Mia     1       2.90
```

`{ t = $2; $2 = $3; $3 = t; print }` works too and also for files with many more columns.

</details>

**3.** Print for each customer the most expensive single price they paid.

<details>
<summary>Answer</summary>

```console
$ awk 'NR > 1 && $5 > max[$2] { max[$2] = $5 } END { for (n in max) print n, max[n] }' orders.txt | sort
Ben 24.00
Mia 24.00
Zoe 3.80
```

An element that does not exist yet counts as 0, so the first price is always greater. With temperatures below zero this would go wrong. Then you have to test `!($2 in max) ||` first.

</details>

**4.** `awk '!seen[$0]++' file` is a famous one-liner. What does it do, and how does it differ from `sort -u`?

<details>
<summary>Answer</summary>

It prints each line only the first time it appears. `seen[$0]++` returns the old value, 0 for a new line, and `!0` is true. As there is no action, the line is printed. Unlike `sort -u` it keeps the original order, and it prints immediately, but it needs memory for all different lines.

</details>

**5.** A colleague wants to comment out the block between `begin hours` and `end hours` in `shop.conf`, but not the two marker lines, which are comments already.

<details>
<summary>Answer</summary>

Choose the range, and in it only the lines that do not start with `#`:

```console
$ sed '/begin hours/,/end hours/{/^#/!s/^/# /}' shop.conf | sed -n '5,8p'
# begin hours
# open  = 6:00
# close = 18:00
# end hours
```

Braces group commands under one address, and `s/^/# /` replaces the start of the line, that is, it inserts something there.

</details>
