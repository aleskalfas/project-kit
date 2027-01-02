"""Whether a drawing, a sketch or a kept view, needs a look, and why, worked out each time it is
asked and in this one place (product-development DEC-007 point 6; DEC-008 point 7):

- an element it shows was retired or moved to another container, or a kind it is drawn as a part of
  takes it over no longer, or its words changed, those it takes over among them, where it is asked
  about them (DEC-021 point 3);
- the file is missing that held what its request brought of a real thing it shows, so nobody can
  tell what it was drawn from;
- a kept view it rests on was retired;
- the shaping point or the variation a sketch serves changed its question or its idea, or was set
  aside or taken up;
- the person marked it as broken by a change, and answered that mark neither by a confirmation nor
  by a request that drew it again.

All but that file and the mark are told by comparing the fingerprint it keeps, taken as things stood
when its sketcher was started or when the person last confirmed it. What it rests on is
`drawn_on`'s. A rename, a move of an element's mark, a new element inside one it shows, a settled
shaping point, a new view and a new drawing style ask for none, nor does a view taken up again; and
a sketch set aside and a retired view need none.

A reason has a name, such as `el-003:words`, by which the person says of it, in a request that draws
the sketch again, whether the drawing changes for it or still holds."""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import fingerprint, kinds, look
from _lib.records.elements import element_fingerprints, elements, given_up
from _lib.records.fingerprint import Fingerprint
from _lib.records.look import Look
from _lib.records.shaping import shaping
from _lib.sketches import drawn_on, sketch_versions, sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.kept_views import kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.requests import sketch_element_words
from _lib.sketches.requests import sketch_requests as requests

#: Takes a fingerprint of something as it now stands, under the form it is given.
_Taker = Callable[..., Fingerprint]


@dataclass(frozen=True)
class Reason:
    """One reason a drawing needs a look: what of it changed, `of`, an element's words or its place,
    a kept view retired, what the sketch serves, or a mark of the person's; what it is `about`, the
    element's number, the view's code or the mark's number, None for what it serves; the look it
    asks for; and the fingerprint of what changed as it now `stands`, None where the location holds
    it no longer, and for a mark."""

    of: str
    about: int | str | None
    look: Look
    stands: Mapping[str, Any] | None = None

    @property
    def name(self) -> str:
        """How the person names it."""
        return requests.reason_name(self.of, self.about)

    def said(self) -> str:
        """The reason in words, after its name."""
        return f"`{self.name}`, {self.look.said()}"

    def as_answered(self, answer: str) -> dict[str, Any]:
        """The person's `answer` to it, as a request keeps it."""
        return {
            requests.OF: self.of,
            **({requests.TOLD_BY[self.of]: self.about} if self.about is not None else {}),
            requests.ANSWER: answer,
            **({requests.STANDS: dict(self.stands)} if self.stands is not None else {}),
        }

    def is_answered_in(self, data: Mapping[str, Any]) -> bool:
        """Whether the request `data` answers it as it now stands: one that changed again since the
        person answered is a reason of its own."""
        return any(
            (each.get(requests.OF), requests.about(each), each.get(requests.STANDS))
            == (self.of, self.about, self.stands)
            for each in requests.looks(data)
        )


def reasons(held: Holdings, data: Mapping[str, Any], views: Known | None = None) -> list[Reason]:
    """Each reason the sketch or the kept view `data` needs a look, none where it needs none: what
    a sketch serves first, then its elements and the kept views it rests on, by their place in its
    file, then the person's marks. `views` are those of its product, read here where not given."""
    if sketches.is_set_aside(data) or kept_views.is_retired(data):
        return []
    known = views if views is not None else drawn_on.known(held, drawn_on.product_of(data))
    return [
        *_of_served(held, data),
        *_of_elements(held, data, known.asked_of_words(drawn_on.drawing(data))),
        *_of_views(data, known),
        *_of_marks(data),
    ]


def confirmed(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any]:
    """The sketch or the kept view `data` confirmed to hold for each reason it now needs a look:
    resting on what each was of as that stands. What asks for none keeps the fingerprint it has, so
    that no change is confirmed that the person was not asked about, and so does what the location
    holds no longer."""
    rests = {**as_mapping(data.get(fingerprint.RESTS_ON))}
    shown = [{**as_mapping(each)} for each in as_list(rests.get(sketches.ELEMENTS))]
    views = {each[sketches.VIEW]: each for each in _views_kept(data)}
    for reason in reasons(held, data):
        if reason.of == requests.BROKEN:
            rests[sketches.ANSWERED] = [*as_list(rests.get(sketches.ANSWERED)), reason.about]
        elif reason.stands is None:
            continue
        elif reason.of == requests.SERVED:
            rests[requests.SERVED] = dict(reason.stands)
        elif reason.of == requests.RETIRED:
            entry = {sketches.VIEW: reason.about, sketches.FINGERPRINT: dict(reason.stands)}
            views[str(reason.about)] = entry
        else:
            [entry] = [each for each in shown if each.get(requests.NUMBER) == reason.about]
            taken = as_mapping(entry.get(requests.FINGERPRINTS))
            entry[requests.FINGERPRINTS] = {**taken, reason.of: dict(reason.stands)}
    rests[sketches.ELEMENTS] = shown
    if views:
        rests[sketches.VIEWS] = list(views.values())
    return {**data, fingerprint.RESTS_ON: rests}


