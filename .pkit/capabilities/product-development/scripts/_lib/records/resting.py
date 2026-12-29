"""What a record rests on, kept beside its content as a fingerprint of each record, by that record's
id, taken as the record is written (DEC-002 point 7): an intended experience rests on the factors
and principles it answers, a quality on its product's intended experience, a principle use's
argument on its principle and on that intended experience, and a product choice on the principle
uses, qualities and factors it names. A settled shaping point keeps the fingerprints of the intended
experience and the qualities it answers in the state that settled it, and a replacing point that of
the skeleton point it replaces beside its content (DEC-006 point 7). A record that rests on nothing
keeps no `rests-on`. Taking them again ends what a confirmation that the record still holds
answered, so it drops one; the command that confirms adds its own after."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, model
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Refused
from _lib.records import confirmation, fingerprint, kinds
from _lib.records.shaping import shaping


@dataclass(frozen=True)
class Kept:
    """The fingerprint a record keeps of one record it rests on: where it lies, or would, as a JSON
    Pointer, what lies there, and whether anything does."""

    pointer: str
    value: object
    present: bool


def rests_on(held_now: Holdings, record_ids: Iterable[str]) -> dict[str, Any]:
    """The fingerprint of each record `record_ids` names, by its id, as the record now stands."""
    kept: dict[str, Any] = {}
    for record_id in sorted(set(record_ids)):
        hit = held_now.find(record_id)
        if hit is not None:
            kept[record_id] = fingerprint.of_record(hit.kind, hit.record.data).as_data()
    return kept


def resting(
    held_now: Holdings, record: Mapping[str, Any], record_ids: Iterable[str]
) -> dict[str, Any]:
    """The record `record` resting on the records `record_ids` names as they now stand, and on
    nothing where they name none."""
    kept = {
        key: value
        for key, value in confirmation.without(record).items()
        if key != fingerprint.RESTS_ON
    }
    taken = rests_on(held_now, record_ids)
    return {**kept, fingerprint.RESTS_ON: taken} if taken else kept


def experience_of(held_now: Holdings, product: str, because: str) -> model.Record:
    """The intended experience of `product`. Raises Refused where none is stated, saying `because`,
    why the record that would rest on it waits for it."""
    record = held_now.of_kind(ids.EXPERIENCE_NAMESPACE).get(ids.experience_id(product))
    if record is None:
        raise Refused(
            f"the product `{product}` states no intended experience yet, and {because}: state it "
            f"first, `pkit product state-experience {product}`"
        )
    return record


def on_answers(held_now: Holdings, experience: Mapping[str, Any]) -> dict[str, Any]:
    """The intended experience `experience` resting on the factors and principles it answers."""
    return resting(held_now, experience, kinds.ANSWERS.ids(experience))


def on_experience(held_now: Holdings, quality: Mapping[str, Any]) -> dict[str, Any]:
    """The quality `quality` resting on its product's intended experience as it now stands."""
    experience = experience_of(
        held_now, _product_of(quality), "a quality is for the interaction it states"
    )
    return resting(held_now, quality, [str(experience.data["id"])])


def on_argument(held_now: Holdings, use: Mapping[str, Any]) -> dict[str, Any]:
    """The principle use `use` resting on its principle and on its product's intended experience,
    as they now stand."""
    experience = experience_of(held_now, _product_of(use), "a principle use's argument rests on it")
    return resting(held_now, use, [*kinds.USES.ids(use), str(experience.data["id"])])


def on_choice(held_now: Holdings, choice: Mapping[str, Any]) -> dict[str, Any]:
    """The product choice `choice` resting on the principle uses, qualities and factors it names."""
    return resting(held_now, choice, kinds.RESTS.ids(choice))


