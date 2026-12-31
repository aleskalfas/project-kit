"""The page of a sketch (product-development DEC-007 points 2, 7 and 9, DEC-008 points 1, 2, 4 and
6): what the shipped script does with a page, read in a real browser where one starts here, and what
the shipped reference drawing shows of the markup, read from its text."""

from __future__ import annotations

import html
import json
import math
import re
import subprocess
import threading
import time
from collections.abc import Callable
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_library import LIB
from tests.test_visual_communication_viewing_browser import found_browser, real_browser

SKETCHES = LIB / "sketches"
REFERENCE = (SKETCHES / "default-style.html").read_text(encoding="utf-8")

#: How long a browser may take over one page, in seconds.
PATIENCE = 60


# --- a page, read in a browser ------------------------------------------------------------------


def put_together(page: str, words: dict[str, Any], steps: str) -> str:
    """`page` as the save writes it, the policy its scripts must run under among what that puts in,
    and `steps`, JavaScript whose value the test reads, run once the page has loaded."""
    whole = pd.LIB["sketch_page"].put_together(page, words)
    asks = (
        f"<script>{HELPERS}(async () => {{ let seen; try {{ seen = await (async () => {{ {steps} "
        f"}})(); }} catch (e) {{ seen = {{ stopped: String(e) }}; }} "
        "const said = document.createElement('pre'); said.id = 'seen'; "
        "said.textContent = JSON.stringify(seen); document.body.append(said); })();</script>"
    )
    return whole.replace("</body>", f"{asks}</body>")


#: What the steps of a test use: a wait, the outline's lines as they read, what is lit or picked in
#: the list and in the drawing, and a mouse event at the middle of a thing.
HELPERS = """
const wait = ms => new Promise(done => setTimeout(done, ms));
const all = (what, from = document) => [...from.querySelectorAll(what)];
const one = what => document.querySelector(what);
const words = what => what?.textContent ?? null;
const outline = one('.sketch-outline-button');
const above = item => item.parentNode.closest('li');
const deep = item => (item ? 1 + deep(above(item)) : 0);
const rows = () => all('.sketch-outline-row')
  .map(row => '  '.repeat(deep(above(row.closest('li')))) + row.textContent);
const row = name => all('.sketch-outline-row')
  .find(each => words(each.querySelector('b')) === name);
const marked = how => [
  words(one(`.sketch-outline-row.${how} b`)), words(one(`.sketch-outline-box.${how} text`))];
const about = () => all('.sketch-outline-about').filter(each => each.offsetHeight)
  .map(each => each.innerText.split('\\n').filter(Boolean));
const at = (what, kind) => {
  const { x, y, width, height } = what.getBoundingClientRect();
  what.dispatchEvent(new MouseEvent(kind, {
    clientX: x + width / 2, clientY: y + height / 2, bubbles: true, cancelable: true }));
};
const state = name => one(`[data-part="${name}"]`).dataset.state;
const pill = name => all('.sketch-outline-state').find(each => words(each) === name);
"""

Opens = Callable[..., Any]


