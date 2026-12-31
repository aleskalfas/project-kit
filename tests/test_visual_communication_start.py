"""`pkit visual start <place>` (visual-communication DEC-084 points 1, 3, 4 and 6): a library of
a kind started under an owner, the owners that are new made with it. A library of each kind
starts under a top owner and under a nested owner, and the location then passes the check; a
brand names the base the folders give it; each refusal writes nothing; a brand started above a
brand that stays rewrites that brand's base where it has no released version, and refuses where
it has one, unless the person switches it on purpose. Each test runs the command in this
process, on a location the shipped `add` brought the foundations and the neutral brand into."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import every_file, released_entry
from tests.visual_communication_project import project, write_list

script, add, check = load("visual-communication", "start.py", "add.py", "check.py")

LIBRARIES = "visual/libraries"


def located(tmp_path: Path) -> Path:
    """A project whose location holds the foundations and the neutral brand, at their places
    under `standard`."""
    root = project(tmp_path)
    for library in ("foundations", "neutral"):
        added = run_main(add, library, cwd=root)
        assert added.returncode == 0, added.stderr
    return root


def start(root: Path, *args: str) -> Any:
    return run_main(script, *args, cwd=root)


def started(root: Path, place: str, *args: str) -> Any:
    """A start at `place` that writes the library's first version there."""
    ran = start(root, place, *args)
    assert ran.returncode == 0, ran.stderr
    assert (root / LIBRARIES / place / "1.0.0" / "library.yaml").is_file(), ran.stdout
    return ran


def library_file(root: Path, place: str, version: str = "1.0.0") -> dict[str, Any]:
    path = root / LIBRARIES / place / version / "library.yaml"
    return dict(YAML(typ="safe").load(path.read_text(encoding="utf-8")))


def base_of(root: Path, place: str, version: str = "1.0.0") -> dict[str, Any] | None:
    """The base the version at `place` names in its `library.yaml`, or None."""
    entries = library_file(root, place, version)["builds-on"]
    return next((dict(each) for each in entries if each.get("base")), None)


def listed(root: Path) -> dict[str, Any]:
    path = root / LIBRARIES / "libraries.yaml"
    return dict(YAML(typ="safe").load(path.read_text(encoding="utf-8"))["libraries"])


def released(root: Path, name: str, place: str, version: str = "1.0.0") -> None:
    """The version at `place` listed released, with its fingerprint as it lies."""
    libraries = listed(root)
    folder = root / LIBRARIES / place / version
    libraries[name]["versions"][version] = released_entry(folder, name)
    write_list(root, libraries)


def passes(root: Path) -> None:
    ran = run_main(check, cwd=root)
    assert ran.returncode == 0, ran.stdout


# --- a library of each kind ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("place", "kind"),
    [
        pytest.param("acme/brand", "brand", id="brand-top"),
        pytest.param("acme/parts", "components", id="parts-top"),
        pytest.param("acme/notation", "notation", id="notation-top"),
        pytest.param("boardgame/chess/brand", "brand", id="brand-nested"),
        pytest.param("boardgame/chess/parts", "components", id="parts-nested"),
        pytest.param("boardgame/chess/notation", "notation", id="notation-nested"),
    ],
)
def test_a_library_of_each_kind_starts_under_an_owner_and_the_location_then_passes_the_check(
    tmp_path: Path, place: str, kind: str
) -> None:
    root = located(tmp_path)
    ran = started(root, place)
    name = place.replace("/", "-")
    library = library_file(root, place)
    assert (library["name"], library["version"], library["kind"]) == (name, "1.0.0", kind)
    assert {"name": "foundations", "major": 1} in library["builds-on"]
    assert listed(root)[name] == {
        "source": {"kind": "project"},
        "versions": {"1.0.0": {"released": False}},
    }
    assert f"started `{name}@1.0.0` (at `{place}`), not released" in ran.stdout
    passes(root)


