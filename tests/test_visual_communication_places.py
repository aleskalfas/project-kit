"""A location's libraries by owner and kind (visual-communication DEC-084 points 1 to 3 and 5):
the one module that owns every library path, the base the folders give a brand, how the
location's versions are read at their places, and every command that reads a library leaving
a version at the flat place of the earlier layout unread, named in a finding, never drawn.
Run in this process, the SVG renderer standing in for the import a run makes when it draws."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import (
    LOCK,
    PIECE,
    PIECE_FOLDER,
    TESTS,
    drawing_project,
)
from tests.visual_communication_project import (
    CAPABILITY,
    add_library,
    bound,
    held_versions,
    importable,
    project,
    version_folder,
    write,
    write_list,
    yaml_text,
)

(
    places,
    libraries,
    shipped,
    full_read,
    reading,
    svg,
    render,
    check,
    look,
    export,
    release,
    prune,
    add,
    upgrade,
    outdated,
    before_after,
    mark_final,
    write_code,
    draft,
    new,
    produce,
) = load(
    "visual-communication",
    "places",
    "libraries",
    "shipped",
    "full_read",
    "reading",
    "plugins.svg",
    "render.py",
    "check.py",
    "look.py",
    "export.py",
    "release.py",
    "prune.py",
    "add.py",
    "upgrade.py",
    "outdated.py",
    "before-after.py",
    "mark-final.py",
    "write-code.py",
    "draft.py",
    "new.py",
    "produce.py",
)

Place = places.Place
STANDARD_BRAND = places.STANDARD_BRAND

#: The release the tests read a location's versions as installed under.
RELEASE = (9, 0, 0)

#: A version of the `tests` library left at the flat place of the earlier layout, newer than
#: the one the drawing project holds at its place, so a command that read it would take it.
FLAT = "visual/libraries/tests/1.1.0"


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderer stands in for the import a run makes when it draws."""
    importable(monkeypatch, svg)
    yield


def brand(*owners: str) -> Any:
    return Place(owners, places.BRAND)


# --- the layout ---------------------------------------------------------------------------------


def test_a_path_lies_at_the_place_its_owners_and_first_kind_word_give() -> None:
    lies = places.lies(["boardgame", "chess", "brand", "1.0.0", "tokens", "base.tokens.json"])
    assert lies == places.Lies(brand("boardgame", "chess"), "1.0.0", ("tokens", "base.tokens.json"))
    assert str(lies.place) == "boardgame/chess/brand"
    assert lies.place.kind == "brand"
    assert places.lies(["standard", "parts", "1.0.0", "library.yaml"]).place.kind == "components"


@pytest.mark.parametrize(
    "parts",
    [
        pytest.param(["starter", "1.0.0", "library.yaml"], id="the-earlier-layout"),
        pytest.param(["parts", "1.0.0", "library.yaml"], id="a-kind-word-first"),
        pytest.param(["piece", "parts", "1.0.0", "library.yaml"], id="an-owner-named-piece"),
        pytest.param(["acme", "standard", "brand", "1.0.0"], id="standard-under-an-owner"),
        pytest.param(["acme", "brand"], id="no-version-folder"),
    ],
)
def test_a_path_with_no_owner_before_its_kind_word_or_a_reserved_owner_lies_at_no_place(
    parts: list[str],
) -> None:
    assert places.lies(parts) is None


def test_a_place_is_parsed_from_its_owners_and_kind_word() -> None:
    assert Place.parse("standard/parts") == Place(("standard",), "parts")
    assert Place.parse("boardgame/chess/brand") == brand("boardgame", "chess")
    assert Place.parse("acme") is None
    assert Place.parse("acme/brand/parts") is None
    assert Place.parse("acme/standard/brand") is None
    assert (
        places.version_path("visual", brand("acme"), "1.0.0") == "visual/libraries/acme/brand/1.0.0"
    )


def test_the_reserved_words_are_the_kind_words_piece_and_standard() -> None:
    assert set(places.RESERVED) == {
        "foundations",
        "brand",
        "notation",
        "parts",
        "piece",
        "standard",
    }


def test_a_nested_brand_takes_the_nearest_brand_above_it_as_its_folder_given_base() -> None:
    held = [brand("boardgame"), brand("boardgame", "chess")]
    assert places.folder_bases(brand("boardgame", "chess", "blitz"), held) == (
        brand("boardgame", "chess"),
    )
    assert places.folder_bases(brand("boardgame", "go", "small"), held) == (brand("boardgame"),)


