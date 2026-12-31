"""What an open scratchpad note says of its thinking, and the folder that moves with
it (COR-086): the go, the next question, what was produced, and the listing."""

from __future__ import annotations

import datetime as _dt
import io
import os
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest
from click.testing import CliRunner, Result
from ruamel.yaml import YAML

import project_kit.cli as cli_mod
import project_kit.report as rep
from project_kit import scratchpad_commands, scratchpads
from project_kit.acting_account import Reading
from project_kit.cli import main
from project_kit.document_parts import body_headings
from project_kit.validators import Finding
from tests.fake_processes import DECLARED, project

TODAY = _dt.date(2026, 12, 31)
NAME = "2026-12-31-cache-layer"

HEADINGS = [
    "What is settled",
    "What we want, and why now",
    "What we know",
    "The possibilities",
    "What we believe, and what would show it wrong",
    "What may be tried or built",
]


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Callable[[_dt.date], None]:
    def set_to(day: _dt.date) -> None:
        monkeypatch.setattr(scratchpads, "_today", day.isoformat)
        monkeypatch.setattr(scratchpads, "_today_date", lambda: day)
        monkeypatch.setattr(scratchpad_commands, "_today", lambda: day)

    return set_to


@pytest.fixture
def root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock: Callable[[_dt.date], None]
) -> Path:
    """A project whose one adapter declares how a command finds its session."""
    made = project(tmp_path, {"h": DECLARED})
    for state in ("active", "done", "dropped"):
        (made / ".pkit" / "scratchpad" / state).mkdir(parents=True)
    monkeypatch.chdir(made)
    monkeypatch.delenv("HARNESS_PID", raising=False)
    clock(TODAY)
    return made


@pytest.fixture
def posted(at_a_terminal: None, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Each report's body as GitHub would get it, from a person signed in there."""
    sent: list[str] = []

    def post(target: str, **fields: str) -> str:
        sent.append(fields["body"])
        return "https://github.com/aleskalfas/project-kit/issues/700"

    account = Reading(account="tester", kind="user", login="tester")
    monkeypatch.setattr(cli_mod, "_resolve_report_context", lambda *a, **k: (None, None))
    monkeypatch.setattr(rep, "gh_authenticated", lambda: True)
    monkeypatch.setattr(rep, "posting_account", lambda: account)
    monkeypatch.setattr(rep, "ensure_kind_label", lambda *a, **k: True)
    monkeypatch.setattr(rep, "file_report_via_gh", post)
    return sent


def _report_the_note() -> Result:
    report = ["report", "feedback", "--title", "t", "--body", "b", "--file"]
    return CliRunner().invoke(main, [*report, "--scratchpad", "cache-layer"], input="y\n")


def _pkit(*args: str) -> Result:
    return CliRunner().invoke(main, list(args))


def _ran(*args: str) -> str:
    result = _pkit(*args)
    assert result.exit_code == 0, result.output
    return result.output


def _refused(*args: str) -> str:
    result = _pkit(*args)
    assert result.exit_code != 0, result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)
    return result.output


def _area(root: Path) -> Path:
    return root / ".pkit" / "scratchpad"


def _write(root: Path, state: str, name: str, text: str) -> Path:
    path = _area(root) / state / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _note_with_folder(root: Path) -> Path:
    """A stamped note with two files in the folder beside it."""
    _ran("new", "scratchpad", "cache-layer")
    _write(root, "active", f"{NAME}/evidence.md", "what we measured\n")
    _write(root, "active", f"{NAME}/pictures/plan.txt", "a plan\n")
    return _area(root) / "active" / f"{NAME}.md"


def _files(root: Path) -> dict[str, str]:
    """Every file of the area with what it holds."""
    area = _area(root)
    return {
        path.relative_to(area).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(area.rglob("*"))
        if path.is_file()
    }


def _front(note: Path) -> dict[str, object]:
    return YAML(typ="safe").load(note.read_text(encoding="utf-8").split("---\n", 2)[1])


# --- a new note ----------------------------------------------------------------


