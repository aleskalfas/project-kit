"""product-development's making of a picture anew from its pixels alone (`_lib/redrawing.py` and the
program it starts, `pictures/redraw.py`, DEC-010 point 3): what of a file is left behind, what is
read of its fields first, which files are refused, and what a process that stops, hangs or lies
does. Each file a test hands over is made here, and holds a planted word wherever its kind may.

What the program makes of a file is read in the test's own process, by the function its process
runs; what the process is for is held on a real one."""

from __future__ import annotations

import importlib.util
import io
import os
import re
import struct
import subprocess
import time
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageCms
from PIL.PngImagePlugin import PngInfo

from tests.in_process import CAPABILITIES, REPO, load
from tests.product_development_site import imaging_library

__all__ = ["imaging_library"]

redrawing, picture_limits = load("product-development", "redrawing", "picture_limits")

PROGRAM = CAPABILITIES / "product-development" / "pictures" / "redraw.py"
LIMITS = picture_limits.read()

_spec = importlib.util.spec_from_file_location("product_development_redraw", PROGRAM)
assert _spec is not None and _spec.loader is not None
program_itself = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(program_itself)

#: The tests whose point is the process the program runs in.
in_its_process = pytest.mark.process("the library's own process, and what it is given, is held")

PLANTED = b"PLANTED-WORD"
SECOND = b"<script>PLANTED-WORD</script>"
KINDS = ("JPEG", "PNG", "WEBP", "GIF")

#: EXIF's fields for who made a picture, the notice of copyright, and how the camera was held.
ARTIST, COPYRIGHT, DESCRIPTION, ORIENTATION = 0x013B, 0x8298, 0x010E, 0x0112


def limits(**changed: Any) -> Any:
    return picture_limits.Limits(**{**vars(LIMITS), **changed})


@pytest.fixture(autouse=True)
def _the_librarys_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Put back, after each test, the limit the program sets in the library."""
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", Image.MAX_IMAGE_PIXELS)


def redraw(file: bytes, **changed: Any) -> Any:
    """What the program makes of `file`, in this process."""
    held = limits(**changed)
    said, image = program_itself.redrawn(file, held.pixels, held.longer_side, held.kept_bytes)
    return redrawing.Redrawn(image, **said)


def why(file: bytes, **changed: Any) -> str:
    """Why the program makes no picture of `file`."""
    with pytest.raises(program_itself.Refused) as stopped:
        redraw(file, **changed)
    assert str(stopped.value)
    return stopped.value.code


def redraw_apart(file: bytes, *, squared: bool = False, **changed: Any) -> Any:
    """What comes of `file` from the program in a process of its own."""
    by = time.monotonic() + 60
    with redrawing.Redrawing(limits(**changed), by, squared=squared) as redraws:
        return redraws.redraw(file)


def why_apart(file: bytes, **changed: Any) -> str:
    with pytest.raises(redrawing.NotRedrawn) as stopped:
        redraw_apart(file, **changed)
    assert str(stopped.value)
    return stopped.value.why


def saved(picture: Image.Image, kind: str, **more: Any) -> bytes:
    out = io.BytesIO()
    picture.save(out, kind, **more)
    return out.getvalue()


def opened(redrawn: Any) -> Image.Image:
    assert redrawn.image
    return Image.open(io.BytesIO(redrawn.image))


def lever(size: tuple[int, int] = (320, 200)) -> Image.Image:
    """A picture of a red ground with a dark lever down its left side."""
    picture = Image.new("RGB", size, (180, 60, 40))
    picture.paste((20, 20, 20), (0, 0, size[0] // 4, size[1]))
    return picture


XMP = (
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf='
    '"http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:cc="http://creativecommons.org/ns#" '
    'xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/" xmpRights:UsageTerms="By name">'
    "<dc:creator><rdf:Seq><rdf:li>A. Bakér</rdf:li></rdf:Seq></dc:creator>"
    "<dc:rights><rdf:Alt><rdf:li>All theirs</rdf:li></rdf:Alt></dc:rights>"
    '<cc:license rdf:resource="https://creativecommons.org/licenses/by/4.0/"/>'
    "<dc:description>PLANTED-WORD</dc:description>"
    "</rdf:Description></rdf:RDF></x:xmpmeta>"
).encode()


def planted(kind: str) -> bytes:
    """A picture's file of `kind`, with the planted word in each field that kind has."""
    exif = Image.Exif()
    exif[ARTIST] = "C. Smith"
    exif[COPYRIGHT] = "(c) C. Smith"
    exif[DESCRIPTION] = PLANTED.decode()
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes() + PLANTED
    if kind == "GIF":
        return saved(lever(), kind, comment=PLANTED)
    if kind == "PNG":
        words = PngInfo()
        words.add_text("Comment", PLANTED.decode())
        words.add_text("Author", "D. Jones")
        words.add_itxt("XML:com.adobe.xmp", XMP.decode())
        return saved(lever(), kind, pnginfo=words, exif=exif, icc_profile=profile)
    more = {"comment": PLANTED} if kind == "JPEG" else {}
    return saved(lever(), kind, exif=exif, icc_profile=profile, xmp=XMP, **more)


