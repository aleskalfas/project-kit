"""Strokes drawn to join across lines, where they meet (visual-communication DEC-081): the
set of characters drawn to join and their clusters (`_lib/meets.py`), and the look's reads of
cover through either renderer, resvg's (`viewing_tool`) and a browser's (`viewing_browser`).

Each case DEC-081's Implications list is drawn in Source Code Pro, the face whose box drawing
DEC-081's Context measured, through each renderer: resvg in this process, and a browser where
one is found. A test that starts a browser skips where none is found, or where a sandbox stops
it. No test holds a pixel as a contract (DEC-015 point 6): each asks which lines the reads
name, and why.

The face's figures, in em above the baseline (DEC-081, Context): a vertical stroke, │, runs
from 1.0 to 0.4 below; a horizontal one, ─, lies from 0.261 to 0.339; the lower eighth block,
▁, from 0.225 to 0.4 below; the full block, █, as the vertical stroke; the dashes of ╎ from
0.15 below to 0.15 and from 0.45 to 0.75; and the foot of g 0.224 below.
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.test_visual_communication_html import DARK, DARK_HIGH, HIGH, LIGHT, NIGHT
from tests.test_visual_communication_look import CODE, drawn_page
from tests.test_visual_communication_svg import COLOURS, FONT, element, line, run, scene
from tests.test_visual_communication_viewing_browser import (
    MODES,
    SIGNALS,
    found_browser,
    real_browser,
    scene_pages,
)

viewing, viewing_tool, viewing_browser, meets, letters, html = load(
    "visual-communication",
    "viewing",
    "viewing_tool",
    "viewing_browser",
    "meets",
    "letters",
    "plugins.html",
)

#: The size the texts are set at, in px, and the scale they are drawn at, so the em is 40
#: image pixels: the threshold and the sliver are then 16 pixels of strong ink.
SIZE = 20.0
SCALE = 2.0

#: The line step at which a tree of Source Code Pro's box drawing is set in the deck, in em:
#: the next line's strokes overlap the foot of the line above by 0.127 em (DEC-081, Context).
TREE_STEP = 1.2727

#: A closer step, at which the next line's strokes overlap the foot of the line above by 0.3
#: em. A browser may draw a stroke's edges in the colour parts of its pixels, as Chrome does on
#: Linux, and the next line's stroke then leaves a trace of the one above showing in half the
#: columns where they meet: each meet still hides 12 pixels or more of a stroke's strong ink,
#: and two meets more than the sliver, however a browser draws the edges.
CLOSE_STEP = 1.1

#: A tree drawn in text: each of its lines meets the next only where their strokes meet.
TREE = (
    "root/",
    "├── a/",
    "│   ├── b/",
    "│   │   ├── c",
    "│   │   │   └── d",
    "│   │   └── e",
    "│   └── f",
    "└── g",
)

#: The lines of the tree with two strokes or more that run on into the next line's, more than
#: the threshold holds where the read finds no meet (`a_draw_moved`).
TWO_STROKES_ON = ("│   ├── b/", "│   │   ├── c", "│   │   │   └── d", "│   │   └── e")

#: Each line of the tree as runs, in different paints by turns. The first run of the fourth
#: and the fifth line holds two strokes that run on.
TREE_IN_RUNS = (
    ("ro", "ot/"),
    ("├── ", "a/"),
    ("│   ├── ", "b/"),
    ("│   │   ", "├── ", "c"),
    ("│   │   ", "│   ", "└── ", "d"),
    ("│   │   ", "└── ", "e"),
    ("│   └── ", "f"),
    ("└── ", "g"),
)

#: The paints a line's runs take by turns.
FILLS = ("ink", "accent")

#: Where the first line's baseline lies below its text's top, in em.
FIRST_BASELINE = 1.0


# --- the set and its clusters -------------------------------------------------------------------


def test_the_check_of_letters_across_lines_and_the_reads_take_one_set() -> None:
    """The reads take the set from the place the check takes it, so the two cannot part
    (DEC-081 point 2)."""
    assert letters.drawn_to_join is meets.drawn_to_join
    assert meets.JOINING == ((0x2500, 0x257F), (0x2580, 0x259F), (0x2320, 0x2321), (0x239B, 0x23B3))
    assert all(meets.joins(each) for each in "│├└─┬╎▁█⌠⎜")
    assert not any(meets.joins(each) for each in "g|/\U0001fb00")


def test_the_set_stands_on_the_standard_library_and_the_measure_of_islands_alone() -> None:
    """A browser's read takes it, and pays for nothing beyond the standard library."""
    tree = ast.parse(Path(str(meets.__file__)).read_text(encoding="utf-8"))
    names = {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)} | {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    outside = {name for name in names if name.split(".")[0] not in sys.stdlib_module_names}
    assert outside == {"_lib.islands"}


def test_a_stroke_that_carries_a_combining_mark_counts_as_a_letter() -> None:
    """A character drawn to join counts as one only where its cluster holds characters drawn to
    join alone (DEC-081 point 2)."""
    assert meets.clusters("│\u0301├─a") == ["│\u0301", "├", "─", "a"]
    assert not meets.drawn_to_join("│\u0301")
    assert meets.drawn_to_join("├")
    assert meets.clusters("a\u200d│b") == ["a\u200d│", "b"]
    assert meets.clusters("│\ufe0f") == ["│\ufe0f"]
    assert not meets.holds_one("│\u0301 g")
    assert meets.holds_one("│   ├── decisions/")


# --- a meet's three tests, and the draws held to the page's drawing -----------------------------


#: A column of four pixels of a span's foot, hidden on the page, where its stroke and the line
#: after's both draw, as dark as their letters.
FOOT = [(row, 0) for row in range(4)]
STROKES = dict.fromkeys(FOOT, 0)


def test_a_pixel_both_lines_strokes_draw_where_the_next_line_s_shows_is_a_meet() -> None:
    shows = dict.fromkeys(FOOT, 255)
    assert meets.met(FOOT, STROKES, STROKES, STROKES, STROKES, shows) == frozenset(FOOT)


def test_a_letter_s_foot_under_a_stroke_and_a_stroke_under_a_letter_are_no_meet() -> None:
    """Each side's strokes must draw the pixel as dark as its whole line's letters do (DEC-081
    point 2)."""
    shows = dict.fromkeys(FOOT, 255)
    no_strokes: dict[tuple[int, int], int] = {}
    assert meets.met(FOOT, no_strokes, STROKES, STROKES, STROKES, shows) == frozenset()
    assert meets.met(FOOT, STROKES, STROKES, no_strokes, STROKES, shows) == frozenset()
    faint = dict.fromkeys(FOOT, 150)
    assert meets.met(FOOT, faint, STROKES, STROKES, STROKES, shows) == frozenset()
    assert meets.met(FOOT, STROKES, STROKES, faint, STROKES, shows) == frozenset()


def test_a_meet_the_line_after_does_not_show_is_none() -> None:
    """Where a part hides both strokes, the drawing does not show (DEC-081 point 2)."""
    hidden = {**dict.fromkeys(FOOT, 255), (0, 0): 0}
    assert meets.met(FOOT, STROKES, STROKES, STROKES, STROKES, hidden) == frozenset(FOOT[1:])
    faded = dict.fromkeys(FOOT, 1)
    assert meets.met(FOOT, STROKES, STROKES, STROKES, STROKES, faded) == frozenset(FOOT)


def test_a_draw_that_lies_elsewhere_than_the_page_draws_finds_no_meet() -> None:
    """A draw of strokes that draws a pixel darker than its line's letters drawn alone moved or
    changed a character, so the span has no meet at all (DEC-081 point 2)."""
    shows = dict.fromkeys(FOOT, 255)
    moved = {**STROKES, (9, 9): 100}
    assert meets.held(STROKES, STROKES)
    assert not meets.held(moved, STROKES)
    assert not meets.held({(0, 0): 10}, {(0, 0): 20})
    assert meets.met(FOOT, moved, STROKES, STROKES, STROKES, shows) == frozenset()
    assert meets.met(FOOT, STROKES, STROKES, moved, STROKES, shows) == frozenset()


# --- through resvg ------------------------------------------------------------------------------


def runs_of(each: str | Sequence[str]) -> list[str]:
    """A line's runs: the line as one run, or each of a sequence."""
    return [each] if isinstance(each, str) else list(each)


def code_text(
    trace: str,
    lines: Sequence[str | Sequence[str]],
    *,
    step: float = TREE_STEP,
    x: float = 10.0,
    y: float = 10.0,
) -> dict[str, Any]:
    """A text of `lines` in Source Code Pro at `SIZE` px, each line a paragraph of its own and
    of one run, or of a run for each of a sequence, in paints by turns, set `step` em apart:
    each line holds its first's baseline, and the canvas sets it so many steps lower."""
    advance = 0.6 * SIZE
    paragraphs = [
        [
            run(
                words,
                fill=FILLS[at % len(FILLS)],
                **{"font-family": ["Source Code Pro"], "font-size": SIZE},
            )
            for at, words in enumerate(runs_of(each))
        ]
        for each in lines
    ]
    laid = [
        line(
            place,
            FIRST_BASELINE * SIZE,
            *((at, words, advance * len(words)) for at, words in enumerate(runs_of(each))),
        )
        for place, each in enumerate(lines)
    ]
    height = (FIRST_BASELINE + (len(lines) - 1) * step + 0.5) * SIZE
    return element(
        "text",
        trace,
        x=x,
        y=y,
        width=max(advance * len("".join(runs_of(each))) for each in lines),
        height=height,
        text="\n".join("".join(runs_of(each)) for each in lines),
        paragraphs=paragraphs,
        lines=laid,
        **{"line-height": step * SIZE, "measured-height": height},
    )


def through_resvg(
    tmp_path: Path, *children: dict[str, Any], width: float = 300, height: float = 260
) -> list[tuple[str, str, bool]]:
    """Each span resvg's reads name of `children`, drawn at `SCALE`: its characters, its cause
    and whether its cause took an island."""
    [page] = viewing.pages_of(scene(*children, width=width, height=height))
    drawn = drawn_page(*children, width=width, height=height)
    drawing = viewing_tool.draw(drawn, SCALE, tmp_path, viewing.line_widths(page))
    assert drawing.dropped == ()
    return [(each.text, each.why, each.island) for each in drawing.lost]


def box(trace: str, top: float, height: float, fill: str = "surface") -> dict[str, Any]:
    """A box drawn after the texts before it, across the page, from `top` down `height` px."""
    return element("box", trace, x=0, y=top, width=300, height=height, fill=fill)


#: Where the next line's strokes first overlap the foot of the first line of a text `code_text`
#: sets at `TREE_STEP`, and how far, in px down the page.
MEET_TOP = 10.0 + (FIRST_BASELINE + TREE_STEP - 1.0) * SIZE
MEET_HEIGHT = (0.4 - (TREE_STEP - 1.0)) * SIZE

COVERED = "covered"
CUT = "cut"


def test_resvg_a_tree_whose_strokes_meet_at_their_own_step_names_no_line(
    tmp_path: Path,
) -> None:
    assert through_resvg(tmp_path, code_text("figure/tree", TREE)) == []


def test_resvg_a_tree_of_lines_of_several_runs_in_different_paints_names_no_line(
    tmp_path: Path,
) -> None:
    assert through_resvg(tmp_path, code_text("figure/tree", TREE_IN_RUNS)) == []


#: A line of a stroke and the letters g, over a line of strokes: the next line's stroke under
#: each g, at a step of 1.1 em, hides more of the feet than the threshold holds.
FEET = ("│ g g g g g g", "│ │ │ │ │ │ │")


def test_resvg_a_letter_s_foot_under_the_next_line_s_stroke_is_named(tmp_path: Path) -> None:
    """At a step of 1.1 em the next line's strokes rise to 0.1 em below the line above's
    baseline, over the foot of each g. The stroke that meets the next line's is no loss, and
    the feet are (DEC-081 point 1)."""
    found = through_resvg(tmp_path, code_text("figure/said", FEET, step=1.1))
    assert found == [(FEET[0], COVERED, False)]


def test_resvg_a_stroke_under_the_next_line_s_letter_is_named(tmp_path: Path) -> None:
    """At a step of 0.95 em the top of each T lies over the foot of the stroke above it."""
    found = through_resvg(tmp_path, code_text("figure/said", ["│ │ │", "T T T"], step=0.95))
    assert found == [("│ │ │", COVERED, False)]


def test_resvg_a_box_laid_over_the_meet_of_two_strokes_is_named(tmp_path: Path) -> None:
    """The box hides both strokes where they meet, so the drawing does not show there (DEC-081
    point 2): the line above is covered, and the box covers the next line's top too."""
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    found = through_resvg(tmp_path, said, box("figure/over", MEET_TOP - 1, MEET_HEIGHT + 2))
    assert ("├ │ │", COVERED, False) in found


def test_resvg_a_translucent_part_laid_over_the_meet_of_two_strokes_is_not_named(
    tmp_path: Path,
) -> None:
    """Under a translucent part the stroke over the meet still shows, faded (DEC-081 point 2)."""
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    over = box("figure/over", MEET_TOP - 1, MEET_HEIGHT + 2, fill="shade")
    assert through_resvg(tmp_path, said, over) == []


def test_resvg_an_isolated_block_hidden_whole_at_meets_is_named_with_island(
    tmp_path: Path,
) -> None:
    """At a step of 1.2 em the next line's full block rises over all of the lower eighth block
    above it. The meets are no loss by their size, and the block, an island of its own, is
    taken (DEC-081 point 1): its share counts the ink that stays hidden, none."""
    said = code_text("figure/said", ["▁", "█"], step=1.2)
    [lost] = lost_through_resvg(tmp_path, said)
    assert (lost.text, lost.why, lost.island, lost.share) == ("▁", COVERED, True, 0.0)


def test_resvg_a_block_joined_to_its_neighbour_hidden_whole_at_meets_is_not_named(
    tmp_path: Path,
) -> None:
    """The known gap: the lower eighth block joins the full block beside it on its line, so it
    is no island of its own, and its meets count as shown for its size (DEC-081 point 1)."""
    assert through_resvg(tmp_path, code_text("figure/said", ["█▁", " █"], step=1.2)) == []


def test_resvg_a_vertical_stroke_through_the_next_line_s_horizontal_stroke_is_not_named(
    tmp_path: Path,
) -> None:
    """The known gap: at a step of 0.65 em the foot of each vertical stroke crosses the next
    line's horizontal stroke, which a meet does not tell apart (DEC-081 point 1)."""
    assert through_resvg(tmp_path, code_text("figure/said", ["│ │ │", "─────"], step=0.65)) == []


def test_resvg_a_dash_the_next_line_s_stroke_hides_whole_is_named_with_island(
    tmp_path: Path,
) -> None:
    """At a step of 0.8 em the next line's vertical stroke rises to 0.2 em above the baseline
    of the dashed stroke, over all of its lower dash, which stands apart from the upper one
    (DEC-081 point 1)."""
    found = through_resvg(tmp_path, code_text("figure/said", ["╎", "│"], step=0.8))
    assert found == [("╎", COVERED, True)]


def a_draw_moved(original: Any) -> Any:
    """`viewing_tool._strokes_alone`, its strokes moved a px along their line."""

    def moved(span: Any) -> None:
        original(span)
        span[0].set("dx", "1")

    return moved


def test_resvg_a_draw_of_the_strokes_that_lies_elsewhere_than_the_page_draws_finds_no_meet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A draw of the characters drawn to join that lies where the page draws them finds the
    meets, so the tree names no line. Moved, it draws ink darker than its letters drawn alone,
    so the read finds no meet, and names each line whose strokes meet the next's (DEC-081 point
    2)."""
    assert through_resvg(tmp_path, code_text("figure/tree", TREE)) == []
    monkeypatch.setattr(viewing_tool, "_strokes_alone", a_draw_moved(viewing_tool._strokes_alone))
    named = through_resvg(tmp_path, code_text("figure/tree", TREE))
    assert [text for text, *_ in named] == list(TWO_STROKES_ON)
    named = through_resvg(tmp_path, code_text("figure/tree", TREE_IN_RUNS))
    assert {text for text, *_ in named} >= {"│   │   ", "│   ├── "}


def test_resvg_strokes_of_two_texts_that_meet_are_named(tmp_path: Path) -> None:
    """The distance between two texts is the layout's (DEC-081 point 2)."""
    upper = code_text("figure/upper", ["├ │ │"])
    lower = code_text("figure/lower", ["│ │ │"], y=10 + TREE_STEP * SIZE)
    assert through_resvg(tmp_path, upper, lower) == [("├ │ │", COVERED, False)]


