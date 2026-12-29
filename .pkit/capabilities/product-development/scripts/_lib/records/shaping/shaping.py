"""A product's shaping, worked out each time it is read, never stored (product-development DEC-006
points 2 to 7): each shaping point's and each variation's states, kept in the order they were set,
each with who set it and the moment, the latest being its state; the moment a state was set, so a
state as it stood at an earlier moment is worked out too; the skeleton, the shaping points of no
variation and of a variation folded in; a variation's whole skeleton, each skeleton point not set
aside, save where a replacing point of the variation not set aside takes its place, and each of the
variation's own shaping points not set aside; what a shaping point's fingerprint covers, its
question, its latest state and that state's answer; what a sketch rests on of the shaping point or
the variation it serves (DEC-007 point 6); and the records a shaping point rests on, the intended
experience and the qualities a settled one answers, and, for a replacing point not set aside, the
skeleton point it replaces."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text

#: The keys a shaping point and a variation keep their parts under.
STATES = "states"
STATE = "state"
AT = "at"
ANSWER = "answer"
WHY = "why"
NOTE = "note"
QUALITIES = "qualities"
QUESTION = "question"
OPTIONS = "options"
VARIATIONS = "variations"
REPLACES = "replaces"
EXPLORATIONS = "explorations"
REPORTS = "reports"
CAME_FROM = "came-from"
IDEA = "idea"
PRODUCT = "product"
VARIATION = "variation"

#: A shaping point's states (DEC-006 point 2).
OPEN = "open"
SETTLED = "settled"
SET_ASIDE = "set-aside"

#: A variation's states (DEC-006 point 4): tried, set aside, and the two that end it.
TRIED = "tried"
FOLDED_IN = "folded-in"
SPLIT_OFF = "split-off"
ENDED = (FOLDED_IN, SPLIT_OFF)

#: What the fingerprint of the shaping point or the variation a sketch serves is taken of, by its
#: kind (DEC-007 point 6). A shaping point's other fingerprint covers its answer too.
SERVED_OF = {
    ids.SHAPING_POINT_NAMESPACE: "served-shaping-point",
    ids.VARIATION_NAMESPACE: "served-variation",
}

#: How a shaping point stands in a variation's whole skeleton (DEC-006 point 4).
SHARED = "shared"
REPLACED = "replaced"
OWN = "own"


@dataclass(frozen=True)
class State:
    """One state of a shaping point or a variation: where it lies in its record's list, its name,
    the entry that keeps it, and the moment it was set, None where none can be read."""

    index: int
    name: str
    entry: Mapping[str, Any]
    at: datetime | None


@dataclass(frozen=True)
class Placed:
    """A shaping point as a variation's whole skeleton places it: its id, its record, its state at
    the moment the skeleton is read for, and whether it is shared, replaced or the variation's own;
    `other` names the point that replaced it, where it is replaced, and the skeleton point it
    replaces, where it is a replacing point of the variation's own."""

    point: str
    record: Record
    state: State
    mark: str
    other: str | None = None


def called(name: str | None) -> str:
    """A state's name, `name`, in words, such as `set aside`; `with no state` for None."""
    return name.replace("-", " ") if name is not None else "with no state"


def moment(text: object) -> datetime | None:
    """The moment `text` writes, an ISO 8601 date and time with its offset, or None where it is
    none."""
    if not isinstance(text, str):
        return None
    try:
        found = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return found if found.tzinfo is not None else None


def written(at: datetime) -> str:
    """The moment `at` as a state keeps it, to the second, with its offset."""
    return at.isoformat(timespec="seconds")


def states(data: Mapping[str, Any]) -> list[State]:
    """Each state the record `data` keeps, in the order they were set."""
    found: list[State] = []
    for index, entry in enumerate(as_list(data.get(STATES))):
        kept = as_mapping(entry)
        name = as_text(kept.get(STATE))
        if name is not None:
            found.append(State(index, name, kept, moment(kept.get(AT))))
    return found


