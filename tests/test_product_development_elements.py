"""product-development's element tree (DEC-007 point 3): an element written, changed, renamed,
moved, marked and retired only on the person's word, several on one; its id read by
its number, a rename changing its file, its file's name and every data file that refers to it, all
or none, and no fingerprint; its history keeping what stood before each change, with why, who and
the moment; a move to product clearing what it stood for; the tree refusing a cycle and ignoring the
mark; the elements a shaping point or a product choice names; `show` and `status`; a split's copy of
them (DEC-006 point 6); and the check's findings."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import (
    DECIDED,
    FACTOR,
    PERSON,
    PRINCIPLE,
    PRODUCT,
    World,
    check_findings,
    kept,
    ok,
    set_up_once,
    snapshot,
    write,
)

WHY = ("--why", "The field says it so.")
VAN = f"{PRODUCT}--el-001-repair-van"
DRAWER = f"{PRODUCT}--el-002-spares-drawer"
RIDER = f"{PRODUCT}--el-003-stranded-rider"
PHONE = f"{PRODUCT}--el-004-rider-phone"
SCREEN = f"{PRODUCT}--el-005-booking-screen"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    pd.with_factor(world)
    return world


@pytest.fixture
def tree(here: World) -> World:
    """A van holding a drawer, and a rider holding a phone that stands for a factor and holds the
    booking screen, a product element inside a scene element."""
    with_a_tree(here)
    return here


@set_up_once
def with_a_tree(here: World) -> None:
    element(here, "repair-van", "product", "Brings the mechanic")
    element(here, "spares-drawer", "product", "Holds the parts", "--container", VAN)
    element(here, "stranded-rider", "scene", "Needs a repair")
    element(here, "rider-phone", "scene", "Shows it", "--container", RIDER, "--stands-for", FACTOR)
    element(here, "booking-screen", "product", "Books a mechanic", "--container", PHONE)


def element(
    here: World, name: str, mark: str, purpose: str, *more: str, product: str = PRODUCT
) -> str:
    """Write an element of `product` on the person's word; its id."""
    argv = ("--name", name, "--mark", mark, "--purpose", purpose, *more, DECIDED)
    out = ok(here, "element_new", product, *argv)
    found = re.search(r"Wrote the element `([^`]+)`", out)
    assert found is not None, out
    return found[1]


def file_of(record_id: str) -> str:
    return f"{pd.LOCATION}/products/{record_id.split('--', 1)[0]}/{record_id}.yaml"


def data_of(here: World, record_id: str) -> Any:
    return kept(here, file_of(record_id))


def point(here: World, slug: str, *more: str) -> str:
    question = ("--slug", slug, "--question", f"What of {slug}?")
    out = ok(here, "shaping_point_new", PRODUCT, *question, *more, DECIDED)
    return out.split("`")[1]


def refused(here: World, command: str, *argv: str) -> str:
    """The refusal of a command that must write nothing."""
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == 1, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.err


def errors(here: World) -> list[tuple[str, str]]:
    return [
        (f.label, f.location)
        for f in pd.LIB["checks"].check(here.root).findings
        if f.severity == "error"
    ]


def unresolved(here: World) -> list[str]:
    """What the backbone's data validation finds wrong in the location."""
    found = pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION)
    return [f.message for f in found if f.severity == "error"]


def fingerprint(here: World, element_id: str) -> Any:
    """The element's two fingerprints, of its words and of its place."""
    taken = pd.LIB["fingerprint"].of_record
    data = data_of(here, element_id)
    return taken("element-words", data), taken("element-place", data)


# --- written on the person's word ----------------------------------------------------------------


