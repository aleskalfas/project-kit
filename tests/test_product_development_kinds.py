"""Elements of product-development that are a kind of another (DEC-021 point 3): written with new
elements and later, several on one yes, changed and dropped with why; what is refused, with nothing
written; what a kind takes over, worked out with whose each word and part is, through several levels
too; where its origin comes from; what `show`, `status` and the explorer tell; what a split keeps;
and what the check finds of a hand edit. Its product is a bicycle, and the children's one, with a
pedal brake in place of the hand brake, without the bell, and with a flag added."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, kept, ok, snapshot, write

BIKES = "bikes"
NAMES = ("bike", "hand-brake", "lever", "bell", "wheel", "childrens-bike", "pedal-brake", "flag")
BIKE, HAND_BRAKE, LEVER, BELL, WHEEL, CHILDRENS, PEDAL_BRAKE, FLAG = (
    f"{BIKES}--el-{number:03d}-{name}" for number, name in enumerate(NAMES, 1)
)
WHY = ("--why", "Small hands cannot pull a lever")
NEW, CHANGE, DROP = (f"element_kind_of_{each}" for each in ("new", "change", "drop"))
TOGETHER = ("element_new_together", BIKES, DECIDED)


@pytest.fixture
def bikes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A bicycle with a hand brake, its lever, a bell and a wheel."""
    world = pd.world(tmp_path, monkeypatch)
    with_a_bike(world)
    return world


@pytest.fixture
def both(bikes: World) -> World:
    """The same, with the children's bicycle."""
    with_a_childrens_bike(bikes)
    return bikes


@pd.set_up_once
def with_a_bike(here: World) -> None:
    pd.started(here, BIKES)
    ok(
        here,
        *TOGETHER,
        *("--element", "bike", "product", "Takes its rider somewhere"),
        *("--element", "hand-brake", "product", "Slows the wheel"),
        *("--element", "lever", "product", "Pulls the cable"),
        *("--element", "bell", "product", "Warns who is ahead"),
        *("--element", "wheel", "product", "Rolls"),
        *("--how-it-works", "bike", "The rider pedals"),
        *("--container", "hand-brake", "bike"),
        *("--container", "lever", "hand-brake"),
        *("--container", "bell", "bike"),
        *("--container", "wheel", "bike"),
    )


@pd.set_up_once
def with_a_childrens_bike(here: World) -> None:
    """Written on one yes, with what differs; it says nothing itself of what it is for."""
    ok(
        here,
        *TOGETHER,
        *("--element", "childrens-bike", "product", ""),
        *("--element", "pedal-brake", "product", "Slows the wheel by the feet"),
        *("--element", "flag", "product", "Makes it seen"),
        *("--container", "pedal-brake", "childrens-bike"),
        *("--container", "flag", "childrens-bike"),
        *("--kind-of", "childrens-bike", BIKE),
        *("--in-place-of", "pedal-brake", HAND_BRAKE),
        *("--leaves-out", "childrens-bike", BELL),
    )


def rel(element_id: str) -> str:
    return f"{pd.LOCATION}/products/{BIKES}/{element_id}.yaml"


def ref(element_id: str) -> str:
    return f"[element:{element_id}]"


def whole(here: World, element_id: str) -> Any:
    """What the element is with all it takes over, as plain data."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    return pd.LIB["taken_over"].of(held, element_id, held.element(element_id))


def parts(found: Iterable[Any]) -> dict[str, Any]:
    """Each part by its id: whose it is, what it stands in place of, and its own parts."""
    return {each.element: (each.taken_from, each.in_place_of, parts(each.parts)) for each in found}


def words(here: World, element_id: str) -> dict[str, tuple[Any, str | None]]:
    return {
        key: (each.value, each.taken_from) for key, each in whole(here, element_id).words.items()
    }


def found(here: World) -> list[tuple[str, str, str]]:
    """What the check and the backbone's data validation find."""
    every = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [
        (each.severity, each.label, each.location.partition("#")[2])
        for each in every
        if each.label in ("kind-of", "contains", "data")
    ]


