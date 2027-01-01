"""A change of an element's words as an answer on what the element takes after (product-development
DEC-016 point 4): the links it names, answered with the why of the change, kept in their history and
quiet from then on; those it does not name, listed still, and told; and what is refused, with
nothing written."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER, PLACE
from tests.product_development_models import said_of
from tests.product_development_viewer import FOLDER, PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_takes_after import (
    FILE,
    FILE_ID,
    NOTE,
    PULL,
    TURN,
    WHEEL,
    WHY,
    errors,
    in_part,
    kept,
    links,
    said,
    with_two_elements,
)

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_TURN = f"{WHEEL}:{TURN}"
NOTE_LEVER = f"{NOTE}:{LEVER}"
STAYS = ("--how-it-works", "It stays where the hand leaves it")
ELEMENT_FILE = f"{FOLDER}/{WHEEL}.yaml"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café, its order wheel and its repair note both taking after the brewing lever, of which
    the field says otherwise since, and the wheel after a dance's first turn, which stands."""
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    for element, thing in ((WHEEL, LEVER), (WHEEL, TURN), (NOTE, LEVER)):
        links(world, element, thing)
    in_part(world, "how-worked", said_of("It was pushed up by hand.", "lever-manual"))
    assert listed(world) == [WHEEL_LEVER, NOTE_LEVER]
    return world


def listed(here: World) -> list[str]:
    """The names of the links the status lists as needing a look."""
    spoken = "  takes-after link: "
    lines = ok(here, "status").splitlines()
    return [line.partition(spoken)[0].strip() for line in lines if spoken in line]


def change(here: World, *argv: str) -> str:
    return ok(here, "element_change", WHEEL, *argv, *WHY, DECIDED)


def the_turn_told_otherwise(here: World) -> None:
    hall = TURN.rpartition("--ut-")[0]
    ok(here, "place_set_aside", "--unreviewed", hall, *WHY, DECIDED)
    assert listed(here) == [WHEEL_LEVER, WHEEL_TURN, NOTE_LEVER]


def test_a_change_of_the_words_answers_the_link_it_names(here: World) -> None:
    done = here.run(
        "element_change", WHEEL, *STAYS, "--answers", WHEEL_LEVER, *WHY, DECIDED, who=pd.OTHER
    )
    assert done.code == 0, done.err
    assert f"`{WHEEL_LEVER}`: `{FILE}`." in done.out
    assert "Still listed" not in done.out
    link, turn, note = kept(here)
    [entry] = link["history"]
    assert (entry["changed"], entry["why"], entry["by"]) == (["element-words"], WHY[1], pd.OTHER)
    [own] = pd.kept(here, ELEMENT_FILE)["history"]
    assert (own["why"], own["at"]) == (entry["why"], entry["at"])
    assert link["said"][0]["how-worked"][0]["words"] == "It was pushed up by hand."
    assert link["take"] == PULL
    assert "history" not in turn
    assert "history" not in note
    assert listed(here) == [NOTE_LEVER]
    assert errors(here) == []


@pytest.mark.parametrize("asks_for", [WHEEL, FILE_ID])
def test_show_tells_what_answered_the_link(here: World, asks_for: str) -> None:
    change(here, *STAYS, "--answers", WHEEL_LEVER)
    [entry] = kept(here)[0]["history"]
    told = f"because {WHY[1]} ({pd.PERSON}, {entry['at']})"
    assert f"answered by a change of the element's words, {told}" in said(
        ok(here, "show", asks_for)
    )


def test_an_answered_link_asks_again_only_for_what_changes_since(here: World) -> None:
    change(here, *STAYS, "--answers", WHEEL_LEVER)
    in_part(here, "how-worked", said_of("It was turned.", "lever-manual"))
    assert listed(here) == [WHEEL_LEVER, NOTE_LEVER]
    assert '"It was pushed up by hand." (model not said), and now says "It was turned."' in ok(
        here, "status"
    )


def test_one_change_answers_several_links_each_named_once_or_by_an_earlier_name(
    here: World,
) -> None:
    the_turn_told_otherwise(here)
    earlier = f"{PRODUCT}--el-001-earlier-name:{LEVER}"
    change(here, "--purpose", "Asks", "--answers", WHEEL_TURN, earlier, WHEEL_LEVER)
    assert [len(each.get("history", ())) for each in kept(here)] == [1, 1, 0]
    assert listed(here) == [NOTE_LEVER]


