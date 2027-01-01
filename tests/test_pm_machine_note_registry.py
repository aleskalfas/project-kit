"""The registry of machine-read notes, `schemas/machine-notes.yaml`, against the
library, the readers, the audit log and the corpus it speaks of ([pkit:ADR-119]
point 3)."""

from __future__ import annotations

import ast
import inspect
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

CAPABILITY = Path(__file__).resolve().parents[1] / ".pkit/capabilities/project-management"
SCRIPTS = CAPABILITY / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import audit_log  # noqa: E402
from _lib.machine_notes import writers  # noqa: E402
from _lib.machine_notes.spellings import COMMENT_MARKER, FORMS  # noqa: E402
from scripts.note_corpus import gather  # noqa: E402

from tests.machine_note_readers import READERS  # noqa: E402
from tests.machine_note_scan import opened_in  # noqa: E402


def _schema(name: str) -> dict[str, Any]:
    return YAML(typ="safe").load((CAPABILITY / f"schemas/{name}.yaml").read_text(encoding="utf-8"))


REGISTRY = _schema("machine-notes")
KINDS: dict[str, dict[str, Any]] = REGISTRY["kinds"]
FORMS_BY_NAME = {
    (kind, name): form for kind, entry in KINDS.items() for name, form in entry["forms"].items()
}


def _readers() -> list[tuple[str, dict[str, Any]]]:
    return [(kind, reader) for kind, entry in KINDS.items() for reader in entry.get("readers", ())]


