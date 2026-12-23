"""What the check finds broken in a product's shaping, as errors, whether a command or a hand edit
wrote it (product-development DEC-006 Implications; DEC-002 point 11): a shaping point naming a
variation, a shaping point it replaces, a quality it answers, an element it concerns, or no longer
does, or an exploration or a report the product does not hold, the core's data validation only
warning where the location holds none of the kind; a shaping point of no variation naming one it
replaces; a replacing point naming itself or a point that is not the skeleton's; two replacing
points of one variation, not set aside, replacing the same point; and a shaping point whose first
state is later than its variation's fold-in or split. Each finding's label is listed in the README's
"The check"."""

from __future__ import annotations

from collections.abc import Iterator

from _lib import elements, ids, kinds, model, shaping
from _lib.findings import ERROR, Finding
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping


def findings(held: Holdings) -> list[Finding]:
    """Every finding of the location's shaping points."""
    found: list[Finding] = []
    for point_id, record in held.of_kind(ids.SHAPING_POINT_NAMESPACE).items():
        found += _named(held, point_id, record)
        found += _replacing(held, point_id, record)
        found += _after_end(held, point_id, record)
    found += _twice(held)
    return found


def _references(record: Record) -> Iterator[tuple[str, str, str]]:
    """Each reference the shaping point `record` keeps: where it lies, as a JSON Pointer, the
    namespace it names, and the id it names, where it names one."""
    data = record.data
    for key, kind in (
        (shaping.VARIATIONS, ids.VARIATION_NAMESPACE),
        (shaping.EXPLORATIONS, ids.EXPLORATION_NAMESPACE),
        (shaping.REPORTS, ids.NOTE_NAMESPACE),
    ):
        for index, token in enumerate(as_list(data.get(key))):
            named = ids.referred(token, kind)
            if named is not None:
                yield f"/{key}/{index}", kind, named
    for each in kinds.CONCERNS.references(data):
        if each.id is not None:
            yield each.pointer, each.kind, each.id
    for index, entry in enumerate(as_list(data.get(elements.DROPPED))):
        named = ids.referred(as_mapping(entry).get(elements.ELEMENT), ids.ELEMENT_NAMESPACE)
        if named is not None:
            pointer = f"/{elements.DROPPED}/{index}/{elements.ELEMENT}"
            yield pointer, ids.ELEMENT_NAMESPACE, named
    target = shaping.replaced(data)
    if target is not None:
        yield f"/{shaping.REPLACES}", ids.SHAPING_POINT_NAMESPACE, target
    for state in shaping.states(data):
        for index, token in enumerate(as_list(state.entry.get(shaping.QUALITIES))):
            named = ids.referred(token, ids.QUALITY_NAMESPACE)
            if named is not None:
                pointer = f"/{shaping.STATES}/{state.index}/{shaping.QUALITIES}/{index}"
                yield pointer, ids.QUALITY_NAMESPACE, named


def _named(held: Holdings, point_id: str, record: Record) -> list[Finding]:
    """Each record the shaping point names that its product does not hold: of a kind the location
    holds none of, of another product, or a research note that is no report of its product's
    explorations. One the location does not hold, of a kind it holds, is the data validation's."""
    owner = ids.named(point_id)
    product = owner.product if owner is not None else None
    found: list[Finding] = []
    for pointer, kind, named_id in _references(record):
        place = f"{record.rel}#{pointer}"
        token = ids.reference(kind, named_id)
        if kind == ids.NOTE_NAMESPACE:
            if not held.notes:
                found.append(_none_held(point_id, token, kind, place))
            elif named_id in held.notes and not _report_of(held, held.notes[named_id], product):
                message = (
                    f"the shaping point `{point_id}` is informed by `{token}`, which is no report "
                    f"of an exploration of the product `{product}`"
                )
                found.append(Finding(ERROR, place, message, "product"))
            continue
        if not held.of_kind(kind):
            found.append(_none_held(point_id, token, kind, place))
            continue
        other = ids.named(named_id)
        if other is not None and other.product != product:
            message = (
                f"the shaping point `{point_id}` names `{token}`, a record of the product "
                f"`{other.product}`: a product's records name only its own records"
            )
            found.append(Finding(ERROR, place, message, "product"))
    return found


