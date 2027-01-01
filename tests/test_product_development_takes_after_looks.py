"""When what an element takes after needs a look (product-development DEC-016 point 4): each change
of the field that asks for one, with what it said before and what it says now, told alike by the
status, the check and `show`; each that asks for none; the person's answers, that one or several
links still hold, with why, or a change of the link, after which what was set aside asks no more; a
gap filled, which asks only where the guide says so as it is written; and no drawing listed for any
of it."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER, PLACE, lay, with_a_place
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST_FILE,
    MOVED,
    MUSEUM,
    PRESSING,
    PUMP,
    SHOWED,
    TILL,
    marked,
    models,
    said_of,
)
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_sketch_check import PRODUCT as SKETCHED
from tests.test_product_development_sketch_check import product
from tests.test_product_development_sketch_save import (
    CONTAINED,
    with_a_page_to_save,
    with_its_page_saved,
)
from tests.test_product_development_takes_after import (
    FILE,
    FILE_ID,
    HALL,
    MEND,
    NOTE,
    POCKET,
    PULL,
    TAKE,
    TURN,
    WHEEL,
    WHY,
    errors,
    hall,
    in_part,
    kept,
    links,
    with_two_elements,
    written,
)

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_PRESSING = f"{WHEEL}:{PRESSING}"
STILL = ("--because", "The wheel was always meant to be pulled down")

PULLED = "It was pulled down, and a spring drove it back up."
FLEW = said_of("Let go too early, it flew up.", "repair-notes")


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its models and its places, a hall, and two elements."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    return world


def listed(here: World) -> dict[str, str]:
    """What the status lists as needing a look, each link by its name with why, after holding that
    the check warns of the same and that nothing is an error."""
    lines = ok(here, "status").splitlines()
    found: dict[str, str] = {}
    if "    needs a look:" in lines:
        for line in lines[lines.index("    needs a look:") + 1 :]:
            if not line.startswith("      "):
                break
            name, _, why = line.strip().partition("  takes-after link: ")
            assert why, f"no link: {line}"
            found[name] = why
    warned = [each for each in pd.LIB["checks"].check(here.root).findings if each.label == "look"]
    assert {each.message.split("`")[1] for each in warned} == set(found)
    for each in warned:
        name = each.message.split("`")[1]
        assert (
            each.message.partition("needs a look: ")[2].partition("; change it")[0] in found[name]
        )
        assert f"`pkit product confirm {name} --because <reason>`" in each.message
        assert each.location.startswith(f"{FILE}#/links/")
    assert errors(here) == []
    return found


def why_listed(here: World, name: str) -> str:
    found = listed(here)
    assert list(found) == [name]
    return found[name]


def aside(here: World, thing: str, *more: str) -> str:
    return ok(here, "place_set_aside", "--unreviewed", thing, *WHY, *more, DECIDED)


def listing(here: World, *drafts: dict[str, Any]) -> str:
    """Write a change of the field's list of models."""
    done = here.run("models_draft", PRODUCT, given=json.dumps({"models": list(drafts)}))
    assert done.code == 0, done.err
    return ok(here, "models_write", PRODUCT, DECIDED)


def model_aside(here: World, model: str, instead: str | None = None) -> None:
    by = {} if instead is None else {"replaced-by": instead}
    listing(here, {"id": model, "set-aside": {"why": "It was found double", **by}})


def confirms(here: World, *names: str) -> str:
    return ok(here, "confirm", *names, *STILL, DECIDED)


# --- what asks for a look, with what was said before and what is said now -------------------------


def _changed_words(here: World) -> None:
    in_part(here, "how-worked", said_of("It was pushed up by hand.", "lever-manual"))


def _gone(here: World) -> None:
    in_part(here, "purpose", {"mark": "not-found", "models": [GAGGIA]})


def _joined(here: World) -> None:
    in_part(here, "went-wrong", {"words": FLEW["words"], "sources": FLEW["sources"]}, _STUCK)


_STUCK = said_of("It stuck when cold.", "repair-notes")


def _now_of_models(here: World) -> None:
    in_part(here, "went-wrong", said_of(FLEW["words"], "repair-notes", GAGGIA))


