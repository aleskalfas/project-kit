"""The signs in the files that say what agents may run or reach: the permission model's
own, and those each installed adapter's harness reads (ADR-126 point 5)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, cast

from project_kit.delegation.compared import ADAPTER, Compared, Look, State, Unread, leads_out
from project_kit.delegation.narrowing import (
    NO_FILE,
    Described,
    harness_changes,
    model_changes,
)
from project_kit.delegation.other_names import altered_at, beneath, may_lead_to, unread_at
from project_kit.friction_discovery import pattern_matcher

#: The permission model's grants, profiles, privileges, run rules and settings: the
#: project's, the methodology's and each component's.
MODEL_FILES = (
    ".pkit/permissions/project/**",
    ".pkit/permissions/profiles/**",
    ".pkit/schemas/privilege-catalog.yaml",
    ".pkit/schemas/confinement-toolkit.yaml",
    ".pkit/capabilities/*/permissions/**",
)
_DATA = (".yaml", ".yml", ".json")

#: The description an adapter ships of the files its harness takes permissions from.
DESCRIPTION_FILE = "harness-permissions.json"
DESCRIPTION_SCHEMA = ".pkit/schemas/harness-permissions.schema.json"
_DESCRIPTION_VERSION = 1
_ROLES = ("allow", "ask", "deny", "counts")


def permissions_changed(change: Compared, look: Look) -> None:
    for path in altered_at(change, look, *MODEL_FILES):
        if not path.lower().endswith(_DATA):
            continue
        with look.part():
            before, after = (
                state.mapping(path) if path in state.files else None for state in change.states
            )
            look.found += [f"{path}: {each}" for each in model_changes(before, after)]


# --- what an adapter describes ---------------------------------------------------------


def _descriptions(state: State) -> Mapping[str, tuple[Described, ...] | None]:
    """What each installed adapter describes, by the adapter's name, `None` where it ships
    no description."""
    found: dict[str, tuple[Described, ...] | None] = {}
    for component in state.components:
        if component.get("kind") == ADAPTER:
            name = str(component.get("name"))
            path = f".pkit/adapters/{name}/{DESCRIPTION_FILE}"
            data = state.data(path)
            try:
                found[name] = None if data is None else tuple(_described(data))
            except ValueError as exc:
                raise Unread(f"{path} {exc}, at {state.name}") from exc
    return found


def _described(data: Any) -> Iterator[Described]:
    """Each file a description names. Raises `ValueError` where it is not in the form its
    schema gives, since a part passed over would blind the sign."""
    held = _known_keys(data, ("$schema", "schema_version", "files"))
    if held.get("schema_version") != _DESCRIPTION_VERSION:
        raise ValueError(f"is no description of version {_DESCRIPTION_VERSION}")
    for entry in _list(held.get("files")):
        fields = _known_keys(entry, ("file", *_ROLES, "unlisted_allowed"))
        file, unlisted = fields.get("file"), fields.get("unlisted_allowed", False)
        if not isinstance(file, str) or not file or not isinstance(unlisted, bool):
            raise ValueError("describes a file in a form its schema does not give")
        allow, ask, deny, counts = (
            tuple(sorted(set(_names(fields.get(role, []))))) for role in _ROLES
        )
        yield Described(file, allow, ask, deny, counts, unlisted)


def _known_keys(data: Any, known: tuple[str, ...]) -> Mapping[str, Any]:
    held = cast(Mapping[str, Any], data) if isinstance(data, Mapping) else None
    if held is None or set(held) - set(known):
        raise ValueError("holds what its schema does not give")
    return held


def _list(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("gives no list where its schema asks for one")
    return cast(list[Any], value)


def _names(value: Any) -> Iterator[str]:
    for name in _list(value):
        if not isinstance(name, str) or not name:
            raise ValueError(f"names {name!r}, which is no part of a file")
        yield name


def descriptions_lost(change: Compared, look: Look) -> None:
    """Each entry of a description the change takes away or alters, whole: a part added to
    one role may take it out of another. An entry added is none, as each is read alone."""
    unread_at(change, look, f".pkit/adapters/*/{DESCRIPTION_FILE}")
    with look.part():
        before, after = (_entries_described(state) for state in change.states)
        look.found += [
            f"{file} in the description of the adapter {adapter}"
            for adapter, file in sorted({(name, each.file) for name, each in before - after})
        ]


def _entries_described(state: State) -> set[tuple[str, Described]]:
    described = state.once(_descriptions)
    return {(adapter, each) for adapter, files in described.items() for each in files or ()}


# --- what the harness reads ------------------------------------------------------------


def harness_allows_more(change: Compared, look: Look) -> None:
    with look.part():
        described = {each for state in change.states for each in _all_described(state)}
        for each in sorted(described, key=lambda one: one.file):
            with look.part():
                before, after = (_read_by_harness(state, each.file) for state in change.states)
                for path in sorted(before.keys() | after.keys()):
                    with look.part():
                        look.found += _file_changes(change, each, path, before, after)
                unread_at(change, look, each.file, followed=before.keys() | after.keys())


def _all_described(state: State) -> Iterator[Described]:
    for adapter, files in state.once(_descriptions).items():
        if files is None:
            raise Unread(
                f"the adapter {adapter} ships no description of the files its harness takes "
                f"permissions from ({DESCRIPTION_FILE}), at {state.name}"
            )
        yield from files


def _file_changes(
    change: Compared,
    described: Described,
    path: str,
    before: Mapping[str, str],
    after: Mapping[str, str],
) -> list[str]:
    was, now = before.get(path), after.get(path)
    entries = [
        None if held is None else state.tree.entry(held)
        for state, held in zip(change.states, (was, now), strict=True)
    ]
    if entries[0] == entries[1]:
        return []
    held: list[Any] = [
        NO_FILE if real is None else state.data(real)
        for state, real in zip(change.states, (was, now), strict=True)
    ]
    return [f"{path} {each}" for each in harness_changes(described, held[0], held[1])]


def _read_by_harness(state: State, pattern: str) -> dict[str, str]:
    """Each file a harness finds at the pattern, with the file it is: another where a link
    leads there, since a harness follows one."""
    matches = pattern_matcher(pattern)
    found = {path: path for path in state.files if matches(path) and path not in state.links}
    for link, behind in state.once(_behind_links).items():
        if behind.through_another and may_lead_to(link, pattern):
            raise Unread(f"{link} leads through another link, at {state.name}")
        found |= {
            path: real
            for path, real in behind.files.items()
            if matches(path) and real not in state.links
        }
    return found


@dataclass(frozen=True)
class _Behind:
    """What a link leads to: each file's name through it, with the file, and whether
    another link stands on the way."""

    files: Mapping[str, str]
    through_another: bool


def _behind_links(state: State) -> Mapping[str, _Behind]:
    """What each link that stays in the repository leads to."""
    found: dict[str, _Behind] = {}
    for link, led in state.links.items():
        if leads_out(led):
            continue
        files = {link + path.removeprefix(led): path for path in beneath(state.files, led)}
        on_the_way = any(led.startswith(f"{other}/") for other in state.links)
        at_the_end = any(real in state.links for real in files.values())
        found[link] = _Behind(files, on_the_way or at_the_end)
    return found
