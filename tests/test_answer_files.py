"""Tests for the answer reader, `project_kit.answer_files` (COR-062; ADR-068; #1870).

The reader is dormant until the move: nothing writes an answer file yet, so
every answer file here is written by hand. The pure tests judge one artefact's
entries (`liveness`); the rest stand up a real adopter repository with dated
commits and run the whole-repository check, the debt listing, `explain` and
validation over it.
"""

from __future__ import annotations

import contextlib
import json
import random
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
from click.testing import CliRunner

from project_kit import answer_files as af
from project_kit import friction_history as fh
from project_kit import friction_report as frep
from project_kit import friction_repository as fr
from project_kit import friction_validate as fv
from project_kit.cli import main
from project_kit.friction_discovery import (
    Anchor,
    Artefact,
    RuleSetPlace,
    SetAside,
    discover_artefacts,
)
from project_kit.friction_git import BlobReader, blob_id
from tests.adopter_repo import AdopterRepo, GitRepo
from tests.friction_documents import (
    CONFIG,
    T1,
    T2,
    Timeline,
    document,
    friction_config,
    without_over_broad,
)
from tests.shipped_rule_sets import without_shipped_rule_sets

GUIDE = "docs/guide.md"
CLI = Anchor("path", "src/cli/**")
CORE = Anchor("path", "src/core/**")
T3 = "2026-10-03T10:00:00Z"
FOLDER = ".pkit/project/friction/answers"


def answer_path(name: str) -> str:
    return f"{FOLDER}/{name}.yaml"


def bare_guide(**fields: Any) -> str:
    """`guide`, anchored to the CLI and the engine, its block holding no answer: it is
    read from the answer files."""
    return document("guide", anchors={"path": ["src/cli/**", "src/core/**"]}, **fields)


def entry(
    location: str = GUIDE,
    *,
    at: str | None = None,
    outcome: str = "unchanged",
    because: str = "the CLI still holds",
    read: Sequence[str] = (),
    deferred: Sequence[tuple[Anchor, str]] = (),
    revisited: Sequence[tuple[Anchor, str, str]] = (),
) -> dict[str, Any]:
    """One artefact's answers in an answer file (COR-062 point 1)."""
    found: dict[str, Any] = {"artefact": location}
    if read:
        found["read"] = [f"{name}.yaml" for name in read]
    revalidated: dict[str, Any] = {}
    if at is not None:
        revalidated["at"] = at
        revalidated["outcome"] = outcome
        if outcome == "unchanged":
            revalidated["unchanged-because"] = because
    if deferred:
        revalidated["deferred"] = [
            {"anchor": {"kind": a.kind, "value": a.value}, "reason": reason}
            for a, reason in deferred
        ]
    if revalidated:
        found["revalidated"] = revalidated
    if revisited:
        found["revisited"] = [
            {"anchor": {"kind": a.kind, "value": a.value}, "outcome": outcome, "reason": reason}
            for a, outcome, reason in revisited
        ]
    return found


def answers(*entries: dict[str, Any]) -> str:
    """An answer file holding `entries`, as JSON: valid YAML, exact about strings."""
    return json.dumps({"answers": list(entries)}, indent=2) + "\n"


@pytest.fixture
def timeline(committed_adopter: AdopterRepo) -> Timeline:
    """Dated commits on an adopter whose install the template committed, so a test's base
    commits only its own files."""
    return Timeline(committed_adopter)


def _check(timeline: Timeline) -> fr.RepositoryCheck:
    return fr.run_repository_check(timeline.adopter.root)


def _report(result: fr.RepositoryCheck, location: str = GUIDE) -> fr.ArtefactReport:
    (report,) = [r for r in result.artefact_reports if r.location == location]
    return report


def _points(result: fr.RepositoryCheck, location: str = GUIDE) -> list[str]:
    return [c.sha for c in _report(result, location).revalidation_points]


def _answers(result: fr.RepositoryCheck, location: str = GUIDE) -> Mapping[str, Any]:
    """The artefact's live answers, as the check's machine-readable output gives them."""
    found = _report(result, location).answers
    assert found is not None
    return found


def _kinds(result: fr.RepositoryCheck) -> list[tuple[str, str | None]]:
    """(kind, anchor) per finding, the over-broad anchors left out (`without_over_broad`)."""
    return [
        (f.kind.value, None if f.anchor is None else f.anchor.value)
        for f in without_over_broad(result.findings)
    ]


# --- the folder ---------------------------------------------------------------------


def test_an_answer_file_is_a_yaml_file_directly_in_the_folder() -> None:
    assert af.FOLDER == FOLDER
    assert af.is_answer_file(f"{FOLDER}/20261021T093000Z-3f9a2c1d.yaml")
    assert af.is_answer_file(f"{FOLDER}/moved-0123456789ab.yaml")
    assert not af.is_answer_file(f"{FOLDER}/notes.md")
    assert not af.is_answer_file(f"{FOLDER}/deeper/one.yaml")
    assert not af.is_answer_file(".pkit/project/friction/one.yaml")
    assert af.in_folder(f"{FOLDER}/notes.md") and not af.in_folder("docs/guide.md")


# --- one file -----------------------------------------------------------------------


def test_a_file_is_read_with_its_entries_and_its_names() -> None:
    read = af.read_answer_file(
        "b.yaml",
        answers(
            entry(at=T1, read=("a",), deferred=((CLI, "  waits   for #12 "),)),
            entry("docs/notes.md#n1", revisited=((CORE, "unchanged", "still stands"),)),
        ).encode(),
    )
    assert read.problem is None
    first, second = read.entries
    assert (first.file, first.index, first.location, first.read) == (
        "b.yaml",
        0,
        GUIDE,
        ("a.yaml",),
    )
    assert first.revalidation is not None and first.revalidation.written == T1
    assert first.revalidation.because == "the CLI still holds"
    assert [(d.anchor, d.reason) for d in first.deferrals] == [(CLI, "waits for #12")]
    assert second.location == "docs/notes.md#n1" and second.revalidation is None
    assert [(r.anchor, r.outcome) for r in second.revisits] == [(CORE, "unchanged")]


@pytest.mark.parametrize(
    ("raw", "problem"),
    [
        (b"answers: [unclosed\n", "does not parse as YAML"),
        (b"- one\n", "is no mapping"),
        (b"answers: none\n", "holds no `answers` list"),
        (b"\xff\xfe", "is not UTF-8 text"),
    ],
)
def test_a_file_that_does_not_read_says_why(raw: bytes, problem: str) -> None:
    read = af.read_answer_file("x.yaml", raw)
    assert read.entries == () and read.problem is not None and read.problem.startswith(problem)


# --- which answers are live ---------------------------------------------------------


def _entry(file: str, **kwargs: Any) -> af.Entry:
    (found,) = af.read_answer_file(f"{file}.yaml", answers(entry(**kwargs)).encode()).entries
    return found


class _CountedName(str):
    """A file name in `read` that counts the times it is hashed."""

    hashed = 0

    def __hash__(self) -> int:
        type(self).hashed += 1
        return super().__hash__()


