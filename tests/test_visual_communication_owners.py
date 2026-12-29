"""`pkit visual owners` (visual-communication DEC-084 point 6): the location's owners as a tree.
Every owner is listed, nested ones under their parents, an owner that holds owners alone among
them, each with its libraries' places, names and versions and, for a brand, its base, with the
versions that name each base where they name more than one. Each test runs the command in this
process, on a location `add` and `start` laid out."""

from __future__ import annotations

from pathlib import Path

from tests.in_process import load, run_main
from tests.test_visual_communication_start import located, released, started
from tests.visual_communication_project import project

(script,) = load("visual-communication", "owners.py")


def test_the_tree_lists_every_owner_nested_under_its_parent_with_its_libraries(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/chess/brand")
    started(root, "boardgame/chess/parts")
    started(root, "puzzles/sudoku/notation")
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    started(root, "boardgame/brand", "--switch", "boardgame/chess/brand")
    ran = run_main(script, cwd=root)
    assert ran.returncode == 0, ran.stderr
    neutral = "`neutral` (at `standard/brand`), major 1"
    platform = "`boardgame-brand` (at `boardgame/brand`), major 1"
    assert ran.stdout.splitlines() == [
        "visual/libraries",
        "  boardgame",
        f"    brand: `boardgame-brand` (at `boardgame/brand`): 1.0.0 not released; builds on "
        f"{neutral}",
        "    chess",
        "      brand: `boardgame-chess-brand` (at `boardgame/chess/brand`): 2.0.0 not released, "
        f"1.0.0 released; builds on {platform}, in 2.0.0; on {neutral}, in 1.0.0",
        "      parts: `boardgame-chess-parts` (at `boardgame/chess/parts`): 1.0.0 not released",
        "  puzzles",
        "    sudoku",
        "      notation: `puzzles-sudoku-notation` (at `puzzles/sudoku/notation`): 1.0.0 not "
        "released",
        "  standard",
        "    foundations: `foundations` (at `standard/foundations`): 1.1.0 released",
        "    brand: `neutral` (at `standard/brand`): 1.0.0 released; builds on no brand",
    ]


def test_with_no_visual_work_it_says_so(tmp_path: Path) -> None:
    ran = run_main(script, cwd=project(tmp_path))
    assert ran.returncode == 0, ran.stderr
    assert ran.stdout.startswith("No visual work:")
