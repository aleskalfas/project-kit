"""The checks and helpers of the library of machine-read notes that read no GitHub
([pkit:ADR-119] point 2, project-management DEC-101 points 2, 5 and 7): the frame check,
the narrow quarantine, the first comment that carries a record, the escaper, a body's
regions and a label's mark.

The frame check is held to the corpus of the notes released versions of pkit wrote
(`tests/fixtures/machine-notes/corpus.yaml`).
"""

from __future__ import annotations

import re
import sys
import textwrap
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest
from ruamel.yaml import YAML

CAPABILITY = Path(__file__).resolve().parents[1] / ".pkit/capabilities/project-management"
SCRIPTS = CAPABILITY / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import comment, provenance  # noqa: E402
from _lib.machine_notes import (  # noqa: E402
    AMONG_OTHERS,
    Fault,
    Stamp,
    Unreadable,
    counted_from,
    escape,
    find_region,
    first_carrier,
    frame_faults,
    is_freeform,
    parse,
    read_mark,
    replace_region,
    strip_region,
    unquarantined,
    writers,
)
from scripts.note_corpus import gather  # noqa: E402

REGISTRY = YAML(typ="safe").load(
    (CAPABILITY / "schemas/machine-notes.yaml").read_text(encoding="utf-8")
)
GRANTING = gather.granting_kinds(REGISTRY)
CORPUS = gather.read_corpus()
HEAD = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"
FOOTER = provenance.render_footer(provenance.Versions("2.0.0", "0.55.0", "2.0.0"))


def _records(text: str, kinds: list[str] = GRANTING) -> list[Stamp]:
    return [note for note in parse(text) if isinstance(note, Stamp) and note.kind in kinds]


def _faults(text: str) -> list[frozenset[Fault]]:
    """The faults of each record of ``text`` a reader grants by."""
    return [frame_faults(text, record) for record in _records(text)]


# ---- the frame check ---------------------------------------------------------------

#: A verdict that lacks a reading carries the marker that says so, which a reader counts.
INCOMPLETE = [note for note in CORPUS if writers.incomplete_verdict() in note.body]
RECORDS = [note for note in CORPUS if _records(note.body) and note not in INCOMPLETE]


@pytest.mark.parametrize("note", RECORDS, ids=lambda note: f"{note.tag} {note.writer}")
def test_every_released_record_stands_as_its_writer_wrote_it(note: gather.Released) -> None:
    assert not any(_faults(note.body))


def test_every_released_tail_the_registry_lists_is_accepted() -> None:
    for kind in GRANTING:
        standing = [
            note
            for note in CORPUS
            if any(r.kind == kind for r in _records(note.body))
            if not any(frame_faults(note.body, r) for r in _records(note.body, [kind]))
        ]
        assert gather.released_tails(standing, kind) == REGISTRY["kinds"][kind]["released_tails"]


def test_a_verdict_that_lacks_a_reading_grants_nothing() -> None:
    (note,) = INCOMPLETE
    assert _faults(note.body) == [{Fault.BESIDE}]


#: A line the merge gate counts, which no released record stands beside.
ANOTHER = writers.verdict("f" * 40)


def _in_item(opening: str, column: int) -> Callable[[str], str]:
    """Puts a body in a fence ``opening`` opens, in a list item whose text starts at
    ``column``."""
    margin = " " * column
    return lambda body: f"{opening}\n{textwrap.indent(body, margin)}\n{margin}```"


#: How a released record comes to stand otherwise than its writer wrote it, and the fault.
SPOILT: dict[str, tuple[Callable[[str], str], Fault]] = {
    "fenced": (lambda body: f"```\n{body}\n```", Fault.FENCED),
    "fenced in a nested list item": (
        _in_item("- Findings:\n  - It said:\n\n    ```", 4),
        Fault.FENCED,
    ),
    "fenced in an item of a long number": (_in_item("10. It said:\n\n    ```", 4), Fault.FENCED),
    "fenced from an item's own line": (_in_item("- ```", 2), Fault.FENCED),
    "fenced below a number that opens no list": (
        lambda body: f"It took\n2. tries:\n   ```\n{body}\n   ```",
        Fault.FENCED,
    ),
    "quoted": (lambda body: re.sub("^", "> ", body, flags=re.MULTILINE), Fault.NOT_ALONE),
    "in a free-form note": (lambda body: f"{body}\n\n{writers.freeform()}\n", Fault.FREEFORM),
    "beside a counted line above it": (
        lambda body: f"{ANOTHER}\n\n{body}",
        Fault.BESIDE,
    ),
    "beside a fenced counted line": (
        lambda body: f"```\n{ANOTHER}\n```\n\n{body}",
        Fault.BESIDE,
    ),
    "beside a counted line in a sentence": (
        lambda body: f"It ended with {ANOTHER} there.\n\n{body}",
        Fault.BESIDE,
    ),
    "above a line its writer never wrote": (
        lambda body: f"{provenance.strip_footer(body)}\n{writers.comment_marker('made-up')}\n",
        Fault.TAIL,
    ),
    "above a counted line": (
        lambda body: f"{provenance.strip_footer(body)}\n{ANOTHER}\n",
        Fault.TAIL,
    ),
    "with a counted line below a footer": (
        lambda body: f"{provenance.strip_footer(body)}\n\n{FOOTER}\n{ANOTHER}\n",
        Fault.BESIDE,
    ),
}