def parts(image: bytes) -> list[str]:
    """What stands in a kept file: the names of a PNG's chunks, or the marks of a JPEG's segments
    before its pixels."""
    if image.startswith(b"\x89PNG"):
        at, names = 8, []
        while at < len(image):
            [length] = struct.unpack(">I", image[at : at + 4])
            names.append(image[at + 4 : at + 8].decode())
            at += length + 12
        return names
    at, names = 2, []
    while image[at + 1] != 0xDA:
        names.append(f"{image[at + 1]:02x}")
        at += 2 + struct.unpack(">H", image[at + 2 : at + 4])[0]
    return names


# --- pixels alone -----------------------------------------------------------------------------


@in_its_process
@pytest.mark.usefixtures("imaging_library")
@pytest.mark.parametrize("kind", KINDS)
def test_nothing_of_a_file_but_its_pixels_is_kept(kind: str) -> None:
    file = planted(kind)
    assert file.count(PLANTED) >= 1
    redrawn = redraw_apart(file + SECOND)
    assert opened(redrawn).size == (320, 200)
    for word in (PLANTED, b"<script>", b"Smith", b"adobe"):
        assert word not in redrawn.image
    #: What a JPEG and a PNG cannot be read without, and a JPEG's own name and density.
    allowed = {"IHDR", "IDAT", "IEND"} if redrawn.kind == "png" else {"e0", "db", "c0", "c4"}
    assert set(parts(redrawn.image)) <= allowed
    assert not opened(redrawn).getexif()


@pytest.mark.parametrize("kind", KINDS)
def test_the_picture_is_the_same_to_look_at(kind: str) -> None:
    redrawn = redraw(planted(kind))
    picture = opened(redrawn).convert("RGB")
    assert (redrawn.width, redrawn.height) == picture.size == (320, 200)
    for place, colour in (((40, 100), (20, 20, 20)), ((200, 100), (180, 60, 40))):
        found = picture.getpixel(place)
        assert isinstance(found, tuple)
        assert all(abs(a - b) < 12 for a, b in zip(found, colour, strict=True))


def test_what_was_drawn_exactly_stays_exact_and_a_photograph_is_a_jpeg() -> None:
    assert [redraw(planted(kind)).kind for kind in KINDS] == ["jpeg", "png", "jpeg", "png"]


def test_a_picture_is_turned_as_its_camera_was_held() -> None:
    exif = Image.Exif()
    exif[ORIENTATION] = 6
    redrawn = redraw(saved(lever(), "JPEG", exif=exif))
    assert (redrawn.width, redrawn.height) == (200, 320)
    top, bottom = (
        opened(redrawn).convert("L").getpixel(place) for place in ((100, 20), (100, 300))
    )
    assert isinstance(top, int) and isinstance(bottom, int) and top < 40 < bottom


