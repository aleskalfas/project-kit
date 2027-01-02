"""Where the elements of product-development's product model come from (DEC-020 point 3): a real
thing in full, partly, with what is new in it, or none, invented, and *not said yet* until the
person says; and the real things the product leaves out on purpose, each written, changed and
dropped on the person's yes, beside the links of what an element takes after, in the one file of
them; a whole part of the product written on one yes (point 4); what is refused, with nothing
written; what a split keeps; what `show` and `status` tell; what the check finds; and a product of
before, which reads and checks as it did. Its café takes after old machines, a mend, a dance and a
coat."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import GAUGE, HANDLE, LEVER, PLACE, lay
from tests.product_development_models import GAGGIA, PUMP, TILL
from tests.product_development_viewer import FOLDER, PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok, snapshot, write
from tests.test_product_development_takes_after import (
    FILE,
    HALL,
    MEND,
    NOTE,
    POCKET,
    TAKE,
    TURN,
    WHEEL,
    WHY,
    errors,
    hall,
    links,
    said,
    with_two_elements,
)

LAMP = f"{PRODUCT}--el-003-lamp"
NEW = "It can be felt with a finger"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its models and its places, a hall, and two elements."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    return world


def file(here: World) -> dict[str, Any]:
    return pd.kept(here, FILE)


def extents(here: World) -> dict[str, tuple[str, list[str], str | None]]:
    """Of each element of the product: how much of it is a real thing's, which, and what is new."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    keeps = pd.LIB["origins"].kept(here.root, held, PRODUCT)
    return {
        element_id: (each.extent.value, [after.name for after in each.after], each.new)
        for element_id, each in pd.LIB["origins"].of_product(held, PRODUCT, keeps).items()
    }


def invent(here: World, element: str, *new: str) -> str:
    return ok(here, "element_invented_new", PRODUCT, "--invented", element, *new, DECIDED)


def leave_out(here: World, thing: str, *why: str) -> str:
    return ok(here, "left_out_new", PRODUCT, "--left-out", thing, *why, DECIDED)


# --- where an element comes from ------------------------------------------------------------------


def test_each_element_comes_from_a_thing_in_full_partly_or_not_or_is_not_said(here: World) -> None:
    ok(here, "element_new", PRODUCT, "--name", "lamp", *_lamp(), DECIDED)
    assert {each for each, *_ in extents(here).values()} == {"not-said"}
    links(here, WHEEL, LEVER)
    links(here, NOTE, MEND)
    invent(here, NOTE, NEW)
    assert extents(here) == {
        WHEEL: ("full", ["Brewing lever"], None),
        NOTE: ("partly", ["The mend in sight"], NEW),
        LAMP: ("not-said", [], None),
    }
    invent(here, LAMP)
    assert extents(here)[LAMP] == ("invented", [], None)
    assert errors(here) == []


def _lamp() -> tuple[str, ...]:
    return ("--mark", "product", "--purpose", "Says when the cup is ready")


def test_only_the_product_model_has_origins(here: World) -> None:
    scene = ("--name", "guest", "--mark", "scene", "--purpose", "Waits")
    ok(here, "element_new", PRODUCT, *scene, DECIDED)
    ok(here, "element_retire", NOTE, *WHY, DECIDED)
    assert list(extents(here)) == [WHEEL]


def test_what_is_invented_is_written_on_one_yes_with_who_and_when(here: World) -> None:
    given = ("--invented", WHEEL, "--invented", NOTE, NEW)
    asked = here.run("element_invented_new", PRODUCT, *given)
    assert asked.code == 3
    assert f"`{WHEEL}`, invented" in said(asked.out)
    assert f"`{NOTE}`, new or different in it: {NEW}" in said(asked.out)
    assert not (here.root / FILE).exists()

    ok(here, "element_invented_new", PRODUCT, *given, DECIDED)
    kept = file(here)
    assert "links" not in kept
    assert [(each["element"], each.get("new")) for each in kept["invented"]] == [
        (1, None),
        (2, NEW),
    ]
    [state] = kept["invented"][0]["states"]
    assert (state["state"], state["by"]) == ("active", pd.PERSON)
    assert errors(here) == []


