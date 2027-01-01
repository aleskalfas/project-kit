"""The base product-development's pages for a person stand on (`page_base.py`, ADR-128): its
outer page in three kinds, each under its own policy and with every shared look; that each look
stays in its block or its page (point 5), and each block is written only where it is made (point 4);
that the sketch explorer stands on it as the page that works, its scripts filling the templates the
base puts there (point 3); that a page only draws, from what its command gave it (ADR-129 point 3);
and that every page works on a phone (point 6).

Each style in `pages/` of the shared code is held to point 5, and so is each style a command makes.
The last tests need a browser."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_library import LIB, load_named
from tests.product_development_pages import (
    EXPLORED,
    PRESSED,
    WINDOWS,
    amiss,
    amiss_in,
    drawn,
    explorer,
)
from tests.product_development_pages import pages as build
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import goes
from tests.test_product_development_sketch_page_sizes import Shown

page_base, sketch_page, stylesheet, view_names, markup = load_named(
    "page_base", "sketch_page", "stylesheet", "sketch_view_names", "markup"
)

FOLDER = LIB / "pages"
BLOCKS = {_file.stem: _file for _file in sorted((FOLDER / "blocks").glob("*.css"))}
#: Each style the base puts into every page, by what its names begin with.
SHARED = {"base": FOLDER / "base/base.css"} | {
    module.replace("_", "-"): file for module, file in BLOCKS.items()
}
#: Each page's own style, by what its names begin with, which is the name of the page's folder.
OWN = {
    file.parent.name.replace("_", "-"): file
    for file in sorted(FOLDER.glob("*/*.css"))
    if file.parent.name not in ("base", "blocks")
}
CODES = {**SHARED, **OWN}
PAGES = ("pictures", "places", "all-pictures")

_NAME = re.compile(r"[.#](-?[A-Za-z_][\w-]*)")
_BRACKETS = re.compile(r"\[[^\]]*\]")


@dataclass(frozen=True)
class Built:
    """Pages built from samples, by their names: each page, how to draw it once more, and the
    folder that holds the files they were built from."""

    pages: dict[str, str]
    again: dict[str, Callable[[], str]]
    root: Path


@pytest.fixture(scope="module")
def showing(tmp_path_factory: pytest.TempPathFactory) -> Built:
    root = tmp_path_factory.mktemp("pages")
    with drawn() as again:
        return Built(build(root), again, root)


@pytest.fixture(scope="module")
def working(tmp_path_factory: pytest.TempPathFactory) -> Built:
    root = tmp_path_factory.mktemp("explorer")
    with drawn() as again:
        return Built({"explorer": explorer(root)}, again, root)


@pytest.fixture(scope="module")
def pages(showing: Built) -> dict[str, str]:
    """The pages laid out in advance, by the name each one's own style has."""
    return showing.pages


@pytest.fixture(scope="module")
def explored(working: Built) -> str:
    """The sketch explorer."""
    return working.pages["explorer"]


def begins(name: str, code: str) -> bool:
    return name == code or name.startswith(f"{code}-")


def named(sheet: Any) -> set[str]:
    """Each class and id the rules of `sheet` name."""
    selectors = (_BRACKETS.sub("", each) for rule in sheet.rules for each in rule.selectors)
    return {name for each in selectors for name in _NAME.findall(each)}


def made_by_the_command(page: str) -> str:
    """The style on `page` that stands in none of the capability's files."""
    [style] = [tag for tag in markup.read(page).root.all() if tag.name == "style"]
    made = style.code.lstrip("\n")
    for file in sorted(pd.CAPABILITY.glob("**/*.css")):
        made = made.replace(_read(file), "")
    return made


# --- a page only draws ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "built"), [*((name, "showing") for name in PAGES), ("explorer", "working")]
)
def test_a_page_is_drawn_the_same_once_the_files_it_came_from_are_gone(
    name: str, built: str, request: pytest.FixtureRequest
) -> None:
    """What draws a page has all it shows from the command, and reads none of the person's files."""
    of: Built = request.getfixturevalue(built)
    elsewhere = of.root.with_name(f"{of.root.name}-gone")
    of.root.rename(elsewhere)
    try:
        assert of.again[name]() == of.pages[name]
    finally:
        elsewhere.rename(of.root)


