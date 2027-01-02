"""The pictures of the 3D scenes a piece shows (visual-communication DEC-099), through the commands
a person runs: `render`, `produce`, `check` and `export`, over the project
`visual_communication_made_scenes` makes.

A stand-in lies where the browser does, beyond the project's own code: it gives a JPEG of the size
asked and keeps what it was handed. So these tests need no browser, no graphics card and no files of
three.js. What a real browser draws is `test_visual_communication_made_scene_browser`'s."""

from __future__ import annotations

import base64
import json
import re
import struct
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import load, run_main
from tests.test_visual_communication_export import read_pdf
from tests.test_visual_communication_pipeline import released_entry
from tests.visual_communication_made_scenes import (
    ENGLISH,
    FOLDER,
    HEIGHT,
    MODEL,
    OUTPUT,
    OVERHANG,
    PIECE,
    SCENE,
    TITLE,
    WIDTH,
    entitle,
    made_project,
    scene_image,
    view,
)
from tests.visual_communication_project import (
    bound,
    held_versions,
    importable,
    version_folder,
    write,
    write_list,
    yaml_text,
)

(
    render,
    produce,
    check,
    export,
    look,
    before_after,
    svg,
    html,
    pdf,
    made_scene,
    chromium,
    three_pins,
) = load(
    "visual-communication",
    "render.py",
    "produce.py",
    "check.py",
    "export.py",
    "look.py",
    "before-after.py",
    "plugins.svg",
    "plugins.html",
    "plugins.pdf",
    "plugins.made_scene",
    "chromium",
    "three_pins",
)

LOCAL = ".pkit/capabilities/visual-communication/project/local"
EXPORTS = f"{LOCAL}/exports/{PIECE}"
PRODUCED = f"{FOLDER}/produced"

#: The trace id of the image that shows the 3D scene.
IMAGE = "view/scene"

#: The frame's pixels, its picture's with the overhang, and the test brand's accent.
PIXELS = (2 * (WIDTH + 2 * OVERHANG), 2 * HEIGHT)
ACCENT = "#0969da"


def jpeg(width: int, height: int) -> bytes:
    """A JPEG's header of the size given, which holds no picture."""
    frame = struct.pack(">BHHB", 8, height, width, 3) + b"\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    scan = b"\x03\x01\x00\x02\x00\x03\x00\x00\x3f\x00"
    parts = ((0xC0, frame), (0xDA, scan))
    held = b"".join(
        b"\xff" + bytes([mark]) + struct.pack(">H", len(d) + 2) + d for mark, d in parts
    )
    return b"\xff\xd8" + held + b"\x00\xff\xd9"


