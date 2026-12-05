"""Reading the capability's files: YAML 1.2, a calendar day as the text it is written as.

A file is read as its value, never its bytes, so its layout, its key order and its
comments mean nothing (lean-business DEC-002 point 13). A timestamp is read as the text it
is written as, so a day written `2026-11-19` and one quoted `"2026-11-19"` read alike, and
`day` turns either into a date. A key given twice is refused. Where a mapping or a list
belongs and something else is written, `as_mapping` or `as_list` reads it as an empty one.

A text is parsed once in a process, and each read gets its own copy of the value: a command
reads the same files many times, such as before and after the write it holds to the check.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.constructor import SafeConstructor
from ruamel.yaml.error import YAMLError

#: A calendar day as the files write it (DEC-003 point 1).
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

#: How many texts a process keeps parsed, the files of a few ideas.
_PARSED = 1024


class ReadError(Exception):
    """A file that cannot be read, or does not parse as YAML."""


class _Constructor(SafeConstructor):
    """The safe constructor, with a timestamp read as the text it is written as."""


_Constructor.add_constructor("tag:yaml.org,2002:timestamp", SafeConstructor.construct_yaml_str)


def _yaml() -> YAML:
    loader = YAML(typ="safe", pure=True)
    loader.Constructor = _Constructor
    return loader


def load_yaml(text: str, source: str = "") -> Any:
    """The value of the YAML document `text`, a copy the caller may change. `source` names
    it in a refusal."""
    where = f"{source}: " if source else ""
    try:
        return copy.deepcopy(_parsed(text))
    except (YAMLError, ValueError) as exc:
        problem = str(exc).strip().splitlines()
        raise ReadError(f"{where}does not parse as YAML: {problem[0] if problem else exc}") from exc


@lru_cache(maxsize=_PARSED)
def _parsed(text: str) -> Any:
    """The value of `text`, shared by every read of the same text: never changed, only
    copied. A text that does not parse is parsed again on each read, and refused each time."""
    return _yaml().load(text)


def read_yaml(path: Path) -> Any:
    """The value of the YAML file at `path`."""
    try:
        text = path.read_bytes().decode("utf-8")
    except OSError as exc:
        raise ReadError(f"{path}: cannot be read: {exc.strerror or exc}") from exc
    except UnicodeDecodeError as exc:
        raise ReadError(f"{path}: is not UTF-8: {exc}") from exc
    return load_yaml(text, str(path))


def as_mapping(value: object) -> Mapping[str, Any]:
    """`value` where it is a mapping, else an empty one, so a file that holds something
    else where a mapping belongs reads as holding nothing there."""
    return value if isinstance(value, Mapping) else {}


def as_list(value: object) -> list[Any]:
    """`value` where it is a list, else an empty one, so a file that holds something else
    where a list belongs reads as holding nothing there."""
    return value if isinstance(value, list) else []


def as_text(value: object) -> str | None:
    """`value` where it is a string, else None, so a file that holds something else where
    text belongs reads as holding none there."""
    return value if isinstance(value, str) else None


def written_as_day(value: object) -> bool:
    """Whether `value` is written in the shape of a day, `YYYY-MM-DD`, whether or not the
    calendar holds it."""
    return isinstance(value, str) and _DAY.fullmatch(value) is not None


def day(value: object) -> date | None:
    """The calendar day `value` writes as `YYYY-MM-DD`, or None for anything else, such
    as a day the calendar does not hold."""
    if not isinstance(value, str) or not written_as_day(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