# --- the outer page ---------------------------------------------------------------------------


def head(page: str) -> Any:
    [found] = [tag for tag in markup.read(page).root.all() if tag.name == "head"]
    return found


def looks(page: str) -> str:
    [style] = [tag for tag in head(page).tags if tag.name == "style"]
    return style.code


def policy(page: str) -> dict[str, str]:
    """What the policy of `page` says, which stands before all else it holds."""
    first = head(page).tags[0]
    assert first.get("http-equiv") == "Content-Security-Policy"
    parts = (each.strip().partition(" ") for each in str(first.get("content")).split(";"))
    return {what: held for what, _, held in parts}


def test_a_page_that_only_shows_runs_no_script_and_one_that_works_only_what_it_holds() -> None:
    shows = page_base.shows("Bicycles", ["<h1>Bicycles</h1>"], ["<p>A bell.</p>"], "")
    works = page_base.works("Bicycles", "<main></main>", "document.title = 'Bells';\n", "")
    assert "script-src" not in policy(shows)
    assert policy(works).get("script-src") == "'unsafe-inline'"
    for page in (shows, works):
        held = policy(page)
        assert (held["default-src"], held["img-src"]) == ("'none'", "data:")
        assert (held["form-action"], held["base-uri"]) == ("'none'", "'none'")
    tags = {tag.name for tag in markup.read(shows).root.all()}
    assert {"header", "main"} <= tags and "script" not in tags
    [script] = [tag for tag in markup.read(works).root.all() if tag.name == "script"]
    assert "document.title = 'Bells';" in script.code


def test_a_page_that_finds_runs_the_one_script_its_policy_names_and_loads_nothing(
    shared: Any,
) -> None:
    script = "document.title = 'Café\u2026';\n"
    finds = page_base.finds("Bicycles", ["<h1>Bicycles</h1>"], ["<p>A bell.</p>"], script, "")
    shows = page_base.shows("Bicycles", ["<h1>Bicycles</h1>"], ["<p>A bell.</p>"], "")
    admitted = policy(finds).pop("script-src", "")
    assert re.fullmatch(r"'sha256-[\w+/]+=*'", admitted)
    assert policy(finds) == {**policy(shows), "script-src": admitted}
    planted = finds.replace("</main>", "<script>document.title = 'Other';</script></main>")
    for page in (finds, planted):
        assert shared.open(page).ask("() => document.title") == "Café\u2026"
    changed = finds.replace("Café", "Cafe")
    assert shared.open(changed).ask("() => document.title") == "Bicycles"


def test_a_page_that_works_runs_no_script_but_its_own_and_those_it_says_its_frame_holds(
    shared: Any,
) -> None:
    own, framed = "document.title = 'Bells';\n", "document.title = 'Framed';"
    pressed = "document.title = 'Pressed'"
    scripts = page_base.FramedScripts((framed,), (pressed,))
    body = f'<main><button onclick="{pressed}">Ring</button></main>'
    works = page_base.works("Bicycles", body, own, "", scripts)
    admitted = policy(works).pop("script-src", "")
    assert "'unsafe-inline'" not in admitted and admitted.count("'sha256-") == 3
    assert policy(works) == {
        **policy(page_base.works("Bicycles", body, own, "")),
        "script-src": admitted,
    }
    planted = "<script>document.title = 'Other';</script>"
    named = f"<script>{framed}</script>"
    for more, title in (("", "Bells"), (planted, "Bells"), (named, "Framed")):
        page = shared.open(works.replace("</body>", f"{more}</body>"))
        assert page.ask("() => document.title") == title
        page.ask("() => document.querySelector('button').click()")
        assert page.ask("() => document.title") == "Pressed"
    # Without one that stands in an attribute, none may.
    bare = page_base.works("Bicycles", body, own, "", page_base.FramedScripts((framed,), ()))
    page = shared.open(bare)
    page.ask("() => document.querySelector('button').click()")
    assert page.ask("() => document.title") == "Bells"


