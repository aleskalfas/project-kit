"""Having the finished pictures of a sketch of how something real was judged (product-development
DEC-015 points 6 and 8): the one run is asked about with what it may cost, and is given the pictures
with the words they were drawn from, what was read of the real things, what the review of the words
found, and what the sketcher says nobody described. The words are those that were drawn: the ones
that review judged before the sketcher was started, or, where none was made, the request's with each
element's as the start kept them. Where no picture or no answer is there, or a run gave nothing, the
review says so, with why, in the command's own words. Nothing is written here."""

from __future__ import annotations

import math
import time
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Refused
from _lib.real_use.places import field_places
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_values, elements
from _lib.records.shaping import shaping
from _lib.research.facts import (
    fact_findings,
    fact_limits,
    fact_picture_judging,
    fact_picture_reviews,
    fact_reviews,
    fact_verdicts,
)
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_judging import NotJudged
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_picture_judging import Case, Guess, Shown
from _lib.research.facts.fact_verdicts import Claim
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import (
    sketch_finished_pictures,
    sketch_picture_reviews,
    sketch_proposal,
    sketch_readings,
    sketch_reviews,
)
from _lib.sketches.reviews.sketch_finished_pictures import Finished, NoPicture
from _lib.sketches.reviews.sketch_picture_reviews import PictureReview
from _lib.sketches.reviews.sketch_proposal import Proposal
from _lib.sketches.reviews.sketch_readings import NoReview
from _lib.sketches.reviews.sketch_reviews import Review
from _lib.sketches.saving import sketch_folder, sketch_page, sketch_saved

#: Why pictures were not reviewed where nothing research quoted answers anything of their things.
NO_ANSWER = "no-answer"


@dataclass(frozen=True)
class Drawn:
    """A saved sketch as its latest version stands: its record, that version, the request it was
    drawn for, and the text of its page."""

    sketch: Record
    version: Mapping[str, Any]
    request: Record
    page: str

    @property
    def request_id(self) -> str:
        return str(self.request.data["id"])

    @property
    def digest(self) -> str:
        return sketch_picture_reviews.digest(self.page)


def drawn(ctx: Context, held: Holdings, sketch: Record) -> Drawn:
    """The sketch `sketch` as it now stands. Raises Refused where its latest version does not show
    how something real was, holds no review of its words, or has a page no save wrote."""
    sketch_id, version = str(sketch.data["id"]), sketches.latest(sketch.data)
    request = sketches.request_of(held, version)
    if request is None or requests.shows(request.data) != requests.HOW_IT_WAS:
        raise Refused(
            f"the sketch `{sketch_id}` does not show how something real was, so there is nothing "
            f"to hold its pictures against"
        )
    request_id = str(request.data["id"])
    if not sketch_reviews.of_request(held, request_id):
        raise Refused(
            f"the words of the sketch request `{request_id}` were never held against what research "
            f"found, and its pictures are held against what that found too: have them judged "
            f"first, `pkit product sketch request judge {request_id}`"
        )
    rel = sketch_saved.page_of(ctx.root, sketch, version)
    try:
        page = sketch_saved.text(ctx.root, rel)
        sketch_saved.read(page)
    except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
        raise Refused(f"the page `{rel}` cannot be read as it was saved: {exc}") from exc
    return Drawn(sketch, version, request, page)