def test_an_element_is_written_only_on_the_persons_yes_to_its_words(here: World) -> None:
    argv = ("--name", "arrival-notice", "--mark", "product", "--purpose", "Says who has come")
    argv = (*argv, "--how-it-works", "Sounds once")
    before = snapshot(here.root)
    asked = here.run("element_new", PRODUCT, *argv)
    assert asked.code == 3
    assert "Says who has come" in asked.out and "Sounds once" in asked.out
    assert snapshot(here.root) == before

    done = here.run("element_new", PRODUCT, *argv, terminal=True, answers=[True])

    assert done.code == 0, done.err
    data = data_of(here, f"{PRODUCT}--el-001-arrival-notice")
    assert (data["mark"], data["purpose"]) == ("product", "Says who has come")
    assert data["how-it-works"] == "Sounds once"
    assert not {"container", "stands-for", "history"} & set(data)
    [active] = data["states"]
    assert (active["state"], active["by"]) == ("active", PERSON)
    assert re.fullmatch(r"2026-12-11T09:00:\d\d\+01:00", active["at"])


@pytest.mark.parametrize(
    ("command", "argv"),
    [
        ("element_new_scene", (PRODUCT, "--element", "wet-street", "Sets the moment")),
        ("element_new_together", (PRODUCT, "--element", "tool-wall", "product", "Holds tools")),
        ("element_change", (VAN, "--purpose", "Carries the mechanic", *WHY)),
        ("element_rename", (VAN, "--name", "workshop-van", *WHY)),
        ("element_move", (DRAWER, "--no-container", *WHY)),
        ("element_mark", (VAN, "scene", *WHY)),
        ("element_retire", (VAN, *WHY)),
    ],
)
def test_each_change_to_the_tree_waits_for_the_persons_word(
    tree: World, command: str, argv: tuple[str, ...]
) -> None:
    before = snapshot(tree.root)

    done = tree.run(command, *argv)

    assert done.code == 3, done.err
    assert "the person's word is needed" in done.err
    assert snapshot(tree.root) == before


def test_several_scene_elements_are_written_on_one_yes(here: World) -> None:
    argv = ("--element", "stranded-rider", "Needs a repair", "--element", "wet-street", "Is where")

    done = here.run("element_new_scene", PRODUCT, *argv, terminal=True, answers=[True])

    assert done.code == 0, done.err
    assert len(done.asked) == 1
    assert "Needs a repair" in done.asked[0] and "Is where" in done.asked[0]
    for name, purpose in (("001-stranded-rider", "Needs a repair"), ("002-wet-street", "Is where")):
        data = data_of(here, f"{PRODUCT}--el-{name}")
        assert (data["mark"], data["purpose"]) == ("scene", purpose)
        assert set(data) == {"pkit_schema", "schema_version", "id", "mark", "purpose", "states"}
    assert element(here, "arrival-notice", "product", "Says it").endswith("--el-003-arrival-notice")


def test_several_scene_elements_are_written_all_or_none(tree: World) -> None:
    taken = ("--element", "wet-street", "Is where", "--element", "repair-van", "Comes")
    assert "repair-van" in refused(tree, "element_new_scene", PRODUCT, *taken, DECIDED)
    twice = ("--element", "wet-street", "Is where", "--element", "wet-street", "Again")
    assert "twice" in refused(tree, "element_new_scene", PRODUCT, *twice, DECIDED)


#: A counter with a lamp, and a guest beside them, the lamp given before what contains it.
TOGETHER = (
    *("--element", "ready-lamp", "product", "Says the order is taken"),
    *("--element", "order-panel", "product", "Takes the order"),
    *("--element", "waiting-guest", "scene", "Orders"),
    *("--how-it-works", "ready-lamp", "Lights half a second after the choice"),
)