def refused(here: World, *argv: str) -> str:
    """Why the command is refused; that it is, and writes nothing, is held here."""
    before = snapshot(here.root)
    done = here.run(*argv, DECIDED)
    assert done.code not in (0, 3), done.out
    assert snapshot(here.root) == before
    return done.err


# --- what a kind takes over -----------------------------------------------------------------------


def test_a_kind_holds_only_what_differs_and_reads_the_rest_through(both: World) -> None:
    assert parts(whole(both, CHILDRENS).parts) == {
        PEDAL_BRAKE: (None, HAND_BRAKE, {}),
        FLAG: (None, None, {}),
        WHEEL: (BIKE, None, {}),
    }, "its own first, no bell, and no hand brake, nor the lever in it"
    assert words(both, CHILDRENS) == {
        "purpose": ("Takes its rider somewhere", BIKE),
        "how-it-works": ("The rider pedals", BIKE),
    }
    file = kept(both, rel(CHILDRENS))
    assert (file["kind-of"], file["leaves-out"]) == (ref(BIKE), [ref(BELL)])
    assert "purpose" not in file and "history" not in file
    assert kept(both, rel(PEDAL_BRAKE))["in-place-of"] == ref(HAND_BRAKE)
    assert kept(both, rel(WHEEL))["container"] == ref(BIKE), "it stays contained where it is"
    assert parts(whole(both, BIKE).parts)[HAND_BRAKE] == (None, None, {LEVER: (None, None, {})})
    assert whole(both, BIKE).kinds == (CHILDRENS,)
    assert found(both) == []


def test_its_own_words_stand_in_place_of_the_general_ones(both: World) -> None:
    ok(both, "element_change", CHILDRENS, "--purpose", "Teaches balance", *WHY, DECIDED)
    assert words(both, CHILDRENS)["purpose"] == ("Teaches balance", None)
    assert words(both, CHILDRENS)["how-it-works"] == ("The rider pedals", BIKE)
    ok(both, "element_change", CHILDRENS, "--clear", "purpose", *WHY, DECIDED)
    assert words(both, CHILDRENS)["purpose"] == ("Takes its rider somewhere", BIKE)
    assert found(both) == []


def test_what_it_acts_on_is_taken_over_until_it_says_its_own(both: World) -> None:
    ok(both, *TOGETHER, *("--element", "road", "scene", "Is ridden on"))
    road = f"{BIKES}--el-009-road"
    acts = ("element_acts_on_new", BIKES, *WHY, DECIDED, "--acts-on")
    ok(both, *acts, BIKE, road, "rolls over")
    assert f"acts on, taken over from {BIKE}:\n    {road}: rolls over\n" in ok(
        both, "show", CHILDRENS
    )
    assert f"    {CHILDRENS}: rolls over, taken over from {BIKE}\n" in ok(both, "show", road)
    ok(both, *acts, CHILDRENS, FLAG, "waves")
    assert words(both, CHILDRENS)["acts-on"] == ([{"element": ref(FLAG), "how": "waves"}], None)


def test_what_it_says_it_acts_on_tells_what_of_the_general_ones_stands_aside(both: World) -> None:
    ok(both, *TOGETHER, *("--element", "road", "scene", "Is ridden on"))
    road = f"{BIKES}--el-009-road"
    acts, drop = "element_acts_on_new", "element_acts_on_drop"
    ok(both, acts, BIKES, "--acts-on", BIKE, road, "wears", *WHY, DECIDED)
    assert f"takes that over from `{BIKE}`" in refused(both, drop, CHILDRENS, road, *WHY)

    given = (acts, BIKES, "--acts-on", CHILDRENS, FLAG, "waves", *WHY)
    told = f"`{CHILDRENS}` no longer acts on others as `{BIKE}` does: wears `{road}`."
    assert told in both.run(*given).out
    assert told in ok(both, *given, DECIDED)
    more = ok(both, acts, BIKES, "--acts-on", CHILDRENS, WHEEL, "turns", *WHY, DECIDED)
    assert "no longer acts" not in more, "the general one's stood aside before"

    assert "then acts" not in ok(both, drop, CHILDRENS, WHEEL, *WHY, DECIDED)
    told = f"`{CHILDRENS}` then acts on others as `{BIKE}` does: wears `{road}`."
    assert told in both.run(drop, CHILDRENS, FLAG, *WHY).out
    assert told in ok(both, drop, CHILDRENS, FLAG, *WHY, DECIDED)