def test_an_entry_is_hashed_once_to_the_value_its_fields_give() -> None:
    """An entry is hashed at each lookup in the tables of which entries read which, and its
    `read` may name many files: its hash is the one its fields give, worked out once
    (ADR-115 point 1)."""
    found = af.Entry("y.yaml", 0, GUIDE, (_CountedName("x.yaml"),), None, (), ())
    fields = (found.file, found.index, found.location, found.read, None, (), ())
    assert hash(found) == hash(fields)
    _CountedName.hashed = 0
    readers = {found: 1}
    assert [readers[found] for _ in range(3)] == [1, 1, 1]
    assert _CountedName.hashed == 0


def test_an_entry_that_cannot_be_hashed_is_read_and_fails_at_the_lookup() -> None:
    """An entry whose `at` is a list reads as any other, and fails only where it is looked
    up, as before its hash was kept (ADR-115 point 1)."""
    raw = answers({"artefact": GUIDE, "revalidated": {"at": [T1], "outcome": "unchanged"}})
    (found,) = af.read_answer_file("x.yaml", raw.encode()).entries
    assert found.revalidation is not None and found.revalidation.at == [T1]
    with pytest.raises(TypeError, match="unhashable"):
        hash(found)
    with pytest.raises(TypeError, match="unhashable"):
        _ = {found: 1}


def _live(
    entries: Sequence[af.Entry],
    *,
    void: Sequence[tuple[str, str]] = (),
    declared: Sequence[Anchor] = (CLI, CORE),
    targets: Sequence[Anchor] | None = None,
) -> af.Liveness:
    present = frozenset(e.file for e in entries)
    voided = {(f"{r}.yaml", f"{n}.yaml") for r, n in void}
    return af.liveness(
        entries,
        present,
        lambda reader, names: frozenset(n for n in names if (reader, n) not in voided),
        declared=declared,
        targets=targets,
    )


def _files(found: Sequence[af.Entry]) -> list[str]:
    return [e.file.removesuffix(".yaml") for e in found]


def test_a_revalidation_replaces_the_revalidations_it_read() -> None:
    x = _entry("x", at=T1)
    y = _entry("y", at=T2, read=("x",))
    judged = _live([x, y])
    assert _files(judged.revalidations) == ["y"] and judged.apart == ()


def test_a_deferral_replaces_no_revalidation_and_only_the_deferral_of_its_anchor() -> None:
    x = _entry("x", at=T1, deferred=((CORE, "until #7"),))
    y = _entry("y", read=("x",), deferred=((CLI, "until #9"),))
    judged = _live([x, y])
    assert _files(judged.revalidations) == ["x"]
    assert [(e.file, d.anchor) for e, d in judged.deferrals] == [
        ("x.yaml", CORE),
        ("y.yaml", CLI),
    ]
    z = _entry("z", read=("x", "y"), deferred=((CORE, "until #8"),))
    judged = _live([x, y, z])
    assert [(e.file, d.anchor) for e, d in judged.deferrals] == [
        ("y.yaml", CLI),
        ("z.yaml", CORE),
    ]


def test_a_revalidation_replaces_each_deferral_it_read_that_it_does_not_restate() -> None:
    x = _entry("x", deferred=((CLI, "until #7"), (CORE, "until #8")))
    y = _entry("y", at=T2, read=("x",), deferred=((CORE, "until #8, still"),))
    judged = _live([x, y])
    assert [(e.file, d.anchor) for e, d in judged.deferrals] == [("y.yaml", CORE)]
    # The re-stated deferral is kept by its revalidation, and keeps the point of the one
    # it replaced.
    assert {(e.file, d.anchor) for e, d in judged.kept} == {("y.yaml", CORE)}
    (restated,) = [d for e, d in judged.deferrals]
    assert [(e.file, d.anchor) for e, d in judged.inherited(y, restated)] == [("x.yaml", CORE)]


def test_a_deferral_keeps_no_point_of_one_another_answer_replaced_before_it() -> None:
    x = _entry("x", deferred=((CLI, "until #7"),))
    y = _entry("y", at=T2, read=("x",))
    z = _entry("z", read=("x", "y"), deferred=((CLI, "until #9"),))
    judged = _live([x, y, z])
    (later,) = [d for e, d in judged.deferrals]
    assert judged.inherited(z, later) == ()


def test_a_revisit_entry_replaces_only_the_entry_for_its_own_target() -> None:
    x = _entry("x", revisited=((CLI, "unchanged", "a"), (CORE, "unchanged", "b")))
    y = _entry("y", read=("x",), revisited=((CLI, "deferred", "until #3"),))
    judged = _live([x, y], targets=(CLI, CORE))
    assert [(e.file, r.anchor) for e, r in judged.revisits] == [
        ("x.yaml", CORE),
        ("y.yaml", CLI),
    ]


def test_an_answer_on_what_is_gone_is_not_live() -> None:
    x = _entry("x", deferred=((Anchor("path", "src/gone/**"), "until #7"),))
    y = _entry("y", revisited=((Anchor("record", "COR-001"), "unchanged", "still"),))
    judged = _live([x, y], targets=(CLI,))
    assert judged.deferrals == () and judged.revisits == ()


def test_a_void_name_replaces_nothing_and_the_two_were_made_apart() -> None:
    x = _entry("x", at=T1)
    y = _entry("y", at=T2, read=("x",))
    judged = _live([x, y], void=(("y", "x"),))
    assert _files(judged.revalidations) == ["x", "y"]
    assert [(a.file, b.file) for a, b in judged.apart] == [("x.yaml", "y.yaml")]


def test_two_answers_that_name_each_other_read_neither() -> None:
    x = _entry("x", at=T1, read=("y",))
    y = _entry("y", at=T2, read=("x",))
    judged = _live([x, y])
    assert _files(judged.revalidations) == ["x", "y"] and len(judged.apart) == 1


def test_a_name_of_a_file_the_state_does_not_hold_names_nothing() -> None:
    y = _entry("y", at=T2, read=("x",))
    assert _live([y]).reads[y] == frozenset()


def test_an_answer_stays_replaced_while_one_that_read_it_is_present() -> None:
    x = _entry("x", at=T1)
    y = _entry("y", at=T2, read=("x",))
    w = _entry("w", at=T3, read=("x", "y"))
    assert _files(_live([x, y, w]).revalidations) == ["w"]
    # With Y gone, W still read X: X stays replaced.
    assert _files(_live([x, w]).revalidations) == ["w"]
    # Had W named only Y, removing Y would bring X back beside W: made apart.
    w_only = _entry("w", at=T3, read=("y",))
    judged = _live([x, w_only])
    assert _files(judged.revalidations) == ["w", "x"] and len(judged.apart) == 1


def test_an_uncommitted_entry_honours_a_name_of_a_file_head_holds() -> None:
    head = {"x.yaml": af.read_answer_file("x.yaml", answers(entry(at=T1)).encode())}
    names = af.WorkingNames(head, None)
    assert names.honoured("y.yaml", frozenset({"x.yaml", "z.yaml"})) == {"x.yaml"}


