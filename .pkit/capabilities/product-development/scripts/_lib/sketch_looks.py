"""Whether a sketch needs a look, and why, worked out each time it is asked and in this one place
(product-development DEC-007 point 6; DEC-008 point 7): an element its latest version shows changed
its words, or was retired or moved to another container; or the shaping point or the variation it
serves changed its question or its idea, or was set aside or taken up. Each is told by comparing the
fingerprint the sketch keeps, taken when its sketcher was started or when the person last confirmed
it. A rename, a move of an element's mark, a new element inside one it shows, a settled shaping
point and a new drawing style ask for none, and a sketch set aside needs none.

A reason has a name, such as `el-003:words`, by which the person says of it, in a request that draws
the sketch again, whether the drawing changes for it or still holds."""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import elements, fingerprint, ids, kinds, look, shaping, sketch_versions, sketches
from _lib import sketch_requests as requests
from _lib.fingerprint import Fingerprint
from _lib.look import Look
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping

#: What each of the two fingerprints a sketch keeps of an element is taken of, by its key.
_TAKEN_OF = {requests.WORDS: elements.WORDS_OF, requests.PLACE: elements.PLACE_OF}

#: Takes a fingerprint of something as it now stands, under the form it is given.
_Taker = Callable[..., Fingerprint]


@dataclass(frozen=True)
class Reason:
    """One reason a sketch needs a look: what of it changed, `of`, an element's words or its place,
    or what the sketch serves; the element's `number`, None for what it serves; the look it asks
    for; and the fingerprint of what changed as it now `stands`, None where the location holds it no
    longer."""

    of: str
    number: int | None
    look: Look
    stands: Mapping[str, Any] | None

    @property
    def name(self) -> str:
        """How the person names it."""
        return requests.reason_name(self.of, self.number)

    def said(self) -> str:
        """The reason in words, after its name."""
        return f"`{self.name}`, {self.look.said()}"

    def as_answered(self, answer: str) -> dict[str, Any]:
        """The person's `answer` to it, as a request keeps it."""
        return {
            requests.OF: self.of,
            **({requests.NUMBER: self.number} if self.number is not None else {}),
            requests.ANSWER: answer,
            **({requests.STANDS: dict(self.stands)} if self.stands is not None else {}),
        }

    def is_answered_in(self, data: Mapping[str, Any]) -> bool:
        """Whether the request `data` answers it as it now stands: one that changed again since the
        person answered is a reason of its own."""
        return any(
            (each.get(requests.OF), each.get(requests.NUMBER), each.get(requests.STANDS))
            == (self.of, self.number, self.stands)
            for each in requests.looks(data)
        )


def reasons(held: Holdings, data: Mapping[str, Any]) -> list[Reason]:
    """Each reason the sketch `data` needs a look, what it serves first, then its elements by their
    place in its file; none where it needs none."""
    if sketches.is_set_aside(data):
        return []
    return [*_of_served(held, data), *_of_elements(held, data)]


def confirmed(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any]:
    """The sketch `data` resting on what it rests on as that now stands. What the location holds no
    longer keeps the fingerprint it has."""
    rests = as_mapping(data.get(fingerprint.RESTS_ON))
    served, tree = _served(held, data), _tree(held, data)
    kept = [
        {**each, requests.FINGERPRINTS: _taken(tree[each[requests.NUMBER]])}
        if each.get(requests.NUMBER) in tree
        else dict(each)
        for each in map(as_mapping, as_list(rests.get(sketches.ELEMENTS)))
    ]
    now = {**rests, sketches.ELEMENTS: kept}
    if served is not None and served[1] is not None:
        now[requests.SERVED] = served[1]().as_data()
    return {**data, fingerprint.RESTS_ON: now}


def _of_served(held: Holdings, data: Mapping[str, Any]) -> Iterator[Reason]:
    served = _served(held, data)
    if served is None:
        return
    served_id, now = served
    kept = as_mapping(data.get(fingerprint.RESTS_ON)).get(requests.SERVED)
    pointer = f"/{fingerprint.RESTS_ON}/{requests.SERVED}"
    why = _why(kept, now, look.SERVED_CHANGED)
    if why is not None:
        stands = now().as_data() if now is not None else None
        yield Reason(requests.SERVED, None, Look(served_id, why, pointer), stands)


def _of_elements(held: Holdings, data: Mapping[str, Any]) -> Iterator[Reason]:
    tree = _tree(held, data)
    shown = as_list(as_mapping(data.get(fingerprint.RESTS_ON)).get(sketches.ELEMENTS))
    for index, entry in enumerate(map(as_mapping, shown)):
        number = entry.get(requests.NUMBER)
        if not isinstance(number, int):
            continue
        at = f"/{fingerprint.RESTS_ON}/{sketches.ELEMENTS}/{index}"
        record = tree.get(number)
        if record is None:
            gone = Look(ids.drawn_number(number), look.GONE, at)
            yield Reason(requests.PLACE, number, gone, None)
            continue
        kept, element = as_mapping(entry.get(requests.FINGERPRINTS)), record.data
        moved = look.RETIRED if elements.is_retired(element) else look.MOVED
        for of, changed in ((requests.WORDS, look.WORDS_CHANGED), (requests.PLACE, moved)):
            now = functools.partial(fingerprint.of_record, _TAKEN_OF[of], element)
            why = _why(kept.get(of), now, changed)
            if why is not None:
                asks = Look(str(element["id"]), why, f"{at}/{requests.FINGERPRINTS}/{of}")
                yield Reason(of, number, asks, now().as_data())


def _why(kept: object, now: _Taker | None, changed: str) -> str | None:
    """Why what the fingerprint `kept` was taken of asks for a look, `changed` naming a change, or
    None where it asks for none. `now` takes its fingerprint again, None where it is gone."""
    if now is None:
        return look.GONE
    standing = fingerprint.compare(kept, now)
    if standing == fingerprint.MATCHES:
        return None
    return changed if standing == fingerprint.DIFFERS else standing


def _served(held: Holdings, data: Mapping[str, Any]) -> tuple[str, _Taker | None] | None:
    """The id of the shaping point or the variation the sketch `data` serves, and what takes its
    fingerprint again, None where the location holds it no longer; None for the product as a
    whole."""
    purpose = sketch_versions.purpose_of(held, data)
    named = next(iter(kinds.SERVES.ids(as_mapping(purpose.get(requests.SERVES)))), None)
    if named is None:
        return None
    hit = held.find(named)
    if hit is None or hit.kind not in shaping.SERVED_OF:
        return named, None
    of = shaping.SERVED_OF[hit.kind]
    return named, functools.partial(fingerprint.of_record, of, hit.record.data)


def _tree(held: Holdings, data: Mapping[str, Any]) -> dict[int, Record]:
    """The elements of the product of the sketch `data`, by their numbers."""
    named = ids.named(data.get("id"))
    product = named.product if named is not None and named.product else ""
    return elements.by_number(held, product)


def _taken(record: Record) -> dict[str, Any]:
    """The two fingerprints of the element `record`, as it now stands."""
    return {
        of: fingerprint.of_record(taken, record.data).as_data() for of, taken in _TAKEN_OF.items()
    }