def test_a_part_that_is_a_kind_of_the_one_it_stands_in_place_of_takes_over_its_parts(
    both: World,
) -> None:
    """A part may itself be a kind: of the general brake, in place of it."""
    ok(both, NEW, BIKES, "--kind-of", PEDAL_BRAKE, HAND_BRAKE, *WHY, DECIDED)
    assert parts(whole(both, CHILDRENS).parts)[PEDAL_BRAKE] == (
        None,
        HAND_BRAKE,
        {LEVER: (HAND_BRAKE, None, {})},
    )
    ok(both, NEW, BIKES, "--leaves-out", PEDAL_BRAKE, LEVER, *WHY, DECIDED)
    assert parts(whole(both, CHILDRENS).parts)[PEDAL_BRAKE] == (None, HAND_BRAKE, {})
    assert found(both) == []


def test_what_is_taken_over_goes_through_several_levels(both: World) -> None:
    """A balance bicycle is a kind of the children's, which is a kind of the bicycle."""
    ok(
        both,
        *TOGETHER,
        *("--element", "balance-bike", "product", "", "--element", "peg", "product", "Holds feet"),
        *("--container", "peg", "balance-bike"),
        *("--kind-of", "balance-bike", CHILDRENS),
        *("--in-place-of", "peg", PEDAL_BRAKE),
    )
    balance, peg = f"{BIKES}--el-009-balance-bike", f"{BIKES}--el-010-peg"
    assert whole(both, balance).kind_of == (CHILDRENS, BIKE)
    assert parts(whole(both, balance).parts) == {
        peg: (None, PEDAL_BRAKE, {}),
        FLAG: (CHILDRENS, None, {}),
        WHEEL: (BIKE, None, {}),
    }, "each from where it is contained, and the hand brake comes back no more than the bell"
    assert words(both, balance)["purpose"] == ("Takes its rider somewhere", BIKE)
    assert found(both) == []


def test_a_part_deep_within_the_kind_stands_in_place_of_one_deep_within_the_general(
    both: World,
) -> None:
    ok(
        both,
        *TOGETHER,
        *("--element", "mast", "product", "Holds it", "--container", "mast", FLAG),
        *("--in-place-of", "mast", WHEEL),
    )
    assert WHEEL not in parts(whole(both, CHILDRENS).parts)


def test_a_retired_part_stands_in_place_of_nothing(both: World) -> None:
    told = f"`{CHILDRENS}` then takes over `{HAND_BRAKE}`."
    assert told in both.run("element_retire", PEDAL_BRAKE, *WHY).out
    assert told in ok(both, "element_retire", PEDAL_BRAKE, *WHY, DECIDED)
    assert parts(whole(both, CHILDRENS).parts)[HAND_BRAKE][0] == BIKE


def _a_second_pedal(here: World) -> None:
    given = ("--container", "pedal-two", CHILDRENS, "--in-place-of", "pedal-two", HAND_BRAKE)
    ok(here, *TOGETHER, *("--element", "pedal-two", "product", "Slows it too"), *given)


def _left_out_too(here: World) -> None:
    ok(here, NEW, BIKES, "--leaves-out", CHILDRENS, HAND_BRAKE, *WHY, DECIDED)


def _moved_out(here: World) -> None:
    ok(here, "element_move", PEDAL_BRAKE, "--no-container", *WHY, DECIDED)