def test_a_page_that_works_is_held_as_the_saved_sketches_that_play_in_it_are() -> None:
    assert sketch_page.POLICY == page_base.WORKS


def test_the_explorer_comes_from_the_base_as_a_page_that_works(explored: str) -> None:
    assert policy(explored) == policy(page_base.works("", "", "", ""))
    assert head(explored).tags[0].get("content") == sketch_page.POLICY
    held = "".join(_read(file) for file in (*SHARED.values(), OWN["explorer"]))
    assert looks(explored).lstrip("\n") == held


def templates(page: str) -> dict[str, Any]:
    """Each block `page` holds empty for its scripts, by the name they ask for it with."""
    return {
        str(tag.get("data-block")): tag
        for tag in markup.read(page).root.all()
        if tag.name == "template"
    }


def test_the_explorers_scripts_ask_for_each_block_the_base_holds_empty_and_for_no_other(
    explored: str,
) -> None:
    scripts = "".join(_read(file) for file in sorted((FOLDER / "explorer").glob("?-*.js")))
    asked = set(re.findall(r"\b(?:block|listing)\('([\w-]+)'", scripts))
    assert asked and asked == templates(explored).keys()


def test_every_page_holds_every_shared_look_the_bases_first_and_its_own_last() -> None:
    own = ".bicycles-bell{color:#000}\n"
    for page in (
        page_base.shows("B", [], [], own),
        page_base.finds("B", [], [], "", own),
        page_base.works("B", "", "", own),
    ):
        style, shared = looks(page), [_read(file) for file in SHARED.values()]
        assert len(shared) > 3 and all(shared)
        places = [style.find(each) for each in shared]
        assert -1 not in places
        assert places[0] == min(places) and style.endswith(own)


@pytest.mark.parametrize("name", PAGES)
def test_the_pages_laid_out_in_advance_stand_on_the_base(pages: dict[str, str], name: str) -> None:
    held = looks(pages[name])
    assert all(_read(file) in held for file in SHARED.values())
    held_to = policy(pages[name])
    assert ("script-src" in held_to) == (name == "all-pictures")
    held_to.pop("script-src", None)
    assert held_to == policy(page_base.shows("", [], [], ""))
    assert {"base", name} <= shown_on(pages[name], name) <= {*SHARED, name}


def test_each_shared_look_stands_on_a_page(pages: dict[str, str]) -> None:
    assert set().union(*(shown_on(page, name) for name, page in pages.items())) >= {*SHARED}


def shown_on(page: str, name: str) -> set[str]:
    """What the names on the page `name` belong to."""
    return {begun for tag in pieces(page) for begun in owners(tag, name)}


@pytest.mark.parametrize("name", ["pictures"])
def test_a_page_that_has_moved_holds_no_look_but_the_shared_ones_and_its_own(
    pages: dict[str, str], name: str
) -> None:
    assert name in OWN
    held = "".join(_read(file) for file in (*SHARED.values(), OWN[name]))
    assert looks(pages[name]).lstrip("\n") == held


@pytest.mark.parametrize("name", ["pictures", "places"])
def test_each_photos_data_stands_in_a_page_twice_at_the_most(
    pages: dict[str, str], name: str
) -> None:
    """The page of all pictures holds two copies of each instead, which its own tests count."""
    photos = re.findall(r"data:image/\w+;base64,([\w+/=]+)", pages[name])
    assert len(set(photos)) > 1
    assert all(photos.count(each) <= 2 for each in set(photos))


# --- a look stays in its block ----------------------------------------------------------------


def test_no_name_belongs_to_two_styles() -> None:
    codes = [*CODES, *(each for each in PAGES if each not in CODES)]
    assert not [(one, two) for one in codes for two in codes if one != two and begins(one, two)]