def judged(
    ctx: Context, held: Holdings, product: str, finished: Drawn, *, decided: bool
) -> PictureReview:
    """The review of the pictures of the sketch `finished`, of `product`, made by one run on the
    person's yes to what it may cost. Says aloud what of the run's answer was dropped. Raises
    Refused where a real thing was never read for, or the run was interrupted, and acting.Asked
    where the yes is missing. Hold no lock: a browser and a run take long."""
    limits = fact_limits.read()
    at, drawing = shaping.written(ctx.moment), finished.digest
    begun = time.monotonic()
    try:
        case, basis, pictures = _given(ctx, held, product, finished, limits)
        # The time a person takes to answer is none of the call's.
        spent = time.monotonic() - begun
        acting.consent(ctx, _question(case, basis, pictures, limits), decided)
        by = time.monotonic() + limits.pictures.call - spent
        came = fact_picture_judging.judge(ctx.root, case, by, limits)
    except NoReview as exc:
        return _none(at, drawing, exc.why, exc.words)
    except NoPicture as exc:
        _tell(ctx, exc.told)
        return _none(at, drawing, sketch_finished_pictures.NO_PICTURE, str(exc))
    except NotJudged as exc:
        _tell(ctx, exc.told)
        return _none(at, drawing, exc.why, str(exc))
    except KeyboardInterrupt as exc:
        raise Refused("interrupted, so the pictures were not judged, and nothing was kept") from exc
    if came.dropped:
        why = "; ".join(f"{many} {each}" for each, many in came.dropped.most_common())
        ctx.say(f"Dropped {came.dropped.total()} of what the run said: {why}.")
    return PictureReview(
        fact_picture_reviews.made(at, drawing, basis, case, came, pictures.not_seen)
    )


def _none(at: str, drawing: str, why: str, words: str) -> PictureReview:
    return PictureReview(fact_picture_reviews.none_made(at, drawing, why, words))


def _tell(ctx: Context, told: str) -> None:
    if told:
        print(one_line(told), file=ctx.err)


def _given(
    ctx: Context, held: Holdings, product: str, finished: Drawn, limits: FactLimits
) -> tuple[Case, Basis, Finished]:
    """What the run is given, the answers it goes by and the pictures. Raises Refused, NoReview and
    NoPicture. The browser is started last, since it takes the longest."""
    start = _start(finished)
    as_drawn = _as_brought(held, product, start)
    read_by = field_places.around(ctx.root, held, product)
    proposal = sketch_proposal.of(as_drawn, product, finished.request.data, read_by)
    assert proposal is not None, "`drawn` refuses a request that shows no real thing"
    most, on = limits.pictures.answers_bytes, ctx.on.isoformat()
    basis = sketch_readings.of(ctx.root, held, product, proposal, most, on)
    if not basis.answers:
        things = ", ".join(f"`{each.name}`" for each in basis.things)
        raise NoReview(NO_ANSWER, f"nothing research quoted says how {things} was")
    before = _drawn_from(held, finished, start)
    pictures = sketch_finished_pictures.of_page(ctx.root, finished.page, limits.pictures.pictures)
    case = Case(
        pictures=tuple(
            Shown(number, each.of, each.png)
            for number, each in enumerate(pictures.pictures, start=1)
        ),
        things=basis.things,
        answers=basis.answers,
        ideas=proposal.ideas,
        claims=_claims(before, proposal),
        found=tuple(_found(before)),
        guesses=tuple(_guesses(held, product, finished, before)),
    )
    return case, basis, pictures


# --- the words that were drawn --------------------------------------------------------------------


def _start(finished: Drawn) -> Mapping[str, Any]:
    """The start of the sketcher that drew it."""
    saved = shaping.moment(finished.version.get(shaping.AT))
    return requests.start_before(finished.request.data, saved) if saved is not None else {}


def _drawn_from(held: Holdings, finished: Drawn, start: Mapping[str, Any]) -> Review:
    """The review of the words its sketcher was started on: the latest by the moment of the `start`,
    which none of other words lets begin. Where all were made later, as for a sketch an earlier
    candidate saved, the latest."""
    every = sketch_reviews.of_request(held, finished.request_id)
    begun = shaping.moment(start.get(shaping.AT))
    by_then = [
        each
        for each in every
        if begun is not None and (at := shaping.moment(each.data.get(shaping.AT))) and at <= begun
    ]
    return (by_then or every)[-1]