def test_what_is_new_is_changed_cleared_and_dropped_with_what_stood_before(here: World) -> None:
    invent(here, NOTE, NEW)
    change = ("element_invented_change", NOTE)
    ok(here, *change, "--new", "It shines", *WHY, DECIDED)
    assert "nothing changed" in ok(here, *change, "--new", "It shines", *WHY, DECIDED)
    ok(here, *change, "--clear", "new", *WHY, DECIDED)
    [entry] = file(here)["invented"]
    assert "new" not in entry
    assert [each["before"] for each in entry["history"]] == [{"new": NEW}, {"new": "It shines"}]

    ok(here, "element_invented_drop", NOTE, *WHY, DECIDED)
    [entry] = file(here)["invented"]
    assert [each["state"] for each in entry["states"]] == ["active", "dropped"]
    assert entry["states"][1]["why"] == WHY[1]
    assert extents(here)[NOTE][0] == "not-said"
    invent(here, NOTE)
    assert len(file(here)["invented"]) == 2, "one dropped stays, and a new one follows"
    assert errors(here) == []


def test_dropping_what_is_new_or_taken_after_says_where_it_then_comes_from(here: World) -> None:
    links(here, NOTE, MEND)
    invent(here, NOTE, NEW)
    reads = f"Where `{NOTE}` comes from then reads: "
    drop = ("element_takes_after_drop", NOTE, MEND, *WHY)
    told = f"{reads}invented (new: {NEW})."
    assert told in here.run(*drop).out and told in ok(here, *drop, DECIDED)
    drop = ("element_invented_drop", NOTE, *WHY)
    told = f"{reads}not said yet."
    assert told in here.run(*drop).out and told in ok(here, *drop, DECIDED)


def test_dropping_one_of_two_things_taken_after_says_nothing_of_it(here: World) -> None:
    links(here, NOTE, MEND)
    links(here, NOTE, LEVER)
    assert "then reads" not in ok(here, "element_takes_after_drop", NOTE, MEND, *WHY, DECIDED)


def test_dropping_says_what_it_changes_of_a_kind_too(here: World) -> None:
    """A wheel for home has no words of its own, so it shows the order wheel's origin, save while
    it has one itself."""
    home = f"{PRODUCT}--el-003-home-wheel"
    given = ("--element", "home-wheel", "product", "", "--kind-of", "home-wheel", WHEEL)
    ok(here, "element_new_together", PRODUCT, *given, DECIDED)
    links(here, WHEEL, LEVER)
    invent(here, home)
    full = "takes after a real thing, nothing new named"
    whose = f"as {WHEEL}, which it is a kind of"
    assert (f"Where `{home}` comes from then reads: {full}, {whose}, (after Brewing lever).") in ok(
        here, "element_invented_drop", home, *WHY, DECIDED
    )
    done = ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    for each in (WHEEL, home):
        assert f"Where `{each}` comes from then reads: not said yet." in done


def test_what_others_wrote_reaches_the_terminal_with_no_sign_it_acts_on(here: World) -> None:
    links(here, NOTE, MEND)
    invent(here, NOTE, NEW)
    ok(here, "element_invented_change", NOTE, "--new", "It shines", *WHY, DECIDED)
    ok(here, "element_invented_drop", NOTE, *WHY, DECIDED)
    ok(here, "element_acts_on_new", PRODUCT, "--acts-on", WHEEL, NOTE, "turns", *WHY, DECIDED)
    kept = file(here)
    [entry] = kept["invented"]
    for each in (*entry["states"], *entry["history"]):
        each.update({"by": "Ada\x1b[2J", "at": f"{each['at']}\x1b[2J"})
    write(here.root, FILE, kept)
    wheel = f"{pd.LOCATION}/products/{PRODUCT}/{WHEEL}.yaml"
    data = pd.kept(here, wheel)
    data["acts-on"][0]["how"] = "turns\x1b[2J"
    write(here.root, wheel, data)
    for argv in (("show", NOTE), ("show", WHEEL), ("show", f"{PRODUCT}--takes-after"), ("status",)):
        out = here.run(*argv).out
        assert "[2J" in out and "\x1b" not in out, argv


