"""What of a field place a fact review judges, one by one, and the key of each, by which a verdict
counts (product-development DEC-017 points 2, 3 and 5): a fingerprint of the thing's number and
name, or the account's, the part, the words, the limit, the models and each passage cited, by its
slug and its words. Whatever of that changes, the key does, and the verdict counts no more.

How the pieces of a used thing worked together cites no passage. Its key covers the whole
explanation, and the key of every statement it rests on, at the thing and at its pieces, at another
place too. So a statement changed there has it judged again.

Marks on pictures are not judged, and neither is a question."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.real_use.cited import Cited
from _lib.real_use.places.field_places import FieldPlace
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts.fact_passages import Passage

#: What may be judged.
STATEMENT = "statement"
OTHER_NAME = "other-name"
WORKED_TOGETHER = "worked-together"
MARK = "mark"


@dataclass(frozen=True)
class Judgeable:
    """Something a review judges: the JSON Pointer it lies `at` in its place's file, a mark that
    stands for a whole part where the part does; the number of its used thing, None in the account;
    the name of that thing, or of the place; its part; its `kind`, one of the four above; its words,
    the other name, or the mark as a file writes it; its limit; its models, by their ids as the file
    gives them, none where it names none; the passages it cites; its key; the statements it rests
    on, for how pieces worked together; and whether it is `in_use`, which nothing of a used thing
    set aside is."""

    at: str
    thing: int | None
    name: str
    part: str
    kind: str
    words: str
    holds_for: str | None
    models: tuple[str, ...]
    sources: tuple[Cited, ...]
    key: Fingerprint
    rests_on: tuple[Judgeable, ...] = ()
    in_use: bool = True


def judgeable(
    place: FieldPlace, places: Iterable[FieldPlace], passages: Mapping[str, Passage]
) -> tuple[Judgeable, ...]:
    """All a review of `place` judges, in the order the place tells it, what is said of a used thing
    set aside among it. `places` are the product's, which hold the pieces that stand at another one:
    where `place` is a draft, it counts in place of the one among them that has its id. `passages`
    are the product's."""
    raise NotImplementedError