def test_a_new_note_holds_the_headings_each_empty_but_for_a_comment(root: Path) -> None:
    _ran("new", "scratchpad", "cache-layer")
    content = (_area(root) / "active" / f"{NAME}.md").read_text(encoding="utf-8")
    title, *sections = body_headings(content)
    assert title.title == "Cache layer"
    assert [section.title for section in sections] == HEADINGS
    for section, after in zip(sections, [*sections[1:], None], strict=True):
        text = content[section.start : after.start if after else None].split("\n", 1)[1].strip()
        assert text.startswith("<!--") and text.endswith("-->")
        assert text.count("<!--") == 1


# --- the go --------------------------------------------------------------------


def test_a_go_is_added_last_under_its_heading_and_leaves_the_earlier_one(root: Path) -> None:
    text = (
        "---\nstarted: 2026-12-01\n---\n\n# Cache\n\n## What may be tried or built\n\n"
        "Words of ours.\n\n### A smaller heading\n\n## Later\n\nThe end.\n"
    )
    note = _write(root, "active", f"{NAME}.md", text)
    _ran("scratchpad", "go", "cache-layer", "--covers", "the digest key", "--said", "yes, try it")
    first = note.read_text(encoding="utf-8")
    _ran("scratchpad", "go", "cache-layer", "--covers", "both", "--said", "go on\n\n## with both")
    content = note.read_text(encoding="utf-8")

    entry = (
        "**2026-12-31, entered by an agent.** Covers: the digest key\n\n> yes, try it\n"
        "\n**2026-12-31, entered by an agent.** Covers: both\n\n> go on\n>\n> ## with both\n"
    )
    assert content == text.replace(
        "### A smaller heading\n", f"### A smaller heading\n\n{entry.rstrip()}\n"
    )
    assert first in content.replace(entry[entry.index("\n**") :], "")


def test_a_go_adds_its_heading_to_a_note_that_lacks_it(root: Path) -> None:
    note = _write(root, "active", f"{NAME}.md", "---\nstarted: 2026-12-01\n---\n\n# Cache\n")
    _ran("scratchpad", "go", "cache-layer", "--covers", "the digest key", "--said", "yes")
    content = note.read_text(encoding="utf-8")
    assert content.startswith("---\nstarted: 2026-12-01\n---\n\n# Cache\n")
    assert [h.title for h in body_headings(content)] == ["Cache", "What may be tried or built"]
    assert content.endswith("Covers: the digest key\n\n> yes\n")


class _Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


@pytest.mark.parametrize(
    ("in_session", "declaration", "who"),
    [
        (False, DECLARED, "the person at a terminal"),
        (True, DECLARED, "an agent"),
        (False, "schema_version: 99\n", "an agent"),
    ],
    ids=["a terminal alone", "a session's terminal", "a declaration that does not read"],
)
def test_a_go_is_a_person_s_only_at_a_terminal_and_in_no_harness_session(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    in_session: bool,
    declaration: str,
    who: str,
) -> None:
    (root / ".pkit" / "adapters" / "h" / "session.yaml").write_text(declaration, encoding="utf-8")
    _ran("new", "scratchpad", "cache-layer")
    if in_session:
        monkeypatch.setenv("HARNESS_PID", str(os.getpid()))
    monkeypatch.setattr(sys, "stdin", _Terminal())
    monkeypatch.setattr(sys, "stdout", _Terminal())
    go = ["scratchpad", "go", "cache-layer", "--covers", "the digest key", "--said", "yes"]
    main(go, standalone_mode=False)
    content = (_area(root) / "active" / f"{NAME}.md").read_text(encoding="utf-8")
    assert f"**2026-12-31, entered by {who}.** Covers: the digest key" in content


@pytest.mark.parametrize(("covers", "said"), [(" ", "yes"), ("the digest key", "\n")])
def test_a_go_with_no_words_or_no_ideas_is_refused(root: Path, covers: str, said: str) -> None:
    _ran("new", "scratchpad", "cache-layer")
    before = _files(root)
    assert "empty" in _refused(
        "scratchpad", "go", "cache-layer", "--covers", covers, "--said", said
    )
    assert _files(root) == before


# --- the next question -----------------------------------------------------------


