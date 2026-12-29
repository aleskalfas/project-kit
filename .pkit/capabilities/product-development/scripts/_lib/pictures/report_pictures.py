"""The pictures a report keeps, taken by the save from what the look kept (DEC-010 points 1 and 2).
The researcher's document names each by its code alone, so every word about it, its address, its
caption and its description, comes from the page's markup and the viewer, and none from the
researcher but an owner or a licence the page's text names. From them the save writes the report's
own entries, an evidence record of each page, and the record of the report's pictures beside it."""

from __future__ import annotations

import dataclasses
import hashlib
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_yes
from _lib.pictures.looking import picture_description
from _lib.pictures.part_pictures import Ledger, PartPictures
from _lib.research import notes
from _lib.research.note_document import CODE, RIGHTS_KEYS, Document

#: How many characters of a page's title stand in its record's slug.
_TITLED = 40


@dataclasses.dataclass(frozen=True)
class Chosen:
    """What the save makes of a report's document: the document, each picture the look kept filled
    in; those pictures, by their codes, as the record holds them; the part's folder; and the report
    on the part that was saved before, whose the part's pictures are, None where there is none."""

    document: Document
    pictures: Mapping[str, Mapping[str, Any]]
    part: PartPictures
    earlier: str | None

    def record(self, report: str) -> dict[str, Any] | None:
        """The record of the pictures of the new `report`, None where it keeps none that was looked
        for through the look. Raises Refused where they are an earlier report's."""
        if not self.pictures:
            return None
        if self.earlier is not None:
            raise Refused(
                f"the pictures of the part `{self.part.part}` are its saved report's, "
                f"`{self.earlier}`: link this report's by their pages, without a `code`"
            )
        return {
            "pkit_schema": layout.REPORT_PICTURES,
            "schema_version": 1,
            "report": ids.reference(ids.NOTE_NAMESPACE, report),
            "pictures": [
                field_pictures.recorded(report, code, picture)
                for code, picture in self.pictures.items()
            ],
        }

    def leave(self, report: str) -> int:
        """Once `report` is saved, remove the files of the part's pictures it does not keep, and
        return how many. Where they are an earlier report's, none is touched."""
        if self.earlier not in (None, report):
            return 0
        return self.part.saved_with(report, self.pictures)


def saved_before(held: Holdings, part: PartPictures, ledger: Ledger) -> str | None:
    """The report on `part` that is saved, whose the pictures of `ledger` are, None where there is
    none."""
    return ledger.report or notes.report_on(held, part.exploration, part.part)


def chosen(root: Path, held: Holdings, exploration: str, document: Document) -> Chosen:
    """What `document`, a report's on a part of `exploration`, keeps of what the part's looks kept.
    Raises Refused for a code they did not keep or that stands twice, a file that is gone or was
    changed since, and more pictures than the person lets the part keep."""
    part = PartPictures(root, exploration, str(document.part))
    ledger = part.read()
    earlier = saved_before(held, part, ledger)
    codes = [str(each[CODE]) for each in document.pictures if CODE in each]
    if not codes:
        return Chosen(document, {}, part, earlier)
    if len(set(codes)) < len(codes):
        raise Refused("the document's `pictures` name one picture twice")
    keep = picture_yes.keeps(held, exploration, part.part) or 0
    if len(codes) > keep:
        raise Refused(
            f"the document keeps {len(codes)} pictures that were looked at, and the person lets "
            f"this part keep {keep}: leave out those that show least of what you looked for"
        )
    pictures = {
        str(each[CODE]): field_pictures.named_by_page(
            part.kept(ledger, str(each[CODE])), *(each.get(key) for key in RIGHTS_KEYS)
        )
        for each in document.pictures
        if CODE in each
    }
    pages = _pages(pictures)
    entries = [
        _entry(each, pictures[each[CODE]], pages) if CODE in each else each
        for each in document.pictures
    ]
    filled = dataclasses.replace(document, pictures=tuple(entries), pages=tuple(pages.values()))
    return Chosen(filled, pictures, part, earlier)


def _entry(
    named: Mapping[str, Any],
    picture: Mapping[str, Any],
    pages: Mapping[tuple[str, str], Mapping[str, Any]],
) -> dict[str, Any]:
    """The report's own entry of `picture`, which its document `named`: its code, its page by that
    page's record, its address and caption with their mark, and what was seen in it, or why nobody
    looked."""
    entry = {
        **named,
        field_pictures.PAGE: pages[_page(picture)]["id"],
        field_pictures.ADDRESS: picture[field_pictures.ADDRESS],
        field_pictures.CAPTION: picture[field_pictures.CAPTION],
        "note": field_pictures.READ,
    }
    if description := picture.get(field_pictures.DESCRIPTION):
        entry[field_pictures.DESCRIPTION] = description[picture_description.VISIBLE]
    else:
        entry[field_pictures.NOT_LOOKED_AT] = picture[field_pictures.NOT_LOOKED_AT][
            field_pictures.WORDS
        ]
    return entry


def with_second_looks(
    note: Mapping[str, Any], pictures: Mapping[str, Mapping[str, Any]]
) -> dict[str, Any]:
    """The report `note` with what it says of each of `pictures`, by their codes, as the record now
    holds them, each with the description of a second look."""
    return {
        **note,
        notes.PICTURES: [
            _seen_anew(each, pictures[each[CODE]]) if each.get(CODE) in pictures else each
            for each in notes.picture_entries(note)
        ],
    }


def _seen_anew(entry: Mapping[str, Any], picture: Mapping[str, Any]) -> dict[str, Any]:
    kept = {key: said for key, said in entry.items() if key != field_pictures.NOT_LOOKED_AT}
    return {
        **kept,
        field_pictures.DESCRIPTION: picture[field_pictures.DESCRIPTION][
            picture_description.VISIBLE
        ],
        notes.SECOND_LOOK: picture[notes.SECOND_LOOK],
    }


# --- the record of a page ----------------------------------------------------------------------


def _page(picture: Mapping[str, Any]) -> tuple[str, str]:
    """The page of `picture` by its address, and the day it was read."""
    return picture[field_pictures.PAGE][field_pictures.ADDRESS], _day(picture)


def _day(picture: Mapping[str, Any]) -> str:
    return str(picture[field_pictures.FETCHED_AT])[:10]


def _pages(
    pictures: Mapping[str, Mapping[str, Any]],
) -> dict[tuple[str, str], Mapping[str, Any]]:
    """An evidence record of each page a picture was taken from, whose excerpt is the captions read
    there."""
    captions: dict[tuple[str, str], list[str]] = {}
    titles: dict[tuple[str, str], str] = {}
    for picture in pictures.values():
        page, caption = _page(picture), picture[field_pictures.CAPTION]
        titles[page] = picture[field_pictures.PAGE][field_pictures.TITLE]
        if caption not in captions.setdefault(page, []):
            captions[page].append(caption)
    return {page: _record(page, titles[page], "\n".join(captions[page])) for page in captions}


def _record(page: tuple[str, str], title: str, excerpt: str) -> dict[str, Any]:
    """The record of `page`. Its slug holds a digest of all it says, so a page read again to other
    words is another record, and one read alike is the one held already."""
    address, day = page
    told = hashlib.sha256("\n".join((address, day, title, excerpt)).encode()).hexdigest()[:8]
    named = re.sub(r"[^a-z0-9]+", "-", title.lower())[:_TITLED].strip("-") or "page"
    record = {"id": f"{named}-{told}", "source_url": address, "fetched_at": day}
    if title:
        record["title"] = title
    return {**record, "excerpt": excerpt, "note": field_pictures.READ}
