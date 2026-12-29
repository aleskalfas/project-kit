"""Reading the capability's files as their values, never their bytes, so a file's layout, key order
and comments mean nothing (DEC-002 point 7): YAML 1.2 by the safe loader, a key given twice refused,
and a day read as the text it is written as, so `2026-12-11` and `"2026-12-11"` read alike."""

from __future__ import annotations

import copy
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.constructor import SafeConstructor
from ruamel.yaml.error import YAMLError


class ReadError(Exception):
    """A file that cannot be read, or does not parse as YAML."""


class _DaysAsText(SafeConstructor):
    """The safe constructor, with a timestamp read as the text it is written as."""


_DaysAsText.add_constructor("tag:yaml.org,2002:timestamp", SafeConstructor.construct_yaml_str)


@lru_cache(maxsize=2048)
def _parsed(text: str) -> Any:
    """The value of the YAML document `text`, kept, since one write reads each file of the location
    several times over, as it stands and as the write would leave it."""
    loader = YAML(typ="safe", pure=True)
    loader.Constructor = _DaysAsText
    return loader.load(text)


def load_yaml(text: str, source: str = "") -> Any:
    """The value of the YAML document `text`, the caller's own to change; `source` names it in a
    refusal."""
    try:
        return copy.deepcopy(_parsed(text))
    except (YAMLError, ValueError) as exc:
        said = str(exc).strip().splitlines()
        where = f"{source}: " if source else ""
        mark = getattr(exc, "problem_mark", None)
        line = f", in line {mark.line + 1}" if mark is not None else ""
        raise ReadError(f"{where}does not parse as YAML: {said[0] if said else exc}{line}") from exc


def read_yaml(path: Path, source: str = "") -> Any:
    """The value of the YAML file at `path`; `source` names it in a refusal, the path where none is
    given."""
    named = source or str(path)
    try:
        text = path.read_bytes().decode("utf-8")
    except OSError as exc:
        raise ReadError(f"{named}: cannot be read: {exc.strerror or exc}") from exc
    except UnicodeDecodeError as exc:
        raise ReadError(f"{named}: is not UTF-8: {exc}") from exc
    return load_yaml(text, named)


def as_mapping(value: object) -> Mapping[str, Any]:
    """`value` where it is a mapping, else an empty one, so a file that holds something else there
    reads as holding nothing."""
    return value if isinstance(value, Mapping) else {}


def as_list(value: object) -> list[Any]:
    """`value` where it is a list, else an empty one."""
    return value if isinstance(value, list) else []


def as_text(value: object) -> str | None:
    """`value` where it is a string, else None."""
    return value if isinstance(value, str) else None
