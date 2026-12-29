"""The `delegation` block's values and its faults (ADR-126 points 1 and 2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit.delegation import setting as ds
from project_kit.delegation.setting import Level, Stops

REPO = Path(__file__).resolve().parents[1]
SCHEMA: dict[str, Any] = json.loads(
    (REPO / ".pkit/schemas/backbone/config.schema.json").read_text(encoding="utf-8")
)

FULL = """\
delegation:
  level: land
  stops: off
  areas:
    payments: {paths: ["src/payments/**"], level: ask}
  tests: []
  packages:
    - {file: pyproject.toml, keys: [project.dependencies, "tool.*.names"]}
    - {file: uv.lock}
  declaration:
    delegate: project-manager
    merge-publishes: [VERSION]
    reviewers: {merge: [pm-reviewer]}
"""


def _parsed(text: str) -> dict[Any, Any]:
    loader: Any = YAML(typ="safe", pure=True)
    return loader.load(text)


def _read(text: str) -> tuple[ds.Setting, tuple[ds.Fault, ...]]:
    return ds.read_block(_parsed(text))


def test_the_block_gives_each_value_the_person_wrote() -> None:
    setting, faults = _read(FULL)
    assert faults == ()
    assert setting == ds.Setting(
        level=Level.LAND,
        stops=Stops.OFF,
        areas=(ds.Area("payments", ("src/payments/**",), Level.ASK),),
        tests=(),
        packages=(
            ds.PackageFile("pyproject.toml", ("project.dependencies", "tool.*.names")),
            ds.PackageFile("uv.lock"),
        ),
        declaration=ds.Declaration("project-manager", ("pm-reviewer",), ("VERSION",)),
    )


@pytest.mark.parametrize("text", ["name: x\n", "delegation: {}\n"])
def test_what_is_not_written_reads_ask_few_and_nothing_declared(text: str) -> None:
    setting, faults = _read(text)
    assert faults == ()
    assert (setting.level, setting.stops, setting.tests, setting.packages) == (
        Level.ASK,
        Stops.FEW,
        None,
        None,
    )
    assert setting.declaration == ds.Declaration(None, (), None)


def test_the_stops_at_full_are_not_read_as_unsaid() -> None:
    assert _read("delegation: {stops: full}\n")[0].stops is Stops.FULL


#: Each fault in the block, with where it lies.
FAULTS = {
    "delegation:\n": "/delegation",
    "delegation: land\n": "/delegation",
    "delegation: {levels: land}\n": "/delegation/levels",
    "delegation: {level: Land}\n": "/delegation/level",
    "delegation: {level: }\n": "/delegation/level",
    "delegation: {level: accept}\n": "/delegation/level",
    "delegation: {stops: false}\n": "/delegation/stops",
    "delegation: {areas: [a]}\n": "/delegation/areas",
    "delegation: {areas: {a: {paths: [x]}}}\n": "/delegation/areas/a",
    "delegation: {areas: {a: {level: ask}}}\n": "/delegation/areas/a",
    "delegation: {areas: {a: {level: ask, paths: []}}}\n": "/delegation/areas/a/paths",
    "delegation: {areas: {a/b: {level: no, paths: [x]}}}\n": "/delegation/areas/a~1b/level",
    "delegation: {areas: {a: {level: ask, paths: [/etc]}}}\n": "/delegation/areas/a/paths/0",
    "delegation: {tests: tests/**}\n": "/delegation/tests",
    "delegation: {tests: [../other/**]}\n": "/delegation/tests/0",
    "delegation: {tests: [a/../../b]}\n": "/delegation/tests/0",
    'delegation: {tests: [" "]}\n': "/delegation/tests/0",
    "delegation: {packages: {file: x}}\n": "/delegation/packages",
    "delegation: {packages: [{keys: [a]}]}\n": "/delegation/packages/0",
    "delegation: {packages: [{file: x, keys: []}]}\n": "/delegation/packages/0/keys",
    "delegation: {packages: [{file: x, keys: [a..b]}]}\n": "/delegation/packages/0/keys/0",
    "delegation: {declaration: {publishes: false}}\n": "/delegation/declaration/publishes",
    "delegation: {declaration: {delegate: The Manager}}\n": "/delegation/declaration/delegate",
    "delegation: {declaration: {merge-publishes: 0}}\n": "/delegation/declaration/merge-publishes",
    "delegation: {declaration: {merge-publishes: []}}\n": (
        "/delegation/declaration/merge-publishes"
    ),
    "delegation: {declaration: {reviewers: {land: [a]}}}\n": (
        "/delegation/declaration/reviewers/land"
    ),
    "delegation: {declaration: {reviewers: {merge: a}}}\n": (
        "/delegation/declaration/reviewers/merge"
    ),
    "delegation: {declaration: {reviewers: {merge: [person]}}}\n": (
        "/delegation/declaration/reviewers/merge/0"
    ),
}


@pytest.mark.parametrize("text", FAULTS)
def test_a_key_or_value_the_record_does_not_take_makes_the_whole_setting_read_ask(
    text: str,
) -> None:
    setting, faults = _read(text)
    assert [fault.pointer for fault in faults] == [FAULTS[text]]
    assert setting == ds.NOTHING_SET


def test_one_fault_beside_sound_values_leaves_none_of_them() -> None:
    setting, faults = _read(FULL.replace("stops: off", "stops: never"))
    assert [fault.pointer for fault in faults] == ["/delegation/stops"]
    assert setting == ds.NOTHING_SET


def test_the_level_accept_says_it_is_not_built_and_what_to_use() -> None:
    (fault,) = _read("delegation: {level: accept}\n")[1]
    assert "not built yet, use `land`" in fault.message


@pytest.mark.parametrize("text", [FULL, *FAULTS])
def test_the_schema_and_the_reading_take_the_same_blocks(text: str) -> None:
    """An editor and `pkit validate` read the schema, and every run reads the block: were
    the two to part, a block shown as sound would silently read ask."""
    sound = not list(Draft202012Validator(SCHEMA).iter_errors(_parsed(text)))
    assert sound is not bool(_read(text)[1])


@pytest.mark.parametrize(
    "key",
    ["delegaton", "Delegation", "de-le-gation", "delegate", "delegation-setting", "relegation"],
)
def test_a_key_near_enough_the_name_makes_the_setting_read_ask(key: str) -> None:
    setting, faults = _read(f"{key}: {{level: ask}}\n{FULL}")
    assert [fault.pointer for fault in faults] == [f"/{key}"]
    assert setting == ds.NOTHING_SET


def test_no_key_a_record_owns_is_near_the_name() -> None:
    assert [key for key in SCHEMA["properties"] if ds.is_near_miss(key)] == []


def test_a_path_takes_the_lowest_level_among_the_areas_that_match() -> None:
    setting, _faults = _read(
        "delegation:\n  level: answer\n  areas:\n"
        "    raised: {paths: [src], level: land}\n"
        "    held: {paths: ['src/pay/**'], level: ask}\n"
    )
    assert setting.level_of("docs/x.md") == (Level.ANSWER, None)
    assert setting.level_of("src/app.py") == (Level.LAND, "raised")
    assert setting.level_of("src/pay/x.py") == (Level.ASK, "held")
