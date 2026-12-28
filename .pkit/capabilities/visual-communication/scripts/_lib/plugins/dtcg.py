"""The DTCG code writer: a brand's layers as DTCG token files under one Resolver document,
form 1 (visual-communication DEC-091, DEC-005 points 7 to 9).

It reads the brand's layers the engine hands it (`_lib.layers`), checked to resolve to
exactly the document of values, and writes only what it is handed: it checks no
equivalence of its own (DEC-091 point 4). Its declaration, `dtcg_declaration.py`, says
what it takes.

**Form 1** (DEC-091 points 1 and 2):

- **The Resolver document,** DTCG 2025.10, at the declaration's `out`: a set for each set
  of the layers, `defaults` first, and a modifier for each axis, with a context for each
  mode and the axis's default. Its resolution order is the layers' order. Each source is a
  token file in the folder beside it, named as `out` without `.resolver.json`, which every
  `$ref` names from the Resolver document's own folder.
- **The token files:** `defaults.tokens.json`, `<brand>/<set>.tokens.json` for each set of
  a brand, and `<axis>.<mode>.tokens.json` for each mode whose context holds a token. A
  mode that changes nothing has an empty context, and no file.
- **A token** holds `$type`, `$value`, then `$description` and `$deprecated` where it has
  them. A private token carried out holds the private mark, `"$extensions":
  {"pkit.visual-communication": {"private": true}}`. No other extension goes out, so a font
  family gives its names alone.

**The text.** Each file's groups follow their token paths, a segment for each group, each
group's members in the order of their names. An object opens one line for each of its
keys, two spaces deeper, down to a token, whose members each keep to one line, in the
canonical text (`reading.canonical_json`), as does each entry of the Resolver document
from its sources down. So a change of one value is a change of one line, and the same
layers give the same files on every machine. Each file ends in one line feed.

Standard library and `_lib` only.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.plugins.dtcg_declaration import DECLARATION
from _lib.reading import canonical_json

NAME = DECLARATION["name"]
VERSION = DECLARATION["version"]
FORMS = tuple(DECLARATION["forms"])

#: The document and the version of the layers this writer reads (`_lib.layers`).
LAYERS = "visual-communication/layers"
LAYERS_VERSION = 1

#: The DTCG version the files are written in.
DTCG = "2025.10"

#: The capability's extension key, under which the private mark lies (DEC-004 point 1).
EXTENSION = "pkit.visual-communication"

#: The ending of every token file's name.
TOKENS = ".tokens.json"

#: What each level of an object is set in by.
INDENT = "  "

#: How deep the Resolver document opens a line for each key and each entry of a list: down
#: to a set's sources and a modifier's contexts, each mode's list keeping to one line.
RESOLVER_DEPTH = 4


class DtcgError(ValueError):
    """Layers, or a request, this writer has no form for."""


def write_layers(
    layers: Mapping[str, Any], *, form: int = 1, folder: str
) -> tuple[str, dict[str, str]]:
    """The Resolver document of `layers`, and each token file by its path within its folder,
    `folder` being that folder's name, which the document's sources name. Raises DtcgError
    for a form it does not write, for layers of another document or version, and for a
    token that lies where another's group does."""
    if form not in FORMS:
        forms = ", ".join(str(found) for found in FORMS)
        raise DtcgError(f"the dtcg writer {VERSION} writes form {forms}, not form {form}")
    if layers.get("document") != LAYERS or layers.get("version") != LAYERS_VERSION:
        raise DtcgError(f"the dtcg writer reads the document {LAYERS} version {LAYERS_VERSION}")
    files: dict[str, str] = {}
    sets: dict[str, Any] = {}
    for each in layers["sets"]:
        file = (
            f"{each['brand']}/{each['set']}{TOKENS}"
            if "brand" in each
            else f"{each['name']}{TOKENS}"
        )
        files[file] = _token_file(each["tokens"])
        sets[each["name"]] = {"sources": [{"$ref": f"{folder}/{file}"}]}
    modifiers: dict[str, Any] = {}
    for each in layers["modifiers"]:
        contexts: dict[str, list[dict[str, str]]] = {}
        for mode in each["modes"]:
            held = each["contexts"][mode]
            if not held:
                contexts[mode] = []
                continue
            file = f"{each['axis']}.{mode}{TOKENS}"
            files[file] = _token_file(held)
            contexts[mode] = [{"$ref": f"{folder}/{file}"}]
        modifiers[each["axis"]] = {"contexts": contexts, "default": each["default"]}
    resolver = {
        "version": DTCG,
        "name": layers["brand"],
        "sets": sets,
        "modifiers": modifiers,
        "resolutionOrder": [
            {"$ref": f"#/sets/{entry['set']}"}
            if "set" in entry
            else {"$ref": f"#/modifiers/{entry['modifier']}"}
            for entry in layers["order"]
        ],
    }
    return _spelled(resolver, 0, RESOLVER_DEPTH) + "\n", files


def _token_file(held: Mapping[str, Mapping[str, Any]]) -> str:
    """A token file of the tokens `held`, by their paths, nested as their paths' groups."""
    tree: dict[str, Any] = {}
    for path in sorted(held):
        *groups, last = path.split(".")
        node = tree
        for group in groups:
            node = node.setdefault(group, {})
            if "$value" in node:
                raise DtcgError(f"`{path}` lies under a token, which no group of tokens may be")
        if last in node:
            raise DtcgError(f"`{path}` is a token where another token's group lies")
        node[last] = _token(held[path])
    return _spelled(_ordered(tree), 0, None) + "\n"


def _token(token: Mapping[str, Any]) -> dict[str, Any]:
    """A token as DTCG holds it."""
    held: dict[str, Any] = {}
    if token.get("type") is not None:
        held["$type"] = token["type"]
    held["$value"] = token["value"]
    for key in ("description", "deprecated"):
        if key in token:
            held[f"${key}"] = token[key]
    if token.get("private"):
        held["$extensions"] = {EXTENSION: {"private": True}}
    return held


def _ordered(tree: Mapping[str, Any]) -> dict[str, Any]:
    """`tree` with each group's members in the order of their names, a token's as written."""
    if "$value" in tree:
        return dict(tree)
    return {name: _ordered(tree[name]) for name in sorted(tree)}


def _spelled(value: Any, depth: int, stop: int | None) -> str:
    """`value`, which lies `depth` objects deep. An object opens a line for each key, down
    to a token, whose members each keep to one line, or, where `stop` is given, down to
    `stop` objects deep, a list above it opening a line for each entry."""
    if isinstance(value, Mapping) and value and (stop is None or depth < stop):
        token = stop is None and "$value" in value
        lines = [
            f"{INDENT * (depth + 1)}{canonical_json(key)}: "
            + (canonical_json(item) if token else _spelled(item, depth + 1, stop))
            for key, item in value.items()
        ]
        return "{\n" + ",\n".join(lines) + "\n" + INDENT * depth + "}"
    if isinstance(value, list) and value and stop is not None and depth < stop:
        lines = [f"{INDENT * (depth + 1)}{canonical_json(item)}" for item in value]
        return "[\n" + ",\n".join(lines) + "\n" + INDENT * depth + "]"
    return canonical_json(value)
