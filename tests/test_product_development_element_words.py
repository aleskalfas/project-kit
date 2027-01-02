"""Which words an element has in a sketch request (product-development DEC-007 points 5 and 6): one
module answers it, `sketch_element_words`, with the element's own words, those of the element it is
a kind of, or, for a real thing of a sketch of how it was, those of the research model (DEC-020
point 5), as they stand or as a start kept them. Everything that reads them on behalf of a request
or a sketch takes that answer, which a stand-in that answers otherwise shows, and no code goes round
it. The café, with an old machine, its steam knob and an order called out, is that of the tests of
what a request says it shows."""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_drawings import hand_back, page, part
from tests.product_development_library import LIB
from tests.product_development_review import claims, place_of, reviewed
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import WORDS, until
from tests.test_product_development_sketch_check import FOLDER, WHY
from tests.test_product_development_sketch_check import drawn as handed_in
from tests.test_product_development_sketch_shows import (
    CALL_REAL,
    HOW,
    KNOB,
    KNOB_REAL,
    MACHINE,
    REQUEST,
    SKETCH,
    asking,
    data_of,
    document,
    sketched,
    with_elements,
    with_models,
)

answer, fingerprint = pd.LIB["sketch_element_words"], pd.LIB["fingerprint"]
ElementWords, Said = answer.ElementWords, answer.Said

#: What each element's own file says it is for, and what the stand-in says in place of it.
OWN_WORDS, OTHER_WORDS = "Makes coffee", "Hisses when it is turned"
ELSEWHERE = answer.RESEARCH

_SAID_ELSEWHERE = Said("purpose", OTHER_WORDS, ELSEWHERE)

Answers = Callable[[Any, Mapping[str, Any] | None, Mapping[str, Any]], Any]


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def cafe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_models(world)
    with_elements(world)
    return world


def saying(words: str, source: str = ELSEWHERE) -> Answers:
    """An answer that gives an element of a request `words` from `source`, and never its own."""
    own = answer.of

    def of(held: Any, request: Mapping[str, Any] | None, element: Mapping[str, Any]) -> Any:
        its = own(held, request, element)
        if request is None:
            return its
        return ElementWords(its.element, (Said("purpose", words, source),))

    return of


# --- every reader takes the one answer ------------------------------------------------------------


