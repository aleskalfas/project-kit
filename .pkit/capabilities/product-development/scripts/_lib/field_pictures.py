"""A field picture as the capability keeps it (DEC-010 points 1 and 7): where it was found, by the
page's markup alone, its file, its rights, each with where that came from, and its description, or
why nobody looked at it. The look keeps it in this shape until the part's report is saved, and the
report's record of pictures then holds it, with its id."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from _lib import ids
from _lib.picture_taking import Taken
from _lib.picture_viewer import NotLooked, ToLookAt
from _lib.reading import as_mapping, as_text

#: The honest mark of what the command read in a page's markup, on the page's evidence record and on
#: the picture's caption (DEC-010 point 2).
READ = "read from the page's markup by the capability's command"

#: What stands for a caption where the page has no words with the picture.
NO_WORDS = "(the page has no words with this picture)"

#: The keys of a picture.
ID = "id"
PAGE = "page"
ADDRESS = "address"
TITLE = "title"
CAPTION = "caption"
LOOKED_FOR = "looked-for"
FETCHED_AT = "fetched-at"
FILE = "file"
KIND = "kind"
SHA256 = "sha256"
RIGHTS = "rights"
OWNER = "owner"
LICENCE = "licence"
NOTICE = "notice"
NAME = "name"
FROM = "from"
DESCRIPTION = "description"
NOT_LOOKED_AT = "not-looked-at"
WHY = "why"
WORDS = "words"
#: What the program behind a missing look told, kept on this computer alone.
TOLD = "told"
IN_PROJECT = "in-project"
#: Who removed the picture and the day, where the person did.
REMOVED = "removed"
#: Who said yes to a description of a second look, and the day (DEC-013 point 3).
SECOND_LOOK = "second-look"

#: Where an owner or a licence came from: the fields of the picture's file, the page's text, as the
#: researcher's fetching tool gave it, or the person, who opened the page.
FROM_FILE = "file"
FROM_PAGE = "page"
FROM_PERSON = "person"

#: The suffix of the file of each kind.
SUFFIXES = {"jpeg": ".jpg", "png": ".png"}


def found(taken: Taken, looked_for: str, at: datetime) -> dict[str, Any]:
    """The picture `taken` at `at`, with what is looked for in it, before anyone looked."""
    file = taken.redrawn
    named = ((OWNER, file.owner), (LICENCE, file.licence))
    rights: dict[str, Any] = {
        key: [{NAME: name, FROM: FROM_FILE}] if name else [] for key, name in named
    }
    if file.notice:
        rights[NOTICE] = file.notice
    return {
        PAGE: {ADDRESS: taken.page, TITLE: taken.page_title},
        ADDRESS: taken.address,
        CAPTION: taken.shown.words or NO_WORDS,
        LOOKED_FOR: looked_for,
        FETCHED_AT: at.isoformat(timespec="seconds"),
        FILE: {
            KIND: file.kind,
            "width": file.width,
            "height": file.height,
            SHA256: digest(file.image),
        },
        RIGHTS: rights,
    }


def looked_at(picture: Mapping[str, Any], seen: Mapping[str, Any] | NotLooked) -> dict[str, Any]:
    """`picture` with what a look at it came to: its description, or why it has none, in place of
    why it had none before."""
    before = {key: value for key, value in picture.items() if key != NOT_LOOKED_AT}
    if isinstance(seen, NotLooked):
        return {**before, NOT_LOOKED_AT: {WHY: seen.why, WORDS: str(seen), TOLD: seen.told}}
    return {**before, DESCRIPTION: dict(seen)}


def to_look_at(picture: Mapping[str, Any], file: Path) -> ToLookAt:
    """`picture`, whose file lies at `file`, as the viewer is handed it."""
    kept, caption = picture[FILE], picture[CAPTION]
    return ToLookAt(
        file,
        kept[KIND],
        (kept["width"], kept["height"]),
        "" if caption == NO_WORDS else caption,
        picture[LOOKED_FOR],
    )


def why_not_looked_at(picture: Mapping[str, Any]) -> str | None:
    """Why nobody looked at `picture`, by `picture_viewer`'s name for it, None where somebody
    did."""
    missing = picture.get(NOT_LOOKED_AT)
    return None if missing is None else str(missing[WHY])


def digest(image: bytes) -> str:
    return hashlib.sha256(image).hexdigest()


def named_by_page(
    picture: Mapping[str, Any], owner: str | None, licence: str | None
) -> dict[str, Any]:
    """`picture` with the owner and the licence its page's text names, before what its file
    does."""
    rights = dict(picture[RIGHTS])
    for key, name in ((OWNER, owner), (LICENCE, licence)):
        if name:
            rights[key] = [{NAME: name, FROM: FROM_PAGE}, *rights[key]]
    return {**picture, RIGHTS: rights}


def kind_of(picture: Mapping[str, Any]) -> str | None:
    """The kind of the file of `picture`, or None where its record names none the look keeps."""
    kind = as_text(as_mapping(picture.get(FILE)).get(KIND))
    return kind if kind in SUFFIXES else None


def file_name(code: str, kind: str) -> str:
    """The name of the file, of the kind `kind`, of the picture whose code is `code`."""
    return f"{code}{SUFFIXES[kind]}"


def recorded(report: str, code: str, picture: Mapping[str, Any]) -> dict[str, Any]:
    """`picture` as the record of the pictures of `report` holds it, its file on this computer
    alone, and nothing in it that names this computer's paths."""
    held = {ID: ids.picture_id(report, code), **picture, IN_PROJECT: False}
    if missing := held.get(NOT_LOOKED_AT):
        held[NOT_LOOKED_AT] = {key: said for key, said in missing.items() if key != TOLD}
    return held