@pytest.mark.parametrize(
    "owners",
    [
        pytest.param(("acme",), id="top-owner"),
        pytest.param(("boardgame", "chess"), id="nested-once"),
        pytest.param(("boardgame", "chess", "blitz"), id="nested-twice"),
    ],
)
def test_the_topmost_brand_of_a_chain_at_any_depth_builds_on_standard_brand_or_none(
    owners: tuple[str, ...],
) -> None:
    """A brand under a nested owner with no brand above it is the top of its chain."""
    held = [brand("acme"), brand(*owners), STANDARD_BRAND]
    assert places.folder_bases(brand(*owners), held) == (STANDARD_BRAND, None)


def test_the_capabilitys_own_brand_builds_on_none() -> None:
    assert places.folder_bases(STANDARD_BRAND, [STANDARD_BRAND]) == (None,)


def test_a_kind_word_is_the_one_a_library_of_its_kind_lies_under() -> None:
    assert places.word_of("components", "foundations") == "foundations"
    assert places.word_of("components", "starter") == "parts"
    assert places.word_of("brand", "acme") == "brand"
    assert places.word_of("notation", "flows") == "notation"


# --- the location's versions, read at their places ----------------------------------------------


def held(root: Path) -> Any:
    return libraries.Held(root, "visual", RELEASE)


def flat_library(root: Path, name: str, version: str, **fields: Any) -> Path:
    """A version of `name` written from its fields at the flat place of the earlier layout."""
    folder = root / "visual" / "libraries" / name / version
    library = bound(
        "library",
        name=name,
        version=version,
        kind="components",
        **{"needs-release": "0.1.0", "builds-on": []},
        **fields,
    )
    write(folder / "library.yaml", yaml_text(library))
    return folder


def listed(*versions: str, **more: Any) -> dict[str, Any]:
    return {
        "source": {"kind": "project"},
        "versions": {version: {"released": False} for version in versions},
        **more,
    }


def test_a_version_is_the_library_its_file_names_at_its_place(tmp_path: Path) -> None:
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    add_library(root, "acme", "2.0.0", kind="brand")
    found = held(root)
    assert found.names() == ["acme", "charts"]
    assert found.place("charts") == Place(("charts",), "parts")
    assert found.where("acme", "2.0.0") == "visual/libraries/acme/brand/2.0.0"
    assert found.holding("visual/libraries/charts/parts/1.0.0/library.yaml") == (
        "charts",
        libraries.Version.parse("1.0.0"),
    )


