"""The names a series holds, which no new piece takes (visual-communication DEC-085 point 1,
DEC-017 point 8).

- **A series' own name.** A series' pieces export into one folder named by the series, so it
  shares its name only with a piece it lists. A new piece lies in no series, so it never takes
  a series' name. Each file of the location's `series/` holds its name, whether or not it can
  be read as a series.
- **A reserved entry's name.** A pinned entry whose piece the location lacks keeps the number
  a removed final piece left reserved (DEC-085 point 4). A new piece under its name would
  stand in that entry, and the number would lose its pin.

`pkit visual new` and `pkit visual take-up` refuse both before they write, as they refuse a
piece's name, and each refusal names the way out.

Reads the location's files alone.
"""

from __future__ import annotations

from pathlib import Path

from _lib import pipeline as pl
from _lib import series as sr


def refuse_new_piece(root: Path, location: str, name: str) -> None:
    """Raise Refused where a series of `location` holds `name`, the name of a new piece, as
    its own name or as the name of an entry a removed final piece left reserved."""
    if name in sr.names(root, location):
        raise pl.Refused(
            f"the series `{name}` takes the name `{name}`, at {sr.file_of(location, name)}, and "
            f"a series shares its name only with a piece it lists, since its pieces export into "
            f"one folder named by the series: give the new piece another name, or give the "
            f"series another name"
        )
    for series in sr.read_all(root, location):
        for entry in series.entries:
            pinned = entry.piece == name and entry.pin is not None
            if pinned and name not in pl.piece_names(root, location):
                raise pl.Refused(
                    f"the series `{series.name}` keeps the entry `{name}` pinned at "
                    f"{entry.pin}, the number a removed final piece left reserved, and a new "
                    f"piece under that name would stand in that entry, so the number would lose "
                    f"its pin: give the new piece another name"
                )