def _another_limit(here: World) -> None:
    first = {**said_of(PULLED, "lever-manual"), "holds-for": "Machines of 1961"}
    second = said_of("It was held down, then pushed up by hand.", "lever-manual")
    in_part(here, "how-worked", first, second)


SAYS_OTHERWISE: dict[str, tuple[Callable[[World], None], str, str]] = {
    "changed words": (
        _changed_words,
        f'on how it was worked or ran, of Brewing lever: it said "{PULLED}" (holds for: Machines',
        '"It was pushed up by hand." (model not said)',
    ),
    "gone": (_gone, "on what it was for, of Brewing lever: it said", "nothing"),
    "another joined": (
        _joined,
        'on what went wrong, of Brewing lever: it said "Let go too early, it flew up."',
        'yet) (not reviewed) and "It stuck when cold." (model not said) (not reviewed)',
    ),
    "its models": (
        _now_of_models,
        '"Let go too early, it flew up." (which model: not asked yet)',
        '"Let go too early, it flew up." (of: Gaggia Classica)',
    ),
    "its limit": (_another_limit, "(holds for: Machines with a spring)", "Machines of 1961)"),
}


@pytest.mark.parametrize("case", SAYS_OTHERWISE)
def test_a_statement_changed_gone_or_joined_lists_the_link_with_before_and_now(
    here: World, case: str
) -> None:
    change, before, now = SAYS_OTHERWISE[case]
    links(here, WHEEL, LEVER)
    assert listed(here) == {}
    change(here)
    why = why_listed(here, WHEEL_LEVER)
    assert why.startswith(f"the field says otherwise of `{LEVER}` than when you last answered, on ")
    said, _, says = why.partition(", and now says ")
    assert before in said
    assert now in says
    assert f"needs a look: {why}" in [line.strip() for line in ok(here, "show", WHEEL).splitlines()]
    assert f"needs a look: {why}" in ok(here, "show", FILE_ID)


def test_the_write_that_changes_the_field_says_that_the_link_needs_a_look(here: World) -> None:
    links(here, WHEEL, LEVER)
    out = in_part(here, "how-worked", said_of("It was pushed up by hand.", "lever-manual"))
    assert f"the takes-after link `{WHEEL_LEVER}` needs a look: the field says otherwise" in out
    assert "or drop it, `drop`, or confirm that it still holds" in out


@pytest.mark.parametrize("number", [1, 2, 3], ids=["a-repair", "a-dance", "a-garment"])
def test_a_thing_of_any_kind_asks_alike(here: World, number: int) -> None:
    thing = (MEND, TURN, POCKET)[number - 1]
    links(here, NOTE, thing)
    purpose = [said_of("It was done otherwise in the next village.", "bar-history")]
    written(here, HALL, {"used-things": [{"number": number, "purpose": purpose}]})
    assert "in the next village" in why_listed(here, f"{NOTE}:{thing}")


def test_a_control_asks_for_its_pieces_and_for_how_they_worked_together(here: World) -> None:
    links(here, WHEEL, PRESSING)
    in_part(here, "acted-on", said_of("The switch acted on a valve.", "switch-leaflet"), number=6)
    assert f"otherwise of `{MOVED}` than" in why_listed(here, WHEEL_PRESSING)
    confirms(here, WHEEL_PRESSING)
    steps = ["The water was pressed through the coffee.", "The barista let go."]
    written(here, PLACE, {"used-things": [{"number": 5, "worked-together": steps}]})
    why = why_listed(here, WHEEL_PRESSING)
    assert "on how its pieces worked together, of Pressing the water: it said " in why
    assert why.endswith(
        'and now says "The water was pressed through the coffee." (not reviewed) and "The barista '
        'let go." (not reviewed)'
    )


def test_a_piece_the_thing_is_no_longer_made_of_is_said_so(here: World) -> None:
    links(here, WHEEL, PRESSING)
    pieces = {"number": 5, "pieces": [MOVED, SHOWED]}
    written(here, PLACE, {"used-things": [pieces]})
    why = why_listed(here, WHEEL_PRESSING)
    assert "and now says nothing, since it is a piece of the thing no longer" in why


