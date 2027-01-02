"""What is known of a used thing in one compared model, as both views of the page write it (DEC-014
point 4): part by part, what is said of the model itself, then what is said of another, always
under whose it is and what nobody knows of it (DEC-021 points 1 and 2); and what is missing, each
reason once, with the parts it holds for."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from _lib.common.levels import Stands
from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import statement_markup, sureness_markup
from _lib.pages.blocks.statement_markup import bare, judged_entry
from _lib.pages.places import place_pictures, thing_markup
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models import field_level_words
from _lib.real_use.models.field_comparison import Missing, ThingCompared
from _lib.real_use.models.thing_at_level import PartAt
from _lib.real_use.places import field_places
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_places import Shown, Statement


def said(thing: ThingCompared, model_id: str, keys: Iterable[str]) -> str:
    """What the parts `keys` of the thing say of the model; empty where they say nothing."""
    return facts(thing.parts_at(model_id, keys), thing_markup.beside(thing))


def facts(parts: Iterable[PartAt], beside: Beside) -> str:
    """What each of `parts`, all of one thing at one model, says there; empty where none says
    anything."""
    told = [_part(each, beside) for each in parts if _is_said(each)]
    return page_base.facts(told) if told else ""


def left_out(thing: ThingCompared, keys: Iterable[str]) -> str:
    """What was left out of each of the parts `keys` of the thing, each named; the same whatever the
    model."""
    heads = {key: f"Left out of {field_places.SAID[key]}" for key in keys}
    return sureness_markup.left_out_of(thing_markup.beside(thing), heads)


def whose(stands: Stands[Statement] | Stands[Shown]) -> str:
    """Whose it is that stands at the model, and under it, each on its line, what nobody knows of
    it; empty for the model's own."""
    limited = isinstance(stands.what, Statement) and stands.what.holds_for is not None
    first, *rest = field_level_words.each_said(
        stands, lambda each: f"<bdi>{text(each.name)}</bdi>", limited=limited
    ) or [""]
    if not first:
        return ""
    unknown = "".join(f'<span class="places-tied">{capital(each)}</span>' for each in rest)
    return f'<span class="places-tied places-tied-whose">{capital(first)}</span>{unknown}'


def smalls(shown: Iterable[Stands[Shown]], pictures: Mapping[str, Placed]) -> str:
    """The pictures `shown`, small, each that shows another model with whose it is; empty where
    there is none."""
    lines = [
        place_pictures.small(pictures[one.what.picture], one.what, whose(one), less=True)
        for one in shown
    ]
    return page_base.listed(lines, page_base.ROOM) if lines else ""


def nothing_applies(parts: Iterable[PartAt]) -> str:
    """The one mark of a thing the model had none of, where no part applies to it and nothing is
    said there of another; empty where any part does."""
    if any(part.applies or part.said.through for part in parts):
        return ""
    return statement_markup.mark(field_places.MARKS[field_places.DOES_NOT_APPLY])


def not_applying(parts: Iterable[PartAt]) -> tuple[str, ...]:
    """The parts that do not apply to the model, by their keys."""
    return tuple(each.key for each in parts if each.missing is not None and not each.applies)


def gaps(missing: Iterable[Missing], does_not_apply: Sequence[str] = ()) -> str:
    """Why nothing is said of the model itself, each reason once with the parts it holds for, those
    of one thing alone; empty where none is given."""
    by_reason: dict[str, list[str]] = {}
    for each in missing:
        what = field_places.SAID[each.part] if each.part is not None else "the whole piece"
        by_reason.setdefault(each.why, []).append(what)
    if does_not_apply:
        reason = field_places.MARKS[field_places.DOES_NOT_APPLY]
        by_reason[reason] = [field_places.SAID[key] for key in does_not_apply]
    lacks = "".join(
        f'<p class="places-lacks">{statement_markup.mark(reason, "span")} {", ".join(parts)}</p>'
        for reason, parts in by_reason.items()
    )
    return f'<div class="places-gaps">{lacks}</div>' if lacks else ""


def _is_said(part: PartAt) -> bool:
    """Whether anything stands there, of the model or of another."""
    return bool(part.said.stands)


def _part(part: PartAt, beside: Beside) -> str:
    entries = [
        judged_entry(f"{whose(each)}{bare(each.what, beside)}", each.what, part.key, beside)
        for each in part.said.stands
    ]
    return page_base.fact(line(field_places.SAID[part.key]), statement_markup.listed(entries))
