"""`pkit visual place-libraries`, and the capability's migration that runs it (visual-communication
DEC-084 point 7): each library folder of the earlier layout, `libraries/<name>/<version>/`,
moved whole to its place, a brand's base first, writing no byte of a library, piece, lock or
list; a folder it cannot place left where it lies, with why; a run cut short finished by the
next, and a second run changing nothing. Run in this process (`tests/in_process.py`); the last
test runs the migration's script in an adopter's repository."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import PIECE, drawing_project
from tests.visual_communication_project import (
    CAPABILITY,
    RELEASED_FOUNDATIONS,
    TEST_BRAND,
    bound,
    project,
    write,
    write_list,
    yaml_text,
)

placing, script = load("visual-communication", "placing", "place-libraries.py")

TOP = "visual/libraries"
MIGRATION = CAPABILITY / "migrations" / "0.5.0" / "002-libraries-by-owner-and-kind.sh"


def library(
    root: Path,
    name: str,
    version: str = "1.0.0",
    *,
    kind: str = "components",
    base: str | None = None,
) -> Path:
    """A version of `name` written from its fields at the flat place of the earlier layout, a
    brand building on `base` where one is given."""
    builds_on = [{"name": base, "major": 1, "base": True}] if base else []
    data = bound(
        "library",
        name=name,
        version=version,
        kind=kind,
        **{"needs-release": "0.1.0", "builds-on": builds_on},
    )
    return write(root / TOP / name / version / "library.yaml", yaml_text(data))


def listed(root: Path, *projects: str, shipped: tuple[str, ...] = ()) -> None:
    """The list naming each of `projects` from the source `project` and each of `shipped` from
    the source `shipped`, with each version the flat place holds of it."""

    def versions(name: str) -> dict[str, Any]:
        folder = root / TOP / name
        found = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
        return {version: {"released": False} for version in found}

    write_list(
        root,
        {
            **{
                name: {"source": {"kind": "project"}, "versions": versions(name)}
                for name in projects
            },
            **{
                name: {"source": {"kind": "shipped"}, "versions": versions(name)}
                for name in shipped
            },
        },
    )


def tree(folder: Path) -> dict[str, bytes]:
    """Every file under `folder`, relative to it, with its bytes."""
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def contents(root: Path) -> dict[bytes, int]:
    """How many files under the library folder and the pieces hold each run of bytes: what a
    run that only moves folders leaves as it found it."""
    counted: dict[bytes, int] = {}
    for top in ("visual/libraries", "visual/pieces"):
        for data in tree(root / top).values():
            counted[data] = counted.get(data, 0) + 1
    return counted


def run(root: Path) -> subprocess.CompletedProcess[str]:
    return run_main(script, cwd=root)


def plan(root: Path) -> Any:
    return placing.plan(root, "visual")


def left_why(planned: Any) -> dict[str, str]:
    return {each.folder: each.why for each in planned.left}


# --- what it moves ------------------------------------------------------------------------------


def test_each_library_moves_to_its_place_and_no_byte_is_written(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    flat = root / TOP
    # Lay the drawing project out in the earlier layout, as a location before this version.
    for name, place in (
        ("foundations", "standard/foundations"),
        ("test-brand", "test-brand/brand"),
        ("tests", "tests/parts"),
    ):
        shutil.move(flat / place / "1.0.0", flat / name / "1.0.0")
    for empty in ("standard/foundations", "standard", "test-brand/brand", "tests/parts"):
        (flat / empty).rmdir()
    before = contents(root)
    piece = (root / "visual" / "pieces" / PIECE / "piece.yaml").read_bytes()

    ran = run(root)

    assert ran.returncode == 0, ran.stderr
    assert ran.stdout.splitlines() == [
        f"moved {TOP}/foundations/1.0.0 to {TOP}/standard/foundations/1.0.0",
        f"moved {TOP}/test-brand/1.0.0 to {TOP}/test-brand/brand/1.0.0",
        f"moved {TOP}/tests/1.0.0 to {TOP}/tests/parts/1.0.0",
    ]
    assert contents(root) == before
    assert tree(flat / "standard" / "foundations" / "1.0.0") == tree(RELEASED_FOUNDATIONS)
    assert tree(flat / "test-brand" / "brand" / "1.0.0") == tree(TEST_BRAND)
    assert (root / "visual" / "pieces" / PIECE / "piece.yaml").read_bytes() == piece


def test_a_second_run_changes_nothing(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "charts")
    library(root, "acme", kind="brand")
    library(root, "flows", kind="notation")
    listed(root, "acme", "charts", "flows")
    assert run(root).returncode == 0
    after = tree(root)

    again = run(root)

    assert again.returncode == 0
    assert again.stdout.splitlines() == [script.NOTHING]
    assert tree(root) == after
    assert sorted(
        path.parent.relative_to(root / TOP).as_posix()
        for path in (root / TOP).rglob("library.yaml")
    ) == [
        "acme/brand/1.0.0",
        "charts/parts/1.0.0",
        "flows/notation/1.0.0",
    ]


def test_a_run_cut_short_is_finished_by_the_next(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = project(tmp_path)
    for version in ("1.0.0", "1.1.0", "2.0.0"):
        library(root, "charts", version)
    listed(root, "charts")
    renamed = os.rename
    moves = []

    def failing(source: Any, target: Any) -> None:
        if moves:
            raise OSError(28, "No space left on device", str(source))
        moves.append(source)
        renamed(source, target)

    monkeypatch.setattr(placing.os, "rename", failing)
    cut = run(root)
    monkeypatch.setattr(placing.os, "rename", renamed)

    assert cut.returncode == 1
    assert "No space left on device" in cut.stderr
    assert (root / TOP / "charts" / "parts" / "1.0.0" / "library.yaml").is_file()
    assert (root / TOP / "charts" / "1.1.0" / "library.yaml").is_file()

    ran = run(root)

    assert ran.returncode == 0, ran.stderr
    assert ran.stdout.splitlines() == [
        f"moved {TOP}/charts/1.1.0 to {TOP}/charts/parts/1.1.0",
        f"moved {TOP}/charts/2.0.0 to {TOP}/charts/parts/2.0.0",
    ]
    assert run(root).stdout.splitlines() == [script.NOTHING]


def test_a_chain_of_bases_moves_base_first_under_each_bases_owner(tmp_path: Path) -> None:
    """Named so that name order is not base order: `zeta` the top, `mid` on it, `alpha` on
    `mid`."""
    root = project(tmp_path)
    library(root, "zeta", kind="brand", base="neutral")
    library(root, "mid", kind="brand", base="zeta")
    library(root, "alpha", kind="brand", base="mid")
    listed(root, "alpha", "mid", "zeta")

    planned = plan(root)

    assert [(move.name, move.target) for move in planned.moves] == [
        ("zeta", f"{TOP}/zeta/brand/1.0.0"),
        ("mid", f"{TOP}/zeta/mid/brand/1.0.0"),
        ("alpha", f"{TOP}/zeta/mid/alpha/brand/1.0.0"),
    ]
    assert planned.left == ()


def test_a_brand_whose_base_lies_at_its_place_already_goes_under_its_owner(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    library(root, "acme", kind="brand")
    library(root, "winter", kind="brand", base="acme")
    listed(root, "acme", "winter")
    write(
        root / TOP / "acme" / "brand" / "1.0.0" / "library.yaml",
        (root / TOP / "acme" / "1.0.0" / "library.yaml").read_text(),
    )
    shutil.rmtree(root / TOP / "acme" / "1.0.0")

    assert [move.target for move in plan(root).moves] == [f"{TOP}/acme/winter/brand/1.0.0"]


# --- what it leaves where it lies ---------------------------------------------------------------


def test_a_reserved_name_is_left_and_every_brand_built_on_it(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "parts")
    library(root, "notation", kind="brand")
    library(root, "acme", kind="brand", base="notation")
    library(root, "winter", kind="brand", base="acme")
    library(root, "charts")
    listed(root, "acme", "charts", "notation", "parts", "winter")
    before = tree(root / TOP)

    ran = run(root)

    assert ran.returncode == 0, ran.stderr
    assert f"moved {TOP}/charts/1.0.0 to {TOP}/charts/parts/1.0.0" in ran.stdout
    said = [line for line in ran.stdout.splitlines() if line.startswith("left ")]
    assert said == [
        f"left {TOP}/acme where it lies: its base `notation` is left where it lies: "
        f"`notation` is a reserved word, which no owner takes: move it by hand",
        f"left {TOP}/notation where it lies: "
        f"`notation` is a reserved word, which no owner takes: move it by hand",
        f"left {TOP}/parts where it lies: "
        f"`parts` is a reserved word, which no owner takes: move it by hand",
        f"left {TOP}/winter where it lies: its base `acme` is left where it lies: its base "
        f"`notation` is left where it lies: `notation` is a reserved word, which no owner "
        f"takes: move it by hand",
    ]
    for name in ("acme", "notation", "parts", "winter"):
        assert tree(root / TOP / name) == {
            key[len(name) + 1 :]: value
            for key, value in before.items()
            if key.startswith(f"{name}/")
        }


def test_a_brand_whose_versions_name_different_bases_is_left(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "acme", kind="brand")
    library(root, "winter", "1.0.0", kind="brand", base="acme")
    library(root, "winter", "2.0.0", kind="brand", base="neutral")
    listed(root, "acme", "winter")

    planned = plan(root)

    assert [move.target for move in planned.moves] == [f"{TOP}/acme/brand/1.0.0"]
    assert left_why(planned) == {
        f"{TOP}/winter": "its versions name different bases: `acme`, `neutral`"
    }


def test_a_brand_whose_base_the_location_lacks_is_left(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "winter", kind="brand", base="gone")
    listed(root, "winter")

    assert left_why(plan(root)) == {f"{TOP}/winter": "its base `gone` is not in the location"}
    assert (root / TOP / "winter" / "1.0.0" / "library.yaml").is_file()


def test_a_shipped_library_the_capability_no_longer_ships_is_left(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "retired")
    shutil.copytree(
        RELEASED_FOUNDATIONS,
        root / TOP / "foundations" / "1.0.0",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    listed(root, shipped=("foundations", "retired"))

    planned = plan(root)

    assert [move.target for move in planned.moves] == [f"{TOP}/standard/foundations/1.0.0"]
    assert left_why(planned) == {
        f"{TOP}/retired": "the installed capability no longer ships `retired`"
    }


def test_a_version_found_both_at_the_top_and_at_its_place_is_left_at_both(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    library(root, "charts", "1.0.0")
    library(root, "charts", "1.1.0")
    listed(root, "charts")
    placed = root / TOP / "charts" / "parts" / "1.0.0"
    shutil.copytree(
        root / TOP / "charts" / "1.0.0", placed, ignore=shutil.ignore_patterns("__pycache__")
    )

    ran = run(root)

    assert ran.stdout.splitlines() == [
        f"moved {TOP}/charts/1.1.0 to {TOP}/charts/parts/1.1.0",
        f"left {TOP}/charts/1.0.0 where it lies: `{TOP}/charts/parts/1.0.0` holds this "
        f"version too: keep one of them",
    ]
    assert (root / TOP / "charts" / "1.0.0" / "library.yaml").is_file()
    assert (placed / "library.yaml").is_file()


def test_a_folder_the_list_does_not_name_gives_no_sign(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "charts")
    listed(root)
    before = tree(root)

    ran = run(root)

    assert ran.stdout.splitlines() == [script.NOTHING]
    assert tree(root) == before


# --- the migration ------------------------------------------------------------------------------


def stand_in_pkit(folder: Path) -> dict[str, str]:
    """A `pkit` first on PATH that runs `pkit visual place-libraries` as the tree's script under
    this interpreter, and refuses anything else, so the migration reaches no network."""
    folder.mkdir(parents=True, exist_ok=True)
    pkit = folder / "pkit"
    pkit.write_text(
        '#!/bin/sh\n[ "$1 $2" = "visual place-libraries" ] || exit 2\n'
        f'exec "{sys.executable}" "{CAPABILITY / "scripts" / "place-libraries.py"}"\n',
        encoding="utf-8",
    )
    pkit.chmod(0o755)
    return {"PATH": f"{folder}{os.pathsep}/usr/bin{os.pathsep}/bin"}


@pytest.mark.process(
    "the migration's own test: its script runs as the upgrade runs it, a shell that calls `pkit "
    "visual place-libraries` as a process of its own, from the project's root"
)
def test_the_migration_moves_a_projects_libraries_and_a_second_run_changes_nothing(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    library(root, "charts")
    library(root, "acme", kind="brand")
    listed(root, "acme", "charts")
    env = {**stand_in_pkit(tmp_path / "bin"), "ROOT": str(root)}

    first = subprocess.run(["bash", str(MIGRATION)], env=env, capture_output=True, text=True)

    assert first.returncode == 0, first.stderr
    assert first.stdout.splitlines() == [
        f"  moved {TOP}/acme/1.0.0 to {TOP}/acme/brand/1.0.0",
        f"  moved {TOP}/charts/1.0.0 to {TOP}/charts/parts/1.0.0",
    ]
    after = tree(root)
    second = subprocess.run(["bash", str(MIGRATION)], env=env, capture_output=True, text=True)
    assert second.returncode == 0, second.stderr
    assert second.stdout.splitlines() == [f"  {script.NOTHING}"]
    assert tree(root) == after


@pytest.mark.process(
    "the migration's own test: its script runs as the upgrade runs it, a shell, and stops the "
    "upgrade on the move the command could not make"
)
def test_the_migration_stops_on_a_move_that_fails(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "charts")
    listed(root, "charts")
    (root / TOP / "charts" / "parts").write_text("a file where the place's folder goes\n")
    env = {**stand_in_pkit(tmp_path / "bin"), "ROOT": str(root)}

    ran = subprocess.run(["bash", str(MIGRATION)], env=env, capture_output=True, text=True)

    assert ran.returncode == 1
    assert "error:" in ran.stderr
    assert (root / TOP / "charts" / "1.0.0" / "library.yaml").is_file()


@pytest.mark.process(
    "the migration's own test: its script runs as the upgrade runs it, a shell, where no `pkit` "
    "answers"
)
def test_the_migration_warns_and_changes_nothing_with_no_pkit(tmp_path: Path) -> None:
    root = project(tmp_path)
    library(root, "charts")
    listed(root, "charts")
    before = tree(root)
    env = {"PATH": "/usr/bin:/bin", "ROOT": str(root)}

    ran = subprocess.run(["bash", str(MIGRATION)], env=env, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert "no library folder moved: no pkit on PATH" in ran.stdout
    assert tree(root) == before
