#!/usr/bin/env python3
"""Build the book "Linux, Python, Lean, and Games" from this repository.

Subcommands
  port     convert the markdown notes listed in book/manifest.py to LaTeX
           chapters (book/chapters/ported/).  One-shot: a chapter that has
           been hand-edited since it was generated is left alone unless
           --force is given.
  quizzes  convert quizzes/*.md to LaTeX exercise lists (book/chapters/quizzes/)
  bib      merge papers/*/references.bib and book/extra.bib into
           book/references.bib, failing on duplicate keys
  build    run latexmk (lualatex) on book/main.tex, output in book/build/
  check    scan the latexmk log for undefined references and citations
  test     run every program in book/code/ (Python headless; Lean if a
           toolchain is installed) so that no listing is printed untested
  clean    remove book/build/
  all      bib, port, quizzes, test, build, check

Only pandoc, latexmk and a TeX Live with lualatex are required.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BOOK = ROOT / "book"
NOTES = ROOT / "notes"
QUIZZES = ROOT / "quizzes"
PORTED = BOOK / "chapters" / "ported"
QUIZ_TEX = BOOK / "chapters" / "quizzes"
BUILD = BOOK / "build"
MAIN = BOOK / "main.tex"

sys.path.insert(0, str(BOOK))
from manifest import PORTED_CHAPTERS, QUIZ_FILES, QUIZ_MAX  # noqa: E402

HASH_TAG = "%% build_book.py source-hash: "

# --------------------------------------------------------------------------
# helpers


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=True, text=True, **kw)


def slug(text: str) -> str:
    """Approximate pandoc's gfm auto identifier."""
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[\s]+", "-", text).strip("-")


def body_hash(text: str) -> str:
    """Hash of a generated file minus its own hash line."""
    lines = [l for l in text.splitlines() if not l.startswith(HASH_TAG)]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def is_hand_edited(path: Path) -> bool:
    if not path.exists():
        return False
    text = path.read_text()
    m = re.search(re.escape(HASH_TAG) + r"(\w+)", text)
    if not m:
        return True  # no tag: treat as hand-written
    return m.group(1) != body_hash(text)


def stamp(text: str) -> str:
    return f"{HASH_TAG}{body_hash(text)}\n{text}"


# --------------------------------------------------------------------------
# port: markdown -> LaTeX

EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF"
    "\U00002B00-\U00002BFF\uFE0F\u200d]+"
)

HEADING_RE = re.compile(
    r"\\hypertarget\{([^}]*)\}\{%\n"
    r"(\\(?:chapter|section|subsection|subsubsection|paragraph|subparagraph)"
    r"\{.*?\})\\label\{\1\}\}",
    re.S,
)

NOTE_LINK_RE = re.compile(
    r"\\href\{(?:\.\./notes/|https://github\.com/(?:djeada|brentharts)/Linux-Notes/blob/main/notes/)"
    r"([\w-]+)\.md(?:\\#([\w-]+))?\}\{(.*?)\}"
)
QUIZ_LINK_RE = re.compile(
    r"\\href\{(?:\.\./quizzes/|https://github\.com/(?:djeada|brentharts)/Linux-Notes/blob/main/quizzes/)"
    r"([\w-]+)\.md[^}]*\}\{(.*?)\}"
)
README_LINK_RE = re.compile(
    r"\\href\{(?:\.\./README\.md|https://github\.com/(?:djeada|brentharts)/Linux-Notes/?(?:blob/main/README\.md)?)[^}]*\}\{(.*?)\}"
)
IMAGE_RE = re.compile(
    r"\\begin\{figure\}.*?\\includegraphics(?:\[[^\]]*\])?\{[^}]*\}.*?"
    r"\\caption\{(.*?)\}.*?\\end\{figure\}",
    re.S,
)
INLINE_IMAGE_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{[^}]*\}")

