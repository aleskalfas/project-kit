"""The library of machine-read notes ([pkit:ADR-119], project-management DEC-101).

The parser, the reader of lines and the writers of `_lib/machine_notes`, held to
a corpus of the notes released versions of pkit wrote: the library gives each
frozen reader's answer on all of it, and writes each note's bytes again. The
corpus is `tests/fixtures/machine-notes/corpus.yaml`, and the frozen readers are
`tests/machine_note_readers.py`.
"""

from __future__ import annotations

import ast
import itertools
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / ".pkit/capabilities/project-management/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import audit_log  # noqa: E402
from _lib.machine_notes import (  # noqa: E402
    Cause,
    Place,
    Stamp,
    Unreadable,
    encode,
    parse,
    read_lines,
    writers,
)
from _lib.machine_notes.spellings import FORMS  # noqa: E402
from scripts.note_corpus import gather  # noqa: E402

from tests.machine_note_readers import READERS, Reader  # noqa: E402

CORPUS = gather.read_corpus()
BODIES = [note.body for note in CORPUS]
ALONE = Place(line=0, alone=True, fenced=False)
HEAD = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"


def _only(text: str) -> Stamp | Unreadable:
    notes = parse(text)
    assert len(notes) == 1, text
    return notes[0]


# ---- what the parser gives ---------------------------------------------------------


def test_a_stamp_comes_back_with_its_kind_its_event_and_its_fields() -> None:
    line = writers.audit("handoff", [("instance", "1"), ("reason", "ill -- back > Monday")])
    assert _only(line) == Stamp(
        "audit",
        "stamp",
        ALONE,
        (("instance", "1"), ("reason", "ill -- back > Monday")),
        event="handoff",
        version=1,
    )


def test_every_stamp_in_a_text_comes_back_in_order() -> None:
    text = "\n".join(
        [writers.audit_marker(), "words", writers.clash_go_on(HEAD), writers.audit_key("a", "0")]
    )
    assert [(n.kind, n.place.line) for n in parse(text)] == [
        ("audit-marker", 0),
        ("clash-go-on", 2),
        ("audit-key", 3),
    ]


def test_an_earlier_form_comes_back_as_its_kind() -> None:
    line = "<!-- pkit:instance-owner v=1 event=claim instance=2 ts=2026-07-08T09:00:00+00:00 -->"
    note = _only(line)
    assert isinstance(note, Stamp)
    assert (note.kind, note.form, note.event) == ("audit", "instance-owner", "claim")


@pytest.mark.parametrize(
    ("line", "kind", "cause", "event"),
    [
        ("<!-- pkit:audit v=2 event=claim instance=1 -->", "audit", Cause.LATER_VERSION, "claim"),
        ("<!-- pkit:audit v=2 shape=new event=claim -->", "audit", Cause.REFUSED, "claim"),
        ("<!-- pkit:audit v=1 -->", "audit", Cause.REFUSED, None),
        ("<!-- pkit:audit v=1 event=claim instance=1", "audit", Cause.REFUSED, "claim"),
        ("<!-- pkit:state-issue v=3 kind=seat key=a -->", "state-issue", Cause.LATER_VERSION, None),
        ("<!-- pkit:state-issue kind=seat key=a -->", "state-issue", Cause.REFUSED, None),
        (
            "<!-- pkit:state-holder v=1 state=free state=held -->",
            "state-holder",
            Cause.REFUSED,
            None,
        ),
        ("<!-- pkit:owner-summary v=2 seat=a -->", "owner-summary", Cause.LATER_VERSION, None),
        ("<!-- pkit-judged-block v=2 kind=ruling -->", "judged-block", Cause.LATER_VERSION, None),
        ("<!-- pkit:posted-by v=9 -->", "posted-by", Cause.LATER_VERSION, None),
        ("<!-- pkit-verdict sha=1a2b3c4 -->", "verdict", Cause.REFUSED, None),
    ],
)
def test_a_note_it_cannot_read_comes_back_as_unreadable(
    line: str, kind: str, cause: Cause, event: str | None
) -> None:
    note = _only(line)
    assert isinstance(note, Unreadable)
    assert (note.kind, note.cause, note.event) == (kind, cause, event)
    assert note.place == ALONE


