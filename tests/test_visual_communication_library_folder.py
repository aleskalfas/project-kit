"""`pkit visual check` against the library folder's layout by owner and kind (visual-communication
DEC-084 points 1 to 4 and 6): each thing off the layout that the project corrects fails, a
fault inside a released version asks for attention instead, a nested brand is held to the base
the folders give it, and what a run of the migration left asks a person for attention (point
7). Each test runs the check's command in this process, on a location written for it."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import released_entry
from tests.visual_communication_project import (
    REPO,
    bound,
    held_versions,
    project,
    write,
    write_list,
    yaml_text,
)

check, place_libraries = load("visual-communication", "check.py", "place-libraries.py")

TOP = "visual/libraries"

#: The labels of the layout's findings, and of what the migration leaves.
LAYOUT = {
    "library-stray",
    "owner-name",
    "library-second",
    "library-foundations",
    "library-standard",
    "library-loose",
    "library-kind",
    "component-kind-word",
    "base-place",
    "version-unlisted",
    "library-unplaced",
    "library-both",
    "library-emptied",
}


def library(
    root: Path,
    at: str,
    name: str,
    version: str = "1.0.0",
    *,
    kind: str = "components",
    base: str | None = None,
) -> Path:
    """A version of `name` written from its fields in the folder `at` of the library folder, a
    brand building on `base` where one is given. Returns its version folder."""
    builds_on = [{"name": base, "major": 1, "base": True}] if base else []
    data = bound(
        "library",
        name=name,
        version=version,
        kind=kind,
        **{"needs-release": "0.1.0", "builds-on": builds_on},
    )
    folder = root / TOP / at / version
    write(folder / "library.yaml", yaml_text(data))
    return folder


def listed(root: Path, *, released: tuple[str, ...] = ()) -> None:
    """The list naming each library the folder holds a version of, from the source `project`,
    each of `released` (`<name>@<version>`) released as it lies, every other not released."""
    entries: dict[str, Any] = {}
    for name, version, folder in held_versions(root):
        versions = entries.setdefault(name, {"source": {"kind": "project"}, "versions": {}})
        given = released_entry(folder, name) if f"{name}@{version}" in released else None
        versions["versions"][version] = given or {"released": False}
    write_list(root, entries)


def laid_out(tmp_path: Path) -> Path:
    """A location whose libraries fit the layout: a platform's brand and parts, a game nested
    under it with a brand on the platform's, a game with no brand above it on `standard/brand`,
    and an owner whose brand builds on none."""
    root = project(tmp_path)
    library(root, "boardgame/brand", "boardgame-brand", kind="brand")
    library(root, "boardgame/parts", "boardgame-parts")
    library(root, "boardgame/chess/brand", "chess-brand", kind="brand", base="boardgame-brand")
    library(root, "boardgame/chess/parts", "chess-parts")
    library(root, "puzzles/sudoku/brand", "sudoku-brand", kind="brand", base="neutral")
    library(root, "acme/brand", "acme-brand", kind="brand")
    library(root, "acme/notation", "acme-notation", kind="notation")
    listed(root)
    return root


def found(root: Path) -> list[tuple[str, str, str]]:
    """Each finding of the layout's the check reports: its label, severity and location."""
    ran = run_main(check, "--json", cwd=root)
    assert ran.returncode == 0, ran.stderr
    return [
        (each["label"], each["severity"], each["location"])
        for each in json.loads(ran.stdout)["findings"]
        if each["label"] in LAYOUT
    ]


def messages(root: Path, label: str) -> list[str]:
    ran = run_main(check, "--json", cwd=root)
    return [
        each["message"] for each in json.loads(ran.stdout)["findings"] if each["label"] == label
    ]


# --- a location that fits -----------------------------------------------------------------------


def test_a_location_whose_libraries_fit_the_layout_has_no_finding_of_it(tmp_path: Path) -> None:
    assert found(laid_out(tmp_path)) == []


def test_project_kits_own_location_fits_the_layout() -> None:
    assert found(REPO) == []


# --- each thing off the layout fails ------------------------------------------------------------


@pytest.mark.parametrize(
    ("stray", "folder"),
    [
        pytest.param("misc/notes/readme.md", "misc", id="at-the-top"),
        pytest.param("acme/drafts/readme.md", "acme/drafts", id="in-an-owner"),
        pytest.param("acme/games/1.0.0/library.yaml", "acme/games", id="a-version-not-at-a-place"),
    ],
)
def test_a_folder_neither_a_kind_word_nor_an_owner_fails(
    tmp_path: Path, stray: str, folder: str
) -> None:
    root = laid_out(tmp_path)
    write(root / TOP / stray, "name: x\n")
    assert ("library-stray", "error", f"{TOP}/{folder}") in found(root)


