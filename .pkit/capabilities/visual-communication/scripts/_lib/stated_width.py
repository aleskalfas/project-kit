"""Whether a brand states the width of a piece's top at a size (visual-communication DEC-022
point 3): whether it gives that width a value there, be it the default size's own.

A width is stated where each role its formula reads is. A role is stated at a size where the
value it takes there rests on a token that a mode of that size gives, in the files of the
brand or of a brand it builds on: the role's own token, or one it aliases. A key over several
size axes is stated by a mode of any of them. A width that reads a part of the top rests on
more than the brand's roles, so no brand states it.

It reads the roles from the formula, whichever component is the top, and names none (DEC-001
point 4)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import formula as fm
from _lib import keys, layout, tokens


def states(brand: tokens.Brand, top: layout.Instance, size_key: str) -> bool:
    """Whether `brand` states the width of `top`, a piece's top placed at the key over the
    size axes `size_key`, at that key."""
    combination = keys.parse_key(size_key, brand.axes)
    roles = _roles_read(top, "preferred.width", top.component.preferred.get("width"))
    return bool(roles) and all(
        any(
            _given_at_a_size(brand, token, combination) for token in brand.behind(role, combination)
        )
        for role in roles
    )


def _roles_read(top: layout.Instance, where: str, raw: Any) -> set[str]:
    """The roles that the formula of `top` at the key path `where` reads, through its switches
    and its named values; none where it reads a part."""
    where, _, _ = top.pick(where, raw)
    formula = top.component.formulas.get(where)
    if formula is None:
        return set()
    roles: set[str] = set()
    for reference in formula.references():
        if isinstance(reference, fm.Role):
            roles.add(reference.path)
        elif isinstance(reference, fm.Value):
            name = reference.name
            read = _roles_read(top, f"values.{name}", top.component.values.get(name))
            if not read:
                return set()
            roles |= read
        else:
            return set()
    return roles


def _given_at_a_size(
    brand: tokens.Brand, token: tokens.GivenIn, combination: Mapping[str, str]
) -> bool:
    """Whether the last layer that gives `token` in `combination`, of the version of the
    brand's chain that gives it, is a mode of a size axis other than its default."""
    holder = brand
    while holder.label != token.version and holder.base is not None:
        holder = holder.base
    sources = holder.sources
    at_a_size = False
    for kind, name in sources.order:
        sized = False
        files = sources.sets.get(name, ())
        if kind == "modifiers":
            axis, mode = holder.axes[name], combination[name]
            files = sources.modifiers[name].get(mode, ())
            sized = axis.kind == "size" and mode != axis.default
        if any(token.path in sources.files.get(file, {}) for file in files):
            at_a_size = sized
    return at_a_size