def test_an_unreadable_note_still_gives_what_could_be_made_out() -> None:
    note = _only("<!-- pkit:state-issue v=2 kind=seat key=a%20b -->")
    assert (note.version, note.get("kind"), note.get("key")) == (2, "seat", "a b")


def test_a_refused_note_of_one_long_run_of_letters_is_read_once() -> None:
    def seconds(letters: int) -> float:
        text = f"<!-- pkit:audit {'a' * letters} -->"
        started = time.perf_counter()
        audit_log.parse(text)
        return time.perf_counter() - started

    # Read again from each letter, this length took about half a minute.
    assert seconds(65_000) < 2


def test_each_kind_keeps_its_own_rule_on_a_field_given_twice() -> None:
    first = _only("<!-- pkit:posted-by v=1 instance=1 instance=2 -->")
    last = _only("<!-- pkit-judged-block v=1 kind=contest kind=ruling -->")
    assert first.get("instance") == "1" and last.get("kind") == "ruling"


def test_a_note_says_where_it_stands() -> None:
    marker = writers.verdict(HEAD)
    text = f"A reviewer ends with {marker} here.\n```\n{marker}\n```\n{marker}"
    assert [note.place for note in parse(text)] == [
        Place(0, alone=False, fenced=False),
        Place(2, alone=True, fenced=True),
        Place(4, alone=True, fenced=False),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no note at all",
        "<!-- a comment -->",
        "<!-- pkit:contents -->",
        "the pkit-verdict rule",
        # A name that only starts as a kind's does is another name.
        "<!-- pkit:auditx v=1 event=claim -->",
        "<!-- pkit:audit:x v=1 event=claim -->",
        "<!-- pkit:audit-x v=1 event=claim -->",
        "<!-- pkit:audit_x v=1 event=claim -->",
        "<!-- pkit-verdict:x -->",
    ],
)
def test_a_line_of_no_kind_here_is_no_note(text: str) -> None:
    assert parse(text) == ()


def test_a_hidden_line_of_a_comments_marker_is_one_whatever_it_names() -> None:
    note = _only("<!-- pkit-made-up -->")
    assert (note.kind, note.get("comment")) == ("comment-marker", "made-up")


@pytest.mark.parametrize(
    "line",
    [
        writers.clash_ahead(30, HEAD),
        writers.clash_go_on(HEAD),
        writers.idle_bypass("2026-11-02T09:30:00Z", [31]),
        writers.audit_key("clash-go-ahead", "0123"),
        writers.audit_marker(),
    ],
)
def test_a_second_note_on_a_line_comes_back_as_its_own(line: str) -> None:
    """Whatever the first's rules take of the line, as a released reader does."""
    found = parse(f"{line} {writers.verdict(HEAD)}")
    assert [note.kind for note in found] == [_only(line).kind, "verdict"]
    assert (found[-1].get("sha"), found[-1].place.alone) == (HEAD, False)


def test_the_reader_of_lines_knows_fenced_code() -> None:
    lines = read_lines("a\n```md\nb\n```\nc\n~~~\nd")
    assert [(line.text, line.fenced) for line in lines] == [
        ("a", False),
        ("```md", True),
        ("b", True),
        ("```", True),
        ("c", False),
        ("~~~", True),
        ("d", False),
    ]
    assert [line.index for line in lines] == list(range(7))


# ---- the corpus: each reader's answer ------------------------------------------------


def _pairs(bodies: list[str]) -> list[str]:
    return [f"{one.rstrip()}\n{other}" for one, other in itertools.pairwise(bodies)]


_TWICE = re.compile(r" (\w+)=(\S+)")

