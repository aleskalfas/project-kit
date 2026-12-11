"""A published piece's current copy and its position in a series (visual-communication DEC-085
points 3 and 5, DEC-003 point 1, DEC-017 points 6 and 7, DEC-018 point 2): a copy carries the
position where the piece's top declares so, and leaves it out otherwise; the next export
renames it wherever the position it would carry changes, in `current-copy/`, which it replaces
whole, and at a place, where it leaves the old file behind and names it; and the check asks
for attention until that export, reading the paths the record of exports holds. Run in this
process, in a project in the test's own folder."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_export import COPY, html, pdf, published, reading, run, svg
from tests.test_visual_communication_pipeline import PIECE, PIECE_FOLDER, list_drawing_libraries
from tests.test_visual_communication_series_exports import KEYS, another, declare
from tests.visual_communication_project import (
    FOUNDATIONS,
    RELEASED_FOUNDATIONS,
    copy_library,
    importable,
    write,
    yaml_text,
)
from tests.visual_engine import FakeEnv, block
from tests.visual_engine import layout as engine
from tests.visual_engine import top as a_top

check_script, upgrade_script, layout, files = load(
    "visual-communication", "check.py", "upgrade.py", "layout", "files"
)

#: The field in which a top declares whether its pieces' current copies carry their position.
FIELD = "copy-carries-position"

#: The piece's own top: the foundations' figure as released at 1.0.0, which declares nothing,
#: copied into the piece's folder, where a test makes it declare what it needs.
TOP = f"{PIECE_FOLDER}/components/top.yaml"

SERIES = "visual/series/story.yaml"
RECORD = f"{PIECE_FOLDER}/exports.yaml"
PLACE = "docs/images"

#: What the check finds on a copy whose position differs from its next export's, and where.
ASKS = "current-copy-position"
AT_THE_RECORD = f"{RECORD}#current-copy"

#: What the export says of a file of the last copy it did not write again.
LEFT = "the run did not write it again, and only a person removes it"


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderers stand in for the import a run makes when it draws."""
    importable(monkeypatch, svg, pdf, html)
    yield


def copies(prefix: str) -> list[str]:
    """The names of the skeleton piece's current copy, each after `prefix`."""
    return sorted(f"{prefix}{PIECE}.en.{key}.svg" for key in KEYS)


def names(root: Path, folder: str) -> list[str]:
    path = root / folder
    return sorted(each.name for each in path.iterdir()) if path.is_dir() else []


def top(root: Path, declares: Any = ...) -> None:
    """The piece's own top, declaring `declares` under the field, or nothing where it is `...`."""
    data = reading.read_yaml(RELEASED_FOUNDATIONS / "components" / "figure.yaml")
    if declares is not ...:
        data[FIELD] = declares
    write(root / TOP, yaml_text(data))


def topped(tmp_path: Path, declares: Any = ..., **fields: Any) -> Path:
    """The skeleton piece, published, its top its own (`top`), ready to export."""
    root = published(tmp_path, top="piece/top", **fields)
    top(root, declares)
    return root


def exported(root: Path) -> list[str]:
    """What a run of the export that succeeds says, a line each."""
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    return shown.stdout.splitlines()


def left(said: list[str]) -> list[str]:
    return [line for line in said if line.startswith("left behind")]


def asked(root: Path) -> list[dict[str, str]]:
    """Each finding of the check of the piece on its current copy, in the order of the run."""
    shown = run_main(check_script, "--json", PIECE, cwd=root, env={"PKIT_COMMAND_DEADLINE": None})
    found = json.loads(shown.stdout)["findings"]
    return [each for each in found if each["label"].startswith("current-copy-")]


def upgraded(root: Path) -> list[str]:
    """What a run of `pkit visual upgrade` that succeeds says, a line each."""
    shown = run_main(upgrade_script, PIECE, cwd=root)
    assert shown.returncode == 0, shown.stderr
    return shown.stdout.splitlines()


