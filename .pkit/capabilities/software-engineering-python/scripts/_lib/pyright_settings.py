"""The command's interpreter: pyright's settings in force for each file to check, resolved as
pyright 1.1.409 resolves them, for pyright's part of the full answer
([software-engineering-python:DEC-001-python-floor] point 8;
[software-engineering:DEC-005-floor-of-checks] point 10).

pyright shows no list of the settings it applies, so they are resolved here from the
configuration it reads and those it extends (`_lib.pyright_config`), the extended first:

- **A configuration that sets `typeCheckingMode`** starts again from that mode's rules, and
  from `enableTypeIgnoreComments` on, so it drops what the configurations it extends set.
  One that sets none keeps them. Then it sets each rule it names, and
  `enableTypeIgnoreComments`. The last that names `strict` or `executionEnvironments` gives
  them, each path from its own folder.
- **The execution environment** a file falls under, the first whose `root` holds it, sets
  each rule it names.
- **A file under a `strict` path** takes every rule strict mode turns on.
- **The file's own comments,** each `# pyright:` comment on a line of its own: `strict`
  turns strict's rules on, `standard` and `basic` take that mode's rules, and
  `<rule>=<value>` sets one rule.

A `strict` path and a comment leave a rule only a configuration sets as it is
(`pyright_rules.CONFIGURATION_ONLY`). A rule is in force where its severity is other than
`none`, since a warning counts as an error does (DEC-005 point 8), or, for a rule set on or
off, where it is on. `enableTypeIgnoreComments` set to false, as the bundle's
settings set it, is in force as the setting `enableTypeIgnoreComments=false`. The answer's
`settings` give, for each group of the files to check that share their rules, the
configuration, whether it or one it extends is the bundle's `settings/pyright.json`, and those
rules; its `bundle_settings` give the rules of the bundle's file read alone. With no
configuration, the files' entry names none and extends nothing.
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from _lib import answer, pyright_config, pyright_rules, tools

#: The bundle's settings for pyright.
PYRIGHT_SETTINGS = Path(__file__).resolve().parents[2] / "settings" / "pyright.json"

#: The setting that refuses `# type: ignore`, as the settings in force name it.
NO_TYPE_IGNORE = "enableTypeIgnoreComments=false"

#: pyright's own mode, where no configuration sets one.
DEFAULT_MODE = "standard"

_TYPE_IGNORE = "enableTypeIgnoreComments"
_DIRECTIVE = re.compile(r"^#\s*pyright:(?P<directives>.*)$")
_OFF = ("false", "none")
_ON = ("true", "error", "warning", "information")
_SWITCH_OFF = ("false",)
_SWITCH_ON = ("true",)


@dataclass(frozen=True)
class Resolved:
    """What the configurations set for every file, before its environment, its `strict`
    path and its comments."""

    rules: frozenset[str]
    type_ignore: bool = True
    strict: tuple[Path, ...] = ()
    environments: tuple[tuple[Path, Mapping[str, Any]], ...] = ()


def part(tree: Path, files: list[str], root: Path) -> answer.Part:
    """pyright's settings in force for `files`, and the bundle's (module docstring)."""
    own = resolve(pyright_config.chain(PYRIGHT_SETTINGS))
    bundle = [{"tool": answer.PYRIGHT, "rules": _named(own.rules, own.type_ignore)}]
    return answer.Part(settings=settings(tree, files, root), bundle_settings=bundle)


def settings(tree: Path, files: list[str], root: Path) -> list[dict[str, Any]]:
    """One entry for each group of `files` whose rules in force are the same."""
    if not files:
        return []
    configuration = pyright_config.configuration(tree)
    if configuration is None:
        entry = {"files": files, "configuration": None, "extends": False, "rules": []}
        return [{"tool": answer.PYRIGHT, **entry}]
    layers = pyright_config.chain(configuration)
    target = tools.in_tree(PYRIGHT_SETTINGS, tree, root).resolve()
    extends = any(path == target for path, _ in layers)
    resolved = resolve(layers)
    groups: dict[tuple[str, ...], list[str]] = {}
    for file in files:
        rules, type_ignore = for_file(resolved, tree / file)
        groups.setdefault(tuple(_named(rules, type_ignore)), []).append(file)
    named = configuration.relative_to(tree).as_posix()
    return [
        {
            "tool": answer.PYRIGHT,
            "files": group,
            "configuration": named,
            "extends": extends,
            "rules": list(rules),
        }
        for rules, group in groups.items()
    ]


def resolve(layers: list[pyright_config.Layer]) -> Resolved:
    """What `layers`, the extended first, set for every file (module docstring)."""
    resolved = Resolved(pyright_rules.in_force(DEFAULT_MODE))
    for path, values in layers:
        mode = values.get("typeCheckingMode")
        if mode in pyright_rules.MODES:
            resolved = replace(resolved, rules=pyright_rules.in_force(str(mode)), type_ignore=True)
        resolved = replace(resolved, rules=_set(resolved.rules, values))
        if isinstance(values.get(_TYPE_IGNORE), bool):
            resolved = replace(resolved, type_ignore=values[_TYPE_IGNORE])
        strict = values.get("strict")
        if isinstance(strict, list):
            paths = tuple(path.parent / str(p) for p in strict if isinstance(p, str))
            resolved = replace(resolved, strict=paths)
        environments = values.get("executionEnvironments")
        if isinstance(environments, list):
            found = tuple(
                (path.parent / str(e.get("root", ".")), e)
                for e in environments
                if isinstance(e, dict)
            )
            resolved = replace(resolved, environments=found)
    return resolved


def for_file(resolved: Resolved, path: Path) -> tuple[frozenset[str], bool]:
    """The rules in force for the file at `path`, and whether `# type: ignore` is honoured."""
    absolute = path.resolve()
    rules = resolved.rules
    for root, environment in resolved.environments:
        if _under(absolute, root.resolve()):
            rules = _set(rules, environment)
            break
    if any(_matches(absolute, strict) for strict in resolved.strict):
        rules = rules | _file_level("strict")
    for directives in comments(path):
        rules = _directed(rules, directives)
    return rules, resolved.type_ignore


def comments(path: Path) -> list[list[str]]:
    """The directives of each `# pyright:` comment on a line of its own in the file, save
    `ignore`, which excepts one line."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    found: list[list[str]] = []
    for line in text.splitlines():
        directive = _DIRECTIVE.match(line.strip())
        if directive is None:
            continue
        names = [d.strip() for d in directive.group("directives").split(",")]
        if names and not names[0].startswith("ignore"):
            found.append(names)
    return found


