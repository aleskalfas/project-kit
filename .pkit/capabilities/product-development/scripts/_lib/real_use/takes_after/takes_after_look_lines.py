"""The words in which every command says why a link that says what an element takes after needs a
look (product-development DEC-016 point 4), as it says it of any record (`look`): what the field
said of a thing before and what it says now, with how sure that is, which of it is contested since,
or what was set aside and what takes its place. What
the field says comes from what others wrote, so each stands on one line, with no sign a terminal
acts on."""

from __future__ import annotations

from pathlib import Path

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import field_said, takes_after, takes_after_looks
from _lib.real_use.takes_after.field_said import Field, Said
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_looks import Reason
from _lib.records import look
from _lib.records.look import Look


def of_product(root: Path, held: Holdings, product: str) -> dict[str, tuple[Look, ...]]:
    """Why each link of `product` that needs a look needs one, by the link's name, in the order the
    file of links holds them."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    if record is None:
        return {}
    field = field_said.of_product(root, held, product)
    links = takes_after.read(held, record.data, field)
    return {each.name: found for each in links if (found := of(each, field))}


def of(link: Link, field: Field) -> tuple[Look, ...]:
    """Why `link` needs a look, by what its product now keeps of its `field`; none where it needs
    none."""
    return tuple(_look(each) for each in takes_after_looks.reasons(link, field))


def _look(reason: Reason) -> Look:
    if reason.aside is None:
        return Look(reason.about.id, reason.why, reason.at, detail=_otherwise(reason))
    because = one_line(reason.aside.why).rstrip(" .")
    return Look(reason.about.id, reason.why, reason.at, because, _nothing_more(reason))


def _nothing_more(reason: Reason) -> str:
    """What follows from a thing or its place being set aside, and what takes its place; nothing to
    add for a model."""
    if reason.of is None or reason.aside is None:
        return ""
    instead = reason.aside.replaced_by
    takes = f", and `{instead}` takes its place" if instead else ""
    return f"so what is said of {field_place_lines.called(reason.of)} counts no more{takes}"


def _otherwise(reason: Reason) -> str:
    """What the field said and says in one part of a thing, or says there that is contested
    since."""
    now = _all(reason.now)
    if reason.no_longer:
        now = "nothing, since it is a piece of the thing no longer"
    part = field_places.SAID.get(reason.part or "", reason.part or "")
    of = field_place_lines.called(reason.about)
    if reason.why == look.CONTESTED:
        return f"on {part}, of {of}: it says {now}"
    return f"on {part}, of {of}: it said {_all(reason.before)}, and now says {now}"


def _all(said: tuple[Said, ...]) -> str:
    return " and ".join(_quoted(each) for each in said) or "nothing"


def _quoted(said: Said) -> str:
    only = f" (holds for: {one_line(said.holds_for)})" if said.holds_for else ""
    models = field_place_lines.of_models(said.of).replace("  (", " (", 1)
    sure = f" ({said.sure.told})" if said.sure is not None else ""
    return f'"{one_line(said.words)}"{only}{models}{sure}'
