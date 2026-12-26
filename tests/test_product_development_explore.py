"""product-development's sketch explorer, `pkit product explore` (DEC-007 points 3 to 6; DEC-008
point 1): the page it builds from a product's files alone and opens; that everything of the product
is on it, each link leading to what it names, and a view plays and changes state there; that it says
what `show` and `status` say; and that no word of the product's, and no script of a sketch's,
reaches the page around it. What only an open page shows is looked for in a real browser, one for
the module, where `test_product_development_browser` has one."""

from __future__ import annotations

import json
import re
import webbrowser
from collections.abc import Callable, Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, snapshot
from tests.test_product_development_browser import let_run, shared_browser_in
from tests.test_product_development_sketch_check import FOLDER, with_elements

browser = pd.LIB["browser"]

CART = "coffee-cart"
HOME = f"{pd.LOCATION}/products/{CART}"
BUILT = f".agent-workspace/product-development/explorer/{CART}.html"
STREET = Path(__file__).parent / "fixtures/product-development/coffee-cart-street.html"

FACTOR = f"{CART}--fa-001"
EXPERIENCE = f"{CART}--experience"
POINT = f"{CART}--sp-001-where-to-stop"
HOUSES, STAND, BARISTA, CUSTOMER, BOARD, BIKE = (
    f"{CART}--el-{number:03d}-{name}"
    for number, name in enumerate(
        (
            "street-houses",
            "coffee-stand",
            "barista",
            "early-customer",
            "price-board",
            "delivery-bike",
        ),
        1,
    )
)
FIRST, OPEN = f"{CART}--rq-001-first-coffee", f"{CART}--rq-002-in-the-rain"
SKETCH = f"{CART}--sk-001-first-coffee"
V1, V2 = f"{SKETCH}--v1", f"{SKETCH}--v2"
STAND_VIEW = "vw-001-el-002-a"
RENAMED_BECAUSE = "It has no wheels in any sketch"
#: A purpose that would end the page's own script, and then run one of its own.
UNSAFE = "Waits </script><script>document.title = 'reached'</script> & <b>pays</b>"

#: The stand's view once it can serve: it then closes by itself, and announces that.
STAYS = "take();\n})();]]></script>"
SERVES = """const view = root.dataset.view;
const served = { element: 'el-002', view, what: 'served', state: 'closed' };
const serve = () => {
  if (part.dataset.state !== 'serving') return;
  const told = new CustomEvent('view-announces', { bubbles: true, detail: served });
  setTimeout(() => root.dispatchEvent(told), 50);
};
new MutationObserver(serve).observe(part, { attributes: true, attributeFilter: ['data-state'] });
"""


@pytest.fixture(autouse=True)
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Each address the command opened, in place of the person's own browser."""
    addresses: list[str] = []

    def take(address: str) -> bool:
        addresses.append(address)
        return True

    monkeypatch.setattr(webbrowser, "open", take)
    monkeypatch.setenv("BROWSER", "the-persons-own")
    return addresses


# --- a coffee cart, with one sketch drawn twice ---------------------------------------------------


