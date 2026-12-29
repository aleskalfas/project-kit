"""The named parts of a file, read by its format alone: JSON, TOML, YAML, or a Markdown
file's front matter (ADR-126 points 1 and 5)."""

from __future__ import annotations

import json
import tomllib
from collections.abc import Callable, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any, cast

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from project_kit.document_parts import parse_front_matter

#: Any name of a mapping, or any item of a list.
ANY = "*"


class PartsUnread(Exception):
    """The file's parts cannot be read; the message says why."""


def named_parts(path: str, text: str, name: str) -> list[Any]:
    """Each part of the file `path`, whose text is `text`, that `name` finds: names joined
    by dots, `*` for any. Raises `PartsUnread` where the file has no parts to read."""
    return list(located(parsed(path, text), name).values())


def located(data: Any, name: str) -> dict[str, Any]:
    """Each part of the parsed `data` that `name` finds, by its own name there: a list's
    item is named by its place in the list."""
    found: dict[str, Any] = {"": data}
    for step in name.split("."):
        found = {
            f"{at}.{key}" if at else key: value
            for at, holder in found.items()
            for key, value in _under(holder, step)
        }
    return found


def _under(holder: Any, step: str) -> list[tuple[str, Any]]:
    if isinstance(holder, Mapping):
        named = cast(Mapping[Any, Any], holder)
        return [(str(key), value) for key, value in named.items() if step in (ANY, str(key))]
    if isinstance(holder, list) and step == ANY:
        return [(str(index), value) for index, value in enumerate(cast(list[Any], holder))]
    return []


def only(data: Any, name: str) -> list[Any]:
    """`data` with nothing left but the parts `name` finds, or an empty list where it finds
    none. The names on the way stay, so a value that moved to another name differs, and a
    list's places do not, so an item that says nothing here may come before another."""
    return _taken(data, name.split("."))


def _taken(holder: Any, steps: Sequence[str]) -> list[Any]:
    if not steps:
        return [holder]
    found = [
        (key, inner)
        for key, value in _under(holder, steps[0])
        for inner in _taken(value, steps[1:])
    ]
    if not found:
        return []
    return [dict(found) if isinstance(holder, Mapping) else [inner for _key, inner in found]]


def without(data: Any, names: Sequence[str]) -> Any:
    """`data` with each part that one of `names` finds left out."""
    for name in names:
        first, _dot, rest = name.partition(".")
        data = _left_out(data, first, rest)
    return data


def _left_out(holder: Any, step: str, rest: str) -> Any:
    def kept(items: Sequence[tuple[Any, Any]]) -> list[tuple[Any, Any]]:
        return [
            (key, value if step not in (ANY, str(key)) else without(value, [rest]))
            for key, value in items
            if rest or step not in (ANY, str(key))
        ]

    if isinstance(holder, Mapping):
        return dict(kept(list(cast(Mapping[Any, Any], holder).items())))
    if isinstance(holder, list) and step == ANY:
        return [value for _key, value in kept(list(enumerate(cast(list[Any], holder))))]
    return cast(Any, holder)


def written_as(value: Any) -> str:
    """One text for a value, whatever order its mappings are written in, so two values
    are the same where these are. `true`, `1` and `1.0` are three values."""
    if isinstance(value, Mapping):
        held = cast(Mapping[Any, Any], value).items()
        pairs = sorted(f"{written_as(key)}: {written_as(each)}" for key, each in held)
        return "{" + ", ".join(pairs) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(written_as, cast(list[Any], value))) + "]"
    return repr(value)


def parsed(path: str, text: str) -> Any:
    """What the file `path` holds, whose text is `text`. Raises `PartsUnread`."""
    suffix = PurePosixPath(path).suffix.lower()
    read = _READERS.get(suffix)
    if read is None:
        raise PartsUnread(
            f"{path} is no JSON, TOML, YAML or Markdown file by its name, so it has no parts "
            "that can be read"
        )
    try:
        return read(text)
    except (TypeError, ValueError, KeyError, YAMLError) as exc:
        # The YAML library lets the first three through for a value it cannot build.
        why = (str(exc).splitlines() or [type(exc).__name__])[0]
        raise PartsUnread(f"{path} does not parse: {why}") from exc


def _yaml(text: str) -> Any:
    loader: Any = YAML(typ="safe", pure=True)
    return loader.load(text)


def _front_matter(text: str) -> Any:
    data, _body, unread = parse_front_matter(text)
    if unread is not None:
        raise ValueError(unread)
    return data


_READERS: Mapping[str, Callable[[str], Any]] = {
    ".json": json.loads,
    ".toml": tomllib.loads,
    ".yaml": _yaml,
    ".yml": _yaml,
    ".md": _front_matter,
}
