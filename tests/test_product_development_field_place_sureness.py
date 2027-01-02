"""How sure each statement of a field place is (product-development DEC-017 points 5 and 7), told
by `show` and the status from the review that lies beside the place: what each state takes; that a
verdict counts for the very words it judged alone; that both sides of a disagreement read alike;
that an explanation of how pieces worked together hangs on what is said at them, at another place
too; how many passages were not read; the person's whys and what was left out; and a place nobody
reviewed."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import EVIDENCE, GAUGE, LEVER, PLACE, PLACE_FILE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LIST_FILE,
    MOVED,
    PRESSING,
    TILL,
    marked,
    models,
    side,
    till,
    with_models,
)
from tests.product_development_place_review import AT, REVIEWS, judgeable, lay_review, reviewed
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import World, ok, write
from tests.test_product_development_field_places import errors

#: The two statements that disagree on how the lever was worked, and the one on what it was for.
SPRING, BY_HAND = "/used-things/0/how-worked/0", "/used-things/0/how-worked/1"
PRESSED = "/used-things/0/purpose/0"

Change = Callable[[dict[str, Any]], None]


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its models, the barista's side with its control, and the till with a pump, each
    passage read on a site of its own."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_models(here)
    evidence = here.read(EVIDENCE)
    for record in evidence["records"]:
        record["source_url"] = f"https://{record['id']}.example/page"
    write(here.root, EVIDENCE, evidence)
    return here


def sure(here: World, at: str, place: str = PLACE) -> str:
    """How sure what lies `at` in the place is, as prose tells it."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    found = pd.LIB["field_place_sureness"].of_product(here.root, held, PRODUCT)
    return found.at(place, at).told


def changed(here: World, place: dict[str, Any], *changes: Change) -> None:
    for each in changes:
        each(place)
    lay(here, place)


def quoted(here: World, slug: str, **more: str) -> None:
    """Change the evidence record `slug`, or add it."""
    evidence = here.read(EVIDENCE)
    held = next((each for each in evidence["records"] if each["id"] == slug), None)
    if held is None:
        held = {"id": slug, "source_url": f"https://{slug}.example", "fetched_at": "2026-12-11"}
        evidence["records"].append(held)
    held |= more
    write(here.root, EVIDENCE, evidence)


def line(here: World, shown: str, opens: str) -> str:
    """The first line `show` gives of `shown` that opens so."""
    lines = [each.strip() for each in ok(here, "show", shown).splitlines()]
    return next(each for each in lines if each.startswith(opens))


# --- a place nobody reviewed ---------------------------------------------------------------------


def test_a_place_without_a_review_reads_not_reviewed_and_breaks_nothing(here: World) -> None:
    assert errors(here) == []
    told = {sure(here, at) for at in judgeable(here, PLACE)}
    assert told == {"not reviewed"}
    status = [each.strip() for each in ok(here, "status").splitlines()]
    assert status.count("not reviewed") == 2, "one line for each of the two places"


def test_a_place_that_says_nothing_yet_has_nothing_to_review(here: World) -> None:
    place = {key: side()[key] for key in ("pkit_schema", "schema_version", "states")}
    lay(here, {**place, "id": TILL, "name": "The till"})
    changed(here, side(), lambda each: each["used-things"][4].pop("pieces"))
    status = [each.strip() for each in ok(here, "status").splitlines()]
    assert status.count("not reviewed") == 1


# --- what each state takes -----------------------------------------------------------------------


def test_what_holds_says_on_how_many_sites_it_stands(here: World) -> None:
    changed(here, side(), lambda each: _of(each, PRESSED)["sources"].append("repair-notes"))
    reviewed(here, PLACE)
    assert errors(here) == []
    assert sure(here, PRESSED) == "on 2 sites"
    assert sure(here, "/account/purpose/0") == "on one site"
    assert line(here, LEVER, "- It pressed the water").endswith("  (on 2 sites)")
    assert line(here, GAUGE, "what went wrong: not found").endswith("  (reviewed)")


def test_passages_of_one_site_count_as_one(here: World) -> None:
    changed(here, side(), lambda each: _of(each, PRESSED)["sources"].append("repair-notes"))
    reviewed(here, PLACE)
    quoted(here, "repair-notes", source_url="https://forum.lever-manual.example/t/1")
    assert sure(here, PRESSED) == "on one site"


