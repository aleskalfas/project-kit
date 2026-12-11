"""What the commands that write a record share (DEC-002 points 3, 6 and 7): the location's files,
read with a refusal where they cannot be listed; the product a record goes into, which the location
must hold; the factors and principles an intended experience answers, each of the location and
never of another product; and what a record rests on, kept as a fingerprint of each, taken as the
record is written; and, once a principle's or a factor's words change, which verdicts judged it as
it stood and now count for nothing."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from _lib import fingerprint, ids, listing, model, support
from _lib.kinds import ANSWERS
from _lib.model import Holdings
from _lib.reading import as_list
from _lib.writes import Files, Refused


def held(files: Files) -> Holdings:
    """The files of the location `files` writes into. Raises Refused where they cannot be
    listed."""
    try:
        return model.read(files.root, files.location)
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{files.location}` cannot be listed: {exc}") from exc


def product_held(held_now: Holdings, product: str) -> None:
    """Refuse a product the location does not hold."""
    if product not in held_now.products:
        raise Refused(
            f"`{held_now.location}/` holds no product `{product}`: start it with "
            f"`pkit product new-product {product}`"
        )


def found(held_now: Holdings, record_id: str, kinds: Iterable[str]) -> model.Found:
    """The record `record_id`, of one of `kinds`. Raises Refused where the location holds none."""
    wanted = tuple(kinds)
    hit = held_now.find(record_id)
    if hit is None or hit.kind not in wanted:
        named = ids.named(record_id)
        said = named.kind if named is not None and named.kind in wanted else " or ".join(wanted)
        raise Refused(f"`{held_now.location}/` holds no {said} `{record_id}`")
    return hit


def answered(held_now: Holdings, product: str, given: Iterable[str]) -> dict[str, list[str]]:
    """The references an intended experience of `product` keeps to the factors and principles
    `given` names, under the key of the kind each is (`kinds.ANSWERS`), each once and in id order.
    Raises Refused for an id that names no factor or principle the location holds, or a factor of
    another product."""
    chosen: dict[str, set[str]] = {kind: set() for kind in ANSWERS.values()}
    for record_id in given:
        named = ids.named(record_id)
        if named is not None and named.product not in (None, product):
            raise Refused(
                f"`{record_id}` is a record of the product `{named.product}`, and a product "
                f"answers only its own factors and the shared principles"
            )
        hit = found(held_now, record_id, chosen)
        chosen[hit.kind].add(record_id)
    return {
        key: [ids.reference(kind, record_id) for record_id in sorted(chosen[kind])]
        for key, kind in ANSWERS.items()
    }


def experience_of(held_now: Holdings, product: str) -> model.Record:
    """The intended experience of `product`. Raises Refused where none is stated, since a quality
    is for the interaction it states."""
    record = held_now.of_kind(ids.EXPERIENCE_NAMESPACE).get(ids.experience_id(product))
    if record is None:
        raise Refused(
            f"the product `{product}` states no intended experience yet, and a quality is for the "
            f"interaction it states: state it first, `pkit product state-experience {product}`"
        )
    return record


def on_experience(held_now: Holdings, quality: dict[str, Any]) -> dict[str, Any]:
    """The quality `quality` resting on its product's intended experience as it now stands."""
    named = ids.named(quality.get("id"))
    product = named.product if named is not None else None
    if product is None:
        raise Refused(f"`{quality.get('id')}` is no quality's id")
    experience = experience_of(held_now, product)
    return {**quality, fingerprint.RESTS_ON: rests_on(held_now, [str(experience.data["id"])])}


def rests_on(held_now: Holdings, record_ids: Iterable[str]) -> dict[str, Any]:
    """The fingerprint of each record `record_ids` names, by its id, as the record now stands."""
    kept: dict[str, Any] = {}
    for record_id in sorted(set(record_ids)):
        hit = held_now.find(record_id)
        if hit is not None:
            kept[record_id] = fingerprint.of_record(hit.kind, hit.record.data).as_data()
    return kept


def answers(data: Mapping[str, Any]) -> list[str]:
    """The ids of the factors and principles the intended experience `data` answers."""
    found_ids: list[str] = []
    for key, kind in ANSWERS.items():
        for token in as_list(data.get(key)):
            record_id = ids.referred(token, kind)
            if record_id is not None:
                found_ids.append(record_id)
    return found_ids


def stopped(of: str, record_id: str, before: model.Record, research: model.Record | None) -> str:
    """What to say of the verdicts that judged the principle or factor `record_id`, of the kind
    `of`, as it stood before its words changed, which now count for nothing; empty where none
    did."""
    if research is None:
        return ""
    gone = [each for each in support.verdicts(of, before.data, research) if each.current]
    if not gone:
        return ""
    studies = ", ".join(f"`{each.study}`" for each in gone)
    return (
        f"The verdicts on {studies} judged the {of} as it stood, and count for nothing until you "
        f"give each again, `pkit product judge-study {record_id} <study> <verdict>`, or the {of} "
        f"goes back to what they judged."
    )
