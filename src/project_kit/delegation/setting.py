"""The `delegation` block's values, and each fault in it (ADR-126 points 1 and 2).

The block becomes a `Setting`, whose values are only ones the record takes, or it is a
fault, and then the whole setting reads ask. The configuration's schema states the same
shape for an editor and for `pkit validate`; this reading is the one that counts.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import IntEnum
from pathlib import PurePosixPath
from typing import Any, TypeVar, cast

from project_kit.backbone_schemas import edit_distance, render_unknown_key
from project_kit.delegation.letter_case import in_any_case
from project_kit.friction_discovery import pattern_matcher

BLOCK = "delegation"

#: Where the configuration named the delegate before the setting did (COR-050 point 14).
FRICTION_KEY = "friction"
DELEGATE_KEY = "delegate"


class Level(IntEnum):
    """How much agents decide in a person's place, each level holding the ones below."""

    ASK = 0
    ANSWER = 1
    LAND = 2

    @property
    def word(self) -> str:
        return self.name.lower()


class Stops(IntEnum):
    """How often a merge without a person still stops, from most often to least."""

    FULL = 0
    FEW = 1
    OFF = 2

    @property
    def word(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class Fault:
    """What makes the setting read ask: where in the configuration, and why."""

    pointer: str  # a JSON Pointer from the file's root, `""` for the file
    message: str


@dataclass(frozen=True)
class Area:
    name: str
    paths: tuple[str, ...]
    level: Level

    def holds(self, path: str) -> bool:
        return any(pattern_matcher(pattern)(path) for pattern in self.paths)

    def nearly_holds(self, path: str) -> bool:
        """Whether it holds the path once letter case is set aside."""
        return any(in_any_case(pattern)(path) for pattern in self.paths)


@dataclass(frozen=True)
class PackageFile:
    """A file, or a pattern of files, that names packages; `keys` are the parts that do,
    `None` where the whole file counts."""

    file: str
    keys: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Declaration:
    """The person's roles, and their statement on publishing: `merge_publishes` is `None`
    where they made none, `False` where no merge publishes, `True` where any may, or the
    files a merge must alter to do so."""

    delegate: str | None = None
    merge_reviewers: tuple[str, ...] = ()
    merge_publishes: bool | tuple[str, ...] | None = None


@dataclass(frozen=True)
class Setting:
    """The block's values. A setting with none written hands nothing on.

    `tests` and `packages` are `None` where the block does not state them, which is not
    the same as an empty list."""

    level: Level = Level.ASK
    stops: Stops = Stops.FEW
    areas: tuple[Area, ...] = ()
    tests: tuple[str, ...] | None = None
    packages: tuple[PackageFile, ...] | None = None
    declaration: Declaration = Declaration()

    def level_of(self, path: str) -> tuple[Level, str | None]:
        """The level of the repository-relative file `path`, and the area that gives it:
        the lowest among the areas that match, or the project's where none does. An area
        that matches only in another letter case counts where it is lower, since `path` may
        be one of its files on a file system that sets case aside."""
        holding = [(area.level, area.name) for area in self.areas if area.holds(path)]
        given = min(holding, key=lambda each: each[0]) if holding else (self.level, None)
        nearly = [(area.level, area.name) for area in self.areas if area.nearly_holds(path)]
        return min([given, *nearly], key=lambda each: each[0])


#: What an absent block gives, and one at fault: ask, with nothing declared.
NOTHING_SET = Setting()


# --- a key near enough the block's name to be it misspelt ------------------------------

_SET_ASIDE = re.compile(r"[-_\s]")
_NEAR = 3
_STEM = "deleg"


def is_near_miss(key: str) -> bool:
    """Whether the top-level `key` may be `delegation` misspelt (ADR-126 point 2). No key a
    record owns is near it, which a test holds, so none needs setting aside here."""
    if key == BLOCK:
        return False
    folded = _SET_ASIDE.sub("", key.casefold())
    return _STEM in folded or edit_distance(folded, BLOCK) <= _NEAR


# --- the reading -----------------------------------------------------------------------

_AGENT_NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
#: A review by a person as a merge reviewer, which a later record builds.
_PERSON = "person"
_PART = re.compile(r"[^.]+(\.[^.]+)*")

_T = TypeVar("_T")


def read_block(config: Mapping[Any, Any]) -> tuple[Setting, tuple[Fault, ...]]:
    """The setting the parsed configuration holds, and each fault. With any fault the
    setting is the one an absent block gives, so no caller can act on the rest."""
    faults = [
        Fault(
            _at(key),
            f"{render_unknown_key(str(key), (BLOCK,))} It may be `{BLOCK}` misspelt, so the "
            "whole delegation setting reads ask until it is mended (COR-072 point 9).",
        )
        for key in config
        if is_near_miss(str(key))
    ]
    setting = _block(config[BLOCK], faults) if BLOCK in config else NOTHING_SET
    return (NOTHING_SET if faults else setting), tuple(faults)


def friction_delegate(config: Mapping[Any, Any]) -> Any:
    """What `friction.delegate`, the delegate's old place, holds, or `None`."""
    friction = config.get(FRICTION_KEY)
    if not isinstance(friction, Mapping):
        return None
    return cast(Mapping[Any, Any], friction).get(DELEGATE_KEY)


def _at(*steps: Any) -> str:
    return "".join("/" + str(step).replace("~", "~0").replace("/", "~1") for step in steps)


def _block(value: Any, faults: list[Fault]) -> Setting:
    at = _at(BLOCK)
    keys = ("level", "stops", "areas", "tests", "packages", "declaration")
    block = _mapping(value, at, keys, faults)
    stops = _optional(block, "stops", at, faults, _stops)
    return Setting(
        level=_optional(block, "level", at, faults, _level) or Level.ASK,
        stops=Stops.FEW if stops is None else stops,  # `Stops.FULL` is falsy
        areas=_optional(block, "areas", at, faults, _areas) or (),
        tests=_optional(block, "tests", at, faults, _patterns),
        packages=_optional(block, "packages", at, faults, _packages),
        declaration=_optional(block, "declaration", at, faults, _declaration) or Declaration(),
    )


def _optional(
    block: Mapping[str, Any],
    key: str,
    at: str,
    faults: list[Fault],
    read: Callable[[Any, str, list[Fault]], _T],
) -> _T | None:
    """The value under `key` as `read` reads it, `None` only where the key is absent or at
    fault: a key written with nothing after it holds no value the record takes."""
    return read(block[key], f"{at}/{key}", faults) if key in block else None


def _mapping(value: Any, at: str, known: tuple[str, ...], faults: list[Fault]) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        faults.append(Fault(at, f"it must be a mapping of {_listed(known)}."))
        return {}
    found = cast(Mapping[Any, Any], value)
    for key in found:
        if key not in known:
            faults.append(Fault(at + _at(key), render_unknown_key(str(key), known)))
    return cast(Mapping[str, Any], found)


def _level(value: Any, at: str, faults: list[Fault]) -> Level | None:
    if value == "accept":
        faults.append(Fault(at, "the level `accept` is not built yet, use `land`."))
        return None
    return _word(Level, value, at, faults)


def _stops(value: Any, at: str, faults: list[Fault]) -> Stops | None:
    return _word(Stops, value, at, faults)


_W = TypeVar("_W", Level, Stops)


def _word(kind: type[_W], value: Any, at: str, faults: list[Fault]) -> _W | None:
    for member in kind:
        if value == member.word:
            return member
    words = tuple(member.word for member in kind)
    faults.append(Fault(at, f"{value!r} is not one of {_listed(words)}."))
    return None


def _areas(value: Any, at: str, faults: list[Fault]) -> tuple[Area, ...]:
    if not isinstance(value, Mapping):
        faults.append(Fault(at, "it must map each area's name to its `paths` and `level`."))
        return ()
    areas: list[Area] = []
    for name, written in cast(Mapping[Any, Any], value).items():
        here = at + _at(name)
        if not isinstance(name, str) or not name.strip():
            faults.append(Fault(here, "an area's name must be text."))
        area = _mapping(written, here, ("paths", "level"), faults)
        for missing in ("paths", "level"):
            if isinstance(written, Mapping) and missing not in area:
                faults.append(Fault(here, f"the area gives no `{missing}`, which it must."))
        level = _optional(area, "level", here, faults, _level)
        paths = _optional(area, "paths", here, faults, _some_patterns)
        if level is not None and paths:
            areas.append(Area(str(name), paths, level))
    return tuple(areas)


def _packages(value: Any, at: str, faults: list[Fault]) -> tuple[PackageFile, ...]:
    if not isinstance(value, list):
        faults.append(Fault(at, "it must be a list, each entry a `file` and, if any, `keys`."))
        return ()
    entries: list[PackageFile] = []
    for index, written in enumerate(cast(list[Any], value)):
        here = f"{at}/{index}"
        entry = _mapping(written, here, ("file", "keys"), faults)
        if isinstance(written, Mapping) and "file" not in entry:
            faults.append(Fault(here, "the entry gives no `file`, which it must."))
        file = _optional(entry, "file", here, faults, _pattern)
        keys = _optional(entry, "keys", here, faults, _parts)
        if file is not None:
            entries.append(PackageFile(file, keys))
    return tuple(entries)


def _parts(value: Any, at: str, faults: list[Fault]) -> tuple[str, ...]:
    return _texts(value, at, faults, _part, some=True)


def _part(value: Any, at: str, faults: list[Fault]) -> str | None:
    if isinstance(value, str) and _PART.fullmatch(value):
        return value
    faults.append(Fault(at, f"{value!r} is not names joined by dots, such as `project.name`."))
    return None


def _declaration(value: Any, at: str, faults: list[Fault]) -> Declaration:
    known = ("delegate", "merge-publishes", "reviewers")
    block = _mapping(value, at, known, faults)
    reviewers: Mapping[str, Any] = {}
    if "reviewers" in block:
        reviewers = _mapping(block["reviewers"], f"{at}/reviewers", ("merge",), faults)
    return Declaration(
        delegate=_optional(block, "delegate", at, faults, _agent),
        merge_reviewers=_optional(reviewers, "merge", f"{at}/reviewers", faults, _agents) or (),
        merge_publishes=_optional(block, "merge-publishes", at, faults, _publishes),
    )


def _publishes(value: Any, at: str, faults: list[Fault]) -> bool | tuple[str, ...]:
    return value if isinstance(value, bool) else _some_patterns(value, at, faults)


def _agents(value: Any, at: str, faults: list[Fault]) -> tuple[str, ...]:
    return _texts(value, at, faults, _merge_reviewer)


def _merge_reviewer(value: Any, at: str, faults: list[Fault]) -> str | None:
    if value == _PERSON:
        faults.append(Fault(at, "a person's review as a merge reviewer is not built yet."))
        return None
    return _agent(value, at, faults)


def _agent(value: Any, at: str, faults: list[Fault]) -> str | None:
    if isinstance(value, str) and _AGENT_NAME.fullmatch(value):
        return value
    faults.append(Fault(at, f"{value!r} is not an agent's name, as its definition's file has it."))
    return None


def _patterns(value: Any, at: str, faults: list[Fault]) -> tuple[str, ...]:
    return _texts(value, at, faults, _pattern)


def _some_patterns(value: Any, at: str, faults: list[Fault]) -> tuple[str, ...]:
    return _texts(value, at, faults, _pattern, some=True)


def _pattern(value: Any, at: str, faults: list[Fault]) -> str | None:
    if isinstance(value, str) and value.strip():
        path = PurePosixPath(value)
        if not path.is_absolute() and ".." not in path.parts:
            return value
    faults.append(
        Fault(at, f"{value!r} is not a path or pattern from the repository's root, inside it.")
    )
    return None


def _texts(
    value: Any,
    at: str,
    faults: list[Fault],
    read: Callable[[Any, str, list[Fault]], str | None],
    *,
    some: bool = False,
) -> tuple[str, ...]:
    """A list as `read` reads each item, at least one where `some`."""
    if not isinstance(value, list):
        faults.append(Fault(at, f"{value!r} is not a list."))
        return ()
    items = cast(list[Any], value)
    if some and not items:
        faults.append(Fault(at, "the list is empty, and it must hold at least one."))
    found = [read(item, f"{at}/{index}", faults) for index, item in enumerate(items)]
    return tuple(item for item in found if item is not None)


def _listed(words: tuple[str, ...]) -> str:
    return ", ".join(f"`{word}`" for word in words)
