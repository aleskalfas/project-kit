"""Of which models a statement's own passages say it, as its verdict holds and as the passages now
stand (product-development DEC-014 point 2; DEC-017 point 5). A passage says it of a model it names,
or, where it names none, of the one the title of its page names, as a manual's page does. What a
title says counts only while the page has the title the run was given.

Where the words hold and no source says of which model, the words are not at fault, and nothing
counts for that model. A verdict that came to this before the run was given the title is given
anew once the place is judged again. This is the one place that asks it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from _lib.real_use.places import field_place_covered
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import SaidBy, Verdict
from _lib.research.facts import fact_verdicts
from _lib.research.facts.fact_passages import Passage


@dataclass(frozen=True)
class OfModels:
    """Of which of its models a statement's passages say it: those that only the title of a
    passage's page names, `by_title`, by the passage's slug; those `unsaid`, none where its words do
    not hold or no passage of its own says them; whether these are `all` it names; and whether a
    page's title that may name them was not looked at, `untitled`."""

    by_title: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    unsaid: tuple[str, ...] = ()
    all: bool = False
    untitled: bool = False

    @property
    def told(self) -> str | None:
        """That the words hold, and no source says of which model; None where that is not so."""
        if not self.unsaid:
            return None
        lacks = "of which model" if self.all else "so of each model it names"
        unseen = ", and the title of its page was not looked at yet" if self.untitled else ""
        return f"its words hold, but no source says {lacks}{unseen}"


#: That of something no review judged.
UNKNOWN = OfModels()


def of(each: Judgeable, verdict: Verdict | None, passages: Mapping[str, Passage]) -> OfModels:
    """What `verdict`, the one that counts for `each`, says of that, by the product's `passages`."""
    if verdict is None or not each.models:
        return UNKNOWN
    counting = backing(each, verdict, passages)
    lacking = _lacking(each, counting, passages)
    holds = verdict.verdict == fact_verdicts.HOLDS
    return OfModels(
        by_title={
            one.passage: models
            for one in counting
            if one.by_title and (models := said_of(one, passages[one.passage]))
        },
        unsaid=lacking if holds else (),
        all=len(lacking) == len(each.models),
        untitled=_untitled(counting, passages),
    )


def is_to_judge_anew(each: Judgeable, verdict: Verdict, passages: Mapping[str, Passage]) -> bool:
    """Whether `verdict` finds no more wrong with `each` than its models or their level, and the
    run was not given a title that may mend that."""
    of_the_level = verdict.level in field_place_covered.WRONG_LEVELS
    if verdict.verdict != fact_verdicts.HOLDS and not (
        of_the_level and verdict.verdict == fact_verdicts.SAYS_MORE
    ):
        return False
    counting = backing(each, verdict, passages)
    return bool(_lacking(each, counting, passages)) and _untitled(counting, passages)


def backing(
    each: Judgeable, verdict: Verdict, passages: Mapping[str, Passage]
) -> tuple[SaidBy, ...]:
    """The passages `each` cites that say it by its `verdict`, none that addresses an AI, and none
    that research no longer keeps."""
    cited = {one.slug for one in each.sources}
    return tuple(
        one
        for one in verdict.said_by
        if not one.addresses_an_ai and one.passage in cited and one.passage in passages
    )


def said_of(one: SaidBy, passage: Passage) -> tuple[str, ...]:
    """The models `one`, of `passage`, says a statement of, by their ids."""
    return () if one.by_title and one.title != passage.title else one.models


def _lacking(
    each: Judgeable, counting: tuple[SaidBy, ...], passages: Mapping[str, Passage]
) -> tuple[str, ...]:
    """The models `each` names that none of its passages says it of; none where no passage says
    it at all."""
    said = {model for one in counting for model in said_of(one, passages[one.passage])}
    return tuple(model for model in each.models if model not in said) if counting else ()


def _untitled(counting: tuple[SaidBy, ...], passages: Mapping[str, Passage]) -> bool:
    return any((title := passages[one.passage].title) and title != one.title for one in counting)