def test_several_elements_are_written_on_one_yes_one_inside_another(tree: World) -> None:
    within = ("--container", "ready-lamp", "order-panel", "--container", "order-panel", VAN)
    before = snapshot(tree.root)
    done = tree.run(
        "element_new_together", PRODUCT, *TOGETHER, *within, terminal=True, answers=[False]
    )
    assert done.code != 0 and snapshot(tree.root) == before

    done = tree.run(
        "element_new_together", PRODUCT, *TOGETHER, *within, terminal=True, answers=[True]
    )

    assert done.code == 0, done.err
    lamp, panel, guest = (
        f"{PRODUCT}--el-{each}"
        for each in ("006-ready-lamp", "007-order-panel", "008-waiting-guest")
    )
    [asked] = done.asked
    for said in (
        lamp,
        panel,
        guest,
        VAN,
        "Takes the order",
        "Lights half a second",
        "marked scene",
    ):
        assert said in asked
    assert all(each in done.out for each in (lamp, panel, guest))
    data = data_of(tree, lamp)
    assert (data["mark"], data["purpose"]) == ("product", "Says the order is taken")
    assert data["how-it-works"] == "Lights half a second after the choice"
    assert data["container"] == f"[element:{panel}]"
    assert data_of(tree, panel)["container"] == f"[element:{VAN}]"
    assert not {"container", "how-it-works"} & set(data_of(tree, guest))
    assert data_of(tree, guest)["mark"] == "scene"
    assert errors(tree) == [] and unresolved(tree) == []


@pytest.mark.parametrize(
    ("more", "why"),
    [
        (("--element", "repair-van", "product", "Comes"), "repair-van"),
        (("--element", "ready-lamp", "scene", "Again"), "twice"),
        (("--element", "price-tag", "thing", "Says it"), "`thing`"),
        (("--element", "price-tag", "product", " "), "no purpose"),
        (("--how-it-works", "price-tag", "Hangs"), "no element of this call"),
        (("--how-it-works", "ready-lamp", "Glows"), "twice"),
        (("--container", "ready-lamp", "price-tag"), "no element of this call"),
        (("--container", "ready-lamp", f"{PRODUCT}--el-099-lost"), "el-099-lost"),
        (("--container", "ready-lamp", "ready-lamp"), "contain itself"),
        (
            (
                *("--container", "ready-lamp", "order-panel"),
                *("--container", "order-panel", "waiting-guest"),
                *("--container", "waiting-guest", "ready-lamp"),
            ),
            "contain itself",
        ),
    ],
)
def test_several_elements_are_written_all_or_none(
    tree: World, more: tuple[str, ...], why: str
) -> None:
    assert why in refused(tree, "element_new_together", PRODUCT, *TOGETHER, *more, DECIDED)


@pytest.mark.parametrize("name", ["Arrival-Notice", "arrival notice", "arrival-notice-2", "2-van"])
def test_a_name_of_another_form_is_refused(here: World, name: str) -> None:
    argv = ("--name", name, "--mark", "product", "--purpose", "Says it", DECIDED)
    assert name in refused(here, "element_new", PRODUCT, *argv)


# --- what a scene element stands for -------------------------------------------------------------


def test_a_scene_element_stands_for_a_factor_a_principle_or_people(here: World) -> None:
    here.first_principle()
    factor = element(here, "rider-phone", "scene", "Shows it", "--stands-for", FACTOR)
    principle = element(here, "old-habit", "scene", "Pulls back", "--stands-for", PRINCIPLE)
    people = element(here, "lone-rider", "scene", "Waits", "--stands-for-people", "riders")

    assert data_of(here, factor)["stands-for"] == {"factor": f"[factor:{FACTOR}]"}
    assert data_of(here, principle)["stands-for"] == {"principle": f"[principle:{PRINCIPLE}]"}
    assert data_of(here, people)["stands-for"] == {"people": "riders"}
    assert unresolved(here) == []


def test_what_an_element_stands_for_is_held_to_its_product_and_its_mark(here: World) -> None:
    pd.started(here, "cargo")
    ok(here, "new_factor", "cargo", *pd.FACTOR_WORDS, DECIDED)
    words = ("--name", "rider-phone", "--purpose", "Shows it", DECIDED)
    for mark, given in (
        ("scene", f"{PRODUCT}--fa-009"),
        ("scene", "cargo--fa-001"),
        ("product", FACTOR),
    ):
        refused(here, "element_new", PRODUCT, *words, "--mark", mark, "--stands-for", given)


# --- its history -------------------------------------------------------------------------------


