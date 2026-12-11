"""The waits seam's section writer ([pkit:ADR-109] points 8 and 9).

[project-management:DEC-085-issue-waits] keeps three kinds of line in an issue's
``## Dependencies`` section, and this module is the one place that builds them:

- **a typed line,** ``Blocked by: #N``, a wait in the form a project selects with
  ``waits: textual`` (DEC-085 point 1)
- **the declaration** that a Task waits for nothing, ``Blocked by: nothing``
  (DEC-085 point 6), which it writes only where its caller passes it
- **a line of prose** that names an awaited issue, ``- Waits for #N, recorded as a
  blocked-by link``, which the writer adds beside each link it writes while the key
  is off in a project that selects links, since only the section holds a Task then
  (DEC-085 point 11). Its label is no typed line's, so the section reader never takes
  it for one.

It writes the typed line and the declaration plain, with no list marker, the one
form ``schemas/body-format.yaml``'s ``typed_lines`` gives every typed line. A line
of either that opens with a list marker, as one typed by hand may, is read the
same, so it is found, kept and removed as one written plain. A plain line written
directly under a list item takes a blank line before it, so it does not read as
part of the item.

:func:`write` makes every change to a body in one rewrite. It rewrites only the
lines it writes and the typed lines and declarations of the waits it removes, each
read through the capability's one section reader (``_lib/body_sections``), and
leaves the rest of the body, its provenance footer among it, as it read it. A line
already there is not written again. It also renders the section for a body not yet
filed. :func:`typed_text` and :func:`declaration_text` give the words of a line, for
a message that tells a person what to write.

No other script builds a typed line or the declaration: a guard test fails one that
does (ADR-109 point 8).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from _lib import body_sections, provenance

#: The section that holds an issue's typed lines and its declaration, and their label.
SECTION = "Dependencies"
LABEL = "Blocked by"
#: The word that, in a typed line's place, declares that a Task waits for nothing.
NOTHING = "nothing"
#: The words that open the writer's line of prose, and those that close it.
PROSE = "Waits for"
PROSE_TAIL = "recorded as a blocked-by link"
#: A line that opens a list item, bulleted or numbered.
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,9}[.)])\s")


def typed_text(reference: str) -> str:
    """A typed line's words for the awaited issue ``reference``, as ``#12``."""
    return f"{LABEL}: {reference}"


def declaration_text() -> str:
    """The declaration's words."""
    return f"{LABEL}: {NOTHING}"


def typed_line(number: int) -> str:
    """The typed line the writer writes for issue ``number``: its words, plain."""
    return typed_text(f"#{number}")


def declaration_line() -> str:
    """The declaration as the writer writes it: its words, plain."""
    return declaration_text()


def prose_line(number: int) -> str:
    """The writer's line of prose naming issue ``number``."""
    return f"- {PROSE} #{number}, {PROSE_TAIL}"


@dataclass(frozen=True)
class Change:
    """What one rewrite of a body does to its ``## Dependencies`` section: the
    typed lines and lines of prose it adds and removes, by the issue they name, and
    whether it writes or removes the declaration."""

    add_typed: tuple[int, ...] = ()
    remove_typed: tuple[int, ...] = ()
    add_prose: tuple[int, ...] = ()
    remove_prose: tuple[int, ...] = ()
    declare: bool = False
    undeclare: bool = False


def write(body: str, change: Change) -> str:
    """``body`` with ``change`` made, in one rewrite. Where nothing changes, the body
    is returned as it was given.

    Removal takes each typed line of the section whose wait names a removed issue,
    each declaration where ``undeclare``, and each of the writer's own lines of prose
    that names a removed issue. Addition skips what the section holds already: a
    typed line of the issue, the same line of prose, or a declaration. New lines go
    after the last line of the first such section, and a body with no such section
    gains one at its end, before its provenance footer."""
    head, tail = _split_footer(body)
    lines = head.splitlines()
    places = body_sections.locate(head, SECTION)
    dropped: set[int] = set()
    typed_here: set[int] = set()
    prose_here: set[str] = set()
    declared = False
    for place in places:
        for index in place.lines:
            line = lines[index]
            kind = body_sections.kind_of(line, label=LABEL)
            if isinstance(kind, body_sections.TypedLine):
                if kind.issue is not None and kind.issue in change.remove_typed:
                    dropped.add(index)
                elif kind.issue is not None:
                    typed_here.add(kind.issue)
            elif kind == body_sections.DECLARATION:
                if change.undeclare:
                    dropped.add(index)
                else:
                    declared = True
            elif line.strip() in {prose_line(number) for number in change.remove_prose}:
                dropped.add(index)
            else:
                prose_here.add(line.strip())
    added = [typed_line(n) for n in _new(change.add_typed) if n not in typed_here]
    added += [prose_line(n) for n in _new(change.add_prose) if prose_line(n) not in prose_here]
    if change.declare and not declared:
        added.append(declaration_line())
    if not dropped and not added:
        return body
    kept = [line for index, line in enumerate(lines) if index not in dropped]
    if added:
        kept = _with_added(kept, lines, dropped, places, added)
    return "\n".join(kept) + tail


def _split_footer(body: str) -> tuple[str, str]:
    """``body`` cut where its provenance footer starts, or at its end where it has
    none: the text before, blank lines at its end aside, and the rest, as it was
    given. The cut falls at the
    first line that is a sentinel, as ``provenance.strip_footer`` reads one, found
    in the body itself, so a body whose lines end in ``\\r\\n`` keeps its footer
    after the lines written."""
    cut = len(body)
    offset = 0
    for line in body.splitlines(keepends=True):
        if line.strip() in (provenance.MARKER_START, provenance.MARKER_END):
            cut = offset
            break
        offset += len(line)
    head = body[:cut].rstrip()
    return head, body[len(head) :]


def _new(numbers: tuple[int, ...]) -> list[int]:
    """``numbers`` each once, in the order given."""
    return list(dict.fromkeys(numbers))


def _with_added(
    kept: list[str],
    lines: list[str],
    dropped: set[int],
    places: tuple[body_sections.Place, ...],
    added: list[str],
) -> list[str]:
    """``kept`` with ``added`` placed after the last non-blank line of the first
    section, or in a section of their own at the end. A plain line placed directly
    under a list item takes a blank line before it, since Markdown would read it as
    part of the item."""
    if not places:
        while kept and not kept[-1].strip():
            kept.pop()
        return [*kept, *([""] if kept else []), f"## {SECTION}", "", *added]
    place = places[0]
    last = place.heading
    for index in range(place.heading + 1, place.end):
        if index not in dropped and lines[index].strip():
            last = index
    # The position of the line `last` among the kept lines.
    at = sum(1 for index in range(last + 1) if index not in dropped)
    after = kept[at:]
    if last == place.heading:
        apart = [""] if after and after[0].strip() else []
        return [*kept[:at], "", *added, *apart, *after]
    if _LIST_ITEM.match(lines[last]) and not _LIST_ITEM.match(added[0]):
        return [*kept[:at], "", *added, *after]
    return [*kept[:at], *added, *after]
