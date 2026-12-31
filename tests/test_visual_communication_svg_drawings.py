"""What a drawing's file may hold (visual-communication DEC-097 points 2, 3 and 6), judged where a
person meets it: by `pkit visual check`, in a library the project makes and in one released, and
by the release that would hand the drawing out. The rules' own reading is `svg_drawings` and
`drawing_styles`."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from tests.in_process import load, run_main
from tests.visual_communication_games import (
    GLOW,
    LANTERN,
    SEA,
    components,
    drawing_file,
    games_project,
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

check, release, write_code, svg_drawings, *writers = load(
    "visual-communication",
    "check.py",
    "release.py",
    "write-code.py",
    "svg_drawings",
    "plugins.css",
    "plugins.dtcg",
)

DRAWING = "visual/libraries/games/parts/1.0.0/pictures/lantern.svg"


def found(root: Path, code: str) -> list[dict[str, str]]:
    """The findings of the label `code` the check prints of the location."""
    shown = run_main(check, "--json", cwd=root)
    return [each for each in json.loads(shown.stdout)["findings"] if each["label"] == code]


def the_one(root: Path, code: str) -> dict[str, str]:
    """The one finding of the label `code` the check prints of the location."""
    every = found(root, code)
    assert len(every) == 1, every
    return every[0]


def drawn_with(part: str) -> str:
    """The lantern's file with `part` before its end."""
    return LANTERN.replace("</svg>", f"{part}</svg>")


#: What a file may not hold, by the words the finding says it in.
HELD: dict[str, tuple[str, str]] = {
    "a-script": (drawn_with("<script>1</script>"), "a script"),
    "an-events-attribute": (drawn_with('<g onclick="1"/>'), "an event's attribute"),
    "an-animation": (
        drawn_with('<animate attributeName="x" to="9" dur="1s"/>'),
        "an animation",
    ),
    "an-animation-in-a-style": (drawn_with('<g style="animation:spin 1s"/>'), "an animation"),
    "a-link": (drawn_with('<a href="#light"><g/></a>'), "a link"),
    "an-outside-address": (
        drawn_with('<use href="https://example.invalid/a.svg#b"/>'),
        "an outside address",
    ),
    "an-outside-address-in-a-paint": (
        drawn_with('<g mask="url(https://example.invalid/a.svg#b)"/>'),
        "an outside address",
    ),
    "an-outside-style": (
        LANTERN.replace("<style>", "<style>@import url(a.css);"),
        "an outside address",
    ),
    "foreign-content": (drawn_with("<foreignObject/>"), "foreign content"),
    "another-vocabulary": (drawn_with('<p xmlns="http://www.w3.org/1999/xhtml"/>'), "foreign"),
    "an-embedded-picture": (
        drawn_with('<image href="data:image/png;base64,AAAA"/>'),
        "an embedded picture",
    ),
    "a-text": (drawn_with("<text>Harbour</text>"), "a text"),
    "a-font": (LANTERN.replace("<style>", "<style>@font-face{src:local(a)}"), "a font"),
    "a-fonts-property": (drawn_with('<g font-family="Inter"/>'), "a font"),
    "a-media-query": (
        LANTERN.replace("</style>", "@media (max-width:9px){.rim{stroke:none}}</style>"),
        "a media query",
    ),
    "a-property-no-drawing-takes": (
        drawn_with('<g style="background:none"/>'),
        "holds the property `background`, which no drawing's file may",
    ),
    "a-media-attribute": (LANTERN.replace("<style>", '<style media="print">'), "a media query"),
}


@pytest.mark.parametrize("name", HELD)
def test_a_file_that_holds_what_no_drawing_may_fails_naming_it(tmp_path: Path, name: str) -> None:
    text, said = HELD[name]
    root = games_project(tmp_path)
    write(drawing_file(root), text)

    fails = found(root, svg_drawings.HOLDS)

    assert [(each["location"], each["severity"]) for each in fails] == [(DRAWING, "error")]
    assert said in fails[0]["message"]


