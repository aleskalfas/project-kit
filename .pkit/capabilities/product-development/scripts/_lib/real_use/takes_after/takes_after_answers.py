"""The person's answers on a link that says what an element takes after (product-development DEC-016
point 4): what any answer, a change of the link as well as their word that it still holds, leaves
the link keeping of the field, so that it is quiet on all they answered on; and, with why, for one
link or several, that word itself, or that a change of the element's words answers them. It decides
over the files read, and leaves the asking and the writing to the commands."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use import persons_yes
from _lib.real_use.takes_after import (
    field_said,
    takes_after,
    takes_after_contested,
    takes_after_look_lines,
)
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.records.acting import Context
from _lib.records.look import Look
from _lib.records.recording import Acted
from _lib.records.shaping import shaping_writes


@dataclass(frozen=True)
class Asked:
    """A link the person answers on: the link as it stood, and why it needs a look, nothing where
    it needs none."""

    link: Link
    looks: tuple[Look, ...]


@dataclass(frozen=True)
class Answered:
    """The file of links of `product` as the person's answer leaves it, with all its links, and each
    link they named."""

    product: str
    record: Record
    links: tuple[Link, ...]
    asked: tuple[Asked, ...]


def answered(entry: Mapping[str, Any], thing_id: str, field: Field) -> dict[str, Any]:
    """The link `entry` to the used thing `thing_id` as an answer of the person's leaves it: keeping
    what the `field` now says and what of that is contested, the models meant that are set aside
    with none in their stead, and no gap to ask about."""
    left = (takes_after_contested.CONTESTED, takes_after.MODELS_SET_ASIDE, takes_after.GAPS)
    says = field.says(thing_id)
    models = [str(each) for each in as_list(entry.get(takes_after.MODELS))]
    gone = [each for each in models if field.models.gone(each) is not None]
    return {
        **{key: value for key, value in entry.items() if key not in left},
        takes_after.SAID: field_said.as_data(says),
        **takes_after_contested.as_data(takes_after_contested.among(says)),
        **({takes_after.MODELS_SET_ASIDE: gone} if gone else {}),
    }


def confirmed(
    ctx: Context, files: Files, held: Holdings, names: Iterable[str], because: str
) -> tuple[Answered, ...]:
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
    why = {takes_after.BECAUSE: because}
    return tuple(
        _with_entry(ctx, files, held, each, of, takes_after.CONFIRMATIONS, why)
        for each, of in by_product.items()
    )


def by_element_words(ctx: Context, acted: Acted, names: Sequence[str], why: str) -> Answered:
    """Each link `names` names, by its element and its used thing, put into the write as answered by
    the change of the words of its element, `acted`, made because of `why`. Raises Refused for a
    name that is of no link of that element, or of one that needs no look."""
    for name in names:
        element_id, thing_id = takes_after.named(name)
        if not thing_id or ids.read_numbered(element_id) != ids.read_numbered(acted.id):
            raise Refused(
                f"`{name}` names no link of `{acted.id}`, whose words change: a link of it is "
                f"named `{acted.id}:<used-thing>`, as `status` names it"
            )
    entry = {persons_yes.CHANGED: [takes_after.ELEMENT_WORDS], persons_yes.WHY: why}
    answered_now = _with_entry(
        ctx, acted.files, acted.held, acted.product, names, persons_yes.HISTORY, entry
    )
    for each in answered_now.asked:
        if not each.looks:
            raise Refused(
                f"the {takes_after.SPOKEN} `{each.link.name}` needs no look, so the change answers "
                f"nothing there: leave it out"
            )
    return answered_now


def _with_entry(
    ctx: Context,
    files: Files,
    held: Holdings,
    product: str,
    names: Sequence[str],
    key: str,
    entry: Mapping[str, Any],
) -> Answered:
    """The links of `product` that `names` names, each that needs a look put into `files` as
    answered, with `entry`, who said so and the moment added under `key`."""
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
            entries[index] = shaping_writes.with_entry(ctx, now, key, entry)
    after = Record(record.rel, {**record.data, takes_after.LINKS: entries})
    files.put(after.rel, after.data)
    return Answered(product, after, takes_after.read(held, after.data, field), tuple(asked))


def _index(links: Sequence[Link], name: str) -> int:
    for index, each in enumerate(links):
        if each.dropped is None and each.is_named(name):
            return index
    element_id, thing_id = takes_after.named(name)
    raise Refused(f"the element `{element_id}` does not take after `{thing_id}`")
