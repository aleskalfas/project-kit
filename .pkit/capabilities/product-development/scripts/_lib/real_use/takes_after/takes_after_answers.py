"""The person's answers on a link that says what an element takes after (product-development DEC-016
point 4): what any answer, a change of the link as well as their word that it still holds, leaves
the link keeping of the field, so that it is quiet on all they answered on; and that word itself,
with why, for one link or several. It decides over the files read, and leaves the asking and the
writing to the commands."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use.takes_after import field_said, takes_after, takes_after_look_lines
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.records.acting import Context
from _lib.records.look import Look
from _lib.records.shaping import shaping_writes


@dataclass(frozen=True)
class Asked:
    """A link the person says still holds: the link as it stood, and why it needs a look, nothing
    where it needs none."""

    link: Link
    looks: tuple[Look, ...]


@dataclass(frozen=True)
class Confirmed:
    """The file of links of `product` as the person's word leaves it, with all its links, and each
    link they named."""

    product: str
    record: Record
    links: tuple[Link, ...]
    asked: tuple[Asked, ...]


def answered(entry: Mapping[str, Any], thing_id: str, field: Field) -> dict[str, Any]:
    """The link `entry` to the used thing `thing_id` as an answer of the person's leaves it: keeping
    what the `field` now says, the models meant that are set aside with none in their stead, and no
    gap to ask about."""
    left = (takes_after.MODELS_SET_ASIDE, takes_after.GAPS)
    models = [str(each) for each in as_list(entry.get(takes_after.MODELS))]
    gone = [each for each in models if field.models.gone(each) is not None]
    return {
        **{key: value for key, value in entry.items() if key not in left},
        takes_after.SAID: field_said.as_data(field.says(thing_id)),
        **({takes_after.MODELS_SET_ASIDE: gone} if gone else {}),
    }


def confirmed(
    ctx: Context, files: Files, held: Holdings, names: Iterable[str], because: str
) -> tuple[Confirmed, ...]:
    """Each link `names` names, by its element and its used thing, put into `files` as still
    holding, with why, `because`, where it needs a look; one entry for each product's file of links.
    Raises Refused for a name that is of no link of the location, or of one dropped."""
    by_product: dict[str, list[str]] = {}
    for name in names:
        element_id, _ = takes_after.named(name)
        record = held.element(element_id)
        named = ids.named(record.data["id"]) if record is not None else None
        if named is None or named.product is None:
            raise Refused(f"`{held.location}/` holds no element `{element_id}`")
        by_product.setdefault(named.product, []).append(name)
    return tuple(_of(ctx, files, held, each, of, because) for each, of in by_product.items())


def _of(
    ctx: Context, files: Files, held: Holdings, product: str, names: Sequence[str], because: str
) -> Confirmed:
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    field = field_said.of_product(files.root, held, product)
    links = takes_after.read(held, record.data, field) if record is not None else ()
    chosen = dict.fromkeys(_index(links, name) for name in names)
    assert record is not None, "a link found lies in a file"
    entries = [as_mapping(each) for each in as_list(record.data.get(takes_after.LINKS))]
    asked: list[Asked] = []
    for index in chosen:
        link = links[index]
        looks = takes_after_look_lines.of(link, field)
        asked.append(Asked(link, looks))
        if looks:
            now = answered(entries[index], link.thing.id, field)
            why = {takes_after.BECAUSE: because}
            entries[index] = shaping_writes.with_entry(ctx, now, takes_after.CONFIRMATIONS, why)
    after = Record(record.rel, {**record.data, takes_after.LINKS: entries})
    files.put(after.rel, after.data)
    return Confirmed(product, after, takes_after.read(held, after.data, field), tuple(asked))


def _index(links: Sequence[Link], name: str) -> int:
    for index, each in enumerate(links):
        if each.dropped is None and each.is_named(name):
            return index
    element_id, thing_id = takes_after.named(name)
    raise Refused(f"the element `{element_id}` does not take after `{thing_id}`")