# --- which copies carry it ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("declares", "prefix"),
    [(True, "01-"), (False, ""), (..., "")],
    ids=["declared", "declared-not", "undeclared"],
)
def test_a_copy_carries_the_position_only_where_its_top_declares_so(
    tmp_path: Path, declares: Any, prefix: str
) -> None:
    root = topped(tmp_path, declares)
    declare(root, "story", PIECE)
    said = exported(root)
    assert names(root, COPY) == copies(prefix)
    assert sorted(line for line in said if line.startswith("current copy: ")) == [
        f"current copy: {COPY}/{name}" for name in copies(prefix)
    ]
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "exports") == []
    assert sorted(record["current-copy"]["files"]) == [
        f"current-copy/{name}" for name in copies(prefix)
    ]


def test_a_copy_carries_the_position_at_a_place_too(tmp_path: Path) -> None:
    root = topped(tmp_path, True, **{"copy-place": PLACE})
    declare(root, "story", PIECE)
    exported(root)
    assert names(root, PLACE) == copies("01-")
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "exports") == []
    assert sorted(record["current-copy"]["files"]) == [f"{PLACE}/{name}" for name in copies("01-")]


def test_a_top_that_declares_it_carries_none_for_a_piece_in_no_series(tmp_path: Path) -> None:
    root = topped(tmp_path, True)
    exported(root)
    assert names(root, COPY) == copies("")


@pytest.mark.parametrize(
    ("component", "carries"),
    [("deck", True), ("figure", False), ("site", False)],
)
def test_the_foundations_deck_declares_its_copy_carries_it_and_their_figure_and_site_not(
    component: str, carries: bool
) -> None:
    data = reading.read_yaml(FOUNDATIONS / "components" / f"{component}.yaml")
    assert data[FIELD] is carries
    assert layout.carries_position(data) is carries


@pytest.mark.parametrize(
    ("data", "carries"),
    [
        (None, False),
        ({}, False),
        ({FIELD: True}, True),
        ({FIELD: False}, False),
        ({FIELD: "yes"}, False),
    ],
    ids=["no-top", "undeclared", "declared", "declared-not", "of-no-shape"],
)
def test_only_a_top_that_declares_true_carries_it(
    data: dict[str, Any] | None, carries: bool
) -> None:
    assert layout.carries_position(data) is carries


# --- the field, as the engine reads it ----------------------------------------------------------

BOX = {"back": {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}}


def issues(use: str, **components: dict[str, Any]) -> list[tuple[str, str]]:
    """What the engine finds in the component `use`, among `components`, by code and place."""
    component = engine.Context(FakeEnv(components=components), "en").component(use)
    assert component is not None
    return [(code, where) for code, where, _ in component.issues]


@pytest.mark.parametrize("declares", [True, False])
def test_a_top_declares_it_as_true_or_false(declares: bool) -> None:
    assert issues("lab/top", **{"lab/top": a_top(BOX, **{FIELD: declares})}) == []


@pytest.mark.parametrize("declares", ["yes", 1, None, {"deck": True}])
def test_a_declaration_that_is_no_true_or_false_is_refused(declares: Any) -> None:
    found = issues("lab/top", **{"lab/top": a_top(BOX, **{FIELD: declares})})
    assert found == [("component-shape", FIELD)]


def test_a_component_that_is_no_top_declares_none() -> None:
    found = issues("lab/box", **{"lab/box": block(BOX, **{FIELD: True})})
    assert found == [("component-shape", FIELD)]


def test_a_brand_s_drawing_declares_none() -> None:
    drawing = {
        "about": "A drawing a test draws.",
        "draws": {"top": "lab/top", "layout": "frame"},
        "parts": BOX,
        "preferred": {"width": "=@space.4 * 10", "height": "=@space.4"},
        FIELD: True,
    }
    found = issues("brand/look", **{"lab/top": a_top(BOX), "brand/look": drawing})
    assert ("component-shape", FIELD) in found


# --- what renames a copy ------------------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    """A change of the position a copy would carry: what stands before the first export, the
    change made after it, and the copy's prefix before and after the next export."""

    before: Callable[[Path], None]
    after: Callable[[Path], None]
    was: str
    becomes: str


def listing(*pieces: Any) -> Callable[[Path], None]:
    """The series `story`, listing `pieces`."""
    return lambda root: declare(root, "story", *pieces)