@set_up_once
def with_a_street_sketched(here: World) -> None:
    """A coffee cart with a price board in it, renamed and moved about, a street sketched in two
    versions, a request still open, and an intended experience that needs a look."""
    names = ("street-houses", "coffee-cart", "barista", "early-customer", "price-board")
    within = {"price-board": 2}
    with_elements(here, [(each, within.get(each, 0)) for each in names], CART)
    ok(here, "new_factor", CART, *pd.FACTOR_WORDS, DECIDED)
    answers = (*pd.EXPERIENCE_WORDS, "--answers", FACTOR)
    ok(here, "state_experience", CART, *answers, DECIDED)
    delivers = ("--name", "delivery-bike", "--mark", "scene", "--purpose", "Brings the milk.")
    ok(here, "element_new", CART, *delivers, DECIDED)
    where = ("--slug", "where-to-stop", "--question", "Where does the cart stop?")
    cart = f"{CART}--el-002-coffee-cart"
    ok(here, "shaping_point_new", CART, *where, "--elements", cart, DECIDED)

    note = ("--note", "the hatch opens at seven", cart, BARISTA)
    words = ("--slug", "first-coffee", "--kind", "sketch", "--question", "Who comes first?")
    drawn = [f"{CART}--el-{number:03d}-{each}" for number, each in enumerate(names[:4], 1)]
    ok(
        here,
        "sketch_request_new",
        CART,
        *words,
        "--serves",
        CART,
        "--elements",
        *drawn,
        *note,
        DECIDED,
    )
    ok(here, "sketch_request_record_start", FIRST, "--sketcher", "product-sketcher", DECIDED)
    folder = here.root / FOLDER
    folder.mkdir(parents=True)
    page = STREET.read_text(encoding="utf-8")
    assert page.count(STAYS) == page.count('data-states="closed open"') == 1
    page = page.replace(STAYS, SERVES + STAYS)
    page = page.replace('data-states="closed open"', 'data-states="closed open serving"')
    page = page.replace("</svg>\n</body>", f"{_note(note[1])}</svg>\n</body>")
    (folder / "page.html").write_text(page, encoding="utf-8")
    head = "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
    told = "".join(f"  vw-001-el-00{at}-a: {{shows: As drawn {at}}}\n" for at in range(1, 5))
    hand_back = f"{head}request: {FIRST}\nviews:\n{told}"
    (folder / "hand-back.yaml").write_text(hand_back, encoding="utf-8")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(browser, "KNOWN", ())
        ok(here, "sketch_add", FIRST, "--from", str(folder))
    _drawn_again(here)

    why = ("--why", RENAMED_BECAUSE, DECIDED)
    ok(here, "element_rename", cart, "--name", "coffee-stand", *why)
    ok(here, "element_change", STAND, "--purpose", "Sells coffee where people wait.", *why)
    ok(here, "element_move", BARISTA, "--container", STAND, *why)
    ok(here, "element_change", CUSTOMER, "--purpose", UNSAFE, *why)
    ok(here, "element_retire", BIKE, *why)
    rain = (
        "--slug",
        "in-the-rain",
        "--kind",
        "sketch",
        "--serves",
        POINT,
        "--question",
        "And wet?",
    )
    ok(here, "sketch_request_new", CART, *rain, "--elements", STAND, DECIDED)
    ok(here, "edit_factor", FACTOR, "--statement", "People silence all of them.", DECIDED)


def _note(words: str) -> str:
    named = "el-002-coffee-cart el-003-barista"
    text = f'<text class="words" x="28" y="120">{words}</text>'
    return f'<g data-note="1" data-elements="{named}">{text}</g>\n'


def _drawn_again(here: World) -> None:
    """The sketch's second version, as a later release will save one: no command draws a sketch
    again yet."""
    folder = here.root / HOME / SKETCH
    page = folder / f"{SKETCH}.html"
    data = kept(here, f"{HOME}/{SKETCH}/{SKETCH}.yaml")
    [first] = data["versions"]
    page.rename(folder / f"{SKETCH}--v1.html")
    again = (folder / f"{SKETCH}--v1.html").read_text(encoding="utf-8")
    page.write_text(again.replace("MORNING CUP", "EVENING CUP"), encoding="utf-8")
    at = (pd.MORNING + timedelta(seconds=here.ticks)).isoformat()
    here.ticks += 1
    second = {**first, "number": 2, "at": at}
    pd.write(here.root, f"{HOME}/{SKETCH}/{SKETCH}.yaml", {**data, "versions": [first, second]})


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    with_a_street_sketched(world)
    return world


def page_of(here: World, *argv: str) -> str:
    """The page the command builds."""
    ok(here, "explore", *argv)
    return built(here)


def built(here: World) -> str:
    """The page last built, which the command must have written."""
    assert (here.root / BUILT).is_file(), f"`{BUILT}` was not written"
    return (here.root / BUILT).read_text(encoding="utf-8")


