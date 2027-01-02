"""`pkit software-engineering look`: a page file opened in a real browser at three sizes, each
button pressed, its plain faults reported and pictures saved
([software-engineering:DEC-022-page-looked-at-in-browser]).

The tests that start a real browser skip where none is found, or where a sandbox stops it, as
the visual-communication tests of a real browser do. The tests of how the browser is started
and of a browser that cannot run use a stand-in program, and need none.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import socket
import stat
import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "software-engineering" / "look"

look_command, browser, look_files, look_run = load(
    "software-engineering", "look.py", "browser", "look_files", "look_run"
)
(png,) = load("visual-communication", "png")

#: The options the browser must start with: its way out closed, driven over a pipe.
REQUIRED_OPTIONS = (
    "--proxy-server=http://127.0.0.1:0",
    "--proxy-bypass-list=<-loopback>",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--remote-debugging-pipe",
)

#: Options that weaken the browser's own sandbox, or let a page read past its file.
WEAKENING = (
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-gpu-sandbox",
    "--single-process",
    "--no-zygote",
    "--disable-web-security",
    "--allow-file-access-from-files",
    "--remote-debugging-port",
)

#: The colour the sound page draws a part in, only once that part is scrolled to.
DRAWN_WHEN_SEEN = (0, 160, 80)

#: The sizes a page is looked at in, as the report names each.
SIZES = ("phone, 360 by 740", "phone held sideways, 780 by 340", "computer, 1200 by 800")

#: The ways out the network page starts, each by a press.
WAYS = (
    "new window",
    "written window",
    "fetch",
    "web socket",
    "worker",
    "shared worker",
    "service worker",
    "beacon",
    "direct over udp",
    "direct over tcp",
)

#: The ways out that get past requests refused in the first tab alone.
HEARD_WITHOUT_HOLDS = ("new window", "web socket", "shared worker")
DIRECT = ("direct over udp", "direct over tcp")


def found_browser() -> Path | None:
    try:
        return browser.find_browser()
    except browser.BrowserStopped:
        return None


real_browser = pytest.mark.skipif(found_browser() is None, reason="no browser on this machine")


def look(page: Path, cwd: Path, *args: str) -> tuple[int, dict[str, Any]]:
    """Run the command on `page`, from `cwd`, and read its document."""
    printed = io.StringIO()
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(printed),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        patch.chdir(cwd)
        code = look_command.main([str(page), "--json", *args])
    document = json.loads(printed.getvalue())
    stopped = document["stopped"]
    if stopped is not None and (stopped["sandboxed"] or stopped["as_root"]):
        pytest.skip(f"a sandbox stopped the browser: {stopped['text']}")
    return code, document


def look_in_words(page: Path, cwd: Path) -> tuple[int, str]:
    """Run the command on `page`, from `cwd`, and read the report it prints for a person."""
    printed = io.StringIO()
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(printed),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        patch.chdir(cwd)
        code = look_command.main([str(page)])
    return code, printed.getvalue()


def copy_of(folder: str, into: Path) -> Path:
    target = into / folder
    shutil.copytree(
        FIXTURES / folder, target, symlinks=True, ignore=shutil.ignore_patterns("__pycache__")
    )
    return target


def kinds(document: Mapping[str, Any]) -> set[str]:
    return {fault["kind"] for fault in document["faults"]}


# A sound page passes, and what it shows is listed and pictured.


@pytest.fixture(scope="module")
def sound(tmp_path_factory: pytest.TempPathFactory) -> tuple[int, dict[str, Any], Path]:
    if found_browser() is None:
        pytest.skip("no browser on this machine")
    place = tmp_path_factory.mktemp("sound")
    page = copy_of("sound", place) / "index.html"
    code, document = look(page, place)
    return code, document, place / document["pictures_folder"]


def test_a_sound_page_passes_with_its_scripts_in_parts_and_the_files_it_reads(sound):
    """It names no icon, so the browser's own ask for one is no missing file."""
    code, document, _pictures = sound
    assert (code, document["outcome"], document["faults"]) == (0, "passed", [])
    shown = {press["name"] for press in document["presses"]}
    assert "Show the repairs" in shown, "the script in parts, reading its data, made the button"


def test_the_report_says_how_long_the_run_took(sound):
    _code, document, _pictures = sound
    assert document["seconds"] > 0


