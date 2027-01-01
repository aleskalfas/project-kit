"""What is known of a used thing in one compared model, as both views of the page write it (DEC-014
point 4): part by part, what is said of the model itself, then what is known of a related model
alone, always with whose it is; and what is missing, each reason once, with the parts it holds
for."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import statement_markup, sureness_markup
from _lib.pages.blocks.statement_markup import bare, judged_entry
from _lib.pages.places import place_pictures, thing_markup
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models import field_models
from _lib.real_use.models.field_comparison import Missing, PartAt, ThingCompared, Through
from _lib.real_use.models.field_models import Related
from _lib.real_use.places import field_places
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_places import Shown


def said(thing: ThingCompared, model_id: str, keys: Iterable[str]) -> str:
    """What the parts `keys` of the thing say of the model; empty where they say nothing."""
    beside = thing_markup.beside(thing)
    parts = [_part(each, beside) for each in thing.parts_at(model_id, keys) if _is_said(each)]
    return page_base.facts(parts) if parts else ""


def left_out(thing: ThingCompared, keys: Iterable[str]) -> str:
    """What was left out of each of the parts `keys` of the thing, each named; the same whatever the
    model."""
    heads = {key: f"Left out of {field_places.SAID[key]}" for key in keys}
    return sureness_markup.left_out_of(thing_markup.beside(thing), heads)


def whose(related: Sequence[Related]) -> str:
    """That something is known of `related` models alone, and what each is to this one; empty where
    of none."""
    if not related:
        return ""
    said = field_models.known_of(related, lambda each: f"<bdi>{text(each.name)}</bdi>")
    return f'<span class="places-tied">{capital(said)}</span>'


def smalls(shown: Iterable[Through[Shown]], pictures: Mapping[str, Placed]) -> str:
    """The pictures `shown`, small, each that comes across a tie with whose it is; empty where there
    is none."""
    lines = [
        place_pictures.small(pictures[one.what.picture], one.what, whose(one.whose), less=True)
        for one in shown
    ]
    return page_base.listed(lines, page_base.ROOM) if lines else ""


def nothing_applies(parts: Iterable[PartAt]) -> str:
    """The one mark of a thing the model had none of, where no part applies to it and nothing comes
    across a tie; empty where any part does."""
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
    """Whether anything is said there of the model, or of a related one."""
    return bool(part.said.own or part.said.through)


def _part(part: PartAt, beside: Beside) -> str:
    entries = [judged_entry(bare(each), each, part.key, beside) for each in part.said.own]
    entries += [
        judged_entry(f"{bare(each.what)}{whose(each.whose)}", each.what, part.key, beside)
        for each in part.said.through
    ]
    return page_base.fact(line(field_places.SAID[part.key]), statement_markup.listed(entries))
