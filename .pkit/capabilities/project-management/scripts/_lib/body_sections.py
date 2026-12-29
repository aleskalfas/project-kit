"""The capability's one section reader ([pkit:ADR-109] point 7).

A body's section is read here, and in no other place, for each new reading of
one. :func:`read` reads every second-level section of a given title, each up to
the next heading of the first or second level. It reads outside HTML comments,
fenced code blocks, code spans and the provenance footer, and gives:

- **the section's lines,** as read, blank ones left out
- **each typed line** of a given label, as
  [project-management:DEC-085-issue-waits] point 1 shapes it: an optional list
  marker, the label and a colon, then the first reference. A line records one
  issue, the first it names, so what its words go on to name is explanation.
  A first reference to another repository's issue (``owner/repo#N``), or to an
  issue by its URL, makes a typed line that names no issue of the repository.
- **each declaration,** a line of the label with the word ``nothing`` in place
  of the reference (DEC-085 point 6). It is no typed line, and names no wait,
  whatever issue its words go on to name.
- **each line of the label that names neither** an issue nor ``nothing``, which
  is no typed line and no declaration
- **the issues the section names,** each ``#N`` in the order it first appears,
  save another repository's issue, an issue named by its URL, and the issue
  itself. A number that is no open issue is still named: what it holds is the
  caller's to judge.

The label and ``nothing`` are matched whatever their case. Other readings of a
body's sections, such as the use cases a body cites, the criteria and Doc impact
boxes, and a template's leftovers, keep rules of their own (ADR-109 point 7).

:func:`value_of` gives what a line of a label says after its colon, for a line
whose reference is no issue, such as the ``Builds:`` and ``Watches:`` lines of an
issue's ``## Deferred builds`` section, which ``_lib/build_claims`` reads
([project-management:DEC-087-deferred-builds-claimed] point 1).

:func:`kind_of` tells what one line of a section is, and :func:`locate` where the
sections of a title lie in a body, line by line, so the section writer
(``_lib/wait_lines``) rewrites a line only as this reader reads it.
:func:`references` gives where in one line each issue it names lies, so a caller
that reads what a line says of each issue, as the conversion of waits does
(``_lib/wait_conversion``), reads the issues as this reader counts them.

This module carries the one pattern that matches a ``<Label>: #<N>`` line,
which the parent-reading guard excepts: it reads lines inside a section, never a
first line, and a typed line's label holds a space that no label the first-line
reader (``_lib/body_parent_ref``) takes holds.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from _lib import provenance
from _lib.body_rules import lines_outside_fences, numbered_lines_outside_fences

_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
#: ``#N`` where no word character, slash or ampersand comes before it: ``a/b#12``
#: names another repository's issue and ``&#12;`` is an HTML entity.
_REFERENCE = re.compile(r"(?<![\w/&])#(\d{1,9})\b")

#: An optional list marker, bulleted or numbered, before a line's label.
_MARKER = r"^\s*(?:[-*+]|\d{1,9}[.)])?\s*"
#: What follows a typed line's label: the colon, then an issue of this
#: repository as its first reference.
_TYPED_ISSUE = re.compile(r":\s*#(?P<issue>\d{1,9})\b")
#: What follows a declaration's label: the colon, then the word ``nothing``.
_NOTHING = re.compile(r":\s*nothing\b", re.IGNORECASE)
#: What follows the label of a typed line whose first reference names no issue
#: of the repository: another repository's issue, or an issue by its URL.
_ELSEWHERE = re.compile(
    r":\s*(?P<reference>[\w.-]+/[\w.-]+#\d{1,9}\b|https?://\S+?/(?:issues|pull)/\d{1,9}\b)"
)


@dataclass(frozen=True)
class TypedLine:
    """One typed line: the line as read, its first reference as written, and
    the issue of this repository it names, None where the reference names
    another repository's issue or an issue by its URL."""

    line: str
    reference: str
    issue: int | None


@dataclass(frozen=True)
class Section:
    """What :func:`read` gives of the sections of one title in a body. A body
    with no such section gives every part empty."""

    lines: tuple[str, ...] = ()
    typed: tuple[TypedLine, ...] = ()
    declarations: tuple[str, ...] = ()
    neither: tuple[str, ...] = ()
    named: tuple[int, ...] = ()


def read(body: str, title: str, *, label: str, own: int | None = None) -> Section:
    """The second-level sections of ``body`` titled ``title``, read for the
    lines of ``label``, with ``own``, the issue's own number, left out of the
    issues they name.

    The title is matched whatever its case. The module docstring says what is
    read and what each part holds."""
    text = _COMMENT.sub("", provenance.strip_footer(body or ""))
    of_label = _label_line(label)
    wanted = title.strip().lower()
    lines: list[str] = []
    typed: list[TypedLine] = []
    declarations: list[str] = []
    neither: list[str] = []
    named: list[int] = []
    inside = False
    for raw in lines_outside_fences(text):
        heading = _HEADING.match(raw)
        if heading is not None and len(heading.group(1)) <= 2:
            inside = len(heading.group(1)) == 2 and heading.group(2).lower() == wanted
            continue
        if not inside:
            continue
        line = _CODE_SPAN.sub("", raw)
        if not line.strip():
            continue
        lines.append(line)
        for match in _REFERENCE.finditer(line):
            number = int(match.group(1))
            if number != own and number not in named:
                named.append(number)
        kind = _kind(line, of_label)
        if isinstance(kind, TypedLine):
            typed.append(kind)
        elif kind == DECLARATION:
            declarations.append(line)
        elif kind == NEITHER:
            neither.append(line)
    return Section(tuple(lines), tuple(typed), tuple(declarations), tuple(neither), tuple(named))