# --- what the sketch serves -----------------------------------------------------------------------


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


def _served(held: Holdings, data: Mapping[str, Any]) -> tuple[str, _Taker | None] | None:
    """The id of the shaping point or the variation the sketch `data` serves, and what takes its
    fingerprint again, None where the location holds it no longer; None for the product as a whole,
    and for a kept view."""
    purpose = sketch_versions.purpose_of(held, data)
    named = next(iter(kinds.SERVES.ids(as_mapping(purpose.get(requests.SERVES)))), None)
    if named is None:
        return None
    hit = held.find(named)
    if hit is None or hit.kind not in shaping.SERVED_OF:
        return named, None
    of = shaping.SERVED_OF[hit.kind]
    return named, functools.partial(fingerprint.of_record, of, hit.record.data)


# --- the elements it shows ------------------------------------------------------------------------


@dataclass(frozen=True)
class _Shown:
    """An element a drawing shows, as it now stands, `element`, with its `number`, the fingerprints
    the drawing `kept` of it and where they lie, `at`; and, of the elements it is drawn as a part
    of, each kind that gave it up, `given_up_by`, its id by its number, and the numbers of all that
    take it over or did, `taken_by`."""

    element: Mapping[str, Any]
    number: int
    kept: Mapping[str, Any]
    at: str
    given_up_by: Mapping[int, str]
    taken_by: frozenset[int]

    @property
    def may_have_given_it_up(self) -> Iterator[frozenset[int]]:
        """Each set of kinds that may have given it up when the drawing was last held to it: as
        things stand now, none, all, and one more or one fewer than now."""
        now = frozenset(self.given_up_by)
        yield from (now, frozenset[int](), self.taken_by)
        yield from (now ^ {each} for each in self.taken_by | now)

    def reason(self, of: str, now: _Taker, changed: str, detail: str = "") -> Iterator[Reason]:
        """The reason `of`, its words or its place, which `now` takes the fingerprint of, `changed`
        naming a change; none where it stands as it did."""
        why = _why(self.kept.get(of), now, changed)
        if why is not None:
            asks = Look(str(self.element["id"]), why, f"{self.at}/{of}", detail=detail)
            yield Reason(of, self.number, asks, now().as_data())


def _of_elements(held: Holdings, data: Mapping[str, Any], worded: set[int]) -> Iterator[Reason]:
    """Each element the drawing shows whose place changed, or, of those numbered in `worded`, whose
    words did."""
    product = drawn_on.product_of(data)
    tree = elements.by_number(held, product)
    gave_up = given_up.of_product(held, product)
    parts = drawn_on.drawing(data).parts
    request = _drawn_for(held, data)
    shown = as_list(as_mapping(data.get(fingerprint.RESTS_ON)).get(sketches.ELEMENTS))
    for index, entry in enumerate(map(as_mapping, shown)):
        number = entry.get(requests.NUMBER)
        if not isinstance(number, int):
            continue
        at = f"/{fingerprint.RESTS_ON}/{sketches.ELEMENTS}/{index}"
        record = tree.get(number)
        if record is None:
            gone = Look(ids.drawn_number(number), look.GONE, at)
            yield Reason(requests.PLACE, number, gone)
            continue
        around = sketches.drawn_within(parts, number)
        stands = _Shown(
            element=record.data,
            number=number,
            kept=as_mapping(entry.get(requests.FINGERPRINTS)),
            at=f"{at}/{requests.FINGERPRINTS}",
            given_up_by={
                each: str(tree[each].data["id"]) for each in sorted(gave_up.by(around, number))
            },
            taken_by=gave_up.ever_by(around, number),
        )
        if (missing := _missing_file(held, request, record.data)) is not None:
            asks = Look(str(record.data["id"]), look.BROUGHT_MISSING, at, detail=missing)
            yield Reason(requests.WORDS, number, asks)
        elif number in worded:
            words = sketch_element_words.of(held, request, record.data)
            if words.rested_on:
                yield from stands.reason(requests.WORDS, words.fingerprint, look.WORDS_CHANGED)
        yield from _of_place(stands)


