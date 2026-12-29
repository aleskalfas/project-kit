"""The declaration of kinds (#3971; ADR-116 points 1 and 2, software-engineering DEC-013
points 1 and 2).

- **The point**, `pkit::good-practice:kinds`, and its schema, whose enumeration is the one
  list of the kinds' names. software-engineering's default lists one page for each, and none
  for any other, so a kind is never named without a page.
- **project-kit's own declaration**: its code is a command-line tool over the files that make
  up `pkit`'s commands. Each command the components register is the kind's, and each file its
  patterns take, less its exclusions, is one of those or the backbone's own `pkit`.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit.command_runner import registered_commands
from tests.in_process import REPO, load
from tests.software_engineering_practice_support import DECLARED, KIND, KINDS, PAGES, SE_REL

SE = REPO / SE_REL
OWN_DECLARATION = REPO / "tech-docs/pkit/fillers/pkit/good-practice/kinds.yaml"

_yaml = YAML(typ="safe")


def _points() -> dict[str, Any]:
    package = _yaml.load((SE / "package.yaml").read_text(encoding="utf-8"))
    return package["connections"]["extension-points"]["accepts"]


def _schema() -> dict[str, Any]:
    text = (SE / "schemas" / "good-practice-kinds.schema.json").read_text(encoding="utf-8")
    return json.loads(text)


def _errors(value: Any) -> list[Any]:
    schema = _schema()
    Draft202012Validator.check_schema(schema)
    return list(Draft202012Validator(schema).iter_errors(value))


def test_the_point_takes_one_value_and_ships_none() -> None:
    """With no default, a project with no file has no kind; under `fail`, a file that cannot
    be read is never taken for one that names none."""
    point = _points()[KINDS]
    assert {k: v for k, v in point.items() if k != "description"} == {
        "schema_version": 1,
        "schema": "good-practice-kinds.schema.json",
        "combination": "single",
        "inert": "fail",
    }


def test_each_kind_named_has_its_page_in_the_default_and_the_default_names_no_other() -> None:
    of_kinds = [entry for entry in _points()[PAGES]["default"]["value"] if "kind" in entry]
    named = [entry["kind"] for entry in of_kinds]
    assert sorted(named) == sorted(_schema()["$defs"]["kind"]["enum"])
    assert [entry["id"] for entry in of_kinds] == [f"software-engineering.{kind}" for kind in named]


@pytest.mark.parametrize("value", [{}, DECLARED, {KIND: {"covers": ["src/**"]}}])
def test_the_schema_admits_a_declaration(value: Any) -> None:
    assert _errors(value) == []


@pytest.mark.parametrize(
    "value",
    [
        [KIND],
        {"cli-tool": {"covers": ["src/**"]}},
        {KIND: {}},
        {KIND: {"covers": []}},
        {KIND: {"covers": ["/src/**"]}},
        {KIND: {"covers": ["src/**"], "exclude": []}},
        {KIND: {"covers": ["src/**"], "excludes": ["src/a.py"]}},
        {KIND: {"covers": ["src/**"], "excludes": [{"pattern": "src/a.py"}]}},
        {KIND: {"covers": ["src/**"], "excludes": [{"pattern": "src/a.py", "reason": " "}]}},
    ],
)
def test_the_schema_refuses_a_declaration_out_of_its_form(value: Any) -> None:
    assert _errors(value)


# --- project-kit's own declaration --------------------------------------------------------


def _registered() -> set[str]:
    """The script of each command a component this checkout ships registers."""
    return {
        command.script.relative_to(REPO).as_posix()
        for area in ("capabilities", "adapters")
        for package in (REPO / ".pkit" / area).glob("*/package.yaml")
        for command in registered_commands(package.parent).values()
    }


def test_project_kit_declares_the_files_that_make_up_its_commands_and_no_other() -> None:
    value = _yaml.load(OWN_DECLARATION.read_text(encoding="utf-8"))["value"]
    assert _errors(value) == []
    practice, patterns = load("software-engineering", "practice", "patterns")
    ((name, declared),) = value.items()
    left_out = [practice.Exclusion(e["pattern"], e["reason"]) for e in declared["excludes"]]
    kind = practice.Kind(name, tuple(declared["covers"]), tuple(left_out))
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\0")
    held = {path for path in tracked if path and kind.holds(path)}
    registered = _registered()
    assert registered <= held
    assert held - registered == {".pkit/cli/pkit", ".pkit/cli/install-pkit.sh"}
    # Each exclusion takes out a file, so none outlives what it was written for.
    assert all(any(patterns.matches(path, e.pattern) for path in tracked) for e in left_out)
