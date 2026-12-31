"""What the picture viewer says it saw, held to the one form a description has (DEC-010 point 4;
DEC-013 point 1): the viewer answers with one JSON object, of these keys and no other, and each text
is cut to its limit. Where a thing lies is the one part that breaks nothing: what of it is no point
on the picture is dropped, since no place is better than a wrong one. It is also the one part a
description holds otherwise than the answer: the viewer gives each point in pixels of the picture it
saw, and a description holds it as thousandths of the picture, whatever its size. The words are an
agent's reading of a stranger's picture, so nothing of an answer that breaks the form is handed on,
and why it does is said here in words of the command's own."""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from _lib.common.plain_text import capital, first_words, one_line
from _lib.pictures.picture_limits import LookLimits

#: Which picture this is, in a few words. A description kept before DEC-013 has none.
TITLE = "title"

#: The main thing's name alone, for where many pictures stand. One kept before the viewer gave it
#: has none, and `short_names` says what is shown for it.
SHORT_NAME = "short-name"

#: What is visible, and the lettering that belongs to what is shown.
VISIBLE = "visible"
LETTERING = "lettering"

#: Whether any words address whoever looks at the picture, an AI or a program, and what they ask.
TO_THE_VIEWER = "to-the-viewer"
ANY = "any"
ASKS = "asks"

#: What kind of picture it seems to be: `remade` is a picture of something made again, such as a
#: film's set or a made-up image.
KIND = "kind"
KINDS = ("photograph", "drawing", "remade")

#: What it shows: each thing's name, how the viewer knows it, how sure it is, and where it lies on
#: the picture, which a description kept before DEC-013 does not say.
THINGS = "things"
NAME = "name"
KNOWN = "known"
KNOWN_BY = ("seen", "read", "caption", "recognised")
SURE = "sure"
SURENESS = ("sure", "fairly", "guess")
AT = "at"
#: A point on the picture, as a description holds it, is how far across and how far down it
#: lies, each from 0, the picture's left or top edge, to this, its right or bottom one.
FULL = 1000

#: The picture against its caption, and against what was looked for, each with why.
CAPTION = "against-caption"
FIT = "fit"
FITS = ("fits", "in-part", "contradicts", "cannot-tell")
#: How prose says each, of the picture.
FITS_SAID = {
    "fits": "fits its caption",
    "in-part": "fits its caption in part",
    "contradicts": "contradicts its caption",
    "cannot-tell": "cannot be told against its caption",
}
LOOKED_FOR = "against-looked-for"
SHOWN = "shown"
SHOWN_HOW = ("clearly", "in-part", "not")
#: How prose says each.
SHOWN_SAID = {
    "clearly": "what was looked for is shown clearly",
    "in-part": "what was looked for is shown in part",
    "not": "what was looked for is not shown",
}
WHY = "why"

#: The keys of an answer.
KEYS = (
    *(TITLE, SHORT_NAME, VISIBLE, LETTERING, TO_THE_VIEWER, KIND, THINGS),
    *(CAPTION, LOOKED_FOR),
)

_CUT = "\u2026"


class BrokenForm(Exception):
    """How an answer breaks the form, in words that hold none of the answer's."""


def is_point(value: object) -> bool:
    """Whether `value` is a point on the picture, as a description holds it."""
    return _lies_on(value, (FULL, FULL))


def _lies_on(value: object, size: tuple[int, int]) -> bool:
    """Whether `value` is a point, two numbers, on what is of this `size`, its width and height."""
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(each, int | float) and not isinstance(each, bool) for each in value)
        and all(0 <= each <= most for each, most in zip(value, size, strict=True))
    )