KNOWN_LANGS = {
    "bash", "sh", "python", "c", "make", "yaml", "json", "xml", "html",
    "sql", "awk", "perl", "ruby", "dockerfile", "ini", "tcl", "lua",
}


def pandoc_md_to_tex(md: Path, title: str | None = None) -> str:
    text = md.read_text()
    text = EMOJI_RE.sub("", text)
    # Notes start at "## Title", so shift by -1 to make "##" a chapter.  A
    # note with several "##" headings gets one chapter from the manifest's
    # title instead, and its "##" headings become sections.
    shift = "-1"
    if len(re.findall(r"^## ", text, re.M)) > 1:
        if not title:
            sys.exit(f"{md.name} has several top-level headings; give it a title in manifest.py")
        text = f"# {title}\n\n{text}"
        shift = "0"
    r = run(
        [
            "pandoc", "-f", "gfm", "-t", "latex", "--listings",
            "--top-level-division=chapter", f"--shift-heading-level-by={shift}",
            "--wrap=none",
        ],
        input=text,
        capture_output=True,
    )
    return r.stdout


def postprocess(tex: str, key: str, chapter_label: str, intro: str = "", drop: list[str] = ()) -> str:
    # 1. headings: unwrap \hypertarget, namespace labels
    def heading(m):
        ident, cmd = m.group(1), m.group(2)
        return f"{cmd}\\label{{sec:{key}-{ident}}}"

    tex = HEADING_RE.sub(heading, tex)
    # give the chapter a stable label too
    tex = re.sub(
        r"(\\chapter\{.*?\}\\label\{sec:[^}]*\})",
        rf"\1\\label{{{chapter_label}}}",
        tex,
        count=1,
    )
    # stray \hypertarget wrappers (e.g. on tables) -> drop
    tex = re.sub(r"\\hypertarget\{[^}]*\}\{%?\n?", "", tex)
    # the manifest's intro paragraph goes right after the chapter heading
    if intro:
        tex = re.sub(r"(\\chapter\{.*?\}(?:\\label\{[^}]*\})+)\n",
                     lambda m: m.group(1) + "\n\\bookintro{" + intro + "}\n", tex, count=1)
    # headings the manifest drops, at any level: from the heading to the
    # next heading of the same or a higher level
    for slug in drop:
        tex = drop_heading(tex, f"sec:{key}-{slug}")
    # the notes call their exercises "Challenges"
    tex = tex.replace("\\section{Challenges}", "\\section{Exercises}")

    # 2. links
    def note_link(m):
        target, anchor, label = m.group(1), m.group(2), m.group(3)
        ref = f"sec:{target}-{anchor}" if anchor else f"ch:{target}"
        return f"\\hyperref[{ref}]{{{label}}}"

    tex = NOTE_LINK_RE.sub(note_link, tex)
    tex = QUIZ_LINK_RE.sub(lambda m: f"\\hyperref[quiz:{m.group(1)}]{{{m.group(2)}}}", tex)
    tex = README_LINK_RE.sub(lambda m: m.group(1), tex)

    # 3. images are remote URLs on GitHub; keep a pointer, not the image
    tex = IMAGE_RE.sub(lambda m: f"\\figureomitted{{{m.group(1)}}}", tex)
    tex = INLINE_IMAGE_RE.sub("", tex)

    # 4. listings: unknown languages -> plain
    def lang(m):
        name = {"sh": "bash", "shell": "bash", "py": "python"}.get(m.group(1), m.group(1))
        return f"[language={name}]" if name in KNOWN_LANGS else "[style=plain]"

    tex = re.sub(r"\[language=([\w-]+)\]", lang, tex)
    tex = tex.replace("\\begin{lstlisting}\n", "\\begin{lstlisting}[style=plain]\n")

    # 5. tables without column widths overflow the page: give wide ones
    #    proportional paragraph columns
    tex = re.sub(
        r"\\begin\{longtable\}\[\]\{@\{\}([lcr]+)@\{\}\}(.*?)\\end\{longtable\}",
        fix_table, tex, flags=re.S,
    )
    return tex.strip() + "\n"