def declaring(declares: Any) -> Callable[[Path], None]:
    return lambda root: top(root, declares)


def both(*steps: Callable[[Path], None]) -> Callable[[Path], None]:
    def run_each(root: Path) -> None:
        for step in steps:
            step(root)

    return run_each


def unlisted(root: Path) -> None:
    """No series lists the piece any longer."""
    (root / SERIES).unlink()


#: Ninety-nine entries a removed final piece left reserved, at 2 to 100, after the piece at 1.
RESERVED = tuple({"piece": f"gone{number}", "pin": number} for number in range(2, 101))

CHANGES = {
    "reorder": Change(
        both(declaring(True), listing(PIECE, "intro")), listing("intro", PIECE), "01-", "02-"
    ),
    "join": Change(declaring(True), listing(PIECE), "", "01-"),
    "leave": Change(both(declaring(True), listing(PIECE)), unlisted, "01-", ""),
    "widening-past-99": Change(
        both(declaring(True), listing(PIECE)), listing(PIECE, *RESERVED), "01-", "001-"
    ),
    "top-declares-it": Change(listing(PIECE), declaring(True), "", "01-"),
    "top-declares-it-not": Change(
        both(declaring(True), listing(PIECE)), declaring(False), "01-", ""
    ),
}


def changed(tmp_path: Path, change: Change, **fields: Any) -> Path:
    """The published piece, its own top, beside a second piece `intro`, exported once in the
    state `change.before` gives, then changed by `change.after`."""
    root = topped(tmp_path, **fields)
    another(root, "intro")
    change.before(root)
    exported(root)
    change.after(root)
    return root


@pytest.mark.parametrize("change", CHANGES.values(), ids=list(CHANGES))
def test_the_next_export_renames_the_copy_in_its_folder_and_the_old_name_is_gone(
    tmp_path: Path, change: Change
) -> None:
    root = changed(tmp_path, change)
    assert names(root, COPY) == copies(change.was)
    said = exported(root)
    assert names(root, COPY) == copies(change.becomes)
    assert left(said) == []
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "exports") == []
    assert sorted(record["current-copy"]["files"]) == [
        f"current-copy/{name}" for name in copies(change.becomes)
    ]


@pytest.mark.parametrize("change", CHANGES.values(), ids=list(CHANGES))
def test_the_next_export_renames_the_copy_at_a_place_and_names_the_old_file_it_leaves(
    tmp_path: Path, change: Change
) -> None:
    root = changed(tmp_path, change, **{"copy-place": PLACE})
    said = exported(root)
    assert names(root, PLACE) == sorted([*copies(change.was), *copies(change.becomes)])
    assert left(said) == [
        f"left behind: {PLACE}/{name}: {LEFT}" for name in reversed(copies(change.was))
    ]
    record = reading.read_yaml(root / RECORD)
    assert sorted(record["current-copy"]["files"]) == [
        f"{PLACE}/{name}" for name in copies(change.becomes)
    ]


def test_after_a_join_and_a_leave_at_a_place_the_old_file_not_removed_refuses_the_export(
    tmp_path: Path,
) -> None:
    root = topped(tmp_path, True, **{"copy-place": PLACE})
    exported(root)
    declare(root, "story", PIECE)
    exported(root)
    unlisted(root)
    held = (root / RECORD).read_bytes()
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert f"the export would write over {PLACE}/{PIECE}.en." in shown.stderr
    assert "remove a file you mean to replace" in shown.stderr
    assert (root / RECORD).read_bytes() == held
    assert names(root, PLACE) == sorted([*copies(""), *copies("01-")])


# --- a lock move --------------------------------------------------------------------------------


def foundations_declaring(root: Path) -> None:
    """The foundations at 1.1.0 too, released, their figure declaring that its copy carries
    the position: the version a move of the lock takes."""
    folder = copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.1.0")
    library = folder / "library.yaml"
    library.write_text(
        library.read_text(encoding="utf-8").replace("version: 1.0.0", "version: 1.1.0"),
        encoding="utf-8",
    )
    figure = folder / "components" / "figure.yaml"
    figure.write_text(f"{figure.read_text(encoding='utf-8')}{FIELD}: true\n", encoding="utf-8")
    list_drawing_libraries(root, released=True)


