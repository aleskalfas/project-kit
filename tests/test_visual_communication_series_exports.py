"""A series' pieces exported (visual-communication DEC-085 point 3, DEC-006 point 7, DEC-016
point 1): each file of a piece in a series carries its position before its name, and the
series' pieces export into one folder named by the series; the record keeps each
version's series and position; the next number reads the piece's own files in every folder,
under any position; the bytes and the fingerprint are the same in and out of a series; an
export refuses while the piece's series fails the check, naming the finding; and marking a
version final takes its files from the folder its record names (DEC-017 point 8). Run in
this process, in a project in the test's own folder."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.test_visual_communication_export import (
    COPY,
    deck,
    files,
    html,
    pdf,
    published,
    reading,
    run,
    svg,
)
from tests.test_visual_communication_mark_final import run as mark
from tests.test_visual_communication_pipeline import PIECE, PIECE_FOLDER, drawing_project
from tests.visual_communication_project import bound, importable, write, yaml_text

#: The clone's local exports folder, and the folder of the series `story` within it.
EXPORTS = ".pkit/capabilities/visual-communication/project/local/exports"
STORY = f"{EXPORTS}/story"
OWN = f"{EXPORTS}/{PIECE}"
RECORD = f"{PIECE_FOLDER}/exports.yaml"
HANDED_OUT = f"{PIECE_FOLDER}/handed-out"

#: The files a run of the skeleton piece makes as version `N`, by their names after the
#: position: one for each colour scheme.
KEYS = ("colour-scheme.dark", "default")


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderers stand in for the import a run makes when it draws."""
    importable(monkeypatch, svg, pdf, html)
    yield


def declare(root: Path, name: str, *pieces: Any) -> None:
    """The series `name`, listing `pieces`: a name, or `{piece, pin}`."""
    text = yaml_text(bound("series", pieces=list(pieces)))
    write(root / "visual" / "series" / f"{name}.yaml", text)


def another(root: Path, name: str) -> None:
    """A second piece, `name`, a copy of the skeleton piece."""
    shutil.copytree(
        root / PIECE_FOLDER,
        root / "visual" / "pieces" / name,
        ignore=shutil.ignore_patterns("__pycache__"),
    )


def names(root: Path, folder: str) -> list[str]:
    """The names of the files in `folder`, none where it is absent."""
    path = root / folder
    return sorted(each.name for each in path.iterdir()) if path.is_dir() else []


def skeleton(tmp_path: Path, **fields: Any) -> Path:
    """The skeleton piece, showing no produced picture, ready to export."""
    return drawing_project(tmp_path, picture=False, **fields)


def made(prefix: str, number: int) -> list[str]:
    """The names of the skeleton piece's files of version `number`, each after `prefix`."""
    return sorted(f"{prefix}{PIECE}.v{number}.en.{key}.svg" for key in KEYS)


def exported(root: Path, folder: str, number: int, piece: str = PIECE) -> None:
    """A file of version `number` of `piece` in the exports folder `folder`, as another
    branch's export may leave it."""
    write(root / folder / f"{piece}.v{number}.en.default.svg", "<svg/>")


# --- names and folder ---------------------------------------------------------------------------


def test_a_piece_in_a_series_exports_into_its_folder_under_its_position(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    declare(root, "story", "intro", PIECE)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert [line for line in shown.stdout.splitlines() if line.startswith("export: ")] == [
        f"export: {STORY}/02-{PIECE}.v1.en.default.svg",
        f"export: {STORY}/02-{PIECE}.v1.en.colour-scheme.dark.svg",
        f"export: version 1 recorded in {RECORD}",
    ]
    assert names(root, STORY) == made("02-", 1)
    assert not (root / OWN).exists()
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "exports") == []
    [version] = record["versions"]
    assert sorted(version["files"]) == made("02-", 1)
    assert (version["recorded"]["series"], version["recorded"]["position"]) == ("story", 2)


