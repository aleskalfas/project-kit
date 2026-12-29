"""One writer for each form of a wait, one reader of the relation ([pkit:ADR-109]
point 8).

An issue's waits are written in one place for each form, and read in one:

- **On writes.** No script but the link writer (`_lib/wait_links`) builds a write of
  the blocked-by relation in any of GitHub's forms: a write to its REST path, either
  GraphQL mutation, or a `gh` flag that adds or removes a relation at filing or at an
  edit, the blocking side among them, since a link written from the other issue is
  the same wait. No script but the section writer (`_lib/wait_lines`) builds a typed
  line or the declaration.
- **On reads.** No script but the waits seam's reader (`_lib/waits`) asks for the
  relation, by its REST path or as a field of a listing, and no script but the
  section reader (`_lib/body_sections`) parses a typed line: a script that carries
  the label as text, or a pattern of it, builds or reads such a line itself.

Each failure says what to call instead, and the reader is held to the number of
hits it carries today, so a write added beside its read fails the guard rather than
riding in under the read's exemption. They are guards of their own, not a widening
of ADR-031's or ADR-035's.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"

LINK_WRITER = "_lib/wait_links.py"
SECTION_WRITER = "_lib/wait_lines.py"
READER = "_lib/waits.py"

#: A write of the relation: a GraphQL mutation, or a `gh` flag that writes it.
_WRITE = re.compile(
    r"\b(?:add|remove)Block(?:edBy|ing)\b"
    r"|(?<![\w-])--(?:add-|remove-)?block(?:ed-by|ing)\b"
)
#: The relation's REST path, read or written.
_PATH = re.compile(r"dependencies/block(?:ed_by|ing)\b")
#: The relation asked for as a field of a listing, or as a connection of a GraphQL
#: selection.
_FIELD = re.compile(
    r"(?:^|,)(?:blockedBy|blocking)(?:,|$)"
    r"|\b(?:blockedBy|blocking)\s*(?:\(\s*(?:first|last|after|before)\s*:|\{)"
)
#: A typed line's label before its colon, as text or as a pattern; or the label alone.
_LINE = re.compile(r"blocked(?:\s+|\\s[+*]?)by(?:\s*|\\s[+*]?):", re.IGNORECASE)
_LABEL = re.compile(r"^\s*blocked\s+by\s*$", re.IGNORECASE)

#: The reader reads the relation by its REST path once, and names its field once.
READER_PATHS = 1
READER_FIELDS = 1

_WRITE_INSTEAD = (
    "write or remove a blocked-by link through `_lib/wait_writes` (`Writer.add`, "
    "`Writer.remove`), whose checks and order every wait passes, and which writes the "
    "link through `_lib/wait_links`"
)
_LINE_INSTEAD = (
    "build a typed line or the declaration through `_lib/wait_lines` (`write`, or "
    "`typed_text` and `declaration_text` for a message), and read one through "
    "`_lib/waits.section`, which reads it through `_lib/body_sections`"
)
_READ_INSTEAD = (
    "read an issue's waits through `_lib/waits` (`Reader.read`, `Reader.read_listing`, "
    "`waits.list_issues`)"
)


def _scripts() -> list[Path]:
    return sorted(SCRIPTS.rglob("*.py"))


def _name(path: Path) -> str:
    return path.relative_to(SCRIPTS).as_posix() if path.is_relative_to(SCRIPTS) else path.name


def _docstrings(tree: ast.AST) -> set[int]:
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                found.add(id(body[0].value))
    return found


def _strings(path: Path) -> Iterator[tuple[int, str]]:
    """Each string literal of ``path`` but its docstrings, with its line: prose that
    names the forms is no write and no reading."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = _docstrings(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) not in docstrings:
                yield node.lineno, node.value