@pytest.fixture(scope="module")
def browser(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A browser that opens a page here. Skips, with its own words, where it does not start."""
    found = found_browser()
    assert found is not None
    page = tmp_path_factory.mktemp("planted") / "planted.html"
    page.write_text("<!DOCTYPE html><p id='seen'></p><script>seen.append('ran')</script>")
    try:
        done = dumped(found, page)
    except subprocess.TimeoutExpired:
        pytest.skip(f"the browser did not open a page within {PATIENCE} seconds")
    if "ran</p>" not in done.stdout:
        pytest.skip(f"the browser does not start here: {done.stderr.strip()[-400:]}")
    return found


def dumped(browser: Path, page: Path, *more: str) -> subprocess.CompletedProcess[str]:
    """What the page holds once it has run, as the browser, asked `more`, prints it."""
    argv = [str(browser), "--headless=new", f"--user-data-dir={page.parent / 'profile'}"]
    argv += ["--no-first-run", "--disable-background-networking", "--window-size=1600,900"]
    argv += [
        "--host-resolver-rules=MAP * ~NOTFOUND",
        "--virtual-time-budget=4000",
        *more,
        "--dump-dom",
    ]
    return subprocess.run(
        [*argv, page.as_uri()], capture_output=True, text=True, check=False, timeout=PATIENCE
    )


@pytest.fixture
def opens(browser: Path, tmp_path: Path) -> Opens:
    """Open a page as the save would write it, take `steps` on it, and give their value."""

    def opened(page: str, steps: str, words: dict[str, Any] | None = None, *more: str) -> Any:
        file = tmp_path / "page.html"
        file.write_text(put_together(page, words or {}, steps), encoding="utf-8")
        done = dumped(browser, file, *more)
        said = re.search(r'<pre id="seen">(.*?)</pre>', done.stdout, re.DOTALL)
        assert said is not None, done.stderr
        return json.loads(html.unescape(said[1]))

    return opened


def read_in_pieces(browser: Path, page: str, tmp_path: Path) -> str:
    """What the browser holds of `page`, which a server gives it in two pieces, naming no encoding:
    first all that comes before the first letter beyond ASCII, then, once that was read, the rest. A
    browser that has to guess then guesses wrong, as it now and then does of a file."""
    whole = page.encode("utf-8")
    beyond = next(at for at, each in enumerate(whole) if each > 127)

    class Pieces(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(whole)))
            self.end_headers()
            self.wfile.write(whole[:beyond])
            self.wfile.flush()
            time.sleep(0.5)
            self.wfile.write(whole[beyond:])

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Pieces)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    argv = [str(browser), "--headless=new", f"--user-data-dir={tmp_path / 'profile'}"]
    argv += ["--no-first-run", "--disable-background-networking", "--virtual-time-budget=4000"]
    try:
        address = f"http://127.0.0.1:{server.server_port}/"
        return subprocess.run(
            [*argv, "--dump-dom", address],
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=PATIENCE,
        ).stdout
    finally:
        server.shutdown()
        server.server_close()


# --- a small page of its own --------------------------------------------------------------------


def view(code: str, inside: str, states: str = "", script: str = "") -> str:
    """A view of the markup's form: `inside`, with a script that has it known to `script` as
    `root`, and tells what holds it with `say`."""
    declares = f' data-states="{states}"' if states else ""
    say = (
        "const root = document.currentScript.parentNode, say = (what, state) => "
        "root.dispatchEvent(new CustomEvent('view-announces', { bubbles: true, detail: "
        f"{{ element: '{code[7:13]}', view: '{code}', what, state }} }}));"
    )
    return (
        f'<svg class="{code}" data-view="{code}"{declares} width="200" height="100" '
        f'viewBox="0 0 200 100">{inside}<script>(() => {{ {say} {script} }})();</script></svg>'
    )


def box(x: int = 0, y: int = 0, more: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="40" height="30" fill="#eee" {more}/>'


#: A booking screen that holds a slot picker, whose view it places, and plain parts; the picker's
#: script counts each click and says that a slot was chosen.
PICKER = view(
    "vw-001-el-003-a",
    f'{box()}<g data-part="late-slot" data-element="el-006-late-slot"></g>',
    "waiting chosen",
    "root.addEventListener('click', () => { root.dataset.clicks = 1 + +(root.dataset.clicks || 0); "
    "say('slot-chosen', 'chosen'); });",
)
SCREEN = view(
    "vw-001-el-002-a",
    f'{box(100, 60)}<g data-part="slot-picker" data-element="el-003-slot-picker" '
    f'data-state="waiting">{PICKER}</g>'
    f'<g data-part="arrival-notice" data-element="el-004-arrival-notice">{box(60)}</g>',
    "empty booked",
    "root.addEventListener('view-announces', event => { "
    "if (event.target !== root) say('booked', 'booked'); });",
)
SKETCH = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>A booking</title></head>
<body style="margin:0">
<svg data-drawing data-states="at-first on-the-way" data-state="at-first" viewBox="0 0 1600 900" style="display:block;width:100vw;height:100vh">
<g data-part="rider-phone-10" data-element="el-005-rider-phone" transform="translate(900 200)">{box()}</g>
<g data-part="rider-phone-2" data-element="el-005-rider-phone" transform="translate(700 200)">{box()}</g>
<g data-part="booking-screen" data-element="el-002-booking-screen" data-state="empty" transform="translate(100 200)">{SCREEN}</g>
<g data-note="1" data-elements="el-003-slot-picker el-004-arrival-notice"><text y="600"><tspan>choosing a slot </tspan><tspan>sends the notice</tspan></text></g>
</svg>
</body>
</html>"""  # noqa: E501 - the markup of a page, a tag to a line

WORDS = {
    "el-003": {"purpose": "Holds the </script> slots", "how-it-works": "Lists the soonest first"},
    "el-004": {"purpose": "Says who has come"},
}


@real_browser
def test_the_outline_lists_the_parts_by_what_holds_what_and_then_by_name(opens: Opens) -> None:
    seen = opens(SKETCH, "outline.click(); return [rows(), all('.sketch-outline-box').length];")
    assert seen == [
        [
            "booking-screen el-002",
            "  arrival-notice el-004",
            "  slot-picker el-003",
            "    late-slot el-006, not drawn yet",
            "rider-phone-2 el-005",
            "rider-phone-10 el-005",
        ],
        5,
    ]


@real_browser
def test_a_part_is_lit_and_picked_from_the_list_and_from_the_drawing(opens: Opens) -> None:
    seen = opens(
        SKETCH,
        """
        outline.click();
        const got = {};
        row('arrival-notice').onmouseenter(); got.pointed = marked('is-over');
        row('arrival-notice').onmouseleave(); got.left = marked('is-over');
        row('slot-picker').click(); got.picked = marked('is-on'); got.words = about();
        const notice = one('[data-part="arrival-notice"] rect');
        at(notice, 'mousemove'); got.over = marked('is-over'); got.still = marked('is-on');
        at(notice, 'click'); got.clicked = marked('is-on'); got.other = about();
        outline.click(); outline.click(); got.shownAgain = marked('is-on');
        return got;
        """,
        WORDS,
    )
    note = ["Your note", "choosing a slot sends the notice"]
    assert seen["pointed"] == ["arrival-notice"] * 2
    assert seen["left"] == [None, None]
    assert seen["picked"] == ["slot-picker"] * 2
    assert seen["words"] == [
        [
            *("What it is for", "Holds the </script> slots"),
            *("How it works", "Lists the soonest first"),
            *note,
            *("Show it", "waitingchosen"),
        ]
    ]
    assert seen["over"] == seen["clicked"] == ["arrival-notice"] * 2
    assert seen["still"] == ["slot-picker"] * 2
    assert seen["other"] == [["What it is for", "Says who has come", *note]]
    assert seen["shownAgain"] == [None, None]


@real_browser
def test_a_click_only_picks_while_the_outline_is_shown(opens: Opens) -> None:
    seen = opens(
        SKETCH,
        """
        const picker = one('[data-part="slot-picker"] [data-view]'), got = [];
        const drawn = picker.querySelector('rect');
        outline.click(); at(drawn, 'click'); got.push([picker.dataset.clicks || 0, state('booking-screen')]);
        outline.click(); at(drawn, 'click'); got.push([picker.dataset.clicks || 0, state('booking-screen')]);
        return got;
        """,  # noqa: E501 - each line is one step
    )
    assert seen == [[0, "empty"], ["1", "booked"]]


@real_browser
def test_a_view_the_page_places_has_its_new_state_named_on_its_part(opens: Opens) -> None:
    """The picker stands in the screen's view, which alone answers for it."""
    seen = opens(
        SKETCH,
        "at(one('[data-part=\"slot-picker\"] rect'), 'click'); "
        "return [state('booking-screen'), state('slot-picker')];",
    )
    assert seen == ["booked", "waiting"]


@real_browser
def test_each_state_the_page_and_its_views_declare_can_be_shown(opens: Opens) -> None:
    seen = opens(
        SKETCH,
        """
        outline.click();
        const got = [one('[data-drawing]').dataset.state, state('booking-screen'), state('slot-picker')];
        pill('on the way').click(); got.push(one('[data-drawing]').dataset.state);
        row('booking-screen').click(); pill('booked').click(); got.push(state('booking-screen'));
        row('slot-picker').click(); pill('chosen').click(); got.push(state('slot-picker'));
        return got;
        """,  # noqa: E501 - each line is one step
    )
    assert seen == ["at-first", "empty", "waiting", "on-the-way", "booked", "chosen"]


@real_browser
def test_a_sketch_has_no_steps_and_a_high_drawing_scrolls(opens: Opens) -> None:
    steps = (
        "return [!!one('.sketch-steps'), document.body.scrollHeight > document.body.clientHeight, "
        "one('[data-drawing]').getBoundingClientRect().width];"
    )
    assert opens(SKETCH, steps) == [False, False, 1600]
    high = SKETCH.replace("0 0 1600 900", "0 0 1600 3200").replace("height:100vh", "")
    # A scroll bar takes room on some systems and lies over the page on others.
    beside_the_bar = steps.replace(".width]", ".width - document.body.clientWidth]")
    assert beside_the_bar != steps
    assert opens(high, beside_the_bar) == [False, True, 0]


@real_browser
def test_the_outline_reads_alike_in_light_and_dark(opens: Opens) -> None:
    steps = """
        outline.click(); row('slot-picker').click();
        const looks = each => { const s = getComputedStyle(each); return [s.color, s.backgroundColor]; };
        return [matchMedia('(prefers-color-scheme: dark)').matches,
          ['.sketch-outline', '.sketch-outline-row.is-on b', '.sketch-outline-state'].map(one).map(looks)];
        """  # noqa: E501 - each line is one step
    (light, in_light), (dark, in_dark) = (
        opens(SKETCH, steps, WORDS, f"--blink-settings=preferredColorScheme={scheme}")
        for scheme in (1, 0)
    )
    assert (light, dark) == (False, True)
    assert in_light == in_dark
    assert in_light[0] == ["rgb(31, 41, 55)", "rgb(255, 255, 255)"]


def storyboard(*frames: str) -> str:
    """A page of frames, each a group that `frames` fills, numbered from 1."""
    held = "\n".join(f'<g data-frame="{n}">{each}</g>' for n, each in enumerate(frames, 1))
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head><title>Frames</title></head>\n<body>\n'
        f'<svg data-drawing viewBox="0 0 1600 900">\n{held}\n</svg>\n</body>\n</html>'
    )