def test_the_whole_page_is_taken_in_overlapping_bands_as_it_is_scrolled(sound):
    _code, document, pictures = sound
    bands = sorted(name for name in document["pictures"] if name.startswith("360x740-page-"))
    assert len(bands) >= 2, "the page is taller than the phone's window"
    heights = [png.read((pictures / name).read_bytes()).height for name in bands]
    assert all(height <= 1568 for height in heights)
    assert any(_holds_colour(pictures / name, DRAWN_WHEN_SEEN) for name in bands), (
        "the part drawn only once scrolled to is in a band"
    )


def test_a_press_that_changed_nothing_or_only_scrolled_gets_a_line_and_no_picture(sound):
    """The quiet button lies below the window, so the scroll that brings it into view comes
    before the page it is compared with."""
    _code, document, _pictures = sound
    by_name: dict[str, set[tuple[str, Any]]] = {}
    for press in document["presses"]:
        by_name.setdefault(press["name"], set()).add((press["outcome"], press["picture"]))
    assert by_name.get("Nothing happens here") == {("nothing", None)}
    assert by_name.get("Back to the repairs") == {("scrolled", None)}
    assert all(picture is not None for _outcome, picture in by_name.get("Menu", set()))


def test_a_link_kept_outside_the_window_until_focused_is_listed_and_never_covered(sound):
    _code, document, _pictures = sound
    skip = [item for item in document["not_pressed"] if item["name"] == "Skip to the page"]
    assert [item["reason"] for item in skip] == ["outside-window"] * 3
    assert all(fault["kind"] != "covered" for fault in document["faults"])


def test_a_link_clipped_to_a_pixel_until_focused_is_listed_and_never_covered(sound):
    _code, document, _pictures = sound
    skip = [item for item in document["not_pressed"] if item["name"] == "Skip to the list"]
    assert [item["reason"] for item in skip] == ["clipped"] * 3


def test_a_button_only_another_press_shows_and_a_further_link_are_listed(sound):
    _code, document, _pictures = sound
    reasons = {(item["name"], item["reason"]) for item in document["not_pressed"]}
    assert ("Call the shop", "hidden") in reasons
    assert ("Up to the repairs", "same-address") in reasons


def _holds_colour(picture: Path, colour: tuple[int, int, int]) -> bool:
    image = png.read(picture.read_bytes())
    samples = png.samples(image)
    step = image.channels
    wanted = bytes(colour)
    return any(samples[at : at + 3] == wanted for at in range(0, len(samples), step))


# Each planted fault fails the page.


@real_browser
@pytest.mark.parametrize(
    ("page", "kind"),
    [
        ("no-viewport.html", "shrunk-to-fit"),
        ("throws.html", "script-error"),
        ("throws-on-press.html", "script-error"),
        ("covered.html", "covered"),
        ("missing.html", "missing-file"),
        ("missing-icon.html", "missing-file"),
    ],
)
def test_a_page_with_a_planted_fault_fails_on_it(tmp_path: Path, page: str, kind: str):
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert (code, document["outcome"], kinds(document)) == (1, "failed", {kind})


@real_browser
def test_a_file_the_page_reaches_through_a_link_out_of_its_folder_is_refused(tmp_path: Path):
    outside = tmp_path / "outside.txt"
    outside.write_text("what the page must not read", encoding="utf-8")
    folder = copy_of("planted", tmp_path / "project")
    (folder / "outside.txt").symlink_to(outside)
    code, document = look(folder / "reads-outside.html", tmp_path)
    assert (code, kinds(document)) == (1, {"missing-file"})
    assert "leads out of the folder" in document["faults"][0]["text"]


@real_browser
def test_a_folder_whose_index_page_links_out_of_the_folder_is_refused(tmp_path: Path):
    """The folder lies inside, but the page it hands out by its name does not."""
    outside = tmp_path / "outside.txt"
    outside.write_text("what the page must not read", encoding="utf-8")
    folder = copy_of("planted", tmp_path / "project")
    (folder / "sub").mkdir()
    (folder / "sub" / "index.html").symlink_to(outside)
    code, document = look(folder / "reads-folder.html", tmp_path)
    assert (code, kinds(document)) == (1, {"missing-file"})
    assert "leads out of the folder" in document["faults"][0]["text"]