def _label_joins(path: Path) -> Iterator[int]:
    """The line of each f-string that places a name `LABEL` before a colon, as a
    typed line is built from its label."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.JoinedStr):
            continue
        for value, after in zip(node.values, node.values[1:], strict=False):
            named = isinstance(value, ast.FormattedValue) and (
                (isinstance(value.value, ast.Name) and value.value.id == "LABEL")
                or (isinstance(value.value, ast.Attribute) and value.value.attr == "LABEL")
            )
            if (
                named
                and isinstance(after, ast.Constant)
                and str(after.value).lstrip().startswith(":")
            ):
                yield node.lineno


def _hits(path: Path, pattern: re.Pattern[str]) -> list[str]:
    return [
        f"{_name(path)}:{line}: {text!r}" for line, text in _strings(path) if pattern.search(text)
    ]


def _line_hits(path: Path) -> list[str]:
    found = [
        f"{_name(path)}:{line}: {text!r}"
        for line, text in _strings(path)
        if _LINE.search(text) or _LABEL.match(text)
    ]
    found += [f"{_name(path)}:{line}: f-string of LABEL and a colon" for line in _label_joins(path)]
    return found


def test_the_detectors_know_each_form_from_prose() -> None:
    for text in ("addBlockedBy", "removeBlocking", "--add-blocked-by", "--blocking"):
        assert _WRITE.search(text), text
    for text in ("blocked-by links", "--no-blocking-thing-at-all-x", "add_blocked_by"):
        assert not _WRITE.search(text), text
    assert _FIELD.search("number,title,blockedBy") and _FIELD.search("blocking")
    for text in ("nodes{number blockedBy(first:50){totalCount}}", "blocking { nodes { url } }"):
        assert _FIELD.search(text), text
    assert not _FIELD.search("the most blocking verdict")
    assert not _FIELD.search("the blocking (open) wait")
    for text in ("- Blocked by: #", r"blocked\s+by\s*:", "Blocked by:", "Blocked by"):
        assert _LINE.search(text) or _LABEL.match(text), text
    for text in ("#10 linked as blocked by #20", "blocked-by link"):
        assert not (_LINE.search(text) or _LABEL.match(text)), text


def test_no_script_but_the_link_writer_builds_a_write_of_the_relation() -> None:
    offenders = [
        hit for path in _scripts() if _name(path) != LINK_WRITER for hit in _hits(path, _WRITE)
    ]
    offenders += [
        hit
        for path in _scripts()
        if _name(path) not in (LINK_WRITER, READER)
        for hit in _hits(path, _PATH)
    ]
    assert not offenders, (
        "a script builds a write of the blocked-by relation:\n  "
        + "\n  ".join(offenders)
        + f"\n{_WRITE_INSTEAD}."
    )


def test_the_reader_reads_the_relation_once_and_writes_none() -> None:
    """The reader is excepted for its read alone: a second use of the REST path
    beside it, such as a write, fails."""
    hits = _hits(SCRIPTS / READER, _PATH)
    assert len(hits) == READER_PATHS, (
        f"{READER} names the relation's REST path {len(hits)} time(s), excepted for "
        f"{READER_PATHS}:\n  " + "\n  ".join(hits) + f"\n{_WRITE_INSTEAD}."
    )


def test_no_script_but_the_reader_asks_for_the_relation_in_a_listing() -> None:
    offenders = [hit for path in _scripts() if _name(path) != READER for hit in _hits(path, _FIELD)]
    assert not offenders, (
        "a script asks for the blocked-by relation itself:\n  "
        + "\n  ".join(offenders)
        + f"\n{_READ_INSTEAD}."
    )
    assert len(_hits(SCRIPTS / READER, _FIELD)) == READER_FIELDS


def test_no_script_but_the_section_writer_builds_or_reads_a_typed_line_itself() -> None:
    offenders = [
        hit for path in _scripts() if _name(path) != SECTION_WRITER for hit in _line_hits(path)
    ]
    assert not offenders, (
        "a script builds or reads a typed line or the declaration itself:\n  "
        + "\n  ".join(offenders)
        + f"\n{_LINE_INSTEAD}."
    )


@pytest.mark.parametrize(
    ("name", "found"),
    [(LINK_WRITER, lambda path: _hits(path, _PATH)), (SECTION_WRITER, _line_hits)],
)
def test_the_guards_see_what_they_guard(name: str, found) -> None:
    """Each writer does carry what its guard looks for, so a guard that no longer
    sees its writer is noticed."""
    assert found(SCRIPTS / name), name


def test_each_guard_fails_a_script_that_breaks_it(tmp_path: Path) -> None:
    script = tmp_path / "offender.py"
    script.write_text(
        'LABEL = "Blocked by"\n'
        'argv = ["gh", "issue", "edit", "1", "--add-blocked-by", "2"]\n'
        'path = f"repos/{{owner}}/{{repo}}/issues/{1}/dependencies/blocked_by"\n'
        'fields = "number,blockedBy"\n'
        'line = f"- {LABEL}: #2"\n',
        encoding="utf-8",
    )
    assert _hits(script, _WRITE) == ["offender.py:2: '--add-blocked-by'"]
    assert len(_hits(script, _PATH)) == 1
    assert _hits(script, _FIELD) == ["offender.py:4: 'number,blockedBy'"]
    assert _line_hits(script) == [
        "offender.py:1: 'Blocked by'",
        "offender.py:5: f-string of LABEL and a colon",
    ]