@real_browser
def test_a_page_that_declares_no_encoding_reads_right_whatever_a_browser_guesses(
    browser: Path, tmp_path: Path
) -> None:
    caption = "1. Café – the rider picks"
    page = storyboard(f"<text data-caption>{caption}</text>{box()}")
    assert "charset" not in page
    held = read_in_pieces(browser, put_together(page, {}, "return null;"), tmp_path)
    assert f'<text data-caption="">{caption}</text>' in held


@real_browser
def test_the_outline_passes_over_a_frame_inside_a_view(opens: Opens) -> None:
    """The check finds such a frame (DEC-008 point 8). A part in it is listed under the part that
    holds the view, and the page's own frame keeps its own caption."""
    inner = (
        '<g data-frame="1"><text data-caption>9. Not the page\'s</text>'
        f'<g data-part="late-slot" data-element="el-006-late-slot">{box()}</g></g>'
    )
    picker = (
        '<g data-part="slot-picker" data-element="el-003-slot-picker">'
        f"{view('vw-001-el-003-a', inner)}</g>"
    )
    page = storyboard(f"{picker}<text data-caption>1. The rider picks</text>{box(80)}")
    seen = opens(
        page,
        "outline.click(); const listed = rows(); one('.sketch-steps button:last-of-type').click(); "
        "return [listed, one('.sketch-steps span').textContent];",
    )
    assert seen == [
        ["slot-picker el-003", "  late-slot el-006"],
        "Frame 1 of 1 — The rider picks",
    ]