def test_the_folder_refuses_an_index_page_that_links_out_of_it(tmp_path: Path):
    outside = tmp_path / "outside.txt"
    outside.write_text("what the page must not read", encoding="utf-8")
    root = tmp_path / "site"
    (root / "sub").mkdir(parents=True)
    (root / "sub" / "index.html").symlink_to(outside)
    folder = look_files.Folder(root)
    served = folder.answer(browser.Request(f"{look_files.ORIGIN}/sub/", "GET", "Fetch"))
    assert served is not None and (served.status, served.body) == (404, b"")
    assert [missed.why for missed in folder.missing] == [
        "leads out of the folder the page is handed from"
    ]


@real_browser
def test_an_error_on_loading_is_heard_on_loading_alone_under_each_plain_size(tmp_path: Path):
    """The page has two sound buttons, and each press opens the page again."""
    code, document = look(copy_of("planted", tmp_path) / "throws.html", tmp_path)
    assert code == 1
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(fault["text"].startswith("on loading, ") for fault in document["faults"])


@real_browser
def test_an_error_a_press_throws_is_heard_after_that_press_under_each_plain_size(tmp_path: Path):
    code, document = look(copy_of("planted", tmp_path) / "throws-on-press.html", tmp_path)
    assert code == 1
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(
        fault["text"].startswith("after pressing 'Remove the absent', ")
        for fault in document["faults"]
    )


@real_browser
def test_a_button_inside_a_web_component_is_pressed_and_a_frame_is_counted_untried(
    tmp_path: Path,
):
    code, document = look(copy_of("planted", tmp_path) / "shadow.html", tmp_path)
    assert (code, kinds(document)) == (1, {"script-error"})
    assert [press["name"] for press in document["presses"]] == ["Order the part"] * 3
    assert all("after pressing 'Order the part'" in f["text"] for f in document["faults"])
    assert [item["frames"] for item in document["untried"]] == [1, 1, 1]


@real_browser
def test_text_placed_wholly_off_the_right_side_fails_where_the_page_scrolls_to_it(
    tmp_path: Path,
):
    """A closed side menu, which no scroll reaches, passes: the page of presses holds one."""
    code, document = look(copy_of("planted", tmp_path) / "off-right.html", tmp_path)
    assert code == 1
    assert kinds(document) <= {"text-off-side", "shrunk-to-fit"}
    assert any(
        fault["size"] == SIZES[2] and "Total 340" in fault["text"]
        for fault in document["faults"]
        if fault["kind"] == "text-off-side"
    )


@real_browser
def test_text_drawn_once_its_place_is_scrolled_to_is_checked_for_running_off(tmp_path: Path):
    code, document = look(copy_of("planted", tmp_path) / "late-wide.html", tmp_path)
    assert code == 1
    assert kinds(document) <= {"text-off-side", "shrunk-to-fit"}
    assert any(
        "A line drawn once scrolled to" in fault["text"]
        for fault in document["faults"]
        if fault["kind"] == "text-off-side"
    )


@real_browser
def test_text_a_press_reveals_is_checked_for_running_off(tmp_path: Path):
    code, document = look(copy_of("planted", tmp_path) / "wide-on-press.html", tmp_path)
    assert (code, kinds(document)) == (1, {"text-off-side"})
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(
        fault["text"].startswith("after pressing 'Show the details', text runs ")
        for fault in document["faults"]
    )


@real_browser
def test_a_page_that_breaks_what_the_look_asks_is_not_looked_at_in_a_browser_that_ran(
    tmp_path: Path,
):
    page = copy_of("planted", tmp_path) / "breaks-the-look.html"
    code, document = look(page, tmp_path)
    assert (code, document["outcome"]) == (3, "not-looked-at")
    assert document["stopped"]["text"].startswith("the browser ran, but the look could not")
    _code, words = look_in_words(page, tmp_path)
    assert "no browser could run" not in words


# Each press is its own: on a fresh page, of the candidate named, and seen for what it changed.


