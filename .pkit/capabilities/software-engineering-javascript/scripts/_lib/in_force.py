"""The settings in force for each file, as Biome resolves them, beside the bundle's
([software-engineering:DEC-005-floor-of-checks] point 10;
[software-engineering-javascript:DEC-001-javascript-typescript-floor] point 4).

- **The rules** come from two of Biome's own answers. `biome rage --linter` lists every rule
  a configuration turns on, its preset's among them, but reads no override. `biome inspect
  config` gives the settings merged for one file, which name no rule of the preset. So the
  rules in force are the first list, changed by what the second sets for the file alone.
- **A configuration that says `"root": false`** is left out of both answers, so its own is
  read apart and laid over that of the one it stands under, where it extends it (`"//"`).
- **Beside the rules** stand the formatter, as `format`, and each property
  `nursery/noJsRestrictedProperties` refuses, as `nursery/noJsRestrictedProperties[<name>]`,
  since a project's list replaces the bundle's.
- **The numbers** are the limits of `answer.SIZE_RULES`, for each file a limit reaches.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import answer, projects
from _lib.projects import Biome

_LISTED = re.compile(r"^ +([a-z0-9]+/[A-Za-z0-9]+)$", re.MULTILINE)
_ENABLED = "Enabled rules:"
_USED = re.compile(r"^ +- (.+)$", re.MULTILINE)

#: What a configuration that stands under another extends to take its settings.
_THE_ONE_ABOVE = "//"


@dataclass(frozen=True)
class Merged:
    """A configuration as Biome merges it: the files it read, and what they set."""

    used: tuple[Path, ...]
    held: Mapping[str, Any]


@dataclass
class InForce:
    """The settings in force: the answer's `settings`, and the limits in force of each
    measure, each with the configuration that sets it."""

    settings: list[dict[str, Any]] = field(default_factory=list)
    limits: set[tuple[str, int, str | None]] = field(default_factory=set)


class Reader:
    """What the settings of one project come to for its files."""

    def __init__(self, biome: Biome) -> None:
        self._biome = biome
        self._floor = projects.in_tree(projects.FLOOR, biome.tree).resolve()
        self._merged: dict[tuple[str | None, str | None], Merged] = {}
        self._listed: dict[Path | None, frozenset[str]] = {}

    def bundle_rules(self) -> frozenset[str]:
        """The rules and the like the bundle's own settings hold alone."""
        held = self._merge(self._floor, None).held
        return _with_beside(self._list(self._floor), held, None)

    def read(self, files: Sequence[str]) -> InForce:
        """The settings in force for `files`, the files of one form together."""
        found = InForce()
        groups: dict[tuple[str | None, bool, frozenset[str]], list[str]] = {}
        for file in files:
            chain = projects.above(self._biome.tree, file)
            nearest = chain[0] if chain else None
            rules, extends, held = self._of(chain, file)
            groups.setdefault((nearest, extends, rules), []).append(file)
            for rule, size in answer.SIZE_RULES.items():
                limit = _limit(held, rule, size.option)
                if limit is not None and rule in rules:
                    found.limits.add((size.measure, limit, nearest))
        for (configuration, extends, rules), group in groups.items():
            found.settings.append(
                {
                    "tool": answer.BIOME,
                    "files": group,
                    "configuration": configuration,
                    "extends": extends,
                    "rules": sorted(rules),
                }
            )
        return found

    def _of(self, chain: list[str], file: str) -> tuple[frozenset[str], bool, Mapping[str, Any]]:
        """The rules in force for `file`, whether its settings extend the bundle's, and what
        they set, from the configurations above it, the nearest first."""
        if not chain:
            merged = self._merge(self._floor, None)
            return self.bundle_rules(), False, merged.held
        configuration = chain[0]
        own = projects.read(self._biome.tree / configuration)
        stands = own.get("root") is not False
        path = None if stands else self._biome.tree / configuration
        plain = self._merge(path, None)
        merged = self._merge(path, file) if plain.held.get("overrides") else plain
        extends = self._floor in merged.used
        if stands:
            rules, before = self._list(None), plain.held
        elif _THE_ONE_ABOVE in _listed(own.get("extends")):
            rules, extends, above = self._of(chain[1:], file)
            merged = Merged(merged.used, _over(above, merged.held))
            before = above
        else:
            rules, before = self._list(self._floor) if extends else frozenset[str](), {}
        rules = _changed(rules, before, merged.held)
        return _with_beside(rules, merged.held, file), extends, merged.held

    def _merge(self, configuration: Path | None, file: str | None) -> Merged:
        """What `configuration`, or the project's own, sets, for `file` where given."""
        key = (str(configuration) if configuration else None, file)
        if key not in self._merged:
            path = [f"--path={self._biome.inside(file)}"] if file is not None else []
            proc = self._biome.run("inspect", "config", *path, settings=configuration)
            used, _, held = proc.stdout.partition("\n  {")
            try:
                data, _ = json.JSONDecoder().raw_decode("{" + held)
            except ValueError as exc:
                raise self._biome.failed("inspect config", proc) from exc
            files = tuple(Path(p).resolve() for p in _USED.findall(used))
            self._merged[key] = Merged(files, data)
        return self._merged[key]

    def _list(self, configuration: Path | None) -> frozenset[str]:
        """The rules `configuration`, or the project's own, turns on for every file."""
        if configuration not in self._listed:
            proc = self._biome.run("rage", "--linter", settings=configuration)
            _, shown, listed = proc.stdout.partition(_ENABLED)
            if proc.returncode != 0 or not shown:
                raise self._biome.failed("rage --linter", proc)
            self._listed[configuration] = frozenset(_LISTED.findall(listed))
        return self._listed[configuration]