def test_a_file_that_keeps_the_rules_takes_no_finding(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    for code in svg_drawings.CODES:
        assert found(root, code) == []


#: A file no program is handed, by the words that say why.
UNREAD: dict[str, tuple[Callable[[str], str], str]] = {
    "a-document-type": (lambda text: f"<!DOCTYPE svg [<!ENTITY a 'b'>]>{text}", "document type"),
    "over-1-MB": (
        lambda text: text.replace("</svg>", f"<!--{'x' * 10**6}--></svg>"),
        "weighs more than 1 MB",
    ),
    "no-view-box": (lambda text: text.replace(' viewBox="0 0 120 60"', ""), "`viewBox`"),
    "no-xml": (lambda text: text.replace("</svg>", ""), "no XML"),
}


@pytest.mark.parametrize("name", UNREAD)
def test_a_file_that_cannot_be_read_as_a_drawing_fails_saying_why(
    tmp_path: Path, name: str
) -> None:
    change, said = UNREAD[name]
    root = games_project(tmp_path)
    write(drawing_file(root), change(LANTERN))

    fails = the_one(root, svg_drawings.UNREADABLE)

    assert (fails["location"], fails["severity"]) == (DRAWING, "error")
    assert said in fails["message"]


#: A colour that breaks point 2, by the words the finding says it in.
COLOURS: dict[str, tuple[str, str]] = {
    "no-name": (drawn_with('<g fill="#14788b"/>'), "is a colour with no name"),
    "no-name-by-its-word": (drawn_with('<g fill="tomato"/>'), "is a colour with no name"),
    "no-name-in-a-style": (drawn_with('<g style="stroke:rgb(1 2 3)"/>'), "with no name"),
    "no-name-in-a-mix": (
        drawn_with('<g fill="color-mix(in srgb, var(--sea), red)"/>'),
        "with no name",
    ),
    "no-name-in-a-shadow": (drawn_with('<g filter="drop-shadow(0 0 2px teal)"/>'), "no name"),
    "a-name-not-given": (drawn_with('<g fill="var(--fog)"/>'), "does not give"),
    "a-name-that-is-a-mix": (
        LANTERN.replace(f"--glow:{GLOW}", "--glow:color-mix(in srgb, red, blue)"),
        "no plain colour",
    ),
    "a-name-of-no-tokens-shape": (LANTERN.replace("--sea", "--Sea"), "not of lower-case words"),
    "names-in-two-rules": (
        LANTERN.replace("</style>", ":root{--fog:#aaa}</style>"),
        "more than one style rule",
    ),
}


@pytest.mark.parametrize("name", COLOURS)
def test_a_colour_that_breaks_the_rule_fails_naming_it(tmp_path: Path, name: str) -> None:
    text, said = COLOURS[name]
    root = games_project(tmp_path)
    write(drawing_file(root), text)

    fails = found(root, svg_drawings.COLOUR)

    assert fails and all(each["severity"] == "error" for each in fails)
    assert any(said in each["message"] for each in fails)


def test_black_white_and_greys_may_stand_unnamed(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    greys = '<g fill="black" stroke="#eee" color="rgb(9,9,9)"/><g fill="none" stroke="silver"/>'
    mixed = '<g fill="color-mix(in oklab, var(--sea) 40%, white)"/>'
    write(drawing_file(root), drawn_with(greys + mixed))
    assert found(root, svg_drawings.COLOUR) == []


def two_drawings(root: Path, second: str) -> None:
    """The cover made to show a second drawing, `second`, beside its first."""
    games = version_folder(root, "games", "1.0.0")
    parts = {
        "scene": image("lantern.svg", width="=:width"),
        "badge": image("badge.svg", width="=:width / 4"),
    }
    write(games / "components" / "cover.yaml", yaml_text(top(parts)))
    write(games / "pictures" / "badge.svg", second)


def test_two_drawings_of_one_component_share_a_name_at_one_value_and_fail_at_two(
    tmp_path: Path,
) -> None:
    root = games_project(tmp_path)
    two_drawings(root, LANTERN)
    assert found(root, svg_drawings.COLOUR) == []

    two_drawings(root, LANTERN.replace(SEA, "#1a5fb4"))

    fails = the_one(root, svg_drawings.COLOUR)
    assert fails["severity"] == "error"
    assert fails["location"].endswith("components/cover.yaml#parts.badge.image.file")
    assert "`sea` as `#1a5fb4`" in fails["message"] and SEA in fails["message"]


def test_a_name_the_component_declares_as_its_own_token_too_fails(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    cover = {
        **components()["cover"],
        "tokens": {"sea": {"type": "color", "default": "{accent}"}},
    }
    path = version_folder(root, "games", "1.0.0") / "components" / "cover.yaml"
    write(path, yaml_text(cover))

    fails = the_one(root, svg_drawings.COLOUR)

    assert "declares under `tokens` too" in fails["message"]


def test_a_release_refuses_a_version_whose_drawing_breaks_a_rule(tmp_path: Path) -> None:
    """The release checks each drawing the version holds, one no component names among them
    (DEC-014 point 1)."""
    root = games_project(tmp_path)
    write(drawing_file(root).with_name("spare.svg"), drawn_with("<script>1</script>"))

    refused = run_main(release, "games", cwd=root)

    assert refused.returncode == 1
    assert "`spare.svg` holds a script" in refused.stdout + refused.stderr
    drawing_file(root).with_name("spare.svg").unlink()
    released = run_main(release, "games", cwd=root)
    assert released.returncode == 0, released.stdout + released.stderr


def test_a_released_versions_drawing_asks_its_releaser_for_attention(tmp_path: Path) -> None:
    root = games_project(tmp_path)
    write(drawing_file(root), drawn_with('<g fill="#14788b"/>'))
    list_games(root, released=True)

    asks = the_one(root, svg_drawings.COLOUR)

    assert (asks["location"], asks["severity"]) == (DRAWING, "warning")


def test_a_stable_components_drawing_keeps_its_colours_names_through_a_minor(
    tmp_path: Path,
) -> None:
    """Each name goes into the code written from a brand, so a stable component promises it as it
    promises its own tokens (DEC-035 point 6)."""
    root = games_project(tmp_path)
    first = version_folder(root, "games", "1.0.0")
    cover = {**components()["cover"], "status": "stable"}
    write(first / "components" / "cover.yaml", yaml_text(cover))
    done = run_main(release, "games", cwd=root)
    assert done.returncode == 0, done.stdout + done.stderr
    second = first.parent / "1.1.0"
    shutil.copytree(first, second, ignore=shutil.ignore_patterns("__pycache__"))
    library = second / "library.yaml"
    text = library.read_text(encoding="utf-8").replace("version: 1.0.0", "version: 1.1.0")
    write(library, text)
    write(second / "pictures" / "lantern.svg", LANTERN.replace("glow", "flame"))
    listed = root / "visual" / "libraries" / "libraries.yaml"
    libraries = YAML(typ="safe").load(listed.read_text(encoding="utf-8"))
    libraries["libraries"]["games"]["versions"]["1.1.0"] = {"released": False}
    write(listed, yaml_text(libraries))

    refused = run_main(release, "games", cwd=root)

    said = refused.stdout + refused.stderr
    assert refused.returncode == 1, said
    assert "token `component.games.cover.glow`" in said and "is removed" in said


@pytest.mark.parametrize(("writer", "out"), [("css", "brand.css"), ("dtcg", "brand.resolver.json")])
def test_written_code_holds_each_colour_at_the_brands_value_or_the_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writer: str, out: str
) -> None:
    root = games_project(tmp_path)
    importable(monkeypatch, *writers)
    versions = {"foundations": "1.0.0", "games": "1.0.0", "harbour": "1.0.0"}
    declared = bound("code", writer=writer, form=1, brand="harbour", lock=versions, out=out)
    write(root / "visual" / "code" / "web.yaml", yaml_text(declared))

    shown = run_main(write_code, "web", cwd=root)

    assert shown.returncode == 0, shown.stdout + shown.stderr
    if writer == "css":
        text = (root / out).read_text(encoding="utf-8")
        assert "--component--games--cover--sea: #0969da" in text  # the brand's, its accent
        assert f"--component--games--card--sea: {SEA}" in text  # the file's
        return
    [defaults] = (root / "brand").glob("**/defaults*.json")
    held = json.loads(defaults.read_text(encoding="utf-8"))
    assert "games" in held.get("component", {})
    tokens = held["component"]["games"]
    held = tokens["card"]["sea"]["$value"]
    assert [round(each * 255) for each in held["components"]] == [0x14, 0x78, 0x8A]
