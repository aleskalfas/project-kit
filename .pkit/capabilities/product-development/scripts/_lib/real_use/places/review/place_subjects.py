"""What of a field place is judged (product-development DEC-017 points 1 and 3), and by what it is
told whether that changed since. A *subject* is the place's account, or one of its used things,
whole: none is ever split. A change is judged where it writes a statement or a mark, takes one away,
or gives a thing a new name, since the key of each (`field_place_keys`) then differs. A thing set
aside is judged with the account, for what the place then leaves out. A place as it stands is judged
where something in it was not reviewed, the level of a statement or a used thing it names among
that, where only its models were at fault and the run was not given a page's title, or where
passages were added since."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cached_property

from _lib.real_use.models.field_models import FieldModels
from _lib.real_use.places import field_place_covered, field_place_keys, field_place_of_models
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import PlaceReview, Verdict
from _lib.real_use.places.field_places import FieldPlace, UsedThing
from _lib.research.facts import fact_verdicts
from _lib.research.facts.fact_passages import Passage


@dataclass(frozen=True)
class Subject:
    """The account of a place, or one of its used things, `thing`, None for the account: its name,
    which for the account is the place's; all that is `said` of it and may be judged, in the order
    the place tells it; and, with the account, the used things this change sets aside, which are
    `gone`."""

    thing: UsedThing | None
    name: str
    said: tuple[Judgeable, ...]
    gone: tuple[UsedThing, ...] = ()

    @property
    def number(self) -> int | None:
        """The number of the used thing, None for the account."""
        return self.thing.number if self.thing is not None else None

    @property
    def basis(self) -> str:
        """What tells whether it is the very subject that was judged: a digest of all said of it,
        and of what was set aside with it."""
        covers = [
            self.number,
            sorted(each.key.sha256 for each in self.said),
            [[each.id, _instead(each)] for each in self.gone],
        ]
        return hashlib.sha256(json.dumps(covers).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Scope:
    """What one command has judged of a field place: the product; the `place` as it is or would be;
    the product's `places`, `place` in the place of its kept one; the `passages` research keeps for
    the product; the `models` of its field; and the subjects to judge."""

    product: str
    place: FieldPlace
    places: tuple[FieldPlace, ...]
    passages: Mapping[str, Passage] = field(repr=False)
    models: FieldModels = field(repr=False)
    subjects: tuple[Subject, ...]

    def of_all(self) -> tuple[Subject, ...]:
        """Every subject of the place that is in use and says something, whether it is to be judged
        or not."""
        return _subjects(self.place, self.places, self.passages)

    def said_at(self, place_id: str, number: int) -> tuple[Judgeable, ...]:
        """All that is said of the used thing `number` of the product's place `place_id` and may be
        judged."""
        return self._by_thing.get((place_id, number), ())

    @cached_property
    def _by_thing(self) -> Mapping[tuple[str, int], tuple[Judgeable, ...]]:
        return {
            (place.id, each.number): each.said
            for place in self.places
            for each in _subjects(place, self.places, self.passages)
            if each.number is not None
        }


def of_change(scope: Scope, before: FieldPlace | None, places: Iterable[FieldPlace]) -> Scope:
    """`scope` with the subjects that the change from `before`, None for a new place, has judged.
    `places` are the product's as they stood before. A place set aside has
    nothing judged."""
    if scope.place.set_aside is not None:
        return replace(scope, subjects=())
    every = {each.number: each for each in scope.of_all()}
    stood = (
        {each.number: each for each in _subjects(before, places, scope.passages)}
        if before is not None
        else {}
    )
    gone = _gone(before, scope.place)
    touched = [
        each
        for number, each in every.items()
        if number not in stood or stood[number].basis != each.basis
    ]
    # One that says nothing any more is judged for what it then leaves out.
    touched += [
        emptied for number in stood if (emptied := _emptied(scope, number, every)) is not None
    ]
    if gone:
        account = every.get(None) or Subject(None, scope.place.name, ())
        touched = [
            replace(account, gone=gone),
            *(each for each in touched if each.number is not None),
        ]
    return replace(scope, subjects=_in_order(touched))


def as_it_stands(scope: Scope, review: PlaceReview | None, *, again: bool) -> Scope:
    """`scope` with the subjects of a kept place that have something not reviewed by its `review`,
    or passages added since, or, `again`, with each."""
    found = {each.thing: each for each in review.of} if review is not None else {}
    kept = len(scope.passages)

    def is_open(subject: Subject) -> bool:
        held = found.get(subject.number)
        if held is None or held.found is None or held.instead is not None:
            return True
        counts = {
            each.judged: each
            for each in held.found.verdicts
            if each.verdict != fact_verdicts.NOT_JUDGED
        }
        return held.found.kept != kept or any(
            each.key not in counts or not stays(each, counts[each.key], scope.passages)
            for each in subject.said
        )

    return replace(scope, subjects=tuple(each for each in scope.of_all() if again or is_open(each)))


def stays(each: Judgeable, verdict: Verdict, passages: Mapping[str, Passage]) -> bool:
    """Whether `verdict`, which counts for `each`, stays as it is once the place is judged again: it
    covers the level and the used things named, and no title of a page it was given without may
    mend it."""
    return field_place_covered.whole(each, verdict) and not field_place_of_models.is_to_judge_anew(
        each, verdict, passages
    )


def _subjects(
    place: FieldPlace, places: Iterable[FieldPlace], passages: Mapping[str, Passage]
) -> tuple[Subject, ...]:
    """The account of `place` and each used thing of it in use, but one that says nothing that may
    be judged."""
    said = field_place_keys.judgeable(place, places, passages)
    of: dict[int | None, list[Judgeable]] = {}
    for each in said:
        of.setdefault(each.thing, []).append(each)
    found = [Subject(None, place.name, tuple(of.get(None, ())))]
    found += [Subject(each, each.name, tuple(of.get(each.number, ()))) for each in place.in_use]
    return tuple(each for each in found if each.said)


def _gone(before: FieldPlace | None, after: FieldPlace) -> tuple[UsedThing, ...]:
    """The used things that said something in `before` and are set aside in `after`."""
    stood = {each.number for each in before.in_use} if before is not None else set()
    in_use = {each.number for each in after.in_use}
    return tuple(
        each
        for each in after.used_things
        if each.number in stood and each.number not in in_use and _says_something(each)
    )


def _says_something(thing: UsedThing) -> bool:
    beside = bool(thing.other_names or thing.worked_together)
    return beside or any(each.written for each in thing.all_said)


def _emptied(
    scope: Scope, number: int | None, every: Mapping[int | None, Subject]
) -> Subject | None:
    """The subject `number`, where it is in use and says nothing any more."""
    if number in every:
        return None
    if number is None:
        return Subject(None, scope.place.name, ())
    thing = next((each for each in scope.place.in_use if each.number == number), None)
    return Subject(thing, thing.name, ()) if thing is not None else None


def _in_order(subjects: Sequence[Subject]) -> tuple[Subject, ...]:
    return tuple(sorted(subjects, key=lambda each: (each.number is not None, each.number or 0)))


def _instead(thing: UsedThing) -> str | None:
    return thing.set_aside.replaced_by if thing.set_aside is not None else None