LEVELS = {"chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4}
HEAD_ANY_RE = re.compile(r"\\(chapter|section|subsection|subsubsection|paragraph)\{")


def drop_heading(tex: str, label: str) -> str:
    """Remove the heading carrying `label` and everything under it."""
    at = tex.find("\\label{" + label + "}")
    if at < 0:
        sys.exit(f"drop target {label!r} not found")
    start = tex.rfind("\n", 0, at) + 1
    m = HEAD_ANY_RE.match(tex, start)
    if not m:
        sys.exit(f"{label!r}: label is not on a heading line")
    level = LEVELS[m.group(1)]
    end = len(tex)
    for n in HEAD_ANY_RE.finditer(tex, at):
        if LEVELS[n.group(1)] <= level:
            end = n.start()
            break
    return tex[:start] + tex[end:]


def fix_table(m: re.Match) -> str:
    spec, body = m.group(1), m.group(2)
    n = len(spec)
    widths = [0] * n
    for line in body.splitlines():
        if not line.rstrip().endswith("\\\\"):
            continue
        cells = line.rstrip()[:-2].split(" & ")
        if len(cells) != n:
            continue
        for i, c in enumerate(cells):
            # measure visible text, not markup
            visible = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", c)
            visible = re.sub(r"\\[a-zA-Z]+", "", visible)
            widths[i] = max(widths[i], len(visible))
    if sum(widths) <= 75:  # fits in the text width as-is
        return m.group(0)
    widths = [max(w, 8) for w in widths]
    total = sum(widths)
    fracs = [max(w / total, 0.10) for w in widths]
    s = sum(fracs)
    fracs = [f / s for f in fracs]
    cols = "".join(
        f">{{\\raggedright\\arraybackslash}}p{{(\\columnwidth - {2 * n}\\tabcolsep) * \\real{{{f:.3f}}}}}"
        for f in fracs
    )
    return f"\\begin{{longtable}}[]{{@{{}}{cols}@{{}}}}{body}\\end{{longtable}}"


def cmd_port(args):
    PORTED.mkdir(parents=True, exist_ok=True)
    for ch in PORTED_CHAPTERS:
        src = NOTES / f"{ch['source']}.md"
        out = PORTED / f"{ch['key']}.tex"
        if not src.exists():
            sys.exit(f"missing source {src}")
        if is_hand_edited(out) and not args.force:
            print(f"  skip {out.name}: hand-edited (use --force to overwrite)")
            continue
        tex = pandoc_md_to_tex(src, ch.get("title"))
        tex = postprocess(tex, ch["key"], f"ch:{ch['source']}", ch.get("intro", ""), ch.get("drop", ()))
        header = (
            f"% Generated from notes/{ch['source']}.md by build_book.py port.\n"
            f"% Edit freely: once edited, `port` will not overwrite this file.\n"
            f"% Original text (c) Adam Djellouli, MIT License, see front matter.\n"
        )
        out.write_text(stamp(header + tex))
        print(f"  wrote {out.relative_to(ROOT)}")


# --------------------------------------------------------------------------
# quizzes

Q_RE = re.compile(r"^#### Q\. (.*)$")
OPT_RE = re.compile(r"^\* \[([ x])\] (.*)$")
EXPL_RE = re.compile(r"^> \*\*Explanation:\*\* (.*)$")


def md_inline(text: str) -> str:
    """Convert one line of inline markdown to LaTeX with pandoc."""
    r = run(["pandoc", "-f", "gfm", "-t", "latex", "--wrap=none"],
            input=text, capture_output=True)
    out = r.stdout.strip()
    # pandoc wraps a bare line as a paragraph; nothing to strip
    return out


def parse_quiz(md: Path) -> tuple[str, str, list[dict]]:
    lines = md.read_text().splitlines()
    title = lines[0].lstrip("# ").strip()
    intro = ""
    qs: list[dict] = []
    cur = None
    for line in lines[1:]:
        if m := Q_RE.match(line):
            cur = {"q": m.group(1), "opts": [], "expl": ""}
            qs.append(cur)
        elif cur and (m := OPT_RE.match(line)):
            cur["opts"].append((m.group(1) == "x", m.group(2)))
        elif cur and (m := EXPL_RE.match(line)):
            cur["expl"] = m.group(1)
        elif cur is None and line.strip() and not line.startswith("Notes:"):
            intro += line.strip() + " "
    return title, intro.strip(), qs


def cmd_quizzes(args):
    QUIZ_TEX.mkdir(parents=True, exist_ok=True)
    answers_all: list[str] = []
    for key in QUIZ_FILES:
        md = QUIZZES / f"{key}.md"
        title, intro, qs = parse_quiz(md)
        qs = qs[:QUIZ_MAX]
        # batch all inline conversions into one pandoc call for speed
        chunks: list[str] = []
        for q in qs:
            chunks.append(q["q"])
            chunks.extend(o[1] for o in q["opts"])
            chunks.append(q["expl"] or "(no explanation)")
        joined = "\n\nQQQSEP\n\n".join(chunks)
        tex_chunks = md_inline(joined).split("QQQSEP")
        tex_chunks = [c.strip() for c in tex_chunks]
        i = 0
        out = [f"\\section{{{title}}}\\label{{quiz:{key}}}\n"]
        if intro:
            out.append(md_inline(intro) + "\n")
        out.append("\\begin{enumerate}[label=\\textbf{\\arabic*.},leftmargin=*]\n")
        ans = [f"\\paragraph*{{{title}}}\n\\begin{{enumerate}}[label=\\arabic*.,leftmargin=*]\n"]
        for n, q in enumerate(qs, 1):
            qtex = tex_chunks[i]; i += 1
            opts = tex_chunks[i:i + len(q["opts"])]; i += len(q["opts"])
            expl = tex_chunks[i]; i += 1
            out.append(f"\\item {qtex}\n\\begin{{enumerate}}[label=(\\alph*),nosep]\n")
            for otex in opts:
                out.append(f"  \\item {otex}\n")
            correct = [chr(ord("a") + j) for j, (r, _) in enumerate(q["opts"]) if r]
            out.append("\\end{enumerate}\n")
            ans.append(f"\\item ({', '.join(correct)}) {expl}\n")
        out.append("\\end{enumerate}\n")
        ans.append("\\end{enumerate}\n")
        (QUIZ_TEX / f"{key}.tex").write_text("".join(out))
        answers_all.append("".join(ans))
        print(f"  {key}: {len(qs)} questions")
    (QUIZ_TEX / "answers.tex").write_text("".join(answers_all))


# --------------------------------------------------------------------------
# bib

BIB_KEY_RE = re.compile(r"^@(\w+)\s*\{\s*([^,\s]+)\s*,", re.M)


def cmd_bib(args):
    sources = sorted((ROOT / "papers").glob("*/references*.bib")) + [BOOK / "extra.bib"]
    seen: dict[str, tuple[Path, str]] = {}
    out = []
    for src in sources:
        if not src.exists():
            continue
        text = src.read_text()
        out.append(f"%% ---- from {src.relative_to(ROOT)} ----")
        # split into entries at each "@type{" that starts a line
        for entry in re.split(r"(?m)^(?=@\w+\s*\{)", text):
            m = BIB_KEY_RE.match(entry)
            if not m:
                continue  # comments before the first entry
            key, body = m.group(2), entry.strip()
            if key in seen:
                prev_src, prev_body = seen[key]
                if prev_body != body:
                    sys.exit(f"bib key {key!r} differs between {prev_src} and {src}")
                continue  # the same entry shared by two papers: keep one
            seen[key] = (src, body)
            out.append(body)
    (BOOK / "references.bib").write_text("\n\n".join(out) + "\n")
    print(f"  merged {len(seen)} entries from {len(sources)} files")


# --------------------------------------------------------------------------
# build / check / clean


def cmd_build(args):
    BUILD.mkdir(exist_ok=True)
    run(
        [
            "latexmk", "-lualatex", "-interaction=nonstopmode", "-halt-on-error",
            f"-outdir={BUILD}", "-cd", str(MAIN),
        ]
    )
    print(f"\nPDF: {BUILD / 'main.pdf'}")


def cmd_check(args) -> int:
    log = BUILD / "main.log"
    if not log.exists():
        sys.exit("no build log; run build first")
    text = log.read_text(errors="replace")
    problems = 0
    for pat, what in [
        (r"LaTeX Warning: Reference `([^']*)' .*undefined", "undefined reference"),
        (r"LaTeX Warning: Citation `([^']*)' .*undefined", "undefined citation"),
        (r"Package natbib Warning: Citation `([^']*)' .*undefined", "undefined citation"),
    ]:
        for key in sorted(set(re.findall(pat, text))):
            print(f"  {what}: {key}")
            problems += 1
    if "There were multiply-defined labels" in text:
        print("  multiply-defined labels (see log)")
        problems += 1
    overfull = re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", text)
    bad = [float(x) for x in overfull if float(x) > 20]
    if bad:
        print(f"  {len(bad)} overfull hboxes wider than 20pt (worst {max(bad):.0f}pt)")
    pages = re.search(r"Output written on .*\((\d+) pages", text)
    print(f"  {'OK' if not problems else problems} - {pages.group(1) if pages else '?'} pages")
    return 1 if problems else 0


CODE = BOOK / "code"


def cmd_test(args) -> int:
    """Run the example programs the chapters include with \\lstinputlisting."""
    import os
    import tempfile
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               MPLBACKEND="Agg", PYTHONDONTWRITEBYTECODE="1")
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        for py in sorted(CODE.glob("*.py")):
            # game.py loops until the window closes; give it two seconds
            timeout = 3 if py.name == "game.py" else 60
            try:
                r = subprocess.run([sys.executable, "-I", str(py)], cwd=tmp, env=env,
                                   capture_output=True, text=True, timeout=timeout)
                ok = r.returncode == 0
            except subprocess.TimeoutExpired:
                ok = py.name == "game.py"
            print(f"  {'ok  ' if ok else 'FAIL'} {py.name}")
            if not ok:
                print(r.stdout[-800:], r.stderr[-800:])
                failures += 1
    lean = shutil.which("lean")
    for ln in sorted(CODE.glob("*.lean")):
        if not lean:
            print(f"  skip {ln.name}: no lean toolchain on PATH (install elan, then rerun)")
            continue
        r = subprocess.run([lean, str(ln)], capture_output=True, text=True)
        ok = r.returncode == 0 and "error" not in r.stdout
        print(f"  {'ok  ' if ok else 'FAIL'} {ln.name}")
        if not ok:
            print(r.stdout[-800:], r.stderr[-800:])
            failures += 1
    return 1 if failures else 0


def cmd_clean(args):
    shutil.rmtree(BUILD, ignore_errors=True)


def cmd_all(args):
    cmd_bib(args); cmd_port(args); cmd_quizzes(args)
    if cmd_test(args):
        sys.exit("example programs failed; not building")
    cmd_build(args)
    return cmd_check(args)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in [("port", cmd_port), ("quizzes", cmd_quizzes), ("bib", cmd_bib),
                     ("build", cmd_build), ("check", cmd_check), ("test", cmd_test),
                     ("clean", cmd_clean), ("all", cmd_all)]:
        sp = sub.add_parser(name)
        sp.add_argument("--force", action="store_true", help="port: overwrite hand-edited chapters")
        sp.set_defaults(fn=fn)
    args = p.parse_args()
    sys.exit(args.fn(args) or 0)


if __name__ == "__main__":
    main()