def document_of(here: World) -> dict[str, Any]:
    """What the page the command builds holds, as its own script reads it."""
    holds = r'<script type="application/json" data-document>(.*?)</script>'
    found = re.search(holds, page_of(here), re.DOTALL)
    assert found is not None
    return json.loads(found[1])


# --- the command ----------------------------------------------------------------------------------


def test_one_command_builds_the_page_and_opens_it_and_changes_nothing_else(
    here: World, opened: list[str]
) -> None:
    before = snapshot(here.root)

    done = here.run("explore")

    assert done.code == 0, done.err
    after = snapshot(here.root)
    assert after.keys() - before.keys() == {BUILT}
    assert {rel: data for rel, data in after.items() if rel != BUILT} == before
    assert BUILT in done.out
    assert opened == [(here.root / BUILT).resolve().as_uri()]


def test_where_no_browser_opens_it_says_where_the_page_lies(
    here: World, monkeypatch: pytest.MonkeyPatch, opened: list[str]
) -> None:
    lies = (here.root / BUILT).resolve().as_uri()
    assert lies in here.run("explore", "--no-open").out and opened == []

    monkeypatch.setattr(webbrowser, "open", lambda _: False)
    done = here.run("explore", CART)
    assert done.code == 0 and lies in done.out

    monkeypatch.setattr(webbrowser, "open", opened.append)
    monkeypatch.setattr("sys.platform", "linux")
    for name in ("BROWSER", "DISPLAY", "WAYLAND_DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    assert lies in here.run("explore").out and opened == []


def test_a_product_is_named_where_there_are_several_and_must_be_held(
    here: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ok(here, "new_product", "bike-repair")
    for argv, named in (((), "`bike-repair`, `coffee-cart`"), (("habit-app",), "habit-app")):
        refused = here.run("explore", *argv)
        assert refused.code == 1 and named in refused.err
    assert not (here.root / BUILT).exists()
    assert here.run("explore", CART).code == 0
    (tmp_path / "empty").mkdir()
    empty = pd.world(tmp_path / "empty", monkeypatch).run("explore")
    assert empty.code == 1 and "holds no product" in empty.err


def test_a_page_that_would_be_written_through_a_link_is_refused(
    here: World, tmp_path: Path
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    folder = (here.root / BUILT).parent
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.symlink_to(elsewhere)
    refused = here.run("explore")
    assert refused.code == 1 and "link" in refused.err
    assert list(elsewhere.iterdir()) == []


def test_a_version_whose_page_is_gone_has_no_drawing_and_its_views_have_theirs(here: World) -> None:
    (here.root / HOME / SKETCH / f"{SKETCH}.html").unlink()
    held = document_of(here)
    assert [each["id"] for each in held["sketches"][SKETCH]["versions"]] == [V1, V2]
    assert V2 not in held["frames"] and V1 in held["frames"]
    assert STAND_VIEW in held["frames"] and held["views"][STAND_VIEW]["states"]


# --- what the page holds, beside what the other commands say --------------------------------------


def test_everything_the_product_holds_is_on_the_page(here: World) -> None:
    held = document_of(here)
    assert list(held["elements"]) == [HOUSES, STAND, BARISTA, CUSTOMER, BOARD, BIKE]
    assert held["roots"] == [HOUSES, STAND, CUSTOMER, BIKE]
    assert held["elements"][STAND]["contains"] == [BARISTA, BOARD]
    assert list(held["requests"]) == [FIRST, OPEN]
    assert list(held["views"]) == [f"vw-001-el-00{at}-a" for at in range(1, 5)]
    versions = {V1: f"{SKETCH}--v1.html", V2: f"{SKETCH}.html"}
    for version, name in versions.items():
        saved = (here.root / HOME / SKETCH / name).read_bytes().decode("utf-8")
        assert held["shipped"].join(held["frames"][version]) == saved
    assert held["frames"].keys() == held["views"].keys() | versions.keys()


def test_the_page_says_of_an_element_what_show_says(here: World) -> None:
    held = document_of(here)
    for element_id, element in held["elements"].items():
        said = ok(here, "show", element_id)
        latest = [each for each in element["shown_in"] if each["latest"]]
        shown = [f"{SKETCH}--{part}" for each in latest for part in each["parts"]]
        assert re.findall(rf"^ +({SKETCH}--\S+)$", said, re.MULTILINE) == shown
        naming = [f"{request}  " for request in element["asked_in"]] + element["named_by"]
        assert all(each in said for each in naming), said
        for note in element["notes"]:
            assert held["requests"][note["request"]]["notes"][note["at"]]["words"] in said
        contains = said.partition("  contains:")[2].partition("  states")[0]
        assert re.findall(rf"{CART}--el-\S+", contains) == element["contains"]
    assert held["elements"][STAND]["named_by"] == [POINT]
    assert held["elements"][BOARD]["shown_in"][0]["parts"] == ["coffee-cart--price-board"]


def test_what_needs_a_look_is_what_status_lists(here: World) -> None:
    listed = ok(here, "status").partition("needs a look:\n")[2]
    held = document_of(here)
    lines = [
        f"{each['id']}  {each['kind']}: {'; '.join(each['reasons'])}" for each in held["looks"]
    ]
    assert lines == [each.strip() for each in listed.splitlines()]
    assert [each["id"] for each in held["looks"]] == [EXPERIENCE, SKETCH]
    assert held["others"].keys() == {EXPERIENCE, FACTOR, POINT}


def test_the_history_is_in_order_with_who_when_and_why(here: World) -> None:
    events = document_of(here)["events"]
    assert [each["at"] for each in events] == sorted(each["at"] for each in events)
    assert all(each["by"] and each["at"] for each in events)
    told = [(each["what"], each["about"]) for each in events if STAND in each["concerns"]]
    assert told == [
        ("written", STAND),
        ("asked", FIRST),
        ("started", FIRST),
        ("drawn", SKETCH),
        ("drawn", SKETCH),
        ("changed", STAND),
        ("changed", STAND),
        ("changed", BARISTA),
        ("asked", OPEN),
    ]
    changed = [each for each in events if each["what"] in ("changed", "retired")]
    assert {(each["by"], each["why"]) for each in changed} == {(pd.PERSON, RENAMED_BECAUSE)}
    assert [each["changes"] for each in changed[:3]] == [
        [{"field": "name", "was": "coffee-cart", "now": "coffee-stand"}],
        [
            {
                "field": "purpose",
                "was": "Is the coffee-cart.",
                "now": "Sells coffee where people wait.",
            }
        ],
        [{"field": "container", "was": None, "now": STAND}],
    ]
    drawn = [each["version"] for each in events if each["what"] == "drawn"]
    assert drawn == [V1, V2]


def test_no_word_of_the_products_becomes_a_tag_of_the_page(here: World) -> None:
    page = page_of(here)
    assert "</script><script>document.title" not in page
    assert document_of(here)["elements"][CUSTOMER]["purpose"] == UNSAFE


# --- the page, opened -----------------------------------------------------------------------------

HEADING = "() => document.querySelector('main h1').textContent"
WORDS = "() => document.querySelector('main').innerText"
PRESSED = "() => document.querySelector('.states [aria-pressed=true]')?.textContent"
FRAMES = "() => document.querySelectorAll('iframe').length"
PRESS = """name => [...document.querySelectorAll('.states button')]
  .find(each => each.textContent === name).click()"""

Opens = Callable[..., Any]


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), browser) as started:
        yield started


@pytest.fixture
def opens(shared: Any, here: World) -> Opens:
    """Build the page of the coffee cart as its files stand, open it, and go to `at`."""

    def go(at: str = "", window: tuple[int, int] = (1400, 900)) -> Any:
        page = shared.open(page_of(here, "--no-open"), window)
        page.ask("at => { location.hash = at; }", at)
        return page

    return go


def until(page: Any, function: str, *arguments: Any) -> Any:
    """What `function` gives of `page` once that is anything, as the page runs."""
    let_run(page, lambda: bool(page.ask(function, *arguments)))
    found = page.ask(function, *arguments)
    assert found, function
    return found


def left(page: Any) -> list[Any]:
    """What the page, or a frame in it, tried to reach, its own links left out."""
    return [each for each in page.tried if not each.address.startswith("page.html#")]


def test_every_link_leads_to_what_it_names_and_everything_is_reached(
    opens: Opens, here: World
) -> None:
    held = document_of(here)
    page = opens()
    walk = """async () => {
      const seen = new Map(), waiting = [''];
      while (waiting.length) {
        const at = waiting.pop();
        if (seen.has(at)) continue;
        const moved = new Promise(done => addEventListener('hashchange', () => setTimeout(done, 0), { once: true }));
        if (decodeURIComponent(location.hash.slice(1)) !== at) { location.hash = at; await moved; }
        const heading = document.querySelector('main h1');
        seen.set(at, [heading.textContent, heading.querySelector('.id')?.textContent]);
        for (const a of document.querySelectorAll('a[href^="#"]:not([data-skip])')) waiting.push(a.getAttribute('href').slice(1));
      }
      return Object.fromEntries(seen);
    }"""  # noqa: E501 - a script, a step to a line
    pages = page.ask(walk)
    everything = [
        *("", "history", "looks"),
        *(each for kind in ("elements", "requests", "sketches", "views") for each in held[kind]),
        *(each["id"] for sketch in held["sketches"].values() for each in sketch["versions"]),
        *held["others"],
    ]
    assert pages.keys() == set(everything)
    assert "Nothing is here" not in {heading for heading, _ in pages.values()}
    assert [pages[each][1] for each in (STAND, SKETCH, V1, OPEN, STAND_VIEW, POINT)] == [
        *("el-002", "sk-001", "sk-001 v1", "rq-002", STAND_VIEW, "sp-001"),
    ]
    assert page.messages == [] and left(page) == []


def test_a_view_plays_and_changes_state_from_the_page_and_by_itself(opens: Opens) -> None:
    page = opens(STAND_VIEW, (1400, 1000))
    until(page, FRAMES)
    page.wait(0.5)
    assert page.ask(PRESSED) == "closed"
    closed = page.picture((330, 100, 1000, 700))

    page.ask(PRESS, "open")
    page.wait(1.2)  # The hatch moves for .7 of a second.
    assert page.ask(PRESSED) == "open"
    assert page.picture((330, 100, 1000, 700)) != closed

    page.ask(PRESS, "serving")
    until(page, f"() => ({PRESSED})() === 'closed'")
    assert page.messages == [] and left(page) == []


def test_a_state_picked_before_its_drawing_is_there_is_shown_once_it_is(opens: Opens) -> None:
    page = opens(STAND_VIEW)
    page.ask(PRESS, "open")
    until(page, FRAMES)
    page.wait(0.5)
    assert page.ask(PRESSED) == "open"


def test_a_sketch_is_shown_as_its_file_holds_it_beside_the_version_before(
    opens: Opens, here: World
) -> None:
    page = opens(V2, (1400, 2400))
    until(page, f"() => ({FRAMES})() === 3")
    shown = page.ask("() => [...document.querySelectorAll('iframe')].map(each => each.srcdoc)")
    folder = here.root / HOME / SKETCH
    first, second = (
        (folder / name).read_bytes().decode("utf-8")
        for name in (f"{SKETCH}--v1.html", f"{SKETCH}.html")
    )
    assert shown == [second, first, second]
    held = (
        "() => [...document.querySelectorAll('iframe')].map(each => each.getAttribute('sandbox'))"
    )
    assert page.ask(held) == ["allow-scripts"] * 3
    assert page.messages == [] and left(page) == []


def test_a_script_of_a_sketchs_reaches_nothing_outside_its_frame(opens: Opens, here: World) -> None:
    """A page changed by hand after it was saved, so that no check has read it."""
    saved = here.root / HOME / SKETCH / f"{SKETCH}.html"
    saved.write_text(
        """<!DOCTYPE html><title>x</title><body><script>
        for (const reach of [() => { parent.document.title = 'reached'; }, () => { top.location = 'https://example.org/top'; },
          () => { open('https://example.org/window'); }, () => { fetch('https://example.org/fetched').catch(() => 0); },
          () => { parent.postMessage({ state: 'open' }, '*'); }]) { try { reach(); } catch { /* it is refused */ } }
        setTimeout(() => { location = 'https://example.org/moved'; }, 100);
        </script>""",  # noqa: E501 - a script, a step to a line
        encoding="utf-8",
    )
    page = opens(V2)
    until(page, FRAMES)
    page.wait(1)
    assert page.ask("() => document.title") == "First coffee, version 2 · Sketch explorer"
    assert page.ask(HEADING).startswith("First coffee")


def test_the_history_shows_the_words_before_beside_the_words_after(opens: Opens) -> None:
    page = opens(STAND, (1400, 3000))
    sides = (
        "() => [...document.querySelectorAll('.timeline .before-now p')].map(p => p.textContent)"
    )
    assert until(page, sides) == [
        *("coffee cart", "coffee stand"),
        *("Is the coffee-cart.", "Sells coffee where people wait."),
        *("nothing", "coffee stand el-002"),
    ]
    assert f"by {pd.PERSON} · why: {RENAMED_BECAUSE}" in page.ask(WORDS)
    page.ask("() => { document.querySelector('.timeline details').open = true; }")
    beside = "() => document.querySelectorAll('.timeline .pair iframe').length"
    assert until(page, beside) == 2


def test_what_needs_a_look_is_marked_wherever_it_appears(opens: Opens) -> None:
    page = opens()
    marks = "() => document.querySelectorAll('main .tag.look').length"
    assert until(page, marks) == 3  # Each in the box, and the sketch beside its picture.
    page.ask("() => document.querySelector('main .look-box li a').click()")
    until(page, f"() => location.hash === '#{EXPERIENCE}'")
    assert "changed since this was last written or confirmed" in page.ask(WORDS)
    assert page.ask(marks) == 1


def test_the_products_words_are_text_on_the_page(opens: Opens) -> None:
    page = opens(CUSTOMER)
    assert UNSAFE in until(page, WORDS)
    assert page.ask("() => document.querySelectorAll('.facts b').length") == 0
    assert page.ask("() => document.title") == "Early customer · Sketch explorer"


def test_a_name_is_found_by_an_earlier_one_and_by_the_keyboard(opens: Opens) -> None:
    page = opens()
    finds = """wanted => { const find = document.querySelector('#find'); find.value = wanted;
      find.dispatchEvent(new Event('input'));
      return [...document.querySelectorAll('.match > a > span')].map(each => each.textContent); }"""
    assert page.ask(finds, "coffee cart") == ["coffee stand"]
    enter = "new KeyboardEvent('keydown', { key: 'Enter' })"
    page.ask(f"() => {{ document.querySelector('#find').dispatchEvent({enter}); }}")
    until(page, f"() => location.hash === '#{STAND}'")
    assert page.ask(finds, "umbrella") == []
    assert page.ask("() => document.querySelector('.found').textContent") == "Nothing has that name"


def test_a_drawing_is_there_only_near_the_window_and_going_back_returns_to_it(opens: Opens) -> None:
    page = opens(STAND, (1000, 500))
    page.wait(0.5)
    page.ask("() => scrollTo(0, 700)")
    page.wait(0.5)
    loaded = page.ask(FRAMES)
    page.ask("at => { location.hash = at; }", CUSTOMER)
    until(page, f"() => location.hash === '#{CUSTOMER}' && scrollY === 0")
    page.ask("() => history.back()")
    until(page, f"() => location.hash === '#{STAND}' && scrollY === 700")
    # A page long enough to leave its first drawing far behind.
    page.ask("() => { document.querySelector('main').style.paddingTop = '9000px'; }")
    let_run(page, lambda: page.ask(FRAMES) == 0)
    assert (loaded, page.ask(FRAMES)) == (1, 0)
