"""product-development's taking of a picture from the page that shows it (`_lib/picture_taking.py`,
DEC-010 point 3), from the page's address and a caption or an address to the picture's pixels: which
size is taken, what several or none that fit come to, and that one picture's end stops no other. The
sites are the test's own (`product_development_site`), and the imaging library runs in its own
process, as it does for a command."""

from __future__ import annotations

import io
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from tests.product_development_library import load_named
from tests.product_development_site import (
    PUBLIC,
    Web,
    certificate,
    imaging_library,
    no_proxy,
    web,
)

__all__ = ["certificate", "imaging_library", "web"]

pytestmark = pytest.mark.process("a picture is taken by the library's own process, whole path held")

taking, fetching, redrawing, picture_limits = load_named(
    "picture_taking", "fetching", "redrawing", "picture_limits"
)

PAGE = "https://cafe.example/machines/old.html"
FILES = "https://files.example/"
CAPTION = "The brewing lever of a 1956 machine"
STORY = f"""<title>Old machines</title><p>How a coffee was made then.</p>
<figure><a href="{FILES}lever-full.png"><img src="{FILES}lever-300.png"
srcset="{FILES}lever-300.png 300w, {FILES}lever-900.png 900w" alt="A long lever"></a>
<figcaption>{CAPTION}</figcaption></figure>
<figure><img src="{FILES}gauge.png"><figcaption>The gauge above the lever</figcaption></figure>"""


@pytest.fixture(autouse=True)
def direct(monkeypatch: pytest.MonkeyPatch, imaging_library: Path) -> None:
    no_proxy(monkeypatch, fetching)


def png(width: int, height: int = 20) -> bytes:
    out = io.BytesIO()
    exif = Image.Exif()
    exif[0x013B], exif[0x8298] = "A. Baker", "(c) A. Baker"
    Image.new("RGB", (width, height), (180, 60, 40)).save(out, "PNG", exif=exif)
    return out.getvalue()


@pytest.fixture
def story(web: Web) -> Web:
    """The page of old machines, with each size of its two pictures."""
    web.give(PAGE, STORY)
    for name, width in (("lever-full", 200), ("lever-900", 90), ("lever-300", 30), ("gauge", 40)):
        web.give(f"{FILES}{name}.png", png(width), "image/png")
    return web


def take(*asked: Any, seconds: float = 60, **changed: Any) -> list[Any]:
    limits = picture_limits.Limits(**{**vars(picture_limits.read()), **changed})
    return taking.take(asked, time.monotonic() + seconds, limits)


def took(*asked: Any, **changed: Any) -> Any:
    """The one picture asked for, taken."""
    [ended] = take(*asked, **changed)
    assert isinstance(ended, taking.Taken), ended
    return ended


def lever(**which: str) -> Any:
    return taking.Asked(PAGE, **(which or {"caption": CAPTION}))


def sizes(web: Web) -> list[str]:
    """The files asked for, by their names."""
    return [each.removeprefix(FILES) for each in web.asked if each.startswith(FILES)]


# --- the picture asked for --------------------------------------------------------------------


@pytest.mark.parametrize(
    "which",
    [{"caption": CAPTION}, {"address": f"{FILES}lever-300.png"}],
    ids=["caption", "address"],
)
def test_a_picture_is_taken_in_the_largest_size_its_page_gives(
    story: Web, which: dict[str, str]
) -> None:
    taken = took(lever(**which))
    assert (taken.page, taken.page_title) == (PAGE, "Old machines")
    assert (taken.address, taken.redrawn.width) == (f"{FILES}lever-full.png", 200)
    assert (taken.shown.caption, taken.shown.alternative) == (CAPTION, "A long lever")
    assert (taken.redrawn.owner, taken.redrawn.notice) == ("A. Baker", "(c) A. Baker")
    kept = Image.open(io.BytesIO(taken.redrawn.image))
    assert (kept.size, dict(kept.getexif())) == ((200, 20), {})
    assert sizes(story) == ["lever-full.png"]


def test_a_page_that_was_moved_is_read_where_it_is_now(web: Web) -> None:
    web.send_on(PAGE, f"{FILES}moved/old.html")
    web.give(f"{FILES}moved/old.html", f'<img src="lever.png" alt="{CAPTION}">')
    web.give(f"{FILES}moved/lever.png", png(30), "image/png")
    taken = took(lever())
    assert (taken.page, taken.address) == (f"{FILES}moved/old.html", f"{FILES}moved/lever.png")


def test_where_several_fit_they_are_listed_and_none_is_taken(story: Web) -> None:
    [ended] = take(lever(caption="lever"))
    assert ended.why == taking.SEVERAL_FIT
    assert [each.words for each in ended.pictures] == [CAPTION, "The gauge above the lever"]
    assert sizes(story) == []


def test_where_none_fits_it_says_so_and_lists_what_the_page_shows(story: Web) -> None:
    for which in ({"caption": "The steam tap"}, {"address": f"{FILES}tap.png"}):
        [ended] = take(lever(**which))
        assert (ended.why, len(ended.pictures)) == (taking.NONE_FITS, 2)
    assert sizes(story) == []


def test_a_pages_pictures_are_listed_without_the_library_or_any_of_their_files(
    story: Web, imaging_library: Path
) -> None:
    page = taking.shown(PAGE, time.monotonic() + 60)
    assert [each.words for each in page.pictures] == [CAPTION, "The gauge above the lever"]
    assert (sizes(story), imaging_library.exists()) == ([], False)


