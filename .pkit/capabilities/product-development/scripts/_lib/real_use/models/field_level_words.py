"""How prose says whose something is that is shown at a model and is not its own
(product-development DEC-014 point 1; DEC-021 points 1 and 2): which level it is of, and what that
is to this one; that nobody knows whether this one had it, or whether it is among those a limit
means; that the tie between the two was not judged, or that its review goes against it; and which
level a model is itself."""

from __future__ import annotations

from collections.abc import Callable

from _lib.common import levels
from _lib.common.levels import Related, Stands
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import FieldModels, Model
from _lib.research.facts import fact_verdicts

NOT_KNOWN = "not known whether this one had it"
_LIMITED = "nobody can tell whether this one is among those it holds for"
_TIE_NOT_JUDGED = "the tie between them is not judged"
_TIE_AGAINST = "the review goes against the tie between them"

#: What follows the name of another level, by what that is to this one.
_KNOWN_OF = {levels.GENERAL: " in general", levels.DEVICE: ", which was built in"}


def whose(stands: Stands[object], named: Callable[[Related], str], *, limited: bool = False) -> str:
    """How prose says whose `stands` is, such as `known of Lever machines in general; not known
    whether this one had it`, each level by the name that `named` writes; empty for what is the
    model's own. `limited` says that it holds only for some."""
    return "; ".join(each_said(stands, named, limited=limited))


def each_said(
    stands: Stands[object], named: Callable[[Related], str], *, limited: bool = False
) -> list[str]:
    """What `whose` joins, each by itself: first whose it is, then each thing nobody knows of it."""
    if not stands.whose:
        return []
    known = [f"of {named(each)}{_KNOWN_OF[each.relation]}" for each in _known(stands)]
    seen = [named(each) for each in stands.whose if each.relation == levels.EXAMPLE]
    return [
        *([f"known {'; '.join(known)}"] if known else []),
        *([f"seen in one of them, {'; '.join(seen)}"] if seen else []),
        *([NOT_KNOWN] if stands.standing == levels.IN_GENERAL else []),
        *([_LIMITED] if limited and stands.relation == levels.GENERAL else []),
        *_ties(stands),
    ]


def goes_against_a_tie(known: str) -> bool:
    """Whether `known`, which `whose` wrote, says that the review goes against a tie."""
    return _TIE_AGAINST in known


def placed(models: FieldModels, each: Model) -> str:
    """Which level the model `each` of `models` is: its name, what it is, and which it is one of, or
    was built into, as `Tall lamp: a type; is one of Lamps with a wick`."""
    ties = [
        f"{field_models.SAID_TIES.get(tie.tie, tie.tie)} {there.name}"
        for here, tie, there in models.standing_ties
        if here.id == each.id
    ]
    return f"{each.name}: {'; '.join([field_models.KINDS.get(each.kind, each.kind), *ties])}"


def _known(stands: Stands[object]) -> list[Related]:
    return [each for each in stands.whose if each.relation in _KNOWN_OF]


def _ties(stands: Stands[object]) -> list[str]:
    """What is to be said of the ties it comes down, none where each was found to hold."""
    down = [each.judged for each in stands.whose if each.relation == levels.GENERAL]
    judged = {*down} - {None, fact_verdicts.HOLDS}
    if not judged:
        return []
    return [_TIE_NOT_JUDGED if judged == {fact_verdicts.NOT_JUDGED} else _TIE_AGAINST]
