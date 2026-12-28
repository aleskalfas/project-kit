"""product-development's ids are never given again (DEC-002 point 6): `new-principle` gives the
larger of the number `numbering.yaml` keeps and the highest the files hold, plus one, so a number
survives its record's deletion, and a high-water file lost or merged by hand to a lower number gives
no number twice; and the ids' patterns are the schemas' own."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.product_development_world import (
    CAPABILITY,
    NUMBERING,
    PRINCIPLES,
    WORDS,
    World,
    set_up_once,
    world,
    write,
)

ORIGIN = "habits-lab"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return world(tmp_path, monkeypatch)


@set_up_once
def started(here: World, count: int) -> None:
    here.first_principle(ORIGIN)
    for _ in range(count - 1):
        done = here.run("new_principle", *WORDS)
        assert done.code == 0, done.err


def next_id(here: World) -> str:
    done = here.run("new_principle", *WORDS)
    assert done.code == 0, done.err
    return done.out.split("`")[1]


def test_a_deleted_principles_number_is_never_given_again(here: World) -> None:
    started(here, 3)
    (here.root / f"{PRINCIPLES}/{ORIGIN}--pri-003.yaml").unlink()
    assert next_id(here) == f"{ORIGIN}--pri-004"
    assert here.read(NUMBERING)["highest"] == {f"{ORIGIN}--pri": 4}


def test_a_lost_high_water_file_gives_one_past_the_highest_the_files_hold(here: World) -> None:
    started(here, 3)
    (here.root / NUMBERING).unlink()
    assert next_id(here) == f"{ORIGIN}--pri-004"
    assert here.read(NUMBERING)["highest"] == {f"{ORIGIN}--pri": 4}


def test_a_high_water_file_merged_by_hand_to_a_lower_number_gives_no_number_twice(
    here: World,
) -> None:
    started(here, 3)
    write(
        here.root,
        NUMBERING,
        {
            "pkit_schema": "product-development:numbering",
            "schema_version": 1,
            "highest": {f"{ORIGIN}--pri": 1, "other-lab--pri": 5},
        },
    )
    assert next_id(here) == f"{ORIGIN}--pri-004"
    assert here.read(NUMBERING)["highest"] == {f"{ORIGIN}--pri": 4, "other-lab--pri": 5}


def test_a_high_water_file_above_the_files_is_kept_to(here: World) -> None:
    started(here, 1)
    write(
        here.root,
        NUMBERING,
        {
            "pkit_schema": "product-development:numbering",
            "schema_version": 1,
            "highest": {f"{ORIGIN}--pri": 41},
        },
    )
    assert next_id(here) == f"{ORIGIN}--pri-042"


def test_the_high_water_file_holds_one_line_for_each_numbering(here: World) -> None:
    started(here, 2)
    lines = (here.root / NUMBERING).read_text(encoding="utf-8").splitlines()
    assert lines == [
        "pkit_schema: product-development:numbering",
        "schema_version: 1",
        "highest:",
        f"  {ORIGIN}--pri: 2",
    ]


def test_the_ids_patterns_are_the_schemas_own() -> None:
    from tests.product_development_world import LIB

    ids = LIB["ids"]
    shapes = json.loads(
        (CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    )
    defs = shapes["$defs"]
    assert defs["segment"]["pattern"] == f"^{ids.SEGMENT}$(?!\\n)"
    assert (
        defs["principle-id"]["pattern"]
        == f"^{ids.SEGMENT}--{ids.PRINCIPLE_KIND}-[0-9]{{{ids.DIGITS},}}$(?!\\n)"
    )
    assert defs["study-slug"]["pattern"] == f"^{ids.SLUG}$(?!\\n)"
    assert defs["picture-code"]["pattern"] == f"^{ids.PICTURE_CODE}$(?!\\n)"
    report = defs["research-report-id"]["pattern"].removesuffix("$(?!\\n)")
    assert defs["field-picture-id"]["pattern"] == f"{report}--{ids.PICTURE_CODE}$(?!\\n)"
    number = f"[0-9]{{{ids.DIGITS},}}"
    place = f"^{ids.SEGMENT}--{ids.FIELD_PLACE_KIND}-{number}-{ids.SEGMENT}"
    assert defs.get("field-place-id", {}).get("pattern") == f"{place}$(?!\\n)"
    used = f"{place}--{ids.USED_THING_KIND}-{number}$(?!\\n)"
    assert defs.get("used-thing-id", {}).get("pattern") == used
    model = f"^{ids.SEGMENT}--{ids.MODEL_KIND}-{number}-{ids.SEGMENT}$(?!\\n)"
    assert defs.get("model-id", {}).get("pattern") == model
    models = f"^{ids.SEGMENT}--{ids.FIELD_MODELS_NAMESPACE}$(?!\\n)"
    assert defs.get("field-models-id", {}).get("pattern") == models


@pytest.mark.parametrize(
    ("definition", "kind"),
    [
        ("factor-id", "FACTOR_KIND"),
        ("principle-use-id", "PRINCIPLE_USE_KIND"),
        ("choice-id", "CHOICE_KIND"),
        ("research-note-id", "NOTE_KIND"),
    ],
)
def test_a_products_numbered_ids_patterns_are_the_schemas_own(definition: str, kind: str) -> None:
    from tests.product_development_world import LIB

    ids = LIB["ids"]
    shapes = json.loads(
        (CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    )
    assert (
        shapes["$defs"].get(definition, {}).get("pattern")
        == f"^{ids.SEGMENT}--{getattr(ids, kind, kind)}-[0-9]{{{ids.DIGITS},}}$(?!\\n)"
    )
