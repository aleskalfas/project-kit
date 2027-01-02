"""The check that a box's shadow names a shadow role (visual-communication DEC-098 points 1 and
3). A role the brand gives no shadow is none of its findings, since no brand owes one."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.findings import FAILS, Finding
from _lib.scene_checks import SceneCheck
from _lib.scene_walk import walk
from _lib.shadows import SHADOW
from _lib.tokens import Scope

#: The finding, and its check.
UNKNOWN_SHADOW = "unknown-shadow"
CHECK = SceneCheck("a box's shadow with a role that is no shadow role")


def unknown(scene: Mapping[str, Any], scope: Scope, file: str) -> list[Finding]:
    """Each box of `scene` whose shadow names no shadow role of `scope`, in the piece's `file`."""
    found = []
    for element, _, _ in walk(scene.get("children", [])):
        named = element.get("shadow")
        role = scope.roles.get(named) if named is not None else None
        if named is None or (role is not None and role.type == SHADOW):
            continue
        found.append(
            Finding(
                UNKNOWN_SHADOW,
                FAILS,
                f"casts the shadow `{named}`, which is no shadow role, so it casts none",
                file=file,
                where=str(element.get("id")),
                fix="name a shadow role the foundations declare, in the component",
            )
        )
    return found