def _missing_file(
    held: Holdings, request: Mapping[str, Any] | None, element: Mapping[str, Any]
) -> str | None:
    """What to do about the file that `request` names and the location lacks, where it held what was
    brought of the real thing the `element` shows; None where nothing is missing."""
    named = requests.takes_after(request) if request is not None else None
    if request is None or named is None or str(request.get("id")) in held.brought:
        return None
    if not requests.real_as(request, str(element["id"])):
        return None
    return f"restore `{named}` from version control"


def _drawn_for(held: Holdings, data: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The request the latest version of the sketch `data` was drawn for; None for a kept view, and
    where the location does not hold it."""
    if sketches.VERSIONS not in data:
        return None
    request = sketches.request_of(held, sketches.latest(data))
    return request.data if request is not None else None


def _of_place(shown: _Shown) -> Iterator[Reason]:
    """That the element `shown` was retired or moved, or, where it stands itself as it did, that
    whether those it is drawn as a part of take it over changed."""
    taken = functools.partial(element_fingerprints.of_place, shown.element)
    now = functools.partial(taken, given_up_by=shown.given_up_by)
    stands_itself = any(
        fingerprint.compare(
            shown.kept.get(requests.PLACE), functools.partial(taken, given_up_by=by)
        )
        == fingerprint.MATCHES
        for by in shown.may_have_given_it_up
    )
    if not stands_itself:
        moved = look.RETIRED if elements.is_retired(shown.element) else look.MOVED
        yield from shown.reason(requests.PLACE, now, moved)
        return
    by = ", ".join(f"`{each}`" for each in shown.given_up_by.values())
    detail = f"not taken over now by {by}" if by else ""
    yield from shown.reason(requests.PLACE, now, look.TAKEN_OVER, detail)


def _why(kept: object, now: _Taker | None, changed: str) -> str | None:
    """Why what the fingerprint `kept` was taken of asks for a look, `changed` naming a change, or
    None where it asks for none. `now` takes its fingerprint again, None where it is gone."""
    if now is None:
        return look.GONE
    standing = fingerprint.compare(kept, now)
    if standing == fingerprint.MATCHES:
        return None
    return changed if standing == fingerprint.DIFFERS else standing


# --- the kept views it rests on -------------------------------------------------------------------


def _of_views(data: Mapping[str, Any], views: Known) -> Iterator[Reason]:
    """Each kept view the drawing rests on that was retired since. One it keeps no fingerprint of
    was kept later, and counts as not retired when the drawing was saved or kept."""
    at = f"/{fingerprint.RESTS_ON}/{sketches.VIEWS}"
    kept = {each.get(sketches.VIEW): (index, each) for index, each in enumerate(_views_kept(data))}
    for view in views.rested_on(drawn_on.drawing(data)):
        if not view.retired:
            continue
        index, entry = kept.get(view.code, (None, {}))
        now = functools.partial(fingerprint.of_record, ids.VIEW_NAMESPACE, view.data)
        if fingerprint.compare(entry.get(sketches.FINGERPRINT), now) == fingerprint.MATCHES:
            continue
        place = at if index is None else f"{at}/{index}/{sketches.FINGERPRINT}"
        asks = Look(str(view.id), look.RETIRED, place, _why_retired(view))
        yield Reason(requests.RETIRED, view.code, asks, now().as_data())


def _why_retired(view: View) -> str:
    state = shaping.latest(view.data)
    return _on_a_line(state.entry.get(shaping.WHY)) if state is not None else ""


def _views_kept(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The fingerprint the drawing `data` keeps of each kept view, by its code."""
    rests = as_mapping(data.get(fingerprint.RESTS_ON))
    return [as_mapping(each) for each in as_list(rests.get(sketches.VIEWS))]


# --- the person's marks ---------------------------------------------------------------------------


def _of_marks(data: Mapping[str, Any]) -> Iterator[Reason]:
    """Each mark of a break on the drawing that neither a confirmation nor a redraw answered."""
    answered = as_list(as_mapping(data.get(fingerprint.RESTS_ON)).get(sketches.ANSWERED))
    for index, mark in enumerate(sketches.marks_of_a_break(data)):
        number = mark.get(requests.NUMBER)
        if isinstance(number, int) and number not in answered:
            because = _on_a_line(mark.get(shaping.WHY))
            asks = Look(str(data.get("id")), look.BROKEN, f"/{sketches.BROKEN}/{index}", because)
            yield Reason(requests.BROKEN, number, asks)


def _on_a_line(words: object) -> str:
    return " ".join((as_text(words) or "").split())