def test_a_change_of_words_keeps_the_words_before_it_with_the_moment(tree: World) -> None:
    ok(tree, "element_change", VAN, "--purpose", "Carries the mechanic", *WHY, DECIDED)
    ok(tree, "element_change", VAN, "--how-it-works", "Parks beside", *WHY, DECIDED)
    ok(tree, "element_change", VAN, "--how-it-works", "Parks behind", *WHY, DECIDED)

    data = data_of(tree, VAN)
    assert (data["purpose"], data["how-it-works"]) == ("Carries the mechanic", "Parks behind")
    first, second, third = data["history"]
    assert first["changed"] == ["purpose"]
    assert first["before"] == {"purpose": "Brings the mechanic"}
    assert second["changed"] == ["how-it-works"] and "before" not in second
    assert third["before"] == {"how-it-works": "Parks beside"}
    for entry in data["history"]:
        assert (entry["why"], entry["by"]) == (WHY[1], PERSON)
    moments = [entry["at"] for entry in data["history"]]
    assert moments == sorted(set(moments))


def test_a_change_that_says_what_stands_writes_nothing(tree: World) -> None:
    before = snapshot(tree.root)
    out = ok(tree, "element_change", VAN, "--purpose", "Brings the mechanic", *WHY, DECIDED)
    assert "nothing changed" in out
    assert snapshot(tree.root) == before


# --- renamed, its number counting ----------------------------------------------------------------


@pytest.fixture
def referred(tree: World) -> World:
    """The tree, with a shaping point, one that dropped the phone, and a product choice naming the
    phone, and an element that lay within it before."""
    with_the_phone_referred_to(tree)
    return tree


@set_up_once
def with_the_phone_referred_to(tree: World) -> None:
    ok(tree, "new_principle", *pd.WORDS, "--origin", "habits-lab")
    ok(tree, "state_experience", PRODUCT, *pd.EXPERIENCE_WORDS, DECIDED)
    ok(tree, "new_quality", PRODUCT, *pd.QUALITY_WORDS)
    point(tree, "which-phone", "--elements", PHONE, VAN)
    dropping = point(tree, "who-calls", "--elements", PHONE)
    ok(tree, "shaping_point_drop_element", dropping, PHONE, *WHY, DECIDED)
    choice = (*pd.CHOICE_WORDS, "--rests-on", pd.QUALITY, "--elements", PHONE)
    ok(tree, "new_choice", PRODUCT, *choice, DECIDED)
    ok(tree, "element_move", SCREEN, "--container", VAN, *WHY, DECIDED)
    ok(tree, "element_move", DRAWER, "--container", PHONE, *WHY, DECIDED)


def test_a_rename_changes_the_file_its_name_and_every_reference(referred: World) -> None:
    renamed = f"{PRODUCT}--el-004-booking-phone"
    before = snapshot(referred.root)
    taken = [fingerprint(referred, each) for each in (DRAWER, SCREEN, PHONE)]

    argv = (PHONE, "--name", "booking-phone", *WHY)
    done = referred.run("element_rename", *argv, terminal=True, answers=[True])

    assert done.code == 0, done.err
    after = snapshot(referred.root)
    assert file_of(PHONE) not in after
    changed = {rel for rel in after if after[rel] != before.get(rel)}
    referring = {
        file_of(DRAWER),
        file_of(SCREEN),
        file_of(f"{PRODUCT}--sp-001-which-phone"),
        file_of(f"{PRODUCT}--sp-002-who-calls"),
        pd.CHOICE_FILE,
    }
    assert changed == {file_of(renamed), *referring}
    said = done.out.split("Renamed the element", 1)[0]
    assert all(rel in said for rel in (*changed, file_of(PHONE)))
    assert not any(PHONE.encode() in text for text in after.values())
    data = data_of(referred, renamed)
    assert data["id"] == renamed
    assert data["history"][-1]["before"] == {"name": "rider-phone"}
    assert [fingerprint(referred, each) for each in (DRAWER, SCREEN, renamed)] == taken
    assert errors(referred) == [] and unresolved(referred) == []


