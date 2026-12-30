"""A brand's house style, `house-style.yaml` in the brand's folder, beside its version folders
(visual-communication DEC-096 points 1 and 3). `pkit visual check` takes it there alone, under
`standard` too, fails one that names no schema, and asks for attention on a wish whose piece the
location does not hold. A component of that name is a component still. And each command that
changes the library folder leaves the file alone, or carries it with the brand it moves. Each
test runs the commands in this process, on a location written for it."""

from __future__ import annotations

import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from project_kit import data_validate
from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import (
    PIECE,
    drawing_project,
    list_drawing_libraries,
)
from tests.test_visual_communication_prune import newer
from tests.test_visual_communication_start import LIBRARIES, listed, located, passes, started
from tests.visual_communication_project import SCHEMAS, bound, importable, write, yaml_text

check, add, move, place_libraries, prune, release, before_after, svg = load(
    "visual-communication",
    "check.py",
    "add.py",
    "move.py",
    "place-libraries.py",
    "prune.py",
    "release.py",
    "before-after.py",
    "plugins.svg",
)

FILE = "house-style.yaml"

#: The folder of the drawing project's brand, which its piece draws in.
BRAND_FOLDER = f"{LIBRARIES}/test-brand/brand"

#: What a house style says: the finish, a wish of the brand and one of the drawing project's
#: piece, and the way of drawing.
SAID: dict[str, Any] = {
    "finish": "quiet",
    "wishes": [
        {"words": "no shiny plastic"},
        {"words": "make it dark, like night", "said-of": "the first page", "piece": PIECE},
    ],
    "way-of-drawing": "Light falls from the top left. Corners are round.",
}


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderer stands in for the import a command makes when it draws."""
    importable(monkeypatch, svg)
    yield


def style_in(folder: Path, **changed: Any) -> Path:
    """A house style in `folder`, bound to its schema, `changed` in place of what it says."""
    return write(folder / FILE, yaml_text(bound("house-style", **{**SAID, **changed})))


def drawing(tmp_path: Path) -> Path:
    """The drawing project, its libraries released, so only a house style brings a finding on
    one."""
    root = drawing_project(tmp_path, picture=False)
    list_drawing_libraries(root, released=True)
    return root


def found(root: Path) -> list[dict[str, str]]:
    ran = run_main(check, "--json", cwd=root)
    assert ran.returncode == 0, ran.stderr
    return json.loads(ran.stdout)["findings"]


def on_styles(root: Path) -> list[tuple[str, str, str]]:
    """Each finding of the check on a file named as a house style, or on what holds one: its
    label, severity and location."""
    return [
        (each["label"], each["severity"], each["location"])
        for each in found(root)
        if FILE in each["location"] or each["label"] in {"library-loose", "library-stray"}
    ]


def done(script: Any, root: Path, *args: str) -> Any:
    ran = run_main(script, *args, cwd=root)
    assert ran.returncode == 0, ran.stderr
    return ran


# --- where it lies ------------------------------------------------------------------------------


def test_a_brands_house_style_brings_no_finding_and_the_brand_draws_as_without_it(
    tmp_path: Path,
) -> None:
    root = drawing(tmp_path)
    without = found(root)
    style_in(root / BRAND_FOLDER)
    assert found(root) == without


def test_the_neutral_brand_takes_the_projects_house_style(tmp_path: Path) -> None:
    root = located(tmp_path)
    style_in(root / LIBRARIES / "standard/brand", wishes=[])
    assert on_styles(root) == []


@pytest.mark.parametrize(
    "place",
    [
        pytest.param("visual", id="in-the-location"),
        pytest.param(LIBRARIES, id="in-the-library-folder"),
        pytest.param(f"{LIBRARIES}/test-brand", id="in-an-owner"),
        pytest.param(f"{LIBRARIES}/tests/parts", id="in-a-component-library"),
        pytest.param(f"{LIBRARIES}/acme/brand", id="where-no-brand-is-started"),
        pytest.param(f"visual/pieces/{PIECE}", id="in-a-piece"),
    ],
)
def test_a_house_style_in_no_brands_folder_fails(tmp_path: Path, place: str) -> None:
    root = drawing(tmp_path)
    style_in(root / place)
    assert on_styles(root) == [("house-style-place", "error", f"{place}/{FILE}")]


def test_a_house_style_in_a_version_not_yet_released_fails(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    style_in(root / BRAND_FOLDER / "1.0.0")
    location = f"{BRAND_FOLDER}/1.0.0/{FILE}"
    assert on_styles(root) == [("house-style-place", "error", location)]


def test_a_component_of_that_name_is_a_component(tmp_path: Path) -> None:
    """Its missing binding is found as a component's, and no house style is read there."""
    root = drawing_project(tmp_path, picture=False)
    path = f"visual/pieces/{PIECE}/components/{FILE}"
    write(root / path, yaml_text({"about": "A card."}))
    labels = {label for label, _, location in on_styles(root) if location.startswith(path)}
    assert "binding" in labels
    assert "house-style-place" not in labels