@pytest.mark.parametrize("kept_away", [_a_second_pedal, _left_out_too, _moved_out])
def test_retiring_a_part_says_nothing_of_a_general_one_that_does_not_come_back(
    both: World, kept_away: Callable[[World], None]
) -> None:
    kept_away(both)
    before = HAND_BRAKE in parts(whole(both, CHILDRENS).parts)
    retire = ("element_retire", PEDAL_BRAKE, *WHY)
    for told in (both.run(*retire).out, ok(both, *retire, DECIDED)):
        assert "takes over" not in told and "taken over" not in told
    assert (HAND_BRAKE in parts(whole(both, CHILDRENS).parts)) is before


def _with_a_mast(here: World) -> str:
    """On the flag, in place of the wheel."""
    given = ("--container", "mast", FLAG, "--in-place-of", "mast", WHEEL)
    ok(here, *TOGETHER, *("--element", "mast", "product", "Holds it"), *given)
    return f"{BIKES}--el-009-mast"


def test_moving_what_stands_in_place_of_a_general_part_says_what_comes_back(both: World) -> None:
    _with_a_mast(both)
    out = ("element_move", FLAG, "--no-container", *WHY)
    told = f"`{CHILDRENS}` then takes over `{WHEEL}`."
    assert told in both.run(*out).out, "the mast inside the flag stood in place of it"
    assert told in ok(both, *out, DECIDED)
    assert WHEEL in parts(whole(both, CHILDRENS).parts)

    back = ("element_move", FLAG, "--container", CHILDRENS, *WHY)
    told = f"`{CHILDRENS}` then no longer takes over `{WHEEL}`."
    assert told in both.run(*back).out
    assert told in ok(both, *back, DECIDED)
    within = ok(both, "element_move", PEDAL_BRAKE, "--container", FLAG, *WHY, DECIDED)
    assert "takes over" not in within, "it stands in the same kind still"


def test_a_kind_of_the_kind_has_the_general_part_back_too(both: World) -> None:
    given = ("--element", "balance-bike", "product", "", "--kind-of", "balance-bike", CHILDRENS)
    ok(both, *TOGETHER, *given)
    balance = f"{BIKES}--el-009-balance-bike"
    done = ok(both, "element_retire", PEDAL_BRAKE, *WHY, DECIDED)
    for kind in (CHILDRENS, balance):
        assert f"`{kind}` then takes over `{HAND_BRAKE}`." in done


# --- written later, changed and dropped -----------------------------------------------------------


def test_elements_the_product_holds_become_kinds_on_one_yes(bikes: World) -> None:
    ok(
        bikes,
        *TOGETHER,
        *("--element", "childrens-bike", "product", "Teaches balance"),
        *("--element", "pedal-brake", "product", "Slows it", "--container", "pedal-brake"),
        *("childrens-bike", "--element", "flag", "product", "Makes it seen"),
    )
    given = (
        *("--kind-of", CHILDRENS, BIKE, "--in-place-of", PEDAL_BRAKE, HAND_BRAKE),
        *("--leaves-out", CHILDRENS, BELL, "--not-built-by-itself", BIKE),
    )
    asked = bikes.run(NEW, BIKES, *given, *WHY)
    told = (
        f"`{CHILDRENS}` is a kind of `{BIKE}`; `{PEDAL_BRAKE}` stands in place of `{HAND_BRAKE}`; "
        f"`{CHILDRENS}` leaves out `{BELL}`; `{BIKE}` is not built by itself"
    )
    assert asked.code == 3 and told in asked.out
    assert told in ok(bikes, NEW, BIKES, *given, *WHY, DECIDED)
    [change] = kept(bikes, rel(CHILDRENS))["history"]
    assert change["changed"] == ["kind-of", "leaves-out"]
    assert (change["why"], change["by"]) == (WHY[1], pd.PERSON)
    assert kept(bikes, rel(BIKE))["not-built-by-itself"] is True
    assert set(parts(whole(bikes, CHILDRENS).parts)) == {PEDAL_BRAKE, WHEEL}
    assert found(bikes) == []