def test_no_drawing_is_asked_about_for_where_an_element_comes_from(here: World) -> None:
    before = snapshot(here.root)
    invent(here, WHEEL)
    changed = {rel for rel, text in snapshot(here.root).items() if before.get(rel) != text}
    assert changed == {FILE}, "no file of an element changes"


# --- what is left out on purpose ------------------------------------------------------------------


def test_what_is_left_out_is_written_changed_and_dropped(here: World) -> None:
    given = ("--left-out", LEVER, "Nobody is to pull", "--left-out", POCKET)
    out = ok(here, "left_out_new", PRODUCT, *given, DECIDED)
    assert f"left out on purpose: Brewing lever ({LEVER}): Nobody is to pull" in said(out)
    entries = file(here)["left-out"]
    assert [(each["used-thing"], each.get("because")) for each in entries] == [
        (LEVER, "Nobody is to pull"),
        (POCKET, None),
    ]
    ok(here, "left_out_change", LEVER, "--because", "It tires the hand", *WHY, DECIDED)
    ok(here, "left_out_drop", LEVER, *WHY, DECIDED)
    lever = file(here)["left-out"][0]
    assert lever["because"] == "It tires the hand"
    assert lever["history"][0]["before"] == {"because": "Nobody is to pull"}
    assert [each["state"] for each in lever["states"]] == ["active", "dropped"]
    assert errors(here) == []


def test_a_thing_left_out_and_then_set_aside_is_told_so(here: World) -> None:
    leave_out(here, PUMP)
    out = ok(here, "place_set_aside", "--unreviewed", TILL, *WHY, DECIDED)
    assert f"(`{PUMP}`) is still named as left out on purpose, until you drop that." in out
    assert "set aside" in next(each for each in said(ok(here, "show", PRODUCT)) if PUMP in each)


# --- a whole part on one yes ----------------------------------------------------------------------

PART = (
    *("element_new_together", PRODUCT),
    *("--element", "pull-bar", "product", "Starts the cup"),
    *("--element", "cup-light", "product", "Says it runs"),
    *("--container", "pull-bar", WHEEL),
    *("--acts-on", "pull-bar", "cup-light", "lights"),
    *("--takes-after", "pull-bar", LEVER, "One slow pull"),
    *("--models", "pull-bar", LEVER, GAGGIA),
    *("--takes-after", NOTE, MEND, "The repair stays in sight"),
    *("--invented", "cup-light"),
    *("--invented", NOTE, NEW),
    *("--left-out", GAUGE, "Nobody is to read a needle"),
)


def test_one_yes_covers_a_whole_part_of_the_product(here: World) -> None:
    before = snapshot(here.root)
    asked = here.run(*PART)
    assert asked.code == 3
    lines = said(asked.out)
    bar, light = f"{PRODUCT}--el-003-pull-bar", f"{PRODUCT}--el-004-cup-light"
    assert f"{bar} is to take after Brewing lever ({LEVER}), of Gaggia Classica" in lines
    assert f"`{light}`, invented" in lines
    assert any(GAUGE in each and "Nobody is to read a needle" in each for each in lines)
    assert snapshot(here.root) == before

    ok(here, *PART, DECIDED)
    assert extents(here) == {
        WHEEL: ("not-said", [], None),
        NOTE: ("partly", ["The mend in sight"], NEW),
        bar: ("full", ["Brewing lever"], None),
        light: ("invented", [], None),
    }
    kept = file(here)
    assert [each["element"] for each in kept["links"]] == [3, 2]
    assert kept["links"][0]["models"] == [GAGGIA]
    assert kept["links"][0]["said"], "a link keeps what the field says, as one written alone"
    assert [each["used-thing"] for each in kept["left-out"]] == [GAUGE]
    written = pd.kept(here, f"{FOLDER}/{bar}.yaml")
    assert written["acts-on"] == [{"element": f"[element:{light}]", "how": "lights"}]
    assert errors(here) == []