@pytest.mark.parametrize(
    ("at", "owner"),
    [
        pytest.param("acme/piece/parts", "acme/piece", id="piece"),
        pytest.param("acme/standard/parts", "acme/standard", id="standard-below-the-top"),
        pytest.param("parts/acme/parts", "parts", id="a-kind-word-at-the-top"),
        pytest.param("acme_co/parts", "acme_co", id="no-name"),
    ],
)
def test_an_owner_named_with_a_reserved_word_fails(tmp_path: Path, at: str, owner: str) -> None:
    root = laid_out(tmp_path)
    library(root, at, "extra")
    listed(root)
    assert ("owner-name", "error", f"{TOP}/{owner}") in found(root)


def test_a_second_library_of_one_kind_in_an_owner_fails(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    library(root, "boardgame/parts", "dice-parts", "2.0.0")
    listed(root)
    assert ("library-second", "error", f"{TOP}/boardgame/parts") in found(root)
    [said] = messages(root, "library-second")
    assert "`boardgame-parts`, `dice-parts`" in said


def test_foundations_outside_standard_fail(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    library(root, "acme/foundations", "acme-foundations")
    listed(root)
    assert ("library-foundations", "error", f"{TOP}/acme/foundations") in found(root)
    [said] = messages(root, "library-foundations")
    assert "`acme-foundations` (at `acme/foundations`)" in said


@pytest.mark.parametrize(
    ("at", "name", "kind", "where"),
    [
        pytest.param("standard/parts", "charts", "components", "standard/parts", id="a-library"),
        pytest.param("standard/notation", "flows", "notation", "standard/notation", id="a-kind"),
        pytest.param("standard/acme/brand", "acme", "brand", "standard/acme", id="an-owner"),
    ],
)
def test_anything_but_a_shipped_library_under_standard_fails(
    tmp_path: Path, at: str, name: str, kind: str, where: str
) -> None:
    root = laid_out(tmp_path)
    library(root, at, name, kind=kind)
    listed(root)
    assert ("library-standard", "error", f"{TOP}/{where}") in found(root)
    if where == at:
        [said] = messages(root, "library-standard")
        assert f"`{name}` (at `{where}`)" in said


def test_a_library_whose_file_declares_another_kind_than_its_word_fails(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    library(root, "puzzles/parts", "puzzle-parts", kind="notation")
    listed(root)
    location = f"{TOP}/puzzles/parts/1.0.0/library.yaml#kind"
    assert ("library-kind", "error", location) in found(root)


@pytest.mark.parametrize(
    "loose",
    [
        pytest.param("readme.md", id="in-the-library-folder"),
        pytest.param("acme/readme.md", id="in-an-owner"),
        pytest.param("acme/brand/readme.md", id="in-a-library"),
        pytest.param("acme/brand/drafts/tokens.json", id="in-a-folder-of-a-library"),
    ],
)
def test_a_file_outside_a_versions_folder_fails(tmp_path: Path, loose: str) -> None:
    root = laid_out(tmp_path)
    write(root / TOP / loose, "{}\n")
    shown = loose if not loose.endswith("tokens.json") else "acme/brand/drafts"
    assert ("library-loose", "error", f"{TOP}/{shown}") in found(root)
    if shown.startswith("acme/brand/"):
        [said] = messages(root, "library-loose")
        assert "of `acme-brand` (at `acme/brand`)" in said


def test_a_version_the_list_does_not_name_fails(tmp_path: Path) -> None:
    """Pinned: the list's own check, which the layout keeps."""
    root = laid_out(tmp_path)
    library(root, "acme/brand", "acme-brand", "1.1.0", kind="brand")
    labels = found(root)
    assert ("version-unlisted", "error", f"{TOP}/libraries.yaml#libraries.acme-brand.versions") in (
        labels
    )


def test_a_component_named_with_a_kind_word_fails(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    folder = root / TOP / "boardgame/parts/1.0.0"
    write(folder / "components" / "brand.yaml", "{}\n")
    listed(root)
    location = f"{TOP}/boardgame/parts/1.0.0/components/brand.yaml"
    assert ("component-kind-word", "error", location) in found(root)


# --- a brand's base -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("at", "base"),
    [
        pytest.param("boardgame/chess/brand", "neutral", id="nested-naming-standard"),
        pytest.param("boardgame/chess/brand", None, id="nested-naming-none"),
        pytest.param("boardgame/chess/brand", "acme-brand", id="nested-naming-another-owners"),
        pytest.param("puzzles/sudoku/brand", "acme-brand", id="nested-with-none-above"),
        pytest.param("acme/brand", "boardgame-brand", id="top-naming-another-top"),
    ],
)
def test_a_brand_whose_base_the_folders_do_not_give_fails(
    tmp_path: Path, at: str, base: str | None
) -> None:
    root = laid_out(tmp_path)
    name = {"boardgame/chess/brand": "chess-brand", "puzzles/sudoku/brand": "sudoku-brand"}
    library(root, at, name.get(at, "acme-brand"), kind="brand", base=base)
    listed(root)
    assert ("base-place", "error", f"{TOP}/{at}/1.0.0/library.yaml#builds-on") in found(root)


@pytest.mark.parametrize("base", ["neutral", None])
def test_a_nested_brand_with_no_brand_above_it_builds_on_standard_brand_or_none(
    tmp_path: Path, base: str | None
) -> None:
    root = laid_out(tmp_path)
    library(root, "puzzles/sudoku/brand", "sudoku-brand", kind="brand", base=base)
    listed(root)
    assert found(root) == []


def test_a_released_brand_is_held_to_the_base_it_was_released_with(tmp_path: Path) -> None:
    """Its newer version, not yet released, is held to the base the folders give."""
    root = laid_out(tmp_path)
    library(root, "boardgame/chess/brand", "chess-brand", kind="brand", base="neutral")
    library(root, "boardgame/chess/brand", "chess-brand", "2.0.0", kind="brand", base="neutral")
    listed(root, released=("chess-brand@1.0.0",))
    newer = f"{TOP}/boardgame/chess/brand/2.0.0/library.yaml#builds-on"
    assert found(root) == [("base-place", "error", newer)]
    [said] = messages(root, "base-place")
    assert "`chess-brand@2.0.0` (at `boardgame/chess/brand`)" in said
    assert "the folders give it `boardgame-brand` (at `boardgame/brand`)" in said


# --- a fault inside a released version ----------------------------------------------------------


def test_a_fault_inside_a_released_version_asks_for_attention_and_never_fails(
    tmp_path: Path,
) -> None:
    root = laid_out(tmp_path)
    folder = library(root, "puzzles/parts", "puzzle-parts", kind="notation")
    write(folder / "components" / "parts.yaml", "{}\n")
    listed(root, released=("puzzle-parts@1.0.0",))
    at = f"{TOP}/puzzles/parts/1.0.0"
    assert sorted(found(root)) == [
        ("component-kind-word", "warning", f"{at}/components/parts.yaml"),
        ("library-kind", "warning", f"{at}/library.yaml#kind"),
    ]
    [said] = messages(root, "library-kind")
    assert "`puzzle-parts@1.0.0` (at `puzzles/parts`)" in said
    releaser = (
        "the releaser of `puzzle-parts` (at `puzzles/parts`), who corrects it in a new release"
    )
    assert releaser in said


# --- what a run of the migration leaves ---------------------------------------------------------


def flat(root: Path, name: str, version: str = "1.0.0", **fields: Any) -> Path:
    """A version of `name` at the flat place of the earlier layout."""
    return library(root, name, name, version, **fields)


def placed(root: Path) -> None:
    """A run of `pkit visual place-libraries` over the location."""
    ran = run_main(place_libraries, cwd=root)
    assert ran.returncode == 0, ran.stderr


def test_a_folder_the_migration_could_not_place_asks_for_attention(tmp_path: Path) -> None:
    """Pinned: the check's `library-unplaced`, which a folder the migration leaves takes."""
    root = laid_out(tmp_path)
    flat(root, "piece")
    listed(root)
    placed(root)
    assert found(root) == [("library-unplaced", "warning", f"{TOP}/piece/1.0.0")]


def test_a_version_at_both_places_asks_for_attention(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    shutil.copytree(
        root / TOP / "acme/brand/1.0.0",
        root / TOP / "acme-brand/1.0.0",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    listed(root)
    placed(root)
    assert (root / TOP / "acme-brand/1.0.0/library.yaml").is_file()
    assert found(root) == [("library-both", "warning", f"{TOP}/acme-brand/1.0.0")]
    [said] = messages(root, "library-both")
    assert "`acme-brand@1.0.0` (at `acme/brand`)" in said


def test_a_top_folder_the_migration_emptied_asks_for_attention(tmp_path: Path) -> None:
    root = laid_out(tmp_path)
    flat(root, "edition", kind="brand", base="acme-brand")
    listed(root)
    placed(root)
    assert (root / TOP / "acme/edition/brand/1.0.0/library.yaml").is_file()
    assert found(root) == [("library-emptied", "warning", f"{TOP}/edition")]