def test_every_reader_takes_the_words_the_one_answer_gives(
    cafe: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(answer, "of", saying(OTHER_WORDS))
    of_real = {number: ElementWords(number, (_SAID_ELSEWHERE,)) for number in (2, 4)}
    monkeypatch.setattr(answer, "of_research", lambda every: of_real)

    reviewed(cafe, "sketch_request_new", *asking(*HOW, *KNOB_REAL, *CALL_REAL))
    handed = cafe.pkit.handed[-1]
    told = {place_of(handed, number): words for number, words in claims(handed).items()}
    assert told["what el-002 is for"] == OTHER_WORDS
    assert OWN_WORDS not in told.values()

    shown = ok(cafe, "show", REQUEST)
    assert shown.count(OTHER_WORDS) == 3 and OWN_WORDS not in shown

    ok(cafe, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    [start] = data_of(cafe, REQUEST)["starts"]
    assert {each["purpose"] for each in start["brought"]} == {OTHER_WORDS}
    # No drawing rests on words from elsewhere, so none of their fingerprints is kept.
    assert {tuple(each["fingerprints"]) for each in start["brought"]} == {("place",)}

    _saved(cafe)
    outline = (cafe.root / _page()).read_text(encoding="utf-8")
    assert OTHER_WORDS in outline and OWN_WORDS not in outline
    assert OWN_WORDS not in ok(cafe, "show", SKETCH)
    assert set(document(cafe)["requests"][REQUEST]["words"].values()) == {OTHER_WORDS}

    # Nor does a change to the element's own words ask for a look at such a sketch.
    ok(cafe, "element_change", KNOB, "--purpose", "Lets the steam out", *WHY, DECIDED)
    assert "needs a look" not in ok(cafe, "show", SKETCH)


def _saved(here: World) -> None:
    """Draw and save the request's sketch. `sketched` keeps what it sets up for other tests, so what
    a stand-in gave must not go through it."""
    machine, knob, call = (f"vw-001-el-00{number}-a" for number in (1, 2, 4))
    whole = page(part("old-machine", machine, part("steam-knob", knob)), part("called-order", call))
    handed_in(here, whole, hand_back(REQUEST, {k: {"shows": "It"} for k in (machine, knob, call)}))
    done = here.run("sketch_add", REQUEST, "--from", str(here.root / FOLDER))
    assert done.code == 0, done.out + done.err


def _page() -> str:
    return f"{pd.LOCATION}/products/{PRODUCT}/{SKETCH}/{SKETCH}.html"


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


def test_a_browser_shows_the_requests_words_on_its_page_and_the_elements_on_its_own(
    cafe: World, shared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    sketched(cafe, *HOW, *KNOB_REAL, *CALL_REAL)
    monkeypatch.setattr(answer, "of", saying(OTHER_WORDS))
    ok(cafe, "explore", PRODUCT, "--no-open")
    built = cafe.root / f".agent-workspace/product-development/explorer/{PRODUCT}.html"
    opened = shared.open(built.read_text(encoding="utf-8"), (1400, 3000))

    def told(at: str) -> str:
        opened.ask("at => { location.hash = at; }", at)
        number = at.partition("--")[2][:6]  # as `rq-001`, by which the page's heading tells it
        until(opened, f"() => document.querySelector('main h1').textContent.includes('{number}')")
        return opened.ask(WORDS)

    of_the_request, of_the_element = told(REQUEST), told(KNOB)
    assert of_the_request.count(OTHER_WORDS) == 3 and OWN_WORDS not in of_the_request
    assert OWN_WORDS in of_the_element and OTHER_WORDS not in of_the_element
    assert opened.messages == []


@pytest.mark.parametrize(("source", "asks"), [("own", True), (ELSEWHERE, False)])
def test_changed_words_ask_for_a_look_where_a_drawing_rests_on_their_source(
    cafe: World, monkeypatch: pytest.MonkeyPatch, source: str, asks: bool
) -> None:
    sketched(cafe, *HOW, *KNOB_REAL, *CALL_REAL)
    assert "needs a look" not in ok(cafe, "show", SKETCH)
    monkeypatch.setattr(answer, "of", saying(OTHER_WORDS, source))
    assert ("needs a look: `el-002:words`" in ok(cafe, "show", SKETCH)) is asks


# --- what it answers ------------------------------------------------------------------------------


def test_an_element_has_its_own_words_as_they_stand_or_as_a_start_kept_them(cafe: World) -> None:
    sketched(cafe, *HOW, *KNOB_REAL, *CALL_REAL)
    change = ("--purpose", "Lets the steam out", "--how-it-works", "Turns both ways")
    for each in (MACHINE, KNOB):
        ok(cafe, "element_change", each, *change, *WHY, DECIDED)
    held = pd.LIB["model"].read(cafe.root, pd.LOCATION)
    request = data_of(cafe, REQUEST)
    [start] = request["starts"]

    now = answer.of(held, request, held.element(MACHINE).data)
    before = answer.brought(start)[1]

    assert now.said == (
        Said("purpose", "Lets the steam out", "own"),
        Said("how-it-works", "Turns both ways", "own"),
    )
    assert before.said == (Said("purpose", OWN_WORDS, "own"),)
    kept = {each["number"]: each["fingerprints"] for each in start["brought"]}
    assert before.fingerprint().as_data() == kept[1]["words"] != now.fingerprint().as_data()
    # The knob is real there, so neither its own words nor a change to them reach the sketch.
    knob = answer.of(held, request, held.element(KNOB).data)
    assert {each.source for each in knob.said} == {answer.RESEARCH} and "words" not in kept[2]
    assert knob == answer.brought(start)[2]


def test_a_kind_has_the_words_it_takes_over_with_whose_they_are(cafe: World) -> None:
    ok(
        cafe,
        *("element_new_together", PRODUCT, "--element", "small-knob", "product", ""),
        *("--kind-of", "small-knob", KNOB, DECIDED),
    )
    held = pd.LIB["model"].read(cafe.root, pd.LOCATION)
    general = answer.of(held, None, held.element(KNOB).data)
    [small] = [v.data for k, v in held.of_product(PRODUCT, "element").items() if "small-knob" in k]
    kind = answer.of(held, None, small)
    assert kind.purpose == general.purpose
    assert {(each.source, each.whose) for each in kind.said} == {(answer.TAKEN_OVER, 2)}
    assert {(each.source, each.whose) for each in general.said} == {(answer.OWN, None)}
    assert kind.rested_on, "a change of the general one's words asks for a look at its drawing"
    assert kind.fingerprint() == general.fingerprint()


def test_a_part_said_by_several_sources_keeps_each_and_reads_as_one() -> None:
    several = ElementWords(
        2,
        (
            Said("purpose", "Lets steam out.", "own"),
            Said("how-it-works", "It turns.", "own"),
            Said("how-it-works", "It is pulled.", ELSEWHERE),
        ),
    )
    assert several.outlined["how-it-works"] == "It turns. It is pulled."
    assert several.placed == (
        ("what el-002 is for", "Lets steam out."),
        ("how el-002 works", "It turns."),
        ("how el-002 works", "It is pulled."),
    )


# --- no code goes round it ------------------------------------------------------------------------

#: The names an element's words, its own or taken over, are reached by, past the one answer.
ROUND = frozenset(
    {
        *("elements.PURPOSE", "elements.HOW_IT_WORKS", "elements.WORDS_OF"),
        *("elements.covered_words", "kinds.ELEMENT", "element_lines.listed_by_id"),
        *("taken_over.words", "taken_over.as_read", "taken_over.of", "taken_over.of_product"),
        "element_fingerprints.of_words",
    }
)

#: The modules that may reach them so, each with what of them it is for.
MAY = {
    "sketch_element_words": "it is the one answer",
    "explorer_product_model": "the explorer's page of an element says that element's words",
    "kept_view_lines": "a kept view is drawn for no request, and says what element it draws",
}


def goes_round(text: str) -> set[str]:
    """Each way the code `text` reaches an element's own words: a name of `ROUND`, through whatever
    name its module was given, or a key of an element's file, written out."""
    tree = ast.parse(text)
    called = {
        each.asname or each.name: each.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for each in node.names
    }
    return set(_reached(tree, called))


def _reached(tree: ast.AST, called: Mapping[str, str]) -> Iterator[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            named = f"{called.get(node.value.id, node.value.id)}.{node.attr}"
            if named in ROUND:
                yield named
        elif isinstance(node, ast.ImportFrom):
            of = str(node.module).rpartition(".")[2]
            yield from {f"{of}.{each.name}" for each in node.names} & ROUND
        elif isinstance(node, ast.Constant) and node.value == "how-it-works":
            yield "how-it-works"


def test_no_code_of_a_request_or_a_sketch_goes_round_the_one_answer() -> None:
    """What lies in `sketches/` and `application/`, and the commands but those on an element."""
    commands = [each for each in LIB.parent.glob("*.py") if not each.stem.startswith("element_")]
    shared = [each for name in ("sketches", "application") for each in (LIB / name).rglob("*.py")]
    found = {
        each.stem: ways
        for each in (*commands, *shared)
        if (ways := goes_round(each.read_text(encoding="utf-8")))
    }
    assert found.keys() - MAY.keys() == set(), found
    assert MAY.keys() - found.keys() == set(), "a module that no longer needs its leave"


@pytest.mark.parametrize(
    "code",
    [
        "from _lib.records.elements import elements\nsaid = data.get(elements.PURPOSE)",
        "from _lib.records.elements import elements as tree\nsaid = data[tree.HOW_IT_WORKS]",
        "from _lib.records.elements.elements import PURPOSE\nsaid = data[PURPOSE]",
        "from _lib.records import kinds\nsaid = [data.get(k) for k in kinds.ELEMENT.fields]",
        "said = data.get('how-it-works')",
        "from _lib.records.elements import taken_over\nsaid = taken_over.words(held, data)",
    ],
)
def test_a_reader_that_goes_round_it_is_found(code: str) -> None:
    assert goes_round(code)
