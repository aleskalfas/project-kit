"""A project's YAML file read in the forms JSON holds, with ruamel.yaml's safe loader. So only
the scripts that bring that package in an environment of their own import this module
(`_lib`), and the ones that run under the bare `python3` read such a file through them."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import MarkedYAMLError, YAMLError


class Unreadable(Exception):
    """The text is not YAML, or holds a value JSON does not: the message says which."""


def content(text: str) -> Any:
    """The text's content in the forms JSON holds, or `Unreadable`."""
    try:
        document = YAML(typ="safe").load(text)
    except YAMLError as exc:
        raise Unreadable(f"it is not YAML: {_yaml_problem(exc)}") from exc
    return _plain(document, "")


def _yaml_problem(exc: YAMLError) -> str:
    if isinstance(exc, MarkedYAMLError) and exc.problem and exc.problem_mark is not None:
        return f"{exc.problem}, at line {exc.problem_mark.line + 1}"
    return "it does not parse"


def _plain(value: Any, path: str) -> Any:
    """`value` in the forms JSON holds: a mapping with text keys, a list, a text, a whole or
    finite number, true, false or null. Any other, such as a date YAML reads from an
    unquoted value, raises `Unreadable` naming where it stands, `path` from the file's top."""
    where = f"`{path}`" if path else "the file"
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise Unreadable(f"{where} is not a finite number")
        return value
    if isinstance(value, list):
        return [_plain(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        plain: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise Unreadable(f"{where} has a key that is not a text: {key!r}")
            plain[key] = _plain(item, f"{path}.{key}" if path else key)
        return plain
    raise Unreadable(
        f"{where} is a {type(value).__name__}, not a text, a number, a list or a mapping; "
        f"quote it to make it a text"
    )