def _report_of(held: Holdings, note: Record, product: str | None) -> bool:
    served = model.served_by(note)
    if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
        return False
    named = ids.named(served[1])
    return (
        named is not None
        and named.product == product
        and served[1] in held.of_kind(ids.EXPLORATION_NAMESPACE)
    )


def _none_held(point_id: str, token: str, kind: str, place: str) -> Finding:
    message = (
        f"the shaping point `{point_id}` names `{token}`, and the location holds no "
        f"{ids.spoken(kind)}"
    )
    return Finding(ERROR, place, message, "refers")


def _replacing(held: Holdings, point_id: str, record: Record) -> list[Finding]:
    """A replacing point of no variation, one naming itself, and one naming a point that is not
    the skeleton's (DEC-006 point 4)."""
    target = shaping.replaced(record.data)
    if target is None:
        return []
    place = f"{record.rel}#/{shaping.REPLACES}"
    if not shaping.variations_of(record.data):
        message = (
            f"the shaping point `{point_id}` belongs to no variation, so it is the skeleton's, "
            f"and names `{target}` as the point it replaces: only a variation's point replaces one"
        )
        return [Finding(ERROR, place, message, "replaces")]
    if target == point_id:
        message = f"the shaping point `{point_id}` names itself as the point it replaces"
        return [Finding(ERROR, place, message, "replaces")]
    replaced = held.of_kind(ids.SHAPING_POINT_NAMESPACE).get(target)
    if replaced is not None and not shaping.is_skeleton(held, replaced.data):
        message = (
            f"the shaping point `{point_id}` replaces `{target}`, which is not the skeleton's: a "
            f"replacing point names a skeleton point only"
        )
        return [Finding(ERROR, place, message, "replaces")]
    return []


def _twice(held: Holdings) -> list[Finding]:
    """Two replacing points of one variation, not set aside, replacing the same point."""
    seen: dict[tuple[str, str], str] = {}
    found: list[Finding] = []
    for point_id, record in held.of_kind(ids.SHAPING_POINT_NAMESPACE).items():
        target = shaping.replaced(record.data)
        state = shaping.latest(record.data)
        if target is None or state is None or state.name == shaping.SET_ASIDE:
            continue
        for variation_id in shaping.variations_of(record.data):
            first = seen.setdefault((variation_id, target), point_id)
            if first == point_id:
                continue
            message = (
                f"the shaping points `{first}` and `{point_id}` of the variation `{variation_id}` "
                f"both replace `{target}`: set one of them aside"
            )
            found.append(Finding(ERROR, f"{record.rel}#/{shaping.REPLACES}", message, "replaces"))
    return found


def _after_end(held: Holdings, point_id: str, record: Record) -> list[Finding]:
    """A shaping point whose first state is later than the fold-in or the split of a variation it
    belongs to (DEC-006 point 4)."""
    first = shaping.first(record.data)
    if first is None or first.at is None:
        return []
    found: list[Finding] = []
    for index, token in enumerate(as_list(record.data.get(shaping.VARIATIONS))):
        variation_id = ids.referred(token, ids.VARIATION_NAMESPACE)
        variation = held.of_kind(ids.VARIATION_NAMESPACE).get(variation_id or "")
        ended = shaping.ended_at(variation.data) if variation is not None else None
        if ended is None or ended.at is None or first.at <= ended.at:
            continue
        message = (
            f"the shaping point `{point_id}` was written to the variation `{variation_id}` after "
            f"it was {shaping.called(ended.name)}: a new question is then the skeleton's, or "
            f"the new product's"
        )
        place = f"{record.rel}#/{shaping.VARIATIONS}/{index}"
        found.append(Finding(ERROR, place, message, "ended"))
    return found