#: How a note may come back to a reader other than as it was written.
SHOWN: dict[str, Callable[[list[str]], list[str]]] = {
    "as written": lambda bodies: bodies,
    "after other words": lambda bodies: [f"Words first.\n\n{b}" for b in bodies],
    "in a code fence": lambda bodies: [f"```\n{b}\n```" for b in bodies],
    "in a fence never closed": lambda bodies: [f"```\n{b}" for b in bodies],
    "quoted": lambda bodies: [re.sub("^", "> ", b, flags=re.MULTILINE) for b in bodies],
    "indented": lambda bodies: [re.sub("^", "  ", b, flags=re.MULTILINE) for b in bodies],
    "with the web's line ends": lambda bodies: [b.replace("\n", "\r\n") for b in bodies],
    "of a later version": lambda bodies: [b.replace(" v=1 ", " v=2 ") for b in bodies],
    "with a field twice": lambda bodies: [
        re.sub(r" (\w+)=(\S+)", r" \1=\2 \1=7", b) for b in bodies
    ],
    "beside another": _pairs,
}


@pytest.mark.parametrize("shown", SHOWN)
@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader.name)
def test_the_library_gives_each_frozen_readers_answer(reader: Reader, shown: str) -> None:
    for text in SHOWN[shown](BODIES):
        assert reader.library(text) == reader.frozen(text), text


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader.name)
def test_each_frozen_reader_is_the_live_readers_copy(reader: Reader) -> None:
    """A reader that moves onto the library keeps its answers (ADR-119 point 6)."""
    for shown in SHOWN.values():
        for text in shown(BODIES):
            assert reader.live(text) == reader.frozen(text), text


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader.name)
def test_the_corpus_gives_each_reader_something_to_read(reader: Reader) -> None:
    """A reader that answers every note alike would hold the library to nothing."""
    answers = {repr(reader.frozen(body)) for body in BODIES}
    assert len(answers) > 1


# ---- the corpus: each writer's bytes -------------------------------------------------


def _again(stamp: Stamp) -> str:
    """``stamp`` written by the library's writer of its form."""
    fields = dict(stamp.fields)
    with_fields: dict[str, Callable[[], str]] = {
        "audit": lambda: writers.audit(stamp.event or "", stamp.fields),
        "posted-by": lambda: writers.posted_by(stamp.fields),
        "judged-block": lambda: writers.judged_block(stamp.fields),
        "state-issue": lambda: writers.state_issue(**fields),
        "state-holder": lambda: writers.state_holder(
            fields.get("account"),
            fields.get("clone"),
            int(fields["take"]) if "take" in fields else None,
        ),
        "owner-summary": lambda: writers.owner_summary(**fields),
        "seat-label": lambda: writers.seat_label(**fields),
        "verdict": lambda: writers.verdict(**fields),
        "clash-ahead": lambda: writers.clash_ahead(int(fields["of"]), fields["head"]),
        "clash-go-on": lambda: writers.clash_go_on(**fields),
        "idle-bypass": lambda: writers.idle_bypass(
            fields["until"], [int(number) for number in fields["prs"].split(",")]
        ),
        "audit-key": lambda: writers.audit_key(**fields),
        "hook": lambda: writers.hook(**fields),
        "comment-marker": lambda: writers.comment_marker(**fields),
    }
    if stamp.kind in with_fields:
        return with_fields[stamp.kind]()
    plain = {
        "incomplete-verdict": writers.incomplete_verdict,
        "audit-marker": writers.audit_marker,
        "freeform": writers.freeform,
        "filing": writers.filing,
        "children-view": writers.children_view,
        "state-view begin": writers.state_view_begin,
        "state-view end": writers.state_view_end,
        "owner-region begin": writers.owner_region_begin,
        "owner-region end": writers.owner_region_end,
        "provenance start": writers.provenance_start,
        "provenance end": writers.provenance_end,
    }
    return plain.get(f"{stamp.kind} {stamp.form}", plain.get(stamp.kind, str))()


@pytest.mark.parametrize("note", CORPUS, ids=lambda note: f"{note.tag} {note.writer}")
def test_the_library_writes_each_released_notes_bytes(note: gather.Released) -> None:
    """Every hidden line of the corpus reads, and its form's writer writes it byte for
    byte. A form only an earlier release wrote has no writer."""
    stamps = parse(note.body)
    assert stamps
    for stamp in stamps:
        assert isinstance(stamp, Stamp), stamp
        if stamp.form == "instance-owner" or stamp.kind == "friction-answers":
            continue
        line = note.body.splitlines()[stamp.place.line]
        written = _again(stamp)
        assert line == written if stamp.kind != "seat-label" else written in line