def test_a_kind_is_moved_under_another_and_dropped_with_what_differed(both: World) -> None:
    ok(both, *TOGETHER, *("--element", "trike", "product", "Stands by itself"))
    trike = f"{BIKES}--el-009-trike"
    assert "drop that it does" in refused(both, CHANGE, CHILDRENS, "--general", trike, *WHY)
    differing = ("--in-place-of", PEDAL_BRAKE, "--leaves-out", CHILDRENS, BELL)
    ok(both, DROP, BIKES, *differing, *WHY, DECIDED)
    ok(both, CHANGE, CHILDRENS, "--general", trike, *WHY, DECIDED)
    assert words(both, CHILDRENS) == {"purpose": ("Stands by itself", trike)}
    assert "write it first" in refused(both, DROP, BIKES, "--kind-of", CHILDRENS, *WHY)
    ok(both, "element_change", CHILDRENS, "--purpose", "Teaches balance", *WHY, DECIDED)
    ok(both, DROP, BIKES, "--kind-of", CHILDRENS, *WHY, DECIDED)
    file = kept(both, rel(CHILDRENS))
    assert not {"kind-of", "leaves-out"} & set(file)
    stood = [each.get("before", {}) for each in file["history"]]
    assert stood == [
        {"leaves-out": [ref(BELL)]},
        {"kind-of": ref(BIKE)},
        {},
        {"kind-of": ref(trike)},
    ]
    assert found(both) == []


def test_a_rename_reaches_every_word_of_kinds(both: World) -> None:
    ok(both, "element_rename", BIKE, "--name", "bicycle", *WHY, DECIDED)
    ok(both, "element_rename", BELL, "--name", "horn", *WHY, DECIDED)
    file = kept(both, rel(CHILDRENS))
    assert file["kind-of"] == ref(f"{BIKES}--el-001-bicycle")
    assert file["leaves-out"] == [ref(f"{BIKES}--el-004-horn")]
    assert found(both) == []


# --- what is refused ------------------------------------------------------------------------------

REFUSED: dict[str, tuple[tuple[str, ...], str]] = {
    "a second general element": (
        (NEW, BIKES, "--kind-of", CHILDRENS, WHEEL),
        f"is a kind of `{BIKE}` already",
    ),
    "itself": ((NEW, BIKES, "--kind-of", FLAG, FLAG), "leads back to it"),
    "one that contains it": ((NEW, BIKES, "--kind-of", FLAG, CHILDRENS), "leads back to it"),
    "one of its own kinds": ((NEW, BIKES, "--kind-of", BIKE, CHILDRENS), "leads back to it"),
    "a part of the general one made a kind of the kind": (
        (NEW, BIKES, "--kind-of", WHEEL, CHILDRENS),
        "leads back to it",
    ),
    "a part left out of one that is a kind of nothing": (
        (NEW, BIKES, "--leaves-out", FLAG, BELL),
        "would not take over",
    ),
    "its own part left out": ((NEW, BIKES, "--leaves-out", CHILDRENS, FLAG), "would not take over"),
    "a part in place of one of no general element": (
        (NEW, BIKES, "--in-place-of", LEVER, WHEEL),
        "lies in no element that would take that over",
    ),
    "one left out already": ((NEW, BIKES, "--leaves-out", CHILDRENS, BELL), "already"),
    "an element the product lacks": (
        (NEW, BIKES, "--kind-of", FLAG, f"{BIKES}--el-099-sail"),
        "holds no element",
    ),
    "nothing given": ((NEW, BIKES), "give one at least"),
    "a drop of what was not said": ((DROP, BIKES, "--kind-of", BIKE), "a kind of nothing"),
    "a drop that leaves what differs behind": (
        (DROP, BIKES, "--kind-of", CHILDRENS),
        "write it first",
    ),
    "a general element retired": (("element_retire", BIKE), f"`{CHILDRENS}` is a kind of"),
    "a purpose cleared of one that is a kind of nothing": (
        ("element_change", BIKE, "--clear", "purpose"),
        "a kind of nothing",
    ),
    "a kind moved into its general element": (
        ("element_move", CHILDRENS, "--container", WHEEL),
        "would go back to itself",
    ),
}


