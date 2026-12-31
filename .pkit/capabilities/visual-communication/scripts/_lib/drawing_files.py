"""The file of a drawing, found and judged where it lies: the `pictures/` folder of a library's
version or of a piece (visual-communication DEC-097 points 1 and 6).

It is found as a picture file is (`pictures.Folder`), by its bare name among the files version
control lists there, no link and none a large-file store keeps, and then read as a drawing
(`svg_drawings`). Each finding fails, and lies in the piece for a piece's drawing, or in the
version for a library's, so it asks for attention where that version is released. A final
piece's drawing takes no finding (DEC-002 point 7).
"""

from __future__ import annotations

from dataclasses import dataclass

from _lib import pictures, svg_drawings
from _lib.findings import FAILS, Finding

#: A drawing's bare name, in words, for a finding's message.
BARE_NAME = "lower-case letters, digits and hyphens, from a letter, then `.svg`"


#: The labels of the findings that leave a drawing unread. A picture file shares all but the
#: first.
UNREAD = (
    svg_drawings.UNREADABLE,
    pictures.NAME,
    pictures.MISSING,
    pictures.LINK,
    pictures.UNLISTED,
    pictures.STORED,
    pictures.UNREADABLE,
)


@dataclass(frozen=True)
class Judged:
    """A drawing's file judged: the drawing, or None where it cannot be read as one; and what
    breaks a point of DEC-097 in it."""

    drawing: svg_drawings.Drawing | None
    findings: tuple[Finding, ...] = ()


def judge(folder: pictures.Folder, name: object, *, named: str, file: str, where: str) -> Judged:
    """The drawing `name` names in `folder`, which `named` gives in words, as "the image
    `scene`", at `where` in `file`. A finding on the name lies there, and one on the file at the
    file."""
    if not isinstance(name, str) or not svg_drawings.is_bare_name(name):
        return _judged(
            folder,
            Finding(
                pictures.NAME,
                FAILS,
                f"{named} names `{name}`, which is no drawing's bare name: {BARE_NAME}",
                file=file,
                where=where,
                fix=f"name a file of `{pictures.FOLDER}/` by its bare name",
                library=folder.library,
            ),
        )
    unheld = folder.unheld(name, named=named, file=file, where=where)
    return read(folder, name) if unheld is None else _judged(folder, unheld)


def read(folder: pictures.Folder, name: str) -> Judged:
    """The drawing the file `name` that `folder` lists holds."""
    data = folder.bytes_of(name)
    if isinstance(data, Finding):
        return _judged(folder, data)
    try:
        drawing = svg_drawings.read(data)
    except svg_drawings.Unreadable as unreadable:
        return _judged(folder, _on_file(folder, name, unreadable.problem))
    found = tuple(_on_file(folder, name, problem) for problem in drawing.problems)
    return Judged(drawing, () if folder.final else found)


def _on_file(folder: pictures.Folder, name: str, problem: svg_drawings.Problem) -> Finding:
    return Finding(
        problem.code,
        FAILS,
        f"the drawing `{name}` {problem.message}",
        file=folder.path(name),
        fix=problem.fix,
        library=folder.library,
    )


def _judged(folder: pictures.Folder, finding: Finding) -> Judged:
    return Judged(None, () if folder.final else (finding,))