def faults(text: str, code: str) -> Iterator[str]:
    """What of the style `text`, whose names begin with `code`, reaches past its own block or
    page."""
    sheet = stylesheet.read(text)
    if code == "base":  # Which alone styles plain things.
        yield from (f"names `{name}`" for name in named(sheet) if not begins(name, code))
    else:
        yield from view_names.in_style(sheet, code)
    yield from (f"names the id `{name}`" for name in named(sheet) if not begins(name, code))
    for rule in sheet.rules:
        for name, value in rule.declarations:
            if name.startswith("--") and not begins(name[2:], code):
                yield f"gives the value `{name}`"
            for used in re.findall(r"var\(--([\w-]+)", value):
                if not (begins(used, code) or begins(used, "base")):
                    yield f"takes the value `--{used}`"


@pytest.mark.parametrize("code", CODES)
def test_a_style_names_and_styles_only_what_is_its_own(code: str) -> None:
    text = _read(CODES[code])
    assert named(stylesheet.read(text))
    assert list(faults(text, code)) == []


@pytest.mark.parametrize("name", PAGES)
def test_so_does_a_style_a_command_makes(pages: dict[str, str], name: str) -> None:
    made = made_by_the_command(pages[name])
    assert bool(named(stylesheet.read(made))) == (name != "pictures")
    assert list(faults(made, name)) == []


@pytest.mark.parametrize(
    "leaks",
    [
        ".bell{color:#000}",
        ".places-bell p{color:#000}",
        ".places-bell .base-note{color:#000}",
        "#bell:checked~.places-bell{color:#000}",
        ".places-bell{--bell:1}",
        ".places-bell{color:var(--picture-frame-bell)}",
        "@media (min-width:900px){h2{color:#000}}",
    ],
)
def test_a_style_that_reaches_further_is_found(leaks: str) -> None:
    assert list(faults(leaks, "places"))
    assert not list(faults(".places-bell,.places-bell:not(.places-rung){color:#000}", "places"))


def pieces(page: str) -> list[Any]:
    return [tag for tag in markup.read(page).root.all() if tag.classes]


def owner(name: str, page: str) -> str:
    """What the names of the style that `name` belongs to begin with. One of no moved style is the
    page's own."""
    return next((code for code in CODES if begins(name, code)), page)


def owners(tag: Any, page: str) -> set[str]:
    return {owner(name, page) for name in tag.classes}


@pytest.mark.parametrize("name", PAGES)
def test_a_piece_of_a_page_carries_the_names_of_one_style(pages: dict[str, str], name: str) -> None:
    for tag in pieces(pages[name]):
        [code] = owners(tag, name)
        given = [each for each, _ in stylesheet.declared(tag.get("style") or "")]
        if code in CODES:
            loose = [each for each in tag.classes if not begins(each, code)]
            assert not loose, f"`{tag.get('class')}` holds {loose}"
            assert all(begins(each[2:], code) for each in given if each.startswith("--")), given


def block(name: str) -> str:
    """The block the shared `name` belongs to: each plain block of the base is one."""
    code = next(code for code in SHARED if begins(name, code))
    return "-".join(name.split("-")[:2]) if code == "base" else code


def test_a_block_sets_no_space_around_itself(pages: dict[str, str]) -> None:
    outer = {
        name
        for page in PAGES
        for tag in pieces(pages[page])
        if owners(tag, page) <= SHARED.keys()
        for name in tag.classes
        if tag.holder is None or block(name) not in _blocks_of(tag.holder, page)
    }
    assert {"base-fold", "base-list", "picture-numbers-shown", "statement-markup-list"} <= outer
    found = []
    for file in SHARED.values():
        for rule in stylesheet.read(_read(file)).rules:
            spaced = [
                f"{name}:{value}"
                for name, value in rule.declarations
                if name.startswith("margin") and set(value.split()) - {"0", "auto"}
            ]
            last = {each: re.split(r"[\s>+~]+", each)[-1] for each in rule.selectors}
            found += [
                (selector, spaced)
                for selector, styled in last.items()
                if spaced and outer & set(_NAME.findall(styled))
            ]
    assert found == []


def _blocks_of(tag: Any, page: str) -> set[str]:
    return {block(name) for name in tag.classes if owner(name, page) in SHARED}