def moving(tmp_path: Path, **fields: Any) -> Path:
    """The published piece in a series, its top the foundations' figure, exported once under
    the foundations 1.0.0, which declare nothing, and a later version of them that declares
    that the figure's copy carries the position."""
    root = published(tmp_path, **fields)
    declare(root, "story", PIECE)
    exported(root)
    foundations_declaring(root)
    return root


def test_a_lock_move_that_flips_the_declaration_renames_the_copy_in_its_folder(
    tmp_path: Path,
) -> None:
    root = moving(tmp_path)
    assert names(root, COPY) == copies("")
    said = upgraded(root)
    assert reading.read_yaml(root / PIECE_FOLDER / "piece.yaml")["lock"]["foundations"] == "1.1.0"
    assert names(root, COPY) == copies("01-")
    assert left(said) == []


def test_a_lock_move_that_flips_the_declaration_renames_the_copy_at_a_place(
    tmp_path: Path,
) -> None:
    root = moving(tmp_path, **{"copy-place": PLACE})
    said = upgraded(root)
    assert names(root, PLACE) == sorted([*copies(""), *copies("01-")])
    assert left(said) == [f"left behind: {PLACE}/{name}: {LEFT}" for name in reversed(copies(""))]


# --- the check ----------------------------------------------------------------------------------

#: What the check says of each change, before the export that renames the copy.
SAID = {
    "reorder": "carries the position `01`, and its next export would give it `02`",
    "join": "carries no position, and its next export would give it `01`",
    "leave": "carries the position `01`, and its next export would give it none",
    "widening-past-99": "carries the position `01`, and its next export would give it `001`",
    "top-declares-it": "carries no position, and its next export would give it `01`",
    "top-declares-it-not": "carries the position `01`, and its next export would give it none",
}


@pytest.mark.parametrize("case", list(CHANGES))
def test_the_check_asks_for_attention_until_the_export_renames_the_copy(
    tmp_path: Path, case: str
) -> None:
    root = changed(tmp_path, CHANGES[case])
    found = [each for each in asked(root) if each["label"] == ASKS]
    assert [(each["severity"], each["location"]) for each in found] == [("warning", AT_THE_RECORD)]
    [finding] = found
    assert f"the current copy of `{PIECE}` {SAID[case]}" in finding["message"]
    assert f"`pkit visual export {PIECE}`" in finding["message"]
    exported(root)
    assert [each for each in asked(root) if each["label"] == ASKS] == []


def test_the_check_asks_for_attention_on_a_lock_written_by_hand_that_flips_it(
    tmp_path: Path,
) -> None:
    root = moving(tmp_path)
    assert asked(root) == []
    path = root / PIECE_FOLDER / "piece.yaml"
    data = reading.read_yaml(path)
    data["lock"]["foundations"] = "1.1.0"
    path.write_text(yaml_text(data), encoding="utf-8")
    labels = [each["label"] for each in asked(root)]
    assert ASKS in labels


def test_the_check_holds_a_copy_to_the_paths_its_record_names_not_to_todays_position(
    tmp_path: Path,
) -> None:
    root = changed(tmp_path, CHANGES["reorder"])
    assert [(each["label"], each["severity"]) for each in asked(root)] == [(ASKS, "warning")]
    (root / COPY / f"01-{PIECE}.en.default.svg").unlink()
    assert sorted((each["label"], each["location"]) for each in asked(root)) == [
        ("current-copy-file-missing", f"{COPY}/01-{PIECE}.en.default.svg"),
        (ASKS, AT_THE_RECORD),
    ]


def test_a_copy_whose_position_holds_asks_for_nothing(tmp_path: Path) -> None:
    root = topped(tmp_path, True)
    declare(root, "story", PIECE)
    exported(root)
    assert asked(root) == []


def test_the_check_of_a_piece_on_a_failing_series_leaves_the_position_to_the_series(
    tmp_path: Path,
) -> None:
    root = topped(tmp_path, True)
    another(root, "intro")
    declare(root, "story", PIECE)
    exported(root)
    declare(root, "story", PIECE, "intro", PIECE)
    assert asked(root) == []
