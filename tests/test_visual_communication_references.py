"""A piece and a command name a library by its place, beside its name (visual-communication
DEC-084 point 4): a reference of two segments reads by the library's name, one of three or more
by its place, a brand or a notation alone by its name where it is one segment and by its place
where it holds a `/`. What a command writes or a release fixes keeps the name, and a message
names a library by both. Run in this process, the SVG renderer standing in for the import a
render makes."""

from __future__ import annotations

import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import (
    LOCK,
    PIECE,
    PIECE_FOLDER,
    content,
    drawing_project,
    write_content,
)
from tests.visual_communication_project import (
    bound,
    importable,
    version_folder,
    write,
    yaml_text,
)

(places, libraries, reading, render, check, release, new, add, code, svg, css, seam) = load(
    "visual-communication",
    "places",
    "libraries",
    "reading",
    "render.py",
    "check.py",
    "release.py",
    "new.py",
    "add.py",
    "code",
    "plugins.svg",
    "plugins.css",
    "plugins.seam",
)

Place = places.Place

#: Where a render keeps the drawing project's previews, local to the clone.
PREVIEWS = f".pkit/capabilities/visual-communication/project/local/previews/{PIECE}"

#: The drawing project's piece, every library named by its place.
BY_PLACE = {"top": "standard/foundations/figure", "brand": "test-brand/brand"}


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderer stands in for the import a render makes."""
    importable(monkeypatch, svg)
    yield
    seam.unregister("svg")


def steps(use: str) -> dict[str, Any]:
    """The piece's body: two steps of the `tests` library's `steps`, named by `use`."""
    return {"use": use, "steps": content()["body"]["steps"][:2]}


def drawn(tmp_path: Path, use: str, **fields: Any) -> Path:
    """The drawing project with no lock yet, its body placed by `use`, and `fields` laid over
    its `piece.yaml`."""
    root = drawing_project(tmp_path, picture=False, lock=None, **fields)
    write_content(root, body=steps(use))
    return root


def previews(root: Path) -> dict[str, bytes]:
    folder = root / PREVIEWS
    return {path.name: path.read_bytes() for path in sorted(folder.iterdir())}


def piece_yaml(root: Path) -> dict[str, Any]:
    return reading.read_yaml(root / PIECE_FOLDER / "piece.yaml")


def checked(root: Path) -> list[dict[str, Any]]:
    """The findings of `pkit visual check --json` over the project at `root`."""
    ran = run_main(check, "--json", cwd=root)
    return json.loads(ran.stdout)["findings"]


# --- how a reference reads ----------------------------------------------------------------------


def test_a_use_of_two_segments_names_its_library_by_its_name() -> None:
    reference, component = places.component_reference("starter/card")
    assert (reference.name, reference.place, component) == ("starter", None, "card")


@pytest.mark.parametrize(
    ("use", "place"),
    [
        pytest.param("standard/parts/card", Place(("standard",), "parts"), id="a-top-owner"),
        pytest.param(
            "boardgame/chess/parts/piece", Place(("boardgame", "chess"), "parts"), id="nested"
        ),
        pytest.param("pkit/brand/slide", Place(("pkit",), "brand"), id="a-brands-component"),
    ],
)
def test_a_use_of_three_segments_or_more_names_its_library_by_its_place(
    use: str, place: Any
) -> None:
    reference, component = places.component_reference(use)
    assert (reference.name, reference.place) == (None, place)
    assert component == use.rpartition("/")[2]


@pytest.mark.parametrize(
    ("text", "name", "place"),
    [
        pytest.param("acme", "acme", None, id="one-segment"),
        pytest.param(
            "boardgame/chess/brand", None, Place(("boardgame", "chess"), "brand"), id="place"
        ),
    ],
)
def test_a_brand_named_alone_is_a_name_or_a_place_by_its_segments(
    text: str, name: str | None, place: Any
) -> None:
    reference = places.library_reference(text, (places.BRAND,))
    assert (reference.name, reference.place) == (name, place)


@pytest.mark.parametrize(
    ("use", "said"),
    [
        pytest.param("starter/parts", "ends in the kind word `parts`", id="two-segments"),
        pytest.param("standard/parts/brand", "ends in the kind word `brand`", id="by-place"),
        pytest.param("acme/parts/charts/bar", "which is no library's place", id="past-a-kind-word"),
        pytest.param("acme/bar", None, id="by-name"),
    ],
)
def test_a_component_named_with_a_kind_word_is_refused_with_the_reason(
    use: str, said: str | None
) -> None:
    if said is None:
        places.component_reference(use)
        return
    with pytest.raises(places.Unresolved) as refused:
        places.component_reference(use)
    assert said in str(refused.value)
    assert refused.value.fix


def test_a_brand_named_by_a_place_under_another_kind_word_is_refused() -> None:
    with pytest.raises(places.Unresolved) as refused:
        places.library_reference("acme/parts", (places.BRAND,))
    assert "`acme/parts` is a place under the kind word `parts`" in str(refused.value)
    assert "`acme/brand`" in refused.value.fix


# --- a piece written by place -------------------------------------------------------------------


def test_a_piece_written_by_place_draws_as_by_name_and_its_lock_names_names(
    tmp_path: Path,
) -> None:
    by_name = drawn(tmp_path / "by-name", "tests/steps")
    by_place = drawn(tmp_path / "by-place", "tests/parts/steps", **BY_PLACE)

    for root in (by_name, by_place):
        ran = run_main(render, PIECE, cwd=root)
        assert ran.returncode == 0, ran.stderr

    assert piece_yaml(by_place)["lock"] == LOCK
    assert piece_yaml(by_place)["top"] == BY_PLACE["top"]
    assert piece_yaml(by_place)["brand"] == BY_PLACE["brand"]
    assert previews(by_place) == previews(by_name)


def test_a_nested_owners_place_names_its_library(tmp_path: Path) -> None:
    root = drawn(tmp_path, "boardgame/chess/parts/steps", **BY_PLACE)
    nested = root / "visual" / "libraries" / "boardgame" / "chess" / "parts" / "1.0.0"
    nested.parent.mkdir(parents=True)
    shutil.move(version_folder(root, "tests", "1.0.0"), nested)

    ran = run_main(render, PIECE, cwd=root)

    assert ran.returncode == 0, ran.stderr
    assert piece_yaml(root)["lock"] == LOCK


def test_a_place_that_holds_no_library_is_a_finding_that_says_how_to_correct_it(
    tmp_path: Path,
) -> None:
    root = drawn(tmp_path, "acme/parts/steps", **BY_PLACE)

    [found] = [each for each in checked(root) if each["label"] == "reference-unresolved"]

    assert found["severity"] == "error"
    assert found["location"] == f"{PIECE_FOLDER}/content.en.yaml#body.use"
    assert (
        "`acme/parts/steps` names the place `acme/parts`, which holds no library"
        in (found["message"])
    )
    assert "`tests/parts` (`tests`)" in found["message"]


def test_a_component_named_with_a_kind_word_in_a_piece_is_a_finding(tmp_path: Path) -> None:
    root = drawn(tmp_path, "tests/parts")

    [found] = [each for each in checked(root) if each["label"] == "reference-unresolved"]

    assert "no component takes a kind word as its name" in found["message"]
    assert "`tests/parts/<component>`" in found["message"]


def test_a_render_refuses_a_place_that_holds_no_library(tmp_path: Path) -> None:
    root = drawn(tmp_path, "tests/steps", brand="acme/brand")

    ran = run_main(render, PIECE, cwd=root)

    assert ran.returncode == 1
    assert "`acme/brand` names the place `acme/brand`, which holds no library" in ran.stderr
    assert "lock" not in piece_yaml(root)


# --- what keeps the name ------------------------------------------------------------------------


def test_a_library_released_by_its_place_keeps_its_name_in_the_list_and_its_files(
    tmp_path: Path,
) -> None:
    root = drawn(tmp_path, "tests/parts/steps", **BY_PLACE)
    rendered = run_main(render, PIECE, cwd=root)
    assert rendered.returncode == 0, rendered.stderr

    ran = run_main(release, "tests/parts", cwd=root)

    assert ran.returncode == 0, ran.stderr
    listed = reading.read_yaml(root / "visual" / "libraries" / "libraries.yaml")
    assert listed["libraries"]["tests"]["versions"]["1.0.0"]["released"] is True
    library = reading.read_yaml(version_folder(root, "tests", "1.0.0") / "library.yaml")
    assert library["name"] == "tests"
    assert piece_yaml(root)["lock"] == LOCK
    assert "listed `tests@1.0.0` (at `tests/parts`) released" in ran.stdout


def test_a_declaration_of_written_code_keeps_its_names_once_a_piece_by_place_is_released(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, css)
    root = drawn(tmp_path, "tests/parts/steps", **BY_PLACE)
    lock = {name: LOCK[name] for name in ("foundations", "test-brand")}
    declared = bound("code", writer="css", form=1, brand="test-brand", lock=lock, out="web/b.css")
    declaration = write(root / "visual" / "code" / "brand-css.yaml", yaml_text(declared))
    before = declaration.read_bytes()

    for ran in (run_main(render, PIECE, cwd=root), run_main(release, "tests/parts", cwd=root)):
        assert ran.returncode == 0, ran.stderr
    written = code.write(root, "visual", "brand-css")

    assert written.changed
    assert declaration.read_bytes() == before
    assert [each.code for each in code.findings(root, "visual") if each.code != "code-loss"] == []


def test_a_move_named_by_place_resolves_to_the_librarys_name(tmp_path: Path) -> None:
    """`pkit visual upgrade` and `before-after` hand the versions a person names to the
    search as `<library>@<version>`."""
    root = drawn(tmp_path, "tests/steps")
    held = libraries.Held(root, "visual")

    moved = libraries.propose_lock(
        held,
        ["foundations", "test-brand", "tests"],
        LOCK,
        names=["tests/parts@1.0.0"],
        unreleased=True,
    )

    assert moved.lock == LOCK
    with pytest.raises(libraries.LockRefused) as refused:
        libraries.propose_lock(held, ["tests"], LOCK, names=["acme/parts@1.0.0"], unreleased=True)
    assert "`acme/parts` names the place `acme/parts`, which holds no library" in str(refused.value)


def test_new_takes_a_top_and_a_brand_by_place_and_writes_them_as_typed(tmp_path: Path) -> None:
    root = drawn(tmp_path, "tests/steps")
    chosen = ("--language", "en", "--audience", "Tests.", "--shown", "Nowhere.")

    ran = run_main(
        new,
        "other",
        "--top",
        "standard/foundations/figure",
        "--brand",
        "test-brand/brand",
        *chosen,
        cwd=root,
    )

    assert ran.returncode == 0, ran.stderr
    written = reading.read_yaml(root / "visual" / "pieces" / "other" / "piece.yaml")
    assert (written["top"], written["brand"]) == ("standard/foundations/figure", "test-brand/brand")
    assert "read from `foundations@1.0.0` (at `standard/foundations`)" in ran.stdout
    rendered = run_main(render, "other", cwd=root)
    assert rendered.returncode == 0, rendered.stderr
    lock = reading.read_yaml(root / "visual" / "pieces" / "other" / "piece.yaml")["lock"]
    assert set(lock) == {"foundations", "test-brand"}


def test_add_takes_a_shipped_library_by_its_place(tmp_path: Path) -> None:
    root = drawn(tmp_path, "tests/steps")

    ran = run_main(add, "standard/brand", cwd=root)

    assert ran.returncode == 0, ran.stderr
    listed = reading.read_yaml(root / "visual" / "libraries" / "libraries.yaml")
    assert "neutral" in listed["libraries"]
    assert "`neutral@" in ran.stdout and "(at `standard/brand`)" in ran.stdout


# --- messages name both -------------------------------------------------------------------------


def test_a_lock_finding_names_a_version_the_project_does_not_hold_by_its_name_alone(
    tmp_path: Path,
) -> None:
    """A version the project does not hold lies at no place, even where another version of its
    library does."""
    root = drawn(tmp_path, "tests/steps")
    write(
        root / PIECE_FOLDER / "piece.yaml",
        yaml_text({**piece_yaml(root), "lock": {**LOCK, "tests": "2.0.0"}}),
    )

    [found] = [each for each in checked(root) if each["label"] == "lock-not-held"]

    assert "the lock names `tests@2.0.0`, which the project does not hold" in found["message"]


def test_a_released_version_that_changed_names_each_changed_file_of_it_by_its_place(
    tmp_path: Path,
) -> None:
    root = drawn(tmp_path, "tests/parts/steps", **BY_PLACE)
    for ran in (run_main(render, PIECE, cwd=root), run_main(release, "tests/parts", cwd=root)):
        assert ran.returncode == 0, ran.stderr
    write(version_folder(root, "tests", "1.0.0") / "notes.txt", "A file added after release.\n")

    [found] = [each for each in checked(root) if each["label"] == "library-changed"]

    assert found["message"].startswith(
        "`tests@1.0.0` (at `tests/parts`) no longer matches what was released: "
        "`notes.txt` of `tests@1.0.0` (at `tests/parts`) is read now"
    )


def test_a_brands_finding_names_each_library_by_its_place(tmp_path: Path) -> None:
    root = drawn(tmp_path, "tests/steps")
    path = version_folder(root, "test-brand", "1.0.0") / "tokens" / "base.tokens.json"
    tokens = json.loads(path.read_text(encoding="utf-8"))
    tokens["tests"] = {"ink": {"$type": "color", "$value": "{scheme.ink}"}}
    path.write_text(json.dumps(tokens, indent=2), encoding="utf-8")
    rendered = run_main(render, PIECE, cwd=root)
    assert rendered.returncode == 0, rendered.stderr

    found = [each for each in checked(root) if each["label"] == "library-token-private"]

    assert found
    for each in found:
        assert "the major of `tests@1.0.0` (at `tests/parts`)" in each["message"]
        assert "gives `tests` (at `tests/parts`) nothing" in each["message"]
