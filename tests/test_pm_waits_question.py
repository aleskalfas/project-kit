"""The install's question of the key that turns the checks of waits on —
`_lib/waits_question` ([project-management:DEC-085-issue-waits] point 11,
[pkit:ADR-109] point 10).

The question shows what the read of the tracker found, and its default answer is on
only where that read was whole and found no open issue. With nobody to ask, only the
flag answers it. The answer is recorded in the key, added to the configuration with
every other byte kept, and never written over a key the project holds.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import load

(waits_question,) = load("project-management", "waits_question")

REPO = "acme/widget"
STATE_ISSUE = "<!-- pkit:state-issue v=1 key=seat-planner -->\n"


def _listing(rows: list[dict[str, Any]] | None, *, calls: list[list[str]] | None = None):
    """A `gh` that answers `gh issue list` with ``rows``, or fails where None."""

    def gh(argv: list[str], config: Any = None, **_: Any) -> subprocess.CompletedProcess[str]:
        if calls is not None:
            calls.append(list(argv))
        if rows is None:
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps(rows), "")

    return gh


def _issue(number: int, body: str = "") -> dict[str, Any]:
    return {"number": number, "body": body}


# ---- the read of the tracker ----------------------------------------------------------


def test_a_tracker_with_no_open_issue_is_read_whole_and_empty() -> None:
    calls: list[list[str]] = []
    read = waits_question.read_tracker({}, gh_call=_listing([], calls=calls))
    assert (read.open_issues, read.whole, read.empty) == (0, True, True)
    assert read.found(REPO) == "`acme/widget` has no open issue."
    [argv] = calls
    assert argv[:3] == ["gh", "issue", "list"] and "--state" in argv and "open" in argv


def test_open_issues_are_counted_and_a_state_issue_is_none_of_them() -> None:
    rows = [_issue(1), _issue(2), _issue(3, STATE_ISSUE)]
    read = waits_question.read_tracker({}, gh_call=_listing(rows))
    assert (read.open_issues, read.whole, read.empty) == (2, True, False)
    assert read.found(REPO) == "`acme/widget` has 2 open issues."


def test_a_tracker_holding_only_a_state_issue_holds_no_open_issue() -> None:
    read = waits_question.read_tracker({}, gh_call=_listing([_issue(3, STATE_ISSUE)]))
    assert read.empty


def test_a_listing_that_reaches_its_limit_is_not_whole() -> None:
    read = waits_question.read_tracker({}, gh_call=_listing([_issue(1), _issue(2)]), limit=2)
    assert (read.open_issues, read.whole, read.empty) == (2, False, False)
    assert "at least 2 open issues" in read.found(REPO)
    assert "reached its limit of 2" in read.found(REPO)


def test_a_listing_that_fails_is_not_whole_and_says_why() -> None:
    read = waits_question.read_tracker({}, gh_call=_listing(None))
    assert (read.open_issues, read.whole, read.empty) == (None, False, False)
    assert read.found(REPO).startswith("The open issues of `acme/widget` could not be read (")
    assert "HTTP 502" in read.found(REPO)


def test_a_missing_gh_is_a_read_that_failed() -> None:
    def gone(*_a: Any, **_k: Any) -> Any:
        raise FileNotFoundError(2, "No such file or directory", "gh")

    read = waits_question.read_tracker({}, gh_call=gone)
    assert (read.open_issues, read.whole) == (None, False)
    assert "`gh` is not on PATH" in read.found(REPO)


# ---- the question and its default ---------------------------------------------------


EMPTY = waits_question.TrackerRead(0, True)
BUSY = waits_question.TrackerRead(12, True)
UNREAD = waits_question.TrackerRead(None, False, "gh exited 1")


def test_over_an_empty_tracker_the_default_is_on() -> None:
    said = waits_question.question(EMPTY, REPO)
    assert "`acme/widget` has no open issue. Nothing needs converting first." in said
    assert said.endswith("Turn the checks of waits on? [Y/n]: ")


@pytest.mark.parametrize("read", [BUSY, UNREAD], ids=["open-issues", "unread"])
def test_elsewhere_the_default_is_off_and_the_question_points_to_the_conversion(read) -> None:
    said = waits_question.question(read, REPO)
    assert read.found(REPO) in said
    assert "`pkit pm convert-waits --out <file>`" in said
    assert "`waits_checks: true`" in said
    assert said.endswith("Turn the checks of waits on now? [y/N]: ")


def _asked(*replies: str):
    """A prompt that answers each of ``replies`` in turn, and records each prompt."""
    prompts: list[str] = []
    queue = list(replies)

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        if not queue:
            raise EOFError
        return queue.pop(0)

    return ask, prompts


@pytest.mark.parametrize(
    ("read", "reply", "value"),
    [
        (EMPTY, "", True),
        (BUSY, "", False),
        (UNREAD, "", False),
        (BUSY, "y", True),
        (EMPTY, "no", False),
    ],
    ids=["empty-default", "busy-default", "unread-default", "yes", "no"],
)
def test_the_person_at_a_terminal_answers(read, reply, value) -> None:
    ask, prompts = _asked(reply)
    got = waits_question.answer(read, REPO, flag=None, asking=True, at_terminal=True, ask=ask)
    assert got.value is value
    assert prompts == [waits_question.question(read, REPO)]


def test_a_reply_that_is_neither_yes_nor_no_asks_again() -> None:
    ask, prompts = _asked("maybe", "y")
    got = waits_question.answer(BUSY, REPO, flag=None, asking=True, at_terminal=True, ask=ask)
    assert got.value is True
    assert prompts[1] == "Please answer y or n: "


def test_the_end_of_input_records_nothing() -> None:
    ask, _ = _asked()
    got = waits_question.answer(EMPTY, REPO, flag=None, asking=True, at_terminal=True, ask=ask)
    assert got.value is None
    assert "stay off" in got.said


def test_with_nobody_at_a_terminal_nothing_is_recorded_and_the_flag_is_named() -> None:
    ask, prompts = _asked("y")
    got = waits_question.answer(EMPTY, REPO, flag=None, asking=True, at_terminal=False, ask=ask)
    assert got.value is None and prompts == []
    assert "nobody was at a terminal" in got.said
    assert "`acme/widget` has no open issue." in got.said
    assert "--waits-checks" in got.said


@pytest.mark.parametrize("value", [True, False])
def test_the_flag_is_the_answer_and_nothing_is_asked(value) -> None:
    ask, prompts = _asked("n" if value else "y")
    got = waits_question.answer(None, REPO, flag=value, asking=True, at_terminal=True, ask=ask)
    assert got.value is value and prompts == []


def test_a_run_that_is_not_the_install_asks_nothing() -> None:
    ask, prompts = _asked("y")
    got = waits_question.answer(EMPTY, REPO, flag=None, asking=False, at_terminal=True, ask=ask)
    assert (got.value, got.said, prompts) == (None, "", [])


# ---- the key written ------------------------------------------------------------------


CONFIG = "# The project's config.\nschema_version: 2\n\ngh:\n  host: github.com  # kept\n"


@pytest.mark.parametrize("value", [True, False])
def test_the_answer_is_added_as_the_key_and_every_other_byte_kept(tmp_path, value) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    waits_question.write(path, value)
    text = path.read_text(encoding="utf-8")
    assert text.startswith(CONFIG)
    assert text.endswith(f"\nwaits_checks: {'true' if value else 'false'}\n")
    assert YAML(typ="safe").load(text) == {
        "schema_version": 2,
        "gh": {"host": "github.com"},
        "waits_checks": value,
    }


def test_a_file_with_no_newline_at_its_end_and_crlf_lines_keeps_them(tmp_path) -> None:
    path = tmp_path / "config.yaml"
    path.write_bytes(b"schema_version: 2\r\nworkstreams: []")
    waits_question.write(path, True)
    raw = path.read_bytes()
    assert raw.startswith(b"schema_version: 2\r\nworkstreams: []\r\n")
    assert b"\nwaits_checks: true" in raw
    assert b"\n" not in raw.replace(b"\r\n", b"")
    assert YAML(typ="safe").load(raw.decode()) == {
        "schema_version": 2,
        "workstreams": [],
        "waits_checks": True,
    }


@pytest.mark.parametrize("held", ["true", "false"])
def test_a_key_the_project_holds_is_never_written_over(tmp_path, held) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(f"schema_version: 2\nwaits_checks: {held}\n", encoding="utf-8")
    with pytest.raises(waits_question.Refused, match="already holds `waits_checks`"):
        waits_question.write(path, held != "true")
    assert path.read_text(encoding="utf-8") == f"schema_version: 2\nwaits_checks: {held}\n"


def test_a_file_that_would_not_read_back_is_left_as_it_was(tmp_path) -> None:
    # A document ended by `...` makes what follows it a second document.
    path = tmp_path / "config.yaml"
    original = "schema_version: 2\n...\n"
    path.write_text(original, encoding="utf-8")
    with pytest.raises(waits_question.Refused):
        waits_question.write(path, True)
    assert path.read_text(encoding="utf-8") == original


def test_a_file_that_holds_no_mapping_is_refused(tmp_path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(waits_question.Refused, match="does not hold a mapping"):
        waits_question.write(path, True)


def test_holds_key_tells_any_value_from_none() -> None:
    assert waits_question.holds_key({"waits_checks": False})
    assert not waits_question.holds_key({"schema_version": 2})