def test_a_rename_that_waits_or_fails_changes_nothing(
    referred: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = snapshot(referred.root)
    waiting = referred.run("element_rename", PHONE, "--name", "booking-phone", *WHY)
    assert waiting.code == 3
    assert file_of(DRAWER) in waiting.out
    assert snapshot(referred.root) == before

    real = Path.unlink

    def unlink(self: Path, missing_ok: bool = False) -> None:
        if self == referred.root / file_of(PHONE):
            raise OSError("the file is held")
        real(self, missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)
    failed = referred.run("element_rename", PHONE, "--name", "booking-phone", *WHY, DECIDED)
    assert failed.code == 1
    assert "taken back" in failed.err
    assert snapshot(referred.root) == before


def test_an_earlier_name_with_its_number_still_leads_to_the_element(tree: World) -> None:
    ok(tree, "element_rename", VAN, "--name", "workshop-van", *WHY, DECIDED)

    shown = ok(tree, "show", VAN)
    assert shown.startswith(f"{PRODUCT}--el-001-workshop-van")
    assert "formerly: repair-van" in shown
    ok(tree, "element_change", VAN, "--purpose", "Carries tools", *WHY, DECIDED)
    rack = element(tree, "tool-rack", "product", "Holds tools", "--container", VAN)
    assert data_of(tree, rack)["container"] == f"[element:{PRODUCT}--el-001-workshop-van]"


def test_a_name_belongs_to_one_element_for_good(tree: World) -> None:
    ok(tree, "element_rename", VAN, "--name", "workshop-van", *WHY, DECIDED)

    for name in ("repair-van", "workshop-van"):
        said = refused(tree, "element_rename", DRAWER, "--name", name, *WHY, DECIDED)
        assert "belongs, or belonged" in said
    back = ok(tree, "element_rename", VAN, "--name", "repair-van", *WHY, DECIDED)
    assert f"`{VAN}`" in back


def test_an_error_already_in_a_renamed_file_does_not_hold_the_rename(tree: World) -> None:
    broken = {**data_of(tree, VAN), "stands-for": {"people": "mechanics"}}
    write(tree.root, file_of(VAN), broken)

    out = ok(tree, "element_rename", VAN, "--name", "workshop-van", *WHY, DECIDED)

    assert "Already in the files" in out
    assert [label for label, _ in errors(tree)] == ["stands-for"]


def test_a_data_file_that_gives_an_earlier_name_is_an_error(tree: World) -> None:
    point_id = point(tree, "which-van", "--elements", VAN)
    old = data_of(tree, point_id)
    ok(tree, "element_rename", VAN, "--name", "workshop-van", *WHY, DECIDED)
    assert unresolved(tree) == []

    write(tree.root, file_of(point_id), old)

    [message] = unresolved(tree)
    assert VAN in message


# --- moved in the tree ---------------------------------------------------------------------------


def test_a_move_keeps_the_container_before_and_the_marks_of_what_it_holds(tree: World) -> None:
    ok(tree, "element_move", PHONE, "--container", VAN, *WHY, DECIDED)

    data = data_of(tree, PHONE)
    assert data["container"] == f"[element:{VAN}]"
    assert data["history"][-1]["before"] == {"container": f"[element:{RIDER}]"}
    assert data_of(tree, SCREEN)["mark"] == "product"
    ok(tree, "element_move", PHONE, "--no-container", *WHY, DECIDED)
    assert "container" not in data_of(tree, PHONE)
    assert errors(tree) == []


@pytest.mark.parametrize("container", [RIDER, PHONE, SCREEN])
def test_the_tree_refuses_a_cycle(tree: World, container: str) -> None:
    said = refused(tree, "element_move", RIDER, "--container", container, *WHY, DECIDED)
    assert "no element contains itself" in said


# --- its mark ------------------------------------------------------------------------------------


def test_a_mark_moves_both_ways_and_a_move_to_product_clears_what_it_stood_for(
    tree: World,
) -> None:
    taken = fingerprint(tree, PHONE)

    ok(tree, "element_mark", PHONE, "product", *WHY, DECIDED)

    data = data_of(tree, PHONE)
    assert data["mark"] == "product" and "stands-for" not in data
    entry = data["history"][-1]
    assert entry["before"] == {"mark": "scene", "stands-for": {"factor": f"[factor:{FACTOR}]"}}
    assert entry["why"] == WHY[1] and entry["at"]
    assert data_of(tree, SCREEN)["mark"] == "product" and data_of(tree, RIDER)["mark"] == "scene"
    assert fingerprint(tree, PHONE) == taken

    asked = tree.run("element_mark", PHONE, "scene", *WHY)
    assert FACTOR in asked.out
    ok(tree, "element_mark", PHONE, "scene", *WHY, DECIDED)
    assert "stands-for" not in data_of(tree, PHONE)
    ok(tree, "element_change", PHONE, "--stands-for", FACTOR, *WHY, DECIDED)
    assert data_of(tree, PHONE)["stands-for"] == {"factor": f"[factor:{FACTOR}]"}
    shown = ok(tree, "show", PHONE)
    assert shown.count("mark moved") == 2 and f"standing for `{FACTOR}`" in shown
    assert errors(tree) == []


def test_a_product_element_is_given_nothing_it_stands_for(tree: World) -> None:
    people = ("--stands-for-people", "riders")
    assert "marked scene already" in refused(tree, "element_mark", RIDER, "scene", *WHY, DECIDED)
    refused(tree, "element_mark", RIDER, "product", *people, *WHY, DECIDED)
    refused(tree, "element_change", VAN, *people, *WHY, DECIDED)


# --- retired, never removed ----------------------------------------------------------------------


def test_a_retired_element_stays_in_the_tree(tree: World) -> None:
    point_id = point(tree, "which-van", "--elements", VAN)

    ok(tree, "element_retire", VAN, *WHY, DECIDED)

    assert [each["state"] for each in data_of(tree, VAN)["states"]] == ["active", "retired"]
    assert "retired" in ok(tree, "show", VAN).splitlines()[0]
    assert f"{VAN}  product, retired" in ok(tree, "show", PRODUCT)
    assert VAN in ok(tree, "show", point_id)
    assert errors(tree) == [] and unresolved(tree) == []
    assert "retired already" in refused(tree, "element_retire", VAN, *WHY, DECIDED)


# --- what names an element -----------------------------------------------------------------------


def test_a_shaping_point_names_elements_and_no_longer_names_one_with_why(tree: World) -> None:
    point_id = point(tree, "how-fast", "--elements", VAN)
    ok(tree, "shaping_point_add", point_id, "--elements", PHONE, DECIDED)
    assert data_of(tree, point_id)["elements"] == [f"[element:{VAN}]", f"[element:{PHONE}]"]
    again = refused(tree, "shaping_point_add", point_id, "--elements", VAN, DECIDED)
    assert "already" in again

    before = snapshot(tree.root)
    assert tree.run("shaping_point_drop_element", point_id, VAN, *WHY).code == 3
    assert snapshot(tree.root) == before
    ok(tree, "shaping_point_drop_element", point_id, VAN, *WHY, DECIDED)

    data = data_of(tree, point_id)
    assert data["elements"] == [f"[element:{PHONE}]"]
    [dropped] = data["elements-dropped"]
    assert (dropped["element"], dropped["why"]) == (f"[element:{VAN}]", WHY[1])
    assert (dropped["by"], bool(dropped["at"])) == (PERSON, True)
    assert f"no longer concerns {VAN}, because {WHY[1]}" in ok(tree, "show", point_id)
    refused(tree, "shaping_point_drop_element", point_id, VAN, *WHY, DECIDED)


def test_a_product_choice_names_elements_it_does_not_rest_on(tree: World) -> None:
    ok(tree, "state_experience", PRODUCT, *pd.EXPERIENCE_WORDS, DECIDED)
    ok(tree, "new_quality", PRODUCT, *pd.QUALITY_WORDS)
    ok(tree, "new_choice", PRODUCT, *pd.CHOICE_WORDS, "--rests-on", pd.QUALITY, DECIDED)
    assert tree.run("edit_choice", pd.CHOICE, "--elements", VAN).code == 3

    ok(tree, "edit_choice", pd.CHOICE, "--elements", VAN, SCREEN, DECIDED)

    data = kept(tree, pd.CHOICE_FILE)
    assert data["elements"] == [f"[element:{VAN}]", f"[element:{SCREEN}]"]
    assert list(data["rests-on"]) == [pd.QUALITY]
    ok(tree, "element_change", VAN, "--purpose", "Carries tools", *WHY, DECIDED)
    assert not [each for each in check_findings(tree) if each[0] == "look"]
    ok(tree, "edit_choice", pd.CHOICE, "--elements", DECIDED)
    assert "elements" not in kept(tree, pd.CHOICE_FILE)


@pytest.mark.parametrize("given", [f"{PRODUCT}--el-009-lost-van", "cargo--el-001-cargo-bike"])
def test_an_element_named_must_be_held_by_the_product(tree: World, given: str) -> None:
    pd.started(tree, "cargo")
    element(tree, "cargo-bike", "product", "Carries parts", product="cargo")
    question = ("--slug", "how-fast", "--question", "How fast?")
    refused(tree, "shaping_point_new", PRODUCT, *question, "--elements", given, DECIDED)
    refused(tree, "element_move", VAN, "--container", given, *WHY, DECIDED)


# --- show and status -----------------------------------------------------------------------------


def test_show_gathers_what_is_said_about_an_element(referred: World) -> None:
    ok(referred, "element_change", PHONE, "--how-it-works", "In one hand", *WHY, DECIDED)

    shown = ok(referred, "show", PHONE)

    for said in (
        "a scene element",
        f"stands for: `{FACTOR}`, Phones nudge less",
        "purpose: Shows it",
        "how it works: In one hand",
        f"contained by: {RIDER}",
        f"    {DRAWER}",
        "how it works changed, because",
        f"{PRODUCT}--sp-001-which-phone  shaping point: What of which-phone?",
        f"{pd.CHOICE}  product choice: Progress first",
        f"file: {file_of(PHONE)}",
    ):
        assert said in shown
    assert f"{PRODUCT}--sp-002" not in shown


def test_the_tree_is_listed_each_element_under_its_container(tree: World) -> None:
    status = ok(tree, "status")

    assert "element tree: 5 elements, 3 product, 2 scene" in status
    listed = [
        (len(line) - len(line.lstrip()), line.split()[0])
        for line in status.splitlines()
        if "--el-" in line
    ]
    assert [each for _, each in listed] == [VAN, DRAWER, RIDER, PHONE, SCREEN]
    top = listed[0][0]
    assert [depth - top for depth, _ in listed] == [0, 2, 0, 2, 4]


# --- a split's copy ------------------------------------------------------------------------------


def test_a_split_copies_every_element_as_it_stands(referred: World) -> None:
    ok(referred, "element_mark", PHONE, "product", *WHY, DECIDED)
    ok(referred, "element_mark", PHONE, "scene", *WHY, DECIDED)
    ok(referred, "element_change", PHONE, "--stands-for", FACTOR, *WHY, DECIDED)
    ok(referred, "element_change", RIDER, "--stands-for-people", "riders", *WHY, DECIDED)
    ok(referred, "element_retire", VAN, *WHY, DECIDED)
    ok(referred, "element_rename", SCREEN, "--name", "slot-screen", *WHY, DECIDED)
    screen = f"{PRODUCT}--el-005-slot-screen"
    idea = ("--slug", "cargo-bike", "--idea", "A mechanic on a cargo bike")
    ok(referred, "shaping_variation_new", PRODUCT, *idea, DECIDED)
    before = snapshot(referred.root)

    split = (f"{PRODUCT}--va-001-cargo-bike", "--product", "cargo", *WHY, DECIDED)
    ok(referred, "shaping_variation_split_off", *split)

    after = snapshot(referred.root)
    for each in (VAN, DRAWER, RIDER, PHONE, screen):
        copy = file_of(each.replace(PRODUCT, "cargo"))
        assert after[copy] == before[file_of(each)].replace(PRODUCT.encode(), b"cargo")
        assert after[file_of(each)] == before[file_of(each)]
    taken = data_of(referred, "cargo--sp-001-which-phone")
    assert taken["elements"] == [
        "[element:cargo--el-001-repair-van]",
        "[element:cargo--el-004-rider-phone]",
    ]
    assert "elements-dropped" not in data_of(referred, "cargo--sp-002-who-calls")
    assert errors(referred) == [] and unresolved(referred) == []
    assert element(referred, "rain-cape", "scene", "Keeps dry", product="cargo").endswith(
        "--el-006-rain-cape"
    )


# --- the check -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "at", "change"),
    [
        ("contains", RIDER, {"container": f"[element:{SCREEN}]"}),
        ("stands-for", VAN, {"stands-for": {"people": "mechanics"}}),
        ("product", VAN, {"container": "[element:cargo--el-001-cargo-bike]"}),
        ("product", RIDER, {"stands-for": {"factor": "[factor:cargo--fa-001]"}}),
        ("refers", RIDER, {"stands-for": {"principle": f"[principle:{PRINCIPLE}]"}}),
    ],
)
def test_the_check_finds_a_tree_broken_by_hand(
    tree: World, label: str, at: str, change: dict[str, Any]
) -> None:
    pd.started(tree, "cargo")
    ok(tree, "new_factor", "cargo", *pd.FACTOR_WORDS, DECIDED)
    element(tree, "cargo-bike", "product", "Carries parts", product="cargo")
    assert errors(tree) == []

    write(tree.root, file_of(at), {**data_of(tree, at), **change})

    assert label in {found for found, _ in errors(tree)}
    assert SCREEN in ok(tree, "status")