def test_of_several_models_the_fewest_sites_are_told(here: World) -> None:
    def of_both(place: dict[str, Any]) -> None:
        statement = _of(place, PRESSED)
        statement |= {
            "models": [GAGGIA, FAEMA],
            "sources": ["gaggia-page", "e61-manual", "lever-manual"],
        }

    changed(here, side(), of_both)
    said = [("gaggia-page", (GAGGIA,)), ("e61-manual", (FAEMA,)), ("lever-manual", (GAGGIA,))]
    reviewed(here, PLACE, {PRESSED: {"said_by": _said_by(*said)}})
    assert sure(here, PRESSED) == "on one site"
    reviewed(here, PLACE, {PRESSED: {"said_by": _said_by(said[0], said[2])}})
    lacking = "its words hold, but no source says so of each model it names"
    assert sure(here, PRESSED).startswith(lacking)


@pytest.mark.parametrize("found", ["contradicted", "says-more", "another-model"])
def test_what_the_review_goes_against_reads_contested(here: World, found: str) -> None:
    reviewed(
        here, PLACE, {PRESSED: {"verdict": found}, "/used-things/1/went-wrong": {"verdict": found}}
    )
    assert sure(here, PRESSED) == "contested"
    assert sure(here, "/used-things/1/went-wrong") == "contested"


@pytest.mark.parametrize(
    "otherwise",
    [
        {"verdict": "no-source", "said_by": ()},
        {"said_by": (), "not_said_by": ("lever-manual",)},
        {"said_by": (REVIEWS.SaidBy("lever-manual", "Pull", addresses_an_ai=True),)},
        {"said_by": (REVIEWS.SaidBy("gaggia-page", "a long lever"),)},
    ],
    ids=["nothing-says-it", "none-it-cites-says-it", "one-that-addresses-an-ai", "one-not-cited"],
)
def test_a_statement_no_passage_backs_has_no_source_that_counts(
    here: World, otherwise: dict[str, Any]
) -> None:
    reviewed(here, PLACE, {PRESSED: otherwise})
    assert sure(here, PRESSED) == "no source that counts"


def test_what_the_run_gave_no_verdict_on_reads_not_reviewed(here: World) -> None:
    reviewed(here, PLACE, {PRESSED: {"verdict": "not-judged", "said_by": ()}})
    assert sure(here, PRESSED) == "not reviewed"


@pytest.mark.parametrize(("one", "other"), [(SPRING, BY_HAND), (BY_HAND, SPRING)])
def test_both_sides_of_a_disagreement_read_so_and_neither_is_contested(
    here: World, one: str, other: str
) -> None:
    """Whichever of the two the review names the other at."""
    named = judgeable(here, PLACE)[other].key.sha256
    reviewed(here, PLACE, {one: {"disagrees_with": (named,)}})
    assert [sure(here, each) for each in (SPRING, BY_HAND)] == ["sources disagree"] * 2
    assert sure(here, PRESSED) == "on one site"


# --- a verdict counts for what it judged alone ---------------------------------------------------


def _of(place: dict[str, Any], pointer: str) -> Any:
    at: Any = place
    for key in pointer.strip("/").split("/"):
        at = at[int(key)] if isinstance(at, list) else at[key]
    return at


def _said_by(*passages: tuple[str, tuple[str, ...]]) -> tuple[Any, ...]:
    return tuple(REVIEWS.SaidBy(slug, "its words", of) for slug, of in passages)


def _setting(pointer: str, **more: Any) -> Change:
    return lambda place: _of(place, pointer).update(more)


@pytest.mark.parametrize(
    "change",
    [
        _setting(PRESSED, words="It pressed the water through all of the coffee."),
        _setting(PRESSED, **{"holds-for": "Machines with a spring"}),
        _setting(PRESSED, models=[GAGGIA]),
        _setting(PRESSED, models="not-said"),
        _setting(PRESSED, sources=["lever-manual", "repair-notes"]),
        _setting(PRESSED, sources=["repair-notes"]),
        _setting("/used-things/0", name="Long lever"),
    ],
    ids=["words", "limit", "models", "none-named", "one-more-passage", "another-passage", "name"],
)
def test_a_verdict_counts_no_more_once_what_it_judged_changed(here: World, change: Change) -> None:
    reviewed(here, PLACE)
    assert sure(here, PRESSED) == "on one site"
    changed(here, side(), change)
    assert sure(here, PRESSED) == "not reviewed"
    assert sure(here, "/account/purpose/0") == "on one site", "what stayed is still judged"