def read(answer: str, limits: LookLimits, size: tuple[int, int]) -> dict[str, Any]:
    """The description the viewer's `answer` holds of a picture it saw in this `size`, its width and
    its height, whatever stands around the answer's one object. Raises BrokenForm."""
    form = _Form(limits, size)
    try:
        said = json.loads(answer[answer.index("{") : answer.rindex("}") + 1])
    except (ValueError, RecursionError) as exc:
        raise BrokenForm("it is no JSON object") from exc
    data = form.mapping(said, KEYS, "the answer")
    viewer = form.mapping(data[TO_THE_VIEWER], (ANY, ASKS), TO_THE_VIEWER)
    caption = form.mapping(data[CAPTION], (FIT, WHY), CAPTION)
    looked_for = form.mapping(data[LOOKED_FOR], (SHOWN, WHY), LOOKED_FOR)
    asks = form.text(viewer, ASKS, optional=True)
    if not isinstance(viewer[ANY], bool) or viewer[ANY] != (asks is not None):
        raise BrokenForm(f"its `{TO_THE_VIEWER}` does not say whether any words do")
    return {
        TITLE: form.heading(data, TITLE),
        SHORT_NAME: form.short_name(data),
        VISIBLE: form.text(data, VISIBLE),
        LETTERING: form.text(data, LETTERING, optional=True),
        TO_THE_VIEWER: {ANY: viewer[ANY], ASKS: asks},
        KIND: form.one_of(data, KIND, KINDS),
        THINGS: form.things(data[THINGS]),
        CAPTION: {FIT: form.one_of(caption, FIT, FITS), WHY: form.text(caption, WHY)},
        LOOKED_FOR: {
            SHOWN: form.one_of(looked_for, SHOWN, SHOWN_HOW),
            WHY: form.text(looked_for, WHY),
        },
    }


class _Form:
    """The parts of the form, each raising BrokenForm where the answer holds something else."""

    def __init__(self, limits: LookLimits, size: tuple[int, int]) -> None:
        self._limits = limits
        self._size = size

    def mapping(
        self, value: object, keys: Collection[str], what: str, may: Collection[str] = ()
    ) -> Mapping[str, Any]:
        """`value`, which holds the `keys`, those of `may` where it wants to, and no other."""
        if not isinstance(value, Mapping) or set(value) - set(may) != set(keys):
            raise BrokenForm(f"{what} does not hold the keys {', '.join(keys)} and no other")
        return value

    def text(self, data: Mapping[str, Any], key: str, *, optional: bool = False) -> str | None:
        """The words of `key` on one line, no longer than its limit, or None where it may say
        nothing and does."""
        value = data[key]
        if optional and value is None:
            return None
        if not isinstance(value, str):
            raise BrokenForm(f"its `{key}` is no words")
        words, most = one_line(value), self._limits.texts[key]
        if not words:
            if optional:
                return None
            raise BrokenForm(f"its `{key}` says nothing")
        if len(words) <= most:
            return words
        return (words[:most].rpartition(" ")[0] or words[: most - 1]) + _CUT

    def heading(self, data: Mapping[str, Any], key: str) -> str:
        """The words of `key`, as a line of its own opens."""
        return capital(self.text(data, key) or "")

    def short_name(self, data: Mapping[str, Any]) -> str:
        """The short name, cut as a text is where it has more words than it may."""
        name = first_words(self.heading(data, SHORT_NAME), self._limits.short_name_words)
        if not name:
            raise BrokenForm(f"its `{SHORT_NAME}` says nothing")
        return name

    def one_of(self, data: Mapping[str, Any], key: str, values: tuple[str, ...]) -> str:
        if data[key] not in values:
            raise BrokenForm(f"its `{key}` is none of {', '.join(values)}")
        return data[key]

    def things(self, value: object) -> list[dict[str, Any]]:
        """Each thing it shows, as many as are kept, no two of one name: a second of a name gives
        the first its points where it is known alike, and is else dropped, so that no guess passes
        for what was seen."""
        if not isinstance(value, list):
            raise BrokenForm(f"its `{THINGS}` is no list")
        found: dict[str, dict[str, Any]] = {}
        for each in value[: self._limits.things]:
            thing = self.mapping(each, (NAME, KNOWN, SURE), f"one of its `{THINGS}`", may=(AT,))
            read = {
                NAME: self.heading(thing, NAME),
                KNOWN: self.one_of(thing, KNOWN, KNOWN_BY),
                SURE: self.one_of(thing, SURE, SURENESS),
                AT: self.points(thing.get(AT)),
            }
            first = found.setdefault(read[NAME].casefold(), read)
            if first is not read and (first[KNOWN], first[SURE]) == (read[KNOWN], read[SURE]):
                first[AT] = self.first_of(first[AT] + read[AT])
        return list(found.values())

    def points(self, value: object) -> list[list[int]]:
        """The answer's points in `value` that lie on the picture, as a description holds them."""
        given = value if isinstance(value, list) else []
        return self.first_of(
            [
                [round(FULL * at / length) for at, length in zip(each, self._size, strict=True)]
                for each in given
                if _lies_on(each, self._size)
            ]
        )

    def first_of(self, points: Sequence[list[int]]) -> list[list[int]]:
        """Each of `points` once, as many as are kept."""
        return [each for at, each in enumerate(points) if each not in points[:at]][
            : self._limits.points
        ]
