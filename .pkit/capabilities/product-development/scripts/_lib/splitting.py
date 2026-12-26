"""What a variation split off as a product of its own takes, all or none (product-development
DEC-006 point 6): the variation's whole skeleton, each shaping point with its latest state, or, for
a variation set aside, its state at the moment the variation was set aside, with the original's who
and when, renumbered under the new product as skeleton points, each naming as text the one it came
from; copies of the original's intended experience and qualities as they stand, keeping their who
and when; copies of its factors with no research file, so each one's support starts again as
assumed; copies of every element as it stands, retired ones and histories included, the elements a
shaping point of the skeleton concerns among them (DEC-007); and the record of where it came from,
the original product's id and the variation's, as text. Every copied record takes an id under the
new product, every reference among the copies is rewritten to the new ids, and each fingerprint that
matched before the split is taken again over the copies, so the split makes nothing need a look that
did not before. Principle uses, product choices, research notes, explorations and their reports, and
sketch requests and sketches, which serve the original's shaping points, stay with the original. How
its sketches look is no record, and the command that splits copies it (`sketch_style`)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from _lib import elements, fingerprint, ids, kinds, layout, numbering, shaping
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping
from _lib.references import retargeted


@dataclass(frozen=True)
class Split:
    """What a split writes for the new product: each record as it would stand, and the highest
    number it gives in each numbering of the new product."""

    records: list[Record]
    numbers: dict[str, int]


def taken(
    held: Holdings,
    variation_id: str,
    new: str,
    origin: Mapping[str, Any],
    upto: datetime | None,
) -> Split:
    """The records the product `new` takes from the variation `variation_id`, its whole skeleton
    read at `upto`, or now, with `origin`, the record of where it came from, as its own."""
    named = ids.named(variation_id)
    product = named.product if named is not None and named.product else ""
    placed = shaping.taking_part(shaping.whole_skeleton(held, variation_id, upto))
    renamed, numbers = _renumbered(held, product, placed, new)
    experience = held.of_kind(ids.EXPERIENCE_NAMESPACE).get(ids.experience_id(product))
    copies: dict[str, Record] = {}
    folder = layout.product_folder(held.location, new)
    for factor_id in held.of_product(product, ids.FACTOR_NAMESPACE):
        _copy(
            copies,
            folder,
            renamed[factor_id],
            {**_record(held, factor_id), "id": renamed[factor_id]},
        )
    if experience is not None:
        data = _rewritten(dict(experience.data), "factors", ids.FACTOR_NAMESPACE, renamed)
        data = _retaken(held, data, renamed, copies)
        _copy(
            copies,
            folder,
            renamed[ids.experience_id(product)],
            {**data, "id": ids.experience_id(new)},
        )
    for quality_id in held.of_product(product, ids.QUALITY_NAMESPACE):
        data = _retaken(held, dict(_record(held, quality_id)), renamed, copies)
        _copy(copies, folder, renamed[quality_id], {**data, "id": renamed[quality_id]})
    for each in placed:
        _copy(copies, folder, renamed[each.point], _point(held, each, renamed, copies))
    for old, record in elements.of_product(held, product).items():
        data = retargeted({**record.data, "id": renamed[old]}, _to_copies(held, renamed))
        _copy(copies, folder, renamed[old], data)
    split_from = ids.split_from_id(new)
    _copy(copies, folder, split_from, {**origin, "id": split_from})
    return Split(list(copies.values()), numbers)


def _renumbered(
    held: Holdings, product: str, placed: list[shaping.Placed], new: str
) -> tuple[dict[str, str], dict[str, int]]:
    """The id each copied record takes under `new`, by the one it has, each kind numbered on from
    the numbers `new` gave before, its slug or its name kept; and the highest number given in each
    numbering of `new`."""
    kept_numbers, given = numbering.kept(held), held.numbered()
    renamed: dict[str, str] = {}
    if ids.experience_id(product) in held.of_kind(ids.EXPERIENCE_NAMESPACE):
        renamed[ids.experience_id(product)] = ids.experience_id(new)
    numbers: dict[str, int] = {}
    groups: tuple[tuple[str, dict[str, str]], ...] = (
        (ids.FACTOR_KIND, dict.fromkeys(held.of_product(product, ids.FACTOR_NAMESPACE), "")),
        (ids.QUALITY_KIND, dict.fromkeys(held.of_product(product, ids.QUALITY_NAMESPACE), "")),
        (ids.SHAPING_POINT_KIND, {each.point: ids.slug_of(each.point) or "" for each in placed}),
        (
            ids.ELEMENT_KIND,
            {
                old: elements.name_of(record.data)
                for old, record in elements.of_product(held, product).items()
            },
        ),
    )
    for short, slugs in groups:
        if not slugs:
            continue
        own = ids.numbering_of(new, short)
        first = numbering.next_number(kept_numbers, given, own)
        for number, (old, slug) in enumerate(slugs.items(), first):
            plain = ids.numbered_id(new, short, number)
            renamed[old] = f"{plain}-{slug}" if slug else plain
        numbers[own] = first + len(slugs) - 1
    return renamed, numbers


def _record(held: Holdings, record_id: str) -> Mapping[str, Any]:
    hit = held.find(record_id)
    return hit.record.data if hit is not None else {}


def _copy(copies: dict[str, Record], folder: str, record_id: str, data: Mapping[str, Any]) -> None:
    copies[record_id] = Record(f"{folder}/{record_id}{layout.SUFFIX}", dict(data))


def _to_copies(held: Holdings, renamed: Mapping[str, str]) -> Callable[[str], str]:
    """The id of the copy of the record an id names, or that id where the record is not copied, as a
    principle, which is the repository's, is not."""

    def copied(named: str) -> str:
        element = held.element(named)
        return renamed.get(str(element.data["id"]) if element is not None else named, named)

    return copied