def test_resvg_a_stroke_past_the_page_s_edge_is_named_cut(tmp_path: Path) -> None:
    """No line lies past the edge for the stroke to meet (DEC-081 point 1)."""
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    height = 10 + (FIRST_BASELINE + TREE_STEP + 0.2) * SIZE
    assert through_resvg(tmp_path, said, height=height) == [("│ │ │", CUT, False)]


def lost_through_resvg(tmp_path: Path, *children: dict[str, Any]) -> list[Any]:
    """Each span resvg's reads name of `children`, as the tool reports it."""
    [page] = viewing.pages_of(scene(*children, width=300, height=260))
    drawn = drawn_page(*children, width=300, height=260)
    return list(viewing_tool.draw(drawn, SCALE, tmp_path, viewing.line_widths(page)).lost)


# --- through a browser --------------------------------------------------------------------------


#: The families of the texts, each with its committed file.
FILES = {"Source Sans Pro": FONT, "Source Code Pro": CODE}

#: The keys of a file that holds every combination of the foundations' modes, each with its
#: colours: the dark scheme's light ink on a dark ground.
KEYS = {
    "default": (LIGHT, COLOURS),
    "colour-scheme.dark": (DARK, NIGHT),
    "contrast.high": (HIGH, COLOURS),
    "colour-scheme.dark+contrast.high": (DARK_HIGH, NIGHT),
}