@real_browser
def test_a_button_left_out_is_never_pressed_though_another_is_added_above_it(tmp_path: Path):
    """The button named "Lazy" is added only once its place is scrolled to, so on a freshly
    opened page the button left out, which throws, stands where "Lazy" stood when the buttons
    were found, and scrolling to it does not reach the place of "Lazy". An icon button written
    over several lines, named only by its title, is left out by that name too, and throws."""
    page = copy_of("presses", tmp_path) / "left-out.html"
    code, document = look(page, tmp_path, "--leave-out", "Delete all", "it erases")
    assert (code, document["faults"]) == (0, [])
    assert [press["name"] for press in document["presses"]].count("Lazy") == 3
    assert [(item["name"], item["reason"]) for item in document["not_pressed"]] == [
        ("Delete all", "left-out")
    ] * 6


@real_browser
def test_what_one_press_stores_reaches_no_later_press_nor_another_size(tmp_path: Path):
    """Pressing "Dismiss" stores that the banner was dismissed, and the page then leaves the
    banner out."""
    code, document = look(copy_of("presses", tmp_path) / "stored.html", tmp_path)
    assert (code, document["not_pressed"]) == (0, [])
    assert sorted(press["name"] for press in document["presses"]) == sorted(
        ["Dismiss", "Other"] * 3
    )


@real_browser
def test_a_press_that_changes_only_what_the_window_shows_is_pictured(tmp_path: Path):
    """A native popover, a part shown by the `#` and a drawing on a canvas."""
    code, document = look(copy_of("presses", tmp_path) / "seen.html", tmp_path)
    assert (code, document["faults"]) == (0, [])
    outcomes = {
        (press["name"], press["outcome"], press["picture"] is not None)
        for press in document["presses"]
    }
    pressed = ("Open the menu", "Show one", "Show two", "Draw the chart")
    assert outcomes == {(name, "changed", True) for name in pressed}


@real_browser
def test_a_link_inside_a_drawing_is_pressed_and_the_page_passes(tmp_path: Path):
    code, document = look(copy_of("presses", tmp_path) / "svg-link.html", tmp_path)
    assert (code, document["outcome"]) == (0, "passed")
    assert {press["name"] for press in document["presses"]} == {"Up to the notes"}


@real_browser
def test_a_page_that_scrolls_in_its_main_part_is_taken_to_its_end(tmp_path: Path):
    """The box that scrolls inside the main part is named in a note at each size."""
    code, document = look(copy_of("presses", tmp_path) / "inner-scroll.html", tmp_path)
    assert code == 0
    pictures = tmp_path / document["pictures_folder"]
    bands = sorted(name for name in document["pictures"] if name.startswith("360x740-page-"))
    assert len(bands) >= 2
    assert _holds_colour(pictures / bands[-1], DRAWN_WHEN_SEEN)
    assert len([note for note in document["notes"] if "#log" in note]) == 3


@real_browser
@pytest.mark.parametrize(
    "page",
    [
        "late-inner-scroll.html",
        "redrawn-inner-scroll.html",
        "late-inner-beside-list.html",
        "late-beside-short-list.html",
        "hidden-placeholder.html",
    ],
)
def test_a_main_part_filled_or_drawn_again_after_loading_is_taken_to_its_end(
    tmp_path: Path, page: str
):
    """None of these main parts is what scrolls the page as it stands when the page has
    loaded: it has nothing to scroll yet, is replaced by one drawn afresh, lies beside or
    under a list that scrolls, or shows once a placeholder list that scrolls is hidden. A
    list that scrolls beside it may get a note, as only what it showed was taken."""
    code, document = look(copy_of("presses", tmp_path) / page, tmp_path)
    notes = [note for note in document["notes"] if "<nav#list>" not in note]
    assert (code, notes) == (0, [])
    pictures = tmp_path / document["pictures_folder"]
    for size in ("360x740", "780x340", "1200x800"):
        bands = sorted(name for name in document["pictures"] if name.startswith(f"{size}-page-"))
        assert len(bands) >= 2, size
        assert _holds_colour(pictures / bands[-1], DRAWN_WHEN_SEEN), size


@real_browser
def test_a_button_drawn_by_or_inside_a_web_component_is_pressed_and_never_covered(
    tmp_path: Path,
):
    """An icon drawn in its own shadow root inside a button, a custom element that is itself
    the button, and a button whose text a slot shows. Each press changes the page."""
    code, document = look(copy_of("presses", tmp_path) / "components.html", tmp_path)
    assert (code, document["faults"], document["not_pressed"]) == (0, [], [])
    assert len(document["presses"]) == 9
    pressed = [press["name"] for press in document["presses"]]
    assert (pressed.count("Save"), pressed.count("Send")) == (3, 3)
    assert {press["outcome"] for press in document["presses"]} == {"changed"}