@pytest.mark.parametrize("how", SPOILT)
def test_a_record_that_stands_otherwise_is_refused(how: str) -> None:
    """Nor does the line put beside it grant."""
    spoil, fault = SPOILT[how]
    (another,) = _records(ANOTHER)
    for note in RECORDS:
        text = spoil(note.body)
        assert all(_faults(text)), text
        records = [record for record in _records(text) if record.fields != another.fields]
        assert all(fault in frame_faults(text, record) for record in records), text


GO_AHEAD = "\n".join(
    [
        writers.audit_marker(),
        "Bypassed: agreed",
        writers.clash_ahead(30, HEAD),
        writers.audit_key("clash-go-ahead", "77f24709d1ce7f73"),
    ]
)


CLAIM = writers.audit("claim", [("instance", "1")])


@pytest.mark.parametrize(
    ("text", "faults"),
    [
        (GO_AHEAD, set()),
        (GO_AHEAD.rpartition("\n")[0], {Fault.TAIL}),
        (f"{writers.audit_marker()}\n{GO_AHEAD}", {Fault.BESIDE}),
        (GO_AHEAD.replace("clash-go-ahead:", "move-issue:"), {Fault.TAIL, Fault.BESIDE}),
        (f"{GO_AHEAD} and more", {Fault.TAIL, Fault.BESIDE}),
        (
            GO_AHEAD.replace(f"{HEAD} -->", f"{HEAD} --> <!-- a -->"),
            {Fault.NOT_ALONE, Fault.BESIDE},
        ),
        (f"{FOOTER}\n{GO_AHEAD}", {Fault.IN_FOOTER, Fault.BESIDE, Fault.TAIL}),
        (GO_AHEAD.replace("agreed", f"agreed\n{CLAIM.replace('v=1', 'v=9')}"), {Fault.BESIDE}),
        (GO_AHEAD.replace("agreed", "see the label (pkit:seat=planner)"), set()),
    ],
    ids=[
        "as written",
        "cut short",
        "below a second opening marker",
        "another writer's key",
        "words after the key",
        "a second comment on its line",
        "in the footer",
        "beside a note this copy cannot read",
        "a label's mark in its words",
    ],
)
def test_a_go_ahead_counts_only_as_its_writer_wrote_it(text: str, faults: set[Fault]) -> None:
    (record,) = _records(text, ["clash-ahead"])
    assert frame_faults(text, record) == faults


@pytest.mark.parametrize(
    ("text", "among_others"),
    [
        (f"{CLAIM}\n<!-- pkit-claim -->\n<!-- pkit-made-up -->", False),
        (f"> {CLAIM}", False),
        (f"{CLAIM}\n{writers.verdict(HEAD)}", True),
        (f"{CLAIM} {writers.verdict(HEAD)}", True),
        (f"{CLAIM}\n{writers.freeform()}", True),
    ],
)
def test_the_last_condition_is_told_apart_from_the_placement(text: str, among_others: bool) -> None:
    """The part of a record that withdraws or holds takes it alone (DEC-101 point 5)."""
    (record,) = _records(text, ["audit"])
    assert bool(frame_faults(text, record) & AMONG_OTHERS) is among_others


def test_the_frame_check_is_for_a_kind_a_reader_grants_by() -> None:
    line = writers.posted_by([("instance", "1")])
    (note,) = parse(line)
    assert isinstance(note, Stamp)
    with pytest.raises(ValueError, match="posted-by"):
        frame_faults(line, note)


# ---- the narrow quarantine -----------------------------------------------------------