def test_the_next_question_keeps_its_day_until_it_changes(
    root: Path, clock: Callable[[_dt.date], None]
) -> None:
    _ran("new", "scratchpad", "cache-layer")
    note = _area(root) / "active" / f"{NAME}.md"
    question = "Which of the two: a digest, or a date? " + "It matters: both cost. " * 8
    asked = " ".join(question.split())
    _ran("scratchpad", "next", "cache-layer", question, "--for", "person")
    assert _front(note).get("next") == {"question": asked, "for": "person", "since": TODAY}
    body = note.read_text(encoding="utf-8").split("---\n", 2)[2]

    clock(TODAY + _dt.timedelta(days=3))
    before = note.read_text(encoding="utf-8")
    assert "nothing to do" in _ran("scratchpad", "next", "cache-layer", asked, "--for", "person")
    assert note.read_text(encoding="utf-8") == before
    _ran("scratchpad", "next", "cache-layer", asked, "--for", "agent")
    assert _front(note).get("next") == {"question": asked, "for": "agent", "since": TODAY}

    out = _ran("scratchpad", "next", "cache-layer", "Who pays?", "--for", "person")
    assert f"before: {asked}" in out
    later = {"question": "Who pays?", "for": "person", "since": TODAY + _dt.timedelta(days=3)}
    assert _front(note).get("next") == later

    _ran("scratchpad", "next", "cache-layer", "--none")
    assert "next" not in _front(note)
    assert note.read_text(encoding="utf-8").split("---\n", 2)[2] == body
    assert "nothing to do" in _ran("scratchpad", "next", "cache-layer", "--none")


@pytest.mark.parametrize(
    "args", [(), ("Why?",), ("--for", "agent"), ("Why?", "--none"), ("--none", "--for", "agent")]
)
def test_next_takes_a_question_with_its_audience_or_none(root: Path, args: Sequence[str]) -> None:
    _ran("new", "scratchpad", "cache-layer")
    before = _files(root)
    assert "--none" in _refused("scratchpad", "next", "cache-layer", *args)
    assert _files(root) == before


# --- what it produced -------------------------------------------------------------


def test_what_a_note_produced_gathers_and_retiring_adds_to_it(root: Path) -> None:
    _ran("new", "scratchpad", "cache-layer")
    _ran("scratchpad", "next", "cache-layer", "Who pays?", "--for", "person")
    _ran("scratchpad", "produced", "cache-layer", "PRJ-012", "owner/repo#7", "PRJ-012")
    note = _area(root) / "active" / f"{NAME}.md"
    assert _front(note).get("produced") == ["PRJ-012", "owner/repo#7"]
    assert "nothing to do" in _ran("scratchpad", "produced", "cache-layer", "PRJ-012")
    _ran("scratchpad", "done", "cache-layer", "--produced", "owner/repo#7", "--produced", "a.md")
    retired = _front(_area(root) / "done" / f"{NAME}.md")
    assert retired["produced"] == ["PRJ-012", "owner/repo#7", "a.md"]
    assert "next" not in retired


def test_dropping_a_note_removes_its_next_question(root: Path) -> None:
    held = "next:\n  question: Who pays?\n  for: person\n  since: 2026-12-30\n"
    _write(root, "active", f"{NAME}.md", f"---\nstarted: 2026-12-01\n{held}---\n\n# Cache\n")
    _ran("scratchpad", "drop", "cache-layer")
    assert set(_front(_area(root) / "dropped" / f"{NAME}.md")) == {"started", "retired"}


# --- what the three share -----------------------------------------------------------

WRITES = [
    ("go", ("--covers", "the digest key", "--said", "yes")),
    ("next", ("Who pays?", "--for", "person")),
    ("produced", ("PRJ-012",)),
]


@pytest.mark.parametrize(("verb", "args"), WRITES)
def test_a_dry_run_writes_nothing(root: Path, verb: str, args: Sequence[str]) -> None:
    _ran("new", "scratchpad", "cache-layer")
    before = _files(root)
    assert "Would " in _ran("scratchpad", verb, "cache-layer", *args, "--dry-run")
    assert _files(root) == before


@pytest.mark.parametrize(("verb", "args"), WRITES)
@pytest.mark.parametrize(
    ("leave", "said"),
    [
        (("reported", "cache-layer", "owner/repo#7"), "a new note that links it"),
        (("done", "cache-layer"), "is retired, in done/"),
        (("drop", "cache-layer"), "is retired, in dropped/"),
    ],
)
def test_a_note_outside_active_is_refused_naming_the_way(
    root: Path, verb: str, args: Sequence[str], leave: Sequence[str], said: str
) -> None:
    _ran("new", "scratchpad", "cache-layer")
    _ran("scratchpad", *leave)
    before = _files(root)
    assert said in " ".join(_refused("scratchpad", verb, "cache-layer", *args).split())
    assert _files(root) == before


