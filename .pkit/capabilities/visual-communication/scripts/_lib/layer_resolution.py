"""Whether a brand's layers resolve to exactly its values (visual-communication DEC-091 point 3).

For each combination the document of values holds, the layers (`layers`) are merged as a
DTCG Resolver document merges its sources: each entry of their order in turn, a set's
tokens, or a modifier's context at the combination's mode, a later token replacing an
earlier one at its path. Then their aliases are resolved, a typography's members each, and
every token the document holds must come out exactly at its value there. The first that
does not is the difference, with the combination's key: the engine refuses the declaration
on it, so code reads exactly the values a picture was made from.

Standard library and `_lib` only. Knows nothing of the working folder or pieces.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import keys
from _lib.layers import alias_of


@dataclass(frozen=True)
class Difference:
    """A token of the document of values that the layers give otherwise in one combination:
    its path, the combination's key, and what it came out as, in words."""

    path: str
    key: str
    why: str


@dataclass(frozen=True)
class _Axis:
    """A modifier of the layers as a key reads an axis."""

    modes: tuple[str, ...]
    default: str


class _Unresolved(Exception):
    """An alias of the merged layers that leads nowhere or back to itself."""


def first_difference(layers: Mapping[str, Any], document: Mapping[str, Any]) -> Difference | None:
    """The first token of `document`, the values document, in key order then path order,
    that `layers`, merged and resolved, give otherwise; None where they give every one."""
    axes = {
        modifier["axis"]: _Axis(tuple(modifier["modes"]), modifier["default"])
        for modifier in layers["modifiers"]
    }
    for key in document["keys"]:
        merged = merge(layers, keys.parse_key(key, axes))
        done: dict[str, Any] = {}
        for path in sorted(document["tokens"]):
            wanted = document["tokens"][path]["values"][key]
            try:
                found = _resolved(path, merged, done, ())
            except _Unresolved as exc:
                return Difference(path, key, str(exc))
            if found != wanted:
                return Difference(path, key, "it comes out at another value")
    return None


def merge(layers: Mapping[str, Any], combination: Mapping[str, str]) -> dict[str, Any]:
    """The tokens of `layers` merged in their order for `combination`, each by its path: a
    set's tokens, or a modifier's context at the combination's mode."""
    sets = {each["name"]: each["tokens"] for each in layers["sets"]}
    modifiers = {each["axis"]: each["contexts"] for each in layers["modifiers"]}
    merged: dict[str, Any] = {}
    for entry in layers["order"]:
        if "set" in entry:
            merged.update(sets[entry["set"]])
        else:
            merged.update(modifiers[entry["modifier"]][combination[entry["modifier"]]])
    return merged


def _resolved(
    path: str, merged: Mapping[str, Any], done: dict[str, Any], chain: tuple[str, ...]
) -> Any:
    """The value of the token at `path` in `merged`, its aliases followed. Raises
    _Unresolved for an alias that leads to no token, or back to one it passed."""
    if path in done:
        return done[path]
    if path in chain:
        raise _Unresolved(f"its aliases make a loop through `{path}`")
    if path not in merged:
        raise _Unresolved(f"it leads to `{path}`, which no layer gives there")
    chain = (*chain, path)
    value = merged[path]["value"]
    target = alias_of(value)
    if target is not None:
        found = _resolved(target, merged, done, chain)
    elif isinstance(value, Mapping) and merged[path]["type"] == "typography":
        found = {
            member: _resolved(member_target, merged, done, chain)
            if (member_target := alias_of(member_value)) is not None
            else member_value
            for member, member_value in value.items()
        }
    else:
        found = value
    done[path] = found
    return found