def test_what_is_set_aside_lists_the_link(here: World) -> None:
    links(here, WHEEL, PUMP)
    links(here, NOTE, PRESSING)
    aside(here, PUMP, "--replaced-by", LEVER)
    found = listed(here)
    assert list(found) == [f"{WHEEL}:{PUMP}", f"{NOTE}:{PRESSING}"]
    for why in found.values():
        assert why == (
            f"`{PUMP}` was set aside, because The hand tells it so, so what is said of The pump "
            f"counts no more, and `{LEVER}` takes its place"
        ), "the thing itself, and a piece, once and not again for each part it held"


def test_a_place_set_aside_lists_each_link_to_what_stood_there(here: World) -> None:
    links(here, WHEEL, PUMP)
    aside(here, TILL)
    why = why_listed(here, f"{WHEEL}:{PUMP}")
    assert why.startswith(f"`{TILL}` was set aside, because The hand tells it so")
    assert why.endswith("so what is said of The pump counts no more")


def test_a_model_meant_set_aside_with_none_in_its_stead_lists_the_link(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA, FAEMA)
    links(here, NOTE, MOVED, "--models", FAEMA)
    model_aside(here, GAGGIA)
    why = why_listed(here, f"{WHEEL}:{MOVED}")
    assert why == (
        f"the model `{GAGGIA}` was set aside, and nothing takes its place, because It was found "
        f"double"
    )


# --- what asks for nothing ------------------------------------------------------------------------


def _another_name(here: World) -> None:
    things = [{"number": 5, "name": "The press"}, {"number": 6, "name": "What the hand took"}]
    written(here, PLACE, {"name": "Behind the bar", "used-things": things})


def _another_source(here: World) -> None:
    words = "It pressed the water through the coffee."
    in_part(here, "purpose", said_of(words, "e61-manual"), number=5)


def _another_picture(here: World) -> None:
    written(here, PLACE, {"used-things": [{"number": 6, "field-pictures": "not-found"}]})


def _moved_to_a_gap(here: World) -> None:
    """What the control was for, now said of a piece that said nothing of it."""
    words = said_of("It pressed the water through the coffee.", "lever-manual")
    things = [{"number": 5, "purpose": "not-found"}, {"number": 6, "purpose": [words]}]
    written(here, PLACE, {"used-things": things})


def _moved_beside_another(here: World) -> None:
    """What went wrong with the control, now said of a piece that said something of that."""
    flew = said_of("Let go too early, a lever flew up.", "repair-notes", LEVERS)
    leaked = said_of("Its seal leaked.", "museum-page", MUSEUM)
    went = [flew, leaked, marked("not-found", FAEMA)]
    things = [{"number": 5, "went-wrong": "not-found"}, {"number": 6, "went-wrong": went}]
    written(here, PLACE, {"used-things": things})


def _a_gap(here: World) -> None:
    in_part(here, "showed-effect", said_of("A drop fell.", "lever-manual"), number=7)


def _a_model_for_another(here: World) -> None:
    model_aside(here, GAGGIA, FAEMA)


def _another_thing(here: World) -> None:
    in_part(here, "how-worked", said_of("It was pushed up by hand.", "lever-manual"))


ASKS_NOTHING: dict[str, Callable[[World], None]] = {
    "a name": _another_name,
    "a source": _another_source,
    "a picture": _another_picture,
    "moved to a piece that said nothing": _moved_to_a_gap,
    "moved to a piece beside another statement": _moved_beside_another,
    "a gap filled": _a_gap,
    "a model for another": _a_model_for_another,
    "a thing not taken after": _another_thing,
}


@pytest.mark.parametrize("case", ASKS_NOTHING)
def test_what_changes_nothing_the_link_is_compared_by_lists_none(here: World, case: str) -> None:
    links(here, WHEEL, PRESSING)
    links(here, NOTE, MOVED, "--models", GAGGIA)
    before = (here.root / f"{pd.LOCATION}/products/{PRODUCT}/{PLACE}.yaml").read_bytes()
    listed_models = (here.root / LIST_FILE).read_bytes()
    ASKS_NOTHING[case](here)
    after = (here.root / f"{pd.LOCATION}/products/{PRODUCT}/{PLACE}.yaml").read_bytes()
    assert (after, (here.root / LIST_FILE).read_bytes()) != (before, listed_models)
    assert listed(here) == {}


