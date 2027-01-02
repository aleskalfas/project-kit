"""What becomes of what a sketch request of product-development brought of the real things its
elements take after (DEC-016 points 2 to 4): a sketch says whether its sketcher said that it read
it, wherever it is shown, and hands back what differs and what more it suggests; a request that
draws the sketch again proposes the same lines, as the field then stands; a link is compared by a
statement of another model a request brought for it, and by no other; and the check finds a request
whose file of it is missing, and one that names what the product does not hold."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.product_development_brings import (
    AGAIN,
    LINKS_FILE,
    ORDER,
    SKETCH,
    WHEEL,
    brought,
    brought_file,
    cafe,
    name_of,
    reads,
    refused,
    requested,
    says,
    starts,
)
from tests.product_development_drawings import hand_back, page, part
from tests.product_development_field_place import EVIDENCE, LEVER, PLACE
from tests.product_development_models import FAEMA, GAGGIA, MOVED, SWITCH, said_of
from tests.product_development_viewer import FOLDER, PRODUCT
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, write
from tests.test_product_development_sketch_check import FOLDER as DRAWN_IN
from tests.test_product_development_sketch_check import drawn
from tests.test_product_development_takes_after import (
    MEND,
    PULL,
    WHY,
    errors,
    in_part,
    links,
)

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_MOVED = f"{WHEEL}:{MOVED}"
PULLED = "It was pulled down, and a spring drove it back up."
UNREAD = "its sketcher did not say that it read what its request brings of real things"

LONG_LEVER = said_of("A long lever was pulled down.", "gaggia-page", GAGGIA)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return cafe(tmp_path, monkeypatch)


@set_up_once
def wheel_brings(here: World, words: str, *more: str) -> None:
    """The order wheel takes after the brewing lever, and a request for it brings the statement that
    holds `words`, and `more` lines, with a sketcher started on it."""
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), words), *more)
    started = starts(here)
    assert started.code == 0, started.err


def saves(here: World, *more: str, request: str = ORDER) -> str:
    """Save the wheel drawn for `request`, whose hand-back holds the lines `more` too; what the save
    says."""
    number = request.split("--rq-")[1][:3]
    view = f"vw-{number}-el-001-a"
    told = hand_back(request, {view: {"shows": "From above"}}) + "".join(f"{e}\n" for e in more)
    drawn(here, page(part("order-wheel", view)), told)
    checked = here.run("sketch_check", request, "--from", str(here.root / DRAWN_IN))
    assert checked.code == 0, checked.out
    return ok(here, "sketch_add", request, "--from", str(here.root / DRAWN_IN))


def version(here: World, number: int = 1) -> dict[str, Any]:
    return kept(here, f"{FOLDER}/{SKETCH}/{SKETCH}.yaml")["versions"][number - 1]


# --- whether the sketcher said that it read it ----------------------------------------------------


def test_a_sketch_whose_hand_back_says_that_it_was_read_keeps_that(here: World) -> None:
    wheel_brings(here, PULLED)
    out = saves(here, "read-takes-after: true")
    assert version(here)["takes-after-read"] is True
    assert "does not say" not in out
    assert UNREAD not in ok(here, "show", SKETCH)
    assert UNREAD not in ok(here, "status")
    assert errors(here) == []


def test_a_sketch_whose_hand_back_does_not_say_so_is_shown_so_and_saved_all_the_same(
    here: World,
) -> None:
    wheel_brings(here, PULLED)
    out = saves(here)
    assert version(here)["takes-after-read"] is False
    assert (
        "Its hand-back does not say that the sketcher read what the request brings of real" in out
    )
    for shown in (
        *(ok(here, "show", each) for each in (SKETCH, PRODUCT, WHEEL)),
        ok(here, "status"),
    ):
        assert UNREAD in shown
    assert errors(here) == []


def test_a_sketch_whose_request_brought_nothing_says_nothing_of_it(here: World) -> None:
    requested(here)
    assert starts(here).code == 0
    saves(here)
    assert "takes-after-read" not in version(here)
    assert UNREAD not in ok(here, "show", SKETCH)


def test_what_the_lines_differ_in_and_suggest_is_told_to_the_person(here: World) -> None:
    wheel_brings(here, PULLED)
    out = saves(
        here,
        "read-takes-after: true",
        "differs-from-takes-after: [The words say a click and the lever had none]",
        "takes-after-suggests: [A spring under the wheel]",
    )
    head = "For whoever started the sketcher to tell the person"
    told = out.partition(head)[2].partition("does not keep:")[2]
    assert "differs from what was asked: The words say a click and the lever had none" in told
    assert "nobody asked for: A spring under the wheel" in told


def test_show_tells_what_a_request_and_its_sketch_were_given(here: World) -> None:
    wheel_brings(here, PULLED, "showed-effect")
    request = ok(here, "show", ORDER)
    saves(here, "read-takes-after: true")
    for shown in (request, ok(here, "show", SKETCH)):
        assert f"{WHEEL} takes after Brewing lever ({LEVER}), in general" in shown
        assert f"to take: {PULL}" in shown
        assert f'- how it was worked or ran, "{PULLED}"' in shown
        assert "- what showed the effect: not found in what research kept" in shown


# --- drawn again ----------------------------------------------------------------------------------


def redrawing(*more: str) -> tuple[str, ...]:
    words = ("--version", "1", "--slug", "again", "--asks", "Make it wider")
    return (SKETCH, *words, *more)


def again(here: World, *more: str) -> str:
    """The question that asks to draw the wheel again, then what the request it writes brings."""
    done = here.run("sketch_request_redraw", *redrawing(*more))
    assert done.code == 3, done.err
    ok(here, "sketch_request_redraw", *redrawing(*more), DECIDED)
    return done.out


def confirms(here: World, link: str = WHEEL_LEVER) -> None:
    ok(here, "confirm", link, "--because", "It still goes back", DECIDED)


def test_a_redraw_proposes_the_same_lines(here: World) -> None:
    wheel_brings(here, PULLED, "showed-effect")
    saves(here, "read-takes-after: true")
    question = again(here)
    assert PULLED in question
    assert brought(here, AGAIN) == brought(here), "the request before it keeps its own file"
    started = starts(here, AGAIN)
    assert started.code == 0, started.err
    assert errors(here) == []


def test_a_redraw_proposes_them_as_the_field_then_stands(here: World) -> None:
    """One statement changed and one unchanged, a question answered since, and one read for."""
    wheel_brings(here, "It pressed the water", "showed-effect", "worked-6")
    saves(here)
    stood = brought(here)
    in_part(here, "purpose", said_of("It let the water in.", "lever-manual"))
    in_part(here, "showed-effect", said_of("A drop fell.", "lever-manual"))
    confirms(here)
    reads(here, "Brewing lever")
    question = again(here)
    gone = "It pressed the water through the coffee."
    assert f'given before, and said by the field no longer: "{gone}"' in question
    [wheel] = brought(here, AGAIN)
    assert [each.get("words", each.get("nothing")) for each in wheel["lines"]] == [
        *("It let the water in.", "A drop fell.", "not-found")
    ]
    assert brought(here) == stood


def test_a_line_that_goes_against_their_words_stays_marked_until_it_reads_otherwise(
    here: World,
) -> None:
    links(here, WHEEL, LEVER)
    held, water = (name_of(says(here), words) for words in ("pushed up by hand", "in the chamber"))
    against = ("--goes-against", WHEEL_LEVER, held, water)
    requested(here, "--brings", WHEEL_LEVER, held, water, *against)
    assert starts(here).code == 0
    assert "goes against what to take" in ok(here, "show", ORDER)
    saves(here, "read-takes-after: true")
    in_part(here, "acted-on", said_of("The water in the cup.", "lever-manual"))
    confirms(here)
    question = again(here)
    assert question.count("which goes against what to take or the element's words") == 1
    marks = {each["words"]: each.get("goes-against") for each in brought(here, AGAIN)[0]["lines"]}
    assert marks == {
        "It was held down, then pushed up by hand.": True,
        "The water in the cup.": None,
    }
    assert errors(here) == []


def test_a_redraw_takes_what_is_given_in_place_of_what_came_along(here: World) -> None:
    wheel_brings(here, PULLED)
    saves(here)
    again(here, "--brings", WHEEL_LEVER, "worked-6")
    assert [each["asked"] for each in brought(here, AGAIN)[0]["lines"]] == ["worked-6"]


def test_a_redraw_brings_nothing_of_a_link_left_out_dropped_or_to_be_looked_at(
    here: World,
) -> None:
    wheel_brings(here, PULLED)
    saves(here)
    done = here.run("sketch_request_redraw", *redrawing("--brings-nothing-of", WHEEL_LEVER))
    assert "left out" in done.out
    in_part(here, "purpose", said_of("It let the water in.", "lever-manual"))
    done = here.run("sketch_request_redraw", *redrawing())
    assert "needs a look until you answer it" in done.out
    ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    assert "takes after" not in again(here)
    assert not (here.root / brought_file(AGAIN)).exists()


def test_a_redraw_asks_of_a_link_written_since(here: World) -> None:
    wheel_brings(here, PULLED)
    saves(here)
    links(here, WHEEL, MEND)
    said = refused(here, "sketch_request_redraw", *redrawing())
    assert f"{WHEEL}:{MEND}" in said
    assert f"  {WHEEL_LEVER}" not in said


def test_a_redraw_holds_back_a_line_named_since_as_addressing_an_ai(here: World) -> None:
    wheel_brings(here, PULLED, "worked-6")
    saves(here)
    reads(here, "The pump", addressing=["lever-manual"])
    question = again(here)
    assert "held back" in question
    assert PULLED not in question
    assert [each["asked"] for each in brought(here, AGAIN)[0]["lines"]] == ["worked-6"]


def test_a_redraw_tells_that_a_line_of_another_model_was_held_back(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    requested(here, "--brings", WHEEL_MOVED, name_of(says(here), "The switch clicked."))
    assert starts(here).code == 0
    saves(here)
    reads(here, "The pump", addressing=["switch-leaflet"])
    question = again(here)
    assert "The switch clicked." not in question
    assert "2 lines held back, since each rests on a passage that addresses an AI" in question


def test_a_redraw_brings_what_the_models_meant_say_by_now_in_place_of_another_ones(
    here: World,
) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    requested(here, "--brings", WHEEL_MOVED, name_of(says(here), "The switch clicked."))
    assert starts(here).code == 0
    saves(here)
    clicked = said_of("The switch clicked.", "switch-leaflet", SWITCH)
    rose = said_of("The lever rose.", "gaggia-page", GAGGIA)
    in_part(here, "showed-effect", clicked, rose, number=6)
    confirms(here, WHEEL_MOVED)
    again(here)
    assert [each["words"] for each in brought(here, AGAIN)[0]["lines"]] == ["The lever rose."]


# --- a statement of another model that was brought ------------------------------------------------


def _look(here: World) -> str:
    return ok(here, "status").partition("needs a look:")[2]


def test_a_brought_statement_of_another_model_lists_the_link_once_it_changes(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    turned = name_of(says(here), "A switch was turned.")
    requested(here, "--brings", WHEEL_MOVED, f"worked-2={turned}")
    assert _look(here) == ""
    in_part(
        here, "how-worked", LONG_LEVER, said_of("A knob was turned.", "e61-manual", FAEMA), number=6
    )
    look = _look(here)
    assert f"{WHEEL_MOVED}  takes-after link: the field says otherwise" in look
    before, _, now = look.partition(", and now says ")
    assert '"A switch was turned." (of: Faema E61)' in before
    assert '"A knob was turned." (of: Faema E61)' in now, "what stands in its stead is told"
    assert "needs a look: the field says otherwise" in starts(here).err
    confirms(here, WHEEL_MOVED)
    assert _look(here) == ""


def test_one_that_no_request_brought_lists_nothing(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    requested(here, "--brings", WHEEL_MOVED, name_of(says(here), "A long lever"))
    in_part(
        here, "how-worked", LONG_LEVER, said_of("A knob was turned.", "e61-manual", FAEMA), number=6
    )
    in_part(here, "acted-on", said_of("It moved a valve.", "switch-leaflet", SWITCH), number=6)
    assert _look(here) == ""


def test_one_written_since_the_person_last_answered_is_kept_as_it_is_brought(here: World) -> None:
    """The link did not keep it yet, and the request that brings it makes no look of its own."""
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    in_part(
        here, "how-worked", LONG_LEVER, said_of("A knob was turned.", "e61-manual", FAEMA), number=6
    )
    stood = kept(here, LINKS_FILE)["links"][0]
    requested(here, "--brings", WHEEL_MOVED, f"worked-2={name_of(says(here), 'A knob')}")
    [link] = kept(here, LINKS_FILE)["links"]
    assert "A knob was turned." in [each["words"] for each in link["said"][0]["how-worked"]]
    assert {**link, "said": stood["said"]} == stood
    assert _look(here) == ""
    assert starts(here).code == 0
    in_part(here, "how-worked", LONG_LEVER, number=6)
    assert '"A knob was turned."' in _look(here)


def test_it_stays_compared_after_an_answer_on_something_else(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    turned = name_of(says(here), "A switch was turned.")
    requested(here, "--brings", WHEEL_MOVED, f"worked-2={turned}")
    switch = said_of("A switch was turned.", "e61-manual", FAEMA)
    in_part(here, "how-worked", said_of("A lever rose.", "gaggia-page", GAGGIA), switch, number=6)
    confirms(here, WHEEL_MOVED)
    in_part(here, "how-worked", said_of("A lever rose.", "gaggia-page", GAGGIA), number=6)
    assert '"A switch was turned."' in _look(here)


# --- the check ------------------------------------------------------------------------------------


def test_the_check_finds_a_request_whose_file_is_missing_and_show_says_so(here: World) -> None:
    wheel_brings(here, PULLED)
    (here.root / brought_file()).unlink()
    assert errors(here) == [("takes-after", f"{FOLDER}/{ORDER}.yaml#/takes-after")]
    assert f"the file that holds it, {ORDER}.takes-after.yaml, is missing" in ok(
        here, "show", ORDER
    )


@pytest.mark.parametrize(
    ("key", "value", "label", "at"),
    [
        ("element", 9, "refers", "element"),
        ("used-thing", f"{PLACE}--ut-099", "refers", "used-thing"),
        ("used-thing", "teahouse--fp-001-the-bar--ut-001", "product", "used-thing"),
        ("models", [f"{PRODUCT}--mo-099-lost"], "refers", "models"),
        ("models", ["teahouse--mo-001-urn"], "product", "models"),
    ],
)
def test_the_check_finds_what_is_brought_of_what_the_product_does_not_hold(
    here: World, key: str, value: object, label: str, at: str
) -> None:
    wheel_brings(here, PULLED)
    data = kept(here, brought_file())
    data["takes-after"][0][key] = value
    write(here.root, brought_file(), data)
    assert errors(here) == [(label, f"{brought_file()}#/takes-after/0/{at}")]


def test_the_check_finds_a_file_of_another_name_or_of_no_request(here: World) -> None:
    wheel_brings(here, PULLED)
    data = kept(here, brought_file())
    (here.root / brought_file()).unlink()
    strayed = f"{FOLDER}/{PRODUCT}--rq-001-other.takes-after.yaml"
    write(here.root, strayed, data)
    assert errors(here) == [("name", strayed)]
    (here.root / f"{FOLDER}/{ORDER}.yaml").unlink()
    assert ("serves", f"{strayed}#/request") in errors(here)


def test_an_element_retired_and_a_thing_set_aside_since_are_no_error(here: World) -> None:
    wheel_brings(here, PULLED)
    ok(here, "place_set_aside", "--unreviewed", LEVER, *WHY, DECIDED)
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)
    assert errors(here) == []


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("take", " "),
        ("lines", []),
        ("lines", [{"part": "purpose", "words": "x", "sources": ["lever-manual"]}]),
        ("lines", [{"asked": "worked-1", "question": "How?", "nothing": "a guess"}]),
        ("lines", [{"asked": "worked-1", "question": "How?", "words": "x"}]),
        ("lines", [{"part": "purpose", "words": "x", "goes-against": False}]),
        ("link", None),
    ],
)
def test_the_schema_refuses_what_is_never_brought(here: World, key: str, value: Any) -> None:
    wheel_brings(here, PULLED)
    data = kept(here, brought_file())
    data["takes-after"][0][key] = value
    write(here.root, brought_file(), data)
    assert ("data", brought_file()) in [(what, at.partition("#")[0]) for what, at in errors(here)]


def test_a_sketchers_page_may_not_say_in_any_other_way_that_it_read(here: World) -> None:
    wheel_brings(here, PULLED)
    told = hand_back(ORDER, {"vw-001-el-001-a": {"shows": "Above"}}) + "read-takes-after: false\n"
    drawn(here, page(part("order-wheel", "vw-001-el-001-a")), told)
    done = here.run("sketch_check", ORDER, "--from", str(here.root / DRAWN_IN))
    assert done.code == 1
    assert "[hand-back]" in done.out


def test_a_split_takes_neither_a_request_nor_what_it_brings(here: World) -> None:
    wheel_brings(here, PULLED)
    made = ok(
        here,
        *("shaping_variation_new", PRODUCT, "--slug", "at-home", "--idea", "One kitchen", DECIDED),
    )
    new = ("--product", "kitchen", *WHY, DECIDED)
    ok(here, "shaping_variation_split_off", made.split("`")[1], *new)
    copies = Path(here.root) / Path(EVIDENCE).parent.parent / "kitchen"
    assert list(copies.glob("kitchen--el-001-*.yaml"))
    own = [each.name for each in copies.rglob("*takes-after*")]
    assert own == ["kitchen--takes-after.yaml"], "the thing's name alone, and nothing brought"