def latest(data: Mapping[str, Any], upto: datetime | None = None) -> State | None:
    """The state of the record `data`: its latest, or, where `upto` is given, the latest set at or
    before that moment, None where none was."""
    kept = states(data)
    if upto is not None:
        kept = [each for each in kept if each.at is not None and each.at <= upto]
    return kept[-1] if kept else None


def first(data: Mapping[str, Any]) -> State | None:
    """The first state the record `data` keeps, the one it was written with."""
    kept = states(data)
    return kept[0] if kept else None


def variations_of(data: Mapping[str, Any]) -> list[str]:
    """The ids of the variations the shaping point `data` belongs to, none for a skeleton point."""
    return _named(data.get(VARIATIONS), ids.VARIATION_NAMESPACE)


def replaced(data: Mapping[str, Any]) -> str | None:
    """The id of the skeleton point the shaping point `data` replaces, or None."""
    return ids.referred(data.get(REPLACES), ids.SHAPING_POINT_NAMESPACE)


def explorations_of(data: Mapping[str, Any]) -> list[str]:
    """The ids of the explorations that inform the shaping point `data`."""
    return _named(data.get(EXPLORATIONS), ids.EXPLORATION_NAMESPACE)


def reports_of(data: Mapping[str, Any]) -> list[str]:
    """The ids of the reports that inform the shaping point `data`."""
    return _named(data.get(REPORTS), ids.NOTE_NAMESPACE)


def qualities_of(entry: Mapping[str, Any]) -> list[str]:
    """The ids of the qualities the settled state `entry` answers."""
    return _named(entry.get(QUALITIES), ids.QUALITY_NAMESPACE)


def options_of(data: Mapping[str, Any]) -> list[str]:
    """The options the shaping point `data` weighs, in the order they were added."""
    return [each for each in as_list(data.get(OPTIONS)) if isinstance(each, str)]


def _named(value: object, namespace: str) -> list[str]:
    return [found for token in as_list(value) if (found := ids.referred(token, namespace))]


def covered(data: Mapping[str, Any]) -> dict[str, Any]:
    """What a fingerprint of the shaping point `data` covers: its question, its latest state and
    that state's answer, never the states before, its options, who and when, nor what informs it
    (DEC-006 point 7)."""
    state = latest(data)
    return {
        QUESTION: data.get(QUESTION),
        STATE: state.name if state is not None else None,
        ANSWER: state.entry.get(ANSWER) if state is not None else None,
    }


def covered_as_served(data: Mapping[str, Any]) -> dict[str, Any]:
    """What the fingerprint of the shaping point or the variation `data` covers for a sketch that
    serves it: its question or its idea, and whether it is set aside (DEC-007 point 6). A variation
    set aside and then split off still reads as set aside, since a split makes nothing need a look
    (DEC-006 point 6)."""
    lasting = [each.name for each in states(data) if each.name not in ENDED]
    return {
        QUESTION: data.get(QUESTION),
        IDEA: data.get(IDEA),
        SET_ASIDE: lasting[-1:] == [SET_ASIDE],
    }


def grounds(data: Mapping[str, Any]) -> list[str]:
    """The ids of the records the shaping point `data` rests on as it now stands: for a settled
    one, its product's intended experience and the qualities it answers; for a replacing point not
    set aside, the skeleton point it replaces (DEC-006 point 7)."""
    state = latest(data)
    named = ids.named(data.get("id"))
    found: list[str] = []
    if state is not None and state.name == SETTLED and named is not None and named.product:
        found += [ids.experience_id(named.product), *qualities_of(state.entry)]
    target = replaced(data)
    if target is not None and (state is None or state.name != SET_ASIDE):
        found.append(target)
    return found


def points_of(held: Holdings, product: str) -> dict[str, Record]:
    """The shaping points of `product`, by their ids, in id order."""
    return held.of_product(product, ids.SHAPING_POINT_NAMESPACE)


def variations(held: Holdings, product: str) -> dict[str, Record]:
    """The variations of `product`, by their ids, in id order."""
    return held.of_product(product, ids.VARIATION_NAMESPACE)


