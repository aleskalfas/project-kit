"""The command's interpreter: the packages a project's files declare, each with what it is
declared for ([software-engineering:DEC-016-technology-choices] points 1 and 3): in a
`pyproject.toml`, by the standard tables and those of uv, Poetry and PDM, and in the block a
script names its own packages in (PEP 723).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import tables
from _lib.names import FormError, normal, required

#: The file a project declares its packages in.
PROJECT = "pyproject.toml"

#: What a package is declared for, as the point's schema names it.
CODE = "code"
CHECKS = "checks"
BUILD = "build"
SCRIPT = "script"

#: The words by which an extra is customarily named that serves the project's development. Any
#: other extra is one the project's users install, so its packages serve the project's code.
_DEVELOPMENT = frozenset(
    [
        "check",
        "checks",
        "ci",
        "dev",
        "develop",
        "development",
        "lint",
        "linting",
        "qa",
        "test",
        "testing",
        "tests",
        "typecheck",
        "types",
        "typing",
    ]
)

#: The block in which a script names its own packages, as PEP 723 gives its pattern.
_SCRIPT_BLOCK = re.compile(r"^# /// script$\s(?P<content>(?:^#(?:| .*)$\s)+)^# ///$", re.MULTILINE)


@dataclass(frozen=True)
class Declared:
    """One package a file declares: its name as the file writes it, what for, and what the
    file asks for. One that is `keyed` stands in a table of Poetry's, by its name."""

    name: str
    purpose: str
    requirement: str
    keyed: bool = False

    @property
    def package(self) -> str:
        return normal(self.name)


def by_project(document: Mapping[str, Any]) -> list[Declared]:
    """The packages a `pyproject.toml` declares, once for each purpose and requirement, less
    the project itself, which one of its groups may name."""
    own = {normal(name) for name in _own_names(document)}
    found = dict.fromkeys([*_standard(document), *_of_managers(document)])
    return [d for d in found if d.package not in own]


def _own_names(document: Mapping[str, Any]) -> Iterator[str]:
    for keys in (("project",), ("tool", "poetry")):
        name = tables.optional_text(tables.table(document, *keys), "name")
        if name:
            yield name


def _standard(document: Mapping[str, Any]) -> Iterator[Declared]:
    project = tables.table(document, "project")
    yield from _all(tables.items(project, "dependencies"), CODE)
    extras = tables.table(project, "optional-dependencies")
    for extra in extras:
        development = _DEVELOPMENT.intersection(normal(extra).split("-"))
        yield from _all(tables.items(extras, extra), CHECKS if development else CODE)
    yield from _all(tables.items(tables.table(document, "build-system"), "requires"), BUILD)
    groups = tables.table(document, "dependency-groups")
    for group in groups:
        # A group may include another, whose packages that group's own list gives.
        named = [i for i in tables.items(groups, group) if not _includes(i)]
        yield from _all(named, CHECKS)


def _includes(item: object) -> bool:
    return isinstance(item, Mapping) and set(item) == {"include-group"}


def _of_managers(document: Mapping[str, Any]) -> Iterator[Declared]:
    tool = tables.table(document, "tool")
    yield from _all(tables.items(tables.table(tool, "uv"), "dev-dependencies"), CHECKS)
    of_pdm = tables.table(tool, "pdm", "dev-dependencies")
    for group in of_pdm:
        yield from _all(tables.items(of_pdm, group), CHECKS)
    for held, purpose in poetry_tables(document):
        yield from _keys(held, purpose)


def poetry_tables(document: Mapping[str, Any]) -> Iterator[tuple[Mapping[str, Any], str]]:
    """Each table in which Poetry keys packages by their names, with what they are for."""
    poetry = tables.table(document, "tool", "poetry")
    yield tables.table(poetry, "dependencies"), CODE
    yield tables.table(poetry, "dev-dependencies"), CHECKS
    groups = tables.table(poetry, "group")
    for group in groups:
        yield tables.table(groups, group, "dependencies"), CHECKS


def _all(requirements: list[Any], purpose: str) -> Iterator[Declared]:
    for requirement in requirements:
        if not isinstance(requirement, str):
            raise FormError(f"it asks for a package as {requirement!r}")
        yield Declared(required(requirement), purpose, requirement)


def _keys(named: Mapping[str, Any], purpose: str) -> Iterator[Declared]:
    """Poetry's form: a table keyed by the package's name, and `python` for the language."""
    for name in named:
        if normal(name) != "python":
            asked = json.dumps(named[name], sort_keys=True, default=str)
            yield Declared(name, purpose, f"{name} = {asked}", keyed=True)


def gaps(document: Mapping[str, Any]) -> list[str]:
    """Why a `pyproject.toml` may name packages `by_project` does not give, for each place."""
    found: list[str] = []
    dynamic = tables.items(tables.table(document, "project"), "dynamic")
    for key in ("dependencies", "optional-dependencies"):
        if key in dynamic:
            found.append(f"its `{key}` are dynamic, so its build gives them and it does not")
    environments = tables.table(document, "tool", "hatch", "envs")
    if any(
        key in tables.table(environments, name)
        for name in environments
        for key in ("dependencies", "extra-dependencies")
    ):
        found.append("it names packages for Hatch's environments, which this command does not read")
    return found


def script_block(text: str) -> str | None:
    """The TOML of the block in which a script names its own packages, or None."""
    block = _SCRIPT_BLOCK.search(text)
    if block is None:
        return None
    lines = block.group("content").splitlines()
    return "\n".join(line[2:] if line.startswith("# ") else line[1:] for line in lines)


def by_script(document: Mapping[str, Any]) -> list[Declared]:
    """The packages a script's block declares."""
    return list(dict.fromkeys(_all(tables.items(document, "dependencies"), SCRIPT)))
