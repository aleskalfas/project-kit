"""The field pictures the start of a sketcher gives it (DEC-010 point 9): the person's word that one
nobody looked at, or that holds words addressing whoever looks, may be used, which its request
keeps; and one file, on this computer alone, that names each picture's file in this checkout, held
to its record's digest, beside what to take from it and what an agent saw in it, so the sketcher
opens these and searches for nothing. The descriptions stand there and not in the request, since no
commit holds a new one before the person's yes to the report's pictures (point 6)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from _lib.common import emitting
from _lib.common.writes import Files, Refused
from _lib.pictures import part_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.sketches.requests import sketch_requests as requests

#: The flag by which the person says that a picture they have seen may be used.
FLAG = "--may-use"

#: The keys of the file beside the request's own: the picture's file, what an agent saw in it, and
#: why it waited for the person's word.
FILE = "file"
DESCRIPTION = "description"
BEWARE = "beware"


def lies_at(request_id: str) -> str:
    """Where the file a start gives a sketcher on the request `request_id` lies, relative to the
    project root."""
    return f"{part_pictures.WORKSPACE}/{request_id}.yaml"


def with_the_word(
    ctx: Context, data: Mapping[str, Any], kept: Mapping[str, Kept], may_use: Iterable[str]
) -> dict[str, Any]:
    """The request `data`, keeping the person's word that each picture of `may_use` may be used, the
    one it holds already where it does. Raises Refused for one the request does not name, and one
    of the pictures `kept` that waits for no word."""
    given = set(may_use)
    entries = requests.field_pictures(data)
    if unknown := given - {each[requests.PICTURE] for each in entries}:
        raise Refused(f"the sketch request names no field picture `{min(unknown)}`")
    said = [_said(ctx, each, kept) if each[requests.PICTURE] in given else each for each in entries]
    return {**data, requests.FIELD_PICTURES: said} if entries else dict(data)


def _said(ctx: Context, entry: Mapping[str, Any], kept: Mapping[str, Kept]) -> Mapping[str, Any]:
    picture = kept.get(entry[requests.PICTURE])
    if picture is not None and picture.file is not None and picture.waits is None:
        raise Refused(
            f"the field picture `{entry[requests.PICTURE]}` waits for no word of yours: leave it "
            f"out of `{FLAG}`"
        )
    if requests.MAY_BE_USED in entry:
        return entry
    return {**entry, requests.MAY_BE_USED: shaping_writes.stamped(ctx, {})}


def put(
    files: Files, request_id: str, data: Mapping[str, Any], kept: Mapping[str, Kept]
) -> str | None:
    """Put into `files` what the start gives the sketcher of the field pictures the request `data`
    names, and return where, or None where it names none. Raises Refused, naming each, where one
    may not be given, and where version control would take the file in."""
    entries = requests.field_pictures(data)
    if not entries:
        return None
    if refused := list(_not_to_give(entries, kept)):
        raise Refused(
            f"no sketcher can be started on `{request_id}` with the field pictures it names: "
            f"{'; '.join(refused)}"
        )
    part_pictures.refuse_unless_left_out(files.root)
    given = [_given(each, kept[each[requests.PICTURE]]) for each in entries]
    rel = lies_at(request_id)
    files.put_text(rel, emitting.text({"request": request_id, requests.FIELD_PICTURES: given}))
    return rel


def _not_to_give(entries: Iterable[Mapping[str, Any]], kept: Mapping[str, Kept]) -> Iterator[str]:
    """Each picture of `entries` that no sketcher may be given as it stands, with why and what to
    do."""
    for each in entries:
        picture_id = each[requests.PICTURE]
        picture = kept.get(picture_id)
        if picture is None:
            yield f"`{picture_id}`, since no record holds it: ask again without it"
        elif picture.file is None:
            yield f"`{picture_id}`, since {picture.missing}"
        elif picture.waits and requests.MAY_BE_USED not in each:
            report = picture_id.removesuffix(f"--{picture.code}")
            yield (
                f"`{picture_id}`, since it waits for the person's word: {picture.waits}. Once they "
                f"have seen it, on the page `pkit product research show-pictures {report}` "
                f"builds, and said that it may be used, give `{FLAG} {picture_id}`"
            )


def _given(entry: Mapping[str, Any], picture: Kept) -> dict[str, Any]:
    """The picture `entry` names as the sketcher reads of it."""
    assert picture.file is not None
    given: dict[str, Any] = {
        requests.PICTURE: entry[requests.PICTURE],
        requests.WORDS: entry[requests.WORDS],
        FILE: picture.file.rel,
    }
    if picture.seen:
        given[DESCRIPTION] = [f"{each.what}: {each.words}" for each in picture.seen]
    if picture.waits:
        given[BEWARE] = picture.waits
    return given