def _point(
    held: Holdings, placed: shaping.Placed, renamed: Mapping[str, str], copies: Mapping[str, Record]
) -> dict[str, Any]:
    """The copy of a shaping point of the whole skeleton: its question and options, its state as the
    skeleton was read, with who and when, its qualities and fingerprints taken over the copies, the
    copies of the elements it concerns, and the id of the point it came from, as text; a skeleton
    point, informed by nothing."""
    data = placed.record.data
    state = _rewritten(dict(placed.state.entry), shaping.QUALITIES, ids.QUALITY_NAMESPACE, renamed)
    state = _retaken(held, state, renamed, copies)
    options = shaping.options_of(data)
    concerned = kinds.CONCERNS.content({ids.ELEMENT_NAMESPACE: kinds.CONCERNS.ids(data)})
    return {
        "pkit_schema": layout.SHAPING_POINT,
        "schema_version": 1,
        "id": renamed[placed.point],
        shaping.CAME_FROM: placed.point,
        shaping.QUESTION: data.get(shaping.QUESTION),
        **({shaping.OPTIONS: options} if options else {}),
        **retargeted(concerned, _to_copies(held, renamed)),
        shaping.STATES: [state],
    }


def _rewritten(
    data: dict[str, Any], key: str, namespace: str, renamed: Mapping[str, str]
) -> dict[str, Any]:
    """`data` with each reference under `key` to a record of `namespace` named by its copy's id."""
    if key not in data:
        return data
    tokens = []
    for token in as_list(data.get(key)):
        named = ids.referred(token, namespace)
        tokens.append(ids.reference(namespace, renamed[named]) if named in renamed else token)
    return {**data, key: sorted(tokens)}


def _retaken(
    held: Holdings, data: dict[str, Any], renamed: Mapping[str, str], copies: Mapping[str, Record]
) -> dict[str, Any]:
    """`data` with each fingerprint it keeps under `rests-on` kept under its ground's new id, and
    taken again over that ground's copy where it matched the original ground before the split; a
    ground that is not copied, a principle, is taken again as it stands."""
    kept = as_mapping(data.get(fingerprint.RESTS_ON))
    if not kept:
        return data
    again: dict[str, Any] = {}
    for ground, value in kept.items():
        hit = held.find(str(ground))
        new_id = renamed.get(str(ground), str(ground))
        if hit is None:
            again[new_id] = value
            continue
        standing = fingerprint.compare(
            value, lambda form, hit=hit: fingerprint.of_record(hit.kind, hit.record.data, form)
        )
        copy = copies.get(new_id)
        over = copy.data if copy is not None else hit.record.data
        matched = standing == fingerprint.MATCHES
        again[new_id] = fingerprint.of_record(hit.kind, over).as_data() if matched else value
    return {**data, fingerprint.RESTS_ON: dict(sorted(again.items()))}
