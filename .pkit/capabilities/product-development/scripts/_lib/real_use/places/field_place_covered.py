"""What a verdict on a statement of a field place covers beside its words (product-development
DEC-020 point 2; DEC-021 point 2): the level it is said of, and each used thing it names. A verdict
given before these were judged goes on counting for the words, and of the rest it says *not
judged*."""

from __future__ import annotations

from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_reviews
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import Verdict
from _lib.research.facts import fact_verdicts

#: The levels that are a fault, and how prose says each.
WRONG_LEVELS = {
    field_place_reviews.TOO_GENERAL: "said of more than its source speaks of",
    field_place_reviews.TOO_NARROW: "said of less than its source speaks of",
}

#: How prose says that nobody judged the level.
LEVEL_NOT_JUDGED = "its level not judged"

#: How prose says whether the passages of a statement mean a used thing it names. Any other verdict
#: goes against that.
_MEANT = {
    fact_verdicts.HOLDS: "yes",
    fact_verdicts.NO_SOURCE: "no passage of its own says it",
    fact_verdicts.NOT_JUDGED: "not judged",
}


def meant_said(judged: str) -> str:
    """How prose says the verdict, `judged`, on whether a used thing a statement names is meant."""
    return _MEANT.get(judged, "contested, no passage it cites means it")


def level(each: Judgeable, verdict: Verdict | None) -> str | None:
    """What `verdict`, the one that counts for `each`, says of its level, or *not judged*; None
    where `each` has no level, where nothing counts for it, or where the verdict goes against it
    and says no more of its level."""
    if verdict is None or not each.has_level:
        return None
    unsaid = fact_verdicts.NOT_JUDGED if verdict.verdict == fact_verdicts.HOLDS else None
    return verdict.level or unsaid


def named(verdict: Verdict | None, thing: Mention) -> str:
    """What `verdict`, on a statement that names `thing`, says of that, by the name the thing has
    now. *Not judged* where it says nothing of one so named."""
    return next(
        (
            each.verdict
            for each in (verdict.named if verdict is not None else ())
            if each.used_thing == thing.id and each.name == thing.name
        ),
        fact_verdicts.NOT_JUDGED,
    )


def unjudged(each: Judgeable, verdict: Verdict | None) -> tuple[Mention, ...]:
    """The used things `each` names that `verdict`, which finds its words good, says nothing of.
    Where the words themselves are at fault, or nobody judged them, that is what is open."""
    if verdict is None or verdict.verdict != fact_verdicts.HOLDS:
        return ()
    return tuple(one for one in each.named if named(verdict, one) == fact_verdicts.NOT_JUDGED)


def whole(each: Judgeable, verdict: Verdict) -> bool:
    """Whether `verdict`, on the words of `each`, covers its level and each used thing it names
    too."""
    return level(each, verdict) != fact_verdicts.NOT_JUDGED and not unjudged(each, verdict)