@pytest.mark.parametrize(("argv", "says"), REFUSED.values(), ids=REFUSED.keys())
def test_what_is_refused_writes_nothing(both: World, argv: tuple[str, ...], says: str) -> None:
    assert says in refused(both, *argv, *WHY)


def test_an_element_given_by_two_of_its_names_is_one(both: World) -> None:
    """A general element is given once, and the parts left out come together."""
    ok(both, "element_rename", CHILDRENS, "--name", "small-bike", *WHY, DECIDED)
    small = f"{BIKES}--el-006-small-bike"
    ok(
        both,
        "element_new",
        BIKES,
        "--name",
        "trike",
        "--mark",
        "product",
        "--purpose",
        "Rolls on",
        DECIDED,
    )
    trike, was = f"{BIKES}--el-009-trike", f"{BIKES}--el-009-cart"
    twice = ("--kind-of", trike, BIKE, "--kind-of", was, small, *WHY)
    assert "is given twice" in refused(both, NEW, BIKES, *twice)
    ok(
        both,
        NEW,
        BIKES,
        "--leaves-out",
        small,
        WHEEL,
        "--leaves-out",
        CHILDRENS,
        LEVER,
        *WHY,
        DECIDED,
    )
    assert whole(both, small).leaves_out == (LEVER, BELL, WHEEL)
    gone = ("--leaves-out", small, WHEEL, "--leaves-out", CHILDRENS, LEVER)
    told = ok(both, DROP, BIKES, *gone, *WHY, DECIDED)
    assert f"no longer leaves out `{WHEEL}`, `{LEVER}`" in told
    assert whole(both, small).leaves_out == (BELL,)


def test_new_elements_are_refused_in_a_circle_and_with_no_purpose_of_any(bikes: World) -> None:
    pair = (*TOGETHER[:2], "--element", "a", "product", "", "--element", "b", "product", "")
    circle = ("--kind-of", "a", "b", "--kind-of", "b", "a")
    assert "leads back to it" in refused(bikes, *pair, *circle)
    assert "given with no purpose" in refused(bikes, *pair, "--kind-of", "a", BIKE)
    of_held = ("--element", "a", "product", "Is", "--kind-of", WHEEL, BIKE)
    assert "is no element of this call" in refused(bikes, *TOGETHER[:2], *of_held)


def test_a_general_element_is_retired_once_its_kinds_are(both: World) -> None:
    ok(both, "element_retire", CHILDRENS, *WHY, DECIDED)
    ok(both, "element_retire", BIKE, *WHY, DECIDED)
    assert found(both) == []


# --- where it comes from --------------------------------------------------------------------------


def origins(here: World) -> dict[str, tuple[str, str | None]]:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    keeps = pd.LIB["origins"].kept(here.root, held, BIKES)
    return {
        element_id: (each.extent.value, each.taken_from)
        for element_id, each in pd.LIB["origins"].of_product(held, BIKES, keeps).items()
    }


def test_a_kind_has_the_general_ones_origin_until_it_has_words_of_its_own(both: World) -> None:
    assert origins(both)[CHILDRENS] == ("not-said", None)
    ok(both, "element_invented_new", BIKES, "--invented", BIKE, DECIDED)
    assert origins(both)[CHILDRENS] == ("invented", BIKE)
    for told in (ok(both, "show", CHILDRENS), ok(both, "show", BIKES)):
        assert f"invented, as {BIKE}, which it is a kind of" in told
    ok(both, "element_change", CHILDRENS, "--purpose", "Teaches balance", *WHY, DECIDED)
    assert origins(both)[CHILDRENS] == ("not-said", None)
    ok(both, "element_invented_new", BIKES, "--invented", CHILDRENS, DECIDED)
    assert origins(both)[CHILDRENS] == ("invented", None)


# --- what is told ---------------------------------------------------------------------------------