def test_a_link_not_named_stays_listed_and_is_told_with_how_to_answer(here: World) -> None:
    stood = kept(here)
    out = change(here, *STAYS)
    assert kept(here) == stood
    assert f"`pkit product confirm {WHEEL_LEVER} --because <reason>`" in out
    assert NOTE_LEVER not in out, "another element's link is not this change's to tell"
    assert listed(here) == [WHEEL_LEVER, NOTE_LEVER]


def test_of_two_listed_links_the_one_not_named_stays_and_is_told(here: World) -> None:
    the_turn_told_otherwise(here)
    out = change(here, *STAYS, "--answers", WHEEL_LEVER)
    assert f"`pkit product confirm {WHEEL_TURN} --because <reason>`" in out
    assert listed(here) == [WHEEL_TURN, NOTE_LEVER]


@pytest.mark.parametrize("argv", [("--stands-for-nothing",), ("--purpose", "Picks the drink")])
def test_a_change_of_no_words_says_nothing_of_the_links(here: World, argv: tuple[str, ...]) -> None:
    assert WHEEL_LEVER not in change(here, *argv)


def test_an_element_with_no_listed_link_is_changed_with_nothing_said_of_one(here: World) -> None:
    change(here, *STAYS, "--answers", WHEEL_LEVER)
    assert "Still listed" not in change(here, "--purpose", "Asks")


def test_the_question_shows_what_the_change_answers_and_what_stays(here: World) -> None:
    the_turn_told_otherwise(here)
    stood = pd.snapshot(here.root)
    done = here.run("element_change", WHEEL, *STAYS, "--answers", WHEEL_LEVER, *WHY)
    assert done.code == 3
    [answers] = [line for line in done.out.splitlines() if f"`{WHEEL_LEVER}`" in line]
    assert "it said " in answers
    assert '"It was pushed up by hand."' in answers.partition("and now says ")[2]
    [stays] = [line for line in done.out.splitlines() if f"`{WHEEL_TURN}`" in line]
    assert "`--answers <link>`" in stays
    assert pd.snapshot(here.root) == stood


@pytest.mark.parametrize(
    ("argv", "names", "why"),
    [
        (STAYS, (WHEEL_LEVER, NOTE_LEVER), f"`{NOTE_LEVER}` names no link of `{WHEEL}`"),
        (STAYS, (WHEEL_LEVER, WHEEL_TURN), f"`{WHEEL_TURN}` needs no look"),
        (STAYS, (f"{WHEEL}:{PLACE}--ut-002",), "does not take after"),
        (STAYS, (WHEEL,), f"`{WHEEL}` names no link"),
        (STAYS, ("the wheel",), "`the wheel` names no link"),
        (("--stands-for-nothing",), (WHEEL_LEVER,), "changes neither"),
        (("--purpose", "Picks the drink"), (WHEEL_LEVER,), "changes neither"),
        ((), (WHEEL_LEVER,), "give a field to change"),
    ],
    ids=[
        *("another-element", "not-listed", "no-such-link", "no-thing", "no-name"),
        *("nothing-changed", "the-same-words", "no-words"),
    ],
)
def test_what_a_change_cannot_answer_is_refused_with_nothing_written(
    here: World, argv: tuple[str, ...], names: tuple[str, ...], why: str
) -> None:
    stood = pd.snapshot(here.root)
    done = here.run("element_change", WHEEL, *argv, "--answers", *names, *WHY, DECIDED)
    assert done.code == 1
    assert why in done.err
    assert pd.snapshot(here.root) == stood


def test_a_dropped_link_and_a_retired_elements_are_not_answered(here: World) -> None:
    ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    ok(here, "element_retire", NOTE, *WHY, DECIDED)
    for element, name in ((WHEEL, WHEEL_LEVER), (NOTE, NOTE_LEVER)):
        done = here.run("element_change", element, *STAYS, "--answers", name, *WHY, DECIDED)
        assert done.code == 1, done.out
        assert "Still listed" not in ok(here, "element_change", element, *STAYS, *WHY, DECIDED)


def test_the_answer_says_what_the_file_of_links_waits_with(here: World) -> None:
    repo = GitRepo.init(here.root)
    repo.git("add", "-A", "--", ":!*--fp-003-*")
    repo.git("commit", "-q", "-m", "all but the hall")
    out = change(here, *STAYS, "--answers", WHEEL_LEVER)
    assert f"since `{FILE}` names what no commit holds yet: The first turn." in out
