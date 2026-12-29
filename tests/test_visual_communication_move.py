"""`pkit visual move <source> <target>` (visual-communication DEC-084 points 3, 4 and 6): a
library, or an owner with all it holds, moved to another place, keeping every name. A library
and a nested owner move, and the location then passes the check; nothing a name keeps changes,
and each piece draws as before; the places pieces give the moved libraries are rewritten, as a
diff shown before it is written, and references by name stay; a brand moved keeps a released
base and takes the folders' where it is not released; a brand that stays is rewritten, refused
or switched on purpose; an owner folder the move empties is removed; and each refusal writes
nothing. Each test runs the command in this process."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import (
    PIECE,
    PIECE_FOLDER,
    content,
    drawing_project,
    every_file,
    write_content,
)
from tests.test_visual_communication_start import (
    LIBRARIES,
    base_of,
    library_file,
    located,
    passes,
    released,
    started,
)
from tests.visual_communication_project import importable, write_piece

script, render, svg, seam = load(
    "visual-communication", "move.py", "render.py", "plugins.svg", "plugins.seam"
)

#: Where a render keeps the drawing project's previews, local to the clone.
PREVIEWS = f".pkit/capabilities/visual-communication/project/local/previews/{PIECE}"


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderer stands in for the import a render makes."""
    importable(monkeypatch, svg)
    yield
    seam.unregister("svg")


def move(root: Path, *args: str) -> Any:
    return run_main(script, *args, cwd=root)


def moved(root: Path, *args: str) -> Any:
    ran = move(root, *args)
    assert ran.returncode == 0, ran.stderr
    return ran


def tree(root: Path) -> dict[str, bytes]:
    """Every file of the location, as it lies."""
    return every_file(root / "visual")


# --- a library and an owner move ----------------------------------------------------------------


def test_a_library_moves_keeping_its_name_and_its_emptied_owner_goes(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "acme/parts")
    version = every_file(root / LIBRARIES / "acme/parts/1.0.0")
    listed = (root / LIBRARIES / "libraries.yaml").read_bytes()

    ran = moved(root, "acme/parts", "games/acme/parts")

    assert every_file(root / LIBRARIES / "games/acme/parts/1.0.0") == version
    assert not (root / LIBRARIES / "acme").exists()
    assert (root / LIBRARIES / "libraries.yaml").read_bytes() == listed
    assert "moved `acme-parts` (at `acme/parts`) to `games/acme/parts`" in ran.stdout
    assert "removed visual/libraries/acme/, which the move left empty" in ran.stdout
    passes(root)


def test_an_owner_folder_that_still_holds_anything_stays(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "acme/parts")
    started(root, "acme/notation")

    moved(root, "acme/parts", "games/parts")

    assert (root / LIBRARIES / "acme/notation/1.0.0/library.yaml").is_file()
    assert not (root / LIBRARIES / "acme/parts").exists()
    passes(root)


def test_a_nested_owner_moves_with_all_it_holds(tmp_path: Path) -> None:
    root = located(tmp_path)
    for place in ("boardgame/brand", "boardgame/chess/brand", "boardgame/chess/parts"):
        started(root, place)
    parts = every_file(root / LIBRARIES / "boardgame/chess/parts")
    listed = (root / LIBRARIES / "libraries.yaml").read_bytes()

    moved(root, "boardgame/chess", "games/chess")

    assert every_file(root / LIBRARIES / "games/chess/parts") == parts
    assert not (root / LIBRARIES / "boardgame/chess").exists()
    assert (root / LIBRARIES / "boardgame/brand/1.0.0/library.yaml").is_file()
    assert (root / LIBRARIES / "libraries.yaml").read_bytes() == listed
    assert base_of(root, "games/chess/brand") == {"name": "neutral", "major": 1, "base": True}
    passes(root)


def test_an_owner_moved_whole_keeps_its_chain_of_bases(tmp_path: Path) -> None:
    root = located(tmp_path)
    for place in ("boardgame/brand", "boardgame/chess/brand"):
        started(root, place)
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    held = every_file(root / LIBRARIES / "boardgame")

    moved(root, "boardgame", "platforms/boardgame")

    assert every_file(root / LIBRARIES / "platforms/boardgame") == held
    chess = {"name": "boardgame-brand", "major": 1, "base": True}
    assert base_of(root, "platforms/boardgame/chess/brand") == chess
    passes(root)


