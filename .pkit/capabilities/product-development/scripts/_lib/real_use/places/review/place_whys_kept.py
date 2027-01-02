"""The person's whys as a field place keeps them (product-development DEC-017 points 3 and 7):
beside the parts of the account or the used thing, what they kept against the review, as its words
stand, and what they left out though that would mislead. A why of words that stand no more, or that
the review no longer goes against, goes with the write that judged them. So does what was left out,
once its part was written anew and the review finds it no more."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from typing import Any

from _lib.common.reading import as_list, as_mapping
from _lib.real_use.places import (
    field_place_kept,
    field_place_keys,
    field_place_sureness,
    field_places,
)
from _lib.real_use.places.field_place_kept import KeptAgainst, LeftOut
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.places.review import place_findings
from _lib.real_use.places.review.place_state import State
from _lib.real_use.places.review.place_subjects import Subject
from _lib.real_use.places.review.place_whole_review import Whole
from _lib.real_use.places.review.place_whys import Whys
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.research.facts import fact_verdicts


def kept(
    ctx: Context,
    data: Mapping[str, Any],
    place: FieldPlace,
    before: FieldPlace | None,
    state: State,
    whys: Whys,
) -> dict[str, Any]:
    """The `data` of `place`, as it would be written, with the person's `whys` on the findings of
    `state` in it, and without those of an earlier write that are of nothing any more. `before` is
    the place as it stood."""
    after = dict(data)
    for subject in state.whole.judged:
        entries = _entries(ctx, subject, place, before, state, whys)
        if subject.thing is None:
            if account := _with(as_mapping(after.get(field_places.ACCOUNT)), entries):
                after[field_places.ACCOUNT] = account
            continue
        after[field_places.USED_THINGS] = [
            _with(as_mapping(each), entries)
            if as_mapping(each).get(field_places.NUMBER) == subject.number
            else each
            for each in as_list(after.get(field_places.USED_THINGS))
        ]
    return after


def _with(data: Mapping[str, Any], entries: Mapping[str, list[Any]]) -> dict[str, Any]:
    """The account or the used thing `data` with `entries`, one that holds nothing left out."""
    kept_else = {key: value for key, value in data.items() if key not in entries}
    return {**kept_else, **{key: value for key, value in entries.items() if value}}


def _entries(
    ctx: Context,
    subject: Subject,
    place: FieldPlace,
    before: FieldPlace | None,
    state: State,
    whys: Whys,
) -> dict[str, list[Any]]:
    """What `subject` keeps of the person's whys: those of an earlier write that still are of
    something, and then the new ones."""
    thing, whole = subject.thing, state.whole
    held = thing.kept if thing is not None else place.account.kept
    against = [_against_data(each) for each in _still_against(held.against, subject, whole)]
    left = [_left_out_data(each) for each in _still_left_out(held.left_out, subject, before, whole)]
    for each in state.findings.asking:
        name = each.finding.name
        if each.subject.number != subject.number:
            continue
        why = {field_place_kept.WHY: whys.despite[name]}
        if each.said is not None:
            against.append(shaping_writes.stamped(ctx, {**_said_data(each.said), **why}))
        elif each.left_out is not None:
            part = {field_place_kept.PART: each.left_out.part}
            words = {field_place_kept.WORDS: whys.left_out[name]}
            left.append(shaping_writes.stamped(ctx, {**part, **words, **why}))
    return {field_place_kept.KEPT_AGAINST: against, field_place_kept.LEFT_OUT: left}


def _still_against(
    against: Sequence[KeptAgainst], subject: Subject, whole: Whole
) -> Iterator[KeptAgainst]:
    """Those of `against` whose words stand, but for what the review now finds good, each used thing
    they name among it."""
    found = next((each.found for each in whole.review.of if each.thing == subject.number), None)
    still = {*field_place_sureness.GOES_AGAINST, fact_verdicts.NOT_JUDGED}
    not_against = {
        each.judged
        for each in (found.verdicts if found is not None else ())
        if not {each.verdict, *(one.verdict for one in each.named)} & still
    }
    stand = [each for each in subject.said if each.key not in not_against]
    for each in against:
        if any(place_findings.is_of(each, said) for said in stand):
            yield each


def _still_left_out(
    left_out: Sequence[LeftOut], subject: Subject, before: FieldPlace | None, whole: Whole
) -> Iterator[LeftOut]:
    """Those of `left_out` that the review finds again, or whose part was not written anew."""
    found_again = list(whole.still.values())
    for each in left_out:
        if each in found_again or not _written_anew(subject, each.part, before):
            yield each


def _written_anew(subject: Subject, part: str, before: FieldPlace | None) -> bool:
    """Whether what the `part` of `subject` says is other than it said `before`."""
    stood = field_place_keys.judgeable(before, [before], {}) if before is not None else ()
    return _says(subject.said, subject, part) != _says(stood, subject, part)


def _says(said: Iterable[Judgeable], subject: Subject, part: str) -> set[tuple[Any, ...]]:
    return {
        (
            *(each.kind, each.words, each.holds_for, each.models),
            frozenset(_slugs(each)),
            frozenset(each.used_things),
        )
        for each in said
        if each.thing == subject.number and each.part == part
    }


def _slugs(said: Judgeable) -> list[str]:
    return list(dict.fromkeys(each.slug for each in said.sources))


def _said_data(said: Judgeable) -> dict[str, Any]:
    """A statement or a mark as it is told where the person kept it against the review."""
    key = field_place_kept.MARK if said.kind == field_place_keys.MARK else field_place_kept.WORDS
    return {
        field_place_kept.PART: said.part,
        key: said.words,
        **({field_place_kept.HOLDS_FOR: said.holds_for} if said.holds_for else {}),
        **({field_place_kept.MODELS: list(said.models)} if said.models else {}),
        **({field_place_kept.USED_THINGS: list(said.used_things)} if said.used_things else {}),
        **({field_place_kept.SOURCES: _slugs(said)} if said.sources else {}),
    }


def _against_data(each: KeptAgainst) -> dict[str, Any]:
    words = {field_place_kept.WORDS: each.words, field_place_kept.MARK: each.mark}
    beside = {
        field_place_kept.HOLDS_FOR: each.holds_for,
        field_place_kept.MODELS: list(each.models),
        field_place_kept.USED_THINGS: list(each.used_things),
        field_place_kept.SOURCES: list(each.sources),
    }
    return {
        field_place_kept.PART: each.part,
        **{key: value for key, value in {**words, **beside}.items() if value},
        **_by(each),
    }


def _left_out_data(each: LeftOut) -> dict[str, Any]:
    return {
        field_place_kept.PART: each.part,
        field_place_kept.WORDS: each.words,
        **_by(each),
    }


def _by(each: KeptAgainst | LeftOut) -> dict[str, str]:
    return {
        field_place_kept.WHY: each.why,
        field_place_kept.BY: each.by,
        field_place_kept.AT: each.moment,
    }