def test_a_name_carried_at_head_is_historys_to_honour_in_the_working_tree(
    timeline: Timeline,
) -> None:
    """A name the file carried at HEAD is judged by history, and one the working tree adds
    to the file by whether HEAD holds the file it names (COR-062 point 5)."""
    timeline.start({GUIDE: bare_guide()})
    # `y` names `x` before `x` is added, so history does not agree with that name.
    timeline.commit("answer naming ahead", {answer_path("y"): answers(entry(at=T2, read=("x",)))})
    head = timeline.commit(
        "answer", {answer_path("x"): answers(entry(at=T1)), answer_path("w"): answers(entry())}
    )
    with _answer_history(timeline.adopter.root, head) as history:
        names = af.WorkingNames(history.head(head).files, history.names)
        asked = frozenset({"x.yaml", "w.yaml", "gone.yaml"})
        assert names.honoured("y.yaml", asked) == {"w.yaml"}
        assert names.honoured("new.yaml", asked) == {"x.yaml", "w.yaml"}


def _plainly_live(
    entries: Sequence[af.Entry], present: frozenset[str], voided: frozenset[tuple[str, str]]
) -> af.Liveness:
    """`liveness` as COR-062 points 4, 5 and 7 say it, each question asked of every pair of
    entries: what the reading that looks them up is held to."""
    ordered = tuple(sorted(entries, key=lambda e: (e.file, e.index)))

    def names(entry: af.Entry, file: str) -> bool:
        return file != entry.file and file in entry.read

    def reads(entry: af.Entry, file: str) -> bool:
        return (
            names(entry, file)
            and file in present
            and (entry.file, file) not in voided
            and not any(o.file == file and names(o, entry.file) for o in ordered)
        )

    def replaced(entry: af.Entry, anchor: Anchor | None) -> bool:
        return any(
            reads(o, entry.file)
            and (o.revalidation is not None or anchor in {d.anchor for d in o.deferrals})
            for o in ordered
        )

    revalidations = tuple(
        e for e in ordered if e.revalidation is not None and not replaced(e, None)
    )
    deferrals = tuple((e, d) for e in ordered for d in e.deferrals if not replaced(e, d.anchor))
    return af.Liveness(
        ordered,
        {e: frozenset(file for file in e.read if reads(e, file)) for e in ordered},
        revalidations,
        deferrals,
        tuple(
            (e, r)
            for e in ordered
            for r in e.revisits
            if not any(
                reads(o, e.file) and r.anchor in {other.anchor for other in o.revisits}
                for o in ordered
            )
        ),
        frozenset(
            (e, d)
            for e, d in deferrals
            if any(r.file == e.file or reads(r, e.file) for r in revalidations)
        ),
        tuple(
            (first, second)
            for at, first in enumerate(revalidations)
            for second in revalidations[at + 1 :]
            if first.file != second.file
        ),
    )


def test_answers_made_at_random_are_judged_as_the_record_says_it() -> None:
    """Which answer stands is what a person is told is still true, so the judgement, which
    looks up who read what, is held to one that asks every pair (project-kit#4293): files
    naming each other, themselves, a file the state does not hold and one history voids, and
    two entries of one file."""
    chance = random.Random(4293)
    judged_apart = replaced = 0
    for _ in range(400):
        files = [f"f{n}" for n in range(chance.randint(1, 7))]
        entries: list[af.Entry] = []
        for file in files:
            described = [
                entry(
                    at=chance.choice([None, T1, T2, T3]),
                    read=chance.sample([*files, "gone"], chance.randint(0, len(files))),
                    deferred=[(a, "until #7") for a in (CLI, CORE) if chance.random() < 0.4],
                    revisited=[
                        (a, "unchanged", "still") for a in (CLI, CORE) if chance.random() < 0.3
                    ],
                )
                for _entry_of_the_file in range(chance.choice([1, 1, 1, 2]))
            ]
            raw = answers(*described).encode()
            entries.extend(af.read_answer_file(f"{file}.yaml", raw).entries)
        chance.shuffle(entries)
        void = [(r, n) for r in files for n in files if chance.random() < 0.1]
        found = _live(entries, void=void)
        plain = _plainly_live(
            entries,
            frozenset(e.file for e in entries),
            frozenset((f"{r}.yaml", f"{n}.yaml") for r, n in void),
        )
        assert found == plain
        for e in found.entries:
            assert found.replaced(e) == bool(found.replacers(e))
            assert found.replacers(e) == tuple(
                o for o in plain.entries if e.file in plain.reads[o] and o.revalidation is not None
            )
        judged_apart += bool(found.apart)
        replaced += any(found.replaced(e) for e in found.entries)
    assert judged_apart > 50 and replaced > 50  # both outcomes were met


def _blob_at_head(timeline: Timeline, path: str) -> str:
    """The object id of the file at `path` in the last commit."""
    return timeline.adopter.git("rev-parse", f"HEAD:{path}").stdout.strip()


