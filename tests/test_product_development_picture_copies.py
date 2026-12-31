"""product-development's smaller copies of kept pictures (`picture_copies.py` and the program it
starts, `pictures/redraw.py`, DEC-010 point 10): how large a copy is, that one process makes them
all, and what a computer without the library, a broken picture and a process that stops, hangs or
lies come to."""

from __future__ import annotations

import io
import shlex
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from tests.product_development_library import load_named
from tests.product_development_site import imaging_library

__all__ = ["imaging_library"]

pytestmark = pytest.mark.process("the copies are made by the library's one process, held whole")

picture_copies, redrawing, picture_limits = load_named(
    "picture_copies", "redrawing", "picture_limits"
)

LIMITS = picture_limits.read()
SIZES = picture_limits.read_copies()

#: How many pictures the page of a product was seen to hold, and how long their copies may take.
MANY, A_MINUTE = 230, 60


def picture(size: tuple[int, int] = (710, 500), kind: str = "JPEG", **more: Any) -> bytes:
    """The file of a picture with a dark lever down the left side of a red ground."""
    drawn = Image.new("RGB", size, (180, 60, 40))
    drawn.paste((20, 20, 20), (0, 0, size[0] // 4, size[1]))
    out = io.BytesIO()
    drawn.save(out, kind, **more)
    return out.getvalue()


def copying(**changed: Any) -> Any:
    return picture_copies.PictureCopies(
        picture_limits.Limits(**{**vars(LIMITS), "unpacking": 60.0, **changed})
    )


def opened(copy: Any) -> Image.Image:
    return Image.open(io.BytesIO(copy.image))


@pytest.fixture
def program(imaging_library: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Puts a program of the test's own, a body of Python, in the place of the shipped one, which
    first says that it is ready unless told not to. Gives the file that tells how each was
    started."""

    def put(body: str, ready: bool = True) -> Path:
        script = tmp_path / "redraw.py"
        says = "print('ready', flush=True)\n" if ready else ""
        script.write_text(f"import json, os, sys, time\n{says}{body}\n")
        monkeypatch.setattr(redrawing, "_START", (*redrawing._START[:-1], str(script)))
        return imaging_library

    return put


# --- a copy -----------------------------------------------------------------------------------


@pytest.mark.usefixtures("imaging_library")
@pytest.mark.parametrize("name", ["overview", "photograph", "drawing"])
@pytest.mark.parametrize("across", [True, False], ids=["wide", "tall"])
def test_a_copy_never_exceeds_its_longest_side(name: str, across: bool) -> None:
    size = getattr(SIZES, name)
    with copying() as copies:
        copy = copies.copy(picture((2000, 999) if across else (999, 2000), "PNG"), size)
    assert opened(copy).format == "WEBP"
    assert opened(copy).size == (copy.width, copy.height)
    longer, shorter = (copy.width, copy.height) if across else (copy.height, copy.width)
    assert longer == size.longer_side
    assert abs(shorter - size.longer_side * 999 / 2000) <= 1


@pytest.mark.usefixtures("imaging_library")
def test_a_copy_is_never_larger_than_its_picture() -> None:
    with copying() as copies:
        for side in ((100, 60), (240, 30), (1, 1)):
            copy = copies.copy(picture(side, "PNG"), SIZES.overview)
            assert opened(copy).size == (copy.width, copy.height) == side


@pytest.mark.usefixtures("imaging_library")
def test_a_copy_looks_like_its_picture_and_holds_its_pixels_alone() -> None:
    exif = Image.Exif()
    exif[0x013B] = "PLANTED-WORD"
    with copying() as copies:
        copy = copies.copy(picture(exif=exif), SIZES.photograph)
    assert b"PLANTED-WORD" not in copy.image
    seen = opened(copy).convert("RGB")
    for place, colour in (((80, 250), (20, 20, 20)), ((500, 250), (180, 60, 40))):
        found = seen.getpixel(place)
        assert isinstance(found, tuple)
        assert all(abs(a - b) < 12 for a, b in zip(found, colour, strict=True))


def test_one_process_copies_a_pages_pictures_in_under_a_minute(imaging_library: Path) -> None:
    file, begun = picture(), time.monotonic()
    with copying() as copies:
        made = [copies.copy(file, SIZES.photograph) for _ in range(MANY)]
    assert time.monotonic() - begun < A_MINUTE
    assert {(each.width, each.height) for each in made} == {(710, 500)}
    assert len(imaging_library.read_text().splitlines()) == 1


# --- what goes wrong --------------------------------------------------------------------------


def test_a_computer_without_the_library_is_told_what_installs_it(
    program: Callable[..., Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    program("sys.exit('no solution found for pillow')", ready=False)
    with pytest.raises(redrawing.NoLibrary) as stopped:
        copying().__enter__()
    assert "no solution found for pillow" in str(stopped.value)
    assert f"`{shlex.join(redrawing.INSTALL)}` installs it" in str(stopped.value)
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(redrawing.NoLibrary, match="`uv`"):
        copying().__enter__()


def test_a_library_that_is_not_ready_in_time_is_told(program: Callable[..., Path]) -> None:
    program("time.sleep(60)", ready=False)
    with pytest.raises(redrawing.NoLibrary, match="did not start in 1 seconds"):
        copying(unpacking=1.0).__enter__()


def test_a_picture_that_is_refused_leaves_the_process_to_the_next(imaging_library: Path) -> None:
    with copying(pixels=400_000) as copies:
        for refused in (b"", b"%PDF-1.7", picture()[:900], picture((900, 500))):
            with pytest.raises(picture_copies.NotCopied) as stopped:
                copies.copy(refused, SIZES.overview)
            assert str(stopped.value)
        assert copies.copy(picture(), SIZES.overview).width == 240
    assert len(imaging_library.read_text().splitlines()) == 1


_WEBP = b"RIFF\x04\x00\x00\x00WEBP"


def says(weight: int, width: int, height: int, image: bytes = _WEBP) -> str:
    """The body of a program that says this of a copy, and gives `image` in its place."""
    said = {"bytes": weight, "width": width, "height": height}
    return f"sys.stdout.buffer.write(json.dumps({said}).encode() + b'\\n' + {image!r})"


@pytest.mark.parametrize(
    "body",
    [
        "sys.stdin.buffer.readline()\nos.kill(os.getpid(), 11)",
        "sys.exit(3)",
        "print('no answer')",
        "print('[1]')",
        says(12, 241, 10),
        says(12, 0, 0),
        says(900, 10, 10),
        says(12, 10, 10, b"<svg></svg>!"),
    ],
    ids=["crash", "exit", "no JSON", "a list", "too large", "no size", "cut short", "no picture"],
)
def test_a_process_that_stops_or_lies_gives_no_copy_and_the_next_gets_a_new_one(
    program: Callable[..., Path], body: str
) -> None:
    started = program(body)
    with copying() as copies:
        for _ in range(2):
            with pytest.raises(picture_copies.NotCopied):
                copies.copy(picture(), SIZES.overview)
    assert len(started.read_text().splitlines()) == 2


@pytest.mark.parametrize(
    "body",
    ["time.sleep(60)", "sys.stdin.buffer.read(9)\nprint('{', end='', flush=True)\ntime.sleep(60)"],
    ids=["reads nothing", "half an answer"],
)
def test_a_process_that_hangs_is_ended(program: Callable[..., Path], body: str) -> None:
    program(body)
    begun = time.monotonic()
    with copying(unpacking=1.5) as copies, pytest.raises(picture_copies.NotCopied):
        copies.copy(picture() + bytes(1_000_000), SIZES.overview)
    assert time.monotonic() - begun < 30