@real_browser
def test_a_frame_that_holds_nothing_leaves_the_drawing_shown_whole(opens: Opens) -> None:
    page = storyboard(f"<text data-caption>1. The rider books</text>{box()}", "")
    seen = opens(
        page,
        """
        const drawing = one('[data-drawing]'), next = one('.sketch-steps button:last-of-type'), got = [];
        const note = () => got.push([drawing.getAttribute('viewBox') === '0 0 1600 900', one('rect').getBoundingClientRect().width > 0]);
        note(); next.click(); note(); next.click(); note();
        return [got, one('.sketch-steps span').textContent];
        """,  # noqa: E501 - each line is one step
    )
    assert seen == [[[True, True], [False, True], [True, True]], "Frame 2 of 2 — "]


# --- the reference drawing, in the browser ------------------------------------------------------


@real_browser
def test_a_storyboard_is_stepped_through_one_frame_at_a_time(opens: Opens) -> None:
    seen = opens(
        REFERENCE,
        """
        const frames = all('[data-frame]'), bar = all('.sketch-steps button'), got = [];
        const press = key => document.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true }));
        const note = () => got.push([frames.map(f => getComputedStyle(f).display !== 'none'), one('.sketch-steps span').textContent, rows().filter(r => !r.startsWith(' ')).length]);
        outline.click(); note();
        bar[2].click(); note(); bar[2].click(); note(); bar[2].click(); note();
        press('ArrowLeft'); note(); press('Escape'); note();
        return got;
        """,  # noqa: E501 - each line is one step
    )
    first, second = "The rider hands the bicycle over", "The same van, seen from behind"
    whole = [[True, True], "All frames", 8]
    one = [[True, False], f"Frame 1 of 2 — {first}", 6]
    two = [[False, True], f"Frame 2 of 2 — {second}", 2]
    assert seen == [whole, one, two, two, one, whole]


