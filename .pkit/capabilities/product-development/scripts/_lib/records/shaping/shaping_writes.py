"""What the commands that write a product's shaping share (product-development DEC-006 points 2 to
6): the shaping point or the variation a command acts on, which the location must hold; a state, set
by the person, with who set it and the moment, added after the states before and never replacing
one, the shaping point then resting on what its latest state rests on; the refusals every write to
a variation shares, since a variation folded in or split off takes nothing more; the records that
inform a shaping point, each an exploration or a report of its own product; the options a person
gives, each in words; and the write itself, its record and its product's shaping copy together, held
and written on the person's word."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from _lib.common import ids, layout, model
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list
from _lib.common.writes import Files, Refused
from _lib.records import acting, fingerprint, recording, resting
from _lib.records.acting import Context
from _lib.records.shaping import shaping


def point(held: Holdings, point_id: str) -> Record:
    """The shaping point `point_id`. Raises Refused where the location holds none."""
    return recording.found(held, point_id, [ids.SHAPING_POINT_NAMESPACE]).record


def variation(held: Holdings, variation_id: str) -> Record:
    """The variation `variation_id`. Raises Refused where the location holds none."""
    return recording.found(held, variation_id, [ids.VARIATION_NAMESPACE]).record


def product_of(record_id: str) -> str:
    """The product the record `record_id` belongs to. Raises Refused where its id names none."""
    named = ids.named(record_id)
    if named is None or named.product is None:
        raise Refused(f"`{record_id}` is no id of a product's record")
    return named.product


def stamped(ctx: Context, entry: Mapping[str, Any]) -> dict[str, Any]:
    """The state `entry` as the person sets it: with who set it and the moment."""
    return {**entry, fingerprint.BY: ctx.who, shaping.AT: shaping.written(ctx.moment)}


def with_entry(
    ctx: Context, data: Mapping[str, Any], key: str, entry: Mapping[str, Any]
) -> dict[str, Any]:
    """The record `data` with `entry`, who made it and the moment, after those it keeps under
    `key`."""
    return {**data, key: [*as_list(data.get(key)), stamped(ctx, entry)]}


def with_state(held: Holdings, data: Mapping[str, Any], entry: Mapping[str, Any]) -> dict[str, Any]:
    """The shaping point or variation `data` with the state `entry` added after its states, a
    shaping point then resting on what its new latest state rests on, as it now stands."""
    added = {**data, shaping.STATES: [*as_list(data.get(shaping.STATES)), dict(entry)]}
    if data.get("pkit_schema") == layout.SHAPING_POINT:
        return resting.on_shaping(held, added)
    return added


def latest_name(data: Mapping[str, Any]) -> str | None:
    """The name of the latest state of the shaping point or variation `data`, or None."""
    state = shaping.latest(data)
    return state.name if state is not None else None


def not_ended(held: Holdings, variation_ids: Iterable[str]) -> None:
    """Refuse a write to a variation folded in or split off (DEC-006 point 4)."""
    for variation_id in variation_ids:
        state = shaping.variation_state(held, variation_id)
        if state in shaping.ENDED:
            raise Refused(
                f"the variation `{variation_id}` is {shaping.called(state)}, so it takes no new "
                f"shaping point and no replacement: a new question is the skeleton's, or the new "
                f"product's"
            )


def replaceable(held: Holdings, product: str, target: str, variation_ids: Sequence[str]) -> None:
    """Refuse to have a shaping point of `variation_ids` replace `target`, unless it is a skeleton
    point of `product` not set aside, which no replacing point of those variations, not set aside,
    replaces already (DEC-006 point 4)."""
    if not variation_ids:
        raise Refused(
            "a shaping point of no variation is the skeleton's, and replaces nothing: give the "
            "variations it belongs to, `--variation <id>`"
        )
    named = ids.named(target)
    if named is not None and named.product != product:
        raise Refused(
            f"`{target}` is a shaping point of the product `{named.product}`, and a product's "
            f"records name only its own records"
        )
    record = point(held, target)
    if not shaping.is_skeleton(held, record.data):
        raise Refused(
            f"`{target}` is a shaping point of a variation, not of the skeleton: a replacing point "
            f"names a skeleton point only"
        )
    if latest_name(record.data) == shaping.SET_ASIDE:
        raise Refused(f"`{target}` is set aside, so no variation holds it to replace")
    for point_id, other in shaping.points_of(held, product).items():
        if shaping.replaced(other.data) != target or latest_name(other.data) == shaping.SET_ASIDE:
            continue
        shared = sorted(set(shaping.variations_of(other.data)) & set(variation_ids))
        if shared:
            raise Refused(
                f"the shaping point `{point_id}` of the variation `{shared[0]}` replaces "
                f"`{target}` already: set it aside first"
            )


def informing(held: Holdings, product: str, given: Iterable[str]) -> dict[str, list[str]]:
    """The explorations and the reports `given` names, each of `product`, by the key a shaping
    point keeps them under, as references. Raises Refused for any other id."""
    explorations: set[str] = set()
    reports: set[str] = set()
    for record_id in given:
        named = ids.named(record_id)
        if named is not None and named.kind == ids.EXPLORATION_NAMESPACE:
            _own(product, record_id, named.product)
            recording.found(held, record_id, [ids.EXPLORATION_NAMESPACE])
            explorations.add(record_id)
            continue
        report = ids.read_report(record_id)
        if report is None:
            raise Refused(
                f"`{record_id}` is no exploration and no report: a shaping point is informed by "
                f"the explorations and the reports of its product"
            )
        owner = ids.named(report.exploration)
        _own(product, record_id, owner.product if owner is not None else None)
        if record_id not in held.notes:
            raise Refused(f"`{held.location}/` holds no report `{record_id}`")
        reports.add(record_id)
    kept: dict[str, list[str]] = {}
    if explorations:
        kept[shaping.EXPLORATIONS] = [
            ids.reference(ids.EXPLORATION_NAMESPACE, each) for each in sorted(explorations)
        ]
    if reports:
        kept[shaping.REPORTS] = [
            ids.reference(ids.NOTE_NAMESPACE, each) for each in sorted(reports)
        ]
    return kept


def _own(product: str, record_id: str, owner: str | None) -> None:
    if owner != product:
        raise Refused(
            f"`{record_id}` is a record of the product `{owner}`, and a product's records name "
            f"only its own records"
        )


def options(given: Iterable[str] | None) -> list[str]:
    """The options `given`, each in words, cleaned of the space around them. Raises Refused for one
    with no words, or one given twice."""
    found: list[str] = []
    for each in given or ():
        words = each.strip()
        if not words:
            raise Refused("`--option` is given with no words: write some, or leave the flag out")
        if words in found:
            raise Refused(f'the option "{words}" is given twice')
        found.append(words)
    return found


def write(
    ctx: Context,
    files: Files,
    held: Holdings,
    records: Sequence[Record],
    done: str,
    *,
    question: str,
    decided: bool,
) -> None:
    """Write `records`, each a shaping point or a variation as it would stand, with the shaping
    copy of each product they belong to, on the person's word."""
    held_after = held
    for record in records:
        files.put(record.rel, record.data)
        kind = model.KINDS[str(record.data.get("pkit_schema"))]
        held_after = held_after.with_record(kind, record)
    recording.put_shaping_copies(files, held_after, *records)
    acting.act(ctx, files, done, question=question, decided=decided)


def quoted(text: object) -> str:
    """`text` as a question quotes it, on one line."""
    return f'"{" ".join(str(text).split())}"'