def test_what_lets_through_is_laid_on_white() -> None:
    drawing = Image.new("RGBA", (40, 40), (255, 0, 0, 0))
    drawing.paste((0, 0, 0, 255), (0, 0, 20, 40))
    picture = opened(redraw(saved(drawing, "PNG")))
    assert (picture.mode, picture.getpixel((30, 20)), picture.getpixel((5, 20))) == (
        *("RGB", (255, 255, 255), (0, 0, 0)),
    )


def test_a_drawing_of_sixteen_bits_keeps_its_greys() -> None:
    grey = opened(redraw(saved(Image.new("I;16", (20, 20), 0x8000), "PNG"))).getpixel((10, 10))
    assert grey == (128, 128, 128)


def test_of_a_moving_picture_the_first_frame_is_taken() -> None:
    frames = [Image.new("RGB", (30, 30), colour) for colour in ("blue", "red")]
    for kind in ("GIF", "WEBP", "PNG"):
        file = saved(frames[0], kind, save_all=True, append_images=frames[1:])
        red, _, blue = opened(redraw(file)).convert("RGB").getpixel((15, 15))  # pyright: ignore[reportGeneralTypeIssues] an RGB picture's pixel is three numbers
        assert blue > 200 > 50 > red


# --- in its square ----------------------------------------------------------------------------


@in_its_process
@pytest.mark.usefixtures("imaging_library")
@pytest.mark.parametrize(
    ("size", "margins", "corners"),
    [
        ((320, 200), [(160, 20), (160, 300)], [(2, 62), (317, 257)]),
        ((200, 320), [(20, 160), (300, 160)], [(62, 2), (257, 317)]),
    ],
    ids=["wide", "high"],
)
@pytest.mark.parametrize("kind", ["JPEG", "PNG"])
def test_a_copy_to_look_at_has_the_picture_in_the_middle_of_a_grey_square(
    kind: str,
    size: tuple[int, int],
    margins: list[tuple[int, int]],
    corners: list[tuple[int, int]],
) -> None:
    copy = redraw_apart(saved(Image.new("RGB", size, (180, 60, 40)), kind), squared=True)
    assert (copy.kind, copy.width, copy.height) == (kind.lower(), 320, 320)
    seen = opened(copy)
    assert seen.size == (320, 320)
    for places, colour in ((margins, (128, 128, 128)), (corners, (180, 60, 40))):
        for place in places:
            found = seen.getpixel(place)
            assert isinstance(found, tuple)
            assert all(abs(a - b) < 12 for a, b in zip(found, colour, strict=True)), place


# --- how large --------------------------------------------------------------------------------


def test_a_large_picture_is_made_smaller_and_a_small_one_never_larger() -> None:
    large = redraw(saved(lever((900, 450)), "JPEG"), longer_side=300)
    assert (large.width, large.height) == (300, 150)
    small = redraw(saved(lever((30, 20)), "JPEG"), longer_side=300)
    assert (small.width, small.height) == (30, 20)


@pytest.mark.parametrize("kind", ["JPEG", "PNG"])
def test_a_picture_too_heavy_to_keep_is_written_lighter(kind: str) -> None:
    noise = Image.frombytes("RGB", (300, 300), os.urandom(270_000))
    redrawn = redraw(saved(noise, kind), kept_bytes=20_000)
    assert (redrawn.kind, len(redrawn.image) <= 20_000) == ("jpeg", True)
    assert opened(redrawn).size == (redrawn.width, redrawn.height)


def png_of(width: int, height: int) -> bytes:
    """A file of a few bytes that says it is a picture `width` by `height`, and holds no pixel."""

    def chunk(name: bytes, held: bytes) -> bytes:
        return (
            struct.pack(">I", len(held)) + name + held + struct.pack(">I", zlib.crc32(name + held))
        )

    size = struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", size) + chunk(b"IDAT", b"") + chunk(b"IEND", b"")


def test_a_picture_that_unpacks_too_large_is_refused_by_its_size_alone() -> None:
    assert why(png_of(12_000, 12_000)) == "too-many-pixels"
    assert why(png_of(10_000, 5_001)) == "too-many-pixels"
    assert why(saved(Image.new("1", (60, 50)), "PNG"), pixels=2999) == "too-many-pixels"
    assert redraw(saved(Image.new("1", (60, 50)), "PNG"), pixels=3000).width == 60