@dataclass(frozen=True)
class Reference:
    """One issue of this repository a line names as ``#N``, and where in the line
    its ``#`` starts and its number ends."""

    number: int
    start: int
    end: int


def references(line: str) -> tuple[Reference, ...]:
    """Each issue of this repository one line of a section names, as :func:`read`
    counts it among the issues the section names, in the order the line names them:
    another repository's issue and an issue named by its URL are none. The line is
    one :func:`read` gives, its code spans and HTML comments already left out."""
    return tuple(
        Reference(int(match.group(1)), match.start(), match.end())
        for match in _REFERENCE.finditer(line)
    )


#: What :func:`kind_of` says of a line of the label that is no typed line.
DECLARATION: Literal["declaration"] = "declaration"
NEITHER: Literal["neither"] = "neither"
Kind = TypedLine | Literal["declaration", "neither"] | None


def kind_of(line: str, *, label: str) -> Kind:
    """What one line of a section is, read as :func:`read` reads it: a
    :class:`TypedLine`, :data:`DECLARATION`, :data:`NEITHER` for a line of the label
    that names neither an issue nor ``nothing``, or None for any other line. Its code
    spans and HTML comments are not read."""
    return _kind(_CODE_SPAN.sub("", _COMMENT.sub("", line)), _label_line(label))


def value_of(line: str, *, label: str) -> str | None:
    """What one line of a section says after the colon of ``label``, stripped, or None
    where it is no line of the label: an optional list marker, the label and a colon,
    as a typed line opens. A line of another kind of reference than an issue, such as
    a claim's record point, is read so. Its code spans and HTML comments are not
    read."""
    text = _CODE_SPAN.sub("", _COMMENT.sub("", line))
    head = _label_line(label).match(text)
    if head is None:
        return None
    # The label's pattern stops before the colon, which it requires next.
    return text[head.end() + 1 :].strip()


def _kind(line: str, of_label: re.Pattern[str]) -> Kind:
    head = of_label.match(line)
    if head is None:
        return None
    rest = line[head.end() :]
    if issue := _TYPED_ISSUE.match(rest):
        digits = issue.group("issue")
        return TypedLine(line, f"#{digits}", int(digits))
    if _NOTHING.match(rest):
        return DECLARATION
    if elsewhere := _ELSEWHERE.match(rest):
        return TypedLine(line, elsewhere.group("reference"), None)
    return NEITHER


@dataclass(frozen=True)
class Place:
    """Where one section lies in a body, by index among ``body.splitlines()``: its
    heading's line, the line after its last, and each of its lines :func:`read`
    reads, outside fenced code blocks and HTML comments that span lines."""

    heading: int
    end: int
    lines: tuple[int, ...]


def locate(body: str, title: str) -> tuple[Place, ...]:
    """Every second-level section of ``body`` titled ``title``, in order, each up to
    the next heading of the first or second level, as :func:`read` finds them. The
    body is read whole: a caller that keeps a provenance footer apart passes the
    body without it."""
    hidden = _lines_in_comments(body)
    wanted = title.strip().lower()
    total = len(body.splitlines())
    places: list[Place] = []
    heading: int | None = None
    held: list[int] = []
    for index, raw in sorted(numbered_lines_outside_fences(body)):
        if index in hidden:
            continue
        match = _HEADING.match(raw)
        if match is not None and len(match.group(1)) <= 2:
            if heading is not None:
                places.append(Place(heading, index, tuple(held)))
            inside = len(match.group(1)) == 2 and match.group(2).lower() == wanted
            heading, held = (index if inside else None), []
            continue
        if heading is not None:
            held.append(index)
    if heading is not None:
        places.append(Place(heading, total, tuple(held)))
    return tuple(places)


def _lines_in_comments(body: str) -> set[int]:
    """The index of each line an HTML comment that spans lines touches."""
    hidden: set[int] = set()
    for match in _COMMENT.finditer(body):
        first = body.count("\n", 0, match.start())
        last = first + match.group(0).count("\n")
        if last > first:
            hidden.update(range(first, last + 1))
    return hidden


def _label_line(label: str) -> re.Pattern[str]:
    """The start of a line of ``label``, up to its colon: an optional list
    marker, then the label, its words parted by any run of spaces."""
    words = r"\s+".join(re.escape(word) for word in label.split())
    return re.compile(rf"{_MARKER}{words}\s*(?=:)", re.IGNORECASE)
