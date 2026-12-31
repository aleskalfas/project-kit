"""The pictures of the drawings a piece shows (visual-communication DEC-097 points 1, 2, 4, 5, 6
and 8), through the commands a person runs: `render`, `produce`, `check`, `export` and `upgrade`,
over the project `visual_communication_games` makes.

The tests of what a browser draws start the real one, and skip where none is found or a sandbox
stops it. The others put a stand-in where the browser lies, beyond the project's own code, which
paints each picture whole in the colour of the drawing's `sea`: what the command reads, sizes,
names, keeps and judges is the capability's own."""

from __future__ import annotations

import base64
import json
import re
import subprocess
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests import visual_communication_producer as producer
from tests.in_process import load, run_main
from tests.test_visual_communication_export import read_pdf
from tests.test_visual_communication_pdf import draw as pdf_draw
from tests.test_visual_communication_pdf import image_of, page_of, scene, seam
from tests.test_visual_communication_viewing_browser import found_browser, real_browser
from tests.visual_communication_games import (
    CARD,
    COVER,
    FOLDER,
    GLOW,
    HARBOUR_GLOW,
    HARBOUR_GLOW_DARK,
    LANTERN,
    LOCK,
    PIECE,
    SCENE,
    SEA,
    SHELF,
    colour,
    component,
    components,
    drawing_file,
    games_project,
    give,
    image,
    list_games,
    top,
)
from tests.visual_communication_project import (
    bound,
    importable,
    version_folder,
    write,
    yaml_text,
)

(
    render,
    produce,
    check,
    export,
    upgrade,
    release,
    svg,
    html,
    pdf,
    drawing,
    chromium,
    shown_drawings,
    checks,
    png,
    pictures,
    switching,
    viewing_tool,
) = load(
    "visual-communication",
    "render.py",
    "produce.py",
    "check.py",
    "export.py",
    "upgrade.py",
    "release.py",
    "plugins.svg",
    "plugins.html",
    "plugins.pdf",
    "plugins.drawing",
    "chromium",
    "shown_drawings",
    "checks",
    "png",
    "pictures",
    "switching",
    "viewing_tool",
)

DARK = "colour-scheme.dark"
LOCAL = ".pkit/capabilities/visual-communication/project/local"
EXPORTS = f"{LOCAL}/exports/{PIECE}"

#: The test brand's accent, in light and in dark mode, which `harbour` gives the drawing's sea.
ACCENT = "#0969da"
ACCENT_DARK = "#4493f8"

#: A drawing no program is handed, since it holds a script; one that cannot be read at all; and
#: one the stand-in for the browser fails on.
SCRIPTED = LANTERN.replace("</svg>", "<script>1</script></svg>")
UNREADABLE = LANTERN.replace(' viewBox="0 0 120 60"', "")
UNDRAWN = LANTERN.replace("A lantern", "Undrawn")


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> None:
    importable(monkeypatch, svg, html, pdf, drawing)


def run(script: Any, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """A command, run in `root`; a test skips where a sandbox stops the browser it starts."""
    shown = run_main(script, *args, cwd=root)
    if "a sandbox stopped the browser" in shown.stderr:
        pytest.skip(shown.stderr)
    return shown


def done(script: Any, root: Path, *args: str) -> str:
    shown = run(script, root, *args)
    assert shown.returncode == 0, shown.stdout + shown.stderr
    return shown.stdout


@pytest.fixture
def stand_in(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, int]]:
    """A stand-in for the browser, which keeps the size of each picture it is asked for."""
    asked: list[tuple[int, int]] = []

    @contextmanager
    def drawing_in(program: Path, folder: Path) -> Iterator[tuple[None, str]]:
        yield None, "Chrome/1.2.3"

    def draw(started: None, data: bytes, width: int, height: int) -> tuple[bool, bytes]:
        if b"Undrawn" in data:
            raise chromium.Stopped("the browser did not answer in time", program="b")
        asked.append((width, height))
        sea = re.findall(rb"--sea:(#[0-9a-f]{6})", data)[-1].decode()
        return False, producer.png(width, height, (*rgb(sea), 200))

    monkeypatch.setattr(drawing, "drawing_in", drawing_in)
    monkeypatch.setattr(drawing, "draw", draw)
    monkeypatch.setattr(chromium, "find", lambda path=None: Path("/a/browser"))
    return asked


