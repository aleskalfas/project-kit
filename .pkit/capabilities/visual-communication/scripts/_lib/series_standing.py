"""The position a piece takes from its series when a command acts on it, and the refusal of
a series that fails the check (visual-communication DEC-085 points 3 and 4).

- **A piece in no series** takes no position.
- **A piece in a series** takes the position the series gives it at the time the command
  runs (`series.positions`).
- **Not from a failing series.** Where a series that lists the piece fails the check on any
  finding, its pins' among them (`series_pins`), the command refuses and names each finding,
  whichever the finding is: one rule for all of them, though only some leave the piece no
  sure position. A finding that asks for attention, such as a series with no piece, refuses
  nothing.

A series file that cannot be read as a series lists no piece here: the check reports it.
"""

from __future__ import annotations

from _lib import pipeline as pl
from _lib import series, series_pins
from _lib.findings import FAILS, Finding


def position(piece: pl.Piece) -> series.Position | None:
    """The position `piece` takes from its series, or None where no series lists it. Raises
    Refused where a series that lists it fails the check, naming each failing finding."""
    root, location = piece.root, piece.location
    listing = [
        each
        for each in series.read_all(root, location)
        if any(entry.piece == piece.name for entry in each.entries)
    ]
    if not listing:
        return None
    files = {each.file for each in listing}
    # A piece two series list fails at the second alone, which lists it too, so reading the
    # findings of every series that lists it finds that one whatever the order.
    pieces = pl.piece_names(root, location)
    failing = [
        finding
        for finding in (
            *series.findings(root, location, pieces),
            *series_pins.findings(root, location, pieces),
        )
        if finding.level == FAILS and finding.file in files
    ]
    if failing:
        said = "; ".join(_said(finding) for finding in failing)
        raise pl.Refused(
            f"the series of `{piece.name}` fails the check, and a piece takes its position "
            f"only from a series that passes: {said}. Mend the series, then run again"
        )
    return series.positions(root, location)[piece.name]


def _said(finding: Finding) -> str:
    """A failing finding in words: where it lies, its label, what it found and its fix."""
    where = f"{finding.file}#{finding.where}" if finding.where else finding.file
    return f"{where} [{finding.code}]: {finding.message} — {finding.fix}"