@real_browser
def test_a_button_that_does_not_show_is_listed_as_hidden_and_never_covered(tmp_path: Path):
    """A closed menu that is transparent and takes no press, and a closed panel that clips its
    content away, each hold a button. A fixed button shows only once the page is scrolled,
    so it is pressed after a scroll down to it."""
    code, document = look(copy_of("presses", tmp_path) / "unshown.html", tmp_path)
    assert (code, document["faults"]) == (0, [])
    reasons = sorted((item["name"], item["reason"]) for item in document["not_pressed"])
    assert reasons == sorted([("Log out", "hidden"), ("Call the shop", "clipped")] * 3)
    pressed = [press["name"] for press in document["presses"]]
    assert pressed.count("Back to top") == 3


@real_browser
def test_a_button_that_shows_on_opening_and_hides_once_scrolled_is_pressed(tmp_path: Path):
    """Each button hides once the page is scrolled past its top, one faded and taking no press,
    the other unseen, and each throws when pressed."""
    code, document = look(copy_of("planted", tmp_path) / "hides-on-scroll.html", tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"script-error"}, [])
    thrown = [fault["text"].split(", a script")[0] for fault in document["faults"]]
    assert sorted(thrown) == sorted(["after pressing 'Read on'", "after pressing 'Start here'"] * 3)


@real_browser
def test_a_button_out_of_sight_with_nothing_painted_over_it_is_listed_and_never_covered(
    tmp_path: Path,
):
    """A link a wrapper clips to a pixel, a link a wrapper clips away as Bootstrap does, a
    transparent menu behind a bar, a menu a clip-path cuts away, and a button under a pane
    that paints nothing."""
    code, document = look(copy_of("presses", tmp_path) / "out-of-sight.html", tmp_path)
    assert (code, document["faults"], document["presses"]) == (0, [], [])
    reasons = sorted((item["name"], item["reason"]) for item in document["not_pressed"])
    assert reasons == sorted(
        [
            ("Skip to the page", "clipped"),
            ("Skip to the list", "clipped"),
            ("Sign in", "hidden"),
            ("Order", "hidden"),
            ("Pay", "unsure"),
        ]
        * 3
    )
    unsure = [item["text"] for item in document["not_pressed"] if item["reason"] == "unsure"]
    assert all("could not tell whether it shows" in text for text in unsure)


@real_browser
def test_a_button_under_a_cover_that_paints_fails_as_covered(tmp_path: Path):
    """Panes of solid black, red and orange, whose blue part is none; a white banner hit only
    through an inner part that paints nothing; and white veils drawn by `::before`, one by the
    button's own card, one by a pane over it."""
    code, document = look(copy_of("planted", tmp_path) / "covered-solid.html", tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"covered"}, [])
    covered = sorted(fault["text"].split("'")[1] for fault in document["faults"])
    names = (
        "Under black",
        "Under red",
        "Under orange",
        "Under a banner",
        "Under the veil of its card",
        "Under a veil",
    )
    assert covered == sorted(list(names) * 3)


@real_browser
@pytest.mark.parametrize("page", ["covered-by-body.html", "covered-by-root.html"])
def test_a_button_under_a_veil_the_body_or_the_root_draws_fails_as_covered(
    tmp_path: Path, page: str
):
    """A loading veil drawn by `body::before`, and a dimming layer drawn by `html::after`, each
    fixed over the whole window and never removed."""
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"covered"}, [])
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(fault["text"].startswith("'Save' is covered by ") for fault in document["faults"])


