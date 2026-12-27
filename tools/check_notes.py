#!/usr/bin/env python3
"""Find broken links, unused figures and unclosed code blocks.

python tools/check_notes.py
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
OWN = re.compile(
    r"https://github\.com/djeada/Linux-Notes/(?:raw/refs/heads|blob|raw|tree)/main/([^)\s\"#]+)(#[^)\s\"]+)?"
)
RELATIVE = re.compile(r"\]\((?!https?:|mailto:)([^)\s#]*)(#[^)\s]+)?\)")


def anchors(path):
    """GitHub's heading anchors of a Markdown file."""
    text = re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.DOTALL | re.MULTILINE)
    names = re.findall(r"^#+ +(.*?) *$", text, flags=re.MULTILINE)
    names = [re.sub(r"\[([^\]]*)\]\([^)]*\)|[`*]", r"\1", name) for name in names]
    return {"#" + re.sub(r"[^\w\- ]", "", name).lower().replace(" ", "-") for name in names}


def check(path):
    text = path.read_text(encoding="utf-8")
    if len(re.findall(r"^\s*```", text, flags=re.MULTILINE)) % 2:
        yield "unclosed code block"
    prose = re.sub(r"^\s*```.*?^\s*```", "", text, flags=re.DOTALL | re.MULTILINE)
    prose = re.sub(r"`[^`\n]*`", "", prose)
    links = [(ROOT / unquote(name), anchor) for name, anchor in OWN.findall(prose)]
    links += [(path.parent / unquote(name) if name else path, anchor) for name, anchor in RELATIVE.findall(prose)]
    for target, anchor in links:
        if not target.exists():
            yield f"link to missing file: {target}"
        elif anchor and target.suffix == ".md" and anchor not in anchors(target):
            yield f"link to missing heading: {target.name}{anchor}"
    if path.parent.name == "notes" and "![" not in text:
        yield "no figure"


def main():
    files = [p for d in ("", "notes", "quizzes") for p in sorted((ROOT / d).glob("*.md"))]
    problems = [f"{p.relative_to(ROOT)}: {m}" for p in files for m in check(p)]
    everything = "\n".join(p.read_text(encoding="utf-8") for p in files)
    for plot in sorted((ROOT / "notes/resources/plots").glob("*")):
        if f"/{plot.name}" not in everything:
            problems.append(f"{plot.relative_to(ROOT)}: not used in any note")
    print("\n".join(problems + [f"{len(problems)} problem(s)"]))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
