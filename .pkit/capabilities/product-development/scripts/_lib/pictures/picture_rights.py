"""A field picture's rights by the person's word (DEC-010 point 7): the owner and the licence they
state once they opened its page, and whether these let it stand in a project others can read. Only a
licence the person stated opens a picture, since a page's may be that of its text alone, and only
one of a closed list; one that asks for the owner's name opens it once the person stated the owner
too. What nothing names is read as all rights reserved."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.pictures.field_pictures import FROM, FROM_PERSON, LICENCE, NAME, OWNER, RIGHTS

#: The open licences, as prose names them.
OPEN = "the public domain, CC0, CC BY and CC BY-SA"

_CC0 = re.compile(r"cc0(?: 1\.0)?")
_BY = re.compile(r"cc by(?P<alike> sa)?(?P<version> [1-4]\.[0-9])?")


@dataclass(frozen=True)
class OpenLicence:
    """An open licence: its name, and whether it asks for the owner's."""

    name: str
    names_owner: bool


def open_licence(words: str) -> OpenLicence | None:
    """The open licence `words` name, letter case, spaces and hyphens aside, or None. Words that
    name one and say more name none here, so nothing is read into them."""
    said = " ".join(re.split(r"[\s-]+", words.strip().lower()))
    if said == "public domain":
        return OpenLicence("public domain", names_owner=False)
    if _CC0.fullmatch(said):
        return OpenLicence("CC0 1.0", names_owner=False)
    if found := _BY.fullmatch(said):
        alike = "-SA" if found["alike"] else ""
        return OpenLicence(f"CC BY{alike}{found['version'] or ''}", names_owner=True)
    return None


def stated(picture: Mapping[str, Any], key: str) -> str | None:
    """The owner or the licence, as `key` says, the person stated for `picture`, or None."""
    for each in as_list(as_mapping(picture.get(RIGHTS)).get(key)):
        if as_mapping(each).get(FROM) == FROM_PERSON:
            return as_text(each.get(NAME)) or None
    return None


def named(picture: Mapping[str, Any], key: str) -> bool:
    """Whether anything names the owner or the licence, as `key` says, of `picture`."""
    return bool(as_list(as_mapping(picture.get(RIGHTS)).get(key)))


def closed(picture: Mapping[str, Any]) -> str | None:
    """Why `picture` may not stand in a project others can read, or None where the person's word
    lets it."""
    licence = stated(picture, LICENCE)
    if licence is None:
        return "you stated no licence for it"
    found = open_licence(licence)
    if found is None:
        return f"the licence you stated, {licence}, is none of the open ones, {OPEN}"
    if found.names_owner and stated(picture, OWNER) is None:
        return f"{found.name} asks for the owner's name, and you stated none"
    return None


def stating(picture: Mapping[str, Any], key: str, name: str, by: str, on: str) -> dict[str, Any]:
    """`picture` with `name` as its owner or its licence, as `key` says, by the word of `by` on the
    day `on`, before what its page and its file name, and in place of what the person said
    before."""
    rights = dict(picture[RIGHTS])
    others = [each for each in rights[key] if as_mapping(each).get(FROM) != FROM_PERSON]
    rights[key] = [{NAME: name, FROM: FROM_PERSON, "by": by, "on": on}, *others]
    return {**picture, RIGHTS: rights}