def page_file(
    tmp_path: Path,
    *children: dict[str, Any],
    every_key: bool = False,
    width: float = 300,
    height: float = 260,
) -> tuple[Path, list[Any]]:
    """The HTML renderer's file of `children`, in the default key, or in every key, and its
    pages as the browser's reads are handed them."""
    drawn = scene(*children, width=width, height=height)
    keys = KEYS if every_key else {"default": KEYS["default"]}
    file = tmp_path / "meets.html"
    file.write_bytes(
        html.render(
            scenes=dict.fromkeys(keys, drawn),
            form="html",
            keys={key: modes for key, (modes, _) in keys.items()},
            colours={key: colours for key, (_, colours) in keys.items()},
            font_file=FILES.__getitem__,
            pictures={key: {} for key in keys},
        ).document
    )
    return file, scene_pages(drawn)


def drawn_by_a_browser(
    file: Path, pages: Sequence[Any], tmp_path: Path, *, forced: bool = False, **modes: Any
) -> Any:
    """`file` drawn by the browser found, at `SCALE`, in each of `modes`, or in each forced
    palette where `forced`; the test skips where a sandbox stopped it. It draws through this
    module's `viewing_browser`, so a test that patches it reads what it patched."""
    browser = found_browser()
    assert browser is not None
    draw = viewing_browser.draw_forced if forced else viewing_browser.draw
    try:
        return draw(file, pages, SCALE, browser, tmp_path / "local", **modes)
    except viewing_browser.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise


def named(read: Any) -> list[tuple[str, str, bool]]:
    """Each span a browser's read names: its characters, its cause and whether its cause took
    an island."""
    return [(each.text, each.why, each.island) for each in read.dropped]


def through_a_browser(
    tmp_path: Path, *children: dict[str, Any], width: float = 300, height: float = 260
) -> list[tuple[str, str, bool]]:
    """Each span the browser found names of `children`, drawn at `SCALE` in the default key."""
    file, pages = page_file(tmp_path, *children, width=width, height=height)
    return named(drawn_by_a_browser(file, pages, tmp_path).shown[0].read)


def dropped_through_a_browser(tmp_path: Path, *children: dict[str, Any]) -> list[Any]:
    """Each entry of `dropped` the browser found gives of `children`."""
    file, pages = page_file(tmp_path, *children)
    return list(drawn_by_a_browser(file, pages, tmp_path).shown[0].read.dropped)


@real_browser
def test_a_browser_a_tree_whose_strokes_meet_at_their_own_step_names_no_line(
    tmp_path: Path,
) -> None:
    assert through_a_browser(tmp_path, code_text("figure/tree", TREE)) == []


@real_browser
def test_a_browser_a_tree_of_lines_of_several_runs_in_different_paints_names_no_line(
    tmp_path: Path,
) -> None:
    assert through_a_browser(tmp_path, code_text("figure/tree", TREE_IN_RUNS)) == []