def test_a_free_form_comment_gives_a_fold_no_event() -> None:
    later = CLAIM.replace("v=1", "v=2")
    text = f"{CLAIM}\n{later}\n{writers.posted_by([])}\n\n{writers.freeform()}\n"
    assert [note.kind for note in unquarantined(text)] == ["posted-by", "freeform"]


@pytest.mark.parametrize(
    "quoted",
    [
        f"> Done here.\n>\n> {writers.freeform()}\n\nThe claim read:",
        f"It ended with {writers.freeform()} there, and the claim read:",
    ],
    ids=["a quoted note", "a sentence"],
)
@pytest.mark.parametrize("poster", [comment.Poster(), comment.Poster(3, "planner", 1, "ab12")])
def test_a_free_form_comment_that_quotes_the_marker_gives_a_fold_no_event(
    quoted: str, poster: comment.Poster
) -> None:
    """The command adds no marker of its own to words that hold one."""
    words = f"{quoted}\n\n{CLAIM}\n{writers.comment_marker('claim')}"
    text = comment.stamp_freeform(comment.sign(words, poster))
    assert is_freeform(text)
    assert "audit" not in {note.kind for note in unquarantined(text)}


@pytest.mark.parametrize(
    "text",
    [
        CLAIM,
        f"> {writers.freeform()}\n\n{writers.posted_by([])}\n\n{CLAIM}",
        f"> quoted\n\n{CLAIM}\n<!-- pkit-abandon -->",
        f"Reason: it ended with {writers.freeform()} there\n\n{CLAIM}",
    ],
)
def test_the_quarantine_drops_no_event_of_any_other_comment(text: str) -> None:
    """A claim dropped for its place would free its Task (DEC-101 point 5)."""
    assert not is_freeform(text)
    assert unquarantined(text) == parse(text)
    assert "audit" in {note.kind for note in unquarantined(text)}


# ---- the first comment that carries a record --------------------------------------------


@dataclass(frozen=True)
class Said:
    id: int
    created_at: str
    body: str


ANSWER = writers.audit("claim", [("id", "0123456789abcdef"), ("at", "2026-11-02T09:30:00Z")])
(RECORD,) = _records(ANSWER)
FIRST = Said(7, "2026-11-02T09:30:04Z", ANSWER)
COPY = Said(9, "2026-11-03T12:00:00Z", f"It said:\n\n```\n{ANSWER}\n```")
OTHER = Said(3, "2026-11-01T09:00:00Z", ANSWER.replace("0123", "4567"))
STATED = "2026-11-02T09:30:00Z"


def test_a_record_counts_from_the_first_comment_that_carries_it() -> None:
    comments = [COPY, OTHER, FIRST]
    assert first_carrier(comments, RECORD) is FIRST
    assert counted_from(comments, RECORD, STATED) is FIRST


def test_a_copy_counts_for_nothing_once_the_first_is_deleted() -> None:
    assert first_carrier([OTHER, COPY], RECORD) is COPY
    assert counted_from([OTHER, COPY], RECORD, STATED) is None


def test_a_record_no_comment_carries_counts_from_none() -> None:
    assert counted_from([OTHER], RECORD, STATED) is None


@pytest.mark.parametrize("stated", ["", "yesterday", "2026-11-02T09:24:00Z"])
def test_a_time_that_is_none_or_another_counts_for_nothing(stated: str) -> None:
    assert counted_from([FIRST], RECORD, stated) is None


# ---- the escaper ---------------------------------------------------------------------


@pytest.mark.parametrize("note", CORPUS, ids=lambda note: f"{note.tag} {note.writer}")
def test_escaped_words_hold_no_hidden_line(note: gather.Released) -> None:
    hidden = [found for found in parse(escape(note.body)) if found.kind != "seat-label"]
    assert hidden == []


def test_the_escaper_changes_nothing_else_and_escapes_once() -> None:
    words = "a < b, `x --> y` & <b>bold</b>"
    assert escape(words) == words
    assert escape("see <!-- this -->") == "see &lt;!-- this -->"
    assert escape(escape("<<!--")) == escape("<<!--") == "<&lt;!--"


# ---- a body's regions -----------------------------------------------------------------


def _region(words: str) -> str:
    return f"{writers.owner_region_begin()}\n> {words}\n{writers.owner_region_end()}"


OWNER = "owner-region"
WHAT = "## What\n\nFlight prices are cached.\n"
NEW = _region("seat planner")


def test_a_region_is_found_replaced_in_place_and_stripped() -> None:
    body = f"{WHAT}\n{_region('nobody')}\n\n## Notes\n\nNone.\n\n{FOOTER}\n"
    assert find_region(body, OWNER) == _region("nobody")
    assert replace_region(body, OWNER, NEW) == body.replace(_region("nobody"), NEW)
    assert strip_region(body, OWNER) == f"{WHAT}\n## Notes\n\nNone.\n\n{FOOTER}\n"