def test_each_file_of_a_several_page_export_carries_the_position(tmp_path: Path) -> None:
    root = deck(tmp_path, {"en": {"one": "Plan the work.", "two": "Build it."}})
    declare(root, "story", PIECE)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert names(root, STORY) == sorted(
        f"01-{PIECE}.v1.en.{key}.{page}.svg" for key in KEYS for page in (1, 2)
    )
    assert files.shape_problems(reading.read_yaml(root / RECORD), "exports") == []


def test_a_pdf_export_of_a_piece_in_a_series_carries_the_position(tmp_path: Path) -> None:
    root = skeleton(tmp_path, exports=["pdf"])
    declare(root, "story", PIECE)
    assert run(root, PIECE).returncode == 0
    assert names(root, STORY) == sorted(f"01-{PIECE}.v1.en.{key}.pdf" for key in KEYS)


def test_a_piece_in_no_series_exports_as_before(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    declare(root, "story", "intro")
    assert run(root, PIECE).returncode == 0
    assert names(root, OWN) == made("", 1)
    assert not (root / STORY).exists()
    [version] = reading.read_yaml(root / RECORD)["versions"]
    assert "series" not in version["recorded"]
    assert "position" not in version["recorded"]


def test_two_pieces_of_one_series_export_into_one_folder(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    declare(root, "story", "intro", PIECE)
    assert run(root, "intro").returncode == 0
    assert run(root, PIECE).returncode == 0
    assert names(root, STORY) == sorted(
        [*(f"01-intro.v1.en.{key}.svg" for key in KEYS), *made("02-", 1)]
    )


def test_a_published_piece_in_a_series_keeps_its_copy_under_its_plain_name(
    tmp_path: Path,
) -> None:
    root = published(tmp_path)
    declare(root, "story", PIECE)
    assert run(root, PIECE).returncode == 0
    assert names(root, COPY) == sorted(f"{PIECE}.en.{key}.svg" for key in KEYS)
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "exports") == []
    assert sorted(record["current-copy"]["files"]) == sorted(
        f"current-copy/{PIECE}.en.{key}.svg" for key in KEYS
    )


# --- the next number ----------------------------------------------------------------------------


def test_the_next_number_holds_across_a_reorder(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    declare(root, "story", "intro", PIECE)
    assert run(root, PIECE).returncode == 0
    (root / RECORD).unlink()
    declare(root, "story", PIECE, "intro")
    assert run(root, PIECE).returncode == 0
    assert names(root, STORY) == sorted([*made("02-", 1), *made("01-", 2)])


def test_the_next_number_holds_across_a_widening_past_99(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    exported(root, STORY, 3, f"05-{PIECE}")
    reserved = ({"piece": f"gone{number}", "pin": number} for number in range(1, 100))
    declare(root, "story", *reserved, PIECE)
    assert run(root, PIECE).returncode == 0
    assert set(made("100-", 4)) <= set(names(root, STORY))


def test_the_next_number_holds_when_a_piece_joins_a_series(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    exported(root, OWN, 4)
    declare(root, "story", PIECE)
    assert run(root, PIECE).returncode == 0
    assert names(root, STORY) == made("01-", 5)


@pytest.mark.parametrize("neighbour", ["01-intro", f"01-{PIECE}-intro", f"{PIECE}-intro"], ids=str)
def test_the_next_number_reads_no_other_pieces_file_in_the_shared_folder(
    tmp_path: Path, neighbour: str
) -> None:
    root = skeleton(tmp_path)
    exported(root, STORY, 9, neighbour)
    declare(root, "story", "intro", PIECE)
    another(root, "intro")
    assert run(root, PIECE).returncode == 0
    assert set(made("02-", 1)) <= set(names(root, STORY))


# --- in and out of a series ---------------------------------------------------------------------


def test_an_exports_bytes_and_fingerprint_are_the_same_in_and_out_of_a_series(
    tmp_path: Path,
) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    assert run(root, PIECE).returncode == 0
    declare(root, "story", PIECE, "intro")
    assert run(root, PIECE).returncode == 0
    declare(root, "story", "intro", PIECE)
    assert run(root, PIECE).returncode == 0
    alone, first, second = reading.read_yaml(root / RECORD)["versions"]
    assert alone["fingerprint"] == first["fingerprint"] == second["fingerprint"]
    assert names(root, STORY) == sorted([*made("01-", 2), *made("02-", 3)])
    for key in KEYS:
        plain = (root / OWN / f"{PIECE}.v1.en.{key}.svg").read_bytes()
        assert (root / STORY / f"01-{PIECE}.v2.en.{key}.svg").read_bytes() == plain
        assert (root / STORY / f"02-{PIECE}.v3.en.{key}.svg").read_bytes() == plain


# --- a failing series ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("series", "finding"),
    [
        ({"story": [PIECE, "intro", PIECE]}, "series-piece-twice"),
        ({"one": [PIECE], "two": ["intro", PIECE]}, "series-piece-in-two"),
        ({"intro": [PIECE]}, "series-name-taken"),
    ],
    ids=["named-twice", "in-two-series", "named-as-a-piece-outside-it"],
)
def test_an_export_of_a_piece_on_a_failing_series_refuses_naming_the_finding(
    tmp_path: Path, series: dict[str, list[str]], finding: str
) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    for name, pieces in series.items():
        declare(root, name, *pieces)
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert f"[{finding}]" in shown.stderr
    assert not (root / EXPORTS).exists()
    assert not (root / RECORD).exists()


def test_a_series_that_only_asks_for_attention_refuses_nothing(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    declare(root, "story", PIECE)
    declare(root, "empty")
    assert run(root, PIECE).returncode == 0


# --- marking a version final --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("made_in", "marked_in", "folder", "prefix"),
    [
        (("intro", PIECE), ("intro", PIECE), STORY, "02-"),
        (("intro", PIECE), ("intro",), STORY, "02-"),
        (("intro",), ("intro", PIECE), OWN, ""),
    ],
    ids=["in-the-series", "after-leaving-it", "after-joining-it"],
)
def test_a_version_is_marked_final_from_the_folder_its_export_wrote(
    tmp_path: Path,
    made_in: tuple[str, ...],
    marked_in: tuple[str, ...],
    folder: str,
    prefix: str,
) -> None:
    root = skeleton(tmp_path, released=True)
    another(root, "intro")
    declare(root, "story", *made_in)
    assert run(root, PIECE).returncode == 0
    hashes = reading.read_yaml(root / RECORD)["versions"][0]["files"]
    declare(root, "story", *marked_in)
    shown = mark(root, PIECE, "1")
    assert shown.returncode == 0, shown.stderr
    assert names(root, HANDED_OUT) == made(prefix, 1)
    assert names(root, folder) == []
    held = {name: reading.sha256((root / HANDED_OUT / name).read_bytes()) for name in hashes}
    assert held == hashes
    record = reading.read_yaml(root / RECORD)
    assert record["handed-out"] == 1
    assert files.shape_problems(record, "exports") == []


def test_a_record_naming_its_series_by_no_name_refuses_the_mark_naming_the_rule(
    tmp_path: Path,
) -> None:
    root = skeleton(tmp_path, released=True)
    declare(root, "story", PIECE)
    assert run(root, PIECE).returncode == 0
    path = root / RECORD
    path.write_text(path.read_text().replace("series: story", "series: ../story"))
    shown = mark(root, PIECE, "1")
    assert shown.returncode == 1
    assert (
        "names `../story` as the series of version 1, which is not a series' name: a series' "
        "name begins with a letter, and `../story` does not" in shown.stderr
    )
    assert names(root, STORY) == made("01-", 1)
    assert not (root / HANDED_OUT).exists()
