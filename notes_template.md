## Title of the Topic

Begin with a situation that the reader may have been in. Something does not work, or two things that look the same behave differently. No definition yet, and no list of what the note will contain.

Then say in a few sentences what is behind it, and which one idea explains most of the rest.

### The first experiment

Show the smallest command that makes the idea visible, with its real output:

```console
$ echo hello > greeting.txt
$ wc -c greeting.txt
6 greeting.txt
```

Explain what is surprising in it. Here: "hello" has five letters, and the sixth byte is the end of the line. New words are explained where they are first needed, and written in *italics* there.

### A question as the next step

Every section answers a question that the last one has left open. A few habits that help:

- Use one story, with the same names and files, through the whole note.
- Show the mistake before the correct way, with the error message that people will search for.
- Put numbers into every formula, and check them with a command.
- Say what a dangerous command destroys, before it is shown.
- Use a table for things that are looked up, and prose for things that are understood.
- Draw a figure if it shows something that the text cannot, best of all something measured.

### When it does not work

Symptoms and what they mean, in the order in which you would check them.

### Exercises

**1.** Ask something that cannot be answered by copying a line from the note.

<details>
<summary>Answer</summary>

Give the answer and the reason.

</details>

<!--
How the parts of a note fit together:

notes/<name>.md                  the text; commands in console blocks are run and compared
examples/<name>.sh               prepares the machine: files, packages, disks (see tools/run_examples.py)
notes/resources/<name>.py        draws the figures, with the style of tools/linuxviz.py
notes/resources/data/<name>_*    measurements, so that the figures can be drawn again
notes/resources/plots/           the figures

python tools/run_examples.py --write <name>    fills in the output
python tools/check_notes.py                    looks for broken links and unused figures

Link to other notes and figures with their full address on GitHub, because the notes are also
shown on a website. Commands that are not run belong into bash blocks, without output.
-->
