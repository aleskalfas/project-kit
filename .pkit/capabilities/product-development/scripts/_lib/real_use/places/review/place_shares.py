"""Sharing what is judged of a field place over runs (product-development DEC-017 point 2): as few
as have room for it, in the place's order, and no subject split. One that is too much for a run goes
alone, with as many of its answers as there is room for."""

from __future__ import annotations

from collections.abc import Container, Sequence
from dataclasses import replace

from _lib.real_use.places.review import place_case, place_file
from _lib.real_use.places.review.place_ready import Ready
from _lib.real_use.places.review.place_subjects import Scope
from _lib.research.facts import fact_judging
from _lib.research.facts.fact_limits import PlaceJudgingLimits


def shared(
    scope: Scope, ready: Sequence[Ready], alone: Container[str], limits: PlaceJudgingLimits
) -> list[tuple[Ready, ...]]:
    """`ready`, subjects of `scope`, shared over runs. One whose basis is among `alone` shares its
    run with none, such as one whose run did not end in its time."""
    shares: list[list[Ready]] = []
    bytes_left = statements_left = 0
    for each in ready:
        size, statements = size_of(scope, each), len(each.to_judge)
        is_alone = each.subject.basis in alone
        if is_alone or size > bytes_left or statements > statements_left:
            shares.append([])
            bytes_left, statements_left = limits.file_bytes, limits.statements
        shares[-1].append(each)
        bytes_left -= size
        statements_left -= statements
        if is_alone:
            bytes_left = 0
    return [tuple(each) for each in shares]


def fitted(scope: Scope, ready: Ready, limits: PlaceJudgingLimits) -> Ready:
    """`ready` with as many of its answers as a run that judges it alone has room for."""
    basis = ready.basis
    bare = replace(ready, basis=replace(basis, answers=()))
    room = max(0, limits.file_bytes - size_of(scope, bare))
    answers, more = fact_judging.fitting(basis.answers, room)
    return replace(
        ready, basis=replace(basis, answers=tuple(answers), not_given=basis.not_given + more)
    )


def size_of(scope: Scope, ready: Ready) -> int:
    """How many bytes `ready` takes in the file of a run."""
    return len(place_file.of_one(place_case.of(scope, [ready])).encode("utf-8"))
