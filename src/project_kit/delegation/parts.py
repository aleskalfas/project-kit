"""The named parts of a file, read by its format alone: JSON, TOML, YAML, or a Markdown
file's front matter (ADR-126 points 1 and 5)."""

from __future__ import annotations

import json
import tomllib
from collections.abc import Callable, Mapping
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
    found = [_parsed(path, text)]
    for step in name.split("."):
        found = [value for holder in found for value in _under(holder, step)]
    return found


def _under(holder: Any, step: str) -> list[Any]:
    if isinstance(holder, Mapping):
        named = cast(Mapping[Any, Any], holder)
        return [value for key, value in named.items() if step in (ANY, str(key))]
    if isinstance(holder, list) and step == ANY:
        return cast(list[Any], holder)
    return []


def _parsed(path: str, text: str) -> Any:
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
