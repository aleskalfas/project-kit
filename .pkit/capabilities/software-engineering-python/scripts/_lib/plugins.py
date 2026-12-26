"""The command's interpreter: the plugins the check tools would load, from what the environment's
records declare (`_lib.installed`), and the locked packages whose plugins they do not tell
([software-engineering:DEC-016-technology-choices] point 3).
"""

from __future__ import annotations

import shlex
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import plain_toml, pytest_settings, tools
from _lib.answer import PYTHON
from _lib.locks import Pinned
from _lib.names import FormError, normal, required

#: The bundle's entry that reads the environment's records on the project's interpreter.
ENTRY = "installed"

PYTEST = "pytest"

#: The groups of entries whose plugins a check tool loads with no word from its settings, and
#: the tool. A tool that loads only what its settings name, such as mypy, has none.
GROUPS = {
    "pytest11": PYTEST,
    "flake8.extension": "flake8",
    "flake8.report": "flake8",
    "hypothesis": "hypothesis",
    "tox": "tox",
}


def installed(located: tools.Located, tree: Path) -> list[dict[str, Any]] | None:
    """The packages the environment holds, or None where there is no environment."""
    if located.python is None:
        return None
    printed: list[dict[str, Any]] = tools.run_python(located.python, tree, ENTRY, {})["packages"]
    return printed


def declared(packages: list[dict[str, Any]], tree: Path) -> list[dict[str, Any]]:
    """Each plugin of the point's form, the files Python runs at every start among them."""
    names = _named_by_pytest(tree)
    found: list[dict[str, Any]] = []
    for package in packages:
        name = normal(package["name"])
        for entry in package["entries"]:
            tool = GROUPS.get(entry["group"])
            if tool is not None:
                named = tool == PYTEST and (entry["name"] in names or name in names)
                found.append(_plugin(tool, entry["name"], name, named=named))
        found += [_plugin(PYTHON, file, name, named=False) for file in package["startup"] or []]
    return sorted(found, key=lambda p: (p["package"], p["tool"], p["plugin"]))


def _plugin(tool: str, plugin: str, package: str, *, named: bool) -> dict[str, Any]:
    return {"tool": tool, "plugin": plugin, "package": package, "named": named}


def _named_by_pytest(tree: Path) -> set[str]:
    """What pytest's settings name: each plugin `addopts` loads with `-p`, and each package
    `required_plugins` lists."""
    settings: Mapping[str, Any] = pytest_settings.read(tree) or {}
    given = settings.get("addopts")
    try:
        words = shlex.split(given) if isinstance(given, str) else plain_toml.split(given)
    except ValueError:
        words = []
    names = {after for word, after in zip(words, words[1:]) if word == "-p"}
    names |= {word[2:] for word in words if word.startswith("-p") and len(word) > 2}
    for requirement in plain_toml.split(settings.get("required_plugins")):
        try:
            names.add(normal(required(requirement)))
        except FormError:
            continue
    return names


def unknown(
    pinned: list[Pinned], packages: list[dict[str, Any]] | None
) -> list[dict[str, str | None]]:
    """Each locked package whose plugins the records do not tell, with why."""
    if packages is None:
        why = "there is no Python environment to read its record from"
        return [_unknown(p, why) for p in pinned]
    held: dict[tuple[str, str], bool] = {}
    for package in packages:
        key = normal(package["name"]), str(package["version"])
        held[key] = package["startup"] is not None
    found: list[dict[str, str | None]] = []
    for p in pinned:
        listed = held.get((p.package, p.version or ""))
        if listed is None:
            found.append(_unknown(p, "the environment does not hold it at its locked version"))
        elif not listed:
            found.append(_unknown(p, "its record in the environment lists no files"))
    return found


def _unknown(pinned: Pinned, why: str) -> dict[str, str | None]:
    return {"package": pinned.package, "version": pinned.version, "why": why}