def test_show_tells_whose_each_word_and_part_is(both: World) -> None:
    ok(both, NEW, BIKES, "--not-built-by-itself", BIKE, *WHY, DECIDED)
    told = ok(both, "show", CHILDRENS)
    assert f"taken over from {BIKE}: Takes its rider somewhere\n" in told
    assert f"  a kind of: {BIKE}\n" in told
    assert f"    {PEDAL_BRAKE}, in place of {HAND_BRAKE}\n" in told
    assert f"    {WHEEL}, taken over from {BIKE}\n" in told
    assert f"  leaves out: {BELL}\n" in told
    general = ok(both, "show", BIKE)
    assert f"  not built by itself\n  its kinds:\n    {CHILDRENS}\n" in general
    assert "whether it is built by itself changed" in general
    assert f"  in place of: {HAND_BRAKE}\n" in ok(both, "show", PEDAL_BRAKE)
    assert "  a kind of: nothing\n  its kinds: none\n" in ok(both, "show", WHEEL)


def test_status_lists_each_kind_with_what_differs(both: World) -> None:
    for told in (ok(both, "status"), ok(both, "show", BIKES)):
        assert f"{CHILDRENS}  product: Takes its rider somewhere\n" in told
        listed = told.partition("which elements are a kind of another:\n")[2]
        assert [line.strip() for line in listed.splitlines()[:4]] == [
            f"{CHILDRENS} is a kind of {BIKE}",
            f"{PEDAL_BRAKE} in place of {HAND_BRAKE}",
            f"{FLAG} added",
            f"without {BELL}",
        ]


def test_a_part_in_place_of_a_general_one_is_listed_however_deep_it_lies(both: World) -> None:
    mast = _with_a_mast(both)
    for told in (ok(both, "status"), ok(both, "show", BIKES)):
        assert f"{FLAG} added\n" in told
        assert f"    {mast} in place of {WHEEL}\n" in told


def test_a_part_in_place_of_one_of_another_kind_inside_is_told_at_that_kind(both: World) -> None:
    """The flag is a kind of the hand brake here, and a grip stands for the lever in the flag."""
    ok(both, NEW, BIKES, "--kind-of", FLAG, HAND_BRAKE, *WHY, DECIDED)
    given = ("--container", "grip", FLAG, "--in-place-of", "grip", LEVER)
    ok(both, *TOGETHER, *("--element", "grip", "product", "Is held"), *given)
    told = ok(both, "status").partition("which elements are a kind of another:\n")[2]
    said = f"{BIKES}--el-009-grip in place of {LEVER}"
    of_the_flag = told.index(f"{FLAG} is a kind of {HAND_BRAKE}")
    assert told.count(said) == 1 and told.index(said) > of_the_flag


#: How many layers the parts below go down: opened anew for each way, they would be told a million
#: times over.
LAYERS = 20


def with_shared_parts(here: World) -> tuple[str, str]:
    """A kind whose parts are shared, layer under layer: each layer holds two parts, both a kind of
    the next. The kind, and the layer below the first."""
    names = [name for at in range(LAYERS) for name in (f"{_word(at)}", f"{_word(at)}-l")]
    names += [f"{_word(at)}-r" for at in range(LAYERS)]
    given: list[str] = []
    for name in (*names, "top"):
        given += ["--element", name, "product", "Holds the next"]
    for at in range(LAYERS):
        for side in ("-l", "-r"):
            given += ["--container", f"{_word(at)}{side}", _word(at)]
            if at + 1 < LAYERS:
                given += ["--kind-of", f"{_word(at)}{side}", _word(at + 1)]
    ok(here, *TOGETHER, *given, "--kind-of", "top", _word(0))
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    of = pd.LIB["taken_over"].elements.of_product(held, BIKES)
    [top] = [each for each in of if each.endswith("-top")]
    [left] = [each for each in of if each.endswith(f"-{_word(1)}-l")]
    return top, left


def _word(at: int) -> str:
    return f"layer-{chr(ord('a') + at)}"