@real_browser
@pytest.mark.parametrize(
    ("page", "name"),
    [
        ("unfolds-on-scroll.html", "Back to top"),
        ("unfolds-late.html", "Retry the order"),
        ("slides-in-on-scroll.html", "Back to top"),
        ("slides-in-late.html", "Accept"),
        ("fades-up-on-scroll.html", "Order"),
        ("slides-up-far.html", "Order"),
    ],
)
def test_a_button_folded_away_until_a_scroll_or_late_data_is_pressed(
    tmp_path: Path, page: str, name: str
):
    """A fixed bar that opens once the page is scrolled, and a panel that opens once its data
    is read: each button is clipped to nothing on a freshly opened page, and throws. Two fixed
    bars moved off the window, one until the page is scrolled and one until its data is read:
    each button lies wholly outside the window on a freshly opened page, then slides in, one
    across the window's whole width, and throws. A card that fades up once scrolled to: its
    button moves while it fades, and throws. A press aimed while a button still moves would
    miss it, and the page would pass. A card that slides up by its own height, further than
    half of each window, once scrolled to: its button comes to rest outside the window unless
    it is scrolled to again, and throws."""
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"script-error"}, [])
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(
        fault["text"].startswith(f"after pressing {name!r}, ") for fault in document["faults"]
    )


@real_browser
def test_a_button_the_mouse_moves_once_is_found_again_and_pressed(tmp_path: Path):
    """On a computer, the mouse resting on it moves it aside, so the point first found misses
    it: it is found again where it rests, and the press lands there."""
    code, document = look(copy_of("planted", tmp_path) / "shifts-on-hover.html", tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"script-error"}, [])
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(fault["text"].startswith("after pressing 'Pay', ") for fault in document["faults"])


@real_browser
@pytest.mark.parametrize(
    ("page", "name"),
    [("tip-on-hover.html", "Export"), ("words-on-hover.html", "Following")],
)
def test_a_button_whose_words_change_under_the_mouse_is_pressed(
    tmp_path: Path, page: str, name: str
):
    """On a computer, the mouse resting on it changes the words it shows, by a tip inside it
    or by new words, so it no longer answers to the name it was found by. It is the same
    button, so it is pressed, and throws."""
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"script-error"}, [])
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(
        fault["text"].startswith(f"after pressing {name!r}, ") for fault in document["faults"]
    )


@real_browser
def test_a_button_that_keeps_moving_from_the_press_is_listed_and_never_pressed(tmp_path: Path):
    """On a computer, each time the mouse rests on it, it moves aside, so no press can be
    aimed at it. A finger moves it nowhere, so the phones press it."""
    code, document = look(copy_of("planted", tmp_path) / "runs-from-the-mouse.html", tmp_path)
    assert (code, kinds(document)) == (1, {"script-error"})
    assert [fault["size"] for fault in document["faults"]] == list(SIZES[:2])
    unpressed = [(item["size"], item["name"], item["reason"]) for item in document["not_pressed"]]
    assert unpressed == [(SIZES[2], "Pay", "moving")]
    assert [press["size"] for press in document["presses"]] == list(SIZES[:2])


@real_browser
def test_a_button_drawn_just_after_loading_is_pressed_on_each_fresh_page(tmp_path: Path):
    code, document = look(copy_of("planted", tmp_path) / "late-throws-on-press.html", tmp_path)
    assert (code, kinds(document), document["not_pressed"]) == (1, {"script-error"}, [])
    assert [fault["size"] for fault in document["faults"]] == list(SIZES)
    assert all(fault["text"].startswith("after pressing 'Show', ") for fault in document["faults"])


@real_browser
def test_a_press_that_changes_only_what_a_web_component_holds_changed_the_page(
    tmp_path: Path,
):
    """The row it adds lies below the window, so neither the window nor the scroll shows it."""
    code, document = look(copy_of("presses", tmp_path) / "shadow-change.html", tmp_path)
    assert (code, document["faults"]) == (0, [])
    outcomes = [(press["name"], press["outcome"]) for press in document["presses"]]
    assert outcomes == [("Add", "changed")] * 3
    assert all(press["picture"] is not None for press in document["presses"])


@real_browser
@pytest.mark.parametrize("page", ["wide.html", "wide-unshrunk.html"])
def test_a_page_wider_than_the_phone_fails_for_its_width_and_its_presses_land(
    tmp_path: Path, page: str
):
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert code == 1
    assert "text-off-side" in kinds(document)
    assert kinds(document) <= {"text-off-side", "shrunk-to-fit"}
    assert {press["outcome"] for press in document["presses"]} == {"changed"}
    assert len(document["presses"]) == 3


# The browser reaches no network.