def test_the_name_proposed_from_the_place_gives_way_to_one_the_person_gives(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/chess/parts", "--name", "chess-pieces")
    assert library_file(root, "boardgame/chess/parts")["name"] == "chess-pieces"
    assert "chess-pieces" in listed(root)
    passes(root)


# --- a brand's base -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "place",
    [
        pytest.param("boardgame/chess/brand", id="its-parent-owner-s"),
        pytest.param("boardgame/chess/openings/brand", id="past-an-owner-with-none"),
    ],
)
def test_a_nested_brand_names_the_nearest_brand_above_it_as_its_base(
    tmp_path: Path, place: str
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    ran = started(root, place)
    assert base_of(root, place) == {"name": "boardgame-brand", "major": 1, "base": True}
    assert "builds on `boardgame-brand` (at `boardgame/brand`), major 1" in ran.stdout
    passes(root)


@pytest.mark.parametrize(
    ("place", "other"),
    [
        pytest.param("acme/brand", "plain/brand", id="a-top-owner"),
        pytest.param("puzzles/sudoku/brand", "puzzles/chess/brand", id="nested"),
    ],
)
def test_the_topmost_brand_of_a_chain_names_the_standard_brand_or_none_on_request(
    tmp_path: Path, place: str, other: str
) -> None:
    root = located(tmp_path)
    started(root, place)
    assert base_of(root, place) == {"name": "neutral", "major": 1, "base": True}
    ran = started(root, other, "--no-base")
    assert base_of(root, other) is None
    assert "it builds on no brand, as asked" in ran.stdout
    assert "every shared role but a picture role and a shadow role" in ran.stdout


def test_no_base_is_refused_for_a_brand_with_a_brand_above_it(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "boardgame/brand")
    before = every_file(root)
    ran = start(root, "boardgame/chess/brand", "--no-base")
    assert ran.returncode == 1
    assert "only the topmost brand of a chain builds on none" in ran.stderr
    assert every_file(root) == before


# --- refusals -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("place", "said"),
    [
        pytest.param("piece/parts", "the owner `piece`, a reserved word", id="piece"),
        pytest.param("acme/parts/brand", "the owner `parts`, a reserved word", id="a-kind-word"),
        pytest.param("standard/parts", "lies under `standard`", id="standard"),
        pytest.param("acme/standard/brand", "lies under `standard`", id="standard-below"),
        pytest.param("acme/foundations", "which only `standard` holds", id="foundations"),
        pytest.param("acme", "is no library's place", id="no-kind-word"),
    ],
)
def test_a_place_no_project_library_takes_is_refused_and_nothing_is_written(
    tmp_path: Path, place: str, said: str
) -> None:
    root = located(tmp_path)
    before = every_file(root)
    ran = start(root, place)
    assert ran.returncode == 1
    assert said in ran.stderr
    assert every_file(root) == before


def test_a_second_library_of_a_kind_in_an_owner_is_refused(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "acme/parts")
    before = every_file(root)
    ran = start(root, "acme/parts", "--name", "acme-more")
    assert ran.returncode == 1
    assert "`acme/parts` holds `acme-parts` (at `acme/parts`) already" in ran.stderr
    assert every_file(root) == before


@pytest.mark.parametrize("name", ["acme-parts", "neutral", "starter"])
def test_a_name_another_library_takes_is_refused(tmp_path: Path, name: str) -> None:
    root = located(tmp_path)
    started(root, "acme/parts")
    before = every_file(root)
    ran = start(root, "acme/notation", "--name", name)
    assert ran.returncode == 1
    assert f"the name `{name}` is taken" in ran.stderr
    assert every_file(root) == before


def test_a_brand_whose_base_the_location_lacks_is_refused_naming_how_to_bring_it(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    added = run_main(add, "foundations", cwd=root)
    assert added.returncode == 0, added.stderr
    before = every_file(root)
    ran = start(root, "acme/brand")
    assert ran.returncode == 1
    assert "`pkit visual add standard/brand`" in ran.stderr
    assert every_file(root) == before


# --- a brand that stays -------------------------------------------------------------------------


def test_a_start_rewrites_the_base_of_an_unreleased_brand_that_stays_in_its_diff(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/chess/brand")
    assert base_of(root, "boardgame/chess/brand") == {"name": "neutral", "major": 1, "base": True}
    ran = started(root, "boardgame/brand")
    chess = {"name": "boardgame-brand", "major": 1, "base": True}
    assert base_of(root, "boardgame/chess/brand") == chess
    assert "rewrote the base of `boardgame-chess-brand@1.0.0`" in ran.stdout
    passes(root)


def test_a_start_that_would_change_a_released_brand_s_base_is_refused_naming_the_switch(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/chess/brand")
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    before = every_file(root)
    ran = start(root, "boardgame/brand")
    assert ran.returncode == 1
    assert "`boardgame-chess-brand` (at `boardgame/chess/brand`) has a released version" in (
        ran.stderr
    )
    assert "`--switch boardgame/chess/brand`" in ran.stderr
    assert every_file(root) == before


def test_switched_on_purpose_a_released_brand_starts_its_next_major_on_the_new_base(
    tmp_path: Path,
) -> None:
    root = located(tmp_path)
    started(root, "boardgame/chess/brand")
    released(root, "boardgame-chess-brand", "boardgame/chess/brand")
    first = every_file(root / LIBRARIES / "boardgame/chess/brand/1.0.0")
    ran = started(root, "boardgame/brand", "--switch", "boardgame-chess-brand")
    assert every_file(root / LIBRARIES / "boardgame/chess/brand/1.0.0") == first
    assert library_file(root, "boardgame/chess/brand", "2.0.0")["version"] == "2.0.0"
    chess = {"name": "boardgame-brand", "major": 1, "base": True}
    assert base_of(root, "boardgame/chess/brand", "2.0.0") == chess
    versions = listed(root)["boardgame-chess-brand"]["versions"]
    assert versions["2.0.0"] == {"released": False}
    assert versions["1.0.0"]["released"] is True
    assert "started `boardgame-chess-brand@2.0.0` (at `boardgame/chess/brand`)" in ran.stdout
    passes(root)


def test_a_switch_that_names_a_brand_the_start_leaves_alone_is_refused(tmp_path: Path) -> None:
    root = located(tmp_path)
    started(root, "acme/brand")
    before = every_file(root)
    ran = start(root, "boardgame/brand", "--switch", "acme/brand")
    assert ran.returncode == 1
    assert "whose base the folders give does not change" in ran.stderr
    assert every_file(root) == before
