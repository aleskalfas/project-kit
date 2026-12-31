"""A brand's layers, flattened along its chain, as the engine hands them to a code writer that
writes them (visual-communication DEC-091 points 1 to 4, DEC-005 points 7 to 9).

**The document of layers,** version 1, plain data the seam hands such a writer beside the
document of values, whose schema is `schemas/layers.schema.json`:

    {"document": "visual-communication/layers", "version": 1, "brand": <name>,
     "sets": [{"name": "defaults", "tokens": {...}},
              {"name": "<brand>.<set>", "brand": <brand>, "set": <set>, "tokens": {...}}],
     "modifiers": [{"axis": <axis>, "modes": [<mode>, ...], "default": <mode>,
                    "contexts": {<mode>: {...}}}],
     "order": [{"set": <name>} | {"modifier": <axis>}, ...]}

Each `tokens` maps a token path to `{"type", "value"}`, with `description` and `deprecated`
where the brand's file gives them, and `private: true` on a private token it carries out.
A value is an alias, `{<path>}`, or the value in its canonical DTCG form; a typography's
members are each either.

- **`defaults`** holds the default of each token written that has one, as its alias, or, for
  a colour a drawing names, as its value (DEC-091 points 1 and 2).
- **A set** of each brand along the chain, the root's first: the tokens of its token files,
  later winning, named `<brand>.<set>`.
- **A modifier for each axis** the brand has, value and size axes alike, in the order's
  order, its modes in the axis's order, with a context for each mode: what every brand of
  the chain gives in that mode, a later brand winning, an empty mapping where it changes
  nothing. A brand built on no other takes the sources of
  its modifier's default at a mode the modifier does not give, as resolution does.
- **The order:** `defaults`, then the root's resolution order, each later brand's sets after
  the root's last set, and a modifier for an axis only a later brand varies after the
  modifiers before it, both in chain order (DEC-091 point 3). An axis no brand of the chain
  varies comes last, in the brand's order of its axes; each of its contexts is empty, so
  its place changes nothing.
- **What a brand's files give:** each token written that the brand's file gives it a value
  at, as resolution merges it: a role of a library the brand does not reach, or of another
  type, is the brand's private token, and a role its base does not open keeps the base's
  value, so neither is written there (DEC-004 point 6, DEC-008 point 4). And each private
  token of the brand that one of those aliases, directly or through each other, under
  `private.<brand>.<path>`, every alias to it rewritten so (DEC-091 point 2). An exported
  token keeps its path.

Whether the layers, merged and resolved, give exactly the brand's values is not judged here
(`layer_resolution`).

Knows nothing of the working folder, pieces or the configuration.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping
from typing import Any

from _lib import tokens

DOCUMENT = "visual-communication/layers"
VERSION = 1

#: The set that holds the defaults of the tokens written, first in every order.
DEFAULTS = "defaults"

#: The group every private token carried out lies under (DEC-004 point 7).
PRIVATE = "private"

_ALIAS = re.compile(r"^\{([^{}]+)\}$")


def of(brand: tokens.Brand, written: Collection[str]) -> dict[str, Any]:
    """The layers of `brand`, flattened along its chain, holding each token of `written`, the
    paths of the document of values a writer is handed, and the private tokens they alias."""
    chain = _chain(brand)
    given = {each.name: _Given(each, written) for each in chain}
    sets = [{"name": DEFAULTS, "tokens": _defaults(brand.scope, written)}]
    for each in chain:
        for kind, name in each.sources.order:
            if kind == "sets":
                sets.append(
                    {
                        "name": f"{each.name}.{name}",
                        "brand": each.name,
                        "set": name,
                        "tokens": given[each.name].of(each.sources.sets[name]),
                    }
                )
    modifiers = [
        {
            "axis": axis.name,
            "modes": list(axis.modes),
            "default": axis.default,
            "contexts": {
                mode: _merged(given[each.name].of(_context(each, axis, mode)) for each in chain)
                for mode in axis.modes
            },
        }
        for axis in brand.axes.values()
    ]
    order = _order(chain, brand.axes)
    place = {entry["modifier"]: index for index, entry in enumerate(order) if "modifier" in entry}
    return {
        "document": DOCUMENT,
        "version": VERSION,
        "brand": brand.name,
        "sets": sets,
        "modifiers": sorted(modifiers, key=lambda modifier: place[modifier["axis"]]),
        "order": order,
    }


def private_path(brand: str, path: str) -> str:
    """Where the private token at `path` of `brand` lies once carried out (DEC-004 point 7)."""
    return f"{PRIVATE}.{brand}.{path}"


def alias_of(value: Any) -> str | None:
    """The path `value` aliases, or None where it is no alias."""
    match = _ALIAS.match(value) if isinstance(value, str) else None
    return match.group(1) if match else None


def _chain(brand: tokens.Brand) -> list[tokens.Brand]:
    """The brands along `brand`'s chain, the root first, `brand` last."""
    found: list[tokens.Brand] = []
    each: tokens.Brand | None = brand
    while each is not None:
        found.append(each)
        each = each.base
    return found[::-1]