def _defined(at: str) -> bool:
    """Whether the function or the constant ``at`` names exists, or the definition does."""
    if "::" not in at:
        capability, _sep, path = at.partition(":")
        return (CAPABILITY.parent / capability / path).is_file()
    path, _sep, name = at.partition("::")
    names: set[str] = set()
    for node in ast.parse((SCRIPTS / path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names |= {target.id for target in node.targets if isinstance(target, ast.Name)}
    return name in names


# ---- the library -------------------------------------------------------------------


def test_the_registry_and_the_library_hold_the_same_forms() -> None:
    known = {(form.kind, form.name) for form in FORMS} | {(COMMENT_MARKER, "marker")}
    assert set(FORMS_BY_NAME) == known


@pytest.mark.parametrize("form", FORMS, ids=lambda form: f"{form.kind} {form.name}")
def test_each_spelling_opens_as_the_library_reads_it(form: Any) -> None:
    assert opened_in(FORMS_BY_NAME[form.kind, form.name]["spelling"]) == {form.opens}


def test_each_form_says_who_writes_it_or_that_only_an_earlier_release_did() -> None:
    named = {form["writer"] for form in FORMS_BY_NAME.values() if "writer" in form}
    functions = {
        name
        for name, found in inspect.getmembers(writers, inspect.isfunction)
        if found.__module__ == writers.__name__ and not name.startswith("_")
    }
    assert named == functions
    for name, form in FORMS_BY_NAME.items():
        assert ("writer" in form) != form.get("earlier", False), name


@pytest.mark.parametrize("name", FORMS_BY_NAME, ids=" ".join)
def test_a_spelling_carries_the_version_the_registry_gives_it(name: tuple[str, str]) -> None:
    form = FORMS_BY_NAME[name]
    said = re.search(r" v=(\d+) ", form["spelling"])
    assert (int(said[1]) if said else None) == form.get("version")


# ---- names and comment kinds ---------------------------------------------------------


def test_no_kind_takes_an_event_types_name() -> None:
    """A name never repeats, since an older reader filters by it (DEC-101 point 2)."""
    events = set(_schema("audit-log")["events"])
    assert not set(KINDS) & events
    assert not set(REGISTRY["comment_kinds"]) & events


def test_each_comment_kinds_marker_is_of_the_kind_it_names() -> None:
    for name, kind in REGISTRY["comment_kinds"].items():
        (form,) = KINDS[kind["kind"]]["forms"].values()
        if kind["kind"] == COMMENT_MARKER:
            assert kind["marker"] == writers.comment_marker(name)
        else:
            assert kind["marker"] == form["spelling"]


def test_each_marker_let_through_is_a_bare_marker_of_a_kind() -> None:
    spelled = {form["spelling"] for form in FORMS_BY_NAME.values()}
    for entry in REGISTRY["let_through"]:
        assert entry["marker"] in spelled and "=" not in entry["marker"]
        assert ("reader" in entry) == ("ends" in entry)
        assert _defined(entry.get("reader", "review-pr.py::RULINGS"))


# ---- readers and seams ---------------------------------------------------------------


@pytest.mark.parametrize(("kind", "reader"), _readers(), ids=str)
def test_each_reader_is_where_the_registry_puts_it(kind: str, reader: dict[str, Any]) -> None:
    assert _defined(reader["at"]), f"{kind}: {reader['at']}"


def test_each_reader_is_frozen_in_the_tests_or_is_a_prompt() -> None:
    frozen = {covered for reader in READERS for covered in reader.covers}
    prompts = {"review-pr.py::RULINGS", "software-engineering:agents/code-reviewer.md"}
    declared = {f"{kind} {r['at']}" for kind, r in _readers() if r["at"] not in prompts}
    assert frozen == declared


def test_each_readers_and_seams_events_are_the_audit_logs() -> None:
    events = _schema("audit-log")["events"]
    families = {event["family"] for event in events.values()}
    # The build command will write this one; its reader is built ahead (DEC-067).
    ahead = {"build-hand-back"}
    seams = KINDS["audit"]["seams"]
    assert {seam["events"] for seam in seams} == families
    read = {r["events"] for r in KINDS["audit"]["readers"] if "events" in r}
    assert read <= families | set(events) | ahead
    assert families == {audit_log.OWNERSHIP, audit_log.STATE_ISSUE}


# ---- what released writers wrote -------------------------------------------------------


def test_each_granting_kinds_released_lines_are_the_corpuss() -> None:
    """The registry's tails are generated: after a change to the corpus, run
    `uv run python scripts/note_corpus/gather.py tails`."""
    notes = gather.read_corpus()
    granting = gather.granting_kinds(REGISTRY)
    assert granting
    assert "released_tails" not in {
        field for name, kind in KINDS.items() if name not in granting for field in kind
    }
    for name in granting:
        assert KINDS[name]["released_tails"] == gather.released_tails(notes, name), name


def test_a_tail_ends_where_the_provenance_footer_begins() -> None:
    body = "\n".join(
        [
            writers.state_issue("seat", "a"),
            writers.comment_marker("state-marker"),
            writers.provenance_start(),
            writers.audit_key("x", "0"),
        ]
    )
    found = gather.released_tails([gather.Released("v0", "a::b", body)], "state-issue")
    assert found == [["<!-- pkit-state-marker -->"]]


# ---- contract lines --------------------------------------------------------------------


@pytest.mark.parametrize("name", REGISTRY["contract_lines"])
def test_each_contract_line_names_its_record_and_its_reader(name: str) -> None:
    line = REGISTRY["contract_lines"][name]
    for reader in line["readers"]:
        assert _defined(reader), reader
    for record in line["records"]:
        capability, _sep, number = record.partition("#")[0].partition(":")
        decisions = CAPABILITY.parent / capability / "decisions"
        assert list(decisions.glob(f"{number}-*.md")), record


def test_the_typed_lines_are_as_the_body_format_declares_them() -> None:
    typed = _schema("body-format")["typed_lines"]["lines"]
    for name, line in typed.items():
        registered = REGISTRY["contract_lines"][name]
        assert registered["lines"] == line["shapes"]
        assert registered["records"] == line["records"]
        modules = [f"scripts/{reader.partition('::')[0]}" for reader in registered["readers"]]
        assert modules == [line["reader"]]