# --- the listing ----------------------------------------------------------------------


def test_the_list_shows_what_comes_next_and_what_is_ready_to_retire(
    root: Path, clock: Callable[[_dt.date], None]
) -> None:
    _note_with_folder(root)
    _ran("scratchpad", "next", "cache-layer", "Who pays?", "--for", "person")
    _ran("scratchpad", "produced", "cache-layer", "PRJ-012")
    _write(root, "active", "2026-01-01-old.md", "---\nstarted: 2026-01-01\n---\n\n# Old one\n\nx\n")
    _write(root, "active", "2026-01-02-bare.md", "# Bare\n")
    _write(root, "active", "2026-01-03-broken.md", "---\nnext: what?\n---\n\n# Broken\n")
    clock(TODAY + _dt.timedelta(days=4))
    lines = _ran("scratchpad", "list").splitlines()
    assert lines[:3] == [
        "active/",
        "  2026-01-01-old.md  (4 words)",
        "  2026-01-02-bare.md  (2 words)",
    ]
    assert lines[3] == "  2026-01-03-broken.md  (2 words)"
    assert "its front matter does not read" in lines[4]
    assert lines[5].startswith(f"  {NAME}.md  (") and lines[5].endswith(
        "words, 2 files in its folder)"
    )
    assert lines[6:] == ["      next, for a person, for 4 days: Who pays?"]

    _ran("scratchpad", "next", "cache-layer", "--none")
    before = _files(root)
    assert _ran("scratchpad", "list").splitlines()[6:] == [
        "      names what it produced and asks nothing more — retire with: "
        "pkit scratchpad done cache-layer"
    ]
    assert _files(root) == before


def test_the_list_shows_a_reported_note_s_question_and_length(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scratchpads, "_gh_json", lambda args: None)  # offline
    _note_with_folder(root)
    _ran("scratchpad", "next", "cache-layer", "Who pays?", "--for", "agent")
    _ran("scratchpad", "reported", "cache-layer", "owner/repo#7")
    out = _ran("scratchpad", "list")
    assert "2 files in its folder)  -> owner/repo#7 (state unknown)\n" in out
    assert "next, for an agent, asked today: Who pays?" in out


# --- the folder beside a note -----------------------------------------------------------


@pytest.mark.parametrize(
    ("verb", "state"),
    [
        (("done", "cache-layer"), "done"),
        (("drop", "cache-layer"), "dropped"),
        (("reported", "cache-layer", "owner/repo#7"), "reported"),
    ],
)
def test_the_folder_moves_with_its_note(root: Path, verb: Sequence[str], state: str) -> None:
    _note_with_folder(root)
    before = _files(root)
    line = f".pkit/scratchpad/active/{NAME}/ -> .pkit/scratchpad/{state}/{NAME}/"
    assert f"Would move: {line}" in _ran("scratchpad", *verb, "--dry-run")
    assert _files(root) == before
    assert f"Moved: {line}" in _ran("scratchpad", *verb)
    after = _files(root)
    assert sorted(after) == [
        f"{state}/{NAME}.md",
        f"{state}/{NAME}/evidence.md",
        f"{state}/{NAME}/pictures/plan.txt",
    ]
    assert not (_area(root) / "active" / NAME).exists()


def test_a_reported_note_retires_with_its_folder_and_empties_reported(root: Path) -> None:
    _note_with_folder(root)
    _ran("scratchpad", "reported", "cache-layer", "owner/repo#7")
    _ran("scratchpad", "done", "cache-layer")
    assert (_area(root) / "done" / NAME / "evidence.md").is_file()
    assert not (_area(root) / "reported").exists()


def test_a_report_moves_the_folder_and_sends_none_of_it(root: Path, posted: list[str]) -> None:
    _note_with_folder(root)
    result = _report_the_note()
    assert result.exit_code == 0, result.output
    assert "Cache layer" in posted[0] and "what we measured" not in posted[0]
    assert (_area(root) / "reported" / NAME / "evidence.md").is_file()
    assert not (_area(root) / "active" / NAME).exists()


