"""The document a researcher hands the look (DEC-010 point 2), written where that of its save is
(`note_document.WORKSPACE`): the `part` it answers, by its slug, and either a `page` alone, whose
pictures are then listed, or the `pictures` to look at, each by its page, by its caption or its own
address there, and with what is looked for:

    part: lever-machines
    pictures:
      - page: https://example.org/old-machines
        caption: The brewing lever of a 1956 machine
        looked-for: the brewing lever of a machine of the 1950s, close enough to see its handle
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import given_document, ids
from _lib.picture_taking import Asked
from _lib.plain_text import plain
from _lib.writes import Refused

KEYS = ("part", "page", "pictures")
PICTURE_KEYS = ("page", "caption", "address", "looked-for")

#: The most characters of what is looked for.
LONGEST = 300


@dataclass(frozen=True)
class Wanted:
    """A picture asked for, and what is looked for in it."""

    asked: Asked
    looked_for: str


@dataclass(frozen=True)
class Look:
    """What a researcher asks: the part, and a page whose pictures to list, or the pictures to look
    at."""

    part: str
    page: str | None
    pictures: tuple[Wanted, ...]

    @property
    def pages(self) -> int:
        """How many pages it asks for."""
        return 1 if self.page is not None else len({each.asked.page for each in self.pictures})


def read(text: str, where: str, most: int) -> Look:
    """What the document `text`, the file `where`, asks, of `most` pictures at the most. Raises
    Refused where it is none."""
    data = given_document.mapping(text, where, KEYS)
    part = data.get("part")
    if not isinstance(part, str) or not ids.is_segment(part):
        raise Refused(
            f"`{where}`: its `part` is no slug of lower-case words joined by single hyphens, such "
            f"as `lever-machines`"
        )
    if ("page" in data) == ("pictures" in data):
        raise Refused(
            f"`{where}` gives either a `page`, to list its pictures, or the `pictures` to look at"
        )
    if "page" in data:
        page = data["page"]
        if not isinstance(page, str) or not page.strip():
            raise Refused(f"`{where}`: its `page` is no address")
        return Look(part, page.strip(), ())
    pictures = given_document.entries(data["pictures"], "pictures", PICTURE_KEYS, where)
    if not 0 < len(pictures) <= most:
        raise Refused(f"`{where}`: one look asks for one to {most} pictures, not {len(pictures)}")
    return Look(
        part,
        None,
        tuple(_wanted(each, index, where) for index, each in enumerate(pictures, start=1)),
    )


def _wanted(entry: Mapping[str, Any], index: int, where: str) -> Wanted:
    def said(key: str) -> str:
        return " ".join(plain(given_document.words(entry, key, "pictures", index, where)).split())

    if ("caption" in entry) == ("address" in entry):
        raise Refused(
            f"`{where}`: its `pictures` entry {index} says which picture of the page it is by its "
            f"`caption` or by its `address`, one of them"
        )
    looked_for = said("looked-for")
    if len(looked_for) > LONGEST:
        raise Refused(
            f"`{where}`: its `pictures` entry {index} says what is looked for in "
            f"{len(looked_for)} characters, and it takes {LONGEST}"
        )
    which = "caption" if "caption" in entry else "address"
    return Wanted(Asked(said("page"), **{which: said(which)}), looked_for)