@pytest.mark.parametrize("code", SHARED)
def test_a_block_is_written_only_where_it_is_made(code: str) -> None:
    makes = {"base": "page_base"}.get(code, code.replace("-", "_"))
    file = SHARED[code]
    names = "|".join(map(re.escape, named(stylesheet.read(_read(file)))))
    written = re.compile(rf"(?<![\w-])(?:{names})(?![\w-])")
    texts = [
        each
        for kind in ("py", "js", "css", "html")
        for each in pd.CAPABILITY.glob(f"**/*.{kind}")
        if each != file and "__pycache__" not in each.parts
    ]
    found = {each.name: sorted(set(written.findall(_read(each)))) for each in texts}
    assert found.pop(f"{makes}.py", [])
    assert {name: words for name, words in found.items() if words} == {}


def _read(file: Path) -> str:
    return file.read_text(encoding="utf-8")


# --- on a phone -------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as browser:
        yield browser


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
@pytest.mark.parametrize("name", PAGES)
def test_nothing_runs_off_the_side_and_a_finger_has_room_on_all_that_has_moved(
    pages: dict[str, str], shared: Any, name: str, window: Any
) -> None:
    """Until a page's own style has moved, what is its own is asked for no room for a finger."""
    of_the_blocks = "summary, a[class^='base-'], :is(a, label)[class^='picture-numbers-']"
    pressed = PRESSED if name in OWN else of_the_blocks
    assert amiss(shared, pages[name], window, pressed) == []


@pytest.mark.parametrize(("asked", "scrolls"), [("no-preference", "smooth"), ("reduce", "auto")])
def test_a_page_scrolls_smoothly_only_where_the_persons_system_asks_for_no_less_motion(
    shared: Any, monkeypatch: pytest.MonkeyPatch, asked: str, scrolls: str
) -> None:
    monkeypatch.setitem(pd.LIB["browser"].READER, "prefers-reduced-motion", asked)
    page = shared.open(page_base.shows("Bicycles", [], [], ""))
    how = "() => getComputedStyle(document.documentElement).scrollBehavior"
    assert page.ask(how) == scrolls


#: Each class on what the page holds, its frames' own pages left out, a list for each piece.
NAMES = "() => [...document.querySelectorAll('[class]')].map(each => [...each.classList])"


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_the_explorer_works_on_a_phone_on_each_kind_of_thing_it_shows(
    explored: str, shared: Any, window: Any
) -> None:
    page = shared.open(explored, (window.width, window.height))
    shown = Shown(page, window)
    found = {}
    for kind, at in EXPLORED.items():
        goes(page, at)
        found[kind] = amiss_in(shown, window)
        for names in shown.ask(NAMES):
            assert len({owner(name, "") for name in names}) == 1, (kind, names)
    assert {kind: faults for kind, faults in found.items() if faults} == {}
    assert page.messages == []


def test_a_word_that_looks_like_a_place_in_a_block_stays_a_word(
    shared: Any, tmp_path: Path
) -> None:
    """And one that looks like markup, wherever a person's words go into a block."""
    page = shared.open(explorer(tmp_path, "{held} <b>{words}</b>"))
    for kind in ("element", "view", "request"):
        goes(page, EXPLORED[kind])
        assert "{held} <b>{words}</b>" in page.ask("() => document.querySelector('main').innerText")
    assert page.messages == []


@pytest.mark.parametrize("given", ["{}", "{ words: undefined }"], ids=["none", "undefined"])
def test_a_block_whose_place_is_given_nothing_is_an_error(shared: Any, given: str) -> None:
    asks = f"""
try {{ block('note', {given}); }} catch (error) {{ document.body.dataset.said = error.message; }}
"""
    script = _read(FOLDER / "explorer/1-dom.js") + asks
    page = shared.open(page_base.works("Bicycles", "", script, ""))
    assert page.ask("() => document.body.dataset.said") == "the block note is given no words"


def test_a_page_of_the_explorer_holds_no_empty_paragraph(explored: str, shared: Any) -> None:
    page = shared.open(explored)
    empty = "() => [...document.querySelectorAll('main p')].filter(e => !e.textContent).length"
    for kind, at in EXPLORED.items():
        goes(page, at)
        assert page.ask(empty) == 0, kind