@real_browser
def test_a_browser_a_letter_s_foot_under_the_next_line_s_stroke_is_named(
    tmp_path: Path,
) -> None:
    found = through_a_browser(tmp_path, code_text("figure/said", FEET, step=1.1))
    assert found == [(FEET[0], COVERED, False)]


@real_browser
def test_a_browser_a_stroke_under_the_next_line_s_letter_is_named(tmp_path: Path) -> None:
    found = through_a_browser(tmp_path, code_text("figure/said", ["│ │ │", "T T T"], step=0.95))
    assert found == [("│ │ │", COVERED, False)]


@real_browser
def test_a_browser_a_box_laid_over_the_meet_of_two_strokes_is_named(tmp_path: Path) -> None:
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    found = through_a_browser(tmp_path, said, box("figure/over", MEET_TOP - 1, MEET_HEIGHT + 2))
    assert ("├ │ │", COVERED, False) in found


@real_browser
def test_a_browser_a_translucent_part_laid_over_the_meet_of_two_strokes_is_not_named(
    tmp_path: Path,
) -> None:
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    over = box("figure/over", MEET_TOP - 1, MEET_HEIGHT + 2, fill="shade")
    assert through_a_browser(tmp_path, said, over) == []


@real_browser
def test_a_browser_an_isolated_block_hidden_whole_at_meets_is_named_with_island(
    tmp_path: Path,
) -> None:
    said = code_text("figure/said", ["▁", "█"], step=1.2)
    [entry] = dropped_through_a_browser(tmp_path, said)
    assert (entry.text, entry.why, entry.island, entry.by_size) == ("▁", COVERED, True, False)
    assert entry.share == 0.0


