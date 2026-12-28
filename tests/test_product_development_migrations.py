"""product-development's migrations, each run as an upgrade runs it."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.in_process import CAPABILITIES

MIGRATIONS = CAPABILITIES / "product-development/migrations"


def upgraded(root: Path, script: str) -> None:
    subprocess.run(
        ["bash", str(MIGRATIONS / script)], env={**os.environ, "ROOT": str(root)}, check=True
    )


def library(root: Path) -> Path:
    """The folder of the capability's modules in the project at `root`."""
    lib = root / ".pkit/capabilities/product-development/scripts/_lib"
    lib.mkdir(parents=True)
    return lib


def test_the_renamed_modules_are_removed_and_nothing_else(tmp_path: Path) -> None:
    lib = library(tmp_path)
    ours = '"""What the read-only commands share, `show` and `status`."""\n'
    for name in ("views.py", "element_views.py", "record_lines.py"):
        (lib / name).write_text(ours, encoding="utf-8")
    (lib / "shaping_views.py").write_text("# another's\n", encoding="utf-8")

    for _ in range(2):
        upgraded(tmp_path, "0.2.0/001-lines-not-views.sh")

        assert sorted(each.name for each in lib.iterdir()) == [
            "record_lines.py",
            "shaping_views.py",
        ]


@pytest.mark.parametrize(
    ("held", "stays"),
    [
        ('"""Where the sketch explorer\'s page lies: a file for each product."""\n', False),
        ("# another's\n", True),
    ],
)
def test_the_module_that_wrote_the_explorers_page_is_removed_where_it_is_the_capabilitys(
    tmp_path: Path, held: str, stays: bool
) -> None:
    lib = library(tmp_path)
    (lib / "explorer_file.py").write_text(held, encoding="utf-8")
    (lib / "person_page.py").write_text("# the new one\n", encoding="utf-8")

    for _ in range(2):
        upgraded(tmp_path, "0.2.0/002-pages-for-the-person.sh")

        assert (lib / "explorer_file.py").exists() is stays
        assert (lib / "person_page.py").exists()


@pytest.mark.parametrize("theirs", [False, True])
def test_the_modules_the_base_of_the_pages_took_in_are_removed_where_they_are_the_capabilitys(
    tmp_path: Path, theirs: bool
) -> None:
    lib = library(tmp_path)
    old = {
        "still_page.py": '"""A page built for the person that only shows (DEC-010 point 6)."""\n',
        "picture_thing_lines.py": '"""The things an agent named in a field picture."""\n',
    }
    for name, held in old.items():
        (lib / name).write_text("# another's\n" if theirs else held, encoding="utf-8")
    (lib / "page_base.py").write_text("# the new one\n", encoding="utf-8")

    for _ in range(2):
        upgraded(tmp_path, "0.2.0/003-one-base-for-the-pages.sh")

        left = {each.name for each in lib.iterdir()}
        assert left == {"page_base.py", *(old if theirs else ())}


@pytest.mark.parametrize(
    ("opens", "stays"),
    [
        (":root{color-scheme:light;--ink:#1c2430;--soft:#5b6472}\n", False),
        ("/* What the page of a report's pictures has of its own, over the base. */\n", False),
        ("/* another's */\n", True),
    ],
)
def test_the_old_style_of_the_page_of_pictures_is_removed_where_it_is_the_capabilitys(
    tmp_path: Path, opens: str, stays: bool
) -> None:
    folder = tmp_path / ".pkit/capabilities/product-development/pictures"
    folder.mkdir(parents=True)
    for name in ("page.css", "places.css"):
        (folder / name).write_text(f"{opens}.all{{color:#000}}\n", encoding="utf-8")

    for _ in range(2):
        upgraded(tmp_path, "0.2.0/004-the-page-of-pictures-moves-its-style.sh")

        assert (folder / "page.css").exists() is stays
        assert (folder / "places.css").exists()


@pytest.mark.parametrize("theirs", [False, True])
def test_the_old_styles_of_the_page_of_field_places_are_removed_where_they_are_the_capabilitys(
    tmp_path: Path, theirs: bool
) -> None:
    folder = tmp_path / ".pkit/capabilities/product-development/pictures"
    folder.mkdir(parents=True)
    old = {
        "places.css": ".steps>li::before{content:counter(step);position:absolute}\n",
        "models.css": "\n/* The two views of a field's models: each control across them, and each "
        "with all its controls. */\n",
    }
    for name, held in old.items():
        (folder / name).write_text("/* another's */\n" if theirs else held, encoding="utf-8")
    (folder / "limits.yaml").write_text("# the capability's\n", encoding="utf-8")

    for _ in range(2):
        upgraded(tmp_path, "0.2.0/005-the-page-of-real-life-moves-its-styles.sh")

        assert {each.name for each in folder.iterdir()} == {
            "limits.yaml",
            *(old if theirs else ()),
        }