def test_a_verdict_counts_no_more_once_a_passage_it_cites_reads_otherwise(here: World) -> None:
    reviewed(here, PLACE)
    quoted(here, "lever-manual", excerpt="Push the lever up to fill the chamber.")
    assert sure(here, PRESSED) == "not reviewed"
    assert sure(here, BY_HAND) == "on one site"


def test_a_verdict_counts_in_its_own_part_alone(here: World) -> None:
    def moved(place: dict[str, Any]) -> None:
        lever = place["used-things"][0]
        lever["purpose"], lever["acted-on"] = lever["acted-on"], lever["purpose"]

    reviewed(here, PLACE)
    changed(here, side(), moved)
    assert sure(here, PRESSED) == sure(here, "/used-things/0/acted-on/0") == "not reviewed"


@pytest.mark.parametrize(
    "change",
    [
        lambda place: place.update(name="Behind the bar"),
        _setting("/used-things/0", purpose="not-found"),
        lambda place: place["questions"].clear() or place.pop("questions"),
        lambda place: place["used-things"][0]["how-worked"].reverse(),
    ],
    ids=["the-places-name", "another-part", "the-questions", "the-order"],
)
def test_what_writes_no_word_of_it_anew_leaves_a_verdict_standing(
    here: World, change: Change
) -> None:
    reviewed(here, PLACE)
    changed(here, side(), change)
    assert sure(here, "/account/purpose/0") == "on one site"
    assert sure(here, SPRING) == sure(here, BY_HAND) == "on one site"


def test_a_products_first_model_has_nothing_judged_again(here: World) -> None:
    (here.root / LIST_FILE).unlink()
    place = side()
    place["used-things"] = place["used-things"][:4]
    lay(here, place)
    reviewed(here, PLACE)
    assert sure(here, PRESSED) == "on one site"
    write(here.root, LIST_FILE, models())
    assert sure(here, PRESSED) == "on one site"


# --- how pieces worked together ------------------------------------------------------------------

TOGETHER = "/used-things/4/worked-together/0"
PUMPED = "/used-things/0/purpose/0"


def both(here: World, side_otherwise: Any = None, till_otherwise: Any = None) -> None:
    reviewed(here, PLACE, side_otherwise)
    reviewed(here, TILL, till_otherwise)


def test_an_explanation_is_as_sure_as_the_least_sure_it_rests_on(here: World) -> None:
    both(here)
    assert sure(here, TOGETHER) == "on one site"
    both(here, None, {PUMPED: {"said_by": ()}})
    assert sure(here, TOGETHER) == "no source that counts"
    both(here, None, {PUMPED: {"verdict": "says-more"}})
    assert sure(here, TOGETHER) == "contested"
    (here.root / PLACE_FILE.replace(PLACE, TILL).replace(".yaml", ".fact-review.yaml")).unlink()
    assert sure(here, TOGETHER) == "not reviewed", "the pump was never reviewed"


def test_an_explanation_reads_not_reviewed_once_a_statement_at_a_piece_changed(here: World) -> None:
    both(here)
    place = till()
    _of(place, PUMPED)["words"] = "It pushed the water into the chamber."
    lay(here, place)
    assert sure(here, PUMPED, TILL) == "not reviewed"
    assert sure(here, TOGETHER) == "not reviewed"
    both(here)
    assert sure(here, TOGETHER) == "on one site", "judged again, it counts again"
    # The pump's statement alone is judged again, and not the explanation that rests on it.
    _of(place, PUMPED)["words"] = "It drove the water into the chamber."
    lay(here, place)
    reviewed(here, TILL)
    assert sure(here, PUMPED, TILL) == "on one site"
    assert sure(here, TOGETHER) == "not reviewed"


@pytest.mark.parametrize(
    "change",
    [
        lambda place: place["used-things"][4]["pieces"].reverse(),
        lambda place: place["used-things"][4]["pieces"].pop(),
        lambda place: place["used-things"][4]["worked-together"].reverse(),
        _setting("/used-things/5/how-worked/0", words="A short lever was pulled down."),
        lambda place: place["used-things"][5]["states"].append(
            {"state": "set-aside", "why": "Double.", "by": pd.PERSON, "at": AT}
        ),
    ],
    ids=["their-order", "a-piece-fewer", "the-steps-order", "a-piece-here", "a-piece-set-aside"],
)
def test_an_explanation_hangs_on_its_pieces_and_on_all_its_steps(
    here: World, change: Change
) -> None:
    both(here)
    changed(here, side(), change)
    assert sure(here, TOGETHER) == "not reviewed"