def _directed(rules: frozenset[str], directives: list[str]) -> frozenset[str]:
    kept = rules & pyright_rules.CONFIGURATION_ONLY
    if "strict" in directives:
        rules = rules | _file_level("strict")
    elif "standard" in directives:
        rules = _file_level("standard") | kept
    elif "basic" in directives:
        rules = _file_level("basic") | kept
    values: dict[str, str] = {}
    for directive in directives:
        name, equals, value = directive.partition("=")
        if equals and name.strip() not in pyright_rules.CONFIGURATION_ONLY:
            values[name.strip()] = value.strip()
    return _set(rules, values)


def _file_level(mode: str) -> frozenset[str]:
    """The rules `mode` turns on that a `strict` path or a comment sets."""
    return pyright_rules.in_force(mode) - pyright_rules.CONFIGURATION_ONLY


def _set(rules: frozenset[str], values: Mapping[str, Any]) -> frozenset[str]:
    """`rules`, with each rule `values` names set on or off."""
    on: set[str] = set()
    off: set[str] = set()
    for name, value in values.items():
        if name not in pyright_rules.RULES:
            continue
        severity = str(value).lower() if isinstance(value, (bool, str)) else ""
        switch = name in pyright_rules.SWITCHES
        if severity in (_SWITCH_ON if switch else _ON):
            on.add(name)
        elif severity in (_SWITCH_OFF if switch else _OFF):
            off.add(name)
    return frozenset((rules - off) | on)


def _named(rules: frozenset[str], type_ignore: bool) -> list[str]:
    return sorted(rules) + ([] if type_ignore else [NO_TYPE_IGNORE])


def _under(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _matches(path: Path, strict: Path) -> bool:
    """Whether `path` lies under the `strict` entry, a path or a glob."""
    pattern = strict.as_posix()
    if not any(char in pattern for char in "*?["):
        return _under(path, strict.resolve())
    text = path.as_posix()
    return fnmatch.fnmatchcase(text, pattern) or fnmatch.fnmatchcase(text, f"{pattern}/*")
