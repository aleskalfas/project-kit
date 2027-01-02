"""The review of a field place as it would be kept (product-development DEC-017 point 7): what a
place keeps already, with each subject that was judged, could not be, or that the person wanted no
review of, in the place of its earlier entry. Each statement, each mark and each thing left out is
numbered through the place, in its order, so that the person can name it."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace

from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_place_reviews import Declined, Found, PlaceReview, Reviewed
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.real_use.places.review.place_tried import Tried
from _lib.real_use.places.review.place_waiting import Waiting


@dataclass(frozen=True)
class Whole:
    """The review of a place with the subjects one command has judged: those that were `judged`;
    those that have no review, `without`, and of these the ones nobody had judged as they stand,
    `missing`; what each subject judged was tried as, by its number; and of what is left out, by its
    number in the review, each that the person had left out knowingly."""

    review: PlaceReview
    judged: tuple[Subject, ...]
    without: tuple[Subject, ...]
    missing: tuple[Subject, ...]
    tried: Mapping[int | None, Tried] = field(default_factory=dict)
    still: Mapping[int, LeftOut] = field(default_factory=dict)


def of(
    scope: Scope, kept: PlaceReview | None, waiting: Waiting, declined: Declined | None = None
) -> Whole:
    """The review of the place of `scope`, whose kept one is `kept`, with what waits of its
    subjects. One that nobody had judged as it stands is `declined`, where that is given."""
    stood = {each.thing: each for each in kept.of} if kept is not None else {}
    entries = dict(stood)
    judged, without, missing = [], [], []
    tried: dict[int | None, Tried] = {}
    for subject in scope.subjects:
        number, found = subject.number, waiting.tried.get(subject.basis)
        earlier = _of_now(stood.get(number), subject)
        if found is None:
            missing.append(subject)
            without.append(subject)
            if declined is not None:
                name, at = subject.name, declined.moment
                entries[number] = Reviewed(number, name, at, earlier, declined)
            continue
        tried[number] = found
        if found.is_judged:
            judged.append(subject)
            entries[number] = found.reviewed
        else:
            without.append(subject)
            entries[number] = replace(found.reviewed, found=earlier)
    numbered, still = _numbered(scope, entries, tried)
    return Whole(
        review=PlaceReview(scope.place.id, numbered),
        judged=tuple(judged),
        without=tuple(without),
        missing=tuple(missing),
        tried=tried,
        still=still,
    )


def as_kept(scope: Scope, kept: PlaceReview) -> Whole:
    """The review `kept` of the place of `scope` as it stands, with each subject it judged, and
    those its latest try made no review of. Nothing says which of what it found left out the person
    left out knowingly, so each that they left out of a part is taken for one found there."""
    found = {each.thing: each.found for each in kept.of if each.found is not None}
    judged = tuple(each for each in scope.of_all() if each.number in found)
    none_made = {each.thing for each in kept.of if each.instead is not None}
    without = tuple(each for each in scope.of_all() if each.number in none_made)
    still: dict[int, LeftOut] = {}
    for subject in judged:
        thing = subject.thing
        knowingly = list((thing.kept if thing is not None else scope.place.account.kept).left_out)
        for each in (one for one in found[subject.number].left_out if one.misleads):
            one = next((left for left in knowingly if left.part == each.part), None)
            if one is not None:
                knowingly.remove(one)
                still[each.number] = one
    return Whole(kept, judged, without, missing=(), still=still)


def _of_now(earlier: Reviewed | None, subject: Subject) -> Found | None:
    """What an `earlier` review found of `subject` that is of what it still says."""
    if earlier is None or earlier.found is None:
        return None
    said = {each.key for each in subject.said}
    verdicts = tuple(each for each in earlier.found.verdicts if each.judged in said)
    return replace(earlier.found, verdicts=verdicts)


def _numbered(
    scope: Scope, entries: Mapping[int | None, Reviewed], tried: Mapping[int | None, Tried]
) -> tuple[tuple[Reviewed, ...], dict[int, LeftOut]]:
    """`entries` in the order of the place, each verdict and each thing left out numbered through
    it, and, by these numbers, what the person had left out knowingly."""
    numbered: list[Reviewed] = []
    still: dict[int, LeftOut] = {}
    verdicts = left_out = 0
    for number in _order(scope, entries):
        each = entries[number]
        if each.found is not None:
            if number in tried and tried[number].is_judged:
                knowingly = tried[number].still
                still |= {
                    left_out + at: knowingly[one.number]
                    for at, one in enumerate(each.found.left_out, start=1)
                    if one.number in knowingly
                }
            each = replace(each, found=_from(each.found, verdicts, left_out))
            assert each.found is not None
            verdicts += len(each.found.verdicts)
            left_out += len(each.found.left_out)
        numbered.append(each)
    return tuple(numbered), still


def _from(found: Found, verdicts: int, left_out: int) -> Found:
    return replace(
        found,
        verdicts=tuple(
            replace(each, number=verdicts + at) for at, each in enumerate(found.verdicts, start=1)
        ),
        left_out=tuple(
            replace(each, number=left_out + at) for at, each in enumerate(found.left_out, start=1)
        ),
    )


def _order(scope: Scope, entries: Mapping[int | None, Reviewed]) -> Iterator[int | None]:
    """The numbers of `entries`, the account first, then each used thing the place holds."""
    for number in (None, *(each.number for each in scope.place.used_things)):
        if number in entries:
            yield number
