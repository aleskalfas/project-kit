"""Whether a published piece's current copy carries the position its next export would give
it (visual-communication DEC-085 points 3 and 5).

- **What the copy carries** is read from the paths the record of exports names
  (`current_copy.carried`), never from a name worked out from the series' order today.
- **What the next export would give it** (`due`): the position the piece's series gives it
  now, where the piece's top declares that its copy carries it, and none otherwise, read as
  an export reads them (`series_standing.position`, `layout.carries_position`).
- **The finding** (`findings`). Where the two differ as text, `01` against `001` among them,
  it asks the piece's author for attention until the export renames the copy: a change of
  order or of width, the piece put into a series or taken out, or a top or a lock that
  changes what the top declares. A series that fails the check gives no position here, since
  an export refuses it, and the series' own findings name it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import current_copy, layout, series_standing
from _lib import pipeline as pl
from _lib.findings import ATTENTION, AUTHOR, Finding

#: The finding on a copy whose position differs from the one its next export would give it.
CODE = "current-copy-position"


def due(piece: pl.Piece, top: Mapping[str, Any] | None) -> str | None:
    """The text of the position the next export of `piece` would give its current copy, such
    as `01`, where `top`, the data of the piece's top, declares that its copy carries it;
    None where it would give none. Raises Refused where a series that lists the piece fails
    the check, since an export refuses then."""
    position = series_standing.position(piece)
    return position.text if position is not None and layout.carries_position(top) else None


def findings(
    piece: pl.Piece, entry: Mapping[str, Any], top: Mapping[str, Any] | None
) -> list[Finding]:
    """The finding on the published piece's own current copy `entry` where the position it
    carries differs from the one its next export would give it (`due`), `top` being the
    data of the piece's top, None where it cannot be read, which no export reads either."""
    if top is None:
        return []
    try:
        given = due(piece, top)
    except pl.Refused:
        return []
    held = current_copy.carried(entry)
    if held == given:
        return []
    said = (
        f"the current copy of `{piece.name}` {_carries(held)}, and its next export would give "
        f"it {_named(given)}"
    )
    fix = (
        f"run `pkit visual export {piece.name}`, which renames the copy; at a place, it names "
        f"each old file it leaves there, which you remove once no page shows it"
    )
    return [
        Finding(
            CODE,
            ATTENTION,
            said,
            file=piece.file(pl.EXPORTS_FILE),
            where=current_copy.FIELD,
            fix=fix,
            who=AUTHOR,
        )
    ]


def _carries(text: str | None) -> str:
    return "carries no position" if text is None else f"carries the position `{text}`"


def _named(text: str | None) -> str:
    return "none" if text is None else f"`{text}`"