@real_browser
def test_a_browser_a_block_joined_to_its_neighbour_hidden_whole_at_meets_is_not_named(
    tmp_path: Path,
) -> None:
    assert through_a_browser(tmp_path, code_text("figure/said", ["█▁", " █"], step=1.2)) == []


@real_browser
def test_a_browser_a_vertical_stroke_through_the_next_line_s_horizontal_stroke_is_not_named(
    tmp_path: Path,
) -> None:
    said = code_text("figure/said", ["│ │ │", "─────"], step=0.65)
    assert through_a_browser(tmp_path, said) == []


@real_browser
def test_a_browser_a_dash_the_next_line_s_stroke_hides_whole_is_named_with_island(
    tmp_path: Path,
) -> None:
    found = through_a_browser(tmp_path, code_text("figure/said", ["╎", "│"], step=0.8))
    assert found == [("╎", COVERED, True)]


@real_browser
def test_a_browser_a_draw_of_the_strokes_that_lies_elsewhere_than_the_page_draws_finds_no_meet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each run of letters set apart a px wider moves the strokes after it along the line, so
    the draw of the strokes lies elsewhere than the page draws them, and the read finds no meet
    (DEC-081 point 2). The tree is set at `CLOSE_STEP`, so its lines lose more than the sliver
    where the read finds no meet, whichever way the browser draws a stroke's edges."""
    tree = code_text("figure/tree", TREE, step=CLOSE_STEP)
    assert through_a_browser(tmp_path, tree) == []
    moved = viewing_browser.STROKES.replace(
        "held.textContent = letters;", "held.textContent = letters; held.style.marginRight = '1px';"
    )
    assert moved != viewing_browser.STROKES
    monkeypatch.setattr(viewing_browser, "STROKES", moved)
    found = through_a_browser(tmp_path, tree)
    assert {text for text, *_ in found} >= set(TWO_STROKES_ON)


@real_browser
def test_a_browser_strokes_of_two_texts_that_meet_are_named(tmp_path: Path) -> None:
    """The texts are set `CLOSE_STEP` apart, so the line above loses more than the sliver
    whichever way the browser draws a stroke's edges."""
    upper = code_text("figure/upper", ["├ │ │"])
    lower = code_text("figure/lower", ["│ │ │"], y=10 + CLOSE_STEP * SIZE)
    assert through_a_browser(tmp_path, upper, lower) == [("├ │ │", COVERED, False)]


@real_browser
def test_a_browser_a_stroke_past_the_page_s_edge_is_named_cut(tmp_path: Path) -> None:
    said = code_text("figure/said", ["├ │ │", "│ │ │"])
    height = 10 + (FIRST_BASELINE + TREE_STEP + 0.2) * SIZE
    assert through_a_browser(tmp_path, said, height=height) == [("│ │ │", CUT, False)]


@real_browser
def test_a_browser_a_tree_whose_strokes_meet_names_no_line_in_each_key(tmp_path: Path) -> None:
    file, pages = page_file(tmp_path, code_text("figure/tree", TREE), every_key=True)
    drawing = drawn_by_a_browser(file, pages, tmp_path, signals=SIGNALS, modes=MODES)
    assert len(drawing.shown) == len(MODES)
    assert [named(shown.read) for shown in drawing.shown] == [[]] * len(MODES)


@real_browser
def test_a_browser_a_tree_whose_strokes_meet_names_no_line_in_each_forced_palette(
    tmp_path: Path,
) -> None:
    file, pages = page_file(tmp_path, code_text("figure/tree", TREE), every_key=True)
    drawing = drawn_by_a_browser(file, pages, tmp_path, forced=True, signals=SIGNALS)
    assert len(drawing.shown) == len(viewing_browser.PALETTES)
    assert [named(shown.read) for shown in drawing.shown] == [[]] * len(drawing.shown)