def test_a_version_at_the_flat_place_is_read_by_none_and_named_in_a_finding(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    flat_library(root, "charts", "1.1.0")
    write_list(root, {"charts": listed("1.0.0", "1.1.0")})
    found = held(root)
    assert found.versions("charts") == [libraries.Version.parse("1.0.0")]
    [unplaced] = [each for each in found.findings() if each.code == "library-unplaced"]
    assert unplaced.file == "visual/libraries/charts/1.1.0"
    assert (unplaced.level, unplaced.who) == ("attention", "the project")
    assert "charts@1.1.0" in unplaced.message
    assert "pkit visual place-libraries" in unplaced.fix
    assert "version-missing" not in [each.code for each in found.findings()]
    assert libraries.unplaced_said(found) == [
        f"attention: visual/libraries/charts/1.1.0: {unplaced.message} — {unplaced.fix}"
    ]


def test_a_library_at_two_places_is_read_at_the_first_and_named(tmp_path: Path) -> None:
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    folder = root / "visual" / "libraries" / "acme" / "parts" / "2.0.0"
    shutil.copytree(
        version_folder(root, "charts", "1.0.0"),
        folder,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    library = reading.read_yaml(folder / "library.yaml")
    write(folder / "library.yaml", yaml_text({**library, "version": "2.0.0"}))
    found = held(root)
    assert found.place("charts") == Place(("acme",), "parts")
    assert found.versions("charts") == [libraries.Version.parse("2.0.0")]
    [twice] = [each for each in found.unplaced_findings() if each.code == "library-twice"]
    assert "`acme/parts`, `charts/parts`" in twice.message


def test_a_version_whose_file_names_no_library_is_its_places(tmp_path: Path) -> None:
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    write(version_folder(root, "charts", "1.1.0") / "library.yaml", "name: [")
    found = held(root)
    assert found.versions("charts") == [
        libraries.Version.parse("1.1.0"),
        libraries.Version.parse("1.0.0"),
    ]
    assert found.unplaced_findings() == []


def test_a_place_whose_versions_name_two_libraries_is_its_last_owners(tmp_path: Path) -> None:
    """A version that names another library than the place's is a fault of its file."""
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    stray = add_library(root, "charts", "1.1.0")
    write(stray / "library.yaml", (stray / "library.yaml").read_text().replace("charts", "maps"))
    found = held(root)
    assert found.names() == ["charts"]
    assert found.file_fault("charts", libraries.Version.parse("1.1.0")) == (
        "its `library.yaml` says maps@1.1.0, but it lies in the folder of `charts@1.1.0` (at "
        "`charts/parts`)"
    )


def test_a_place_whose_versions_name_libraries_none_of_its_owner_is_named(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    for name, version in (("maps", "1.0.0"), ("plots", "1.1.0")):
        folder = add_library(root, name, version)
        shutil.move(folder, root / "visual" / "libraries" / "charts" / "parts" / version)
    found = held(root)
    assert found.names() == []
    assert [each.code for each in found.unplaced_findings()] == ["library-unreadable"] * 2


# --- the libraries the capability ships ---------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "at"),
    [
        ("foundations", "standard/foundations"),
        ("neutral", "standard/brand"),
        ("starter", "standard/parts"),
    ],
)
def test_each_shipped_librarys_record_names_its_place_under_standard(name: str, at: str) -> None:
    [library] = [each for each in shipped.read(CAPABILITY) if each.name == name]
    assert library.problems() == []
    assert str(library.place) == at
    data = reading.read_yaml(library.record)
    assert full_read.shape_findings(library.record, "libraries", "", CAPABILITY) == []
    assert data["libraries"][name]["place"] == at


def shipped_foundations(tmp_path: Path, place: object) -> Any:
    """A capability's folder that ships the foundations, their record naming `place`, or no
    place where it is None."""
    folder = tmp_path / "capability"
    shutil.copytree(
        CAPABILITY / "libraries" / "foundations",
        folder / "libraries" / "foundations",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copytree(
        CAPABILITY / "releases" / "foundations",
        folder / "releases" / "foundations",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    record = folder / "releases" / "foundations" / "releases.yaml"
    data = reading.read_yaml(record)
    if place is None:
        del data["libraries"]["foundations"]["place"]
    else:
        data["libraries"]["foundations"]["place"] = place
    write(record, yaml_text(data))
    [library] = shipped.read(folder)
    return library


def test_a_record_that_names_no_place_takes_its_first_releases(tmp_path: Path) -> None:
    library = shipped_foundations(tmp_path, None)
    assert library.problems() == []
    assert library.project_place() == Place(("standard",), "foundations")


@pytest.mark.parametrize("place", ["acme/foundations", "standard"])
def test_a_record_that_names_a_place_not_under_standard_is_a_problem(
    tmp_path: Path, place: str
) -> None:
    library = shipped_foundations(tmp_path, place)
    assert library.problems() == [
        "releases/foundations/releases.yaml names a place of `foundations` that is not under "
        "`standard`, such as `standard/parts`"
    ]


def test_the_schema_refuses_a_place_that_is_not_one(tmp_path: Path) -> None:
    library = shipped_foundations(tmp_path, "standard")
    found = full_read.shape_findings(library.record, "libraries", "", tmp_path / "capability")
    assert [each.code for each in found] == ["schema-refused"]


def test_add_copies_a_shipped_library_to_the_place_its_record_names(tmp_path: Path) -> None:
    root = project(tmp_path)
    write_list(root, {})

    ran = run_main(add, "neutral", cwd=root)

    assert ran.returncode == 0, ran.stderr
    [(name, _, folder)] = held_versions(root)
    assert name == "neutral"
    assert folder.parent.relative_to(root / "visual" / "libraries").as_posix() == "standard/brand"


def test_a_list_that_gives_a_library_a_place_is_refused(tmp_path: Path) -> None:
    """The format holds `place` for a shipped library's record of releases alone."""
    root = project(tmp_path)
    add_library(root, "charts", "1.0.0")
    write_list(root, {"charts": listed("1.0.0", place="charts/parts")})
    [refused] = [each for each in held(root).findings() if each.code == "list-place"]
    assert refused.where == "libraries.charts.place"
    assert refused.level == "fails"


# --- every command that reads a library ---------------------------------------------------------


def flat_drawing(tmp_path: Path) -> Path:
    """The drawing project, its `tests` library at 1.0.0 at its place, and 1.1.0 left at the
    flat place of the earlier layout and listed, as an upgrade that has not moved it leaves
    it."""
    root = drawing_project(tmp_path, picture=False)
    shutil.copytree(TESTS, root / FLAT, ignore=shutil.ignore_patterns("__pycache__"))
    library = reading.read_yaml(root / FLAT / "library.yaml")
    write(root / FLAT / "library.yaml", yaml_text({**library, "version": "1.1.0"}))
    path = root / "visual" / "libraries" / "libraries.yaml"
    data = reading.read_yaml(path)
    data["libraries"]["tests"]["versions"]["1.1.0"] = {"released": False}
    write(path, yaml_text(data))
    return root


#: Each command that reads a library, with the arguments a test runs it with.
COMMANDS = {
    "render": (render, [PIECE]),
    "look": (look, [PIECE]),
    "export": (export, [PIECE]),
    "release": (release, ["tests"]),
    "prune": (prune, ["--dry-run"]),
    "add": (add, ["foundations"]),
    "upgrade": (upgrade, [PIECE, "--dry-run"]),
    "outdated": (outdated, []),
    "before-after": (before_after, [PIECE, "--ahead"]),
    "mark-final": (mark_final, [PIECE, "1"]),
    "write-code": (write_code, ["tokens"]),
    "draft": (draft, [PIECE, "--kind", "title", "--language", "en"]),
    "new": (
        new,
        [
            "other",
            "--top",
            "foundations/figure",
            "--brand",
            "test-brand",
            "--language",
            "en",
            "--audience",
            "Tests.",
            "--shown",
            "Nowhere.",
        ],
    ),
    "produce": (produce, [PIECE, "square"]),
}


@pytest.mark.parametrize("command", sorted(COMMANDS))
def test_each_command_that_reads_a_library_names_a_version_at_the_flat_place(
    tmp_path: Path, command: str
) -> None:
    root = flat_drawing(tmp_path)
    script, args = COMMANDS[command]

    ran: subprocess.CompletedProcess[str] = run_main(script, *args, cwd=root)

    said = [line for line in ran.stdout.splitlines() if line.startswith(f"attention: {FLAT}: ")]
    assert len(said) == 1, ran.stdout + ran.stderr
    assert "lies at no library's place, so no command reads it" in said[0]
    assert (root / FLAT / "library.yaml").is_file()


def test_the_check_asks_for_attention_to_a_version_at_the_flat_place(tmp_path: Path) -> None:
    """As to a folder the migration leaves where it lies (DEC-084 point 7): the version is
    no fault of what the pieces draw, which read none of it."""
    root = flat_drawing(tmp_path)

    ran = run_main(check, cwd=root)

    assert ran.returncode == 0, ran.stdout
    [line] = [line for line in ran.stdout.splitlines() if "[library-unplaced]" in line]
    assert line.split() == ["warning", FLAT, "[library-unplaced]"]


def test_a_render_never_draws_a_version_at_the_flat_place(tmp_path: Path) -> None:
    """A draft's lock moves to the newest version held: the flat one is held by none."""
    root = flat_drawing(tmp_path)

    ran = run_main(render, PIECE, cwd=root)

    assert ran.returncode == 0, ran.stderr
    piece = reading.read_yaml(root / PIECE_FOLDER / "piece.yaml")
    assert piece["lock"] == LOCK
    assert "lock: " not in ran.stdout


def test_a_lock_that_names_only_a_version_at_the_flat_place_is_refused(tmp_path: Path) -> None:
    root = flat_drawing(tmp_path)
    shutil.rmtree(version_folder(root, "tests", "1.0.0"))
    piece = reading.read_yaml(root / PIECE_FOLDER / "piece.yaml")
    write(
        root / PIECE_FOLDER / "piece.yaml",
        yaml_text({**piece, "lock": {**LOCK, "tests": "1.1.0"}, "pinned": True}),
    )

    ran = run_main(render, PIECE, cwd=root)

    assert ran.returncode == 1
    assert "tests@1.1.0" in ran.stderr
    assert not (root / ".pkit/capabilities/visual-communication/project/local/previews").exists()


def test_add_refuses_while_the_library_it_adds_lies_at_the_flat_place(tmp_path: Path) -> None:
    root = project(tmp_path)
    flat = root / "visual" / "libraries" / "foundations" / "1.0.0"
    write(
        flat / "library.yaml",
        yaml_text(
            bound(
                "library",
                name="foundations",
                version="1.0.0",
                kind="components",
                **{"needs-release": "0.1.0", "builds-on": []},
            )
        ),
    )
    write_list(root, {"foundations": {"source": {"kind": "shipped"}, "versions": {}}})

    ran = run_main(add, "foundations", cwd=root)

    assert ran.returncode == 1
    assert "visual/libraries/foundations/1.0.0" in ran.stderr
    assert "run `pkit visual place-libraries` first" in ran.stderr
    assert not (root / "visual" / "libraries" / "standard").exists()