def on_shaping(held_now: Holdings, point: Mapping[str, Any]) -> dict[str, Any]:
    """The shaping point `point` with no confirmation, its latest state, where it is settled,
    resting on its product's intended experience, where it is stated, and the qualities it
    answers, and, where it is a replacing point not set aside, resting on the skeleton point it
    replaces, each as it now stands (DEC-006 point 7)."""
    kept = {
        key: value
        for key, value in confirmation.without(point).items()
        if key != fingerprint.RESTS_ON
    }
    state = shaping.latest(point)
    target = shaping.replaced(point)
    standing = shaping.grounds(point)
    if state is not None and state.name == shaping.SETTLED:
        entry = {key: value for key, value in state.entry.items() if key != fingerprint.RESTS_ON}
        taken = rests_on(held_now, [ground for ground in standing if ground != target])
        listed = list(as_list(point.get(shaping.STATES)))
        listed[state.index] = {**entry, fingerprint.RESTS_ON: taken} if taken else entry
        kept[shaping.STATES] = listed
    if target is not None and target in standing:
        taken = rests_on(held_now, [target])
        if taken:
            kept[fingerprint.RESTS_ON] = taken
    return kept


def on_replaced(held_now: Holdings, point: Mapping[str, Any]) -> dict[str, Any]:
    """The shaping point `point`, a replacing point not set aside, resting on the skeleton point it
    replaces as it now stands, all else kept as it is, a confirmation among it."""
    target = shaping.replaced(point)
    if target is None or target not in shaping.grounds(point):
        return dict(point)
    taken = rests_on(held_now, [target])
    return {**point, fingerprint.RESTS_ON: taken} if taken else dict(point)


def kept(kind: str, record: Mapping[str, Any]) -> dict[str, Kept]:
    """The fingerprint the record `record`, of the kind `kind`, keeps of each record it rests on,
    by that record's id: beside its content, or, for a shaping point's intended experience and
    qualities, in the state that settled it."""
    beside = as_mapping(record.get(fingerprint.RESTS_ON))
    found: dict[str, Kept] = {}
    state = shaping.latest(record) if kind == ids.SHAPING_POINT_NAMESPACE else None
    target = shaping.replaced(record) if kind == ids.SHAPING_POINT_NAMESPACE else None
    for ground in grounds(kind, record):
        if state is not None and ground != target:
            at = as_mapping(state.entry.get(fingerprint.RESTS_ON))
            pointer = f"/{shaping.STATES}/{state.index}/{fingerprint.RESTS_ON}/{ground}"
            found[ground] = Kept(pointer, at.get(ground), ground in at)
        else:
            pointer = f"/{fingerprint.RESTS_ON}/{ground}"
            found[ground] = Kept(pointer, beside.get(ground), ground in beside)
    return found


def grounds(kind: str, record: Mapping[str, Any]) -> list[str]:
    """The ids of the records the record `record`, of the kind `kind`, rests on as it now names
    them, whether or not the location holds them; none for a kind that rests on nothing."""
    if kind == ids.SHAPING_POINT_NAMESPACE:
        return shaping.grounds(record)
    if kind == ids.EXPERIENCE_NAMESPACE:
        return kinds.ANSWERS.ids(record)
    if kind == ids.CHOICE_NAMESPACE:
        return kinds.RESTS.ids(record)
    named = ids.named(record.get("id"))
    if named is None or named.product is None:
        return []
    if kind == ids.QUALITY_NAMESPACE:
        return [ids.experience_id(named.product)]
    if kind == ids.PRINCIPLE_USE_NAMESPACE:
        return [*kinds.USES.ids(record), ids.experience_id(named.product)]
    return []


#: How each kind of record that rests on another takes its fingerprints again, by its kind.
RETAKE: dict[str, Callable[[Holdings, Mapping[str, Any]], dict[str, Any]]] = {
    ids.EXPERIENCE_NAMESPACE: on_answers,
    ids.QUALITY_NAMESPACE: on_experience,
    ids.PRINCIPLE_USE_NAMESPACE: on_argument,
    ids.CHOICE_NAMESPACE: on_choice,
    ids.SHAPING_POINT_NAMESPACE: on_shaping,
}


def _product_of(record: Mapping[str, Any]) -> str:
    named = ids.named(record.get("id"))
    if named is None or named.product is None:
        raise Refused(f"`{record.get('id')}` is no id of a product's record")
    return named.product
