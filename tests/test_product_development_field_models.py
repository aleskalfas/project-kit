"""product-development's models of a field (DEC-014 points 1, 2 and 5): a whole list, with what is
said of its models at two places and in the pictures, held to the schemas and the check with nothing
found; what the schemas refuse; each thing named that is not there, and each mark or piece that
cannot stand, an error; what `show` and the status tell of the models, their ties and what nobody
was asked about; a second look that leaves a picture's models and is not held back by them; numbers
never given again; a split that takes none; and, in a product with no model, nothing of all
this."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    EVIDENCE,
    LEVER,
    PLACE,
    PLACE_FILE,
    lay,
    with_a_place,
)
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST,
    LIST_FILE,
    MOVED,
    MUSEUM,
    PICTURES_FILE,
    PRESSING,
    PUMP,
    PUMP_PICTURE,
    SHORT,
    SHOWED,
    TILL,
    TILL_FILE,
    UNKNOWN,
    marked,
    models,
    said_of,
    side,
    till,
    with_models,
)
from tests.product_development_place_review import judgeable
from tests.product_development_viewer import FOLDER, PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, World, ok, read, started, write

FOREIGN = "teahouse"
LOST = f"{PRODUCT}--mo-009-lost"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    with_models(bare)
    return bare


def errors(here: World) -> list[tuple[str, str]]:
    """What the check and the backbone's data validation find wrong, as each one's label and
    place."""
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [(each.label, each.location) for each in found if each.severity == "error"]


def _put(record: dict[str, Any], pointer: str, value: object) -> dict[str, Any]:
    """`record` with `value` at the JSON Pointer `pointer`."""
    *path, last = pointer.strip("/").split("/")
    at: Any = record
    for key in path:
        at = at[int(key)] if isinstance(at, list) else at[key]
    at[int(last) if isinstance(at, list) else last] = value
    return record


def _pictures(here: World) -> dict[str, Any]:
    return read(here.root, PICTURES_FILE)


def _lines(out: str) -> list[str]:
    return [line.strip() for line in out.splitlines()]


def _after(out: str, head: str, count: int) -> list[str]:
    """The `count` lines of `out` after the first that opens with `head`, without their indents."""
    lines = _lines(out)
    at = next((index for index, line in enumerate(lines) if line.startswith(head)), None)
    assert at is not None, out
    return lines[at + 1 : at + 1 + count]


# --- held to its schemas and the check -----------------------------------------------------------


def test_models_and_all_that_names_them_break_nothing(here: World) -> None:
    assert errors(here) == []


_ASIDE = {"state": "set-aside", "by": pd.PERSON, "at": "2026-12-13T10:00:00+01:00"}


@pytest.mark.parametrize(
    ("pointer", "value"),
    [
        ("/models/0/kind", "machine"),
        ("/models/0/compared", "yes"),
        ("/models/0/states/0/by", ""),
        ("/models/1/ties/0/sources", []),
        ("/models/1/ties/0/tie", "looks-like"),
        ("/models/1/ties/0/number", 0),
        ("/models/0/states/0", _ASIDE),
        ("/models", []),
    ],
)
def test_the_schema_refuses_what_a_list_of_models_may_not_hold(
    here: World, pointer: str, value: object
) -> None:
    write(here.root, LIST_FILE, _put(models(), pointer, value))
    assert ("data", LIST_FILE) in [
        (label, place.partition("#")[0]) for label, place in errors(here)
    ]


@pytest.mark.parametrize(
    ("pointer", "value"),
    [
        ("/used-things/5/how-worked/0/models", []),
        ("/used-things/5/how-worked/0/models", "unknown"),
        ("/used-things/5/how-worked/0", {"mark": "not-found"}),
        ("/used-things/5/how-worked/0", {"mark": "not-found", "models": "not-said"}),
        ("/used-things/4/pieces", []),
        ("/used-things/4/pieces", [6]),
        ("/used-things/4/other-names/0/sources", []),
        ("/used-things/5/worked-together", ["The lever moved."]),
        ("/account/steps/0/used-things/0", 3),
    ],
)
def test_the_schema_refuses_what_a_place_may_not_say_of_models_and_pieces(
    here: World, pointer: str, value: object
) -> None:
    lay(here, _put(side(), pointer, value))
    assert ("data", PLACE_FILE) in [
        (label, place.partition("#")[0]) for label, place in errors(here)
    ]


@pytest.mark.parametrize(
    "shows",
    [
        *([], "unknown", [{"model": GAGGIA}]),
        [{"model": GAGGIA, "from": "recognised"}],
    ],
)
def test_the_schema_refuses_a_picture_said_to_show_a_model_from_nowhere(
    here: World, shows: object
) -> None:
    write(here.root, PICTURES_FILE, _put(_pictures(here), "/pictures/0/models/shows", shows))
    assert ("data", PICTURES_FILE) in [
        (label, place.partition("#")[0]) for label, place in errors(here)
    ]


# --- what is named is there, and may stand -------------------------------------------------------

_TIE_ASIDE = {**_ASIDE, "why": "Wrong.", "replaced-by": 4}


@pytest.mark.parametrize(
    ("pointer", "value", "label", "at"),
    [
        ("/models/1/ties/0/sources/0", "lost-page", "study", ""),
        ("/models/1/ties/0/model", LOST, "refers", ""),
        ("/models/1/ties/0/model", LEVERS.replace(PRODUCT, FOREIGN, 1), "product", ""),
        ("/models/5/states/1/replaced-by", LOST, "refers", ""),
        ("/models/1/ties/0/states/0", _TIE_ASIDE, "refers", "/replaced-by"),
        ("/models/6/id", f"{PRODUCT}--mo-006-old-bar-machine", "number", ""),
    ],
)
def test_the_check_names_each_thing_a_list_names_that_is_not_there(
    here: World, pointer: str, value: object, label: str, at: str
) -> None:
    write(here.root, LIST_FILE, _put(models(), pointer, value))
    assert (label, f"{LIST_FILE}#{pointer}{at}") in errors(here)


def test_a_model_of_another_product_and_two_ties_of_one_number_are_errors(here: World) -> None:
    kept = models()
    kept["models"][0]["id"] = LEVERS.replace(PRODUCT, FOREIGN, 1)
    kept["models"][3]["ties"].append({**kept["models"][3]["ties"][0], "model": SHORT})
    write(here.root, LIST_FILE, kept)
    found = errors(here)
    assert ("product", f"{LIST_FILE}#/models/0/id") in found
    assert ("number", f"{LIST_FILE}#/models/3/ties/1/number") in found


def test_a_tie_whose_products_evidence_file_is_gone_is_an_error(here: World) -> None:
    (here.root / EVIDENCE).unlink()
    assert ("study", f"{LIST_FILE}#/models/1/ties/0/sources/0") in errors(here)


def test_a_list_named_or_lying_other_than_its_id_says_is_an_error(here: World) -> None:
    started(here, FOREIGN)
    moved = f"{FOLDER.replace(PRODUCT, FOREIGN)}/models.yaml"
    (here.root / LIST_FILE).rename(here.root / moved)
    assert {(label, place) for label, place in errors(here)} == {
        ("name", moved),
        ("product", moved),
    }


@pytest.mark.parametrize(
    ("pointer", "value", "label"),
    [
        ("/used-things/5/how-worked/0/models/0", LOST, "refers"),
        ("/used-things/5/went-wrong/1/models/0", LOST, "refers"),
        ("/used-things/4/other-names/1/models/0", LOST, "refers"),
        ("/used-things/4/other-names/1/sources/0", "lost-page", "study"),
        (
            "/used-things/5/how-worked/0/models/0",
            GAGGIA.replace(PRODUCT, FOREIGN, 1),
            "product",
        ),
        ("/used-things/4/pieces/0", f"{TILL}--ut-009", "refers"),
        ("/used-things/4/pieces/0", f"{PLACE}--ut-009", "refers"),
        ("/used-things/4/pieces/0", MOVED.replace(PRODUCT, FOREIGN, 1), "product"),
        ("/used-things/4/pieces/0", PRESSING, "made-of"),
        ("/used-things/5/pieces", [PRESSING], "made-of"),
        ("/account/steps/0/used-things/0", f"{TILL}--ut-009", "refers"),
        ("/account/steps/0/used-things/0", PUMP.replace(PRODUCT, FOREIGN, 1), "product"),
    ],
)
def test_the_check_names_each_model_and_used_thing_a_place_names_that_cannot_stand(
    here: World, pointer: str, value: object, label: str
) -> None:
    lay(here, _put(side(), pointer, value))
    at = f"{pointer}/0" if isinstance(value, list) else pointer
    assert (label, f"{PLACE_FILE}#{at}") in errors(here)


def test_a_piece_made_of_others_at_another_place_breaks_nothing(here: World) -> None:
    lay(here, _put(till(), "/used-things/0/pieces", [LEVER]))
    assert errors(here) == []


def test_a_step_may_name_a_used_thing_at_another_place(here: World) -> None:
    lay(here, _put(side(), "/account/steps/0/used-things", [PUMP]))
    assert errors(here) == []
    assert _after(ok(here, "show", PLACE), f"step 1, with {PUMP} The pump:", 1) == [
        "- The barista called the order back.  (which model: not asked yet)  (not reviewed)"
    ]


@pytest.mark.parametrize(
    ("pointer", "statement"),
    [
        ("/used-things/5/went-wrong", said_of("It flew up.", "repair-notes", FAEMA)),
        (
            "/account/steps",
            {"statements": [said_of("The switch was turned.", "e61-manual", GAGGIA, FAEMA)]},
        ),
    ],
)
def test_a_part_marked_for_a_model_it_also_holds_a_statement_of_is_an_error(
    here: World, pointer: str, statement: dict[str, Any]
) -> None:
    lay(here, _put(side(), pointer, [statement, marked("not-found", MUSEUM, FAEMA)]))
    assert errors(here) == [("marked", f"{PLACE_FILE}#{pointer}/1/models/1")]


@pytest.mark.parametrize(
    ("model_id", "label"), [(LOST, "refers"), (GAGGIA.replace(PRODUCT, FOREIGN, 1), "product")]
)
def test_a_picture_that_shows_a_model_the_product_lacks_is_an_error(
    here: World, model_id: str, label: str
) -> None:
    at = "/pictures/0/models/shows/0/model"
    write(here.root, PICTURES_FILE, _put(_pictures(here), at, model_id))
    assert errors(here) == [(label, f"{PICTURES_FILE}#{at}")]


def test_what_names_nothing_keeps_the_key_its_older_verdicts_counted_by(here: World) -> None:
    keys = {at: each.key.sha256 for at, each in judgeable(here, PLACE).items()}
    assert keys["/used-things/5/acted-on/0"].startswith("2b101eba13f7efb8")
    assert keys["/used-things/4/worked-together/0"].startswith("80b3d678a9dc2a9a")


# --- told ----------------------------------------------------------------------------------------


def test_show_lists_the_models_of_a_product_with_their_ties(here: World) -> None:
    told = _after(ok(here, "show", PRODUCT), "models of its field:", 10)
    assert told[:8] == [
        f"{LEVERS}  Lever machines  (a group of types; not compared)",
        f"{GAGGIA}  Gaggia Classica  (a type; compared)",
        "is one of Lever machines",
        f"{FAEMA}  Faema E61  (a type; compared)",
        f"{MUSEUM}  The E61 in the museum  (one single thing; compared)",
        "is one of Faema E61",
        f"{PRODUCT}--mo-005-pump-switch  Pump switch  (a device built into others; not compared)",
        "was built into Faema E61",
    ]
    assert told[8].startswith(f"{SHORT}  E61  (set aside, replaced by {FAEMA}, because It is")
    assert told[9].startswith(f"{UNKNOWN}  The machine of the old bar  (set aside, because No")
    assert _after(ok(here, "show", LIST), "models of its field:", 10) == told


def test_show_gives_a_models_tie_with_its_passage_and_whose_word_it_is(here: World) -> None:
    out = ok(here, "show", MUSEUM)
    [passage, review, word] = _after(out, f"1. is one of Faema E61 ({FAEMA})", 3)
    assert passage.startswith('museum-page: "Our E61, a Faema of 1961, still leaks at its seal."')
    assert review == "its review: not judged"
    assert word.startswith(f"written, on the word of: {pd.PERSON}, 2026-12-12")
    assert "nobody checked it against its page" in out


def test_show_tells_what_is_known_of_a_model_what_comes_through_a_tie_and_what_is_missing(
    here: World,
) -> None:
    out = ok(here, "show", FAEMA)
    lines = _reviewless(out)
    assert f"{PRESSING} Pressing the water: 2 of 4" in lines
    assert "- A switch was turned." in lines
    assert "- Its seal leaked.  (seen in one of them, The E61 in the museum)" in lines
    assert "- The switch clicked.  (known of Pump switch, which was built in)" in lines
    [moved] = [line for line in lines if line.startswith("What the barista moved: ")]
    assert moved.endswith("; what went wrong (not found)")
    assert "what it acted on (not written yet, known only of related models)" in moved


def _reviewless(out: str) -> list[str]:
    """The lines of `out`, without that nobody reviewed what each says."""
    return [line.removesuffix("  (not reviewed)") for line in _lines(out)]


def test_show_says_which_models_each_statement_and_mark_is_of(here: World) -> None:
    out = ok(here, "show", MOVED)
    lines = _reviewless(out)
    assert "- A switch was turned.  (of: Faema E61)" in lines, "read as what takes its place"
    assert "- It was worked with one hand.  (of: The machine of the old bar)" in lines
    assert "- not found  (of: Gaggia Classica)" in lines
    control = _reviewless(ok(here, "show", PRESSING))
    assert "- It pressed the water through the coffee.  (model not said)" in control
    assert "what showed the effect: not found  (which model: not asked yet)" in _reviewless(
        ok(here, "show", SHOWED)
    )
    assert "how it was worked or ran: does not apply" in _reviewless(ok(here, "show", SHOWED))


def test_show_gives_a_control_with_its_pieces_its_names_and_how_much_is_known(
    here: World,
) -> None:
    out = ok(here, "show", PRESSING)
    assert _after(out, "what it was made of", 3) == [
        f"{MOVED} What the barista moved",
        f"{PUMP} The pump",
        f"{SHOWED} What showed the pressure",
    ]
    assert _after(out, "how its pieces worked together, in the guide's words", 2) == [
        "1. The barista moved a lever or a switch.  (not reviewed)",
        "2. The water was pressed through the coffee.  (not reviewed)",
    ]
    lines = _reviewless(out)
    assert "- Group  (the trade's word)" in lines
    assert "- The lever group  (of: Gaggia Classica)" in lines
    assert _after(out, "known of each compared model:", 1) == ["Gaggia Classica: 1 of 3"]
    assert "how it was worked or ran: not written yet" not in lines, "that is said at its pieces"


def test_show_says_that_what_an_explanation_rests_on_was_written_anew(here: World) -> None:
    later = {"changed": ["how-worked"], "by": pd.OTHER, "at": "2026-12-13T10:00:00+01:00"}
    lay(here, _put(till(), "/used-things/0/history", [later]))
    assert (
        "written anew since its pieces' work together was explained: how it was worked or ran, of "
        "The pump" in _lines(ok(here, "show", PRESSING))
    )


@pytest.mark.parametrize("model_id", [LOST, GAGGIA.replace(PRODUCT, FOREIGN, 1)])
def test_show_refuses_a_model_nobody_holds(here: World, model_id: str) -> None:
    done = here.run("show", model_id)
    assert done.code == 1
    assert f"holds no model `{model_id}`" in done.err


def test_show_says_which_models_each_picture_shows_and_where_that_came_from(here: World) -> None:
    told = [
        line.removeprefix("Which model it shows: ")
        for line in _lines(ok(here, "show", REPORT))
        if line.startswith("Which model it shows: ")
    ]
    word = f"on the word of {pd.PERSON} on 2026-12-12"
    assert told == [
        "Gaggia Classica, by its caption; Faema E61, by a maker's plate the agent read on it, "
        f"{word}",
        f"model not said, {word}",
        "not asked yet",
    ]


def test_the_status_tells_the_models_what_is_known_and_what_waits_to_be_asked(here: World) -> None:
    out = ok(here, "status")
    assert _after(out, "5 models of its field, 3 compared, with 3 ties", 6) == [
        "of the ties that say what is one of what: 2 not judged",
        "known of Gaggia Classica, over all used things: 1 of 12",
        "known of Faema E61, over all used things: 2 of 13",
        "known of The E61 in the museum, over all used things: 1 of 13, 2 in general",
        f"nobody was asked which model, of 14 statements and 4 marks at {PLACE}",
        f"nobody was asked which model, of the pictures {REPORT} keeps: pic-003",
    ]


def test_a_removed_picture_and_a_place_set_aside_ask_nothing_more(here: World) -> None:
    removed = {"by": pd.PERSON, "on": "2026-12-13"}
    write(here.root, PICTURES_FILE, _put(_pictures(here), "/pictures/2/removed", removed))
    place = side()
    place["states"].append({**_ASIDE, "why": "Wrong."})
    lay(here, place)
    assert "nobody was asked which model" not in ok(here, "status")


# --- the pictures' record -------------------------------------------------------------------------


def test_the_models_a_picture_shows_leave_the_reports_copy_as_it_is(here: World) -> None:
    kept = models()
    kept["models"][1]["name"] = "Gaggia Classica Pro"
    write(here.root, LIST_FILE, kept)
    found = pd.LIB["checks"].check(here.root).findings
    assert [each for each in found if each.label == "copy"] == []


def test_a_second_look_keeps_the_models_and_is_not_held_back_by_them(here: World) -> None:
    write(here.root, PICTURES_FILE, _put(_pictures(here), "/pictures/2/models", _shows(FAEMA)))
    (here.root / PLACE_FILE).unlink()
    (here.root / TILL_FILE).unlink()
    ok(here, "research_look_again", BAR, PUMP_PICTURE, DECIDED)
    ok(here, "research_take_in_descriptions", REPORT, DECIDED)
    [bar, boiler, pump] = _pictures(here)["pictures"]
    assert "second-look" in bar and "second-look" in pump and "second-look" not in boiler
    assert [each["model"] for each in bar["models"]["shows"]] == [GAGGIA, FAEMA]
    assert pump["models"] == _shows(FAEMA)


def _shows(model_id: str) -> dict[str, Any]:
    shows = [{"model": model_id, "from": "page"}]
    return {"shows": shows, "by": pd.PERSON, "on": "2026-12-12"}


# --- numbers, and a split ------------------------------------------------------------------------


def test_a_models_number_is_never_given_again(here: World) -> None:
    ids, model, numbering = (pd.LIB[name] for name in ("ids", "model", "numbering"))
    own = ids.numbering_of(PRODUCT, ids.MODEL_KIND)

    def following() -> int:
        held = model.read(here.root, pd.LOCATION)
        return numbering.next_number(numbering.kept(held), held.numbered(), own)

    assert following() == 8
    kept = here.read(pd.NUMBERING)
    del kept["highest"][own]
    write(here.root, pd.NUMBERING, kept)
    assert following() == 8, "the highest number the list holds stands where none is kept"


def test_a_product_split_off_takes_no_models(here: World) -> None:
    done = ok(
        here,
        *("shaping_variation_new", PRODUCT, "--slug", "at-home"),
        *("--idea", "A machine for one kitchen", DECIDED),
    )
    ok(
        here,
        *("shaping_variation_split_off", done.split("`")[1], "--product", "kitchen"),
        *("--why", "It stands alone", DECIDED),
    )
    assert not list((here.root / pd.LOCATION / "products/kitchen").rglob("*field-models*"))
    assert (here.root / LIST_FILE).exists()


# --- the draft and the page, until they take models themselves ------------------------------------


def test_a_draft_names_a_used_thing_at_another_place_by_its_id(here: World) -> None:
    step = {
        "statements": [{"words": "The pump was started.", "sources": ["e61-manual"]}],
        "used-things": [PUMP, "Brewing lever", LEVER],
    }
    ok(here, "place_draft", PLACE, given=pd.LIB["emitting"].text({"account": {"steps": [step]}}))
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)
    assert read(here.root, PLACE_FILE)["account"]["steps"][0]["used-things"] == [PUMP, LEVER]


@pytest.mark.parametrize(
    ("named", "why"),
    [
        (f"{TILL}--ut-009", "which the place lacks"),
        (f"{PRODUCT}--fp-009-lost--ut-001", "no field place"),
        (3, "names no used thing"),
    ],
)
def test_a_draft_that_names_a_used_thing_nobody_holds_is_refused(
    here: World, named: object, why: str
) -> None:
    said = {"words": "The pump was started.", "sources": ["e61-manual"]}
    draft = {"account": {"steps": [{"statements": [said], "used-things": [named]}]}}
    done = here.run("place_draft", PLACE, given=pd.LIB["emitting"].text(draft))
    assert done.code == 1
    assert why in done.err, done.err


def test_the_page_never_shows_a_statement_or_a_mark_of_one_model_as_every_ones(
    here: World,
) -> None:
    words = pd.LIB["markup"].read(_page(here)).root.words
    assert "A switch was turned.Which model: Faema E61" in words
    assert "Not found Not reviewedWhich model: Gaggia Classica" in words
    assert "It pressed the water through the coffee.Model not said" in words


# --- a product with no models ---------------------------------------------------------------------


def _page(here: World) -> str:
    """The page of the field places without its style, which stands in it whole, used or not."""
    ok(here, "place_show", PRODUCT, "--no-open")
    page = f".agent-workspace/product-development/places/{PRODUCT}.html"
    before, _, styled = (here.root / page).read_text(encoding="utf-8").partition("<style>")
    return before + styled.partition("</style>")[2]


@pytest.mark.parametrize(
    "told",
    [
        lambda here: ok(here, "show", PRODUCT),
        lambda here: ok(here, "show", PLACE),
        lambda here: ok(here, "show", LEVER),
        lambda here: ok(here, "show", REPORT),
        lambda here: ok(here, "status"),
        _page,
    ],
    ids=["product", "place", "used-thing", "report", "status", "page"],
)
def test_in_a_product_without_models_nothing_tells_of_any(
    bare: World, told: Callable[[World], str]
) -> None:
    with_a_place(bare)
    assert errors(bare) == []
    out = told(bare)
    assert out and "model" not in out.lower() and "not asked" not in out


def test_a_product_whose_models_are_all_set_aside_asks_nothing(bare: World) -> None:
    with_a_place(bare)
    kept = models()
    kept["models"] = [kept["models"][6]]
    write(bare.root, LIST_FILE, kept)
    assert errors(bare) == []
    assert "model" not in ok(bare, "show", LEVER)
    assert "nobody was asked" not in ok(bare, "status")