# --- the pieces ---------------------------------------------------------------------------------


def piece_by_place(tmp_path: Path, **fields: Any) -> Path:
    """The drawing project, its body placed from the `tests` library by its place, its top and
    brand by their names."""
    root = drawing_project(tmp_path, picture=False, lock=None, **fields)
    write_content(root, body={"use": "tests/parts/steps", "steps": content()["body"]["steps"][:2]})
    return root


def previews(root: Path) -> dict[str, bytes]:
    return every_file(root / PREVIEWS)


def test_a_piece_s_places_are_rewritten_as_a_diff_shown_first_and_it_draws_as_before(
    tmp_path: Path,
) -> None:
    root = piece_by_place(tmp_path)
    drawn = run_main(render, PIECE, cwd=root)
    assert drawn.returncode == 0, drawn.stderr
    before, drawing = tree(root), previews(root)

    shown = moved(root, "tests/parts", "acme/parts", "--dry-run")
    assert tree(root) == before
    lines = shown.stdout.splitlines()
    assert any(each.startswith("-") and each.endswith("use: tests/parts/steps") for each in lines)
    assert any(each.startswith("+") and each.endswith("use: acme/parts/steps") for each in lines)

    ran = moved(root, "tests/parts", "acme/parts")

    assert ran.stdout.index("use: acme/parts/steps") < ran.stdout.index("moved `tests`")
    after = tree(root)
    content_file = f"pieces/{PIECE}/content.en.yaml"
    text = after[content_file].decode("utf-8")
    assert text == before[content_file].decode("utf-8").replace(
        "use: tests/parts/steps", "use: acme/parts/steps"
    )
    relocated = {
        path.replace("libraries/acme/parts/", "libraries/tests/parts/"): data
        for path, data in after.items()
        if path != content_file
    }
    assert relocated == {path: data for path, data in before.items() if path != content_file}
    rendered = run_main(render, PIECE, cwd=root)
    assert rendered.returncode == 0, rendered.stderr
    piece_file = f"pieces/{PIECE}/piece.yaml"
    assert tree(root)[piece_file] == before[piece_file]
    assert previews(root) == drawing


def test_a_piece_s_brand_and_top_by_place_are_rewritten_and_names_stay(tmp_path: Path) -> None:
    root = piece_by_place(tmp_path, top="foundations/figure", brand="test-brand/brand")
    piece = root / PIECE_FOLDER / "piece.yaml"

    moved(root, "test-brand/brand", "acme/brand")

    text = piece.read_text(encoding="utf-8")
    assert "brand: acme/brand" in text
    assert "top: foundations/figure" in text
    assert "use: tests/parts/steps" in (root / PIECE_FOLDER / "content.en.yaml").read_text(
        encoding="utf-8"
    )


def test_a_library_a_final_piece_names_by_its_place_is_refused_naming_the_piece(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False, state="final")
    write_content(root, body={"use": "tests/parts/steps", "steps": content()["body"]["steps"][:2]})
    before = every_file(root)

    ran = move(root, "tests/parts", "acme/parts")

    assert ran.returncode == 1
    assert f"`{PIECE}` (its state says so)" in ran.stderr
    assert every_file(root) == before


# --- the bases ----------------------------------------------------------------------------------


