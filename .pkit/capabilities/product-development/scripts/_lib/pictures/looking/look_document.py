"""The document a researcher hands the look (DEC-010 point 2), written where that of its save is
(`note_document.WORKSPACE`): the `part` it answers, by its slug, and either a `page` alone, whose
pictures are then listed, or the `pictures` to look at, each by its page, by its caption or its own
address there, and with what is looked for:

    part: lever-machines
    pictures:
      - page: https://example.org/old-machines
        caption: The brewing lever of a 1956 machine
        looked-for: the brewing lever of a machine of the 1950s, close enough to see its handle

A picture that was taken and that nobody could look at is asked for again by its `code` alone, with
other words for what is looked for where the first are to change:

    pictures:
      - code: pic-003
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import given_document, ids
from _lib.common.plain_text import plain
from _lib.common.writes import Refused
from _lib.pictures.taking.picture_taking import Asked

KEYS = ("part", "page", "pictures")
PICTURE_KEYS = ("page", "caption", "address", "code", "looked-for")

#: The most characters of what is looked for.
LONGEST = 300


@dataclass(frozen=True)
class Wanted:
    """A picture asked for, and what is looked for in it."""

    asked: Asked
    looked_for: str


@dataclass(frozen=True)
class Again:
    """A picture that was taken, asked for again by its code, and what is looked for in it, None
    for what was looked for before."""

    code: str
    looked_for: str | None


@dataclass(frozen=True)
class Look:
    """What a researcher asks: the part, and a page whose pictures to list, or the pictures to look
    at."""

    part: str
    page: str | None
    pictures: tuple[Wanted | Again, ...]

    @property
    def pages(self) -> int:
        """How many pages it asks for."""
        if self.page is not None:
            return 1
        return len({each.asked.page for each in self.pictures if isinstance(each, Wanted)})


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
    wanted = tuple(_wanted(each, index, where) for index, each in enumerate(pictures, start=1))
    codes = [each.code for each in wanted if isinstance(each, Again)]
    if len(set(codes)) < len(codes):
        raise Refused(f"`{where}`: its `pictures` name one picture twice")
    return Look(part, None, wanted)


def _wanted(entry: Mapping[str, Any], index: int, where: str) -> Wanted | Again:
    def said(key: str) -> str:
        return " ".join(plain(given_document.words(entry, key, "pictures", index, where)).split())

    if "code" in entry:
        if not ids.is_picture_code(entry["code"]) or not entry.keys() <= {"code", "looked-for"}:
            raise Refused(
                f"`{where}`: its `pictures` entry {index} asks again for a picture by its `code` "
                f"alone, such as `pic-003`, with `looked-for` where that is to change"
            )
        again = "looked-for" in entry
        return Again(entry["code"], _looked_for(said, index, where) if again else None)
    if ("caption" in entry) == ("address" in entry):
        raise Refused(
            f"`{where}`: its `pictures` entry {index} says which picture of the page it is by its "
            f"`caption` or by its `address`, one of them"
        )
    which = "caption" if "caption" in entry else "address"
    looked_for = _looked_for(said, index, where)
    return Wanted(Asked(said("page"), **{which: said(which)}), looked_for)


def _looked_for(said: Callable[[str], str], index: int, where: str) -> str:
    looked_for = said("looked-for")
    if len(looked_for) > LONGEST:
        raise Refused(
            f"`{where}`: its `pictures` entry {index} says what is looked for in "
            f"{len(looked_for)} characters, and it takes {LONGEST}"
        )
    return looked_for