# --- what it holds ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(SAID, id="no-schema"),
        pytest.param({**bound("brand-brief"), **SAID}, id="another-schema"),
    ],
)
def test_a_house_style_that_names_no_schema_or_another_fails(
    tmp_path: Path, data: dict[str, Any]
) -> None:
    root = drawing(tmp_path)
    write(root / BRAND_FOLDER / FILE, yaml_text(data))
    assert on_styles(root) == [("binding", "error", f"{BRAND_FOLDER}/{FILE}")]


def test_a_wish_whose_piece_the_location_does_not_hold_asks_for_attention(tmp_path: Path) -> None:
    root = drawing(tmp_path)
    wishes = [*SAID["wishes"], {"words": "bigger title", "piece": "game-box"}]
    style_in(root / BRAND_FOLDER, wishes=wishes)
    [finding] = [each for each in found(root) if FILE in each["location"]]
    assert (finding["label"], finding["severity"]) == ("wish-piece", "warning")
    assert finding["location"] == f"{BRAND_FOLDER}/{FILE}#wishes#3"
    assert "`game-box`" in finding["message"]


def test_the_cores_data_validation_refuses_a_finish_of_no_known_word(tmp_path: Path) -> None:
    root = drawing(tmp_path)
    shutil.copytree(
        SCHEMAS,
        root / ".pkit" / "capabilities" / "visual-communication" / "schemas",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    assert data_validate.validate_data_file(style_in(root / BRAND_FOLDER), root) == []
    path = style_in(root / BRAND_FOLDER, finish="glossy")
    assert any("glossy" in issue.message for issue in data_validate.validate_data_file(path, root))


# --- the commands that change the library folder ------------------------------------------------


@pytest.mark.parametrize(
    ("source", "target"),
    [
        pytest.param("boardgame/brand", "games/brand", id="the-brand"),
        pytest.param("boardgame", "platforms/boardgame", id="its-owner"),
    ],
)
def test_a_move_carries_the_house_style_with_its_brand(
    tmp_path: Path, source: str, target: str
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    held = style_in(root / LIBRARIES / "boardgame/brand", wishes=[]).read_bytes()

    done(move, root, source, target)

    brand = target if target.endswith("brand") else f"{target}/brand"
    assert (root / LIBRARIES / brand / FILE).read_bytes() == held
    assert not (root / LIBRARIES / "boardgame").exists()
    passes(root)


def test_a_release_leaves_the_house_style_out_and_a_later_wish_changes_no_version(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "acme/brand")
    folder = root / LIBRARIES / "acme/brand"
    held = style_in(folder, wishes=[]).read_bytes()

    done(release, root, "acme-brand")

    assert listed(root)["acme-brand"]["versions"]["1.0.0"]["released"] is True
    assert (folder / FILE).read_bytes() == held
    assert not (folder / "1.0.0" / FILE).exists()
    style_in(folder, wishes=[{"words": "less shine"}])
    labels = {each["label"] for each in found(root)}
    assert "library-changed" not in labels
    assert on_styles(root) == []


def test_a_start_an_add_and_a_placement_leave_each_house_style_as_it_lies(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    paths = [
        style_in(root / LIBRARIES / place, wishes=[])
        for place in ("standard/brand", "boardgame/brand")
    ]
    held = [path.read_bytes() for path in paths]

    started(root, "boardgame/parts")
    started(root, "boardgame/chess/brand")
    done(add, root, "neutral")
    done(place_libraries, root)

    assert [path.read_bytes() for path in paths] == held
    passes(root)


def test_a_prune_leaves_the_house_style_beside_the_versions_that_stay(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    newer(root, "1.1.0")
    path = style_in(root / BRAND_FOLDER)
    held = path.read_bytes()

    done(prune, root, "--yes")

    assert path.read_bytes() == held
    assert on_styles(root) == []


def test_a_look_ahead_draws_with_a_house_style_beside_the_brand(tmp_path: Path) -> None:
    root = drawing(tmp_path)
    newer(root, "1.1.0")
    asked = (PIECE, "--ahead", "tests@1.1.0")
    without = done(before_after, root, *asked).stdout
    path = style_in(root / BRAND_FOLDER)
    held = path.read_bytes()
    assert done(before_after, root, *asked).stdout == without
    assert path.read_bytes() == held