def test_a_statement_moved_and_then_changed_asks(here: World) -> None:
    links(here, WHEEL, PRESSING)
    _moved_beside_another(here)
    in_part(here, "went-wrong", said_of("Its seal dried out.", "museum-page", MUSEUM), number=6)
    assert '"Its seal dried out."' in why_listed(here, WHEEL_PRESSING)


def test_a_statement_gone_asks_though_a_piece_said_the_same_all_along(here: World) -> None:
    words = said_of("It pressed the water through the coffee.", "lever-manual")
    in_part(here, "purpose", words, number=6)
    links(here, WHEEL, PRESSING)
    assert listed(here) == {}
    written(here, PLACE, {"used-things": [{"number": 5, "purpose": "not-found"}]})
    why = why_listed(here, WHEEL_PRESSING)
    assert '"It pressed the water through the coffee."' in why
    assert why.endswith("and now says nothing")


def test_a_statement_moved_to_a_gap_asks_once_another_stands_in_its_stead(here: World) -> None:
    links(here, WHEEL, PRESSING)
    moved = said_of("It pressed the water through the coffee.", "lever-manual")
    warmed = said_of("It warmed the water.", "lever-manual")
    things = [{"number": 5, "purpose": [warmed]}, {"number": 6, "purpose": [moved]}]
    written(here, PLACE, {"used-things": things})
    assert '"It warmed the water."' in why_listed(here, WHEEL_PRESSING)


def test_a_statement_moved_to_a_gap_and_then_changed_asks(here: World) -> None:
    links(here, WHEEL, PRESSING)
    _moved_to_a_gap(here)
    in_part(here, "purpose", said_of("It held the lever.", "lever-manual"), number=6)
    why = why_listed(here, WHEEL_PRESSING)
    assert f"otherwise of `{MOVED}` than" in why and '"It held the lever."' in why


def test_a_statement_of_a_model_not_meant_asks_only_a_link_in_general(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    links(here, NOTE, MOVED)
    pulled = said_of("A long lever was pulled down.", "gaggia-page", GAGGIA)
    in_part(
        here, "how-worked", pulled, said_of("A knob was turned.", "e61-manual", FAEMA), number=6
    )
    assert '"A knob was turned." (of: Faema E61)' in why_listed(here, f"{NOTE}:{MOVED}")


def test_the_first_list_of_models_lists_no_link_by_itself(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_place(here)
    ok(
        here,
        *("element_new_together", PRODUCT, DECIDED),
        *("--element", "order-wheel", "product", "Picks the drink"),
    )
    links(here, WHEEL, LEVER)
    first = {"name": "Gaggia Classica", "slug": "gaggia-classica", "kind": "type", "compared": True}
    listing(here, first)
    assert listed(here) == {}
    gaggia = f"{PRODUCT}--mo-001-gaggia-classica"
    in_part(here, "went-wrong", said_of(FLEW["words"], "repair-notes", gaggia))
    assert "(of: Gaggia Classica)" in why_listed(here, WHEEL_LEVER)


def test_a_retired_element_and_a_dropped_link_are_not_listed(here: World) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, LEVER)
    _changed_words(here)
    assert len(listed(here)) == 2
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)
    ok(here, "element_takes_after_drop", NOTE, LEVER, *WHY, DECIDED)
    assert listed(here) == {}
    stood = kept(here)
    assert "needs no look" in confirms(here, WHEEL_LEVER)
    assert kept(here) == stood


# --- the person's answer --------------------------------------------------------------------------