def test_the_check_finds_a_point_or_a_choice_naming_another_products_element(
    referred: World,
) -> None:
    pd.started(referred, "cargo")
    other = element(referred, "cargo-bike", "product", "Carries parts", product="cargo")
    point_file = file_of(f"{PRODUCT}--sp-001-which-phone")
    for rel in (point_file, pd.CHOICE_FILE):
        write(referred.root, rel, {**kept(referred, rel), "elements": [f"[element:{other}]"]})

    assert {
        rel for label, at in errors(referred) if label == "product" for rel in [at.split("#")[0]]
    } == {
        point_file,
        pd.CHOICE_FILE,
    }


def test_the_check_finds_a_name_or_a_number_two_elements_have(tree: World) -> None:
    ok(tree, "element_rename", VAN, "--name", "workshop-van", *WHY, DECIDED)
    former = f"{PRODUCT}--el-007-repair-van"
    twin = f"{PRODUCT}--el-002-tool-rack"
    lone = {key: value for key, value in data_of(tree, DRAWER).items() if key != "container"}
    write(tree.root, file_of(former), {**lone, "id": former})
    write(tree.root, file_of(twin), {**lone, "id": twin})

    assert ("element-name", file_of(former)) in errors(tree)
    assert ("element-number", file_of(twin)) in errors(tree)


def test_an_elements_file_misnamed_or_misplaced_is_found(tree: World) -> None:
    pd.started(tree, "cargo")
    data = data_of(tree, SCREEN)
    (tree.root / file_of(SCREEN)).unlink()
    misplaced = f"{pd.LOCATION}/products/cargo/booking.yaml"
    write(tree.root, misplaced, data)

    assert {("name", misplaced), ("product", misplaced)} <= set(errors(tree))


def test_the_names_pattern_is_the_schemas_own() -> None:
    ids = pd.LIB["ids"]
    text = (pd.CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    defs = json.loads(text)["$defs"]
    assert defs.get("element-name", {}).get("pattern") == f"^{ids.NAME}$(?!\\n)"
    number = f"{ids.ELEMENT_KIND}-[0-9]{{{ids.DIGITS},}}"
    assert (
        defs.get("element-id", {}).get("pattern") == f"^{ids.SEGMENT}--{number}-{ids.NAME}$(?!\\n)"
    )