def test_one_content_under_two_names_is_parsed_once_and_keeps_each_name(
    timeline: Timeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The run's files are kept by content, and each is given under the name asked for. A
    link with the same text is no file, whichever is read first (project-kit#4293)."""
    text = answers(entry(at=T1))
    timeline.start({GUIDE: bare_guide(), answer_path("one"): text})
    root = timeline.adopter.root
    blob = _blob_at_head(timeline, answer_path("one"))
    parsed: list[bytes] = []
    read = af.read_answer_file

    def reading(name: str, raw: bytes | None) -> af.AnswerFile:
        if raw is not None:
            parsed.append(raw)
        return read(name, raw)

    monkeypatch.setattr(af, "read_answer_file", reading)
    with contextlib.closing(BlobReader(root)) as blobs:
        files = af.ParsedFiles(blobs)
        assert files.version(("120000", blob), "link.yaml").problem == "cannot be read"
        found = [
            files.version(("100644", blob), "one.yaml"),
            files.version(("100644", blob), "two.yaml"),
            files.content("three.yaml", text.encode()),
        ]
        assert files.version(("120000", blob), "link.yaml").problem == "cannot be read"
    names = ["one.yaml", "two.yaml", "three.yaml"]
    assert [f.name for f in found] == names
    assert [e.file for f in found for e in f.entries] == names
    assert parsed == [text.encode()]


def test_a_file_the_working_tree_holds_is_not_read_from_git_again(timeline: Timeline) -> None:
    text = answers(entry(at=T1))
    timeline.start({GUIDE: bare_guide(), answer_path("one"): text})
    blob = _blob_at_head(timeline, answer_path("one"))
    assert blob_id(text.encode()) == blob

    class _NoBlobs:
        def read_object(self, obj: str) -> bytes | None:
            raise AssertionError(f"asked git for {obj}")

    files = af.ParsedFiles(cast(BlobReader, _NoBlobs()))
    held = files.content("one.yaml", text.encode())
    assert files.version(("100644", blob), "one.yaml") is held


# --- the whole-repository check reads answer files -----------------------------------


def test_an_artefact_whose_block_holds_no_answer_is_read_from_its_answer_file(
    timeline: Timeline,
) -> None:
    timeline.start({GUIDE: bare_guide()})
    answered = timeline.commit("answer the guide", {answer_path("one"): answers(entry(at=T1))})
    result = _check(timeline)
    assert _points(result) == [answered]
    assert _report(result).state is fr.ArtefactState.CURRENT
    report = _report(result)
    assert report.answers is not None and report.answers["home"] == "files"
    (revalidation,) = report.answers["revalidations"]
    assert (revalidation["file"], revalidation["at"]) == ("one.yaml", T1)
    assert [p["commit"] for p in revalidation["points"]] == [answered]

    changed = timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    result = _check(timeline)
    found = without_over_broad(result.findings)
    assert [(f.kind.value, f.origin.sha if f.origin else None) for f in found] == [
        ("stale", changed)
    ]


def test_an_answer_left_in_a_block_is_read_only_in_history(timeline: Timeline) -> None:
    """At HEAD an artefact's answers are read from the answer files alone, whatever its
    block still holds, which validation fails (COR-062 points 1 and 10): the file's value
    is new where the file first carried it."""
    timeline.start({GUIDE: bare_guide(at=T1, outcome="unchanged", because="the block answers")})
    filed = timeline.commit("an answer file beside", {answer_path("one"): answers(entry(at=T2))})
    result = _check(timeline)
    assert _points(result) == [filed]
    report = _report(result)
    assert report.answers is not None and report.answers["home"] == "files"
    assert [r["file"] for r in report.answers["revalidations"]] == ["one.yaml"]


def test_a_value_moved_from_the_block_to_a_file_keeps_its_point(timeline: Timeline) -> None:
    base = timeline.start({GUIDE: bare_guide(at=T1, outcome="unchanged", because="holds")})
    timeline.commit(
        "move the answers",
        {
            GUIDE: bare_guide(),
            answer_path("moved-0123456789ab"): answers(entry(at=T1, because="holds")),
        },
    )
    assert _points(_check(timeline)) == [base]


def test_a_value_moved_to_another_file_keeps_its_point(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    first = timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    timeline.commit("answer again", {answer_path("two"): answers(entry(at=T1, read=("one",)))})
    result = _check(timeline)
    assert _points(result) == [first]
    assert [r["file"] for r in _answers(result)["revalidations"]] == ["two.yaml"]


def test_a_value_written_back_keeps_its_first_point(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    first = timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    changed = timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit("answer it", {answer_path("two"): answers(entry(at=T2, read=("one",)))})
    timeline.commit(
        "write the first value back",
        {answer_path("three"): answers(entry(at=T1, read=("one", "two")))},
    )
    result = _check(timeline)
    assert _points(result) == [first]
    found = without_over_broad(result.findings)
    assert [(f.kind.value, f.origin.sha if f.origin else None) for f in found] == [
        ("stale", changed)
    ]


def test_a_file_put_back_keeps_its_point(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    first = timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    timeline.commit("take it away", {answer_path("one"): None})
    timeline.commit("put it back", {answer_path("one"): answers(entry(at=T1))})
    assert _points(_check(timeline)) == [first]


def test_an_answer_follows_the_renames_of_its_artefacts_file(timeline: Timeline) -> None:
    timeline.start({"docs/old.md": bare_guide()})
    answered = timeline.commit("answer", {answer_path("one"): answers(entry("docs/old.md", at=T1))})
    timeline.rename("docs/old.md", GUIDE)
    result = _check(timeline)
    report = _report(result)
    assert report.answers is not None and report.answers["home"] == "files"
    assert [r["file"] for r in report.answers["revalidations"]] == ["one.yaml"]
    assert answered in _points(result)


def collection(*ids: str) -> str:
    """A collection file whose entries, each anchored to the CLI, are `ids`."""
    entries = {
        entry_id: {"title": entry_id, "pkit": {"friction": {"anchors": {"path": ["src/cli/**"]}}}}
        for entry_id in ids
    }
    sections = "".join(f"## {entry_id}\n\nThe entry {entry_id}.\n\n" for entry_id in ids)
    return f"---\n{json.dumps(entries, indent=2)}\n---\n\n{sections}"


def test_an_entry_moved_between_collection_files_is_not_followed(timeline: Timeline) -> None:
    timeline.start({"docs/a.md": collection("n1", "n2"), "docs/b.md": collection("m1")})
    timeline.commit("answer", {answer_path("one"): answers(entry("docs/a.md#n1", at=T1))})
    timeline.commit(
        "move the entry",
        {"docs/a.md": collection("n2"), "docs/b.md": collection("m1", "n1")},
    )
    result = _check(timeline)
    report = _report(result, "docs/b.md#n1")
    assert report.answers is not None and report.answers["revalidations"] == []
    assert result.prunable == ("one.yaml",)


def test_an_entry_removed_and_added_back_starts_its_answers_again(timeline: Timeline) -> None:
    """An entry's history starts again where it was last added to its file (COR-050 point 3,
    COR-062 point 6): the answer file that answered it before its removal answers it no more.
    It has no live answer, its point is where it was added back, and a change to its anchor
    after that is asked of it from there."""
    timeline.start({"docs/a.md": collection("n1", "n2")})
    timeline.commit(
        "answer",
        {answer_path("one"): answers(entry("docs/a.md#n1", at=T1, deferred=((CLI, "until #12"),)))},
    )
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit("remove the entry", {"docs/a.md": collection("n2")})
    added = timeline.commit("add it back", {"docs/a.md": collection("n1", "n2")})
    result = _check(timeline)
    report = _report(result, "docs/a.md#n1")
    assert report.answers is not None
    assert (report.answers["revalidations"], report.answers["deferrals"]) == ([], [])
    assert _points(result, "docs/a.md#n1") == [added]
    assert report.state is fr.ArtefactState.CURRENT
    assert result.prunable == ("one.yaml",)

    changed = timeline.commit("change the CLI again", {"src/cli/main.py": "print('v3')\n"})
    result = _check(timeline)
    assert [
        (f.kind.value, f.origin.sha if f.origin else None)
        for f in result.findings
        if f.location == "docs/a.md#n1"
    ] == [("stale", changed)]


def test_an_entry_its_file_kept_keeps_its_answers(timeline: Timeline) -> None:
    """Only an entry removed and added back starts again. One its file held throughout keeps
    its answer and its point, whatever else the file lost and got back, and so does one a
    line of work removed where the merge kept it."""
    repo = timeline.adopter
    timeline.start({"docs/a.md": collection("n1", "n2")})
    answered = timeline.commit(
        "answer", {answer_path("one"): answers(entry("docs/a.md#n1", at=T1))}
    )
    timeline.commit("remove the other entry", {"docs/a.md": collection("n1")})
    timeline.commit("add the other back", {"docs/a.md": collection("n1", "n2")})
    repo.checkout("side", create=True)
    timeline.commit("side: remove the entry", {"docs/a.md": collection("n2")})
    repo.checkout("main")
    merging = repo.git("merge", "-q", "--no-ff", "--no-commit", "side", check=False)
    assert merging.returncode == 0, merging.stdout + merging.stderr
    timeline.commit("merge side, keeping the entry", {"docs/a.md": collection("n1", "n2")})
    result = _check(timeline)
    report = _report(result, "docs/a.md#n1")
    assert report.answers is not None
    assert [r["file"] for r in report.answers["revalidations"]] == ["one.yaml"]
    assert _points(result, "docs/a.md#n1") == [answered]
    assert result.prunable == ()


# --- answered apart --------------------------------------------------------------------


def _apart(timeline: Timeline) -> str:
    """Two lines of work answer the guide, neither reading the other; both merge."""
    repo = timeline.adopter
    timeline.start({GUIDE: bare_guide()})
    repo.checkout("one", create=True)
    timeline.commit("answer on one", {answer_path("one"): answers(entry(at=T1))})
    repo.checkout("main")
    repo.checkout("two", create=True)
    timeline.commit("answer on two", {answer_path("two"): answers(entry(at=T2))})
    repo.checkout("main")
    timeline.merge("one")
    return timeline.merge("two")


def test_two_revalidations_made_apart_are_debt_from_the_first_commit_holding_both(
    timeline: Timeline,
) -> None:
    both = _apart(timeline)
    result = _check(timeline)
    report = _report(result)
    assert report.state is fr.ArtefactState.CURRENT  # never stale
    (finding,) = [f for f in result.findings if f.kind is fr.RepositoryFindingKind.ANSWERED_APART]
    assert finding.origin is not None and finding.origin.sha == both
    assert finding.files == ("one.yaml", "two.yaml")
    assert not result.failed
    assert report.answers is not None and report.answers["answered_apart"] == [
        ["one.yaml", "two.yaml"]
    ]

    listing = frep.run_debt(timeline.adopter.root)
    assert [(e.finding.kind.value, e.origin.sha) for e in listing.entries] == [
        ("answered-apart", both)
    ]
    debt = json.loads(frep.render_debt_json(listing))
    assert debt["counts"]["answered-apart"] == 1
    assert debt["debt"][0]["files"] == ["one.yaml", "two.yaml"]


def test_a_revalidation_that_reads_both_clears_the_debt(timeline: Timeline) -> None:
    _apart(timeline)
    cleared = timeline.commit(
        "judge the combined state",
        {answer_path("three"): answers(entry(at=T3, read=("one", "two")))},
    )
    result = _check(timeline)
    assert _kinds(result) == []
    assert _points(result) == [cleared]
    assert result.prunable == ("one.yaml", "two.yaml")


def test_the_check_parses_each_version_of_an_answer_file_once(
    timeline: Timeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The names history agrees with are read from the versions the points are read from
    (COR-062 points 5 and 6), so each version is parsed once for both (#2405)."""
    _apart(timeline)
    timeline.commit(
        "judge the combined state",
        {answer_path("three"): answers(entry(at=T3, read=("one", "two")))},
    )
    parsed: list[bytes | None] = []
    read = af.read_answer_file

    def reading(name: str, raw: bytes | None) -> af.AnswerFile:
        parsed.append(raw)
        return read(name, raw)

    monkeypatch.setattr(af, "read_answer_file", reading)
    assert _kinds(_check(timeline)) == []
    assert len(parsed) == len(set(parsed)) == 3


def test_an_anchor_changed_since_only_one_of_two_apart_is_no_friction(
    timeline: Timeline,
) -> None:
    repo = timeline.adopter
    timeline.start({GUIDE: bare_guide()})
    repo.checkout("one", create=True)
    timeline.commit("answer on one", {answer_path("one"): answers(entry(at=T1))})
    repo.checkout("main")
    repo.checkout("two", create=True)
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit("answer on two", {answer_path("two"): answers(entry(at=T2))})
    repo.checkout("main")
    timeline.merge("one")
    timeline.merge("two")
    result = _check(timeline)
    # The CLI differs from what it stood on at one's point, not at two's: measured as before.
    assert _kinds(result) == [("answered-apart", None)]


def test_a_void_name_keeps_the_answer_it_named_live(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    # A name first carried before the file it names was added: history does not agree.
    timeline.commit(
        "answer naming ahead", {answer_path("two"): answers(entry(at=T2, read=("one",)))}
    )
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    result = _check(timeline)
    assert _kinds(result) == [("answered-apart", None)]


def test_a_name_carried_on_two_lines_is_honoured_where_one_agrees(timeline: Timeline) -> None:
    repo = timeline.adopter
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    repo.checkout("topic", create=True)
    picked = timeline.commit(
        "answer again", {answer_path("two"): answers(entry(at=T2, read=("one",)))}
    )
    repo.checkout("main")
    repo.checkout("other", create=True)
    timeline.cherry_pick(picked)
    repo.checkout("main")
    timeline.merge("topic")
    timeline.merge("other")
    result = _check(timeline)
    assert _kinds(result) == []
    assert [r["file"] for r in _answers(result)["revalidations"]] == ["two.yaml"]


# --- deferrals in answer files ---------------------------------------------------------


def test_a_deferral_in_an_answer_file_covers_its_anchor_until_it_changes_again(
    timeline: Timeline,
) -> None:
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    deferred = timeline.commit(
        "defer the CLI",
        {answer_path("two"): answers(entry(read=("one",), deferred=((CLI, "until #12"),)))},
    )
    result = _check(timeline)
    assert [
        (f.kind.value, f.origin.sha if f.origin else None, f.reason) for f in result.findings
    ] == [("deferred", deferred, "until #12")]
    assert _report(result).state is fr.ArtefactState.DEFERRED

    again = timeline.commit("change the CLI again", {"src/cli/main.py": "print('v3')\n"})
    result = _check(timeline)
    found = without_over_broad(result.findings)
    assert [(f.kind.value, f.origin.sha if f.origin else None) for f in found] == [
        ("stale", again),
        ("deferred", deferred),
    ]


def test_a_deferral_moved_out_of_the_block_keeps_its_point(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide(at=T1, outcome="unchanged", because="holds")})
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    deferred = timeline.commit(
        "defer in the block",
        {
            GUIDE: bare_guide(
                at=T1,
                outcome="unchanged",
                because="holds",
                deferred=[("path", "src/cli/**", "until #12")],
            )
        },
    )
    timeline.commit(
        "move the answers",
        {
            GUIDE: bare_guide(),
            answer_path("moved-0123456789ab"): answers(
                entry(at=T1, because="holds", deferred=((CLI, "until #12"),))
            ),
        },
    )
    result = _check(timeline)
    found = without_over_broad(result.findings)
    assert [(f.kind.value, f.origin.sha if f.origin else None) for f in found] == [
        ("deferred", deferred)
    ]


#: The reason the deferral moved out of the block gives.
MOVED_REASON = "until the rename lands"

#: How a block may write `MOVED_REASON` in YAML text, each at an edge of the prefilter
#: of the walk to a deferral's point (`Walker._may_carry_reason`): plain, folded over two
#: lines, spelt by escapes, and joined across a line by an escaped line break.
REASON_SPELLINGS = {
    "plain": MOVED_REASON,
    "folded": "until the\n            rename lands",
    "escaped": '"unt\\x69l the ren\\u0061me lands"',
    "escaped line break": '"until the re\\\n            name lands"',
}


def _deferring_guide(reason: str, *, body: str = "Body.") -> str:
    """`bare_guide` revalidated at T1, its block deferring the CLI, written as YAML text
    with the reason spelt as `reason` writes it."""
    return (
        "---\nid: guide\npkit:\n  friction:\n    anchors:\n      path:\n"
        "        - src/cli/**\n        - src/core/**\n    revalidated:\n"
        f"      at: '{T1}'\n      outcome: unchanged\n      unchanged-because: holds\n"
        "      deferred:\n        - anchor:\n"
        "            kind: path\n            value: src/cli/**\n"
        f"          reason: {reason}\n---\n\n{body}\n"
    )


def _deferrals_found(result: fr.RepositoryCheck) -> list[tuple[str, str | None]]:
    """(kind, origin commit) per finding but the over-broad, then each deferral point of
    the guide's report."""
    found = [
        (f.kind.value, f.origin.sha if f.origin else None)
        for f in without_over_broad(result.findings)
    ]
    points = [(a.value, p.sha if p else None) for a, p in _report(result).deferral_points]
    return found + points


def _read_exactly(timeline: Timeline, monkeypatch: pytest.MonkeyPatch) -> fr.RepositoryCheck:
    """The whole check, the walk to a deferral's point parsing every version of the file
    rather than those its prefilter passes: the exact reading the prefilter speeds."""
    with monkeypatch.context() as patched:
        patched.setattr(fh.Walker, "_may_carry_reason", lambda _self, _state, _words: True)
        return _check(timeline)


@pytest.mark.parametrize("spelling", sorted(REASON_SPELLINGS))
def test_a_deferral_moved_out_of_the_block_keeps_its_point_however_the_block_spells_it(
    timeline: Timeline, monkeypatch: pytest.MonkeyPatch, spelling: str
) -> None:
    """The block writes the reason in a form the prefilter of the walk must not pass over,
    the escaped ones holding none of its words as written: the deferral moved out keeps
    the block's point, as the exact reading finds."""
    timeline.start({GUIDE: bare_guide(at=T1, outcome="unchanged", because="holds")})
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    deferred = timeline.commit(
        "defer in the block", {GUIDE: _deferring_guide(REASON_SPELLINGS[spelling])}
    )
    timeline.commit(
        "move the answers",
        {
            GUIDE: bare_guide(),
            answer_path("moved-0123456789ab"): answers(
                entry(at=T1, because="holds", deferred=((CLI, MOVED_REASON),))
            ),
        },
    )
    found = _deferrals_found(_check(timeline))
    assert found == [("deferred", deferred), (CLI.value, deferred)]
    assert found == _deferrals_found(_read_exactly(timeline, monkeypatch))


def test_a_reason_only_the_body_writes_puts_no_deferral_back(
    timeline: Timeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The block deferred the CLI for another reason, and only the body writes the reason
    the answer file gives. The prefilter of the walk searches the part of a version a parse
    reads data from, never the body, so the answer file's deferral starts a point of its
    own, as the exact reading finds."""
    said = f"The guide is deferred {MOVED_REASON}."
    timeline.start({GUIDE: bare_guide(at=T1, outcome="unchanged", because="holds", body=said)})
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit("defer in the block", {GUIDE: _deferring_guide("waiting", body=said)})
    moved = timeline.commit(
        "move the answers",
        {
            GUIDE: bare_guide(body=said),
            answer_path("moved-0123456789ab"): answers(
                entry(at=T1, because="holds", deferred=((CLI, MOVED_REASON),))
            ),
        },
    )
    found = _deferrals_found(_check(timeline))
    assert found == [("deferred", moved), (CLI.value, moved)]
    assert found == _deferrals_found(_read_exactly(timeline, monkeypatch))


def test_a_revalidation_made_apart_does_not_reach_a_deferral(timeline: Timeline) -> None:
    repo = timeline.adopter
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    repo.checkout("defer", create=True)
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit(
        "defer the CLI",
        {answer_path("two"): answers(entry(read=("one",), deferred=((CLI, "until #12"),)))},
    )
    repo.checkout("main")
    repo.checkout("other", create=True)
    timeline.commit("revalidate", {answer_path("three"): answers(entry(at=T2, read=("one",)))})
    repo.checkout("main")
    timeline.merge("other")
    timeline.merge("defer")
    result = _check(timeline)
    # The revalidation read neither the deferral's file nor keeps it: the deferral is
    # not reached, so it still answers the CLI's change, which happened after one.
    (deferral,) = _answers(result)["deferrals"]
    assert (deferral["file"], deferral["kept"]) == ("two.yaml", False)
    assert [k for k, _a in _kinds(result)] == ["deferred"]


# --- where a deferral was first carried, walked once for a run -------------------------

#: A deferral's reason in the tests of the walk to its first carrying.
REASON = "until #12"

#: What the walk is asked: the artefact, the anchor and the reason.
Asked = tuple[Artefact, Anchor, str | None]


@contextmanager
def _answer_history(root: Path, head: str) -> Iterator[af.AnswerHistory]:
    """The answer files through the history of `head`, as one run of a check reads them."""
    history = fh.read_history(root, head)
    blobs = BlobReader(root)
    try:
        yield af.AnswerHistory(history, fh.Walker(history, blobs), blobs)
    finally:
        blobs.close()


def _artefact(root: Path, location: str) -> Artefact:
    (found,) = [a for a in discover_artefacts(root).artefacts if a.location == location]
    return found


def _first_carried(history: af.AnswerHistory, asked: Asked) -> tuple[list[str], bool]:
    """Where the artefact's answers first carried the deferral, by commit, and whether that
    lies beyond a shallow clone."""
    points, beyond = history.deferral_carried(*asked)
    return [history.history.commits[index].sha for index in points], beyond


def _kept_and_walked(
    root: Path, head: str, asked: Sequence[Asked]
) -> tuple[list[tuple[list[str], bool]], list[tuple[list[str], bool]]]:
    """Each of `asked` in turn from one history, as a run asks them, then each from a
    history of its own, which keeps nothing from another question."""
    with _answer_history(root, head) as history:
        kept = [_first_carried(history, each) for each in asked]
    walked: list[tuple[list[str], bool]] = []
    for each in asked:
        with _answer_history(root, head) as history:
            walked.append(_first_carried(history, each))
    return kept, walked


def _deferring(location: str = GUIDE, reason: str | None = REASON) -> str:
    """An answer file deferring the CLI on `location`, with `reason` or none."""
    deferral: dict[str, Any] = {"anchor": {"kind": CLI.kind, "value": CLI.value}}
    if reason is not None:
        deferral["reason"] = reason
    return answers({"artefact": location, "revalidated": {"deferred": [deferral]}})


def test_a_deferrals_first_carrying_is_walked_once_for_the_run(
    timeline: Timeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Different deferrals of one anchor lead back to the same first one, so the walk to
    where it was first carried runs once in a run for each input (ADR-115 point 1)."""
    timeline.start({GUIDE: bare_guide()})
    deferred = timeline.commit("defer", {answer_path("one"): _deferring()})
    walks: list[Anchor] = []
    walk = fh.Walker.deferral_point

    def counted(
        self: fh.Walker, like: Artefact, anchor: Anchor, reason: str | None = None
    ) -> fh.Deferred:
        walks.append(anchor)
        return walk(self, like, anchor, reason)

    monkeypatch.setattr(fh.Walker, "deferral_point", counted)
    root = timeline.adopter.root
    asked = (_artefact(root, GUIDE), CLI, REASON)
    with _answer_history(root, timeline.adopter.head()) as history:
        found = [_first_carried(history, asked) for _ in range(2)]
    assert found == [([deferred], False)] * 2
    assert walks == [CLI]


def test_two_entries_of_one_file_deferring_alike_keep_each_its_own_first_carrying(
    timeline: Timeline,
) -> None:
    timeline.start({"docs/a.md": collection("n1", "n2")})
    first = timeline.commit("defer n1", {answer_path("one"): _deferring("docs/a.md#n1")})
    second = timeline.commit("defer n2", {answer_path("two"): _deferring("docs/a.md#n2")})
    root = timeline.adopter.root
    asked = [(_artefact(root, f"docs/a.md#{n}"), CLI, REASON) for n in ("n1", "n2", "n1")]
    kept, walked = _kept_and_walked(root, timeline.adopter.head(), asked)
    assert kept == walked == [([first], False), ([second], False), ([first], False)]


def test_one_location_seen_another_way_keeps_the_walks_own_first_carrying(
    timeline: Timeline,
) -> None:
    """The artefact read under another place, with links set aside or as a rule set's: the
    walk reads each, so each is asked of the walk itself."""
    timeline.start({GUIDE: bare_guide()})
    deferred = timeline.commit("defer", {answer_path("one"): _deferring()})
    root = timeline.adopter.root
    like = _artefact(root, GUIDE)
    seen = [
        like,
        replace(like, place=replace(like.place, pattern="docs/*.md")),
        replace(like, aside=SetAside(("https://example.com/**",))),
        replace(like, rule_set=RuleSetPlace(like.place, None)),
    ]
    kept, walked = _kept_and_walked(root, timeline.adopter.head(), [(s, CLI, REASON) for s in seen])
    assert kept == walked == [([deferred], False)] * len(seen)


def test_a_deferral_with_no_reason_keeps_a_first_carrying_of_its_own(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    unreasoned = timeline.commit(
        "defer, saying why not", {answer_path("one"): _deferring(reason=None)}
    )
    reasoned = timeline.commit("defer, saying why", {answer_path("two"): _deferring()})
    root = timeline.adopter.root
    like = _artefact(root, GUIDE)
    asked = [(like, CLI, None), (like, CLI, REASON), (like, CLI, None)]
    kept, walked = _kept_and_walked(root, timeline.adopter.head(), asked)
    assert kept == walked == [([unreasoned], False), ([reasoned], False), ([unreasoned], False)]


def test_a_first_carrying_beyond_a_shallow_clone_is_kept_as_beyond(
    timeline: Timeline, tmp_path: Path
) -> None:
    repo = timeline.adopter
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("defer", {answer_path("one"): _deferring()})
    timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    shallow = tmp_path / "shallow"
    repo.git("clone", "-q", "--depth", "1", f"file://{repo.root}", str(shallow))
    asked = [(_artefact(shallow, GUIDE), CLI, REASON)] * 2
    kept, walked = _kept_and_walked(shallow, GitRepo(shallow).head(), asked)
    assert kept == walked == [([], True)] * 2


# --- the folder is never a place, an anchor's file or surface --------------------------


def test_no_anchor_stands_on_an_answer_file(timeline: Timeline) -> None:
    timeline.start(
        {
            GUIDE: document(
                "guide",
                anchors={"path": [".pkit/project/**"]},
                at=T1,
                outcome="unchanged",
                because="holds",
            ),
            "docs/folder.md": document(
                "folder", anchors={"path": [f"{FOLDER}/**"]}, at=T1, outcome="updated"
            ),
        },
        friction_config(surface=[".pkit/project"]),
    )
    timeline.commit("an answer file", {answer_path("one"): answers(entry("docs/x.md", at=T1))})
    result = _check(timeline)
    assert ("stale", ".pkit/project/**") not in _kinds(result)
    (dead,) = [f for f in result.findings if f.kind is fr.RepositoryFindingKind.DEAD_ANCHOR]
    assert dead.location == "docs/folder.md" and "only answer files" in dead.message
    # The declared surface leaves the answer files out (COR-050 point 8).
    assert result.surface == 1 and result.uncovered == ()


def test_no_place_reads_a_file_in_the_answer_folder(timeline: Timeline) -> None:
    without_shipped_rule_sets(timeline.adopter)
    timeline.start(
        {f"{FOLDER}/notes.md": document("notes", anchors={"path": ["src/**"]})},
        friction_config(places=("docs", ".pkit/project")),
    )
    result = _check(timeline)
    assert result.artefacts == 0


# --- validation --------------------------------------------------------------------------


def _validate(timeline: Timeline) -> list[tuple[str, str, str]]:
    result = fv.validate_friction(timeline.adopter.root)
    return [
        (f.location, f.kind.value, f.severity.value)
        for f in result.findings
        if f.kind in fv.ANSWER_KINDS
    ]


def test_validation_fails_what_cannot_be_read_and_what_departs_from_the_schema(
    timeline: Timeline,
) -> None:
    timeline.start({GUIDE: bare_guide()})
    timeline.adopter.write(
        {
            answer_path("broken"): "answers: [unclosed\n",
            answer_path("unknown"): answers({**entry(at=T1), "colour": "red"}),
            answer_path("empty"): '{"answers": []}\n',
        }
    )
    assert sorted(_validate(timeline)) == [
        (answer_path("broken"), "unreadable-answer-file", "error"),
        (answer_path("empty"), "malformed-answer-file", "error"),
        (answer_path("unknown"), "malformed-answer-file", "error"),
    ]


def test_validation_fails_repeats_and_two_answers_naming_each_other(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    timeline.adopter.write(
        {
            answer_path("twice"): answers(entry(at=T1), entry(at=T2)),
            answer_path("again"): answers(entry(deferred=((CLI, "until #1"), (CLI, "until #2")))),
            answer_path("x"): answers(entry(at=T1, read=("y",))),
            answer_path("y"): answers(entry(at=T2, read=("x",))),
        }
    )
    assert sorted(_validate(timeline)) == [
        (answer_path("again"), "duplicate-answer-deferral", "error"),
        (answer_path("twice"), "duplicate-answer-entry", "error"),
        (answer_path("x"), "mutual-read", "error"),
        (answer_path("y"), "mutual-read", "error"),
    ]


def test_an_answer_on_what_is_gone_is_reported_never_failed(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    timeline.adopter.write(
        {
            answer_path("gone"): answers(entry("docs/nothing.md", at=T1)),
            answer_path("undeclared"): answers(
                entry(deferred=((Anchor("path", "src/gone/**"), "until #3"),))
            ),
        }
    )
    assert sorted(_validate(timeline)) == [
        (answer_path("gone"), "answer-on-what-is-gone", "report"),
        (answer_path("undeclared"), "answer-on-what-is-gone", "report"),
    ]


def test_a_revisit_entry_on_an_artefact_no_link_reads_is_reported_gone(
    timeline: Timeline,
) -> None:
    """The guide declares no link, so a revisit entry on it takes no target: the reading
    of a state holds it not live, and validation reports it, as the prune counts it."""
    timeline.start({GUIDE: bare_guide()})
    timeline.adopter.write(
        {answer_path("revisit"): answers(entry(revisited=((CLI, "unchanged", "holds"),)))}
    )
    assert _validate(timeline) == [(answer_path("revisit"), "answer-on-what-is-gone", "report")]


class _NoLinks:
    """A discovery that is never asked for an artefact's links."""

    def links(self, artefact: object) -> tuple[()]:
        raise AssertionError(f"asked for the links of {artefact}")


def test_an_artefact_no_entry_names_is_judged_without_its_links() -> None:
    """An artefact no answer names has nothing to judge, so its links are not read: the
    reading costs nothing where no answer file names it (#1871)."""
    one = af.read_answer_file("one.yaml", answers(entry("docs/other.md", at=T1)).encode())
    state = af.StateAnswers(
        {"one.yaml": one},
        lambda _reader, names: names,
        lambda artefact: (artefact.location,),
    )

    class _Guide:
        location = GUIDE
        path = GUIDE
        anchors: Mapping[str, tuple[str, ...]] = {"path": ("src/cli/**",)}

    judged = state.liveness(cast(Any, _Guide()), cast(Any, _NoLinks()))
    assert judged.entries == () and judged.revisits == ()


def test_validation_follows_a_location_through_a_rename(timeline: Timeline) -> None:
    timeline.start({"docs/old.md": bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry("docs/old.md", at=T1))})
    timeline.rename("docs/old.md", GUIDE)
    assert _validate(timeline) == []


def test_validation_says_nothing_without_answer_files(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    assert _validate(timeline) == []


@pytest.mark.parametrize(
    ("block", "pointer"),
    [
        ({"at": T1, "outcome": "unchanged", "because": "the block answers"}, "revalidated"),
        ({}, None),
    ],
    ids=["revalidated", "none"],
)
def test_validation_fails_each_answer_left_in_a_block_once_answer_files_exist(
    timeline: Timeline, block: dict[str, str], pointer: str | None
) -> None:
    """Answers live in answer files: one left in an artefact's block fails, naming the
    move that takes it out (COR-062 points 1, 10 and 11). A block holding none passes."""
    timeline.start({GUIDE: bare_guide(**block), "docs/plain.md": document("plain")})
    timeline.adopter.write({answer_path("one"): answers(entry(at=T2))})
    found = [
        f
        for f in fv.validate_friction(timeline.adopter.root).findings
        if f.kind
        in (fv.FrictionFindingKind.ANSWER_IN_BLOCK, fv.FrictionFindingKind.ANSWERS_NOT_MOVED)
    ]
    if pointer is None:
        assert found == []
        return
    (finding,) = found
    assert (finding.location, finding.pointer, finding.severity) == (
        GUIDE,
        f"/pkit/friction/{pointer}",
        fv.Severity.ERROR,
    )
    assert f"`{pointer}`" in finding.message and af.MOVE_COMMAND in finding.message


# --- the machine-readable outputs --------------------------------------------------------


def test_explain_gives_the_live_answers_with_their_points(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    answered = timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    result = CliRunner().invoke(main, ["friction", "explain", "guide", "--json"])
    assert result.exit_code == 0, result.output
    doc = json.loads(result.output)
    assert doc["answers_folder"] == FOLDER
    assert doc["answers"]["home"] == "files"
    (revalidation,) = doc["answers"]["revalidations"]
    assert (revalidation["file"], revalidation["at"], revalidation["outcome"]) == (
        "one.yaml",
        T1,
        "unchanged",
    )
    assert [p["commit"] for p in revalidation["points"]] == [answered]


def test_the_check_counts_the_files_a_prune_would_remove(timeline: Timeline) -> None:
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    timeline.commit("answer again", {answer_path("two"): answers(entry(at=T2, read=("one",)))})
    result = CliRunner().invoke(main, ["friction", "check", "--all", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["answers"] == {
        "folder": FOLDER,
        "files": 2,
        "prunable": ["one.yaml"],
    }


# --- what a prune removes (COR-062 point 8) ------------------------------------------------


def _prune(timeline: Timeline) -> tuple[tuple[str, ...], dict[str, str]]:
    """What a prune removes at HEAD, by name, and what it keeps, by name to why — as the
    whole-repository check counts it, and as `pkit friction prune` plans it."""
    from project_kit import friction_prune

    plan = friction_prune.plan_prune(timeline.adopter.root)
    removes = tuple(af.name_of(rel) for rel in plan.remove)
    assert _check(timeline).prunable == removes
    return removes, {af.name_of(k.path): k.why for k in plan.kept}


def test_a_prune_keeps_a_file_whose_removal_brings_back_an_answer_it_replaced(
    timeline: Timeline,
) -> None:
    """`one` answers the guide and `other`, `two` read it and `three` read only `two`. `one`
    stays for its live answer on `other`, so removing `two` would bring its answer on the
    guide back beside `three` (COR-062 point 8, "What stays replaced"): `two` is kept."""
    other = document("other", anchors={"path": ["src/core/**"]})
    timeline.start({GUIDE: bare_guide(), "docs/other.md": other})
    timeline.commit(
        "answer both",
        {answer_path("one"): answers(entry(at=T1), entry("docs/other.md", at=T1))},
    )
    timeline.commit(
        "answer the guide",
        {answer_path("two"): answers(entry(at=T2, because="the CLI moved", read=("one",)))},
    )
    timeline.commit(
        "answer it again, reading two alone",
        {answer_path("three"): answers(entry(at=T3, because="moved again", read=("two",)))},
    )
    removes, kept = _prune(timeline)
    assert removes == ()
    assert list(kept) == ["two.yaml"]
    assert "brings back the answer on docs/guide.md in one.yaml" in kept["two.yaml"]

    # Once an answer that read `one` replaces them, `two` goes, and `three` with it.
    timeline.commit(
        "answer, reading all",
        {
            answer_path("four"): answers(
                entry(at="2026-10-04T10:00:00Z", because="all read", read=("one", "two", "three"))
            )
        },
    )
    assert _prune(timeline) == (("three.yaml", "two.yaml"), {})


def test_files_a_prune_removes_together_bring_nothing_back(timeline: Timeline) -> None:
    """`two` read `one`, and `three` read only `two`: removed together, neither comes back."""
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("answer", {answer_path("one"): answers(entry(at=T1))})
    timeline.commit(
        "answer again",
        {answer_path("two"): answers(entry(at=T2, because="the CLI moved", read=("one",)))},
    )
    timeline.commit(
        "and again",
        {answer_path("three"): answers(entry(at=T3, because="moved again", read=("two",)))},
    )
    assert _prune(timeline) == (("one.yaml", "two.yaml"), {})


def test_a_prune_keeps_a_file_a_live_deferral_keeps_its_point_from(timeline: Timeline) -> None:
    """`two`'s deferral replaces `one`'s and keeps its point (COR-062 point 6). Without
    `one`, it would start a point of its own, covering the CLI's change between them, so
    `one` is kept and the change stays friction."""
    timeline.start({GUIDE: bare_guide()})
    timeline.commit("defer", {answer_path("one"): answers(entry(deferred=((CLI, "until #1"),)))})
    changed = timeline.commit("change the CLI", {"src/cli/main.py": "print('v2')\n"})
    timeline.commit(
        "reword",
        {answer_path("two"): answers(entry(read=("one",), deferred=((CLI, "until #2"),)))},
    )
    removes, kept = _prune(timeline)
    assert removes == ()
    assert list(kept) == ["one.yaml"] and "keeps its point from it" in kept["one.yaml"]
    stale = [
        f.origin.sha if f.origin else None
        for f in _check(timeline).findings
        if f.location == GUIDE and f.kind is fr.RepositoryFindingKind.STALE
    ]
    assert stale == [changed]


def test_the_data_binding_never_claims_an_answer_file(timeline: Timeline) -> None:
    from project_kit import data_validate

    timeline.start({GUIDE: bare_guide(), CONFIG: friction_config()})
    timeline.adopter.write({answer_path("one"): answers({**entry(at=T1), "colour": "red"})})
    root = timeline.adopter.root
    assert all(
        not af.is_answer_file(p.relative_to(root).as_posix())
        for p in data_validate.discover_repository_data_files(root)
    )
    report = data_validate.validate_path(root / answer_path("one"), root)
    assert report.files_checked == 1 and report.has_errors
