"""The typed lines `body-format.yaml` lists, held to the code that reads and writes them.

The schema's `typed_lines` names every typed line a command reads in an issue's
body, each with its shape, its section, its defining record and its reader, and
says that each is written plain. These tests hold the list to the modules: each
reader is there, each section and label is the one its reader reads, each line a
command writes takes a shape the list gives, and each line marked as read with a
list marker is read so by its reader.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import load

(body_parent_ref, build_claims, wait_lines, waits) = load(
    "project-management", "body_parent_ref", "build_claims", "wait_lines", "waits"
)

CAPABILITY_ROOT = (
    Path(__file__).resolve().parent.parent / ".pkit" / "capabilities" / "project-management"
)
MARKERS = ("- ", "* ", "+ ", "1. ", "2) ")


@pytest.fixture(scope="module")
def lines() -> dict[str, Any]:
    """The schema's typed lines, as shipped."""
    path = CAPABILITY_ROOT / "schemas" / "body-format.yaml"
    return YAML(typ="safe").load(path.read_text(encoding="utf-8"))["typed_lines"]["lines"]


def _matches(shape: str, line: str) -> bool:
    """Whether ``line`` takes ``shape``, each `<...>` standing for one value."""
    parts = re.split(r"<[^>]+>", shape)
    return re.fullmatch(r".+?".join(re.escape(part) for part in parts), line) is not None


def test_the_list_holds_the_four_typed_lines_each_read_by_a_module_that_is_there(
    lines: dict[str, Any],
) -> None:
    assert set(lines) == {"parent", "blocked-by", "builds", "watches"}
    for entry in lines.values():
        assert (CAPABILITY_ROOT / entry["reader"]).is_file()


def test_each_section_and_label_is_the_one_its_reader_reads(lines: dict[str, Any]) -> None:
    assert lines["blocked-by"]["section"] == f"## {waits.SECTION}"
    assert lines["builds"]["section"] == lines["watches"]["section"] == f"## {build_claims.SECTION}"
    assert all(shape.startswith(f"{waits.LABEL}:") for shape in lines["blocked-by"]["shapes"])
    assert lines["builds"]["shapes"] == [f"{build_claims.BUILDS}: <point>"]
    assert lines["watches"]["shapes"] == [f"{build_claims.WATCHES}: <start>"]


def test_each_line_a_command_writes_takes_a_shape_the_list_gives(lines: dict[str, Any]) -> None:
    blocked_by = lines["blocked-by"]["shapes"]
    for written in (wait_lines.typed_line(20), wait_lines.declaration_line()):
        assert any(_matches(shape, written) for shape in blocked_by), written
    parent = lines["parent"]["shapes"]
    issue_line = body_parent_ref.issue_parent_line("EPIC: #<N> or Umbrella: #<N>", 42, "Umbrella")
    for written in (issue_line.line, body_parent_ref.milestone_line(6)):
        assert any(_matches(shape, written) for shape in parent), written


@pytest.mark.parametrize("marker", MARKERS)
def test_a_line_typed_with_a_list_marker_is_read_as_one_written_plain(
    lines: dict[str, Any], marker: str
) -> None:
    assert lines["blocked-by"]["list_marker_read"]
    deps = "Feature: #5\n\n## Dependencies\n\n{}Blocked by: #20\n{}Blocked by: nothing\n"
    plain, marked = (waits.section(deps.format(m, m), own=10) for m in ("", marker))
    assert [t.issue for t in marked.typed] == [t.issue for t in plain.typed] == [20]
    assert len(marked.declarations) == len(plain.declarations) == 1

    assert lines["builds"]["list_marker_read"] and lines["watches"]["list_marker_read"]
    claims = "## What\n\nx\n\n## Deferred builds\n\n{}Builds: PRJ-012#4\n{}Watches: once\n"
    plain_claims, marked_claims = (build_claims.read(claims.format(m, m)) for m in ("", marker))
    assert marked_claims.points == plain_claims.points == ("PRJ-012#4",)
    assert [w.start for w in marked_claims.watches] == [w.start for w in plain_claims.watches]


def test_the_parent_line_is_read_only_as_written_plain(lines: dict[str, Any]) -> None:
    assert not lines["parent"]["list_marker_read"]
    assert body_parent_ref.named_issue("Feature: #5\n\n## What\n") == 5
    assert body_parent_ref.named_issue("- Feature: #5\n\n## What\n") is None
