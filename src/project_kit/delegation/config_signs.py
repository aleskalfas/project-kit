"""The signs in the backbone's configuration: a raise of the setting, another default
branch, and each key whose every change a person sees (ADR-126 point 5)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any, cast

from project_kit import default_branch as db
from project_kit.delegation.compared import CONFIG, Compared, Look, State, Unread, listed
from project_kit.delegation.other_names import unread_at
from project_kit.delegation.parts import ANY, located, written_as
from project_kit.delegation.raises import raised
from project_kit.delegation.reading import SettingAt, said, setting_at

#: The configuration's schema, which marks each key whose every change a person sees.
SCHEMA = ".pkit/schemas/backbone/config.schema.json"

#: The mark: the schema of such a key holds it, with `true`.
MARK = "x-pkit-person-sees"

_LOCAL = "#/"


def setting_raised(change: Compared, look: Look) -> None:
    unread_at(change, look, CONFIG)
    with look.part():
        before, after = change.tip.once(setting_of), change.landing.once(setting_of)
        look.found += [each.says for each in raised(before, after)]


def setting_of(state: State) -> SettingAt:
    """The setting a state holds. One at fault is unread, never read as absent."""
    found = setting_at(state.root, state.tree)
    if found.faults:
        why = " ".join(said(fault) for fault in found.faults)
        raise Unread(f"the setting is at fault at {state.name}: {why}")
    return found


def default_branch_changed(change: Compared, look: Look) -> None:
    unread_at(change, look, CONFIG)
    with look.part():
        names = [_default_branch(state) for state in change.states]
        if written_as(names[0]) != written_as(names[1]):
            look.found.append(f"from {names[0]} to {names[1]}")


def _default_branch(state: State) -> Any:
    named = located(state.mapping(CONFIG), db.DOTTED_KEY)
    return named.get(db.DOTTED_KEY, db.DEFAULT_NAME)


# --- the marked keys -------------------------------------------------------------------


def marked_keys(change: Compared, look: Look) -> None:
    """Each marked key whose value differs, a key either state marks counting."""
    unread_at(change, look, CONFIG)
    with look.part():
        marks = change.tip.once(_marks) | change.landing.once(_marks)
        if not marks:
            raise Unread(f"{SCHEMA} marks no key whose change a person sees")
        before, after = (state.mapping(CONFIG) for state in change.states)
        for key in sorted(marks):
            was, now = located(before, key), located(after, key)
            look.found += [
                f"`{at}` in the configuration"
                for at in sorted(was.keys() | now.keys())
                if _text_at(was, at) != _text_at(now, at)
            ]


def _text_at(found: Mapping[str, Any], at: str) -> str | None:
    return written_as(found[at]) if at in found else None


def marks_lost(change: Compared, look: Look) -> None:
    unread_at(change, look, SCHEMA)
    with look.part():
        lost = change.tip.once(_marks) - change.landing.once(_marks)
        if lost:
            keys = listed([f"`{key}`" for key in sorted(lost)])
            look.found.append(f"the mark on {keys} in the configuration's schema")


def _marks(state: State) -> frozenset[str]:
    """Each key the state's schema marks, by its dotted name. A mark no key can be found
    for is unread, so none is passed over."""
    schema = state.mapping(SCHEMA)
    reached = dict(_marked_under(schema, schema, "", ()))
    if len(reached) < len({id(node) for node in _marked_nodes(schema)}):
        raise Unread(f"{SCHEMA} marks a part that is no key, at {state.name}")
    return frozenset(reached.values())


def _marked_under(
    root: Mapping[str, Any], node: Any, at: str, seen: tuple[int, ...]
) -> Iterator[tuple[int, str]]:
    """Each marked schema that a key leads to from `node`, by its identity, with the key."""
    if not isinstance(node, Mapping) or id(cast(object, node)) in seen:
        return
    schema = cast(Mapping[str, Any], node)
    seen = (*seen, id(schema))
    if schema.get(MARK) is True and at:
        yield id(schema), at
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith(_LOCAL):
        led: Any = root
        for step in ref.removeprefix(_LOCAL).split("/"):
            led = cast(Mapping[str, Any], led).get(step) if isinstance(led, Mapping) else None
        yield from _marked_under(root, led, at, seen)
    properties = schema.get("properties")
    if isinstance(properties, Mapping):
        for key, inner in cast(Mapping[str, Any], properties).items():
            yield from _marked_under(root, inner, f"{at}.{key}" if at else key, seen)
    yield from _marked_under(root, schema.get("additionalProperties"), f"{at}.{ANY}", seen)


def _marked_nodes(node: Any) -> Iterator[object]:
    """Each part of the schema that holds the mark, wherever it stands."""
    if isinstance(node, Mapping):
        held = cast(Mapping[str, Any], node)
        if MARK in held:
            yield held
        for inner in held.values():
            yield from _marked_nodes(inner)
    elif isinstance(node, list):
        for inner in cast(list[Any], node):
            yield from _marked_nodes(inner)