@dataclass
class Listener:
    """A port for each way out, on every address of the machine, and what each heard."""

    ports: dict[str, int] = field(default_factory=lambda: {})
    heard: dict[str, set[str]] = field(default_factory=lambda: {})
    _sockets: list[socket.socket] = field(default_factory=lambda: [])

    def start(self) -> None:
        for way in WAYS:
            kind = socket.SOCK_DGRAM if way == "direct over udp" else socket.SOCK_STREAM
            listening = socket.socket(socket.AF_INET, kind)
            listening.bind(("0.0.0.0", 0))
            if kind == socket.SOCK_STREAM:
                listening.listen(64)
            self._sockets.append(listening)
            self.ports[way] = listening.getsockname()[1]
            threading.Thread(target=self._hear, args=(way, listening), daemon=True).start()

    def stop(self) -> None:
        for listening in self._sockets:
            listening.close()

    def _hear(self, way: str, listening: socket.socket) -> None:
        while True:
            try:
                if listening.type == socket.SOCK_DGRAM:
                    _data, (address, _port) = listening.recvfrom(4096)
                else:
                    connection, (address, _port) = listening.accept()
                    connection.close()
            except OSError:
                return
            self.heard.setdefault(way, set()).add(address)


def own_address() -> str | None:
    """The machine's own address on its network, where it has one; no packet is sent."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        address = probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()
    return None if address.startswith("127.") else address


@pytest.fixture
def listener() -> Iterator[Listener]:
    heard = Listener()
    heard.start()
    yield heard
    heard.stop()


def network_page(tmp_path: Path, listener: Listener) -> tuple[Path, list[str]]:
    folder = copy_of("network", tmp_path)
    addresses = ["127.0.0.1", *filter(None, [own_address()])]
    plan = {"addresses": addresses, "ports": listener.ports}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return folder / "index.html", addresses


@real_browser
def test_every_way_out_a_press_starts_is_held_and_the_listener_hears_nothing(
    tmp_path: Path, listener: Listener
):
    page, addresses = network_page(tmp_path, listener)
    _code, document = look(page, tmp_path)
    pressed = {press["name"] for press in document["presses"]}
    assert pressed == {f"{way} to {at}" for way in WAYS for at in addresses}
    assert listener.heard == {}


@real_browser
def test_without_the_holds_the_same_page_gets_out(tmp_path: Path, listener: Listener):
    """So the silence of the test before proves the holds, not a page that never leaks."""
    page, _addresses = network_page(tmp_path, listener)
    pictures = tmp_path / "pictures"
    pictures.mkdir()
    folder = look_files.Folder(page.parent)
    program = found_browser()
    assert program is not None
    report = look_run.look_at(
        page, folder, program, pictures, tmp_path / "work", {}, lambda _line: None, holds=False
    )
    if report.stop is not None and (report.stop.sandboxed or report.stop.as_root):
        pytest.skip(f"a sandbox stopped the browser: {report.stop.text}")
    assert set(HEARD_WITHOUT_HOLDS) <= set(listener.heard)
    assert set(DIRECT) & set(listener.heard)


# How the browser is started, and where it cannot run: a stand-in program, no browser.


def stand_in(folder: Path, said: str) -> Path:
    """A program that writes down the options it was started with, says `said` and stops."""
    program = folder / "stand-in-browser"
    record = folder / "options.json"
    program.write_text(
        f'#!/bin/sh\nprintf "%s\\n" "$@" > "{record}"\necho {json.dumps(said)} >&2\nexit 1\n',
        encoding="utf-8",
    )
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    return program


def test_the_browser_starts_with_its_way_out_closed_and_its_sandbox_on(tmp_path: Path):
    program = stand_in(tmp_path, "it stopped")
    page = copy_of("sound", tmp_path) / "index.html"
    look(page, tmp_path, "--browser", str(program))
    record = tmp_path / "options.json"
    assert record.exists(), "the look started the browser named"
    options = record.read_text(encoding="utf-8").split()
    assert set(REQUIRED_OPTIONS) <= set(options)
    assert not [o for o in options if any(o.startswith(w) for w in WEAKENING)]


def test_where_no_browser_can_run_the_page_is_not_looked_at_and_the_builder_is_told(
    tmp_path: Path,
):
    program = stand_in(tmp_path, "it stopped before it began")
    page = copy_of("sound", tmp_path) / "index.html"
    code, document = look(page, tmp_path, "--browser", str(program))
    assert (code, document["outcome"]) == (3, "not-looked-at")
    assert "it stopped before it began" in document["stopped"]["text"]