@pytest.mark.parametrize(
    ("more", "says"),
    [
        (("--takes-after", "pull-bar", MEND, "Its seam", "--left-out", MEND), "takes after"),
        (("--acts-on", "pull-bar", "nothing-here", "moves"), "which no call names"),
        (("--acts-on", WHEEL, "pull-bar", "turns"), "is no element of this call"),
        (("--models", "pull-bar", MEND, GAGGIA), "which no `--takes-after` gives"),
        (("--invented", "pull-bar", "One", "Two"), "one text"),
        (("--invented", "nobody"), "holds no element"),
        (("--left-out", f"{PLACE}--ut-099"), "no field place"),
    ],
    ids=["clash", "no-other", "held-acts", "model", "two-texts", "no-element", "no-thing"],
)
def test_a_part_refused_in_one_thing_writes_nothing(
    here: World, more: tuple[str, ...], says: str
) -> None:
    before = snapshot(here.root)
    first = ("element_new_together", PRODUCT, "--element", "pull-bar", "product", "Starts the cup")
    done = here.run(*first, *more, DECIDED)
    assert done.code not in (0, 3)
    assert says in done.err
    assert snapshot(here.root) == before


# --- what is refused ------------------------------------------------------------------------------


def _as_it_is(here: World) -> None:
    """The café as it is."""


def _linked(here: World) -> None:
    links(here, WHEEL, LEVER)


def _invented(here: World) -> None:
    invent(here, WHEEL)


def _partly(here: World) -> None:
    _linked(here)
    invent(here, WHEEL, "It turns too")


def _left_out(here: World) -> None:
    leave_out(here, LEVER)


def _scene(here: World) -> None:
    ok(here, "element_mark", WHEEL, "scene", *WHY, DECIDED)


def _scene_after_what_is_left_out(here: World) -> None:
    _scene(here)
    _left_out(here)
    _linked(here)


def _scene_invented_and_linked(here: World) -> None:
    _invented(here)
    _scene(here)
    _linked(here)


def _retired(here: World) -> None:
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)


_INVENT = ("element_invented_new", PRODUCT, "--invented", WHEEL)
_LEAVE = ("left_out_new", PRODUCT, "--left-out")
_TAKE = ("element_takes_after_new", WHEEL, LEVER, *TAKE)