def test_a_moved_released_brand_whose_base_would_change_is_refused_with_the_reason(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    started(root, "acme/brand")
    released(root, "acme-brand", "acme/brand")
    before = every_file(root)

    ran = move(root, "acme/brand", "boardgame/acme/brand")

    assert ran.returncode == 1
    assert "`acme-brand@1.0.0` (at `acme/brand`) is released on `neutral`" in ran.stderr
    assert "a released brand keeps the base it was released with" in ran.stderr
    assert every_file(root) == before


def test_a_moved_unreleased_brand_has_its_base_rewritten_in_the_diff(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    started(root, "acme/brand")

    ran = moved(root, "acme/brand", "boardgame/acme/brand")

    assert (root / LIBRARIES / "boardgame/acme/brand/1.0.0/library.yaml").is_file()
    chess = {"name": "boardgame-brand", "major": 1, "base": True}
    assert base_of(root, "boardgame/acme/brand") == chess
    assert "+b/visual/libraries/boardgame/acme/brand/1.0.0/library.yaml" in ran.stdout.replace(
        "+++ ", "+"
    )
    assert "rewrote the base of `acme-brand@1.0.0` (at `boardgame/acme/brand`)" in ran.stdout
    passes(root)


def test_a_move_rewrites_the_base_of_an_unreleased_brand_that_stays(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    started(root, "boardgame/chess/brand")

    ran = moved(root, "boardgame/brand", "platform/brand")

    assert base_of(root, "boardgame/chess/brand") == {"name": "neutral", "major": 1, "base": True}
    assert "rewrote the base of `boardgame-chess-brand@1.0.0`" in ran.stdout
    assert "+b/visual/libraries/boardgame/chess/brand/1.0.0/library.yaml" in ran.stdout.replace(
        "+++ ", "+"
    )
    passes(root)


def test_a_move_that_would_change_a_released_staying_brand_s_base_is_refused_naming_the_switch(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    started(root, "boardgame/chess/brand")
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    before = every_file(root)

    ran = move(root, "boardgame/brand", "platform/brand")

    assert ran.returncode == 1
    assert "`boardgame-chess-brand` (at `boardgame/chess/brand`) has a released version" in (
        ran.stderr
    )
    assert "`--switch boardgame/chess/brand`" in ran.stderr
    assert every_file(root) == before


def test_switched_on_purpose_a_released_staying_brand_starts_its_next_major_on_the_new_base(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    started(root, "boardgame/chess/brand")
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    first = every_file(root / LIBRARIES / "boardgame/chess/brand/1.0.0")

    moved(root, "boardgame/brand", "platform/brand", "--switch", "boardgame/chess/brand")

    assert every_file(root / LIBRARIES / "boardgame/chess/brand/1.0.0") == first
    assert (root / LIBRARIES / "boardgame/chess/brand/2.0.0/library.yaml").is_file()
    assert library_file(root, "boardgame/chess/brand", "2.0.0")["version"] == "2.0.0"
    neutral = {"name": "neutral", "major": 1, "base": True}
    assert base_of(root, "boardgame/chess/brand", "2.0.0") == neutral
    passes(root)


# --- refusals -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "target", "said"),
    [
        pytest.param("acme/parts", "other/parts", "holds `other-parts`", id="target-held"),
        pytest.param("acme/parts", "piece/parts", "the owner `piece`, a reserved word", id="piece"),
        pytest.param(
            "acme/parts", "games/brand/parts", "the owner `brand`, a reserved word", id="kind-word"
        ),
        pytest.param("acme", "games/notation", "the owner `notation`, a reserved word", id="owner"),
        pytest.param("acme/parts", "standard/parts", "lies under `standard`", id="standard"),
        pytest.param("acme", "standard/acme", "lies under `standard`", id="owner-standard"),
        pytest.param("standard/brand", "acme/brand", "the capability ships", id="shipped"),
        pytest.param("standard", "acme", "the capability ships", id="shipped-owner"),
        pytest.param("acme", "acme/inner", "into one of its own owners", id="into-itself"),
        pytest.param("acme/parts", "acme/notation", "a library keeps its kind word", id="kind"),
        pytest.param("nobody/parts", "acme/notation", "holds no library", id="no-library"),
    ],
)
def test_a_refused_move_writes_nothing_and_says_why(
    tmp_path: Path, source: str, target: str, said: str
) -> None:
    root = located(tmp_path)
    started(root, "acme/parts")
    started(root, "other/parts")
    before = every_file(root)

    ran = move(root, source, target)

    assert ran.returncode == 1
    assert said in ran.stderr
    assert every_file(root) == before


def test_a_piece_s_reference_by_name_keeps_its_bytes(tmp_path: Path) -> None:
    root = piece_by_place(tmp_path)
    write_piece(root, "other", top="tests/steps", brand="test-brand", languages=["en"])
    other = (root / "visual/pieces/other/piece.yaml").read_bytes()

    moved(root, "tests/parts", "acme/parts")

    assert (root / LIBRARIES / "acme/parts/1.0.0/library.yaml").is_file()
    assert (root / "visual/pieces/other/piece.yaml").read_bytes() == other