def rgb(text: str) -> tuple[int, int, int]:
    red, green, blue = (int(text[at : at + 2], 16) for at in (1, 3, 5))
    return red, green, blue


def labels(root: Path, *kinds: str) -> list[tuple[str, str]]:
    """Each finding the check prints whose label opens with one of `kinds`, those on a produced
    picture where none is given: its label and its severity."""
    findings = json.loads(done(check, root, "--json"))["findings"]
    return [
        (each["label"], each["severity"])
        for each in findings
        if each["label"].startswith(kinds or ("produced-",))
    ]


def record_of(root: Path, output: str = COVER) -> dict[str, Any]:
    text = (root / FOLDER / "produced" / output / "record.yaml").read_text(encoding="utf-8")
    return YAML(typ="safe").load(text)


def ready(root: Path) -> Path:
    """The piece rendered, its pictures made, and rendered again."""
    for script in (render, produce, render):
        done(script, root, PIECE)
    return root


# --- one drawing in two brands ------------------------------------------------------------------


def pixel(data: bytes, across: float, down: float) -> tuple[int, ...]:
    """The pixel of a PNG at a share of its width and its height, as RGBA."""
    decoded = png.read(data)
    samples, channels = png.samples(decoded), decoded.channels
    at = int(down * decoded.height) * decoded.row + int(across * decoded.width) * channels
    return tuple(samples[at : at + channels])


#: Where the lantern shows its sea, its glow and nothing, as shares of its picture.
SEA_AT, GLOW_AT, CLEAR_AT = (15 / 120, 10 / 60), (0.5, 0.5), (0.01, 0.01)


def held_in(text: str) -> list[bytes]:
    """The PNGs an SVG or an HTML file holds, in order."""
    return [base64.b64decode(each) for each in re.findall(r'"data:image/png;base64,([^"]+)"', text)]


def of_pdf(path: Path) -> tuple[Any, int]:
    """An exported PDF of one picture, read, and that picture's object."""
    file = read_pdf(path.read_bytes())
    [page] = file.pages()
    [found] = file.images(page).values()
    return file, found


@real_browser
@pytest.mark.parametrize(
    ("brand", "modes"),
    [
        (
            "harbour",
            {"default": (ACCENT, HARBOUR_GLOW), DARK: (ACCENT_DARK, HARBOUR_GLOW_DARK)},
        ),
        ("test-brand", {"default": (SEA, GLOW), DARK: (SEA, GLOW)}),
    ],
    ids=["a-palette-for-light-and-dark", "none"],
)
def test_one_drawing_shows_in_a_brands_colours_or_its_own_in_svg_html_and_pdf(
    tmp_path: Path, brand: str, modes: dict[str, tuple[str, str]]
) -> None:
    """One brand gives the drawing a palette for light and dark, one colour an alias of its
    accent, and the other gives it nothing. The drawing's file is the same in both."""
    root = games_project(tmp_path, brand=brand, exports=["svg", "html", "pdf"])
    ready(root)
    done(export, root, PIECE)

    assert drawing_file(root).read_text(encoding="utf-8") == LANTERN
    page = (root / EXPORTS / f"{PIECE}.v1.en.default.html").read_text(encoding="utf-8")
    in_html = held_in(page)
    assert len(in_html) == len({sea for sea, _ in modes.values()})
    for key, (sea, glow) in modes.items():
        [in_svg] = held_in((root / EXPORTS / f"{PIECE}.v1.en.{key}.svg").read_text("utf-8"))
        assert pixel(in_svg, *SEA_AT) == (*rgb(sea), 255)
        assert pixel(in_svg, *GLOW_AT) == (*rgb(glow), 255)
        assert pixel(in_svg, *CLEAR_AT)[3] == 0
        assert in_svg in in_html
        file, found = of_pdf(root / EXPORTS / f"{PIECE}.v1.en.{key}.pdf")
        decoded = png.read(in_svg)
        colours, alpha = png.alpha_apart(decoded, png.samples(decoded))
        assert file.decoded(found) == colours
        assert file.decoded(file.ref(found, "SMask")) == alpha


