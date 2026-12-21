"""What the check finds of a piece's catalogue (visual-communication DEC-092 points 1, 2 and
5), beside the check of its content against the components it fills.

- **`cases` on a piece whose top marks no list as its catalogue's** fails at the piece's
  `cases`: no list draws the cases it sets (`CASES_UNMARKED`).
- **A state on an item of the marked list, or on the list's component field,** fails at the
  state: the cases choose it (`CASES_STATE`).
- **An item whose component takes ends** fails at the item: a tie is drawn only between its
  ends, so the catalogue shows one within a component that holds it (`CASES_TIE`).
- **What the list leaves out is stated** (`CASES_UNLISTED`): each component that no item
  names, of each library an item draws from, the brand among them where an item draws one
  of its parts, and the piece's own where an item draws one of its components. It counts no
  library those build on, and leaves out tops, a brand's drawings of layouts, which content
  never places, and components that take ends. It is stated once, at the list in the
  content of the piece's source language, naming what any of its languages lists.

The engine leaves out of `:cases` each item these refuse, and draws no item's own state, so
the scene says nothing of them twice (`catalogue.entries`).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import catalogue, layout
from _lib import pipeline as pl
from _lib.env import UnreadableComponent
from _lib.findings import FACT, FAILS, Finding
from _lib.names import PIECE, is_id

#: The findings on a piece's catalogue (DEC-092 points 1, 2 and 5).
CASES_UNMARKED = "cases-unmarked"
CASES_STATE = "cases-state"
CASES_TIE = "cases-tie"
CASES_UNLISTED = "cases-unlisted"


def marked_field(data: Any) -> str | None:
    """The list field a top component's data marks as its catalogue's (DEC-092 point 1), as
    the engine reads it (`catalogue.marked_list`); None where it marks none, or is no top."""
    if not isinstance(data, Mapping) or "layouts" not in data:
        return None
    fields = data.get("fields")
    properties = fields.get("properties") if isinstance(fields, Mapping) else None
    if not isinstance(properties, Mapping):
        return None
    lists = {name for name, schema in properties.items() if layout.is_list(schema)}
    return catalogue.marked_list(properties, lists)


def findings(project: pl.Project) -> list[Finding]:
    """What the check finds of the piece's catalogue: `cases` where its top marks no list as
    its catalogue's, and else, in each language, each state an item or the list's component
    field gives and each item that names a tie, then each component the list leaves out."""
    piece = project.piece
    top = _data(project, piece.top)
    marked = marked_field(top)
    if marked is None:
        if catalogue.FIELD not in piece.data:
            return []
        return [
            Finding(
                CASES_UNMARKED,
                FAILS,
                f"`{piece.name}` names `{catalogue.FIELD}`, and its top `{piece.top}` marks no "
                "list as its catalogue's, so no list draws the cases it sets",
                file=piece.file(pl.PIECE_FILE),
                where=catalogue.FIELD,
                fix=f"leave out `{catalogue.FIELD}`, or start the piece from a top that marks its "
                "catalogue's list, such as `foundations/catalogue`",
            )
        ]
    found: list[Finding] = []
    named: set[str] = set()
    field = layout.list_fields(top).get(marked, layout.ListFields(None, {})).component
    for language, content in piece.contents.items():
        file = piece.file(pl.content_file(language))
        given = content.get(field) if field is not None else None
        by_field = given.get("use") if isinstance(given, Mapping) else None
        if isinstance(given, Mapping) and catalogue.STATE in given:
            found.append(_state(file, f"{field}.{catalogue.STATE}", f"the field `{field}`"))
        listed = content.get(marked)
        for place, item in enumerate(listed if isinstance(listed, list) else [], start=1):
            if not isinstance(item, Mapping):
                continue
            at = f"{marked}[{item['id']}]" if is_id(item.get("id")) else f"{marked}#{place}"
            if catalogue.STATE in item:
                found.append(_state(file, f"{at}.{catalogue.STATE}", f"the item `{at}`"))
            use = item.get("use", by_field)
            if not isinstance(use, str):
                continue
            named.add(use)
            if (_data(project, use) or {}).get("ends") is True:
                found.append(_tie(file, at, use))
    source = piece.file(pl.content_file(piece.languages[0]))
    return [*found, *_unlisted(project, named, source, marked)]


def _state(file: str, where: str, what: str) -> Finding:
    return Finding(
        CASES_STATE,
        FAILS,
        f"{what} gives a state, and the catalogue's cases choose each item's state",
        file=file,
        where=where,
        fix="take the state off, and spread the states under the piece's `cases`",
    )


def _tie(file: str, where: str, use: str) -> Finding:
    return Finding(
        CASES_TIE,
        FAILS,
        f"the item `{where}` names `{use}`, a tie, which is drawn only between its ends",
        file=file,
        where=where,
        fix="list a component that holds the tie instead, which shows it",
    )


def _unlisted(project: pl.Project, named: set[str], file: str, marked: str) -> list[Finding]:
    """A fact for each component that no item names, of each library an item draws from,
    the piece's own among them (DEC-092 point 1)."""
    found = []
    for library in sorted({use.partition("/")[0] for use in named}):
        for use in _components_of(project, library):
            if use in named:
                continue
            data = _data(project, use)
            if data is None or "layouts" in data or "draws" in data or data.get("ends") is True:
                continue
            found.append(
                Finding(
                    CASES_UNLISTED,
                    FACT,
                    f"no item of `{marked}` names `{use}`, a component of a library the "
                    "catalogue draws from, so it draws none of its cases",
                    file=file,
                    where=marked,
                )
            )
    return found


def _components_of(project: pl.Project, library: str) -> list[str]:
    """Each component of `library` at the version the lock names, or of the piece where it
    is the piece's own, by its use, in the order of their names; none where the project does
    not hold the version, which the lock's check reports."""
    if library == PIECE:
        folder = project.piece.folder / pl.COMPONENTS
    else:
        try:
            folder = project.version_folder(library) / pl.COMPONENTS
        except pl.Refused:
            return []
    if not folder.is_dir():
        return []
    return [f"{library}/{path.stem}" for path in sorted(folder.glob("*.yaml"))]


def _data(project: pl.Project, use: str) -> Mapping[str, Any] | None:
    """A component's data, as the engine reads it; None where there is none, or its file
    cannot be read, which the scene reports."""
    try:
        return project.env.component(use)
    except (KeyError, UnreadableComponent):
        return None