def _changed(
    rules: frozenset[str], before: Mapping[str, Any], held: Mapping[str, Any]
) -> frozenset[str]:
    """`rules` as what `held` sets beyond `before` changes them."""
    was, now = _part(before, "linter", "rules"), _part(held, "linter", "rules")
    if _drops_the_preset(was, now):
        rules = frozenset()
    kept = set(rules)
    for group, value in now.items():
        if value == "off":
            kept = {rule for rule in kept if not rule.startswith(f"{group}/")}
        if not isinstance(value, Mapping):
            continue
        if _drops_the_preset(_part(was, group), value):
            kept = {rule for rule in kept if not rule.startswith(f"{group}/")}
        for name, setting in value.items():
            level = setting.get("level") if isinstance(setting, Mapping) else setting
            if level == "off":
                kept.discard(f"{group}/{name}")
            elif isinstance(level, str) and name != "preset":
                kept.add(f"{group}/{name}")
    return frozenset(kept)


def _drops_the_preset(was: Mapping[str, Any], now: Mapping[str, Any]) -> bool:
    """Whether `now` sets aside the rules a preset turned on, where `was` did not."""

    def drops(rules: Mapping[str, Any]) -> bool:
        return rules.get("preset") == "none" or rules.get("recommended") is False

    return drops(now) and not drops(was)


def _with_beside(
    rules: frozenset[str], held: Mapping[str, Any], file: str | None
) -> frozenset[str]:
    """`rules` with what stands beside them, less those `held` turns off with the linter."""
    language = "css" if file is not None and file.endswith(".css") else "javascript"
    kept = set(rules)
    if _off(held, "linter") or _off(_part(held, language), "linter"):
        kept = set()
    if answer.MARKUP_CALLS in kept:
        options = _part(held, "linter", "rules", "nursery", "noJsRestrictedProperties", "options")
        for entry in options.get("entries") or []:
            name = ".".join(str(entry[k]) for k in ("object", "property") if entry.get(k))
            if not entry.get("allowObjects") and not entry.get("allowProperties"):
                kept.add(f"{answer.MARKUP_CALLS}[{name}]")
    if not _off(held, "formatter") and not _off(_part(held, language), "formatter"):
        kept.add(answer.FORMAT)
    return frozenset(kept)


def _off(held: Mapping[str, Any], tool: str) -> bool:
    return _part(held, tool).get("enabled") is False


def _part(held: Mapping[str, Any], *keys: str) -> Mapping[str, Any]:
    """The object under `keys`, or an empty one."""
    for key in keys:
        value = held.get(key)
        held = value if isinstance(value, Mapping) else {}
    return held


def _over(below: Mapping[str, Any], above: Mapping[str, Any]) -> dict[str, Any]:
    """`above` laid over `below`, object by object."""
    merged = dict(below)
    for key, value in above.items():
        held = merged.get(key)
        both = isinstance(value, Mapping) and isinstance(held, Mapping)
        if value is not None:
            merged[key] = _over(held, value) if both else value
    return merged


def _limit(held: Mapping[str, Any], rule: str, option: str) -> int | None:
    value = _part(held, "linter", "rules", *rule.split("/"), "options").get(option)
    return value if type(value) is int else None


def _listed(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def bundle_limits() -> dict[str, int]:
    """The limit of each function's measure in the bundle's own settings."""
    held = json.loads(projects.FLOOR.read_text(encoding="utf-8"))
    limits = {s.measure: _limit(held, rule, s.option) for rule, s in answer.SIZE_RULES.items()}
    return {measure: limit for measure, limit in limits.items() if limit is not None}
