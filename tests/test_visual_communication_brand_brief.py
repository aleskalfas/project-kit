"""A brand's brief, `brand-brief.yaml` in a brand's version folder, read in the capability's
format (visual-communication DEC-086 point 5): the check fails one whose binding is missing or
names another schema in a version the project corrects, and asks for attention on it inside a
released version or a copy of a library the capability ships; the full read, which the release
and the capability's own checks of the versions it ships run, refuses one its schema refuses;
the core's data validation refuses a part of intent left out; an edit after the release fails
as any change to a released version does; a brand that holds one draws as it would without it;
and a file of that name in a library that is no brand raises nothing. Run in this process, in a
project in the test's own folder."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from project_kit import data_validate
from tests import visual_communication_producer as producer
from tests.in_process import load
from tests.test_visual_communication_pipeline import drawing_project, list_drawing_libraries
from tests.visual_communication_project import (
    SCHEMAS,
    bound,
    hold_shipped,
    version_folder,
    write,
    yaml_text,
)

checks, full_read, libraries, seam = load(
    "visual-communication", "checks", "full_read", "libraries", "plugins.seam"
)

#: The file a brand's brief lies in, in a brand's version folder.
FILE = "brand-brief.yaml"

#: A brand's brief of its schema's shape, unbound: the person's words in each of its three
#: parts of intent, and their choice among the variants (DEC-086 point 2).
WORDS: dict[str, Any] = {
    "audience": "families and hobby players",
    "feel": "playful but tidy",
    "references": {"admired": [{"name": "Ticket to Ride", "why": "the box art"}], "disliked": []},
    "choice": {"words": "the second one", "label": "warm and bold"},
}

#: The same, bound to its schema.
BRIEF = bound("brand-brief", **WORDS)


@pytest.fixture(autouse=True)
def square() -> Any:
    producer.register(seam)
    yield
    seam.unregister(producer.NAME)


def brand(root: Path) -> Path:
    """The folder of the test brand's version the drawing project holds, not yet released."""
    return version_folder(root, "test-brand", "1.0.0")


def brief_in(folder: Path, data: Any) -> Path:
    """A brand's brief holding `data`, in the version folder `folder`."""
    return write(folder / FILE, yaml_text(data))


def on_briefs(root: Path) -> list[tuple[str, str, str]]:
    """What the check finds on a file named as a brand's brief: each finding's label, its
    level where it lies, and who it names."""
    return [
        (f.code, level, f.who) for f, level in checks.check(root).judged if f.file.endswith(FILE)
    ]


def everything(root: Path) -> list[tuple[str, str, str, str, str]]:
    """Every finding of the check, with its level where it lies."""
    return sorted(
        (f.code, level, f.file, f.where, f.message) for f, level in checks.check(root).judged
    )


def read_in_full(root: Path, name: str) -> list[Any]:
    """What reading the version 1.0.0 of `name` in full finds on a file named as a brand's
    brief (`full_read.read`)."""
    held = libraries.Held(root, "visual")
    found = full_read.read(held, name, libraries.Version(1, 0, 0)).findings
    return [finding for finding in found if finding.file.endswith(FILE)]


# --- the check ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "said"),
    [
        pytest.param(WORDS, "names no schema", id="no-binding"),
        pytest.param(
            {**BRIEF, "pkit_schema": "visual-communication:brief"},
            "names the schema `visual-communication:brief`",
            id="another-schema",
        ),
    ],
)
def test_a_brand_brief_of_no_binding_or_another_fails_in_a_brand_not_yet_released(
    tmp_path: Path, data: dict[str, Any], said: str
) -> None:
    root = drawing_project(tmp_path, picture=False)
    brief_in(brand(root), data)
    found = [(f, level) for f, level in checks.check(root).judged if f.file.endswith(FILE)]
    assert [(f.code, level, f.library) for f, level in found] == [
        ("binding", "fails", "test-brand@1.0.0")
    ]
    assert said in found[0][0].message


def test_a_brand_brief_of_no_binding_in_a_released_brand_asks_its_owner_for_attention(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False)
    brief_in(brand(root), WORDS)
    list_drawing_libraries(root, released=True)
    releaser = (
        "the releaser of `test-brand` (at `test-brand/brand`), who corrects it in a new release"
    )
    assert on_briefs(root) == [("binding", "attention", releaser)]


def test_a_brand_brief_of_no_binding_in_a_shipped_brands_copy_names_whoever_maintains_it(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False)
    held = hold_shipped(root, "neutral")
    brief_in(version_folder(root, "neutral", held.version), WORDS)
    found = on_briefs(root)
    assert [(code, level) for code, level, _ in found] == [("binding", "attention")]
    assert found[0][2].startswith("whoever maintains the capability, who corrects `neutral`")


def test_a_brand_brief_edited_in_a_released_brand_fails_as_the_version_changed(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False)
    path = brief_in(brand(root), BRIEF)
    list_drawing_libraries(root, released=True)
    brief_in(brand(root), {**BRIEF, "feel": "calm and spare"})
    changed = [
        (f.library, level) for f, level in checks.check(root).judged if f.code == "library-changed"
    ]
    assert changed == [("test-brand@1.0.0", "fails")]
    assert path.is_file()


def test_a_brand_that_holds_a_brand_brief_draws_as_it_would_without_it(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    without = everything(root)
    brief_in(brand(root), BRIEF)
    assert everything(root) == without


def test_a_file_of_that_name_in_a_library_that_is_no_brand_raises_nothing(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    brief_in(version_folder(root, "tests", "1.0.0"), WORDS)
    assert on_briefs(root) == []
    assert read_in_full(root, "tests") == []


# --- the full read ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "label", "said"),
    [
        pytest.param(
            {key: value for key, value in BRIEF.items() if key != "feel"},
            "schema-refused",
            "'feel' is a required property",
            id="no-feel",
        ),
        pytest.param({**BRIEF, "fele": "calm"}, "schema-refused", "'fele'", id="an-unknown-key"),
        pytest.param(WORDS, "binding", "names no schema", id="no-binding"),
    ],
)
def test_the_full_read_of_a_brand_refuses_a_brand_brief_out_of_shape(
    tmp_path: Path, data: dict[str, Any], label: str, said: str
) -> None:
    root = drawing_project(tmp_path, picture=False)
    brief_in(brand(root), data)
    found = read_in_full(root, "test-brand")
    assert found != []
    assert {finding.code for finding in found} == {label}
    assert all(finding.level == "fails" for finding in found)
    assert any(said in finding.message for finding in found)


def test_the_full_read_of_a_brand_takes_a_brand_brief_of_its_shape(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    brief_in(brand(root), BRIEF)
    assert read_in_full(root, "test-brand") == []


# --- the core's data validation -----------------------------------------------------------------


def test_the_cores_data_validation_refuses_a_brand_brief_with_a_part_of_intent_left_out(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False)
    shutil.copytree(
        SCHEMAS,
        root / ".pkit" / "capabilities" / "visual-communication" / "schemas",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    path = brief_in(brand(root), BRIEF)
    assert data_validate.validate_data_file(path, root) == []
    brief_in(brand(root), {key: value for key, value in BRIEF.items() if key != "audience"})
    issues = data_validate.validate_data_file(path, root)
    assert any("'audience' is a required property" in issue.message for issue in issues)
