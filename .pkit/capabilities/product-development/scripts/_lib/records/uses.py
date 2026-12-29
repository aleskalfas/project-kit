"""What is worked out for a principle use each time it is read, never stored (DEC-001 points 5 and
6; DEC-002 points 7, 9 and 10): its principle; its support, which starts from its principle's and
adds what was tested in its product, of which this version records nothing, so it is its
principle's; the studies found to go against its principle, which `show` and `status` put beside it
for the person to judge and which ask for no look at it; and the product choices that act through
it, those of its product that name it."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.records import kinds, support


@dataclass(frozen=True)
class Standing:
    """A principle use as worked out: its principle's id, None where it names none, that
    principle's record, None where the location holds none, its support, the studies found to go
    against its principle, and the product choices that act through it, by their ids."""

    principle: str | None
    principle_record: Record | None
    support: str
    against: tuple[support.Verdict, ...]
    choices: dict[str, Record]


def standing(held: Holdings, use_id: str, use: Record) -> Standing:
    """The principle use `use_id`, whose file is `use`, as the location now holds it."""
    named = kinds.USES.ids(use.data)
    principle = named[0] if named else None
    record = held.principles.get(principle) if principle is not None else None
    verdicts = (
        support.verdicts(ids.PRINCIPLE_NAMESPACE, record.data, held.research_of(principle))
        if record is not None and principle is not None
        else []
    )
    return Standing(
        principle=principle,
        principle_record=record,
        support=support.support(verdicts),
        against=tuple(support.against(verdicts)),
        choices=acting_through(held, use_id),
    )


def acting_through(held: Holdings, use_id: str) -> dict[str, Record]:
    """The product choices that name the principle use `use_id`, by their ids, in id order."""
    named = ids.named(use_id)
    if named is None or named.product is None:
        return {}
    return {
        choice_id: record
        for choice_id, record in held.of_product(named.product, ids.CHOICE_NAMESPACE).items()
        if use_id in kinds.RESTS.ids(record.data, ids.PRINCIPLE_USE_NAMESPACE)
    }
