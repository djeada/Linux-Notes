"""Which markdown notes become ported chapters, and in what order.

key     file name under book/chapters/ported/ and label namespace (sec:<key>-...)
source  file name under notes/ (without .md); chapter label is ch:<source>
title   required when the note has several "##" headings: they become sections
        of one chapter with this title
intro   LaTeX placed in a box after the chapter heading, tying the ported
        material to the rest of the book (it may use \\cref and \\citep)
drop    section slugs (the part after "sec:<key>-") to leave out of the book
"""

PORTED_CHAPTERS = [
    # Part I: Foundations of the Machine
    {
        "key": "introduction", "source": "introduction",
        "intro": r"""The proposal introduces Linux in grade~3, alongside the first simulations
(\cref{sec:simulation-terminal}). This chapter is the background a tutor needs before that: what an
operating system is, what Linux is, and why the proposal picks it. The reason, in one sentence, is
\cref{ch:containment_1969}: Linux is the widely deployed system that shows the student its own
processes, users, and permissions rather than hiding them. The history sections are for interest;
the mastery gate (\cref{sec:mastery-linux}) does not test them.""",
    },
    {
        "key": "commands", "source": "commands",
        "intro": r"""Everything in \cref{part:python} is run from a terminal from \cref{sec:long_division-shell}
on, so by grade~3 the student has typed \texttt{python3 file.py} many times. This chapter is the
next layer: history, the manual pages, and the shortcuts that make the terminal a place to live
rather than a place to type one command. The manual pages matter most. A student who reads
\texttt{man chmod} before \cref{ch:permissions} is doing what the containment argument asks of every
adult: finding out what the tool does rather than trusting a page that says to run it.""",
        "drop": ['editing-and-re-running-commands-with-fc', 'keeping-secrets-out-of-history', 'searching-when-you-dont-know-the-exact-command', 'when-things-dont-work-as-expected', 'level-up-your-command-line-skills'],
    },
    {
        "key": "files", "source": "files_and_dirs",
        "intro": r"""Paths, \texttt{ls}, \texttt{cp}, \texttt{mv}, \texttt{rm}, and the glob are the first half
of the Linux mastery gate (\cref{sec:mastery-linux}). The student's own programs give the practice:
a directory of games and simulations to list, copy, and tidy. The one habit to teach early is to run
\texttt{ls} before \texttt{rm}, and to know that \texttt{rm} does not ask. The exercise at the end of
\cref{ch:game} about a high-score file is where file paths first matter to the student's own work.""",
        "drop": ['brace-expansion'],
    },
    {
        "key": "filesystem", "source": "file_system",
        "intro": r"""This chapter goes below the level the mastery gate needs: file types, inodes, blocks, the
directory hierarchy, and what a filesystem is. It is here for the tutor and for the adult reader of
\cref{part:ai}, because \cref{ch:agent_user} relies on the hierarchy (\texttt{/home}, \texttt{/etc},
\texttt{/srv}) and on the fact that permissions are a property of the filesystem. The section on
creating and formatting filesystems is omitted; it belongs on a disposable machine, not a student's.""",
        "drop": ["managing-file-systems"],
    },
    {
        "key": "shells", "source": "shells_and_bash_configuration",
        "intro": r"""The shell is the program that runs the student's programs, and rule~3 of
\cref{sec:containment_1969-rules} is a fact about it: whatever the shell can do, the programs it starts
can do. The parts a grade-3 student needs are the first few sections and the one on aliases; the
configuration-file material is for the tutor, who will want a \texttt{\textasciitilde/.bashrc} that
activates the class virtual environment (\cref{sec:game-install}). The safety note about changing
shells at the end is worth reading before anything else in the chapter is tried.""",
        "drop": ['useful-commands-for-exploring-shells', 'searching-for-profile-files'],
    },
    {
        "key": "pipes", "source": "pipe_and_redirect",
        "intro": r"""A simulation writes numbers; a pipe sends them somewhere useful. The first use in this
book is \texttt{python3 orbit.py > result.txt} in \cref{sec:simulation-terminal}, and the second is
piping the output of a long run through \texttt{tail} to watch it. Standard input, output, and error
are also the whole interface between a contained agent and the person running it
(\cref{sec:agent_user-run}): an agent that runs as another user can still be read from and written to
through a pipe, and nothing else. In \cref{ch:local_ai} the one thing that leaves the box is a
proposal, and a proposal is a line on standard output that a person reads before anything acts on it.""",
        "drop": ['example-2-sending-email-with-current-date', 'viii-handling-buffering-issues'],
    },
    {
        "key": "users", "source": "managing_users",
        "title": "Users, Root, and Groups",
        "intro": r"""This chapter and the next are the heart of \cref{part:ai}. Rules~1 and~2 of
\cref{sec:containment_1969-rules} are about users: every process belongs to one, and only root may
change the system. The practical procedure in \cref{ch:agent_user} is built from the commands here:
\texttt{useradd}, \texttt{passwd -l}, \texttt{groups}, \texttt{usermod -aG}, \texttt{sudo -u}, and
the sudoers configuration. Read the section on the superuser with the question ``what would an agent
running as me be able to do?'' in mind. The answer to that question is why \paperafterwork{} can
propose an AI that knows a person's whole history: it runs as a user that is not you
(\cref{ch:local_ai}).""",
    },
    {
        "key": "permissions", "source": "permissions",
        "intro": r"""Reading a permission string and changing it with \texttt{chmod} is in the mastery gate
(\cref{sec:mastery-linux}). Beyond that, three parts of this chapter are used directly in
\cref{ch:agent_user}: numeric modes (\texttt{700} for the agent's home, \texttt{600} for its key
file), the setgid bit on a shared directory, and access control lists as the alternative to a group.
The setuid section explains the one way an unprivileged process can run with another user's rights,
which is why \cref{ch:agent_user} keeps the agent's home free of such binaries. A directory with
mode \texttt{700} is the whole of what ``your data stays in your box'' means in
\cref{ch:local_ai}: not a policy, a bit the kernel checks.""",
    },
    {
        "key": "processes", "source": "processes",
        "intro": r"""A running game, a simulation that will not stop, and an AI agent are all processes, and
the same commands watch and stop them: \texttt{ps}, \texttt{top}, \texttt{kill}, and Ctrl-C. The
student first needs Ctrl-C in \cref{sec:long_division-subtraction} (the division-by-zero loop) and
again for the escaping planet in \cref{sec:simulation-orbits}. The tutor needs \texttt{ps -u} and
\texttt{pkill -u} from \cref{sec:agent_user-watch}. The life-cycle section is the background for rule~3
of \cref{sec:containment_1969-rules}: a child process inherits its parent's user.""",
    },
    {
        "key": "packages", "source": "package_managers",
        "title": "Package Managers",
        "intro": r"""Rule~4 of \cref{sec:containment_1969-rules}: software enters the system through a package
manager. The student meets the idea in \cref{sec:game-install} with \texttt{pip} inside a virtual
environment, and in \cref{sec:lean_intro-install} with \texttt{elan}; this chapter is the system-wide
version, \texttt{apt} and \texttt{dnf}, and the reasons signed repositories are safer than a download.
The habit the chapter should leave is the one \paperlinuxai{} uses to define a knowledgeable secure
user: if a web page says \texttt{curl \textbar{} sudo bash}, read the script, or find the package.""",
    },
    {
        "key": "finding", "source": "finding_files",
        "intro": r"""\texttt{find} and \texttt{which} are small tools that answer the questions a tutor asks
most: where did that output file go, and which \texttt{python3} is this shell going to run (the
system one, or the virtual environment's from \cref{sec:game-install})? The second question is the
whole point of the \texttt{source venv/bin/activate} line, and \texttt{which python3} before and after
it is the clearest demonstration of what activation does.""",
    },
    {
        "key": "grep", "source": "grep",
        "title": "Grep and Regular Expressions",
        "intro": r"""Searching text is in the mastery gate (\cref{sec:mastery-linux}) at the level of
\texttt{grep word file}. The regular-expression half of this chapter is beyond that level and is
here for the older student: a regular expression is a small formal language with exact rules, and a
grade-5 student who has met Lean (\cref{ch:lean_intro}) will recognise the feeling of writing
something that is either exactly right or rejected. It is also the tool for reading an agent's logs
(\cref{sec:agent_user-watch}).""",
    },
    # Part V support
    {
        "key": "containers", "source": "containers_and_docker",
        "intro": r"""This chapter sits in \cref{part:ai} because containers are the layer modern Linux adds on
top of the 1969 model (\cref{sec:containment_1969-box}): namespaces and control groups that give a
process its own view of the filesystem, network, and process table. The comparison with virtual
machines in the first section is the one the student rule in \cref{sec:agent_user-browser} depends
on. Two cautions: membership in the \texttt{docker} group is equivalent to root, as
\cref{sec:agent_user-create} explains, and Podman's rootless mode is the version of this chapter that
fits the book's argument. Docker Compose is omitted as beyond the book's scope.""",
        "drop": ["docker-compose"],
    },
]

# quizzes/<name>.md, in appendix order: the ones that check the Linux
# mastery gate (book/chapters/appendix/mastery_gates.tex)
QUIZ_FILES = [
    "files",
    "shell_and_bash",
    "users",
    "processes",
    "package_managers",
]
# at most this many questions from each quiz file
QUIZ_MAX = 25
