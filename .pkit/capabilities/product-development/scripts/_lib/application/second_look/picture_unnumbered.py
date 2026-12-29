"""Why a field picture that stands large has no numbers beside it, and what can bring them
(product-development DEC-013 points 2 and 3), in one line for the person. An agent may have looked
at it before a description said where things are, or looked since and could point at nothing. Only
the first can change, by a second look, and the line says so only where `second_looks` allows one.
Where it does not, the line says why in the person's words, and names a record by the name or the
question the person knows it by, never by its id."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from _lib.application.second_look import second_looks
from _lib.application.second_look.second_looks import Resting
from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_text
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places import field_places
from _lib.sketches import sketch_versions
from _lib.sketches.requests import sketch_requests as requests

_BEFORE = "No numbers yet: this picture was looked at before they existed."
_SINCE = "No numbers: the agent that looked could not point at any one thing in this picture."

#: Why no second look can add numbers, for each reason of `second_looks` but a record's.
_CANNOT = {
    second_looks.NO_FILE: "the picture is not here to look at",
    second_looks.ADDRESSES: "words in this picture address whoever looks, as the warning above "
    "says, and a second look could take that warning away",
    second_looks.LOOKED_TWICE: "one was taken already, and each picture has only one",
    second_looks.PLACED: "what is said of it tells already where its things are",
}


def why(held: Holdings, pictures: Mapping[str, Kept]) -> dict[str, str]:
    """The line for each of `pictures` that needs one, by its id. One with numbers needs none, nor
    one that is not shown, nor one nobody looked at, whose warning says that."""
    return {
        picture_id: _line(held, picture_id, picture)
        for picture_id, picture in pictures.items()
        if picture.file is not None
        and picture.seen
        and not any(thing.number for thing in picture.things)
    }


def _line(held: Holdings, picture_id: str, picture: Kept) -> str:
    # The viewer gives a title since it gives places, so a description without one is older.
    if picture.title is not None:
        return _SINCE
    against = second_looks.against(held, picture_id, picture)
    if against is None:
        return f"{_BEFORE} A second look can add them, if you say yes to one."
    why_not = _builds_on_it(held, against) if isinstance(against, Resting) else _CANNOT[against]
    return f"{_BEFORE} A second look cannot add them: {why_not}."


def _builds_on_it(held: Holdings, resting: Resting) -> str:
    return f"{_CALLED[resting.kind](held, resting.data)} builds on what the first look said"


def _place(_: Holdings, data: Mapping[str, Any]) -> str:
    return f'what is written at the place "{as_text(data.get(field_places.NAME)) or ""}"'


def _request(held: Holdings, data: Mapping[str, Any]) -> str:
    """The request `data`, by the question its sketch answers, since it has no name of its own. One
    that draws a sketch again has the question of that sketch's first request."""
    purpose = sketch_versions.purpose(held, data)
    kind = as_text(purpose.get(requests.KIND)) or requests.SKETCH
    question = as_text(purpose.get(requests.QUESTION)) or ""
    return f'the request for a {kind} that answers "{question}"'


#: How the person knows a record of each kind that may rest on a picture's description.
_CALLED: Mapping[str, Callable[[Holdings, Mapping[str, Any]], str]] = {
    ids.FIELD_PLACE_NAMESPACE: _place,
    ids.SKETCH_REQUEST_NAMESPACE: _request,
}