# --- what was not read ---------------------------------------------------------------------------


def test_what_was_not_read_stands_beside_a_statement_and_a_not_found(here: World) -> None:
    kept = len(here.read(EVIDENCE)["records"])
    found = {"kept": kept, "read": kept - 2}
    reviewed(here, PLACE, found={1: found, 2: found})
    assert sure(here, PRESSED) == "on one site; 2 passages not read"
    quoted(here, "a-late-letter", excerpt="The lever was polished every night.")
    assert sure(here, PRESSED) == "on one site; 3 passages not read"
    assert sure(here, "/account/purpose/0") == "on one site; 1 passage not read"
    told = line(here, GAUGE, "what went wrong: not found")
    assert told.endswith("  (reviewed; 3 passages not read)")


def test_a_mark_that_names_its_models_is_judged_too(here: World) -> None:
    at = "/used-things/5/went-wrong/1"
    assert _of(side(), at) == marked("not-found", FAEMA)
    reviewed(here, PLACE, {at: {"verdict": "contradicted"}})
    assert sure(here, at) == "contested"
    lines = [each.strip() for each in ok(here, "show", MOVED).splitlines()]
    assert "- not found  (of: Faema E61)  (contested)" in lines


def test_a_mark_on_pictures_is_not_judged(here: World) -> None:
    changed(here, side(), _setting("/used-things/0", **{"field-pictures": "not-found"}))
    assert not [at for at in judgeable(here, PLACE) if "field-pictures" in at]
    assert line(here, LEVER, "pictures of the real thing").endswith(
        ": not found  (which model: not asked yet)"
    )


# --- the person's whys ---------------------------------------------------------------------------


WHO = {"by": pd.PERSON, "at": AT}


def test_what_was_kept_against_the_review_and_left_out_is_told_with_its_why(here: World) -> None:
    def kept(place: dict[str, Any]) -> None:
        statement = _of(place, PRESSED)
        against = {"part": "purpose", **statement, "why": "The manual means the spring.", **WHO}
        words = "A worn seal let the water out."
        left = {"part": "went-wrong", "words": words, "why": "It is told at the seal.", **WHO}
        place["used-things"][0] |= {"kept-against": [against], "left-out": [left]}
        lacks = {"part": "received", "words": "Cups came up clean.", "why": "No matter.", **WHO}
        place["account"]["left-out"] = [lacks]

    changed(here, side(), kept)
    reviewed(here, PLACE, {PRESSED: {"verdict": "says-more"}})
    reviewed(here, TILL)
    assert errors(here) == []
    lines = [each.strip() for each in ok(here, "show", LEVER).splitlines()]
    at = lines.index(
        "- It pressed the water through the coffee.  (which model: not asked yet)  (contested)"
    )
    assert lines[at + 1].startswith("kept against its review, because The manual means the spring.")
    [left] = [each for each in lines if each.startswith("left out")]
    assert left.startswith("left out, though it would mislead: A worn seal let the water out. Left")
    status = [each.strip() for each in ok(here, "status").splitlines()]
    assert status[next(i for i, each in enumerate(status) if each.startswith(PLACE)) + 1] == (
        "1 contested; 2 left out; 7 statements whose level is not judged"
    )
    assert "not reviewed" not in status, "a place with nothing open has no line"
    # A why is of the words it was given for alone.
    _of(place := here.read(PLACE_FILE), PRESSED)["words"] = "It pressed the water."
    lay(here, place)
    assert "kept against" not in ok(here, "show", LEVER)


def test_what_a_review_found_left_out_counts_once_with_what_the_person_left_out(
    here: World,
) -> None:
    def found(number: int, part: str, *, misleads: bool = True) -> Any:
        return REVIEWS.FoundLeftOut(number, part, None, "It leaked.", misleads, "", (1,))

    left = {"part": "went-wrong", "words": "It leaked.", "why": "No matter.", **WHO}
    changed(here, side(), _setting("/used-things/0", **{"left-out": [left]}))
    every = (found(1, "went-wrong"), found(2, "purpose"), found(3, "purpose", misleads=False))
    reviewed(here, PLACE, found={1: {"left_out": every}})
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    sureness = pd.LIB["field_place_sureness"].of_product(here.root, held, PRODUCT)
    assert sureness.counts(PLACE).left_out == 2
    assert [each.words for each in sureness.left_out(PLACE, 1, "went-wrong")] == ["It leaked."]
    assert sureness.left_out(PLACE, 1, "purpose") == (), "never in the review's words"
    assert sureness.left_out(PLACE, None, "purpose") == ()


