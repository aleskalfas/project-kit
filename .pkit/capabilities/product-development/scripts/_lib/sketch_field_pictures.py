"""The field pictures a sketch request names when it is written (DEC-010 point 9), each with the
person's words for what to take from it: those given, and, for a sketch drawn again, those of the
request before it but the ones dropped, as its annotations are carried. Each refusal is made here,
when it is written. And how the question that takes the person's yes lists them, saying of each that
waits for their word that no sketcher is started without it."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from _lib import ids, kept_pictures, project_pictures
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.shaping_writes import quoted
from _lib.sketch_request_writes import words_of
from _lib.writes import Refused

#: The flag that names a field picture, with what to take from it, and the one that leaves out one a
#: redraw would carry.
FLAG = "--field-picture"
DROP_FLAG = "--drop-field-picture"

Entry = Mapping[str, Any]


def content(
    held: Holdings,
    product: str,
    given: Sequence[Sequence[str]],
    before: Iterable[Entry] = (),
    dropped: Iterable[str] = (),
) -> dict[str, Any]:
    """What a request of `product` keeps of its field pictures: those of `before`, the request it
    comes after, but the ones `dropped`, then those `given`, each its id and what to take from it,
    in place of the words it had where `before` names it too. Raises Refused for one dropped that
    `before` does not name, one given twice or with no words, and one `_may_be_given` refuses."""
    named = {str(each[requests.PICTURE]): dict(each) for each in before}
    for picture_id in dict.fromkeys(dropped):
        if picture_id not in named:
            listed = ", ".join(f"`{each}`" for each in named) or "none"
            raise Refused(
                f"the request before this one names no field picture `{picture_id}` to drop: it "
                f"names {listed}"
            )
        del named[picture_id]
    for picture_id, times in Counter(each for each, _ in given).items():
        if times > 1:
            raise Refused(
                f"`{picture_id}` is given twice to `{FLAG}`: say in one what to take from it"
            )
    for picture_id, words in given:
        entry = {requests.PICTURE: picture_id, requests.WORDS: words_of(FLAG, words)}
        named[picture_id] = {**named.get(picture_id, {}), **entry}
    for picture_id in named:
        _may_be_given(held, product, picture_id)
    return {requests.FIELD_PICTURES: list(named.values())} if named else {}


def _may_be_given(held: Holdings, product: str, picture_id: str) -> None:
    """Refuse a field picture whose id is of another form, that is another product's, that no record
    holds, or that the person removed."""
    read = ids.read_picture(picture_id)
    if read is None:
        raise Refused(
            f"`{picture_id}` is no field picture's id: give its report's id and its code there, "
            f"joined by `--`, such as `cafe--ex-001-espresso-machines--01-lever-machines--pic-003`"
        )
    if read.product != product:
        raise Refused(f"the field picture `{picture_id}` is another product's than `{product}`")
    picture = project_pictures.recorded(held, picture_id)
    if picture is None:
        raise Refused(
            f"no record holds the field picture `{picture_id}`: `pkit product show {read.report}` "
            f"lists those the report keeps"
        )
    if removed := project_pictures.removal(picture):
        raise Refused(
            f"the field picture `{picture_id}` was {removed}: leave it out, by "
            f"`{DROP_FLAG}` where the request before this one named it"
        )


def asked(root: Path, held: Holdings, data: Mapping[str, Any]) -> Iterator[str]:
    """Each field picture the request `data` names, as a question lists it, with why it waits for
    the person's word where it does."""
    entries = requests.field_pictures(data)
    kept = kept_pictures.named(root, held, (each[requests.PICTURE] for each in entries))
    for each in entries:
        picture_id = each[requests.PICTURE]
        said = f"field picture `{picture_id}`, given with {quoted(each[requests.WORDS])}"
        word = each.get(requests.MAY_BE_USED)
        if word:
            said += f", which {word['by']} said may be used"
        elif waits := kept[picture_id].waits:
            said += (
                f", with which no sketcher is started until you have seen it and said that it may "
                f"be used ({waits})"
            )
        yield said
