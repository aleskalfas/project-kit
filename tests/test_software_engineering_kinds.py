"""The declaration of kinds (#3971; ADR-116 points 1 and 2, software-engineering DEC-013
points 1 and 2).

- **The point**, `pkit::good-practice:kinds`, and its schema, whose enumeration is the one
  list of the kinds' names. software-engineering's default lists one page for each, and none
  for any other, so a kind is never named without a page.
- **project-kit's own declaration**: its code is a command-line tool over the files that make
  up `pkit`'s commands. Each command the components register is the kind's, and each file its
  patterns take, less its exclusions, is one of those or the backbone's own `pkit`. It is a web
  frontend over product-development's pages (#4233): their styles, scripts and markup, and the
  modules that write their markup, but none that only collects what a page shows.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit.command_runner import registered_commands
from tests.adopter_repo import MakeAdopterRepo
from tests.friction_documents import commit_install
from tests.in_process import REPO, load
from tests.software_engineering_practice_support import (
    DECLARED,
    GENERAL,
    KIND,
    KINDS,
    KINDS_FILE,
    PAGES,
    SE_REL,
    answer,
    binding,
)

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


def _tracked() -> list[str]:
    """The files of this checkout, those not yet committed among them."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\0")
    return [path for path in listed if path and (REPO / path).is_file()]


def _held(name: str) -> set[str]:
    """The files the declaration gives the kind `name`: none where it does not name it."""
    value = _yaml.load(OWN_DECLARATION.read_text(encoding="utf-8"))["value"]
    declared = value.get(name, {"covers": []})
    (practice,) = load("software-engineering", "practice")
    left_out = [practice.Exclusion(e["pattern"], e["reason"]) for e in declared.get("excludes", [])]
    kind = practice.Kind(name, tuple(declared["covers"]), tuple(left_out))
    return {path for path in _tracked() if kind.holds(path)}


def test_each_pattern_of_project_kit_s_declaration_takes_a_file() -> None:
    """So none, an exclusion's among them, outlives what it was written for."""
    value = _yaml.load(OWN_DECLARATION.read_text(encoding="utf-8"))["value"]
    assert _errors(value) == []
    (patterns,) = load("software-engineering", "patterns")
    tracked = _tracked()
    written = [
        pattern
        for declared in value.values()
        for pattern in (*declared["covers"], *(e["pattern"] for e in declared.get("excludes", [])))
    ]
    assert [p for p in written if not any(patterns.matches(path, p) for path in tracked)] == []


def test_project_kit_declares_the_files_that_make_up_its_commands_and_no_other() -> None:
    held = _held(KIND)
    registered = _registered()
    assert registered <= held
    assert held - registered == {".pkit/cli/pkit", ".pkit/cli/install-pkit.sh"}


FRONTEND = "web-frontend"
PRODUCT = ".pkit/capabilities/product-development"

#: An element as a module writes one: its end, its start with an attribute, or a page's first
#: line. A name in angle brackets, as a command's usage or a pattern's group has, is none.
_ELEMENT = re.compile(r"</[a-z][a-z0-9]*>|<[a-z][a-z0-9]*\s+[a-z:-]+=|<!doctype html>", re.I)

#: The modules that give a page its plain blocks and its words, as markup.
_GIVES_MARKUP = {"page_base", "page_text"}


def _writes_markup(source: str) -> bool:
    """Whether a module writes markup, as far as its text tells: it holds an element in a string
    that is no docstring, or imports what gives markup. One that only joins the markup of other
    modules is not told."""
    nodes = list(ast.walk(ast.parse(source)))
    # A string that stands as a statement of its own, as a docstring does, is no value.
    prose = {id(node.value) for node in nodes if isinstance(node, ast.Expr)}
    for node in nodes:
        if isinstance(node, ast.ImportFrom):
            named = {*(node.module or "").split("."), *(alias.name for alias in node.names)}
            if named & _GIVES_MARKUP:
                return True
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) not in prose and _ELEMENT.search(node.value):
                return True
    return False


def test_the_files_of_product_development_s_pages_are_a_frontend_s_and_no_other() -> None:
    """A new style, script, markup file or module that writes markup fails here until the
    declaration names it, and so does a module it names that writes none."""
    shipped = {Path(path) for path in _tracked() if path.startswith(f"{PRODUCT}/")}
    assert {path.stem for path in shipped} >= _GIVES_MARKUP
    in_a_page = {
        path.as_posix()
        for path in shipped
        if path.suffix in {".css", ".js", ".html"}
        or (path.suffix == ".py" and _writes_markup((REPO / path).read_text(encoding="utf-8")))
    }
    assert _held(FRONTEND) == in_a_page


def test_the_agents_get_the_frontend_s_page_for_a_page_s_files_and_not_for_a_collector(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """The answer they take, in a repository whose declaration is project-kit's own."""
    adopter = make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )
    adopter.commit("declare", {KINDS_FILE: OWN_DECLARATION.read_text(encoding="utf-8")})
    library = f"{PRODUCT}/scripts/_lib"
    of_a_page = [f"{library}/pages/explorer/page.css", f"{library}/pages/places/places_page.py"]
    collects = f"{library}/application/explorer/explorer_document.py"
    bound = binding(answer(adopter, "--commit", "HEAD", *of_a_page, collects))
    frontend_page = (f"{GENERAL}.{FRONTEND}", 2)
    assert [path for path, pages in bound.items() if frontend_page in pages] == of_a_page