# --- which files ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "file",
    [
        b"",
        b"<html><img src=a.jpg></html>",
        b'<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>',
        b"%PDF-1.7",
        saved(lever(), "TIFF"),
        saved(lever(), "BMP"),
    ],
    ids=["nothing", "a page", "SVG", "PDF", "TIFF", "BMP"],
)
def test_a_file_of_another_kind_is_refused(file: bytes) -> None:
    assert why(file) == "no-picture"


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("share", [0.1, 0.5, 0.9])
def test_a_file_cut_short_is_refused(kind: str, share: float) -> None:
    file = saved(Image.effect_noise((200, 200), 60).convert("RGB"), kind)
    assert why(file[: int(len(file) * share)]) == "broken"


# --- what its fields name ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "owner", "licence", "notice"),
    [
        ("JPEG", "C. Smith; A. Bakér", "By name", "(c) C. Smith; All theirs"),
        ("PNG", "C. Smith; A. Bakér; D. Jones", "By name", "(c) C. Smith; All theirs"),
        ("WEBP", "C. Smith; A. Bakér", "By name", "(c) C. Smith; All theirs"),
    ],
)
def test_the_owner_the_licence_and_the_notice_are_read_first(
    kind: str, owner: str, licence: str, notice: str
) -> None:
    redrawn = redraw(planted(kind))
    assert (redrawn.owner, redrawn.notice) == (owner, notice)
    assert redrawn.licence == f"{licence}; https://creativecommons.org/licenses/by/4.0/"


def test_fields_that_name_nobody_say_nothing() -> None:
    for file in (planted("GIF"), saved(lever(), "JPEG")):
        redrawn = redraw(file)
        assert (redrawn.owner, redrawn.licence, redrawn.notice) == (None, None, None)


@pytest.mark.parametrize(
    "xmp",
    [
        b"<x",
        b'<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>',
        b"<!DOCTYPE a>" + XMP,
        b"\xff\xfe<a/>",
    ],
    ids=["broken", "with entities", "with a document type", "no text"],
)
def test_a_field_that_cannot_be_read_names_nobody_and_the_picture_stands(xmp: bytes) -> None:
    redrawn = redraw(saved(lever(), "JPEG", xmp=xmp))
    assert (redrawn.owner, redrawn.width) == (None, 320)


def test_a_comment_or_quoted_text_in_the_fields_hides_no_name() -> None:
    noted = XMP.replace(b"<dc:creator>", b"<!-- made by a program --><dc:creator>")
    quoted = noted.replace("A. Bakér".encode(), "<![CDATA[A. Bakér]]>".encode())
    assert quoted.count(b"<!") == 2
    redrawn = redraw(saved(lever(), "JPEG", xmp=quoted))
    assert (redrawn.owner, redrawn.notice) == ("A. Bakér", "All theirs")


def test_a_field_is_kept_as_words_of_one_line_and_no_longer_than_that() -> None:
    exif = Image.Exif()
    exif[ARTIST] = "A.\x1b[2J\nBaker " + "x" * 5000
    owner = redraw(saved(lever(), "JPEG", exif=exif)).owner
    assert owner is not None
    assert owner.startswith("A. [2J Baker xxx") and owner.isprintable() and len(owner) <= 300


# --- a process of its own ---------------------------------------------------------------------


@in_its_process
def test_the_library_is_started_from_what_is_on_the_computer_and_pinned(
    imaging_library: Path,
) -> None:
    with redrawing.Redrawing(LIMITS, time.monotonic() + 60):
        assert imaging_library.exists()
        called = imaging_library.read_text().split()
    assert called[:4] == ["run", "--quiet", "--offline", "--script"]
    assert called[4] == str(PROGRAM)
    [pin] = re.findall(r'^#   "pillow==(.+)",$', PROGRAM.read_text(), re.MULTILINE)
    assert pin == Image.__version__
    assert f'"pillow=={pin}"' in (REPO / "pyproject.toml").read_text()