REFUSED: dict[str, tuple[Callable[[World], None], tuple[str, ...], str]] = {
    "an invented element that takes after a thing, with nothing new": (
        _linked,
        _INVENT,
        "say what is new or different",
    ),
    "a link of an element invented, with nothing new": (_invented, _TAKE, "said to be invented"),
    "clearing what is new in one that takes after a thing": (
        _partly,
        ("element_invented_change", WHEEL, "--clear", "new", *WHY),
        "say what is new or different",
    ),
    "invented twice": (_invented, _INVENT, "already"),
    "invented, of the scene": (_scene, _INVENT, "sets the scene"),
    "invented, retired": (_retired, _INVENT, "is retired"),
    "a change of none": (
        _as_it_is,
        ("element_invented_change", WHEEL, "--new", "It turns", *WHY),
        "is not said to be invented",
    ),
    "a drop of none": (_as_it_is, ("element_invented_drop", WHEEL, *WHY), "is not said"),
    "left out, and taken after": (_linked, (*_LEAVE, LEVER), f"`{WHEEL}` takes after"),
    "taken after, and left out": (_left_out, _TAKE, "leaves out"),
    "left out twice": (_left_out, (*_LEAVE, LEVER), "already"),
    "left out, set aside": (_as_it_is, (*_LEAVE, HANDLE), "set aside"),
    "left out, of no place": (_as_it_is, (*_LEAVE, f"{PLACE}--ut-099"), "no field place"),
    "left out, another product's": (
        _as_it_is,
        (*_LEAVE, "teahouse--fp-001-the-bar--ut-001"),
        "of the product `teahouse`",
    ),
    "a change of what is not left out": (
        _as_it_is,
        ("left_out_change", LEVER, "--because", "It tires", *WHY),
        "does not leave out",
    ),
    "a drop of what is not left out": (_as_it_is, ("left_out_drop", LEVER, *WHY), "does not leave"),
    "marked product, and takes after what is left out": (
        _scene_after_what_is_left_out,
        ("element_mark", WHEEL, "product", *WHY),
        "leaves out",
    ),
    "marked product, and invented with nothing new, and takes after a thing": (
        _scene_invented_and_linked,
        ("element_mark", WHEEL, "product", *WHY),
        "said to be invented",
    ),
    "a drop of no used thing": (_as_it_is, ("left_out_drop", WHEEL, *WHY), "no used thing's id"),
}


@pytest.mark.parametrize(("first", "argv", "says"), REFUSED.values(), ids=REFUSED.keys())
def test_what_is_refused_writes_nothing(
    here: World, first: Callable[[World], None], argv: tuple[str, ...], says: str
) -> None:
    first(here)
    before = snapshot(here.root)
    done = here.run(*argv, DECIDED)
    assert done.code not in (0, 3)
    assert says in done.err
    assert snapshot(here.root) == before


# --- a split --------------------------------------------------------------------------------------


def _split(here: World) -> World:
    """The café's machine for one kitchen, split off, which takes after a lever, a mend with
    something new, and nothing of what the café left out."""
    _linked(here)
    links(here, NOTE, MEND)
    invent(here, NOTE, NEW)
    leave_out(here, TURN)
    ok(here, "element_acts_on_new", PRODUCT, "--acts-on", WHEEL, NOTE, "turns", *WHY, DECIDED)
    done = ok(
        here,
        *("shaping_variation_new", PRODUCT, "--slug", "at-home"),
        *("--idea", "A machine for one kitchen", DECIDED),
    )
    argv = (done.split("`")[1], "--product", "kitchen", *WHY)
    assert "each real thing by its name alone" in here.run("shaping_variation_split_off", *argv).out
    ok(here, "shaping_variation_split_off", *argv, DECIDED)
    return here


def test_a_split_keeps_the_real_things_name_and_what_is_invented(here: World) -> None:
    _split(here)
    folder = f"{pd.LOCATION}/products/kitchen"
    kept = pd.kept(here, f"{folder}/kitchen--takes-after.yaml")
    assert "links" not in kept
    assert "left-out" not in kept
    assert [(each["element"], each["name"]) for each in kept["by-name"]] == [
        (1, "Brewing lever"),
        (2, "The mend in sight"),
    ]
    assert kept["by-name"][0]["states"] == file(here)["links"][0]["states"]
    assert kept["invented"] == file(here)["invented"]
    wheel = pd.kept(here, f"{folder}/kitchen--el-001-order-wheel.yaml")
    assert wheel["acts-on"][0]["element"] == "[element:kitchen--el-002-repair-note]"
    assert errors(here) == []
    lines = said(ok(here, "show", "kitchen--el-001-order-wheel"))
    assert "origin: takes after a real thing, nothing new named" in lines
    assert any(each.startswith("after: Brewing lever, kept by name") for each in lines)


