"""The commands by which a field place is judged and written, as the lines the person reads name
them (product-development DEC-017 point 4). Those lines are held to the person's yes, so the command
that judges and the one that writes take them from here."""

from __future__ import annotations

import shlex
from dataclasses import dataclass

#: The flags that have what was judged already judged once more, that list all that was found, that
#: have a place judged as it is kept, and that have the setting aside of a thing judged.
AGAIN = "--again"
FINDINGS = "--findings"
AS_IT_STANDS = "--as-it-stands"
JUDGE = "--judge"


@dataclass(frozen=True)
class Commands:
    """The command that has something `judge`d, the one that lists all that was found, and the one
    that writes it, empty where nothing is to write."""

    judge: str
    listed_by: str
    write: str = ""


def of_draft(place_id: str) -> Commands:
    """Those of the draft of the place `place_id`."""
    judge = f"pkit product place judge {place_id}"
    return Commands(judge, f"{judge} {FINDINGS}", f"pkit product place write {place_id}")


def as_it_stands(place_id: str) -> Commands:
    """Those of the place `place_id` as it is kept."""
    judge = f"pkit product place judge {place_id} {AS_IT_STANDS}"
    return Commands(judge, f"{judge} {FINDINGS}")


def of_setting_aside(thing_id: str, why: str, replaced_by: str | None) -> Commands:
    """Those of setting aside the used thing `thing_id`, as the person asked for it. The one that
    lists names no `why`, since another why changes nothing of what was found."""
    asked = f"pkit product place set-aside {thing_id}"
    instead = f" --replaced-by {shlex.quote(replaced_by)}" if replaced_by is not None else ""
    write = f"{asked} --why {shlex.quote(why)}{instead}"
    return Commands(f"{write} {JUDGE}", f'{asked} --why "<why>"{instead} {FINDINGS}', write)