def variation_state(held: Holdings, variation_id: str, upto: datetime | None = None) -> str | None:
    """The state of the variation `variation_id` at `upto`, or now, None where the location holds
    no such variation or it had no state yet."""
    record = held.of_kind(ids.VARIATION_NAMESPACE).get(variation_id)
    state = latest(record.data, upto) if record is not None else None
    return state.name if state is not None else None


def is_skeleton(held: Holdings, data: Mapping[str, Any], upto: datetime | None = None) -> bool:
    """Whether the shaping point `data` is the skeleton's at `upto`, or now: it belongs to no
    variation, or to one folded in (DEC-006 point 3)."""
    belongs = variations_of(data)
    return not belongs or any(variation_state(held, each, upto) == FOLDED_IN for each in belongs)


def skeleton(held: Holdings, product: str, upto: datetime | None = None) -> dict[str, Record]:
    """The skeleton of `product` at `upto`, or now: each shaping point of it written by then, those
    set aside included, by its id."""
    return {
        point_id: record
        for point_id, record in points_of(held, product).items()
        if latest(record.data, upto) is not None and is_skeleton(held, record.data, upto)
    }


def standing(held: Holdings, product: str, upto: datetime | None = None) -> dict[str, Record]:
    """The skeleton points of `product` not set aside at `upto`, or now."""
    return {
        point_id: record
        for point_id, record in skeleton(held, product, upto).items()
        if _standing(record.data, upto)
    }


def own_points(held: Holdings, variation_id: str) -> dict[str, Record]:
    """The shaping points that belong to the variation `variation_id`, by their ids, set aside
    included."""
    named = ids.named(variation_id)
    if named is None or named.product is None:
        return {}
    return {
        point_id: record
        for point_id, record in points_of(held, named.product).items()
        if variation_id in variations_of(record.data)
    }


def whole_skeleton(held: Holdings, variation_id: str, upto: datetime | None = None) -> list[Placed]:
    """The whole skeleton of the variation `variation_id` at `upto`, or now: each skeleton point
    not set aside, marked shared or, where a replacing point of the variation not set aside takes
    its place, replaced; then each of the variation's own shaping points not set aside, marked its
    own (DEC-006 points 3 and 4)."""
    named = ids.named(variation_id)
    if named is None or named.product is None:
        return []
    shared = standing(held, named.product, upto)
    own = {
        point_id: record
        for point_id, record in own_points(held, variation_id).items()
        if point_id not in shared and _standing(record.data, upto)
    }
    replacing = {
        target: point_id
        for point_id, record in own.items()
        if (target := replaced(record.data)) is not None and target in shared
    }
    placed: list[Placed] = []
    for point_id, record in shared.items():
        mark = REPLACED if point_id in replacing else SHARED
        placed += _placed(point_id, record, upto, mark, replacing.get(point_id))
    for point_id, record in own.items():
        placed += _placed(point_id, record, upto, OWN, replaced(record.data))
    return placed


def _placed(
    point_id: str, record: Record, upto: datetime | None, mark: str, other: str | None
) -> list[Placed]:
    state = latest(record.data, upto)
    return [Placed(point_id, record, state, mark, other)] if state is not None else []


def taking_part(placed: list[Placed]) -> list[Placed]:
    """The shaping points of a whole skeleton that hold for the variation: all but those
    replaced."""
    return [each for each in placed if each.mark != REPLACED]


def set_aside_at(data: Mapping[str, Any]) -> datetime | None:
    """The moment the variation `data` was set aside, where its latest state is set aside, else
    None."""
    state = latest(data)
    return state.at if state is not None and state.name == SET_ASIDE else None


def ended_at(data: Mapping[str, Any]) -> State | None:
    """The state that ended the variation `data`, its fold-in or its split, or None."""
    return next((each for each in states(data) if each.name in ENDED), None)


def _standing(data: Mapping[str, Any], upto: datetime | None) -> bool:
    state = latest(data, upto)
    return state is not None and state.name != SET_ASIDE