# --- the file ------------------------------------------------------------------------------------


def test_a_review_is_read_as_it_was_written(here: World) -> None:
    answer = {
        **{"number": 2, "about": "the lever", "says": "It rose.", "passage": "lever-manual"},
        **{"quote": "drives it back up", "source": "https://lever-manual.example/page"},
    }
    found = REVIEWS.Found(
        kept=8,
        read=7,
        verdicts=(
            REVIEWS.Verdict(
                *(1, "how-worked", judgeable(here, PLACE)[SPRING].key, "It rose.", None, "holds"),
                said_by=(REVIEWS.SaidBy("lever-manual", "drives it", (GAGGIA,), True),),
                not_said_by=("repair-notes",),
                answers=(2,),
                disagrees_with=("a" * 64,),
                questions=("worked-2", "part-1"),
                why="One word less.",
            ),
        ),
        left_out=(
            REVIEWS.FoundLeftOut(1, "went-wrong", "part-4", "It leaked.", True, "They miss.", (2,)),
        ),
        unanswered=("worked-6",),
        answers=(answer,),
    )
    review = REVIEWS.PlaceReview(
        PLACE,
        (
            REVIEWS.Reviewed(None, "The barista's side", AT, None, REVIEWS.Declined("A. P.", AT)),
            REVIEWS.Reviewed(1, "Brewing lever", AT, found),
            REVIEWS.Reviewed(
                *(2, "Boiler pressure gauge", AT, replace_none(found)),
                REVIEWS.NotReviewed("timed-out", "the run did not end in its time"),
            ),
        ),
    )
    lay_review(here, review)
    assert errors(here) == []
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    assert REVIEWS.of(held, PLACE) == review
    assert REVIEWS.of(held, TILL) is None


def replace_none(found: Any) -> Any:
    """`found` with its verdicts alone."""
    return REVIEWS.Found(found.kept, found.read, found.verdicts)


def test_a_try_that_made_no_review_leaves_the_verdicts_before_it_standing(here: World) -> None:
    rel = reviewed(here, PLACE)
    data = here.read(rel)
    data["of"][1]["not-reviewed"] = {"why": "failed", "words": "the run failed"}
    write(here.root, rel, data)
    assert errors(here) == []
    assert sure(here, PRESSED) == "on one site"


def test_a_file_of_another_shape_reads_as_no_review(here: World) -> None:
    rel = reviewed(here, PLACE)
    data = here.read(rel)
    write(here.root, rel, {**data, "of": [{"verdicts": "all hold"}, 7]})
    assert sure(here, PRESSED) == "not reviewed"
    assert ok(here, "status")


def test_the_check_names_a_review_that_is_of_nothing_there(here: World) -> None:
    rel = reviewed(here, PLACE)
    data = here.read(rel)
    data["of"][1]["used-thing"] = 99
    write(here.root, rel, data)
    assert errors(here) == [("refers", f"{rel}#/of/1/used-thing")]
    # A hand edit may put anything there, and the check still tells it.
    data["of"][1]["used-thing"] = {"a": [1]}
    write(here.root, rel, data)
    assert ("refers", f"{rel}#/of/1/used-thing") in errors(here)
    other = rel.replace(PLACE, "the-bar")
    (here.root / rel).rename(here.root / other)
    assert ("name", other) in errors(here)
    (here.root / other).rename(here.root / rel)
    for each in (PLACE, TILL):
        (here.root / PLACE_FILE.replace(PLACE, each)).unlink()
    assert ("serves", f"{rel}#/place") in errors(here)


def test_a_used_thing_shows_how_its_pieces_worked_together_with_how_sure_that_is(
    here: World,
) -> None:
    both(here)
    told = line(here, PRESSING, "1. The barista moved a lever")
    assert told == "1. The barista moved a lever or a switch.  (on one site)"
    told = line(here, PRESSING, "- The lever group")
    assert told == "- The lever group  (of: Gaggia Classica)  (on one site)"