def test_the_person_says_that_a_link_still_holds_with_why_who_and_when(here: World) -> None:
    links(here, WHEEL, LEVER)
    _changed_words(here)
    asked = here.run("confirm", WHEEL_LEVER, *STILL)
    assert asked.code == 3
    assert f"Record that the takes-after link `{WHEEL_LEVER}` still holds, though" in asked.out
    assert '"It was pushed up by hand."' in asked.out
    assert "confirmations" not in kept(here)[0]
    done = here.run("confirm", WHEEL_LEVER, *STILL, DECIDED, who=pd.OTHER)
    assert done.code == 0, done.err
    [link] = kept(here)
    [confirmed] = link["confirmations"]
    assert (confirmed["because"], confirmed["by"]) == (STILL[1], pd.OTHER)
    assert confirmed["at"].startswith("2026-12-11T09:")
    assert (link["take"], "history" in link) == (PULL, False)
    assert listed(here) == {}
    told = ok(here, "show", WHEEL)
    assert f"still holds, confirmed by {pd.OTHER}, {confirmed['at']}: {STILL[1]}" in told
    in_part(here, "how-worked", said_of("It was turned.", "lever-manual"))
    why = why_listed(here, WHEEL_LEVER)
    assert '"It was pushed up by hand." (model not said), and now says "It was turned."' in why


def test_one_answer_covers_several_links_all_or_none(here: World) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, LEVER)
    links(here, NOTE, TURN)
    _changed_words(here)
    stood = kept(here)
    names = (f"{PRODUCT}--el-001-earlier-name:{LEVER}", f"{NOTE}:{LEVER}")
    for wrong in (f"{WHEEL}:{TURN}", f"{PRODUCT}--el-009-lamp:{LEVER}", f"{WHEEL}:"):
        assert here.run("confirm", *names, wrong, *STILL, DECIDED).code == 1
        assert kept(here) == stood
    out = confirms(here, *names, WHEEL_LEVER, f"{NOTE}:{TURN}")
    assert out.count("still holds: ") == 2, "one named twice is answered once"
    assert f"The takes-after link `{NOTE}:{TURN}` needs no look. Nothing recorded." in out
    assert [len(each.get("confirmations", ())) for each in kept(here)] == [1, 1, 0]
    assert listed(here) == {}


def test_a_link_and_a_record_are_answered_together(here: World) -> None:
    ok(here, "state_experience", PRODUCT, *pd.EXPERIENCE_WORDS, DECIDED)
    ok(here, "new_quality", PRODUCT, *pd.QUALITY_WORDS)
    again = ("--intended", "People feel at home.", *pd.EXPERIENCE_WORDS[2:])
    ok(here, "state_experience", PRODUCT, *again, DECIDED)
    links(here, WHEEL, LEVER)
    _changed_words(here)
    out = confirms(here, WHEEL_LEVER, f"{PRODUCT}--qu-001")
    assert out.count("still holds: ") == 2
    assert listed(here) == {}


def test_an_element_alone_names_no_link(here: World) -> None:
    links(here, WHEEL, LEVER)
    done = here.run("confirm", WHEEL, *STILL, DECIDED)
    assert done.code == 1
    assert f"`{WHEEL}:<used-thing>`" in done.err


def _thing_aside(here: World) -> None:
    aside(here, PUMP)


def _place_aside(here: World) -> None:
    aside(here, TILL)


def _model_gone(here: World) -> None:
    model_aside(here, FAEMA)


@pytest.mark.parametrize("answer", ["confirm", "change"])
@pytest.mark.parametrize("case", [_thing_aside, _place_aside, _model_gone])
def test_a_link_that_holds_though_something_was_set_aside_is_quiet_after(
    here: World, case: Callable[[World], None], answer: str
) -> None:
    """The link to the pump, and one to the control it is a piece of."""
    links(here, WHEEL, PUMP, "--models", FAEMA)
    links(here, NOTE, PRESSING, "--models", FAEMA, GAGGIA)
    case(here)
    found = listed(here)
    assert list(found) == [f"{WHEEL}:{PUMP}", f"{NOTE}:{PRESSING}"]
    if answer == "confirm":
        confirms(here, *found)
    else:
        for name in found:
            more = ("--take", "One pull", *WHY, DECIDED)
            ok(here, "element_takes_after_change", *name.split(":"), *more)
    assert listed(here) == {}
    _another_name(here)
    assert listed(here) == {}