def test_a_report_whose_note_could_not_move_is_refused_before_it_posts(
    root: Path, posted: list[str]
) -> None:
    _note_with_folder(root)
    _write(root, "reported", f"{NAME}/other.md", "another\n")
    result = _report_the_note()
    assert result.exit_code != 0
    assert "lies on both sides" in result.output
    assert posted == []


def test_a_move_is_refused_where_the_note_or_its_folder_lies_on_both_sides(root: Path) -> None:
    _note_with_folder(root)
    _write(root, "done", f"{NAME}/other.md", "another\n")
    before = _files(root)
    for flags in ((), ("--dry-run",)):
        assert "lies on both sides" in _refused("scratchpad", "done", "cache-layer", *flags)
    assert _files(root) == before
    _write(root, "dropped", f"{NAME}.md", "another note\n")
    before = _files(root)
    assert "already exists" in _refused("scratchpad", "drop", f"{NAME}.md")
    assert _files(root) == before


def _failing(error: BaseException) -> Callable[..., None]:
    def fail(*args: object, **kwargs: object) -> None:
        raise error

    return fail


@pytest.mark.parametrize(
    "verb", [("done", "cache-layer"), ("reported", "cache-layer", "owner/repo#7")]
)
def test_a_move_whose_note_cannot_be_written_puts_the_folder_back_and_says_so(
    root: Path, verb: Sequence[str]
) -> None:
    _note_with_folder(root)
    before = _files(root)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(os, "replace", _failing(OSError(28, "No space left on device")))
        said = " ".join(_refused("scratchpad", *verb).split())
    assert "No space left on device" in said
    assert "The note and its folder are where they were." in said
    assert _files(root) == before
    assert not (_area(root) / "reported").exists()
    _ran("scratchpad", *verb)


def test_a_folder_that_cannot_move_leaves_everything_as_it_was(root: Path) -> None:
    _note_with_folder(root)
    before = _files(root)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(os, "rename", _failing(PermissionError(13, "Permission denied")))
        assert "Nothing was moved." in _refused("scratchpad", "done", "cache-layer")
    assert _files(root) == before


def test_a_run_after_a_crash_finds_the_folder_moved_and_goes_on(root: Path) -> None:
    _note_with_folder(root)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(os, "replace", _failing(KeyboardInterrupt()))
        cut_off = _pkit("scratchpad", "done", "cache-layer")
    assert (_area(root) / "done" / NAME / "evidence.md").is_file()
    assert (_area(root) / "active" / f"{NAME}.md").is_file()
    assert cut_off.exit_code != 0

    _ran("scratchpad", "done", "cache-layer")
    assert sorted(_files(root)) == [
        f"done/{NAME}.md",
        f"done/{NAME}/evidence.md",
        f"done/{NAME}/pictures/plan.txt",
    ]


# --- pkit validate ------------------------------------------------------------------------


def _findings(root: Path) -> tuple[Finding, ...]:
    return scratchpads.outcome(root).findings


def test_validate_reports_a_folder_that_lies_in_another_state_than_its_note(root: Path) -> None:
    _note_with_folder(root)
    _write(root, "dropped", "2026-01-01-no-note/left.md", "alone\n")
    assert _findings(root) == ()
    _write(root, "done", f"{NAME}/other.md", "another\n")
    assert [f.location for f in _findings(root)] == [f".pkit/scratchpad/done/{NAME}"]
    [finding] = _findings(root)
    assert finding.severity.fails
    assert f".pkit/scratchpad/active/{NAME}.md" in finding.message
    assert "lies in another state than its note" in _refused("validate", "--only", "scratchpad")


def test_git_reads_the_moved_folder_as_renames(root: Path) -> None:
    _note_with_folder(root)

    def git(*args: str) -> str:
        done = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)
        return done.stdout

    git("add", "-A")
    identity = ("-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
    git(*identity, "commit", "-qm", "start")
    _ran("scratchpad", "done", "cache-layer")
    git("add", "-A")
    status = git("status", "--short", "--", ".pkit/scratchpad").splitlines()
    assert len(status) == 3 and all(line.startswith("R") for line in status)