def test_a_body_with_no_region_gains_one_above_its_footer() -> None:
    body = f"{WHAT}\n{FOOTER}\n"
    written = replace_region(body, OWNER, NEW)
    assert written == f"{WHAT}\n{NEW}\n\n{FOOTER}\n"
    assert replace_region(written, OWNER, NEW) == written
    assert strip_region(written, OWNER) == body
    assert provenance.strip_footer(written).endswith(NEW)
    assert replace_region(WHAT, OWNER, NEW) == f"{WHAT}\n{NEW}\n"
    assert replace_region("", OWNER, NEW) == f"{NEW}\n"


def test_nothing_below_the_footer_is_a_region_or_changes() -> None:
    body = f"{WHAT}\n{FOOTER}\n\n{_region('below')}\n"
    assert find_region(body, OWNER) is None
    assert strip_region(body, OWNER) == body
    written = replace_region(body, OWNER, NEW)
    assert written.endswith(f"{FOOTER}\n\n{_region('below')}\n")
    assert find_region(written, OWNER) == NEW


def test_a_second_region_leaves_when_the_first_is_replaced() -> None:
    body = f"{_region('one')}\n\nWords.\n\n{_region('two')}\n\nMore.\n"
    assert replace_region(body, OWNER, NEW) == f"{NEW}\n\nWords.\n\nMore.\n"


@pytest.mark.parametrize("fence", ["```\n{}\n```", "> {}", "see {} there"])
def test_a_quoted_region_is_a_persons_words(fence: str) -> None:
    quoted = fence.format(_region("quoted").replace("\n", "\n> " if fence[0] == ">" else "\n"))
    if fence.startswith("see"):
        quoted = fence.format(f"{writers.owner_region_begin()} {writers.owner_region_end()}")
    assert find_region(quoted, OWNER) is None
    assert quoted in replace_region(quoted, OWNER, NEW)


def test_an_opening_marker_never_closed_takes_no_words_with_it() -> None:
    body = f"{writers.owner_region_begin()}\n\nA person's words.\n"
    once = replace_region(body, OWNER, _region("one"))
    assert "A person's words." in replace_region(once, OWNER, NEW)
    assert "A person's words." in strip_region(once, OWNER)


def test_a_body_with_the_webs_line_ends_keeps_them() -> None:
    body = f"{WHAT}\n{_region('nobody')}\n\n## Notes\n".replace("\n", "\r\n")
    written = replace_region(body, OWNER, NEW)
    assert written.startswith(WHAT.replace("\n", "\r\n"))
    assert written.endswith(f"{NEW}\r\n\r\n## Notes\r\n")


@pytest.mark.parametrize(
    "region",
    ["words", f"{NEW}\n{NEW}", f"words\n{NEW}", NEW.replace("seat planner", f"a\n{FOOTER}")],
)
def test_a_text_that_is_no_one_region_is_refused(region: str) -> None:
    with pytest.raises(ValueError, match=OWNER):
        replace_region(WHAT, OWNER, region)


@pytest.mark.parametrize("kind", ["provenance", "verdict", "made-up"])
def test_the_footer_and_a_kind_that_is_no_region_are_refused(kind: str) -> None:
    with pytest.raises(ValueError, match=kind):
        find_region(WHAT, kind)


# ---- a label's mark --------------------------------------------------------------------


def test_a_labels_mark_reads_back_as_it_was_written() -> None:
    mark = read_mark(f"Owner summary of a seat {writers.seat_label('worker-1')}", "seat-label")
    assert isinstance(mark, Stamp) and mark.get("seat") == "worker-1"
    assert read_mark("A seat's label", "seat-label") is None


def test_marks_that_differ_or_do_not_close_are_unreadable() -> None:
    one, two = writers.seat_label("a"), writers.seat_label("b")
    assert isinstance(read_mark(f"{one} {two}", "seat-label"), Unreadable)
    assert isinstance(read_mark("(pkit:seat=a", "seat-label"), Unreadable)
    assert isinstance(read_mark(f"{one} {one}", "seat-label"), Stamp)


@pytest.mark.parametrize("value", ["", "a b", "a)", "(a", "a\n"])
def test_a_mark_is_never_written_with_a_value_that_would_not_read_back(value: str) -> None:
    with pytest.raises(ValueError):
        writers.seat_label(value)