def test_a_split_keeps_one_name_once_of_two_things_that_share_it(here: World) -> None:
    place = pd.kept(here, f"{FOLDER}/{PLACE}.yaml")
    for each in place["used-things"]:
        each["name"] = "Brewing lever"
    write(here.root, f"{FOLDER}/{PLACE}.yaml", place)
    links(here, WHEEL, GAUGE)
    _split(here)
    kept = pd.kept(here, f"{pd.LOCATION}/products/kitchen/kitchen--takes-after.yaml")
    assert [(each["element"], each["name"]) for each in kept["by-name"]][:1] == [
        (1, "Brewing lever")
    ]
    assert errors(here) == []


def test_a_name_a_split_kept_is_dropped_by_that_name(here: World) -> None:
    _split(here)
    wheel = "kitchen--el-001-order-wheel"
    done = here.run("element_takes_after_drop", wheel, "The gauge", *WHY, DECIDED)
    assert done.code not in (0, 3)
    ok(here, "element_takes_after_drop", wheel, "Brewing lever", *WHY, DECIDED)
    assert "origin: not said yet" in said(ok(here, "show", wheel))
    assert errors(here) == []


# --- what is told ---------------------------------------------------------------------------------


def test_show_tells_it_of_the_element_the_thing_the_product_and_the_file(here: World) -> None:
    links(here, NOTE, MEND)
    invent(here, NOTE, NEW)
    leave_out(here, LEVER, "Nobody is to pull")
    note = said(ok(here, "show", NOTE))
    assert "origin: takes after a real thing, and partly new" in note
    assert f"new or different in it: {NEW}" in note
    assert "origin: not said yet" in said(ok(here, "show", WHEEL))
    assert "left out of the product on purpose: Nobody is to pull" in said(ok(here, "show", LEVER))

    product = said(ok(here, "show", PRODUCT))
    assert "where its elements come from: 1 partly new; 1 not said yet" in product
    assert f"{WHEEL}  not said yet" in product
    assert f"Brewing lever ({LEVER}): Nobody is to pull" in product
    whole = said(ok(here, "show", f"{PRODUCT}--takes-after"))
    assert f"{NOTE}, new or different in it: {NEW}" in whole
    assert f"left out on purpose: Brewing lever ({LEVER}): Nobody is to pull" in whole


def test_status_counts_them(here: World) -> None:
    invent(here, NOTE)
    leave_out(here, POCKET)
    lines = said(ok(here, "status"))
    assert "where its elements come from: 1 invented; 1 not said yet" in lines
    assert "left out on purpose: 1 real thing" in lines


def test_a_product_of_before_reads_and_checks_as_it_did(here: World) -> None:
    _linked(here)
    before = snapshot(here.root)
    assert errors(here) == []
    assert not [label for label, _ in pd.check_findings(here) if label == "look"]
    assert "origin: takes after a real thing, nothing new named" in said(ok(here, "show", WHEEL))
    assert snapshot(here.root) == before


def test_the_write_says_what_the_file_goes_into_one_commit_with(here: World) -> None:
    repo = GitRepo.init(here.root)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "the cafe")
    lay(here, {**hall(), "id": f"{PRODUCT}--fp-004-dance-floor"})
    ok(here, "element_new", PRODUCT, "--name", "lamp", *_lamp(), DECIDED)
    invent(here, LAMP)
    out = leave_out(here, f"{PRODUCT}--fp-004-dance-floor--ut-002")
    [told] = [each for each in said(out) if "To commit together" in each]
    assert f"`{FOLDER}/{LAMP}.yaml`" in told, "what is invented is named by the file too"
    assert "dance-floor" in told