@real_browser
def test_a_solid_drawing_is_kept_as_a_jpeg_and_a_clear_one_as_a_png(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    ready(root)
    folder = root / FOLDER / "produced" / COVER
    assert sorted(each.name for each in folder.glob("*.*g")) == [f"{DARK}.png", "default.png"]

    write(drawing_file(root), SCENE)
    said = done(produce, root, PIECE)

    assert sorted(each.name for each in folder.glob("*.*g")) == [f"{DARK}.jpg", "default.jpg"]
    assert "removed default.png" in said
    read = pictures.read((folder / "default.jpg").read_bytes(), "default.jpg")
    assert (read.kind, read.width, read.height) == (pictures.JPEG, 1024, 512)
    assert record_of(root)["recorded"]["programs"]["chrome"]


def test_a_mode_gets_its_own_picture_only_where_a_colour_the_drawing_uses_changes(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """`harbour` names the sea by its accent, which changes in dark mode; a colour the file names
    and no paint uses changes nothing."""
    root = games_project(tmp_path)
    brand = version_folder(root, "harbour", "1.0.0", kind="brand")
    write(drawing_file(root), LANTERN.replace("--sea:", "--fog:#c8c8d0;--sea:"))
    give(brand, "base", {"sea": colour("#204060"), "glow": colour(GLOW)})
    dark = brand / "tokens" / "dark.tokens.json"
    dark.write_text(dark.read_text("utf-8").replace('"glow"', '"fog"'), encoding="utf-8")

    ready(root)

    assert record_of(root)["combinations"] == {"default": "default", DARK: "default"}
    assert len(stand_in) == 1


# --- making the pictures ------------------------------------------------------------------------


def test_produce_makes_every_picture_missing_or_stale_and_no_other(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = shelf(tmp_path)
    assert f"pictures to make: `{CARD}`, `{SHELF}`" in done(render, root, PIECE)

    said = done(produce, root, PIECE)
    assert [line for line in said.splitlines() if line.startswith("produced")] == [
        f"produced `{output}` of `{PIECE}` with drawing 1.0.0: 1 variant for 2 combinations"
        for output in (CARD, SHELF)
    ]
    assert done(produce, root, PIECE).startswith("nothing to make")

    brand = version_folder(root, "harbour", "1.0.0", kind="brand")
    give(brand, "base", {"sea": colour("#204060")}, "card")
    said = done(produce, root, PIECE)
    assert CARD in said and SHELF not in said
    assert labels(root) == []


def test_one_output_named_is_made_whether_or_not_it_is_stale(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(games_project(tmp_path))
    assert f"produced `{COVER}`" in done(produce, root, PIECE, COVER)

    refused = run(produce, root, PIECE, "games.cover.moon")
    assert refused.returncode == 1
    assert f"those it shows: `{COVER}`" in refused.stderr


def test_a_piece_names_neither_the_producer_nor_a_drawing_as_an_output(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    marker = {"producer": "drawing", "inputs": {}, "pixels": {"width": 9, "height": 9}}
    root = games_project(tmp_path, produced={"marker": marker}, lock={**LOCK, "harbour": "1.0.0"})
    refused = run(produce, root, PIECE, "marker")
    assert refused.returncode == 1
    assert "which no piece declares" in refused.stderr


def test_a_drawing_that_holds_a_script_is_handed_to_no_browser(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = games_project(tmp_path)
    done(render, root, PIECE)
    write(drawing_file(root), SCRIPTED)

    refused = run(produce, root, PIECE)

    assert refused.returncode == 1
    assert "holds a script" in refused.stderr
    assert stand_in == []
    assert not (root / FOLDER / "produced").exists()


def test_a_drawing_that_comes_to_hold_a_script_is_never_said_to_need_no_picture(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(games_project(tmp_path))
    write(drawing_file(root), SCRIPTED)

    refused = run(produce, root, PIECE)

    assert refused.returncode == 1
    assert "holds a script" in refused.stderr


@pytest.mark.parametrize("rendered", [True, False], ids=["from-the-record", "computed"])
@pytest.mark.parametrize(
    ("broken", "said"),
    [
        (SCRIPTED, f"`{CARD}` cannot be made: the drawing `badge.svg` holds a script"),
        (UNREADABLE, "the drawing `badge.svg` gives no `viewBox`"),
        (None, "names `badge.svg`, which"),
        (UNDRAWN, f"`{CARD}` was not made"),
    ],
    ids=["a-script", "no-viewbox", "no-file", "the-browser-fails"],
)
def test_a_drawing_that_cannot_be_drawn_stops_no_other_picture_and_is_named(
    tmp_path: Path,
    stand_in: list[tuple[int, int]],
    broken: str | None,
    said: str,
    rendered: bool,
) -> None:
    """The card's picture comes first by name, and the shelf's, which can be made, is made."""
    root = shelf(tmp_path)
    card = {**components()["card"], "parts": {"emblem": image("badge.svg", width="=30 * @space.1")}}
    games = version_folder(root, "games", "1.0.0")
    write(games / "components" / "card.yaml", yaml_text(card))
    badge = write(games / "pictures" / "badge.svg", LANTERN)
    done(render, root, PIECE)
    if broken is None:
        badge.unlink()
    else:
        write(badge, broken)
    if rendered:
        done(render, root, PIECE)

    failed = run(produce, root, PIECE)

    assert failed.returncode == 1
    assert f"produced `{SHELF}`" in failed.stdout
    assert said in failed.stderr

    again = run(produce, root, PIECE)
    assert again.returncode == 1
    assert "nothing to make" not in again.stdout and said in again.stderr

    write(badge, LANTERN)
    mended = done(produce, root, PIECE)
    assert f"produced `{CARD}`" in mended and SHELF not in mended


def test_an_output_named_of_a_drawing_that_cannot_be_read_says_why(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = games_project(tmp_path)
    write(drawing_file(root), UNREADABLE)
    done(render, root, PIECE)

    refused = run(produce, root, PIECE, COVER)

    assert refused.returncode == 1
    assert "gives no `viewBox`" in refused.stderr


def test_where_no_browser_starts_the_command_stops_and_says_how_to_go_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = games_project(tmp_path)
    done(render, root, PIECE)
    said = "sandbox initialization failed"

    @contextmanager
    def drawing_in(program: Path, folder: Path) -> Iterator[Any]:
        raise chromium.Stopped("the browser stopped", program="b", said=said)
        yield

    monkeypatch.setattr(drawing, "drawing_in", drawing_in)
    monkeypatch.setattr(chromium, "find", lambda path=None: Path("/a/browser"))
    stopped = run_main(produce, PIECE, cwd=root)

    assert stopped.returncode == 1
    assert "stopped: a sandbox stopped the browser" in stopped.stderr
    assert "for an agent: ask a person to run it" in stopped.stderr
    assert not (root / FOLDER / "produced").exists()


@real_browser
def test_a_drawing_alone_is_shown_large_and_small_on_light_and_on_dark(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    file = write(tmp_path / "lantern.svg", LANTERN)

    said = done(produce, root, "--drawing", str(file))

    folder = root / LOCAL / "drawings" / "lantern"
    assert f"drew {LOCAL}/drawings/lantern/light.png" in said
    width = 960 + 2 * 40
    for ground, colour_ in (("light", (255, 255, 255)), ("dark", (20, 22, 28))):
        data = (folder / f"{ground}.png").read_bytes()
        decoded = png.read(data)
        assert decoded.width == width
        assert pixel(data, 0.01, 0.01)[:3] == colour_
        assert pixel(data, 0.5, (40 + 240) / decoded.height)[:3] == rgb(GLOW)
        # The least showing, 64 px wide, lies last, at the left.
        assert pixel(data, 72 / width, 1 - 56 / decoded.height)[:3] == rgb(GLOW)


@real_browser
def test_a_drawing_alone_that_breaks_a_rule_is_shown_and_says_which(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    file = write(tmp_path / "bad.svg", LANTERN.replace('"var(--sea)"', '"#14788b"', 1))

    shown = run(produce, root, "--drawing", str(file))

    assert shown.returncode == 1
    assert "`#14788b` is a colour with no name" in shown.stderr
    assert (root / LOCAL / "drawings" / "bad" / "dark.png").is_file()


# --- what the check says ------------------------------------------------------------------------


@pytest.mark.parametrize("recorded", [True, False], ids=["from-the-record", "computed"])
def test_a_missing_picture_fails_and_a_stale_one_asks_for_attention(
    tmp_path: Path,
    stand_in: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
    recorded: bool,
) -> None:
    """Where the piece's findings record holds, the check reads each drawing shown and the size
    its picture needs there, and computes no scene."""
    root = games_project(tmp_path)

    def judged() -> list[tuple[str, str]]:
        if not recorded:
            (root / FOLDER / "findings.yaml").unlink()
            return labels(root)
        with monkeypatch.context() as patch:
            patch.setattr(checks, "computed_record", None, raising=False)
            return labels(root)

    done(render, root, PIECE)
    assert judged() == [("produced-record-missing", "error")]

    ready(root)
    assert judged() == []

    write(drawing_file(root), LANTERN.replace(SEA, "#335577").replace('r="15"', 'r="12"'))
    done(render, root, PIECE)
    assert judged() == [("produced-stale", "warning")]


@pytest.mark.parametrize("recorded", [True, False], ids=["from-the-record", "computed"])
@pytest.mark.parametrize("made", [False, True], ids=["no-picture-yet", "a-variant-missing"])
@pytest.mark.parametrize(
    ("broken", "label"),
    [
        (SCRIPTED, "svg-drawing-holds"),
        (UNREADABLE, "svg-drawing-unreadable"),
    ],
    ids=["a-script", "no-viewbox"],
)
def test_a_drawing_no_picture_can_be_made_of_takes_its_own_finding_alone(
    tmp_path: Path,
    stand_in: list[tuple[int, int]],
    recorded: bool,
    made: bool,
    broken: str,
    label: str,
) -> None:
    """The fix of a missing picture is a command that refuses such a drawing, so neither the check
    nor a render names it until the file is mended."""
    root = games_project(tmp_path)
    done(render, root, PIECE)
    if made:
        ready(root)
        for variant in record_of(root)["variants"].values():
            (root / FOLDER / "produced" / COVER / variant["file"]).unlink()
    write(drawing_file(root), broken)
    assert "pictures to make" not in done(render, root, PIECE)
    if not recorded:
        (root / FOLDER / "findings.yaml").unlink()

    assert labels(root, "svg-drawing-", "produced-") == [(label, "error")]

    write(drawing_file(root), LANTERN)
    done(render, root, PIECE)
    missing = "produced-variant-missing" if made else "produced-record-missing"
    assert set(labels(root, "svg-drawing-", "produced-")) == {(missing, "error")}


def test_a_drawing_whose_colours_alone_break_their_rule_still_lacks_its_picture(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """Such a drawing is made as it stands, so the command the missing picture names works."""
    root = games_project(tmp_path)
    write(drawing_file(root), LANTERN.replace('"var(--sea)"', '"#14788b"', 1))
    done(render, root, PIECE)
    colour_alone = ("svg-drawing-colour", "error")
    assert sorted(labels(root, "svg-drawing-", "produced-")) == [
        ("produced-record-missing", "error"),
        colour_alone,
    ]

    done(produce, root, PIECE)
    assert labels(root, "svg-drawing-", "produced-") == [colour_alone]


def test_a_wider_frame_makes_the_picture_stale_and_a_small_move_leaves_it_fresh(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(games_project(tmp_path))
    assert stand_in[-1] == (1024, 512)  # twice 400 px, rounded up to a multiple of 256

    widen(root, 110)
    done(render, root, PIECE)
    assert labels(root) == []

    widen(root, 140)
    done(render, root, PIECE)
    assert labels(root) == [("produced-stale", "warning")]
    done(produce, root, PIECE)
    assert stand_in[-1] == (1280, 640)


def widen(root: Path, steps: int, **keys: Any) -> None:
    """The cover made `steps` of the least space, 4 px, wide."""
    size = {"width": f"={steps} * @space.1", "height": "=1 * scene.bottom"}
    cover = top({"scene": image("lantern.svg", width="=:width")}, size=size, **keys)
    folder = version_folder(root, "games", "1.0.0")
    write(folder / "components" / "cover.yaml", yaml_text(cover))


def test_a_folder_of_a_drawing_no_longer_shown_asks_for_attention(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(games_project(tmp_path))
    parts = {"scene": {"box": {"fill": "accent"}, "width": "=:width", "height": "=@space.4"}}
    folder = version_folder(root, "games", "1.0.0")
    write(folder / "components" / "cover.yaml", yaml_text(top(parts)))
    done(render, root, PIECE)
    assert labels(root) == [("produced-undeclared", "warning")]


def test_the_pictures_of_every_layout_are_kept_while_their_drawing_cannot_be_read(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """Each layout's part has a picture of its own, and none is said to be of a drawing no longer
    shown, whose fix is to remove its folder."""
    root = games_project(tmp_path)
    listed = {"type": "array", "items": {"type": "object"}, "x-pkit-pages": True}
    page = {"slots": {}, "parts": top({"scene": image("lantern.svg", width="=:width")})["parts"]}
    size = {"width": "=100 * @space.1", "height": "=100 * @space.1"}
    cover = component(
        {}, fields={"pages": listed}, layouts={"tall": page, "wide": page}, preferred=size
    )
    del cover["parts"]
    folder = version_folder(root, "games", "1.0.0")
    write(folder / "components" / "cover.yaml", yaml_text(cover))
    pages = [{"id": layout, "layout": layout} for layout in cover["layouts"]]
    write(root / FOLDER / "content.en.yaml", yaml_text(bound("content", pages=pages)))
    ready(root)
    kept = sorted(each.name for each in (root / FOLDER / "produced").iterdir())
    assert kept == ["games.cover.tall.scene", "games.cover.wide.scene"]

    write(drawing_file(root), UNREADABLE)
    done(render, root, PIECE)

    assert labels(root, "svg-drawing-", "produced-") == [("svg-drawing-unreadable", "error")]


def test_an_export_refuses_a_missing_picture_and_a_stale_one_until_it_is_named(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = games_project(tmp_path, exports=["svg"])
    done(render, root, PIECE)
    refused = run(export, root, PIECE)
    assert refused.returncode == 1
    assert f"run `pkit visual produce {PIECE} {COVER}`" in refused.stderr

    ready(root)
    write(drawing_file(root), LANTERN.replace('r="15"', 'r="12"'))
    refused = run(export, root, PIECE)
    assert refused.returncode == 1
    assert "the drawing's file" in refused.stderr
    done(export, root, PIECE, "--use-stale", COVER)


def test_a_published_piece_takes_a_new_lock_by_hand_where_the_picture_is_missing(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """A new version shows a drawing for the first time, so no picture of it can exist under the
    lock the piece holds (DEC-019 point 4). The refusal names each step, and they work."""
    root = games_project(tmp_path, exports=["svg"])
    first = version_folder(root, "games", "1.0.0")
    drawn = (first / "components" / "cover.yaml").read_text(encoding="utf-8")
    parts = {"scene": {"box": {"fill": "accent"}, "width": "=:width", "height": "=@space.4"}}
    write(first / "components" / "cover.yaml", yaml_text(top(parts)))
    done(render, root, PIECE)
    list_games(root, released=True)
    piece = root / FOLDER / "piece.yaml"
    published = piece.read_text("utf-8").replace("state: draft", "state: published")
    piece.write_text(published, encoding="utf-8")
    done(export, root, PIECE)
    second = first.parent / "1.1.0"
    library = (
        (first / "library.yaml").read_text("utf-8").replace("version: 1.0.0", "version: 1.1.0")
    )
    write(second / "library.yaml", library)
    write(second / "components" / "cover.yaml", drawn)
    write(second / "pictures" / "lantern.svg", LANTERN)
    list_games(root, released=True)

    refused = run(upgrade, root, PIECE, "games@1.1.0")
    assert refused.returncode == 1
    assert "`games: 1.1.0`" in refused.stderr
    [line] = re.findall(r"`(pkit visual upgrade [^`]*)`", refused.stderr)
    assert f"--edited produced/{COVER}/record.yaml" in line

    piece.write_text(published.replace("games: 1.0.0", "games: 1.1.0"), encoding="utf-8")
    done(produce, root, PIECE)
    done(upgrade, root, *line.split()[3:])
    assert labels(root) == []


# --- each picture once --------------------------------------------------------------------------


def shelf(tmp_path: Path, **piece: Any) -> Path:
    """The piece as a shelf: the drawing large, and small on each of ten cards."""
    root = games_project(tmp_path, top="games/shelf", **piece)
    cards = [{"id": f"card-{number}"} for number in range(10)]
    write(root / FOLDER / "content.en.yaml", yaml_text(bound("content", cards=cards)))
    return root


def test_a_page_that_shows_one_drawing_eleven_times_holds_its_picture_once(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(shelf(tmp_path, exports=["svg", "html"]))
    done(export, root, PIECE)

    assert set(stand_in) == {(1024, 512)}  # a small showing uses the large picture
    for name in ("default.svg", "default.html"):
        text = (root / EXPORTS / f"{PIECE}.v1.en.{name}").read_text(encoding="utf-8")
        assert len(held_in(text)) == 1
        assert text.count("<use ") == 11
        assert re.search(r'<symbol id="pkit-picture-[0-9a-f]{16}" viewBox="0 0 1024 512"', text)


def test_a_picture_shown_once_is_written_in_its_place_as_before(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    root = ready(games_project(tmp_path, exports=["svg"]))
    done(export, root, PIECE)
    text = (root / EXPORTS / f"{PIECE}.v1.en.default.svg").read_text(encoding="utf-8")
    assert re.search(
        r'<image data-id="cover/scene" x="0" y="0" width="400" height="200" '
        r'preserveAspectRatio="xMidYMid meet" href="data:image/png;base64,[^"]+"/>',
        text,
    )
    assert "<symbol" not in text and "<use" not in text


@real_browser
def test_chrome_and_the_reviews_tool_both_draw_a_picture_held_once_in_every_place(
    tmp_path: Path,
) -> None:
    """The large showing's glow and that of a card near the foot, in each drawing of the page."""
    root = ready(shelf(tmp_path, exports=["svg", "html"]))
    done(export, root, PIECE)
    page = root / EXPORTS / f"{PIECE}.v1.en.default"
    text = page.with_name(f"{page.name}.svg").read_text(encoding="utf-8")
    height = float(re.findall(r'viewBox="0 0 400 ([\d.]+)"', text)[0])
    # A card is 60 px tall: the last one's middle lies 30 px above the page's foot.
    spots = [(200, 100), (60, height - 30)]
    drawn = {"resvg": viewing_tool._Page(text, tmp_path, {})._tool(text, zoom=1)}
    browser = found_browser()
    assert browser is not None
    try:
        with chromium.running(browser, tmp_path / "browser", 800, 1) as started:
            started.call("Browser.getVersion", within=chromium.START_SECONDS)
            started.open_tab()
            for kind in ("svg", "html"):
                started.open(page.with_name(f"{page.name}.{kind}").resolve().as_uri())
                started.ask(chromium.SETTLE)
                clip = {"x": 0, "y": 0, "width": 400, "height": height}
                if kind == "html":
                    clip = started.ask(PLACE)
                drawn[kind] = started.picture(clip)
    except chromium.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise
    for kind, data in drawn.items():
        for x, y in spots:
            shown = pixel(data, x / 400, y / height)[:3]
            assert all(abs(a - b) <= 3 for a, b in zip(shown, rgb(GLOW), strict=True)), (
                kind,
                x,
                y,
                shown,
            )


@real_browser
def test_a_page_that_switches_modes_switches_its_drawing(tmp_path: Path) -> None:
    root = ready(games_project(tmp_path, exports=["html"]))
    done(export, root, PIECE)
    page = root / EXPORTS / f"{PIECE}.v1.en.default.html"
    browser = found_browser()
    assert browser is not None
    seen = {}
    try:
        with chromium.running(browser, tmp_path / "browser", 800, 1) as started:
            started.call("Browser.getVersion", within=chromium.START_SECONDS)
            started.open_tab()
            started.open(page.resolve().as_uri())
            for scheme in ("light", "dark"):
                started.emulate({"prefers-color-scheme": scheme})
                seen[scheme] = pixel(started.picture(started.ask(PLACE)), *GLOW_AT)[:3]
    except chromium.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise
    for scheme, glow in (("light", HARBOUR_GLOW), ("dark", HARBOUR_GLOW_DARK)):
        assert all(abs(a - b) <= 3 for a, b in zip(seen[scheme], rgb(glow), strict=True)), seen


def test_a_switching_svg_that_shares_a_picture_the_one_key_file_shows_once_matches_it(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """Two parts show drawings whose colours cross over in dark mode, so the switching file shows
    each picture twice and holds it once, where each one-key file shows it once. The export holds
    the two alike (DEC-018 point 1), or it would refuse."""
    root = games_project(tmp_path, exports=["svg-modes"])
    parts = {
        "scene": image("lantern.svg", width="=:width"),
        "badge": image("badge.svg", y="=scene.bottom", width="=:width"),
    }
    folder = version_folder(root, "games", "1.0.0")
    size = {"height": "=1 * badge.bottom"}
    write(folder / "components" / "cover.yaml", yaml_text(top(parts, size=size)))
    badge = LANTERN.replace("--sea", "--fog").replace("--glow:#ffcb4f", "--sky:#ffcb4f")
    write(folder / "pictures" / "badge.svg", badge.replace("--glow", "--sky"))
    brand = version_folder(root, "harbour", "1.0.0", kind="brand")
    one, other = colour("#204060"), colour("#604020")
    give(brand, "base", {"sea": one, "fog": other})
    give(brand, "dark", {"sea": other, "fog": one, "glow": colour(HARBOUR_GLOW)})
    monkey = pytest.MonkeyPatch()
    with monkey.context() as patch:
        patch.setattr(drawing, "draw", by_either_name)
        ready(root)
    done(export, root, PIECE)
    [file] = (root / EXPORTS).glob("*.svg")
    text = file.read_text(encoding="utf-8")
    assert len(held_in(text)) == 2 and text.count("<use ") == 4


#: Where the page of an HTML file lies in the window, which shows it inside a gutter.
PLACE = """() => {
  const { x, y, width, height } = document.querySelector("[data-page]").getBoundingClientRect();
  return { x, y, width, height };
}"""


def by_either_name(started: None, data: bytes, width: int, height: int) -> tuple[bool, bytes]:
    """The stand-in's picture of a drawing whose ground is named `sea` or `fog`."""
    ground = re.findall(rb"--(?:sea|fog):(#[0-9a-f]{6})", data)[-1].decode()
    return False, producer.png(width, height, (*rgb(ground), 200))


# --- in print -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("millimetres", "exports", "wanted"),
    [
        ({"width": 210, "height": 105}, ["pdf"], (2560, 1280)),  # 8.27 in: 2480, rounded up
        ({"width": 210, "height": 105}, ["svg"], (1024, 512)),
        ({"width": 50, "height": 25}, ["pdf"], (1024, 512)),
        ({"width": 594, "height": 297}, ["pdf"], (5632, 2816)),  # 7016, past the largest
    ],
    ids=["a4-in-print", "a4-on-screen", "a-card", "a1"],
)
def test_a_drawing_prints_at_300_pixels_an_inch_up_to_the_largest(
    tmp_path: Path,
    stand_in: list[tuple[int, int]],
    millimetres: dict[str, int],
    exports: list[str],
    wanted: tuple[int, int],
) -> None:
    root = games_project(tmp_path, exports=exports)
    cover = {**components()["cover"], "physical-size": millimetres}
    cover["preferred"] = {"width": "=100 * @space.1"}
    folder = version_folder(root, "games", "1.0.0")
    write(folder / "components" / "cover.yaml", yaml_text(cover))
    ready(root)
    assert stand_in[0] == wanted


def test_the_largest_see_through_picture_goes_into_a_pdf_with_its_pixels_compressed(
    tmp_path: Path,
) -> None:
    side = shown_drawings.LONGEST
    data = producer.png(side, side, (20, 120, 138, 200))
    path = tmp_path / "default.png"
    path.write_bytes(data)
    drawn = pdf_draw(
        scene(image_of({"output": COVER})), pictures={"figure/picture": seam.Shown(path, "png")}
    )
    assert drawn.losses == []
    file, page = page_of(drawn)
    [found] = file.images(page).values()
    assert "/FlateDecode" in file.value(found)
    assert len(zlib.decompress(file.stream(found))) == side * side * 3
    assert len(drawn.document) < side * side // 10


def test_a_pieces_own_drawing_takes_its_files_colours_in_every_mode(
    tmp_path: Path, stand_in: list[tuple[int, int]]
) -> None:
    """No brand reaches a piece's own component (DEC-035 point 5)."""
    root = games_project(tmp_path, top="piece/cover")
    cover = top({"scene": image("lantern.svg", width="=:width")})
    write(root / FOLDER / "components" / "cover.yaml", yaml_text(cover))
    write(root / FOLDER / "pictures" / "lantern.svg", LANTERN)
    ready(root)
    assert record_of(root, "piece.cover.scene")["combinations"] == {
        "default": "default",
        DARK: "default",
    }
    assert labels(root) == []
