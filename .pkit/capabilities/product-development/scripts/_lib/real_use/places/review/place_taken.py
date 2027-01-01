"""What a write of a field place takes of its review (product-development DEC-017 points 3, 4 and
7): a change that writes a statement or a mark, or takes one away, is written only with a review of
just that, or with why none could be made, which only a judging the command ran says, or with the
person's word that they want none. What the review goes against takes their why, which the place
then keeps. What waited goes with the write."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_place_reviews
from _lib.real_use.places.field_place_reviews import Declined, PlaceReview
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.places.review import (
    place_open_lines,
    place_state,
    place_waiting,
    place_whys,
    place_whys_kept,
    place_yes,
)
from _lib.real_use.places.review.place_commands import Commands
from _lib.real_use.places.review.place_state import State
from _lib.real_use.places.review.place_subjects import Scope
from _lib.real_use.places.review.place_waiting import Which
from _lib.real_use.places.review.place_whys import DESPITE, LEFT_OUT
from _lib.records.acting import Context
from _lib.records.shaping import shaping

#: The flag by which the person wants no review, for this one write.
UNREVIEWED = "--unreviewed"


@dataclass(frozen=True)
class Given:
    """What the command that writes was given: the person's whys, and the guide's words for what is
    left out, each with its finding; and whether the person wants no review."""

    despite: Sequence[Sequence[str]]
    left_out: Sequence[Sequence[str]]
    unreviewed: bool


@dataclass(frozen=True)
class Taken:
    """What the write takes: the `data` of the place with the person's whys; its review, None where
    nothing of it asks for one; what the question says of it; and whether all that is written was
    judged, so that the yes rests on the reviewer's word and not on the person's look."""

    data: Mapping[str, Any]
    review: PlaceReview | None
    told: tuple[str, ...]
    is_reviewed: bool


def taken(
    ctx: Context,
    held: Holdings,
    scope: Scope,
    which: Which,
    before: FieldPlace | None,
    data: Mapping[str, Any],
    given: Given,
    *,
    draft: str,
    commands: Commands,
) -> Taken:
    """What the write of `data`, the place of `scope` as it would stand, takes of its review, which
    waits as `which`. `before` is the place as it stood, `draft` the digest of what was shown of the
    change itself, and `commands` those that the lines name. Raises Refused where it was not judged,
    where its words changed since, where a finding asks for a why and has none, and where what was
    shown is not what would be written."""
    if not scope.subjects:
        _nothing_given(given)
        return Taken(data, None, (), is_reviewed=False)
    waiting = place_waiting.read(ctx.root, which)
    at = shaping.written(ctx.moment)
    state = place_state.of(
        held, scope, waiting, Declined(ctx.who, at) if given.unreviewed else None
    )
    if given.unreviewed and not state.whole.missing:
        raise Refused(
            f"these very words were judged, or it was tried: leave `{UNREVIEWED}` out. "
            f"`{commands.listed_by}` tells what was found"
        )
    if state.whole.missing and not given.unreviewed:
        raise _not_judged(state, changed=bool(waiting.tried), judge=commands.judge)
    if not given.unreviewed and waiting.shown != state.digest(draft, commands.listed_by):
        raise Refused(
            f"what the review says is not what was shown last: `{commands.judge}` tells it as it "
            f"now is, and starts nothing for what was judged"
        )
    whys = place_whys.given(state.findings, given.despite, given.left_out)
    return Taken(
        data=place_whys_kept.kept(ctx, data, scope.place, before, state, whys),
        review=state.whole.review,
        told=(
            *state.lines(commands.listed_by),
            *place_whys.asked(state.findings, whys),
            *_declined(state, given),
            *([place_open_lines.NOT_BY_THE_PERSON] if state.whole.judged else []),
        ),
        is_reviewed=not state.whole.without and state.findings.all_judged,
    )


def put(files: Files, place_rel: str, review: PlaceReview | None, which: Which) -> None:
    """Put `review` into `files` beside its place, whose file is `place_rel`, and take away what
    waited; nothing where there is none."""
    if review is None:
        return
    field_place_reviews.put(files, place_rel, review)
    files.take_away(which.rel)


def ended(ctx: Context, product: str, which: Which) -> None:
    """End the yes the judging ran under, once its review is written."""
    place_yes.end(ctx, product, which)


def _declined(state: State, given: Given) -> list[str]:
    if not given.unreviewed:
        return []
    names = ", ".join(one_line(each.name) for each in state.whole.missing)
    return [f"Not reviewed, since you want no review of it: {names}."]


def _not_judged(state: State, *, changed: bool, judge: str) -> Refused:
    names = ", ".join(f"`{one_line(each.name)}`" for each in state.whole.missing)
    why = (
        f"the words changed since they were judged, of {names}: have them judged again, which "
        f"judges only what changed"
        if changed
        else f"nobody held this against what research quoted yet, {names}: have it judged"
    )
    return Refused(
        f"{why}, `{judge}`, or, where the person wants no review, write it with `{UNREVIEWED}`"
    )


def _nothing_given(given: Given) -> None:
    for flag, is_given in ((DESPITE, given.despite), (LEFT_OUT, given.left_out)):
        if is_given:
            raise Refused(f"nothing in this is judged, so no finding asks for `{flag}`")