def test_each_later_change_says_what_the_file_goes_into_one_commit_with(here: World) -> None:
    repo = GitRepo.init(here.root)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "the cafe")
    ok(here, "element_new", PRODUCT, "--name", "lamp", *_lamp(), DECIDED)
    invent(here, LAMP)
    leave_out(here, LEVER)
    for argv in (
        ("element_invented_change", LAMP, "--new", "It folds"),
        ("left_out_change", LEVER, "--because", "It tires"),
        ("left_out_drop", LEVER),
    ):
        assert f"`{FOLDER}/{LAMP}.yaml`" in _together(ok(here, *argv, *WHY, DECIDED)), argv
    ok(here, "element_invented_drop", LAMP, *WHY, DECIDED)


def test_dropping_says_it_too(here: World) -> None:
    repo = GitRepo.init(here.root)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "the cafe")
    ok(here, "element_new", PRODUCT, "--name", "lamp", *_lamp(), DECIDED)
    invent(here, LAMP)
    out = ok(here, "element_invented_drop", LAMP, *WHY, DECIDED)
    assert f"`{FOLDER}/{LAMP}.yaml`" in _together(out)
    _split(here)
    wheel = "kitchen--el-001-order-wheel"
    out = ok(here, "element_takes_after_drop", wheel, "Brewing lever", *WHY, DECIDED)
    assert f"{wheel}.yaml`" in _together(out)


def _together(out: str) -> str:
    [told] = [each for each in said(out) if "To commit together" in each]
    return told


def test_where_git_says_nothing_of_a_commit_nothing_is_written(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fails(*_: object) -> bool:
        raise pd.LIB["listing"].ListingFailed("it is broken")

    monkeypatch.setattr(pd.LIB["listing"], "left_out", fails)
    before = snapshot(here.root)
    done = here.run(*_INVENT, DECIDED)
    assert "git does not say what is committed" in done.err
    assert snapshot(here.root) == before


# --- the check ------------------------------------------------------------------------------------


def _entry(**more: object) -> dict[str, Any]:
    states = [{"state": "active", "by": pd.PERSON, "at": "2026-12-12T11:00:00+01:00"}]
    return {**more, "states": states}


@pytest.mark.parametrize(
    ("kept", "label", "at"),
    [
        ({"invented": [_entry(element=9)]}, "refers", "invented/0/element"),
        ({"by-name": [_entry(element=9, name="A lamp")]}, "refers", "by-name/0/element"),
        ({"left-out": [_entry(**{"used-thing": f"{PLACE}--ut-099"})]}, "refers", "left-out/0/"),
        (
            {"left-out": [_entry(**{"used-thing": "teahouse--fp-001-the-bar--ut-001"})]},
            "product",
            "left-out/0/",
        ),
        ({"invented": [_entry(element=1)] * 2}, "takes-after", "invented/1/"),
        ({"left-out": [_entry(**{"used-thing": LEVER})] * 2}, "takes-after", "left-out/1/"),
        ({"by-name": [_entry(element=1, name="A lamp")] * 2}, "takes-after", "by-name/1/"),
        (
            {"invented": [_entry(element=1)], "by-name": [_entry(element=1, name="A lamp")]},
            "takes-after",
            "invented/0/",
        ),
        ({"invented": [_entry(element=1, new="")]}, "data", "invented"),
        ({"left-out": [_entry(**{"used-thing": "no id"})]}, "data", "left-out"),
        ({}, "data", ""),
    ],
)
def test_the_check_finds_what_a_hand_edit_broke(
    here: World, kept: Mapping[str, Any], label: str, at: str
) -> None:
    links(here, WHEEL, MEND)
    data = {key: value for key, value in file(here).items() if key != "links"}
    write(here.root, FILE, {**data, **kept})
    assert any(each == label and at in where for each, where in errors(here)), errors(here)


def test_the_hall_holds_what_a_dance_and_a_coat_were(here: World) -> None:
    """The other kinds of real things are left out and taken after alike."""
    ok(here, "element_takes_after_new", NOTE, TURN, "--take", "One starts", DECIDED)
    leave_out(here, POCKET, "Nothing is kept from sight")
    assert HALL in str(file(here))
    assert extents(here)[NOTE] == ("full", ["The first turn"], None)
