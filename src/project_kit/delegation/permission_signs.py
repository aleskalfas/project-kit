"""The signs in the files that say what agents may run or reach: the permission model's
own, and those each installed adapter's harness reads (ADR-126 point 5)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any, cast

from project_kit.delegation.compared import ADAPTER, Compared, Look, State, Unread, leads_out
from project_kit.delegation.narrowing import (
    NO_FILE,
    Described,
    harness_changes,
    model_changes,
)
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
    with look.part():
        change.refuse_links(".pkit")
    for path in sorted(change.altered):
        if not path.endswith(_DATA) or not any(pattern_matcher(p)(path) for p in MODEL_FILES):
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
        allow, ask, deny, counts = (tuple(_names(fields.get(role, []))) for role in _ROLES)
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
    """Each part of a description the change takes away or alters. One added is none."""
    with look.part():
        before, after = (_parts_described(state) for state in change.states)
        look.found += [
            f"{file} in the description of the adapter {adapter}"
            for adapter, file in sorted({(each[0], each[1]) for each in before - after})
        ]


def _parts_described(state: State) -> set[tuple[str, str, str, str]]:
    found: set[tuple[str, str, str, str]] = set()
    for adapter, files in state.once(_descriptions).items():
        for each in files or ():
            parts = zip(_ROLES, (each.allow, each.ask, each.deny, each.counts), strict=True)
            found |= {(adapter, each.file, role, name) for role, names in parts for name in names}
            if each.unlisted_allowed:
                found.add((adapter, each.file, "unlisted_allowed", ""))
    return found


# --- what the harness reads ------------------------------------------------------------


def harness_allows_more(change: Compared, look: Look) -> None:
    with look.part():
        described = {each for state in change.states for each in _all_described(state)}
        for each in sorted(described, key=lambda one: one.file):
            with look.part():
                before, after = (
                    _read_by_harness(change, state, each.file) for state in change.states
                )
                for path in sorted(before.keys() | after.keys()):
                    with look.part():
                        look.found += _file_changes(change, each, path, before, after)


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


def _read_by_harness(change: Compared, state: State, pattern: str) -> dict[str, str]:
    """Each file a harness finds at the pattern, with the file it is: another where a link
    leads there, since a harness follows one. A link the change writes that leads out of
    the repository is unread, and one it leaves alone shows nothing of the change."""
    matches = pattern_matcher(pattern)
    found = {path: path for path in state.files if matches(path) and path not in state.links}
    for link, led in state.links.items():
        if not _may_lead_to(link, pattern):
            continue
        if leads_out(led):
            if link in change.altered:
                raise Unread(f"{link} is a link out of the repository, at {state.name}")
            continue
        reached = {
            link + path.removeprefix(led): path
            for path in state.files
            if path == led or path.startswith(f"{led}/")
        }
        through = [real for real in reached.values() if real in state.links]
        if through or any(led.startswith(f"{other}/") for other in state.links):
            raise Unread(f"{link} leads through another link, at {state.name}")
        found |= {path: real for path, real in reached.items() if matches(path)}
    return found


def _may_lead_to(link: str, pattern: str) -> bool:
    """Whether a file at the pattern may lie at the link or beneath it."""
    parts = pattern.split("/")
    fixed = next((i for i, part in enumerate(parts) if set(part) & set("*?[")), len(parts))
    literal = "/".join(parts[:fixed])
    return f"{link}/".startswith(f"{literal}/" if literal else "") or literal.startswith(f"{link}/")