#: Each form no release carries yet, so the corpus cannot hold it. The corpus is
#: gathered again once one does, and the form leaves this set.
UNRELEASED: set[tuple[str, str]] = set()


def test_the_corpus_holds_every_released_form_the_library_reads() -> None:
    found = {(stamp.kind, stamp.form) for body in BODIES for stamp in parse(body)}
    known = {(form.kind, form.name) for form in FORMS} | {("comment-marker", "marker")}
    assert found == known - UNRELEASED


def test_every_hidden_line_of_the_corpus_is_read() -> None:
    for body in BODIES:
        read = {note.place.line for note in parse(body)}
        hidden = {
            at
            for at, line in enumerate(body.splitlines())
            if re.search(r"<!--\s*pkit|\(pkit:", line)
        }
        assert read == hidden, body


# ---- the writers -------------------------------------------------------------------


@pytest.mark.parametrize("value", ["a b", "x>y", "end -->", "a---b", "100%", "tab\there", "naïve"])
def test_no_value_can_end_a_stamp(value: str) -> None:
    for line in (
        writers.audit("claim", [("name", value)]),
        writers.posted_by([("seat", value)]),
        writers.judged_block([("reason", value)]),
        writers.state_issue("seat", value),
        writers.state_holder(value, "k", 1),
    ):
        inner = line.removeprefix("<!--").removesuffix("-->")
        assert "--" not in inner and ">" not in inner
        assert value in dict(_only(line).fields).values()


def test_a_verdict_names_no_malformed_head_or_base() -> None:
    assert writers.verdict("1a2b3c4") == writers.verdict()
    assert writers.verdict(HEAD, "1a2b3c4") == writers.verdict(HEAD)


@pytest.mark.parametrize(("kind", "key"), [("Seat", "a"), ("seat", "")])
def test_a_state_issues_marker_names_a_kind_and_a_key(kind: str, key: str) -> None:
    with pytest.raises(ValueError):
        writers.state_issue(kind, key)


def test_a_holder_is_named_whole_or_not_at_all() -> None:
    with pytest.raises(ValueError):
        writers.state_holder("octocat")


# ---- the facility, and what the library rests on ---------------------------------------


def test_the_audit_log_facility_writes_and_reads_through_the_library(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ev = audit_log.event("claim", instance=1, name="a--b")
    assert audit_log.stamp(ev) == writers.audit("claim", ev.payload)
    assert audit_log.encode is encode
    monkeypatch.setattr(audit_log, "parse_notes", lambda _text: ())
    assert audit_log.parse(audit_log.build(ev)) is None


def _imports(path: Path) -> set[str]:
    """The modules ``path`` imports, each `_lib` one by its file's name."""
    named: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            named |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            named.add("." * node.level + (node.module or ""))
    return named


#: The modules that read GitHub, or reach what does (ADR-119 point 2).
READS_GITHUB = {"trust", "write_check"}


def test_the_library_reads_no_github_and_imports_nothing_that_does() -> None:
    """Every module but the trust primitives' reaches only its own, the fence's reader,
    the reader of a moment, the YAML parser the registry is read with, or one of the
    standard library that starts no process and opens no connection."""
    package = SCRIPTS / "_lib/machine_notes"
    modules = {path.stem for path in package.glob("*.py")}
    assert modules >= READS_GITHUB
    reached = {
        name for module in modules - READS_GITHUB for name in _imports(package / f"{module}.py")
    }
    own = {name for name in reached if name.startswith(".")}
    assert own - {"."} <= {f".{module}" for module in modules - READS_GITHUB}
    assert reached - own - {
        "_lib.body_rules",
        "body_rules",
        "_lib.instants",
        "instants",
        "ruamel.yaml",
    } <= {
        "__future__",
        "collections.abc",
        "dataclasses",
        "datetime",
        "enum",
        "functools",
        "pathlib",
        "re",
        "string",
        "typing",
        "urllib.parse",
    }
    assert _imports(SCRIPTS / "_lib/instants.py") <= {"__future__", "datetime"}
    assert _imports(SCRIPTS / "_lib/body_rules.py") <= {
        "__future__",
        "collections.abc",
        "re",
        "typing",
    }