class StandIn:
    """A stand-in for the page: each picture it was asked for, and an address it asks for, if any,
    which the start refuses."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []
        self.served: list[Any] = []
        self.refused: list[str] = []

    def ask(self, code: str, handed: Mapping[str, Any] | None = None, **_: Any) -> Any:
        if handed is None:
            return True
        self.asked.append(dict(handed))
        return base64.b64encode(jpeg(handed["width"], handed["height"])).decode("ascii")


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> None:
    importable(monkeypatch, svg, html, pdf, made_scene)


@pytest.fixture
def stand_in(monkeypatch: pytest.MonkeyPatch) -> StandIn:
    return standing_in(monkeypatch, StandIn())


def standing_in(monkeypatch: pytest.MonkeyPatch, page: StandIn) -> StandIn:
    """`page`, put where the browser that draws a 3D scene is."""

    @contextmanager
    def serving(program: Path, folder: Path, served: Any) -> Iterator[tuple[StandIn, str]]:
        page.served.append(served)
        yield page, "Chrome/1.2.3"

    monkeypatch.setattr(made_scene, "shut_browser", SimpleNamespace(serving=serving))
    monkeypatch.setattr(made_scene.three_pins, "wanting", lambda root, held: [])
    monkeypatch.setattr(chromium, "find", lambda path=None: Path("/a/browser"))
    return page


def done(script: Any, root: Path, *args: str) -> str:
    shown = run_main(script, *args, cwd=root)
    assert shown.returncode == 0, shown.stdout + shown.stderr
    return shown.stdout


def refused(script: Any, root: Path, *args: str) -> str:
    shown = run_main(script, *args, cwd=root)
    assert shown.returncode == 1, shown.stdout
    return shown.stderr


def found(root: Path, *labels: str) -> list[tuple[str, str]]:
    """The label and the severity of each finding the check prints, of `labels` where any is."""
    said = json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
    return [
        (each["label"], each["severity"]) for each in said if not labels or each["label"] in labels
    ]


def message(root: Path, label: str) -> str:
    said = json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
    return next(each["message"] for each in said if each["label"] == label)


def ready(root: Path) -> Path:
    """The piece rendered, its pictures made, and rendered again."""
    for script in (render, produce, render):
        done(script, root, PIECE)
    return root


def record(root: Path, output: str = ENGLISH) -> dict[str, Any]:
    text = (root / PRODUCED / output / "record.yaml").read_text(encoding="utf-8")
    return YAML(typ="safe").load(text)


# --- what the page is handed --------------------------------------------------------------------


def test_the_scene_is_handed_its_frame_its_overhang_its_colours_and_its_model(
    tmp_path: Path, stand_in: StandIn
) -> None:
    root = ready(made_project(tmp_path))

    [handed] = stand_in.asked
    assert (handed["width"], handed["height"]) == PIXELS
    assert handed["frame"] == {"width": WIDTH, "height": HEIGHT}
    assert handed["overhang"] == OVERHANG
    assert handed["colours"] == {"accent": ACCENT}
    assert list(handed["models"]) == [MODEL]
    [served] = stand_in.served
    held = served.answer(handed["models"][MODEL])
    assert held == (root / "visual/assets/beacon/beacon.glb").read_bytes()


def test_the_title_is_handed_letter_by_letter_where_the_page_lays_it(
    tmp_path: Path, stand_in: StandIn
) -> None:
    ready(made_project(tmp_path))

    title = stand_in.asked[0]["title"]
    letters = title["letters"]
    assert title["text"] == TITLE
    assert "".join(each["said"] for each in letters) == TITLE.replace(" ", "")
    places = [each["x"] for each in letters]
    assert places == sorted(places) and places[0] > 0 and places[-1] < WIDTH
    assert all(0 < each["y"] < HEIGHT and each["outline"][0][0] == "M" for each in letters)


def test_each_language_gets_a_picture_of_its_own_title(tmp_path: Path, stand_in: StandIn) -> None:
    root = ready(made_project(tmp_path, titles={"en": TITLE, "cs": "Světla přístavu"}))

    assert {each["title"]["text"] for each in stand_in.asked} == {TITLE, "Světla přístavu"}
    for language in ("en", "cs"):
        assert (root / PRODUCED / f"{OUTPUT}@{language}" / "default.jpg").is_file()
    assert found(root, "produced-stale", "produced-record-missing") == []


def test_a_scene_that_draws_no_title_keeps_one_picture_for_every_language(
    tmp_path: Path, stand_in: StandIn
) -> None:
    titles = {"en": TITLE, "cs": "Světla přístavu"}
    root = ready(made_project(tmp_path, view(titled=False), titles=titles))

    assert [each["title"] for each in stand_in.asked] == [None]
    assert (root / PRODUCED / OUTPUT / "default.jpg").is_file()


def test_the_small_preview_is_coarse_and_keeps_nothing_in_the_piece(
    tmp_path: Path, stand_in: StandIn
) -> None:
    root = made_project(tmp_path)
    done(render, root, PIECE)

    said = done(produce, root, PIECE, "--small")

    [handed] = stand_in.asked
    assert handed["width"] == made_scene.SMALL.widest
    assert handed["samples"] == made_scene.SMALL.samples < made_scene.FULL.samples
    picture = root / LOCAL / "small" / PIECE / ENGLISH / "default.jpg"
    assert picture.is_file()
    assert picture.relative_to(root).as_posix() in said
    assert not (root / PRODUCED).exists()


def test_a_scene_that_asks_for_an_address_makes_no_picture(
    tmp_path: Path, stand_in: StandIn
) -> None:
    root = made_project(tmp_path)
    done(render, root, PIECE)
    stand_in.refused.append("https://elsewhere.invalid/a.js")

    assert "https://elsewhere.invalid/a.js" in refused(produce, root, PIECE)
    assert not (root / PRODUCED).exists()


def test_drawing_stops_where_the_clone_lacks_the_pins_files(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    done(render, root, PIECE)

    said = refused(produce, root, PIECE)

    assert "run `pkit visual fetch-three three-187`" in said


# --- when a picture is stale --------------------------------------------------------------------


def give_accent(root: Path, alpha: float = 1) -> None:
    """Another accent in the test brand, as see-through as `alpha` says."""
    tokens = version_folder(root, "test-brand", "1.1.0") / "tokens"
    for path in tokens.glob("*.tokens.json"):
        held = json.loads(path.read_text(encoding="utf-8"))
        if "accent" in held.get("color", held):
            group = held.get("color", held)
            group["accent"]["$value"] = {
                "colorSpace": "srgb",
                "components": [0.5, 0.1, 0.1],
                "hex": "#801a1a",
                "alpha": alpha,
            }
            path.write_text(json.dumps(held), encoding="utf-8")
            return
    raise AssertionError("the test brand gives no accent")


def change_model(root: Path) -> None:
    path = root / "visual/assets/beacon/beacon.glb"
    data = path.read_bytes()
    at = data.index(b"tower")
    path.write_bytes(data[:at] + b"TOWER" + data[at + 5 :])


def change_scene(root: Path) -> None:
    path = root / FOLDER / "pictures" / SCENE
    path.write_text(path.read_text(encoding="utf-8") + "// Later.\n", encoding="utf-8")


#: What a picture is made from, by what changes it.
CHANGES: dict[str, Callable[[Path], None]] = {
    "the-title": lambda root: entitle(root, "Harbour nights"),
    "a-colour-of-the-brand": give_accent,
    "the-model": change_model,
    "the-scenes-file": change_scene,
}


@pytest.mark.parametrize("name", CHANGES)
def test_a_change_to_what_a_picture_is_made_from_reports_it_stale_and_fails_nothing(
    tmp_path: Path, stand_in: StandIn, name: str
) -> None:
    root = ready(made_project(tmp_path))
    assert found(root, "produced-stale") == []

    CHANGES[name](root)
    done(render, root, PIECE)

    assert found(root, "produced-stale") == [("produced-stale", "warning")]
    done(produce, root, PIECE)
    done(render, root, PIECE)
    assert found(root, "produced-stale") == []


def test_a_changed_model_fails_no_published_page_it_shows_in(
    tmp_path: Path, stand_in: StandIn
) -> None:
    """The copy a reader sees is the one handed out, so the app's change to a model is told and
    lets through (DEC-101 point 5)."""
    root = ready(made_project(tmp_path, exports=["html"]))
    sources = {"foundations": "shipped", "test-brand": "project"}
    listed = {
        name: {
            "source": {"kind": sources[name]},
            "versions": {version: released_entry(folder, name)},
        }
        for name, version, folder in held_versions(root)
    }
    write_list(root, listed)
    path = root / FOLDER / "piece.yaml"
    said = path.read_text(encoding="utf-8")
    path.write_text(said.replace("state: draft", "state: published"), encoding="utf-8")
    done(export, root, PIECE)
    assert found(root, "current-copy-stale", "produced-stale") == []
    change_model(root)
    assert found(root, "current-copy-stale", "produced-stale") == [("produced-stale", "warning")]


def test_a_picture_of_another_title_is_not_shown_and_the_page_paints_its_own(
    tmp_path: Path, stand_in: StandIn
) -> None:
    root = ready(made_project(tmp_path, exports=["html"]))
    entitle(root, "Harbour nights")
    done(render, root, PIECE)
    done(export, root, PIECE, "--use-stale", ENGLISH)

    page = exported(root, "html").read_text(encoding="utf-8")

    assert "data:image/jpeg" not in page
    assert "data-drawn-by" not in page
    assert "Harbour nights" in page


# --- what the page shows ------------------------------------------------------------------------


def preview(root: Path, ending: str) -> str:
    """The one preview of the piece whose name ends in `ending`."""
    [path] = (root / LOCAL / "previews" / PIECE).glob(f"*.{ending}")
    return path.read_text(encoding="utf-8")


def exported(root: Path, kind: str) -> Path:
    [path] = (root / EXPORTS).glob(f"*.{kind}")
    return path


@pytest.fixture
def shown(tmp_path: Path, stand_in: StandIn) -> Path:
    """The piece exported in every format, its picture made."""
    root = ready(made_project(tmp_path, exports=["svg", "html", "pdf"]))
    done(export, root, PIECE)
    return root


def test_the_html_page_shows_the_overhang_and_leaves_the_title_as_text_for_a_reader(
    shown: Path,
) -> None:
    page = exported(shown, "html").read_text(encoding="utf-8")

    image = re.search(r"<image[^>]*>", page)
    assert image is not None
    assert f'x="-{OVERHANG}"' in image[0]
    assert f'width="{WIDTH + 2 * OVERHANG}"' in image[0]
    assert html.WIDE_SHEET in page and "data-wide" in page
    _, _, title = page.partition(f'data-drawn-by="{IMAGE}"')
    assert TITLE in title and "color:transparent" in title


def test_under_forced_colours_the_html_page_hides_the_picture_and_paints_the_title(
    shown: Path,
) -> None:
    page = exported(shown, "html").read_text(encoding="utf-8")

    _, _, forced = page.partition("@media (forced-colors:active){")
    hidden = "[data-titled]{display:none!important}"
    assert page.count(hidden) == 1 and hidden in forced.partition("</style>")[0]
    assert "data-titled" in page.partition("<body>")[2]


def test_the_svg_page_ends_the_picture_at_its_edge_and_holds_the_title_unpainted(
    shown: Path,
) -> None:
    page = exported(shown, "svg").read_text(encoding="utf-8")

    image = re.search(r"<image[^>]*>", page)
    assert image is not None
    clip = re.search(r'clip-path="url\(#([^)]+)\)"', image[0])
    assert clip is not None
    assert re.search(
        rf'<clipPath id="{clip[1]}"><rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}"/>', page
    )
    title = re.search(r"<text[^>]*data-drawn-by=[^>]*>.*?</text>", page, re.DOTALL)
    assert title is not None and TITLE in re.sub(r"<[^>]*>", "", title[0])
    assert 'fill="none"' in title[0]


def test_the_pdf_page_clips_the_picture_and_writes_the_title_unseen(shown: Path) -> None:
    file = read_pdf(exported(shown, "pdf").read_bytes())
    [page] = file.pages()
    [picture] = file.images(page).values()

    held = file.value(picture)
    assert f"/Width {PIXELS[0]}" in held and f"/Height {PIXELS[1]}" in held
    drawn = file.content(page)
    assert f"0 0 {WIDTH} {HEIGHT} re W n" in drawn
    assert "3 Tr" in drawn
    assert TITLE in " ".join(file.lines(page))


def test_a_page_with_no_picture_yet_paints_the_title_and_names_the_picture_to_make(
    tmp_path: Path,
) -> None:
    root = made_project(tmp_path)

    said = done(render, root, PIECE)

    assert f"pictures to make: `{ENGLISH}`" in said
    page = preview(root, "svg")
    assert "data-drawn-by" not in page
    assert found(root, "produced-record-missing") == [("produced-record-missing", "error")]


def test_the_view_names_the_title_its_picture_draws_and_asks_it_no_ink(shown: Path) -> None:
    done(look, shown, PIECE, "--renderer", "svg")

    report = json.loads((shown / LOCAL / "look" / PIECE / "report.json").read_text("utf-8"))

    [drawn] = report["drawn-by-picture"]
    assert (drawn["text"], drawn["element"]) == (TITLE, "view/title")
    assert report["dropped"] == []


# --- what a component may name ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("component", "said"),
    [
        (view(scene_image(roles=["no-such-role"])), "no-such-role"),
        (view(scene_image(overhang="=2400 * @space.1")), "5632"),
        (view(scene_image(models=["beacon.glb"])), "beacon.glb"),
    ],
    ids=["a-role-the-brand-lacks", "a-picture-too-wide", "a-model-outside-a-folder"],
)
def test_a_component_that_names_what_no_scene_may_have_is_refused_naming_it(
    tmp_path: Path, component: dict[str, Any], said: str
) -> None:
    root = made_project(tmp_path, component)
    done_or_not = run_main(render, PIECE, cwd=root)
    checked = run_main(check, cwd=root)
    assert checked.returncode == 1
    assert said in done_or_not.stdout + done_or_not.stderr + checked.stdout + checked.stderr


@pytest.mark.parametrize("key", ["roles", "models"])
@pytest.mark.parametrize("value", [None, MODEL], ids=["empty", "a-text"])
def test_roles_or_models_that_are_no_list_are_refused_in_words_alone(
    tmp_path: Path, key: str, value: str | None
) -> None:
    image = {**scene_image(), key: value}
    root = made_project(tmp_path, view(image))

    shown = run_main(render, PIECE, cwd=root)

    assert "Traceback" not in shown.stderr
    said = json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
    failed = [each["message"] for each in said if each["severity"] == "error"]
    assert any(f"`{key}` is a list of names" in each for each in failed)
    assert found(root, "unexpected-error", "asset-name", "unknown-role") == []


def test_a_see_through_colour_is_refused_before_a_picture_is_made(
    tmp_path: Path, stand_in: StandIn
) -> None:
    """three.js reads no alpha, and would paint such a colour white."""
    root = made_project(tmp_path)
    give_accent(root, alpha=0.5)
    done(render, root, PIECE)

    assert found(root, "scene-see-through") == [("scene-see-through", "error")]
    assert "the role `accent`, which is see-through" in refused(produce, root, PIECE)
    assert stand_in.asked == []


def test_a_scene_that_names_no_pin_fails_with_the_line_to_write(
    tmp_path: Path, stand_in: StandIn
) -> None:
    root = made_project(tmp_path)
    path = root / FOLDER / "pictures" / SCENE
    path.write_text(path.read_text("utf-8").replace('export const pin = "three-187";', ""), "utf-8")
    done(render, root, PIECE)

    assert found(root, "scene-pin") == [("scene-pin", "error")]
    assert 'export const pin = "three-187";' in refused(produce, root, PIECE)
    assert stand_in.asked == []


def test_a_slide_shows_no_overhang(tmp_path: Path, stand_in: StandIn) -> None:
    drawn = view(titled=False)
    deck = {
        **{key: value for key, value in drawn.items() if key != "parts"},
        "fields": {
            "type": "object",
            "properties": {
                "pages": {"type": "array", "items": {"type": "object"}, "x-pkit-pages": True}
            },
        },
        "layouts": {"cover": {"slots": {}, "parts": {"scene": drawn["parts"]["scene"]}}},
    }
    root = made_project(tmp_path, deck)
    content = bound("content", pages=[{"id": "first", "layout": "cover"}])
    write(root / FOLDER / "content.en.yaml", yaml_text(content))
    done(render, root, PIECE)

    assert found(root, "scene-overhang") == [("scene-overhang", "error")]
    assert "such as a slide, takes no overhang" in message(root, "scene-overhang")


def test_a_library_shows_no_3d_scene(tmp_path: Path) -> None:
    root = made_project(tmp_path, top="test-brand/view")
    write(
        version_folder(root, "test-brand", "1.1.0") / "components" / "view.yaml", yaml_text(view())
    )
    done(render, root, PIECE)

    assert "which only a component of the piece's own may" in run_main(check, cwd=root).stdout


def test_a_look_at_a_locks_move_reads_the_model_where_it_lies(
    tmp_path: Path, stand_in: StandIn
) -> None:
    """The location a look builds of its own holds no asset folder."""
    root = ready(made_project(tmp_path))
    said = done(before_after, root, "--ahead", PIECE, "test-brand@1.1.0")
    assert "stale" not in said
    assert "drawn both ways" in said
