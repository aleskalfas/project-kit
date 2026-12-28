"""The command's interpreter: whether a lock of Poetry's or PDM's was made for what its project's
`pyproject.toml` asks for now. Each lock holds a hash of the parts of that file it was made
for, which is worked out here as the tool does: Poetry's `Locker`, from its version 1 on, and
PDM's `PyProject.content_hash`, from its version 2.7 on.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from hashlib import sha256
from typing import Any

from _lib import tables
from _lib.names import normal

_POETRY_KEYS = ("dependencies", "source", "extras", "dev-dependencies", "group")
_PROJECT_KEYS = ("requires-python", "dependencies", "optional-dependencies")


def poetry_fits(lock: Mapping[str, Any], project: Mapping[str, Any]) -> bool:
    held = tables.optional_text(tables.table(lock, "metadata"), "content-hash")
    groups = tables.table(project, "dependency-groups")
    # Poetry left `[dependency-groups]` out of its hash before its version 2.3.
    made_for = [_of_poetry(project, given) for given in (groups, {})]
    return held in [_hashed(content) for content in made_for]


def _of_poetry(project: Mapping[str, Any], groups: Mapping[str, Any]) -> dict[str, Any]:
    standard = tables.table(project, "project")
    poetry = tables.table(project, "tool", "poetry")
    content: dict[str, Any] = {}
    asked = {key: standard[key] for key in _PROJECT_KEYS if key in standard}
    if asked:
        content["project"] = asked
    if groups:
        content["dependency-groups"] = groups
    if content:
        given = {key: poetry[key] for key in _POETRY_KEYS if key in poetry}
        return {**content, "tool": {"poetry": given}}
    # With nothing in the standard tables, each key but `group` counts, absent or not.
    return {key: poetry.get(key) for key in _POETRY_KEYS if key in poetry or key != "group"}


def pdm_fits(lock: Mapping[str, Any], project: Mapping[str, Any]) -> bool:
    held = tables.optional_text(tables.table(lock, "metadata"), "content_hash") or ""
    algorithm, _, digest = held.partition(":")
    made_for = [_hashed(content) for content in _of_pdm(project)]
    return algorithm == "sha256" and digest in made_for


def _of_pdm(project: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
    """What PDM hashes, in each form its versions gave it."""
    standard = tables.table(project, "project")
    pdm = tables.table(project, "tool", "pdm")
    resolution = tables.table(pdm, "resolution")
    development = tables.table(pdm, "dev-dependencies")
    groups: dict[str, list[Any]] = {}
    for held in (tables.table(project, "dependency-groups"), development):
        for group in held:
            groups.setdefault(normal(group), []).extend(tables.items(held, group))
    content = {
        "sources": pdm.get("source", []),
        "dependencies": standard.get("dependencies", []),
        "optional-dependencies": standard.get("optional-dependencies", {}),
        "requires-python": standard.get("requires-python", ""),
    }
    yield {**content, "dev-dependencies": groups, "resolution": resolution}
    yield {**content, "dev-dependencies": development, "resolution": resolution}
    overrides = resolution.get("overrides", {})
    yield {**content, "dev-dependencies": development, "overrides": overrides}


def _hashed(content: Mapping[str, Any]) -> str:
    text = json.dumps(content, sort_keys=True, default=str)
    return sha256(text.encode("utf-8")).hexdigest()