def test_parts_that_several_ways_share_are_listed_once_and_then_counted(bikes: World) -> None:
    top, left = with_shared_parts(bikes)
    lines = [line for line in ok(bikes, "show", top).splitlines() if f" {left}" in line]
    assert len(lines) == 2, "one under each of the two parts of the first layer"
    assert "listed above" not in lines[0]
    assert lines[1].endswith(", its 2 parts listed above")


def test_a_product_with_no_kinds_says_nothing_of_them(bikes: World) -> None:
    assert "a kind of" not in ok(bikes, "status")


def test_the_explorers_history_tells_a_change_of_kind_in_words(both: World) -> None:
    ok(both, DROP, BIKES, "--leaves-out", CHILDRENS, BELL, *WHY, DECIDED)
    held = pd.LIB["model"].read(both.root, pd.LOCATION)
    document = pd.LIB["explorer_document"].of(both.root, held, BIKES, None)
    changes = [each for event in document["events"] for each in event.get("changes") or []]
    assert {"field": "leaves-out", "was": f"`{BELL}`", "now": None} in changes


def test_a_split_keeps_every_word_of_kinds(both: World) -> None:
    given = ("--slug", "small", "--idea", "Only small ones")
    done = ok(both, "shaping_variation_new", BIKES, *given, DECIDED)
    variation = f"{BIKES}--va-001-small"
    assert variation in done
    ok(both, "shaping_variation_split_off", variation, "--product", "small", *WHY, DECIDED)
    held = pd.LIB["model"].read(both.root, pd.LOCATION)
    copied = CHILDRENS.replace(BIKES, "small", 1)
    split = pd.LIB["taken_over"].of(held, copied, held.element(copied))
    assert parts(split.parts) == {
        each.replace(BIKES, "small", 1): (
            taken_from and taken_from.replace(BIKES, "small", 1),
            instead and instead.replace(BIKES, "small", 1),
            {},
        )
        for each, (taken_from, instead, _) in parts(whole(both, CHILDRENS).parts).items()
    }
    assert found(both) == []


# --- the check ------------------------------------------------------------------------------------


def _set(element_id: str, key: str, value: Any) -> Callable[[World], None]:
    return lambda here: write(
        here.root, rel(element_id), {**kept(here, rel(element_id)), key: value}
    )


HAND_EDITED: dict[str, tuple[Callable[[World], None], tuple[str, str, str]]] = {
    "a circle through both": (
        _set(CHILDRENS, "container", ref(WHEEL)),
        ("error", "kind-of", "/kind-of"),
    ),
    "a circle of kinds": (_set(BIKE, "kind-of", ref(CHILDRENS)), ("error", "kind-of", "/kind-of")),
    "left out of a kind of nothing": (
        _set(WHEEL, "leaves-out", [ref(BELL)]),
        ("warning", "kind-of", "/leaves-out/0"),
    ),
    "in place of what is not taken over": (
        _set(FLAG, "in-place-of", ref(PEDAL_BRAKE)),
        ("warning", "kind-of", "/in-place-of"),
    ),
}


@pytest.mark.parametrize(("edit", "finding"), HAND_EDITED.values(), ids=HAND_EDITED.keys())
def test_the_check_finds_what_a_hand_edit_broke(
    both: World, edit: Callable[[World], None], finding: tuple[str, str, str]
) -> None:
    edit(both)
    assert finding in found(both)
    ok(both, "show", CHILDRENS)
    ok(both, "status")


def test_an_element_with_no_purpose_that_is_a_kind_of_nothing_is_no_element(bikes: World) -> None:
    write(
        bikes.root,
        rel(WHEEL),
        {key: value for key, value in kept(bikes, rel(WHEEL)).items() if key != "purpose"},
    )
    assert "data" in {label for _, label, _ in found(bikes)}


def test_a_part_moved_out_of_the_general_element_leaves_a_warning_behind(both: World) -> None:
    ok(both, "element_move", BELL, "--no-container", *WHY, DECIDED)
    assert found(both) == [("warning", "kind-of", "/leaves-out/0")]
    ok(both, DROP, BIKES, "--leaves-out", CHILDRENS, BELL, *WHY, DECIDED)
    assert found(both) == []