def test_what_is_set_aside_after_an_answer_asks_again(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA, FAEMA)
    model_aside(here, FAEMA)
    confirms(here, f"{WHEEL}:{MOVED}")
    assert kept(here)[0]["models-set-aside"] == [FAEMA]
    model_aside(here, GAGGIA)
    why = why_listed(here, f"{WHEEL}:{MOVED}")
    assert GAGGIA in why
    assert FAEMA not in why
    ok(here, "element_takes_after_change", WHEEL, MOVED, "--in-general", *WHY, DECIDED)
    assert "models-set-aside" not in kept(here)[0]
    assert listed(here) == {}


def test_a_change_of_the_link_answers_and_one_of_nothing_does_not(here: World) -> None:
    links(here, WHEEL, LEVER)
    _changed_words(here)
    ok(here, "element_takes_after_change", WHEEL, LEVER, *TAKE, *WHY, DECIDED)
    assert list(listed(here)) == [WHEEL_LEVER]
    ok(here, "element_takes_after_change", WHEEL, LEVER, "--take", "One push", *WHY, DECIDED)
    assert listed(here) == {}


def test_an_answer_says_what_the_file_of_links_waits_with(here: World) -> None:
    links(here, WHEEL, LEVER)
    repo = GitRepo.init(here.root)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "all of it")
    piece = [{"number": 1, "pieces": ["The spring"]}, {"name": "The spring"}]
    written(here, PLACE, {"used-things": piece})
    _changed_words(here)
    told = confirms(here, WHEEL_LEVER).partition("To commit together, in one commit: ")[2]
    assert f"`{pd.LOCATION}/products/{PRODUCT}/{PLACE}.yaml`" in told


# --- a gap filled that the guide says to ask about ------------------------------------------------

CLICK = said_of("It went back at once, with a click.", "lever-manual")


def drafts_a_gap(here: World) -> str:
    draft = {"used-things": [{"number": 1, "showed-effect": [CLICK]}]}
    return ok(here, "place_draft", PLACE, given=json.dumps(draft))


@pytest.mark.parametrize(
    ("flag", "why"),
    [
        ("--goes-against", "goes against what to take"),
        ("--answers-request", "answers what a request showed as not found"),
    ],
)
def test_a_gap_filled_asks_where_the_guide_says_so_until_the_person_answers(
    here: World, flag: str, why: str
) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, LEVER)
    out = drafts_a_gap(here)
    named = f'{WHEEL_LEVER}, to take "{PULL}": what showed the effect, of Brewing lever'
    assert named in [line.strip() for line in out.splitlines()]
    asked = here.run("place_write", "--unreviewed", PLACE, flag, WHEEL_LEVER)
    assert asked.code == 3
    assert f"`{WHEEL_LEVER}` then needs a look: this {why.replace('a req', 'a sketch req')}." in (
        asked.out
    )
    ok(here, "place_write", "--unreviewed", PLACE, flag, WHEEL_LEVER, DECIDED)
    found = why_listed(here, WHEEL_LEVER)
    assert found == (
        f"what was newly written of `{LEVER}` {why}, on what showed the effect, of Brewing lever: "
        f'it said nothing, and now says "{CLICK["words"]}" (model not said) (not reviewed)'
    )
    [gap] = kept(here)[0]["gaps"]
    assert (gap["used-thing"], gap["part"], gap["by"]) == (LEVER, "showed-effect", pd.PERSON)
    confirms(here, WHEEL_LEVER)
    assert "gaps" not in kept(here)[0]
    assert listed(here) == {}


def test_a_gap_asked_about_stays_listed_whatever_becomes_of_what_filled_it(here: World) -> None:
    links(here, WHEEL, LEVER)
    drafts_a_gap(here)
    ok(here, "place_write", "--unreviewed", PLACE, "--goes-against", WHEEL_LEVER, DECIDED)
    in_part(here, "showed-effect", marked("not-found", GAGGIA))
    why = why_listed(here, WHEEL_LEVER)
    assert "goes against what to take, on what showed the effect" in why
    ok(here, "element_takes_after_change", WHEEL, LEVER, "--take", "One push", *WHY, DECIDED)
    assert listed(here) == {}