@pytest.fixture
def program(imaging_library: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Puts a program of the test's own, a body of Python, in the place of the shipped one, once
    ready."""

    def put(body: str, ready: str = "ready") -> None:
        script = tmp_path / "redraw.py"
        script.write_text(f"import os, sys, time\nprint({ready!r}, flush=True)\n{body}\n")
        monkeypatch.setattr(redrawing, "_START", (*redrawing._START[:-1], str(script)))

    return put


@in_its_process
@pytest.mark.parametrize(
    "body",
    [
        "os.kill(os.getpid(), 11)",
        "sys.exit(3)",
        "print('no answer')",
        "print('{}')",
        "print('[1]')",
        'print(\'{"kind": "png", "width": 1, "height": 1, "owner": null, \''
        '\'"licence": null, "notice": null}<script>\')',
        'print(\'{"kind": "svg", "width": 1, "height": 1, "owner": null, \''
        '\'"licence": null, "notice": null}\\n<svg/>\')',
    ],
    ids=["crash", "exit", "no JSON", "nothing said", "a list", "no picture", "another kind"],
)
def test_a_process_that_stops_or_lies_gives_no_picture(
    program: Callable[..., None], body: str
) -> None:
    program(body)
    assert why_apart(saved(lever(), "JPEG")) == redrawing.STOPPED


@in_its_process
def test_a_process_that_hangs_is_ended_with_all_it_started(
    program: Callable[..., None], tmp_path: Path
) -> None:
    started = tmp_path / "started"
    program(
        "import subprocess\nchild = subprocess.Popen(['sleep', '60'])\n"
        f"open({str(started)!r}, 'w').write(str(child.pid))\ntime.sleep(60)"
    )
    assert why_apart(saved(lever(), "JPEG"), unpacking=1.5) == redrawing.TOO_SLOW
    child = int(started.read_text())
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and _runs(child):
        time.sleep(0.05)
    assert not _runs(child)


@in_its_process
def test_a_deadline_that_passes_over_a_file_is_told_as_the_time_that_ran_out(
    program: Callable[..., None],
) -> None:
    program("time.sleep(60)")
    with (
        pytest.raises(redrawing.NotRedrawn) as stopped,
        redrawing.Redrawing(LIMITS, time.monotonic() + 1.5) as redraws,
    ):
        redraws.redraw(saved(lever(), "JPEG"))
    assert stopped.value.why == redrawing.OUT_OF_TIME


def _runs(process: int) -> bool:
    said = subprocess.run(["ps", "-o", "stat=", "-p", str(process)], capture_output=True, text=True)
    return bool(said.stdout.strip()) and not said.stdout.strip().startswith("Z")


@in_its_process
@pytest.mark.usefixtures("imaging_library")
def test_why_the_program_refuses_a_file_is_told() -> None:
    assert why_apart(b"%PDF-1.7") == "no-picture"
    assert why_apart(png_of(12_000, 12_000)) == "too-many-pixels"


@in_its_process
def test_each_file_meets_a_process_of_its_own(imaging_library: Path) -> None:
    file = saved(lever(), "JPEG")
    with redrawing.Redrawing(LIMITS, time.monotonic() + 60) as redraws:
        assert redraws.redraw(file).width == redraws.redraw(file).width == 320
    assert len(imaging_library.read_text().splitlines()) == 2


@in_its_process
def test_the_process_is_given_no_secret_of_the_command(
    program: Callable[..., None], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOME_TOKEN", "secret")
    given = tmp_path / "given"
    program(f"open({str(given)!r}, 'w').write(repr(dict(os.environ)))")
    why_apart(saved(lever(), "JPEG"))
    assert "PATH" in given.read_text()
    assert "SOME_TOKEN" not in given.read_text()


@in_its_process
def test_a_computer_without_the_library_is_told_before_any_file(
    program: Callable[..., None], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    program("sys.exit('no solution found for pillow')", ready="")
    with pytest.raises(redrawing.NoLibrary, match="no solution found for pillow"):
        redrawing.Redrawing(LIMITS, time.monotonic() + 60).__enter__()
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(redrawing.NoLibrary):
        redrawing.Redrawing(LIMITS, time.monotonic() + 60).__enter__()