def test_a_picture_is_asked_for_in_one_way() -> None:
    for which in ({}, {"caption": CAPTION, "address": "a.jpg"}):
        with pytest.raises(ValueError, match="by its caption or by its address"):
            taking.Asked(PAGE, **which)


# --- a smaller size ---------------------------------------------------------------------------


def test_a_smaller_size_is_taken_where_the_larger_is_refused(story: Web) -> None:
    story.give(f"{FILES}lever-full.png", b"x" * 5000, "image/png")
    taken = took(lever(), picture_bytes=4000)
    assert (taken.address, taken.redrawn.width) == (f"{FILES}lever-900.png", 90)
    story.give(f"{FILES}lever-full.png", "<title>The file's own page</title>")
    story.give(f"{FILES}lever-900.png", status=404)
    taken = took(lever())
    assert (taken.address, taken.redrawn.width) == (f"{FILES}lever-300.png", 30)
    taken = took(lever(), pixels=700)
    assert taken.address == f"{FILES}lever-300.png"


def test_no_more_sizes_are_tried_than_the_limit(story: Web) -> None:
    for name in ("lever-full", "lever-900"):
        story.give(f"{FILES}{name}.png", b"no picture")
    [ended] = take(lever(), sizes_tried=2)
    assert (ended.why, sizes(story)) == ("no-picture", ["lever-full.png", "lever-900.png"])


def test_a_site_that_refuses_a_file_is_not_asked_for_another_size(story: Web) -> None:
    story.give(f"{FILES}lever-full.png", status=403)
    [ended] = take(lever())
    assert (ended.why, sizes(story)) == (fetching.REFUSED, ["lever-full.png"])


# --- each on its own --------------------------------------------------------------------------


def test_one_that_cannot_be_taken_stops_no_other_and_a_page_is_asked_once(story: Web) -> None:
    story.lead("old.example", ["10.0.0.8"])
    broken, inward, gauge = take(
        lever(caption="The steam tap"),
        taking.Asked("https://old.example/", caption=CAPTION),
        lever(caption="The gauge"),
    )
    assert (broken.why, inward.why) == (taking.NONE_FITS, fetching.NOT_PUBLIC)
    assert gauge.redrawn.width == 40
    assert story.asked.count(PAGE) == 1
    assert {address for address, _ in story.connected} == {PUBLIC}


def test_a_picture_that_leads_inward_is_refused_though_its_page_is_public(web: Web) -> None:
    web.lead("files.example", ["169.254.169.254"])
    web.give(PAGE, f'<img src="{FILES}lever.png" alt="{CAPTION}">')
    [ended] = take(lever())
    assert (ended.why, sizes(web)) == (fetching.NOT_PUBLIC, [])


def test_a_page_that_is_none_is_told(web: Web) -> None:
    web.give(PAGE, b"%PDF-1.7", "application/pdf")
    [ended] = take(lever())
    assert ended.why == taking.NO_PAGE


def test_a_page_that_takes_too_long_to_read_is_given_up(
    story: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    released = threading.Event()
    monkeypatch.setattr(taking.page_pictures, "read", lambda *_: released.wait(30))
    try:
        [slow] = take(lever(), reading=0.2)
        [late] = take(lever(), seconds=3, reading=60)
    finally:
        released.set()
    assert (slow.why, late.why) == (taking.NO_PAGE, fetching.OUT_OF_TIME)


def test_a_library_not_ready_by_the_deadline_is_no_missing_one(
    story: Web, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    slow = tmp_path / "slow"
    slow.mkdir()
    (slow / "uv").write_text("#!/bin/sh\nexec sleep 30\n")
    (slow / "uv").chmod(0o755)
    monkeypatch.setenv("PATH", str(slow), prepend=":")
    ended = take(lever(), lever(caption="The gauge"), seconds=1)
    assert [each.why for each in ended] == [fetching.OUT_OF_TIME, fetching.OUT_OF_TIME]
    assert story.asked == []


def test_what_the_deadline_leaves_out_is_named(story: Web) -> None:
    released = threading.Event()
    story.give("https://old.example/", written=lambda _: released.wait(30) and None)
    slow = taking.Asked("https://old.example/", caption=CAPTION)
    try:
        ended = take(slow, lever(), seconds=4)
    finally:
        released.set()
    assert [each.why for each in ended] == [fetching.OUT_OF_TIME, fetching.OUT_OF_TIME]
    assert PAGE not in story.asked


def test_offline_every_picture_says_so_and_nothing_is_asked(
    story: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PKIT_OFFLINE", "1")
    assert [each.why for each in take(lever(), lever(caption="The gauge"))] == [
        *(fetching.OFFLINE, fetching.OFFLINE)
    ]
    assert story.looked_up == []


def test_without_the_imaging_library_nothing_is_fetched(
    story: Web, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(redrawing.NoLibrary):
        take(lever())
    assert (story.looked_up, story.asked) == ([], [])


def test_the_limits_are_those_the_record_names() -> None:
    limits = picture_limits.read()
    assert (limits.picture_bytes, limits.pixels) == (20_000_000, 50_000_000)
    assert (limits.longer_side, limits.kept_bytes, limits.redirects) == (2000, 1_000_000, 3)
    assert limits.call < 120