@real_browser
def test_the_reference_drawing_runs_and_shows_every_part_in_each_state(opens: Opens) -> None:
    seen = opens(
        REFERENCE,
        """
        const got = { unseen: [], states: [] };
        addEventListener('error', e => got.unseen.push(e.message));
        outline.click();
        for (const name of ['ready', 'fetching a spare']) {
          pill(name).click(); await wait(1200);
          got.states.push(all('[data-state]').map(each => each.dataset.state));
          got.unseen.push(...rows().filter(each => each.endsWith('not drawn yet')));
        }
        return got;
        """,
    )
    assert seen["unseen"] == []
    shut = ["drawer-closed", "closed"]
    drawn = ["drawer-open", "open"]
    assert seen["states"] == [
        ["ready", *shut, "working", *shut],
        ["fetching-a-spare", *drawn, "looking-up", *drawn],
    ]


@real_browser
def test_opening_the_references_drawer_changes_one_van_and_its_frames_mechanic(
    opens: Opens,
) -> None:
    seen = opens(
        REFERENCE,
        "at(one('[data-part=\"spares-drawer\"] text'), 'click'); await wait(100); "
        'return all(\'[data-part="repair-van"], [data-part="mechanic"]\').map(p => p.dataset.state);',  # noqa: E501
    )
    assert seen == ["drawer-open", "looking-up", "drawer-closed"]


@real_browser
def test_the_references_lettering_reads_at_the_size_it_stands(opens: Opens) -> None:
    """Measured in the direction in which each is squeezed most (DEC-008 point 4)."""
    seen = opens(
        REFERENCE,
        """
        const way = one('[data-drawing]').getScreenCTM().inverse();
        return all('[data-drawing] text').map(each => {
          const { a, b, c, d } = way.multiply(each.getScreenCTM());
          const half = (a * a + b * b + c * c + d * d) / 2, area = a * d - b * c;
          return [each.textContent, parseFloat(getComputedStyle(each).fontSize) * Math.sqrt(half - Math.sqrt(Math.max(0, half * half - area * area)))];
        });
        """,  # noqa: E501 - each line is one step
    )
    smallest = limits()["lettering"]["at-least"]
    assert len(seen) > 10
    assert [said for said, size in seen if size < smallest] == []


# --- the reference drawing, from its text -------------------------------------------------------


def limits() -> Any:
    return pd.YAML(typ="safe").load((SKETCHES / "checks/limits.yaml").read_text(encoding="utf-8"))


#: The tags that never have a closing one.
VOID = ("meta", "link", "br", "img", "input", "hr")


