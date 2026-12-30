"""The marked lines of a page of good practice, read with the name each ends with.

software-engineering DEC-007 point 1 has each line of a page end with its name in
brackets, and point 5 has a line of a language's page end with the name of the general
line whose form it gives. The tests of software-engineering's pages and of Python's page
read the pages' lines here, so all read a line's name alike:

- **a marked line** is a list item that opens with its mark, `[block]` or `[advisory]`;
- **its section** is the `##` heading it sits under;
- **its name** is the content of the brackets the line ends with, before its full stop,
  read whole where brackets nest, and `None` where the line ends with none.

A page may also ask questions, under one heading (`QUESTIONS`), which a piece's short design
answers (DEC-022 point 8). A question is no line, and `items_under` reads them.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERAL_PAGE = REPO_ROOT / ".pkit/capabilities/software-engineering/good-practice.md"
KIND_PAGES = REPO_ROOT / ".pkit/capabilities/software-engineering/good-practice"
PYTHON_PAGE = REPO_ROOT / ".pkit/capabilities/software-engineering-python/good-practice.md"

#: The heading a page asks its questions under.
QUESTIONS = "Questions the short design answers"

_MARKED_LINE = re.compile(r"^- `\[(?:block|advisory)\]` (?P<text>.+)$")


class Line(NamedTuple):
    section: str
    text: str
    name: str | None


def closing_brackets(text: str) -> str | None:
    """The content of the brackets a line ends with, before its full stop, if any."""
    body = text.rstrip().removesuffix(".")
    if not body.endswith(")"):
        return None
    depth = 0
    for index in range(len(body) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(body[index], 0)
        if depth == 0:
            return body[index + 1 : -1]
    return None


def marked_lines(page: Path) -> list[Line]:
    section = ""
    lines: list[Line] = []
    for raw in page.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            section = raw.removeprefix("## ").strip()
            continue
        marked = _MARKED_LINE.match(raw)
        if marked:
            text = marked["text"]
            lines.append(Line(section, text, closing_brackets(text)))
    return lines


def sections(page: Path) -> list[str]:
    return [
        raw.removeprefix("## ").strip()
        for raw in page.read_text(encoding="utf-8").splitlines()
        if raw.startswith("## ")
    ]


def items_under(page: Path, heading: str) -> list[str]:
    """The list items of `page`'s section `heading`, as written."""
    items: list[str] = []
    section = ""
    for raw in page.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            section = raw.removeprefix("## ").strip()
        elif section == heading and raw.startswith("- "):
            items.append(raw)
    return items