@pytest.mark.parametrize("name", [f"{NOTE}:{LEVER}", f"{WHEEL}:{TURN}", WHEEL, "the wheel"])
def test_a_link_in_which_nothing_is_filled_is_not_asked_about(here: World, name: str) -> None:
    links(here, WHEEL, LEVER)
    drafts_a_gap(here)
    stood = pd.snapshot(here.root)
    done = here.run("place_write", "--unreviewed", PLACE, "--goes-against", name, DECIDED)
    assert done.code == 1
    assert f"fills no gap of `{name}`" in done.err
    assert pd.snapshot(here.root) == stood


def test_a_draft_says_nothing_of_links_where_it_fills_no_gap(here: World) -> None:
    links(here, WHEEL, LEVER)
    draft = {"used-things": [{"number": 1, "purpose": [CLICK]}]}
    assert "--goes-against" not in ok(here, "place_draft", PLACE, given=json.dumps(draft))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("gaps", [{"used-thing": LEVER, "part": "purpose", "why": "x", "by": "x", "at": "x"}]),
        ("gaps", []),
        ("models-set-aside", []),
        ("confirmations", [{"because": " ", "by": "x", "at": "2026-12-13T10:00:00+01:00"}]),
    ],
)
def test_the_schema_refuses_what_an_answer_never_writes(here: World, key: str, value: Any) -> None:
    links(here, WHEEL, LEVER)
    data = pd.kept(here, FILE)
    data["links"][0][key] = value
    write(here.root, FILE, data)
    assert ("data", FILE) in [(label, at.partition("#")[0]) for label, at in errors(here)]
    ok(here, "status")


# --- no drawing, and the page ---------------------------------------------------------------------


def test_no_drawing_needs_a_look_for_a_change_of_the_field(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A saved sketch and a kept view of a rider, who takes after a thing told otherwise since."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())
    here = product(tmp_path, monkeypatch, CONTAINED)
    with_a_page_to_save(here)
    with_its_page_saved(here)
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    [sketch] = held.of_kind("sketch")
    place = {**hall(), "id": f"{SKETCHED}--fp-001-village-hall"}
    for thing in place["used-things"]:
        del thing["purpose"]
    place["used-things"][1]["worked-together"] = ["One of them starts."]
    place["used-things"][1]["pieces"] = [f"{place['id']}--ut-001"]
    lay(here, place)
    rider, turn = f"{SKETCHED}--el-001-{CONTAINED[0][0]}", f"{place['id']}--ut-002"
    links(here, rider, turn)
    place["used-things"][1]["worked-together"] = ["All of them start."]
    lay(here, place)
    warned = [each for each in pd.LIB["checks"].check(here.root).findings if each.label == "look"]
    assert [each.message.split("`")[1] for each in warned] == [f"{rider}:{turn}"]
    assert "needs a look" not in ok(here, "show", sketch)


def test_the_explorer_names_a_link_that_needs_a_look(here: World) -> None:
    links(here, WHEEL, LEVER)
    _changed_words(here)
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    document = pd.LIB["explorer_document"].of(here.root, held, PRODUCT, None)
    [look] = document["looks"]
    assert (look["id"], look["kind"]) == (WHEEL_LEVER, "takes-after link")
    told = document["others"][WHEEL_LEVER]
    assert (told["name"], told["words"]) == ("order wheel after Brewing lever", PULL)
    assert told["concerns"] == [WHEEL]


def test_a_model_laid_aside_by_hand_with_a_circle_of_replacements_still_lists(here: World) -> None:
    """Two models, each said to take the other's place, leave none in their stead."""
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    data = models()
    for each, other in ((data["models"][1], FAEMA), (data["models"][2], GAGGIA)):
        state = {"state": "set-aside", "why": "x", "replaced-by": other, "by": pd.PERSON}
        each["states"].append({**state, "at": "2026-12-13T10:00:00+01:00"})
    write(here.root, LIST_FILE, data)
    assert f"the model `{GAGGIA}` was set aside" in ok(here, "status")