class Tags(HTMLParser):
    """Each tag of a page, in its order: its name, its attributes, and the attributes of each tag
    that holds it, the outermost first."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.found: list[tuple[str, dict[str, str], tuple[dict[str, str], ...]]] = []
        self._open: list[dict[str, str]] = []
        self.feed(page)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        held = {name: value or "" for name, value in attrs}
        self.found.append((tag, held, tuple(self._open)))
        if tag not in VOID:
            self._open.append(held)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        held = {name: value or "" for name, value in attrs}
        self.found.append((tag, held, tuple(self._open)))

    def handle_endtag(self, tag: str) -> None:
        self._open.pop()


TAGS = Tags(REFERENCE).found


def factors(transform: str) -> tuple[float, float]:
    """The smallest and the largest a transform stretches a length, over all directions."""
    a, b, c, d = 1.0, 0.0, 0.0, 1.0
    for name, given in re.findall(r"(\w+)\(([^)]*)\)", transform):
        values = [float(each) for each in re.split(r"[ ,]+", given.strip())]
        if name == "scale":
            across, down = values[0], values[-1]
            a, b, c, d = a * across, b * across, c * down, d * down
        elif name == "skewY":
            lean = math.tan(math.radians(values[0]))
            a, b = a + c * lean, b + d * lean
        else:
            assert name == "translate", f"the reference uses no `{name}`"
    half, area = (a * a + b * b + c * c + d * d) / 2, a * d - b * c
    apart = math.sqrt(max(0.0, half * half - area * area))
    return math.sqrt(half - apart), math.sqrt(half + apart)


def test_the_reference_shows_every_mark_of_the_markup() -> None:
    shown = {name for _, held, _ in TAGS for name in held if name.startswith("data-")}
    assert shown == {
        *("data-drawing", "data-title", "data-ground", "data-frame", "data-frame-edge"),
        *("data-caption", "data-part", "data-element", "data-label", "data-annotation"),
        *("data-note", "data-elements", "data-states", "data-state", "data-view", "data-flat"),
        "data-far",
    }


def test_the_reference_is_a_page_a_sketcher_writes() -> None:
    """It holds nothing the save puts in, and names no address outside itself (DEC-007 point 8)."""
    assert "http-equiv" not in REFERENCE and "sketch-outline" not in REFERENCE
    named = set(re.findall(r"https?://[^\s'\"<>)]+", REFERENCE))
    assert named == {"http://www.w3.org/2000/svg"}
    assert not [tag for tag, held, _ in TAGS if {"src", "href"} & set(held)]


def test_every_part_of_the_reference_takes_its_elements_name_and_holds_what_shows_it() -> None:
    names: dict[tuple[str, ...], list[str]] = {}
    for _, held, holders in TAGS:
        if "data-part" not in held:
            continue
        assert re.fullmatch(r"el-\d{3}-" + held["data-part"], held["data-element"])
        scope = tuple(
            each.get("data-frame") or each["data-view"]
            for each in holders
            if {"data-frame", "data-view"} & set(each)
        )
        names.setdefault(scope, []).append(held["data-part"])
    assert len(names) == 4, "two frames, and the parts inside the van's view in each"
    assert all(len(set(found)) == len(found) for found in names.values())


def test_every_view_of_the_reference_stands_on_its_own_code() -> None:
    codes = [held["data-view"] for _, held, _ in TAGS if "data-view" in held]
    assert len(codes) > len(set(codes)), "a view is placed twice"
    for _, held, holders in TAGS:
        within = [each["data-view"] for each in (*holders, held) if "data-view" in each]
        if not within:
            continue
        assert "id" not in held
        assert not {"data-label", "data-annotation", "data-note", "data-frame"} & set(held)
        assert all(each.startswith(within[-1]) for each in held.get("class", "").split())
    for code, part in (
        (held["data-view"], holders[-1]) for _, held, holders in TAGS if "data-view" in held
    ):
        assert re.fullmatch(r"vw-\d{3}-el-\d{3}-[a-z]", code)
        assert part["data-element"].startswith(code[7:13])


def test_every_view_of_the_reference_is_placed_within_the_limits() -> None:
    allowed = limits()
    least, most = allowed["view-size"]["at-least"], allowed["view-size"]["at-most"]
    placed = [
        (holders[-1], "data-flat" in held)
        for _, held, holders in TAGS
        if "data-view" in held and not [each for each in holders if "data-view" in each]
    ]
    assert len(placed) == 8
    for part, flat in placed:
        small, large = factors(part["transform"])
        assert flat or math.isclose(small, large), part["data-part"]
        assert large <= most, part["data-part"]
        assert large >= least or "data-far" in part, part["data-part"]
    [drawing] = [held for _, held, _ in TAGS if "data-drawing" in held]
    assert drawing["viewbox"].split()[2] == str(allowed["drawing-width"])


# --- what a save put in, taken out again ----------------------------------------------------------


def test_a_saved_page_taken_apart_is_what_was_drawn_each_line_where_it_stood() -> None:
    page = pd.LIB["sketch_page"]
    drawn = REFERENCE
    saved = page.put_together(drawn, {"el-001": {"purpose": "Mends </script> bikes"}})
    apart = page.apart(saved)
    head = drawn.index("<head>") + len("<head>")
    assert apart == f"{drawn[:head]}\n{drawn[head:]}"
    assert saved.startswith(apart[: head + 1])


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("default-src 'none'", "default-src *"),
        ('<meta http-equiv="Content-Security-Policy"', "<p>First</p>\\g<0>"),
        ("</style>\n<script>\n", "\\g<0>fetch('https://example.org/');\n"),
        (" data-outline-words>", " data-words>"),
        ("</script>\n</body>", "</script>\n<script>more();</script>\n</body>"),
    ],
)
def test_what_no_save_put_in_does_not_pass_for_it(old: str, new: str) -> None:
    page = pd.LIB["sketch_page"]
    saved = page.put_together(REFERENCE, {})
    altered = re.sub(re.escape(old), new, saved, count=1)
    assert altered != saved
    with pytest.raises(page.Unfit):
        page.apart(altered)


def test_the_style_and_script_shipped_today_read_as_those_a_save_puts_in() -> None:
    page = pd.LIB["sketch_page"]
    assert page.digest(page.shipped()) in page.SHIPPED