def _as_brought(held: Holdings, product: str, start: Mapping[str, Any]) -> Holdings:
    """`held` with the words each element had at `start`, which its sketcher was given."""
    tree = elements.by_number(held, product)
    for each in map(as_mapping, as_list(start.get(requests.BROUGHT))):
        record = tree.get(each.get(requests.NUMBER) or 0)
        if record is not None:
            words = {key: each.get(key) for key in kinds.ELEMENT.fields}
            stood = replace(record, data={**record.data, **words})
            held = held.with_record(ids.ELEMENT_NAMESPACE, stood)
    return held


def _claims(before: Review, proposal: Proposal) -> tuple[Claim, ...]:
    """The claims that were drawn: those the review `before` judged, or, where it could judge none,
    the proposal's, each once, since a sketch drawn again already holds the notes it brought."""
    kept = [
        (as_text(each.get(fact_reviews.PLACE)) or "", as_text(each.get(fact_reviews.WORDS)) or "")
        for each in map(as_mapping, as_list(before.data.get(fact_reviews.CLAIMS)))
    ]
    told = kept or list(dict.fromkeys((each.place, each.words) for each in proposal.claims))
    return tuple(
        Claim(number, place, words, on_a_real_thing=False)
        for number, (place, words) in enumerate(told, start=1)
    )


def _found(before: Review) -> Iterator[str]:
    """What the review `before` found that may be a fault of the drawing too, with why the person
    had it drawn all the same."""
    for each in before.findings:
        if each.kind != fact_findings.HARMLESS:
            despite = (
                f" The person had it drawn all the same: {each.despite}" if each.despite else ""
            )
            yield f"{each.told}{despite}"


# --- what nobody knows ----------------------------------------------------------------------------


def _guesses(held: Holdings, product: str, finished: Drawn, before: Review) -> Iterator[Guess]:
    """What the sketcher, or the person who kept a view, says nobody described of each view that
    shows something real, and each claim the review `before` found no source for."""
    told = [*_undescribed(held, product, finished)]
    told += [
        (each.where, each.words) for each in before.findings if each.kind == fact_verdicts.NO_SOURCE
    ]
    for number, (place, words) in enumerate(dict.fromkeys(told), start=1):
        yield Guess(number, place, words)


def _undescribed(held: Holdings, product: str, finished: Drawn) -> Iterator[tuple[str, str]]:
    """What nobody described of each view of the drawing that is of a real element, or holds one,
    after which view that is."""
    named = (requests.IS_REAL.ids(each) for each in requests.real(finished.request.data))
    real = {element_values.number(each) for found in named for each in found}
    parts = sketches.parts(finished.version)
    kept = kept_views.of_product(held, product)
    told = as_mapping(finished.version.get(sketches.VIEWS))
    for code in dict.fromkeys(each.view for each in parts if each.view is not None):
        shown = {each.element for each in parts if each.view == code}
        shown |= {each.element for _, each in sketches.held_in(parts, code)}
        if real & shown:
            words = kept[code].data if code in kept else as_mapping(told.get(code))
            for each in as_list(words.get(sketch_folder.UNDESCRIBED)):
                yield f"in the view {code}", one_line(str(each))


# --- the yes --------------------------------------------------------------------------------------


def _question(case: Case, basis: Basis, pictures: Finished, limits: FactLimits) -> str:
    """The question that takes the person's yes to the run, with what it may cost at most."""
    its = limits.pictures
    dollars = (its.cents + its.cents_a_picture * len(case.pictures)) / 100
    minutes = math.ceil((its.seconds + its.ending) / 60)
    not_seen = f" Not looked at: {'; '.join(pictures.not_seen)}." if pictures.not_seen else ""
    return (
        f"Have the {count(len(case.pictures), 'finished picture', 'finished pictures')} of this "
        f"sketch held against its words and the {basis.said}? That takes one run of an agent, "
        f"about {dollars:.2f} US dollars at the most, and some "
        f"{count(minutes, 'minute', 'minutes')} at the most. The pictures, the words, what their "
        f"review found and the answers with their quotes go to the model's provider.{not_seen}"
    )