def _defaults(scope: tokens.Scope, written: Iterable[str]) -> dict[str, dict[str, Any]]:
    """The default of each token of `written` that has one, as its alias, or, for a drawing's
    colour, as its value (DEC-097 point 2)."""
    return {
        path: {"type": scope.type_of(path), "value": default}
        for path in sorted(written)
        if (default := scope.written_default(path)) is not None
    }


def _context(brand: tokens.Brand, axis: tokens.Axis, mode: str) -> tuple[str, ...]:
    """The token files `brand` gives at `mode` of `axis`: its modifier's context there, or,
    in a brand built on no other, its default's where the modifier gives no such context;
    none where it varies no such axis."""
    contexts = brand.sources.modifiers.get(axis.name)
    if contexts is None:
        return ()
    if mode in contexts:
        return contexts[mode]
    return contexts.get(axis.default, ()) if brand.base is None else ()


def _merged(layers: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """`layers` merged in order, a later one winning, in path order."""
    found: dict[str, Any] = {}
    for layer in layers:
        found.update(layer)
    return dict(sorted(found.items()))


def _order(chain: list[tokens.Brand], axes: Mapping[str, tokens.Axis]) -> list[dict[str, str]]:
    """The order of the layers (DEC-091 point 3)."""
    root, later = chain[0], chain[1:]
    later_sets = [
        {"set": f"{each.name}.{name}"}
        for each in later
        for kind, name in each.sources.order
        if kind == "sets"
    ]
    last_set = max(
        (index for index, (kind, _) in enumerate(root.sources.order) if kind == "sets"),
        default=-1,
    )
    order: list[dict[str, str]] = [{"set": DEFAULTS}]
    if last_set < 0:
        order.extend(later_sets)
    for index, (kind, name) in enumerate(root.sources.order):
        order.append({"set": f"{root.name}.{name}"} if kind == "sets" else {"modifier": name})
        if index == last_set:
            order.extend(later_sets)
    varied = [name for kind, name in root.sources.order if kind == "modifiers"]
    for each in later:
        for kind, name in each.sources.order:
            if kind == "modifiers" and name not in varied:
                varied.append(name)
                order.append({"modifier": name})
    order.extend({"modifier": name} for name in axes if name not in varied)
    return order


class _Given:
    """What one brand of the chain's token files give the layers: each token written that the
    brand's file gives a value as resolution merges it, and each of its private tokens one of
    those aliases, carried out."""

    def __init__(self, brand: tokens.Brand, written: Collection[str]) -> None:
        self.brand = brand
        self.scope = brand.scope
        self.written = frozenset(written)
        files = brand.sources.files
        self.private = {
            path for held in files.values() for path, token in held.items() if self._is_own(token)
        }
        self.kept = {
            path
            for held in files.values()
            for path, token in held.items()
            if not self._is_own(token) and path in self.written and self._merges(path)
        }
        self.carried = self._carried(files)

    def of(self, files: Iterable[str]) -> dict[str, dict[str, Any]]:
        """What the token files `files` give, in order, a later one winning."""
        found: dict[str, dict[str, Any]] = {}
        for file in files:
            for path, token in self.brand.sources.files.get(file, {}).items():
                if path in self.kept and not self._is_own(token):
                    found[path] = self._layered(token, self.scope.type_of(path))
                elif path in self.carried and self._is_own(token):
                    found[private_path(self.brand.name, path)] = {
                        **self._layered(token, self._private_type(path, set())),
                        "private": True,
                    }
        return found

    def _is_own(self, token: tokens.GivenToken) -> bool:
        """Whether resolution keeps `token` as the brand's private token: no role, a role of a
        library the brand does not reach, or a role it gives a value of another type."""
        library = self.scope.owner.get(token.path)
        return (
            library is None
            or (bool(library) and library not in self.brand.reached)
            or (bool(library) and token.type not in (None, self.scope.roles[token.path].type))
        )

    def _merges(self, path: str) -> bool:
        """Whether the brand's value for the role at `path` wins the merge: it builds on no
        other, its base opens the role, or the role is its own components' (DEC-004 point 6,
        DEC-044 point 1)."""
        base = self.brand.base
        return base is None or path in base.opened or self.scope.owner[path] == self.brand.name

    def _is_private_target(self, target: str) -> bool:
        """Whether an alias of this brand's to `target` reaches its private token, as
        resolution leads it (`tokens._target_in`)."""
        library = self.scope.owner.get(target)
        return target in self.private and (
            target not in self.written or (bool(library) and library not in self.brand.reached)
        )

    def _carried(self, files: Mapping[str, Mapping[str, tokens.GivenToken]]) -> set[str]:
        """The private tokens the tokens kept alias, directly or through each other."""
        by_path: dict[str, list[tokens.GivenToken]] = {}
        for held in files.values():
            for path, token in held.items():
                by_path.setdefault(path, []).append(token)
        pending = [
            target
            for path in self.kept
            for token in by_path[path]
            if not self._is_own(token)
            for target in _aliases(token.value)
        ]
        carried: set[str] = set()
        while pending:
            target = pending.pop()
            if target in carried or not self._is_private_target(target):
                continue
            carried.add(target)
            for token in by_path.get(target, []):
                if self._is_own(token):
                    pending.extend(_aliases(token.value))
        return carried

    def _private_type(self, path: str, seen: set[str]) -> str | None:
        """The type of the private token at `path`: given or passed down in a file, or that
        of what it aliases."""
        seen.add(path)
        for held in self.brand.sources.files.values():
            token = held.get(path)
            if token is None or not self._is_own(token):
                continue
            if token.type is not None:
                return token.type
            target = alias_of(token.value)
            if target is None or target in seen:
                continue
            if self._is_private_target(target):
                found = self._private_type(target, seen)
                if found is not None:
                    return found
            elif target in self.scope.roles:
                return self.scope.type_of(target)
        return None

    def _layered(self, token: tokens.GivenToken, type_: str | None) -> dict[str, Any]:
        """`token` as the layers hold it: its type, its value canonical or its aliases
        rewritten, and its description and deprecation where it has them."""
        held: dict[str, Any] = {"type": type_, "value": self._value(token.value, type_)}
        if token.description is not None:
            held["description"] = token.description
        if token.deprecated is not None:
            held["deprecated"] = token.deprecated
        return held

    def _value(self, value: Any, type_: str | None) -> Any:
        target = alias_of(value)
        if target is not None:
            return f"{{{self._target(target)}}}"
        if type_ == "typography" and isinstance(value, Mapping):
            return {
                member: self._value(value[member], member_type)
                for member, member_type in tokens.TYPOGRAPHY.items()
                if member in value
            }
        if type_ is None:
            return value
        try:
            return tokens.canonical_value(type_, value)
        except ValueError:
            return value  # resolution refused the brand had it mattered; the check names it

    def _target(self, target: str) -> str:
        """Where an alias of this brand's to `target` leads once carried out."""
        if self._is_private_target(target):
            return private_path(self.brand.name, target)
        return target


def _aliases(value: Any) -> list[str]:
    """The paths `value` aliases: itself, or a typography's members."""
    if isinstance(value, Mapping):
        return [found for member in value.values() if (found := alias_of(member)) is not None]
    found = alias_of(value)
    return [] if found is None else [found]
