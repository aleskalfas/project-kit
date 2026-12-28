"""lean-business's hand-off (lean-business DEC-007): `pkit lean hand-off <variant>` writes a
numbered, versioned specification of a variant into a folder, records each version beside
its canvas as the person's act, and the status says when the variant has moved on since.

Each runs in this process on a copy of the fixture idea (`tests/lean_business_world.py`),
with the evidence capability's schemas beside the capability's, so an idea's research folder
reads as it does where both are installed."""

from __future__ import annotations

import json
import os
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests import lean_business_world as lb
from tests.in_process import CAPABILITIES, route_pkit

DAY = date(2027, 3, 1)
LATER = date(2027, 9, 1)
VARIANT = "meal-plan--direct"
FOLDER = f"handoff/{VARIANT}"
RECORDS = f"{lb.IDEA}/variants/direct/hand-offs"
RESEARCH = f"{lb.IDEA}/research"
NOTE = f"{RESEARCH}/meal-kit-prices.yaml"
EVIDENCE = f"{RESEARCH}/evidence.yaml"
URL = "https://example.com/prices"
EXCERPT = "Two people, three meals: 59.90 EUR a week. <script>alert(1)</script>"

handoff_files = lb.LIB["handoff_files"]


def _write_yaml(root: Path, rel: str, data: Any) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        YAML().dump(data, out)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> lb.World:
    """The fixture idea on `DAY`, the evidence capability's schemas installed, a research note
    citing one record, and the location recorded, as a research folder's opening records it."""
    root = lb.project(tmp_path)
    shutil.copytree(
        CAPABILITIES / "evidence/schemas",
        root / ".pkit/capabilities/evidence/schemas",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    _write_yaml(
        root,
        EVIDENCE,
        {
            "schema_version": 1,
            "records": [
                {
                    "id": "kit-box-price",
                    "source_url": URL,
                    "fetched_at": "2027-02-28",
                    "excerpt": EXCERPT,
                }
            ],
        },
    )
    _write_yaml(
        root,
        NOTE,
        {
            "pkit_schema": "lean-business:research-note",
            "schema_version": 1,
            "id": "meal-plan--meal-kit-prices",
            "question": "What do meal kits charge households each month today?",
            "findings": "A meal kit for two costs about 60 EUR a week [ev:kit-box-price].\n",
            "when": "2027-02-28",
        },
    )
    _write_yaml(
        root,
        lb.CONFIG,
        {"pkit_schema": "lean-business:config", "schema_version": 1, "location": "lean-business"},
    )
    pkit = route_pkit(monkeypatch, lb.backbone)
    return lb.World(root, lb.InProcessEngine(root, DAY), pkit)


def hand_off(world: lb.World, *argv: str) -> lb.Run:
    return world.run("hand_off", VARIANT, *argv, "--person-decided")


def spec(world: lb.World, version: int = 1, folder: str = FOLDER) -> dict[str, Any]:
    name = f"{VARIANT}--v{version:03d}.json"
    return json.loads((world.root / folder / name).read_text(encoding="utf-8"))


def text(world: lb.World, suffix: str, version: int = 1, folder: str = FOLDER) -> str:
    return (world.root / folder / f"{VARIANT}--v{version:03d}{suffix}").read_text(encoding="utf-8")


def listed(world: lb.World, folder: str) -> list[str]:
    return sorted(path.name for path in (world.root / folder).iterdir())


def add_entry(world: lb.World, words: str) -> None:
    done = world.run("add_entry", VARIANT, "channels", words, "--kind", "early")
    assert done.code == 0, done.err


# --- the command's files --------------------------------------------------------------------


def test_a_hand_off_writes_three_named_files_into_the_default_folder_and_records_it(
    world: lb.World,
) -> None:
    done = hand_off(world)
    assert done.code == 0, done.err
    assert listed(world, FOLDER) == [
        f"{VARIANT}--v001.html",
        f"{VARIANT}--v001.json",
        f"{VARIANT}--v001.md",
    ]
    record = world.read(f"{RECORDS}/{VARIANT}--v001.yaml")
    assert record["pkit_schema"] == "lean-business:hand-off"
    assert record["by"] == lb.PERSON
    assert record["when"] == DAY
    assert record["folder"] == FOLDER
    assert record["fingerprint"] == spec(world)["fingerprint"]
    assert "as public as this repository" in done.out


def test_off_a_terminal_without_the_persons_word_nothing_is_written(world: lb.World) -> None:
    before = lb.snapshot(world.root)
    done = world.run("hand_off", VARIANT)
    assert done.code == 3
    assert "Hand `meal-plan--direct` over as version 1" in done.out
    assert lb.snapshot(world.root) == before


def test_to_names_another_folder_inside_the_repository(world: lb.World) -> None:
    done = hand_off(world, "--to", "build/specs")
    assert done.code == 0, done.err
    assert spec(world, folder="build/specs")["variant"] == VARIANT
    assert world.read(f"{RECORDS}/{VARIANT}--v001.yaml")["folder"] == "build/specs"
    assert not (world.root / "handoff").exists()


# --- versions ---------------------------------------------------------------------------------


def test_each_hand_off_is_the_next_version_and_the_folder_holds_the_latest_only(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    (world.root / FOLDER / "notes.txt").write_text("the builder's own\n", encoding="utf-8")
    add_entry(world, "Parents' forums")
    world.engine.on = LATER
    done = hand_off(world)
    assert done.code == 0, done.err
    assert listed(world, FOLDER) == [
        f"{VARIANT}--v002.html",
        f"{VARIANT}--v002.json",
        f"{VARIANT}--v002.md",
        "notes.txt",
    ]
    assert sorted(path.name for path in (world.root / RECORDS).iterdir()) == [
        f"{VARIANT}--v001.yaml",
        f"{VARIANT}--v002.yaml",
    ]
    heading = f"version 2, handed over {LATER} by {lb.PERSON}"
    assert text(world, ".md", 2).splitlines()[0] == f"# `{VARIANT}`: {heading}"
    assert f"<h1>{VARIANT}: {heading}</h1>" in text(world, ".html", 2)
    document = spec(world, 2)
    assert document["version"] == 2
    assert document["handed_over"] == {"day": str(LATER), "by": lb.PERSON}


def test_each_specification_lists_what_changed_since_the_version_the_folder_held(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    assert spec(world)["changes"] == {"first": True, "since": None, "items": None, "why": None}
    add_entry(world, "Parents' forums")
    assert world.run("rank", VARIANT, "pays-monthly", "--person-decided").code == 0
    assert hand_off(world).code == 0
    changes = spec(world, 2)["changes"]
    assert changes["since"] == 1
    items = {(item["kind"], item["id"]): item for item in changes["items"]}
    assert items[("entry", "meal-plan--direct--parents-forums")]["change"] == "added"
    assert items[("assumption", "meal-plan--direct--pays-monthly")] == {
        "kind": "assumption",
        "id": "meal-plan--direct--pays-monthly",
        "change": "moved",
        "rank": {"from": 2, "to": 1},
    }
    assert "added: the canvas entry `meal-plan--direct--parents-forums`" in text(world, ".md", 2)


def test_the_changes_cannot_be_listed_where_the_folder_held_no_specification(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    shutil.rmtree(world.root / FOLDER)
    add_entry(world, "Parents' forums")
    assert hand_off(world).code == 0
    changes = spec(world, 2)["changes"]
    assert changes["items"] is None
    assert "no specification" in changes["why"]
    assert "The changes cannot be listed" in text(world, ".md", 2)


def test_the_changes_cannot_be_listed_from_a_specification_of_an_unknown_schema_version(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    held = world.root / FOLDER / f"{VARIANT}--v001.json"
    document = json.loads(held.read_text(encoding="utf-8"))
    held.write_text(json.dumps({**document, "schema_version": 99}), encoding="utf-8")
    add_entry(world, "Parents' forums")
    assert hand_off(world).code == 0
    assert "`schema_version`" in spec(world, 2)["changes"]["why"]


# --- nothing new, nothing written -------------------------------------------------------------


def test_a_current_version_writes_nothing_and_records_nothing(world: lb.World) -> None:
    assert hand_off(world).code == 0
    before = lb.snapshot(world.root)
    done = hand_off(world)
    assert done.code == 0, done.err
    assert "is current" in done.out
    assert lb.snapshot(world.root) == before


def test_a_hand_edited_folder_is_written_again_under_the_same_version(world: lb.World) -> None:
    assert hand_off(world).code == 0
    written = text(world, ".md")
    (world.root / FOLDER / f"{VARIANT}--v001.md").write_text("edited\n", encoding="utf-8")
    (world.root / FOLDER / f"{VARIANT}--v001.html").unlink()
    done = world.run("hand_off", VARIANT)
    assert done.code == 0, done.err
    assert text(world, ".md") == written
    assert (world.root / FOLDER / f"{VARIANT}--v001.html").is_file()
    assert sorted(path.name for path in (world.root / RECORDS).iterdir()) == [
        f"{VARIANT}--v001.yaml"
    ]


# --- what the specification holds -------------------------------------------------------------


def test_the_specification_holds_what_the_method_learned_about_the_variant(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    held = spec(world)["specification"]
    assert held["variant"]["state"] == "shortlisted"
    assert held["goal"] == {"revenue": 1000000, "per": "year", "currency": "EUR", "years": 3}
    assert held["canvas"]["boxes"]["problem"][0]["alternatives"] == [
        "meal-plan--direct--paper-lists"
    ]
    assert [v["step"] for v in held["verdicts"]] == ["desirability", "viability", "feasibility"]
    assert held["verdicts"][1]["note"].startswith("Two years at eight a month")
    assert [(a["id"], a["rank"], a["outcome"], a["tested_by"]) for a in held["assumptions"]] == [
        ("meal-plan--direct--planning-takes-long", 1, "supported", ["meal-plan--first-interviews"]),
        ("meal-plan--direct--pays-monthly", 2, "supported", ["meal-plan--landing-page"]),
    ]
    decided = {e["id"]: e["decision"]["next"] for e in held["experiments"]}
    assert decided == {
        "meal-plan--first-interviews": "double-down",
        "meal-plan--landing-page": "double-down",
    }
    assert held["cycles"][0]["review"]["decision"] == "persevere"
    [note] = held["research"]
    assert note["sources"] == [
        {"id": "kit-box-price", "source_url": URL, "fetched_at": "2027-02-28", "excerpt": EXCERPT}
    ]
    assert held["unproven"] == []
    assert "Lean Canvas" in held["credit"]
    for key in ("state", "time_box", "window"):
        assert all(key not in e or key == "window" for e in held["experiments"])
    assert "counted" not in held["cycles"][0]["window"]


def test_the_check_findings_and_what_is_unproven_are_in_it(world: lb.World) -> None:
    done = world.run(
        "add_assumption",
        VARIANT,
        "Parents hear of it in their groups",
        "--kind",
        "desirability",
        "--entry",
        "parent-groups",
    )
    assert done.code == 0, done.err
    world.edit(lb.DIRECT, lambda data: data["boxes"]["problem"][0].pop("alternatives"))
    assert hand_off(world).code == 0
    held = spec(world)["specification"]
    added = held["assumptions"][-1]["id"]
    assert added.startswith("meal-plan--direct--parents-hear")
    assert held["unproven"] == [added]
    assert any(f["label"] == "link" for f in held["findings"])


def test_nothing_in_it_is_read_against_today(world: lb.World) -> None:
    assert hand_off(world).code == 0
    world.engine.on = LATER
    done = world.run("status", "meal-plan")
    assert done.code == 0, done.err
    assert f"hand-off version 1 of {DAY} matches what would be handed over now" in done.out


def test_a_draft_waiting_on_an_estimate_withholds_its_bar_its_estimates_and_the_research(
    world: lb.World,
) -> None:
    for argv in (
        (
            "new_experiment",
            "meal-plan--recipes",
            "--kind",
            "generative",
            "--assumption",
            "meal-plan--direct--planning-takes-long",
            "--author",
            lb.PERSON,
            "--author",
            "B. Partner",
        ),
        (
            "draft_experiment",
            "meal-plan--recipes",
            "--learn",
            "Which recipes households keep",
            "--stopping-rule",
            "Ten interviews",
            "--fit",
            "6/interviews that name a recipe",
        ),
        ("record_estimate", "meal-plan--recipes", "5", "--person-decided"),
    ):
        done = world.run(*argv)
        assert done.code == 0, done.err
    assert hand_off(world).code == 0
    held = spec(world)["specification"]
    draft = next(e for e in held["experiments"] if e["id"] == "meal-plan--recipes")
    assert draft["withheld"] is True
    assert draft["expected"] is None
    assert "fit" not in draft["fields"] and "estimates" not in draft["fields"]
    assert held["research"][0]["findings"] is None
    assert held["research"][0]["sources"] == []
    assert "60 EUR" not in text(world, ".md") and "60 EUR" not in text(world, ".html")


# --- the status --------------------------------------------------------------------------------


def test_the_status_says_when_the_variant_has_moved_on_since_its_hand_off(
    world: lb.World,
) -> None:
    assert hand_off(world).code == 0
    add_entry(world, "Parents' forums")
    done = world.run("status", "meal-plan")
    line = next(line for line in done.out.splitlines() if line.startswith(f"    {VARIANT}:"))
    assert line.endswith(f"hand-off version 1 of {DAY} differs from what would be handed over now")
    document = json.loads(world.run("status", "meal-plan", "--json").out)
    variant = next(v for v in document["ideas"][0]["variants"] if v["id"] == VARIANT)
    assert variant["hand_offs"]["differs"] is True
    assert variant["hand_offs"]["versions"] == [
        {"version": 1, "by": lb.PERSON, "when": str(DAY), "folder": FOLDER}
    ]
    assert not any(
        w["subject"] == VARIANT and "hand" in w["what"] for w in document["ideas"][0]["waiting"]
    )


def test_the_status_names_a_release_that_changed_what_the_specification_covers(
    world: lb.World, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert hand_off(world).code == 0
    held = lb.SCRIPT["status"].specification
    monkeypatch.setattr(held, "FORM", held.FORM + 1)
    done = world.run("status", "meal-plan")
    assert "since a release changed what the specification covers" in done.out


def test_a_hand_off_is_the_persons_last_act(world: lb.World) -> None:
    assert hand_off(world).code == 0
    done = world.run("status", "meal-plan")
    assert f"last act: on {DAY}, hand-off version 1 of `{VARIANT}`" in done.out


# --- the folder's refusals ---------------------------------------------------------------------


def _other_capability(world: lb.World) -> None:
    config = world.root / ".pkit/capabilities/visual-communication/project/config.yaml"
    config.parent.mkdir(parents=True)
    config.write_text("location: visual\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("folder", "why"),
    [
        ("../outside", "outside the repository"),
        ("/tmp/specs", "absolute"),
        ("lean-business/specs", "the ideas' location"),
        (".pkit/specs", "`.pkit/`"),
        (".hidden/specs", "hidden"),
        ("docs/specs", "documentation root"),
        ("visual/specs", "visual-communication"),
    ],
)
def test_a_folder_off_the_projects_own_ground_is_refused(
    world: lb.World, folder: str, why: str
) -> None:
    _other_capability(world)
    before = lb.snapshot(world.root)
    done = hand_off(world, "--to", folder)
    assert done.code == 1
    assert why in done.err
    assert lb.snapshot(world.root) == before


def test_a_folder_reached_through_a_link_is_refused(world: lb.World, tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, world.root / "linked")
    done = hand_off(world, "--to", "linked/specs")
    assert done.code == 1
    assert "link" in done.err
    assert list(elsewhere.iterdir()) == []


def test_a_folder_holding_another_variants_specification_is_refused(world: lb.World) -> None:
    assert hand_off(world).code == 0
    done = world.run("hand_off", "meal-plan--two-sided", "--to", FOLDER, "--person-decided")
    assert done.code == 1
    assert f"the specification of `{VARIANT}`" in done.err


def test_a_folder_holding_files_and_no_specification_is_refused(world: lb.World) -> None:
    (world.root / "build").mkdir()
    (world.root / "build/README.md").write_text("a build's own\n", encoding="utf-8")
    done = hand_off(world, "--to", "build")
    assert done.code == 1
    assert "holds files and no specification" in done.err


def test_a_shelved_variant_draws_a_warning_and_is_handed_over(world: lb.World) -> None:
    done = world.run("hand_off", "meal-plan--two-sided", "--person-decided")
    assert done.code == 0, done.err
    assert "warning: `meal-plan--two-sided` is shelved" in done.out


def test_a_variant_whose_canvas_breaks_its_schema_is_refused(world: lb.World) -> None:
    world.edit(lb.DIRECT, lambda data: data.update(archetype="unknown"))
    done = hand_off(world)
    assert done.code == 1
    assert "cannot be read as their schemas describe" in done.err


# --- the files' forms -------------------------------------------------------------------------


def test_the_page_loads_no_outside_resource_and_escapes_web_text(world: lb.World) -> None:
    assert hand_off(world).code == 0
    page = text(world, ".html")
    for loads in ("<script", "<link", "<img", "src=", "@import", "url("):
        assert loads not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert f'<a href="{URL}"' in page
    assert "default-src 'none'" in page


def test_no_schema_of_the_capability_binds_to_the_json_file(world: lb.World) -> None:
    assert hand_off(world).code == 0
    document = spec(world)
    assert "pkit_schema" not in document
    assert document["capability"] == "lean-business"
    assert document["kind"] == "hand-off-specification"
    assert document["schema_version"] == 1
    assert document["fingerprint"]["form"] == lb.SCRIPT["hand_off"].specification.FORM
    done = world.run("status", "meal-plan")
    assert done.code == 0
    checks = lb.LIB["writes"].checks.check(world.root)
    assert [f for f in checks.findings if f.severity == "error"] == []


def test_the_check_finds_a_hand_offs_record_named_otherwise_astray(world: lb.World) -> None:
    assert hand_off(world).code == 0
    shutil.copy(
        world.root / RECORDS / f"{VARIANT}--v001.yaml", world.root / RECORDS / f"{VARIANT}--v1.yaml"
    )
    found = lb.LIB["writes"].checks.check(world.root).findings
    assert [(f.location, f.label) for f in found if f.severity == "error"] == [
        (f"{RECORDS}/{VARIANT}--v1.yaml", "layout")
    ]
