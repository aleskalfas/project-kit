"""Of which of a statement's models a run that judges a field place says that a passage says it,
held to its form (product-development DEC-014 point 2; DEC-017 point 2). It stands beside the
passage's quote, in the entry of a verdict (`place_verdicts`):

    {"passage": "old-manual", "quote": "the knob stays where it is left",
     "models": ["Tall lamp"], "models-by": "title"}

`models-by` is `passage`, as where it is left out, or `title`, where the passage names no model and
the title of its page does. What the passage itself names wins over that."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from _lib.common.reading import as_list
from _lib.real_use.places.field_place_reviews import MODELS_BY, TITLE, SaidBy
from _lib.research.facts.fact_passages import Passage

_PASSAGE = "passage"

#: Why the models were dropped.
NO_SAYER = "set of models said by neither a passage nor the title of its page"


def read(
    said_by: SaidBy,
    passage: Passage,
    by_name: Mapping[str, Sequence[str]],
    entry: Mapping[str, Any],
) -> tuple[SaidBy, bool]:
    """`said_by`, of `passage`, with the title the run was given and the models `entry` names, each
    of those a statement names, `by_name`; and whether what it says of them stands."""
    models = tuple(
        dict.fromkeys(
            model
            for name in as_list(entry.get("models"))
            for model in by_name.get(str(name).casefold(), ())
        )
    )
    by = entry.get(MODELS_BY) or _PASSAGE
    stands = not models or by == _PASSAGE or (by == TITLE and bool(passage.title))
    # A title is kept only where somebody asks of which model the passage says it.
    title = passage.title if by_name else ""
    if not models or not stands:
        return replace(said_by, title=title), stands
    return replace(said_by, title=title, models=models, by_title=by == TITLE), True


def joined(earlier: SaidBy | None, later: SaidBy) -> SaidBy:
    """What two quotes of one passage say, as one, with the words of the `earlier`. Where one names
    its models by the passage, those of the other that the title alone names do not count."""
    if earlier is None:
        return later
    both = [each for each in (earlier, later) if each.models]
    own = [each for each in both if not each.by_title] or both
    return replace(
        earlier,
        models=tuple(dict.fromkeys(model for each in own for model in each.models)),
        by_title=bool(own) and own[0].by_title,
    )
