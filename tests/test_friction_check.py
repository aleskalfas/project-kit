"""Tests for the friction change check, `pkit friction check` (Task #990, COR-050).

Every test stands up a real adopter repository, its install committed once per
session (`committed_adopter`). It commits a base state on `main`, branches
`feature` off it and makes real commits (or leaves uncommitted work) before
running the check against `main`. The documents come from
`tests.friction_documents`.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import answer_files as af
from project_kit import friction_check as fc
from project_kit import friction_discovery as fd
from project_kit import friction_git
from project_kit.cli import main
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.anchor_kind_capabilities import ASKED, register_kinds
from tests.friction_documents import (
    ADR,
    ADR_OVERLAY,
    CONFIG,
    NOTES,
    NOTES_HOLD,
    POINTED,
    SOURCE,
    T1,
    T2,
    adr,
    answer_file_names,
    commit_install,
    document,
    friction_config,
    guide,
    notes,
    pointed_record,
)
from tests.in_process import start_in_process
from tests.shipped_rule_sets import without_shipped_rule_sets

#: The documents here say each artefact's answers beside its anchors, and each write
#: takes them into answer files, as a change writes them (COR-062 point 1).
pytestmark = pytest.mark.usefixtures("answers_in_files")

#: The guide as a commit holds it: its answers in an answer file, its block holding its
#: anchors alone.
ANSWERED_ELSEWHERE = guide(at=None, outcome=None, because=None)


@pytest.fixture
def repo(committed_adopter: AdopterRepo) -> AdopterRepo:
    return committed_adopter


def _start(adopter: AdopterRepo, files: dict[str, str], config: str | None = None) -> None:
    """Commit the base state on `main`, on the install the template committed
    (`commit_install`), and branch `feature` off it."""
    adopter.write({CONFIG: config or friction_config(), **SOURCE, **files})
    adopter.commit("base", files=None)
    adopter.checkout("feature", create=True)


def _run(adopter: AdopterRepo, **kwargs: Any) -> fc.ChangeCheck:
    return fc.run_change_check(adopter.root, "main", **kwargs)


def _summary(result: fc.ChangeCheck) -> list[tuple[str, str | None, str | None, str | None]]:
    """(kind, location, anchor, answer) per finding, in report order."""
    return [
        (
            f.kind.value,
            f.location,
            None if f.anchor is None else f"{f.anchor.kind}:{f.anchor.value}",
            None if f.answer is None else f.answer.value,
        )
        for f in result.findings
    ]


# --- the three answers ---------------------------------------------------------


def test_a_changed_anchor_answered_by_an_update_is_not_friction(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI and update the guide",
        {
            "src/cli/main.py": "print('cli v2')\n",
            "docs/guide.md": guide(at=T2, outcome="updated", because=None, body="Body, v2."),
        },
    )
    result = _run(repo)
    assert _summary(result) == [
        ("answered", "docs/guide.md", "path:src/cli/**", "updated"),
    ]
    assert result.findings[0].artefact == "guide"
    assert not result.failing


def test_unchanged_with_a_new_justification_answers(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; the guide still holds",
        {
            "src/cli/main.py": "print('cli, refactored')\n",
            "docs/guide.md": guide(at=T2, because="a refactor: nothing the guide says moved"),
        },
    )
    (finding,) = _run(repo).findings
    assert finding.kind is fc.FindingKind.ANSWERED
    assert finding.answer is fc.Answer.UNCHANGED
    assert "a refactor: nothing the guide says moved" in finding.message


def test_a_deferral_introduced_in_the_diff_answers_its_anchor(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; defer the guide",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "docs/guide.md": guide(deferred=[("path", "src/cli/**", "rewrite after the rename")]),
        },
    )
    (finding,) = _run(repo).findings
    assert (finding.kind, finding.answer) == (fc.FindingKind.ANSWERED, fc.Answer.DEFERRED)
    assert "rewrite after the rename" in finding.message


def test_a_changed_anchor_without_an_answer_is_friction(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("change the CLI only", {"src/cli/main.py": "print('cli v4')\n"})
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert "revalidate the artefact, or defer the anchor" in result.findings[0].message


def test_a_pre_existing_deferral_does_not_cover_a_new_change(repo: AdopterRepo) -> None:
    deferred = [("path", "src/cli/**", "waiting on the rename")]
    _start(repo, {"docs/guide.md": guide(deferred=deferred)})
    repo.commit("change the CLI again", {"src/cli/main.py": "print('cli v5')\n"})
    (finding,) = _run(repo).findings
    assert finding.kind is fc.FindingKind.FRICTION
    assert "its deferral predates this diff" in finding.message


# --- a bump with nothing behind it ---------------------------------------------------


@pytest.mark.parametrize(
    ("head", "reason"),
    [
        pytest.param(
            guide(at=T2),
            "`unchanged-because` is the same as that of a revalidation it read",
            id="same-justification",
        ),
        pytest.param(
            guide(at=T2, outcome="updated", because=None),
            "`outcome: updated`, but the content did not change",
            id="updated-without-content-change",
        ),
        pytest.param(
            guide(at=T2, because="a new reason", body="Body, edited."),
            "`outcome: unchanged`, but the content changed",
            id="unchanged-although-content-changed",
        ),
    ],
)
def test_a_marker_bump_with_nothing_behind_it(repo: AdopterRepo, head: str, reason: str) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("bump the marker", {"docs/guide.md": head})
    result = _run(repo)
    assert _summary(result) == [("bump", "docs/guide.md", None, None)]
    assert reason in result.findings[0].message
    assert result.failing


def test_a_bump_answers_no_changed_anchor(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; bump without a new reason",
        {"src/cli/main.py": "print('cli v6')\n", "docs/guide.md": guide(at=T2)},
    )
    assert [kind for kind, *_ in _summary(_run(repo))] == ["friction", "bump"]


def test_a_voluntary_revalidation_is_reported_as_such(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "improve the guide",
        {"docs/guide.md": guide(at=T2, outcome="updated", because=None, body="Clearer.")},
    )
    assert _summary(_run(repo)) == [("revalidated", "docs/guide.md", None, "updated")]


def test_a_reformatted_marker_is_not_a_revalidation(repo: AdopterRepo) -> None:
    # The same instant written unquoted: the parsed value of `at` did not change.
    written = "---\nid: guide\npkit:\n  friction:\n    anchors: {path: [src/cli/**]}\n"
    revalidated = "    revalidated: {at: %s, outcome: unchanged, unchanged-because: %s}\n"
    base = written + revalidated % (f'"{T1}"', "holds") + "---\n\nBody.\n"
    head = written + revalidated % (T1, "a new reason") + "---\n\nBody.\n"
    _start(repo, {"docs/guide.md": base})
    repo.commit("touch", {"src/cli/main.py": "print('x')\n", "docs/guide.md": head})
    assert [kind for kind, *_ in _summary(_run(repo))] == ["friction"]


# --- the cascade along artefact anchors, in truth-chain order ------------------------


def _chain() -> dict[str, str]:
    """`c` anchors `b`, `b` anchors `a`, `a` anchors the engine; walked c, b, a."""
    return {
        "docs/a-engine.md": document(
            "engine-notes", anchors={"path": ["src/core/**"]}, at=T1, outcome="updated"
        ),
        "docs/b-overview.md": document(
            "overview", anchors={"artefact": ["engine-notes"]}, at=T1, outcome="updated"
        ),
        "docs/c-intro.md": document(
            "intro", anchors={"artefact": ["overview"]}, at=T1, outcome="updated"
        ),
    }


def test_a_content_change_flags_its_dependants_upstream_first(repo: AdopterRepo) -> None:
    files = _chain()
    files["docs/0-first.md"] = document(
        "first", anchors={"artefact": ["intro"]}, at=T1, outcome="updated"
    )
    _start(repo, files)
    repo.commit(
        "the engine changed and its notes were updated",
        {
            "src/core/engine.py": "ENGINE = 2\n",
            "docs/a-engine.md": document(
                "engine-notes",
                anchors={"path": ["src/core/**"]},
                at=T2,
                outcome="updated",
                body="Engine 2.",
            ),
        },
    )
    assert _summary(_run(repo)) == [
        ("answered", "docs/a-engine.md", "path:src/core/**", "updated"),
        ("friction", "docs/b-overview.md", "artefact:engine-notes", None),
    ]


def test_an_unchanged_revalidation_stops_the_cascade(repo: AdopterRepo) -> None:
    _start(repo, _chain())
    repo.commit(
        "engine notes edited; the overview still holds",
        {
            "docs/a-engine.md": document(
                "engine-notes", anchors={"path": ["src/core/**"]}, at=T1, body="Reworded."
            ),
            "docs/b-overview.md": document(
                "overview",
                anchors={"artefact": ["engine-notes"]},
                at=T2,
                outcome="unchanged",
                because="the notes were reworded, not changed",
            ),
        },
    )
    assert _summary(_run(repo)) == [
        ("answered", "docs/b-overview.md", "artefact:engine-notes", "unchanged"),
    ]


def test_an_updated_revalidation_continues_the_cascade(repo: AdopterRepo) -> None:
    _start(repo, _chain())
    repo.commit(
        "engine notes edited; the overview updated with them",
        {
            "docs/a-engine.md": document(
                "engine-notes", anchors={"path": ["src/core/**"]}, at=T1, body="Reworked."
            ),
            "docs/b-overview.md": document(
                "overview",
                anchors={"artefact": ["engine-notes"]},
                at=T2,
                outcome="updated",
                body="Overview, reworked.",
            ),
        },
    )
    assert _summary(_run(repo)) == [
        ("answered", "docs/b-overview.md", "artefact:engine-notes", "updated"),
        ("friction", "docs/c-intro.md", "artefact:overview", None),
    ]


def test_the_container_is_not_content(repo: AdopterRepo) -> None:
    _start(repo, _chain())
    # Only the target's own block changes (a deferral): its dependants see nothing.
    repo.commit(
        "defer on the engine notes",
        {
            "docs/a-engine.md": document(
                "engine-notes",
                anchors={"path": ["src/core/**"]},
                at=T1,
                outcome="updated",
                deferred=[("path", "src/core/**", "later")],
            )
        },
    )
    assert _summary(_run(repo)) == []


def _crlf(text: str) -> str:
    return text.replace("\n", "\r\n")


def test_a_change_of_line_endings_alone_is_no_change_of_content(repo: AdopterRepo) -> None:
    """The target's text as it was, only its line endings changed: no dependant is asked,
    and an `updated` revalidation has no content change behind it (COR-050 point 5)."""
    _start(repo, _chain())
    notes = _chain()["docs/a-engine.md"]
    repo.commit("the engine notes, with CRLF", {"docs/a-engine.md": _crlf(notes)})
    assert _summary(_run(repo)) == []

    updated = document("engine-notes", anchors={"path": ["src/core/**"]}, at=T2, outcome="updated")
    repo.commit("and revalidated as updated", {"docs/a-engine.md": _crlf(updated)})
    result = _run(repo)
    assert _summary(result) == [("bump", "docs/a-engine.md", None, None)]
    assert "`outcome: updated`, but the content did not change" in result.findings[0].message


def test_a_working_tree_checked_out_with_crlf_is_read_as_git_s_objects_are(
    repo: AdopterRepo,
) -> None:
    """`core.autocrlf=true`: the working tree holds `\\r\\n` and the base `\\n`, and the
    head's answers read as they would with `\\n` — here, `unchanged` with its reason."""
    _start(repo, {"docs/guide.md": guide()})
    repo.git("config", "core.autocrlf", "true")
    repo.commit("change the CLI", {"src/cli/main.py": "print('cli v2')\n"})
    because = "a refactor: nothing the guide says moved"
    repo.write({"docs/guide.md": _crlf(guide(at=T2, because=because))})
    (finding,) = _run(repo).findings
    assert (finding.kind, finding.location, finding.answer) == (
        fc.FindingKind.ANSWERED,
        "docs/guide.md",
        fc.Answer.UNCHANGED,
    )
    assert because in finding.message


# --- new artefacts, the anchor list, moves ------------------------------------------------


def test_an_artefact_new_in_the_diff_counts_as_revalidated(repo: AdopterRepo) -> None:
    _start(repo, {})
    repo.commit(
        "a new page next to a CLI change",
        {"src/cli/main.py": "print('new')\n", "docs/guide.md": guide()},
    )
    assert _summary(_run(repo)) == [("answered", "docs/guide.md", None, "new")]


def test_changing_the_anchor_list_needs_a_revalidation(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "anchor the guide to the engine too",
        {"docs/guide.md": guide(anchors={"path": ["src/cli/**", "src/core/**"]})},
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", None, None)]
    assert "anchor list changed" in result.findings[0].message


def test_a_revalidation_answers_an_anchor_list_change(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "anchor the guide to the engine too, and revalidate",
        {
            "docs/guide.md": guide(
                anchors={"path": ["src/cli/**", "src/core/**"]},
                at=T2,
                because="the guide already covered the engine's part",
            )
        },
    )
    assert _summary(_run(repo)) == [("answered", "docs/guide.md", None, "unchanged")]


def test_a_move_needs_a_revalidation(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.rename("docs/guide.md", "docs/cli/guide.md")
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/cli/guide.md", None, None)]
    assert "moved here from docs/guide.md" in result.findings[0].message


def test_a_move_with_a_revalidation_is_answered(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.rename("docs/guide.md", "docs/cli/guide.md")
    repo.commit("revalidate the moved guide", {"docs/cli/guide.md": guide(at=T2, because="moved")})
    assert _summary(_run(repo)) == [("answered", "docs/cli/guide.md", None, "unchanged")]


def test_an_entry_moved_between_collection_files_needs_a_revalidation(repo: AdopterRepo) -> None:
    def collection(*entries: str) -> str:
        front = {
            entry: {
                "status": "accepted",
                "pkit": {"friction": {"anchors": {"path": ["src/core/**"]}}},
            }
            for entry in entries
        }
        sections = "".join(f"## {entry} — a rule\n\nStatement.\n\n" for entry in entries)
        return f"---\n{json.dumps(front)}\n---\n\n{sections}"

    _start(repo, {"docs/rules-a.md": collection("RS-1", "RS-2"), "docs/rules-b.md": collection()})
    repo.commit(
        "move RS-2", {"docs/rules-a.md": collection("RS-1"), "docs/rules-b.md": collection("RS-2")}
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/rules-b.md#RS-2", None, None)]
    assert result.findings[0].artefact == "RS-2"


# An actor's friction block at the base: anchored to the engine, revalidated at T1.
_ACTOR_BLOCK = {
    "anchors": {"path": ["src/core/**"]},
    "revalidated": {"at": T1, "outcome": "unchanged", "unchanged-because": "the engine holds"},
}


# An actor's needs: long enough that git reads a collection of one actor, removed, and
# that actor's document, added, as a rename.
_NEEDS = "\n".join(f"- The actor needs the engine's answer number {n}." for n in range(1, 31))


def _actors(*entries: str) -> str:
    """A collection file of actors, each an entry carrying `_ACTOR_BLOCK`, with its section."""
    front = {entry: {"status": "accepted", "pkit": {"friction": _ACTOR_BLOCK}} for entry in entries}
    sections = "".join(f"## {entry} — an actor\n\n{_NEEDS}\n\n" for entry in entries)
    return f"---\n{json.dumps(front, indent=2)}\n---\n\n{sections}"


def _renamed(adopter: AdopterRepo) -> list[str]:
    """The files git reads as renamed from `main` to HEAD, `old<TAB>new`."""
    listed = adopter.git("diff", "-M", "--name-status", "main", "HEAD").stdout.splitlines()
    return [line.split("\t", 1)[1] for line in listed if line.startswith("R")]


def _actor(entry: str, **overrides: Any) -> str:
    """The actor `entry` as a document of its own: its id a field, its section its body —
    so its content differs from the entry's — and `_ACTOR_BLOCK` unless `overrides` say."""
    values: dict[str, Any] = {
        "anchors": {"path": ["src/core/**"]},
        "at": T1,
        "outcome": "unchanged",
        "because": "the engine holds",
    }
    values.update(overrides)
    body = f"# {entry} — an actor\n\n{_NEEDS}"
    return document(entry, status="accepted", body=body, **values)


def test_an_entry_that_becomes_a_document_needs_a_revalidation(repo: AdopterRepo) -> None:
    """The document is paired with the entry it was, as a move (COR-050 point 3), never
    read as new: a new artefact would count as revalidated (point 6)."""
    _start(repo, {"docs/actors.md": _actors("ACT-1", "ACT-2")})
    repo.commit(
        "ACT-2 becomes a document of its own",
        {"docs/actors.md": _actors("ACT-1"), "docs/actors/ACT-2.md": _actor("ACT-2")},
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/actors/ACT-2.md", None, None)]
    assert result.findings[0].artefact == "ACT-2"
    assert "moved here from docs/actors.md#ACT-2" in result.findings[0].message


def test_an_entry_whose_collection_git_pairs_with_its_document_needs_a_revalidation(
    repo: AdopterRepo,
) -> None:
    """The collection's one entry becomes a document and the collection goes: git reads
    the two files as a rename, and the document is still paired with the entry."""
    _start(repo, {"docs/actors.md": _actors("ACT-1")})
    repo.commit(
        "ACT-1 becomes a document of its own",
        {"docs/actors.md": None, "docs/actors/ACT-1.md": _actor("ACT-1")},
    )
    assert _renamed(repo) == ["docs/actors.md\tdocs/actors/ACT-1.md"]
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/actors/ACT-1.md", None, None)]
    assert "moved here from docs/actors.md#ACT-1" in result.findings[0].message


def test_an_entry_become_a_document_starts_its_history_at_the_move(repo: AdopterRepo) -> None:
    """The `at` the entry carried before its last revalidation is new to the document,
    whose history starts at the move, as `check --all` reads it — even where git pairs
    the document with the collection's file. So the move's revalidation stands."""
    repo.write({CONFIG: friction_config(), **SOURCE, "docs/actors.md": _actors("ACT-1")})
    repo.commit("base", files=None)
    revalidated = _actors("ACT-1").replace(T1, T2).replace("engine holds", "engine still holds")
    repo.commit("revalidate ACT-1", {"docs/actors.md": revalidated})
    repo.checkout("feature", create=True)
    repo.commit(
        "ACT-1 becomes a document, revalidated at its earlier time",
        {
            "docs/actors.md": None,
            "docs/actors/ACT-1.md": _actor("ACT-1", outcome="updated", because=None),
        },
    )
    assert _renamed(repo) == ["docs/actors.md\tdocs/actors/ACT-1.md"]
    assert _summary(_run(repo)) == [("answered", "docs/actors/ACT-1.md", None, "updated")]


def test_a_document_that_becomes_an_entry_needs_a_revalidation(repo: AdopterRepo) -> None:
    _start(repo, {"docs/actors.md": _actors("ACT-1"), "docs/actors/ACT-2.md": _actor("ACT-2")})
    repo.commit(
        "ACT-2 joins the collection",
        {"docs/actors.md": _actors("ACT-1", "ACT-2"), "docs/actors/ACT-2.md": None},
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/actors.md#ACT-2", None, None)]
    assert "moved here from docs/actors/ACT-2.md" in result.findings[0].message


def test_a_removed_entry_beside_an_unrelated_new_document_stays_a_removal_and_a_new_artefact(
    repo: AdopterRepo,
) -> None:
    """Only the same id pairs an entry with a document: ACT-2 is removed — its dependant's
    anchor turns dead — and ACT-3 is new, so it counts as revalidated."""
    dependant = document("journey", anchors={"artefact": ["ACT-2"]}, at=T1, outcome="updated")
    _start(repo, {"docs/actors.md": _actors("ACT-1", "ACT-2"), "docs/journey.md": dependant})
    repo.commit(
        "remove ACT-2; add ACT-3 as a document",
        {"docs/actors.md": _actors("ACT-1"), "docs/actors/ACT-3.md": _actor("ACT-3")},
    )
    result = _run(repo)
    assert _summary(result) == [
        ("answered", "docs/actors/ACT-3.md", None, "new"),
        ("dead-anchor", "docs/journey.md", "artefact:ACT-2", None),
    ]
    assert "the diff removed or moved its target" in result.findings[1].message


def test_an_entry_body_section_is_part_of_its_content(repo: AdopterRepo) -> None:
    front = {
        "RS-1": {"status": "accepted"},
        "RS-2": {"pkit": {"friction": {"anchors": {"artefact": ["RS-1"]}}}},
    }
    text = "---\n{front}\n---\n\n## RS-1 — Name things\n\n{statement}\n\n## RS-2 — Other\n\nTwo.\n"
    _start(repo, {"docs/rules.md": text.format(front=json.dumps(front), statement="One.")})
    repo.commit(
        "reword RS-1",
        {"docs/rules.md": text.format(front=json.dumps(front), statement="One, reworded.")},
    )
    assert _summary(_run(repo)) == [("friction", "docs/rules.md#RS-2", "artefact:RS-1", None)]


# --- dead anchors and kinds --------------------------------------------------------------------


def test_an_anchor_added_dead_is_the_pull_requests(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "anchor to a path that does not exist",
        {
            "docs/guide.md": guide(
                anchors={"path": ["src/cli/**", "src/gone/**"]}, at=T2, because="extended"
            )
        },
    )
    result = _run(repo)
    assert _summary(result) == [
        ("dead-anchor", "docs/guide.md", "path:src/gone/**", None),
        ("answered", "docs/guide.md", None, "unchanged"),
    ]
    assert result.findings[0].message == "matches no file; the anchor was added in this diff"


def test_a_pre_existing_dead_anchor_is_not_the_change_checks(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide(anchors={"path": ["src/cli/**", "src/gone/**"]})})
    repo.commit("an unrelated change", {"src/core/engine.py": "ENGINE = 3\n"})
    assert _summary(_run(repo)) == []


def test_a_target_removed_by_the_diff_turns_the_anchor_dead(repo: AdopterRepo) -> None:
    _start(
        repo,
        {
            "docs/guide.md": guide(anchors={"path": ["src/core/engine.py"]}),
            "docs/other.md": document(
                "other", anchors={"artefact": ["guide"]}, at=T1, outcome="updated"
            ),
        },
    )
    repo.commit(
        "remove the engine and the guide", {"src/core/engine.py": None, "docs/guide.md": None}
    )
    result = _run(repo)
    assert _summary(result) == [("dead-anchor", "docs/other.md", "artefact:guide", None)]
    assert "the diff removed or moved its target" in result.findings[0].message


def test_an_unresolved_kind_is_reported_apart_from_a_dead_anchor(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "a kind nothing resolves",
        {
            "docs/guide.md": guide(
                anchors={"path": ["src/cli/**"], "use-case": ["UC-1"]}, at=T2, because="x"
            )
        },
    )
    result = _run(repo)
    assert _summary(result)[0] == ("unresolved-kind", "docs/guide.md", "use-case:UC-1", None)
    assert "no installed component registers a resolver" in result.findings[0].message
    assert result.failing


def test_a_registered_resolver_without_the_query_contract_is_refused(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "anchor a registered kind",
        {"docs/guide.md": guide(anchors={"use-case": ["UC-1"]}, at=T2, because="x")},
    )
    script = repo.root / ".pkit/capabilities/software-analysis/scripts/resolve-use-case.py"
    undeclared = fc.ResolverCommand(
        "use-case", "software-analysis", "resolve-use-case", script=script
    )
    result = _run(repo, registry={"use-case": undeclared})
    assert "does not declare the query contract" in result.findings[0].message
    # Naming no command of its capability: refused as the kind is, and said before the
    # declaration is looked for (`test_friction_anchor_kinds` runs real resolvers).
    nameless = fc.ResolverCommand(
        "use-case", "software-analysis", "resolve-use-case", query_contract=True
    )
    result = _run(repo, registry={"use-case": nameless})
    assert result.findings[0].kind is fc.FindingKind.UNRESOLVED_KIND
    assert result.findings[0].message.startswith("nothing installed resolves this kind: ")
    assert "is not declared in the `commands:` of software-analysis" in result.findings[0].message


@pytest.mark.parametrize(
    ("query_contract", "refused"),
    [
        (False, "does not declare the query contract"),
        (True, None),
    ],
)
def test_refuse_resolver_without_query_contract(query_contract: bool, refused: str | None) -> None:
    resolver = fc.ResolverCommand(
        "use-case", "software-analysis", "resolve-use-case", query_contract=query_contract
    )
    reason = fc.refuse_resolver_without_query_contract(resolver)
    if refused is None:
        assert reason is None
    else:
        assert reason is not None and refused in reason


def test_a_project_with_no_capability_installed_registers_no_kind(repo: AdopterRepo) -> None:
    """The registry reads installed capabilities alone: the backbone and the adapter
    register nothing, whichever shipped capabilities would."""
    assert fc.registered_anchor_kinds(repo.root) == {}


def test_a_record_anchor_changes_with_its_decision_file(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide(anchors={"record": ["COR-050"]})})
    record = ".pkit/decisions/core/COR-050-anchors-and-friction.md"
    text = (repo.root / record).read_text(encoding="utf-8")
    repo.commit("amend the record", {record: text + "\nAmended.\n"})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "record:COR-050", None)]


def test_a_record_anchor_naming_no_record_is_dead(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "anchor a record that does not exist",
        {"docs/guide.md": guide(anchors={"record": ["COR-999"]}, at=T2, because="x")},
    )
    result = _run(repo)
    assert _summary(result)[0] == ("dead-anchor", "docs/guide.md", "record:COR-999", None)
    assert "names no record" in result.findings[0].message


def test_a_capability_decision_resolves_as_a_record(make_adopter_repo: MakeAdopterRepo) -> None:
    adopter = make_adopter_repo(capabilities=("evidence",), prepare=commit_install)
    decisions = sorted((adopter.pkit / "capabilities" / "evidence" / "decisions").glob("DEC-*.md"))
    stem = decisions[0].stem
    number = "-".join(stem.split("-")[:2])
    _start(adopter, {"docs/guide.md": guide(anchors={"record": [f"evidence:{number}"]})})
    rel = decisions[0].relative_to(adopter.root).as_posix()
    adopter.commit("amend it", {rel: decisions[0].read_text(encoding="utf-8") + "\nMore.\n"})
    assert _summary(_run(adopter)) == [
        ("friction", "docs/guide.md", f"record:evidence:{number}", None)
    ]


# --- a whole record anchor stands on the record's content (#1647, COR-050 point 5) -----------

ON_ADR = guide(anchors={"record": ["ADR-007"]})
ON_PRJ = guide(anchors={"record": ["PRJ-900"]})
REVALIDATED = adr(at=T2, outcome="unchanged", because="the engine is still one module")

#: `PRJ-900`, a record no place holds, whose front matter no longer parses.
UNPARSABLE = pointed_record().replace('"status": "accepted"', '"status": @accepted')


def _with_container(record: str) -> str:
    """The record with a methodology container in its front matter."""
    author = '"author": "A. Author <a@example.com>"'
    block = '"pkit": {"friction": {"unanchored-because": "a record received as written"}}'
    return record.replace(author, f"{author},\n  {block}")


def test_a_record_s_content_is_read_as_its_artefact_s_is(repo: AdopterRepo) -> None:
    """One reading gives an artefact's content and a record's (ADR-057 point 2), line
    endings read universally; a record whose front matter does not parse is its whole
    file."""
    repo.write({CONFIG: friction_config(), **ADR_OVERLAY, ADR: adr()})
    found = fd.discover_artefacts(repo.root).find("ADR-007")
    assert found is not None
    assert fd.record_content(adr().encode()) == fd.content(found)
    assert fd.record_content(adr().replace("\n", "\r\n").encode()) == fd.content(found)
    assert fd.record_content(UNPARSABLE.replace("\n", "\r\n").encode()) == (UNPARSABLE, None)


def test_a_record_s_revalidation_alone_flags_no_whole_record_anchor(repo: AdopterRepo) -> None:
    """The record is an artefact a place holds: revalidating it writes only its container,
    which is no part of what a whole record anchor stands on."""
    _start(repo, {**ADR_OVERLAY, ADR: adr(), "docs/guide.md": ON_ADR})
    repo.commit(
        "the engine changed; the record still holds",
        {"src/core/engine.py": "ENGINE = 2\n", ADR: REVALIDATED},
    )
    assert _summary(_run(repo)) == [("answered", ADR, "path:src/core/**", "unchanged")]


@pytest.mark.parametrize(
    "edit",
    [
        pytest.param({"body": "## Decision\n\nThe engine splits in two.\n"}, id="body"),
        pytest.param({"status": "superseded"}, id="status"),
    ],
)
def test_an_edit_to_a_record_s_content_flags_a_whole_record_anchor(
    repo: AdopterRepo, edit: dict[str, Any]
) -> None:
    _start(repo, {**ADR_OVERLAY, ADR: adr(), "docs/guide.md": ON_ADR})
    repo.commit("edit the record", {ADR: adr(**edit)})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "record:ADR-007", None)]


def test_front_matter_that_stops_parsing_flags_a_whole_record_anchor(repo: AdopterRepo) -> None:
    _start(repo, {POINTED: pointed_record(), "docs/guide.md": ON_PRJ})
    repo.commit("break the record's front matter", {POINTED: UNPARSABLE})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "record:PRJ-900", None)]


def test_a_record_whose_front_matter_does_not_parse_is_compared_as_its_whole_file(
    repo: AdopterRepo,
) -> None:
    """Its whole file, line endings read universally: a change of line endings alone is
    none, and any other edit is one."""
    _start(repo, {POINTED: UNPARSABLE, "docs/guide.md": ON_PRJ})
    repo.commit("the record, with CRLF", {POINTED: UNPARSABLE.replace("\n", "\r\n")})
    assert _summary(_run(repo)) == []

    repo.commit("edit the record", {POINTED: UNPARSABLE.replace("Why this way.", "Another way.")})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "record:PRJ-900", None)]


def test_a_container_edit_on_a_record_outside_every_place_flags_nothing(repo: AdopterRepo) -> None:
    """A record no place holds is read as one a place holds: its container is no part of
    its content, so a record received by sync with its source's block flags nothing."""
    _start(repo, {POINTED: pointed_record(), "docs/guide.md": ON_PRJ})
    repo.commit("the record gains a container", {POINTED: _with_container(pointed_record())})
    assert _summary(_run(repo)) == []

    redated = _with_container(pointed_record()).replace("2026-10-13", "2026-10-14")
    repo.commit("and a field of its own changes", {POINTED: redated})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "record:PRJ-900", None)]


def test_a_record_reports_before_its_record_anchored_dependants_and_a_path_orders_nothing(
    repo: AdopterRepo,
) -> None:
    """Truth-chain order follows a record anchor to a record that is an artefact (COR-050
    point 11). A path anchor on the record's file names a file, so it orders nothing: its
    artefact keeps its place in the walk, ahead of the record."""
    by_path = document("by-path", anchors={"path": [ADR]}, at=T1, outcome="updated")
    by_record = document("by-record", anchors={"record": ["ADR-007"]}, at=T1, outcome="updated")
    _start(
        repo,
        {**ADR_OVERLAY, ADR: adr(), "docs/a-by-path.md": by_path, "docs/a-by-record.md": by_record},
    )
    repo.commit(
        "the engine changed and the record was updated",
        {
            "src/core/engine.py": "ENGINE = 2\n",
            ADR: adr(at=T2, body="## Decision\n\nThe engine splits in two.\n"),
        },
    )
    assert _summary(_run(repo)) == [
        ("friction", "docs/a-by-path.md", f"path:{ADR}", None),
        ("answered", ADR, "path:src/core/**", "updated"),
        ("friction", "docs/a-by-record.md", "record:ADR-007", None),
    ]


# --- paths ------------------------------------------------------------------------------------


def test_excluded_paths_do_not_change_an_anchor(repo: AdopterRepo) -> None:
    _start(
        repo,
        {"docs/guide.md": guide(), "src/cli/generated/table.py": "T = 1\n"},
        config=friction_config(exclude=["src/cli/generated"]),
    )
    repo.commit("regenerate", {"src/cli/generated/table.py": "T = 2\n"})
    assert _summary(_run(repo)) == []


# --- a path anchor stands on the content of a file a place holds (#1661, COR-050 point 5) ----

ON_NOTES = guide(anchors={"path": [NOTES]})


def test_a_revalidation_alone_flags_no_path_anchor_on_its_file(repo: AdopterRepo) -> None:
    """The cascade stops at an `unchanged` revalidation through a path anchor too: the
    revalidation writes only the container, which no anchor stands on."""
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    repo.commit(
        "the engine changed; the notes still hold",
        {"src/core/engine.py": "ENGINE = 2\n", NOTES: NOTES_HOLD},
    )
    assert _summary(_run(repo)) == [("answered", NOTES, "path:src/core/**", "unchanged")]


def test_a_deferral_alone_flags_no_path_anchor_on_its_file(repo: AdopterRepo) -> None:
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    deferring = notes(deferred=[("path", "src/core/**", "rewrite after #1")])
    repo.commit(
        "the engine changed; defer", {"src/core/engine.py": "ENGINE = 2\n", NOTES: deferring}
    )
    assert _summary(_run(repo)) == [("answered", NOTES, "path:src/core/**", "deferred")]


@pytest.mark.parametrize(
    "edit",
    [
        pytest.param({"body": "The engine splits in two."}, id="body"),
        pytest.param({"status": "withdrawn"}, id="own-field"),
    ],
)
def test_an_edit_to_the_content_of_a_placed_file_flags_a_path_anchor_on_it(
    repo: AdopterRepo, edit: dict[str, Any]
) -> None:
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    repo.commit("edit the notes", {NOTES: notes(at=T2, **edit)})
    assert _summary(_run(repo)) == [
        ("friction", "docs/guide.md", f"path:{NOTES}", None),
        ("revalidated", NOTES, None, "updated"),
    ]


def test_a_reformatted_front_matter_flags_no_path_anchor_on_a_placed_file(
    repo: AdopterRepo,
) -> None:
    """Its fields are compared parsed, as an artefact's are."""
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    front, body = notes().removeprefix("---\n").split("\n---\n", 1)
    flow = json.dumps(json.loads(front))
    repo.commit("the front matter on one line", {NOTES: f"---\n{flow}\n---\n{body}"})
    assert _summary(_run(repo)) == []


def test_a_mode_change_flags_a_path_anchor_on_a_placed_file(repo: AdopterRepo) -> None:
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    repo.git("update-index", "--chmod=+x", NOTES)
    repo.git("commit", "-q", "-m", "make the notes executable")
    (repo.root / NOTES).chmod(0o755)
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", f"path:{NOTES}", None)]


def test_a_collection_entry_s_revalidation_alone_flags_no_path_anchor_on_its_file(
    repo: AdopterRepo,
) -> None:
    def collection(at: str, outcome: str, because: str | None = None) -> str:
        revalidated = {"at": at, "outcome": outcome}
        if because is not None:
            revalidated["unchanged-because"] = because
        entry = {
            "pkit": {"friction": {"anchors": {"path": ["src/core/**"]}, "revalidated": revalidated}}
        }
        front = {"TERM-a": {"name": "a", **entry}, "TERM-b": {"name": "b"}}
        return f"---\n{json.dumps(front, indent=2)}\n---\n\n## TERM-a\n\nA.\n"

    on_terms = guide(anchors={"path": ["docs/terms.md"]})
    _start(repo, {"docs/terms.md": collection(T1, "updated"), "docs/guide.md": on_terms})
    repo.commit(
        "the engine changed; the term holds",
        {
            "src/core/engine.py": "ENGINE = 2\n",
            "docs/terms.md": collection(T2, "unchanged", "the engine is still one module"),
        },
    )
    assert _summary(_run(repo)) == [
        ("answered", "docs/terms.md#TERM-a", "path:src/core/**", "unchanged")
    ]


def test_a_rule_s_revalidation_alone_flags_no_path_anchor_on_its_rule_set(
    repo: AdopterRepo,
) -> None:
    """A rule keeps its container a level down, under the set's `rules`: it is left out
    wherever it sits."""
    rules = ".pkit/rule-sets/xs.md"
    on_rules = guide(anchors={"path": [rules]})
    _start(repo, {rules: BACKBONE_RULES, "docs/guide.md": on_rules})
    reworded = BACKBONE_RULES.replace("anchored to nothing", "anchored to nothing at all")
    repo.commit("reword the rule's reason for having no anchors", {rules: reworded})
    assert _summary(_run(repo)) == []

    repo.commit("and its statement", {rules: reworded.replace("The statement", "A statement")})
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", f"path:{rules}", None)]


def test_a_container_edit_on_a_file_no_place_holds_flags_a_path_anchor(repo: AdopterRepo) -> None:
    """A file no place holds is compared as stored: a template's block is what it gives each
    artefact made from it."""
    template = "templates/page.md"
    on_template = guide(anchors={"path": ["templates/**"]})
    _start(
        repo, {template: document(None, anchors={"path": ["src/**"]}), "docs/guide.md": on_template}
    )
    repo.commit(
        "the template's default anchor", {template: document(None, anchors={"path": ["lib/**"]})}
    )
    assert _summary(_run(repo)) == [("friction", "docs/guide.md", "path:templates/**", None)]


def test_a_file_a_place_holds_at_either_state_is_read_by_its_content(repo: AdopterRepo) -> None:
    """A file a change brings into a place, writing only its container, flags nothing."""
    page = "notes/page.md"
    on_page = guide(anchors={"path": [page]})
    _start(repo, {page: notes(), "docs/guide.md": on_page})
    repo.commit(
        "bring the notes into a place and revalidate them",
        {CONFIG: friction_config(places=("docs", "notes")), page: NOTES_HOLD},
    )
    assert _summary(_run(repo)) == [("answered", page, None, "new")]


def test_a_named_head_reads_a_placed_file_by_its_content_and_mode(repo: AdopterRepo) -> None:
    """`--head <rev>`: both states are commits, the modes read from their trees."""
    _start(repo, {NOTES: notes(), "docs/guide.md": ON_NOTES})
    held = repo.commit("the notes revalidated, their content as it was", {NOTES: NOTES_HOLD})
    revalidated = ("revalidated", NOTES, None, "unchanged")
    assert _summary(_run(repo, named=fc.named_head(repo.root, held))) == [revalidated]

    repo.git("update-index", "--chmod=+x", NOTES)
    repo.git("commit", "-q", "-m", "make the notes executable")
    named = fc.named_head(repo.root, repo.head())
    assert _summary(_run(repo, named=named)) == [
        ("friction", "docs/guide.md", f"path:{NOTES}", None),
        revalidated,
    ]


def test_a_front_matter_holding_only_a_container_flags_no_path_anchor(repo: AdopterRepo) -> None:
    """A placed file with no front matter has its body and no fields: anchoring it changes
    nothing a path anchor on it stands on."""
    plain = "docs/plain.md"
    _start(repo, {plain: "# Plain\n\nText.\n", "docs/guide.md": guide(anchors={"path": [plain]})})
    anchored = document(None, anchors={"path": ["src/core/**"]}, body="# Plain\n\nText.")
    repo.commit("anchor the plain page", {plain: anchored.replace("\n\n# Plain", "\n# Plain")})
    assert _summary(_run(repo)) == [("answered", plain, None, "new")]


def test_the_files_a_place_holds_are_the_walk_s_at_any_state(repo: AdopterRepo) -> None:
    """One matching of the places: `placed_files` names, for the working tree and for a
    commit, the files the walk reads there — a rule set's among them, a link never."""
    rules = ".pkit/rule-sets/xs.md"
    _start(repo, {NOTES: notes(), rules: BACKBONE_RULES, "docs/plain.md": "Plain.\n"})
    (repo.root / "docs" / "linked.md").symlink_to("plain.md")
    repo.commit("a link in the place", files=None)
    walked = fd.discover_artefacts(repo.root).placed
    assert {NOTES, rules, "docs/plain.md"} <= walked
    assert "docs/linked.md" not in walked
    assert fd.placed_files(repo.root) == walked
    head = fc.CommitTree(repo.root, repo.head())
    assert fd.placed_files(repo.root, head) == fd.discover_artefacts(repo.root, tree=head).placed
    assert fd.placed_files(repo.root, head) == walked


def test_placed_content_leaves_out_every_container_where_the_records_let_one_sit(
    repo: AdopterRepo,
) -> None:
    """One reading of a placed file's content: a document's is its artefact's; the front
    matter's own container, each entry's and each rule's are left out, whatever artefacts
    the file holds, and a key of that name deeper is the artefact's own data."""
    repo.write({CONFIG: friction_config(), NOTES: notes()})
    found = fd.discover_artefacts(repo.root).find("notes")
    assert found is not None
    assert fd.placed_content(notes().encode()) == fd.content(found)
    shapes = "---\npkit: 0\na: {pkit: 1, b: [{pkit: 2}]}\nrules: {R: {pkit: 3, s: 4}}\n---\nBody.\n"
    assert fd.placed_content(shapes.encode()) == (
        "Body.\n",
        {"a": {"b": [{"pkit": 2}]}, "rules": {"R": {"s": 4}}},
    )
    assert fd.placed_content(b"Body.\r\n") == ("Body.\n", {})
    assert fd.placed_content(b"---\n- a list\n---\nBody.\n") == (
        "---\n- a list\n---\nBody.\n",
        None,
    )


# --- a change to `friction.exclude` (COR-050 point 7) ---------------------------------------

_GENERATED = {"src/cli/generated/table.py": "T = 1\n"}


def _guide_and_notes() -> dict[str, str]:
    """`guide` covers the generated code through `src/cli/**`; `notes`, on the engine, does not."""
    notes = document("notes", anchors={"path": ["src/core/**"]}, at=T1, outcome="updated")
    return {"docs/guide.md": guide(), "docs/notes.md": notes, **_GENERATED}


def test_a_widening_over_files_the_diff_leaves_alone_is_reported_not_owed(
    repo: AdopterRepo,
) -> None:
    """The anchor loses a file it stood on that nothing in the diff changes: reported, never
    failed — and an artefact whose anchors it does not cover hears nothing of it."""
    _start(repo, _guide_and_notes())
    widened = {CONFIG: friction_config(exclude=["src/cli/generated"])}
    repo.commit("exclude the generated code", widened)
    result = _run(repo)
    assert _summary(result) == [("left-out", "docs/guide.md", "path:src/cli/**", None)]
    assert result.findings[0].message == (
        "`friction.exclude` now leaves out 1 file this anchor stood on at the base "
        "(src/cli/generated/table.py); no change to it in this diff"
    )
    assert not result.failing


def test_a_widening_over_a_file_the_diff_changes_is_a_question(repo: AdopterRepo) -> None:
    """A widening never hides a change: a file it leaves out that the diff changes too is
    the anchor's question, answered like any other."""
    _start(repo, _guide_and_notes())
    repo.commit(
        "regenerate the table, and exclude it",
        {
            "src/cli/generated/table.py": "T = 2\n",
            CONFIG: friction_config(exclude=["src/cli/generated"]),
        },
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert result.findings[0].message == (
        "`friction.exclude` changed over it in this diff (now leaves out "
        "src/cli/generated/table.py, which this diff also changes) and carries no answer: "
        "revalidate the artefact, or defer the anchor"
    )
    assert result.failing

    repo.commit(
        "the guide holds without the generated code",
        {"docs/guide.md": guide(at=T2, because="the generated table was never described")},
    )
    assert _summary(_run(repo)) == [("answered", "docs/guide.md", "path:src/cli/**", "unchanged")]


def test_a_widening_and_a_change_to_the_same_anchor_are_both_named(repo: AdopterRepo) -> None:
    """COR-050 point 7: the exclusion question and the content change are one question, and
    its message names both; a widening that asks nothing leaves the change's question alone
    and is reported beside it."""
    _start(repo, _guide_and_notes())
    repo.commit(
        "change the CLI, regenerate the table and exclude it",
        {
            "src/cli/main.py": "print('cli v2')\n",
            "src/cli/generated/table.py": "T = 2\n",
            CONFIG: friction_config(exclude=["src/cli/generated"]),
        },
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert result.findings[0].message.startswith(
        "changed in this diff (src/cli/main.py), and `friction.exclude` changed over it (now "
        "leaves out src/cli/generated/table.py, which this diff also changes) and carries no "
        "answer"
    )

    repo.checkout("main")
    repo.checkout("second", create=True)
    repo.commit(
        "change the CLI and exclude the table, left alone",
        {
            "src/cli/main.py": "print('cli v3')\n",
            CONFIG: friction_config(exclude=["src/cli/generated"]),
        },
    )
    result = _run(repo)
    assert _summary(result) == [
        ("friction", "docs/guide.md", "path:src/cli/**", None),
        ("left-out", "docs/guide.md", "path:src/cli/**", None),
    ]
    assert result.findings[0].message.startswith("changed in this diff and carries no answer")


def test_a_file_removed_under_a_new_exclusion_is_a_change_never_left_out(
    repo: AdopterRepo,
) -> None:
    """A file that is gone is not left out: its removal is the anchor's change, whatever the
    diff's `friction.exclude` now says of its path."""
    _start(repo, _guide_and_notes())
    repo.commit(
        "drop the table, and exclude where it was",
        {
            "src/cli/generated/table.py": None,
            CONFIG: friction_config(exclude=["src/cli/generated"]),
        },
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert result.findings[0].message.startswith("changed in this diff and carries no answer")


def test_a_narrowed_exclusion_is_always_a_question(repo: AdopterRepo) -> None:
    """The anchor gains a file it was never checked against: the narrowing is the change,
    and a file the diff changes too is named as such."""
    _start(repo, _guide_and_notes(), config=friction_config(exclude=["src/cli/generated"]))
    repo.commit("stop excluding the generated code", {CONFIG: friction_config()})
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert result.findings[0].message.startswith(
        "`friction.exclude` changed over it in this diff (now lets in "
        "src/cli/generated/table.py) and carries no answer"
    )
    assert result.failing

    repo.commit("regenerate, now let in", {"src/cli/generated/table.py": "T = 2\n"})
    (finding,) = _run(repo).findings
    assert "(now lets in src/cli/generated/table.py, which this diff also changes)" in (
        finding.message
    )


def test_a_file_added_and_excluded_in_the_same_diff_is_no_change(repo: AdopterRepo) -> None:
    """The anchor never stood on it: nothing was taken away, and nothing it stands on changed."""
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "generate a table, and exclude it",
        {**_GENERATED, CONFIG: friction_config(exclude=["src/cli/generated"])},
    )
    assert _summary(_run(repo)) == []


def test_an_exclusion_that_kills_an_anchor_is_named_as_why(repo: AdopterRepo) -> None:
    anchors = {"path": ["src/cli/**", "src/cli/generated/**"]}
    _start(repo, {"docs/guide.md": guide(anchors=anchors), **_GENERATED})
    repo.commit(
        "exclude the generated code", {CONFIG: friction_config(exclude=["src/cli/generated"])}
    )
    result = _run(repo)
    assert _summary(result) == [
        ("dead-anchor", "docs/guide.md", "path:src/cli/generated/**", None),
        ("left-out", "docs/guide.md", "path:src/cli/**", None),
    ]
    assert result.findings[0].message == "matches only excluded files (1), excluded since this diff"


def test_record_and_artefact_anchors_are_untouched_by_an_exclusion(repo: AdopterRepo) -> None:
    """Excluded paths cover paths (COR-050 point 7): excluding the file a record or an
    artefact anchor names asks nothing of it, and a change to the record still does."""
    record = ".pkit/decisions/core/COR-050-anchors-and-friction.md"
    target = document("target", anchors={"path": ["src/core/**"]}, at=T1, outcome="updated")
    anchored = guide(anchors={"record": ["COR-050"], "artefact": ["target"]})
    _start(repo, {"docs/guide.md": anchored, "docs/target.md": target})
    repo.commit(
        "exclude the record and the target",
        {CONFIG: friction_config(exclude=[".pkit/decisions", "docs/target.md"])},
    )
    assert _summary(_run(repo)) == []

    text = (repo.root / record).read_text(encoding="utf-8")
    repo.commit(
        "amend the record, and the target's body",
        {
            record: text + "\nAmended.\n",
            "docs/target.md": document(
                "target", anchors={"path": ["src/core/**"]}, at=T1, outcome="updated", body="v2"
            ),
        },
    )
    assert _summary(_run(repo)) == [
        ("friction", "docs/guide.md", "record:COR-050", None),
        ("friction", "docs/guide.md", "artefact:target", None),
    ]


def test_an_artefact_under_an_excluded_path_owes_no_answer(repo: AdopterRepo) -> None:
    """COR-050 point 7, as the whole-repository check reads it (#1152): an anchor of an
    excluded artefact changing asks it nothing — while what it declares is still checked."""
    generated = guide(anchors={"path": ["src/cli/**"]})
    _start(
        repo,
        {"docs/guide.md": guide(), "docs/generated/cli.md": generated},
        config=friction_config(exclude=["docs/generated"]),
    )
    repo.commit(
        "change the CLI; the generated page gains an anchor that resolves to nothing",
        {
            "src/cli/main.py": "print('cli v2')\n",
            "docs/generated/cli.md": guide(anchors={"path": ["src/cli/**", "src/gone/**"]}),
        },
    )
    assert _summary(_run(repo)) == [
        ("dead-anchor", "docs/generated/cli.md", "path:src/gone/**", None),
        ("friction", "docs/guide.md", "path:src/cli/**", None),
    ]


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        pytest.param(guide(at=T2), ("bump", None), id="blind-stamp"),
        pytest.param(
            guide(at=T2, because="regenerated from the same CLI"),
            ("revalidated", "unchanged"),
            id="justified",
        ),
    ],
)
def test_the_bump_of_an_excluded_artefact_is_judged(
    repo: AdopterRepo, head: str, expected: tuple[str, str | None]
) -> None:
    """It owes no answer, but a new `at` is judged like any other: a stamp made while
    excluded is the blind bump COR-050 point 3 guards against."""
    _start(
        repo, {"docs/generated/cli.md": guide()}, config=friction_config(exclude=["docs/generated"])
    )
    repo.commit("restamp the generated page", {"docs/generated/cli.md": head})
    kind, answer = expected
    assert _summary(_run(repo)) == [(kind, "docs/generated/cli.md", None, answer)]


def test_an_artefact_excluded_in_the_diff_owes_no_answer_and_one_let_in_revalidates(
    repo: AdopterRepo,
) -> None:
    """Exclusion is read at head: the artefact a widening covers owes nothing from then on,
    and one a narrowing lets back in must revalidate in the same change, as a moved one
    must — the base never asked it anything (COR-050 point 7)."""
    files = {"docs/guide.md": guide(), "docs/generated/cli.md": guide()}
    _start(repo, files, config=friction_config(exclude=["docs/generated"]))
    repo.commit(
        "change the CLI, and exclude the guide instead",
        {
            "src/cli/main.py": "print('cli v2')\n",
            CONFIG: friction_config(exclude=["docs/guide.md"]),
        },
    )
    result = _run(repo)
    assert _summary(result) == [
        ("friction", "docs/generated/cli.md", "path:src/cli/**", None),
        ("friction", "docs/generated/cli.md", None, None),
    ]
    assert result.findings[1].message == (
        "this diff's `friction.exclude` lets it back in, which needs a revalidation (a new `at`) "
        "in the same change"
    )

    repo.commit(
        "revalidate the page let back in",
        {"docs/generated/cli.md": guide(at=T2, because="the page still describes the CLI")},
    )
    assert [kind for kind, *_ in _summary(_run(repo))] == ["answered", "answered"]


def test_a_base_whose_exclusions_do_not_read_is_read_as_head(repo: AdopterRepo) -> None:
    """A `friction.exclude` the base cannot read is not a base that leaves nothing out: it
    is reported, and read as head's, so no widening is made up from it."""
    _start(repo, _guide_and_notes(), config=friction_config(exclude=5))
    repo.commit(
        "write the exclusions as a list", {CONFIG: friction_config(exclude=["src/cli/generated"])}
    )
    result = _run(repo)
    assert _summary(result) == [("unreadable", CONFIG, None, None)]
    assert "`friction.exclude` does not read at the base (`friction.exclude` is int (5)" in (
        result.findings[0].message
    )
    assert not result.failing


def test_an_artefact_is_not_anchored_to_its_own_file(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide(anchors={"path": ["docs/**"]})})
    repo.commit(
        "edit the guide's body only",
        {"docs/guide.md": guide(anchors={"path": ["docs/**"]}, body="New.")},
    )
    assert _summary(_run(repo)) == []


def test_uncommitted_work_is_part_of_the_diff(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.write({"src/cli/main.py": "print('uncommitted')\n", "src/cli/new.py": "NEW = 1\n"})
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", "path:src/cli/**", None)]
    assert result.head is not None and result.head.uncommitted == 2
    assert "+ working tree, 2 uncommitted paths" in fc.render_human(result)


def test_places_are_read_from_each_side(repo: AdopterRepo) -> None:
    _start(repo, {"notes/guide.md": guide()})
    # Declaring the place makes the guide new at head, not stale. Its answers, which its
    # block held while no place took it, move into an answer file with it (COR-062 point 1).
    repo.commit(
        "declare notes as a place",
        {
            CONFIG: friction_config(places=("docs", "notes")),
            "notes/guide.md": guide(),
            "src/cli/main.py": "print('x')\n",
        },
    )
    assert _summary(_run(repo)) == [("answered", "notes/guide.md", None, "new")]


def test_a_capability_place_in_the_package_schema_shape_is_checked(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """The place is read from each side's package metadata as
    `{path, location?, type?, revisits?, derived-links?, description?}`."""
    repo = make_adopter_repo(capabilities=("evidence",), prepare=commit_install)
    package = repo.root / ".pkit/capabilities/evidence/package.yaml"
    package.write_text(
        package.read_text(encoding="utf-8")
        + "docs:\n  locations:\n    runs: {path: evidence}\n"
        + "friction:\n  places:\n    - {location: runs, path: '**/*.md'}\n",
        encoding="utf-8",
    )
    _start(repo, {"docs/evidence/guide.md": guide()}, config=friction_config(places=()))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('cli v6')\n"})
    assert _summary(_run(repo)) == [("friction", "docs/evidence/guide.md", "path:src/cli/**", None)]


# --- the base -----------------------------------------------------------------------------------


def test_an_outdated_base_is_reported_and_never_fails(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="enforcing"))
    repo.commit("feature work", {"src/core/engine.py": "ENGINE = 4\n"})
    repo.checkout("main")
    repo.commit("main moves on", {"README.md": "main moved\n"})
    repo.checkout("feature")
    result = _run(repo)
    assert _summary(result) == [("outdated-base", None, None, None)]
    assert result.base is not None and result.base.outdated
    assert result.base.tip != result.base.commit
    assert result.exit_code == 0


def test_the_outdated_base_report_states_the_fact_and_names_no_remedy(
    repo: AdopterRepo,
) -> None:
    """Whether and how a branch takes in its base is the project's workflow to decide,
    so the report says where the base is and where the branch left it, and advises
    neither a merge nor a rebase (COR-050 point 12)."""
    _start(repo, {"docs/guide.md": guide()})
    left = repo.head()
    repo.commit("feature work", {"src/core/engine.py": "ENGINE = 4\n"})
    repo.checkout("main")
    tip = repo.commit("main moves on", {"README.md": "main moved\n"})
    repo.checkout("feature")
    (finding,) = _run(repo).findings
    assert finding.message == (
        f"the base main is at {tip[:12]}, which is not an ancestor of HEAD: it moved on "
        f"after this branch left it at {left[:12]}; results hold only against an "
        "up-to-date base"
    )


def test_every_run_names_the_base_commit_it_compared_against(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    base = repo.head()
    result = _run(repo)
    assert result.base is not None
    assert (result.base.commit, result.base.outdated) == (base, False)
    assert f"Base: main at {base[:12]}" in fc.render_human(result)


def test_a_base_that_does_not_resolve_is_an_error(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    with pytest.raises(fc.FrictionCheckError, match="does not resolve"):
        fc.run_change_check(repo.root, "no-such-branch")
    result = _cli("--base", "no-such-branch")
    assert result.exit_code == 1 and "does not resolve" in result.output


def test_a_base_sharing_no_history_is_an_error(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.git("checkout", "-q", "--orphan", "unrelated")
    repo.commit("an unrelated root", files=None)
    with pytest.raises(fc.FrictionCheckError, match="share no history"):
        fc.run_change_check(repo.root, "main")


# --- modes, dormancy, output ---------------------------------------------------------------------


def _cli(*args: str, env: dict[str, str] | None = None) -> Any:
    return CliRunner().invoke(main, ["friction", "check", *args], env=env)


def test_warning_mode_reports_and_passes(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="warning"))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('w')\n"})
    result = _cli("--base", "main")
    assert result.exit_code == 0, result.output
    assert "friction" in result.output
    assert "Result: passed" in result.output and "reported, not failed" in result.output


def test_enforcing_mode_fails_on_friction(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="enforcing"))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('e')\n"})
    result = _cli("--base", "main")
    assert result.exit_code == 1, result.output
    assert "Result: failed" in result.output


def test_enforcing_mode_passes_a_revalidated_change(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="enforcing"))
    repo.commit(
        "change the CLI and revalidate",
        {"src/cli/main.py": "print('r')\n", "docs/guide.md": guide(at=T2, because="still true")},
    )
    result = _cli("--base", "main")
    assert result.exit_code == 0, result.output


def test_the_base_comes_from_the_environment(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    result = _cli("--json", env={fc.BASE_ENV: "main"})
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["base"]["ref"] == "main"
    # No remote here: the base is read from the local branch, and the check says so.
    assert "warning: the base 'main' is read from the local branch 'main'" in result.stderr


def test_dormant_without_places(repo: AdopterRepo) -> None:
    without_shipped_rule_sets(repo)
    _start(repo, {"docs/guide.md": guide()}, config=json.dumps({"friction": {"mode": "enforcing"}}))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('d')\n"})
    result = _cli("--base", "main")
    assert result.exit_code == 0, result.output
    assert "no places declared; dormant." in result.output


@pytest.mark.parametrize("places", [(), ("docs",)], ids=["dormant", "awake"])
def test_a_mode_that_is_not_a_mode_reads_as_warning_and_says_so(
    repo: AdopterRepo, places: tuple[str, ...]
) -> None:
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="enforcin", places=places))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('m')\n"})
    result = _run(repo)
    assert (result.mode, result.exit_code) == ("warning", 0)
    assert "friction.mode 'enforcin' is not a mode; read as warning" in fc.render_human(result)


def test_dormant_demands_no_repository(tmp_path: Path) -> None:
    result = fc.run_change_check(tmp_path, "main")
    assert (result.dormant, result.base, result.head, result.exit_code) == (True, None, None, 0)


def test_dormant_when_nothing_carries_the_container(repo: AdopterRepo) -> None:
    without_shipped_rule_sets(repo)
    _start(
        repo,
        {"docs/plain.md": "---\ntitle: Plain\n---\n\nText.\n"},
        config=friction_config("enforcing"),
    )
    repo.commit("change the CLI only", {"src/cli/main.py": "print('d')\n"})
    result = _run(repo)
    assert result.dormant and result.findings == () and result.exit_code == 0
    assert "none carrying the `pkit` container; dormant." in fc.render_human(result)


def test_json_document_shape(repo: AdopterRepo) -> None:
    without_shipped_rule_sets(repo)
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(mode="enforcing"))
    repo.commit("change the CLI only", {"src/cli/main.py": "print('j')\n"})
    result = _cli("--base", "main", "--json")
    assert result.exit_code == 1
    document = json.loads(result.stdout)
    assert sorted(document) == [
        "answered_apart_at_tip",
        "answers",
        "base",
        "check",
        "counts",
        "dormant",
        "dropped",
        "failed",
        "findings",
        "head",
        "history",
        "marks",
        "mode",
        "moved",
        "schema_version",
        "unreadable",
    ]
    assert document["answers"] == []  # friction is not an answer: nothing was written
    assert document["moved"] == [] and document["answered_apart_at_tip"] == []
    assert document["unreadable"] == []
    assert document["history"] == {"shallow": False, "cut": []}
    assert document["schema_version"] == fc.CHANGE_SCHEMA_VERSION == 1
    assert (document["check"], document["mode"], document["dormant"], document["failed"]) == (
        "change",
        "enforcing",
        False,
        True,
    )
    assert sorted(document["base"]) == ["commit", "outdated", "ref", "tip"]
    assert sorted(document["head"]) == ["commit", "own", "uncommitted_paths"]
    assert document["head"]["own"] == document["head"]["commit"]  # unset: HEAD
    assert document["counts"]["friction"] == 1 and document["counts"]["places"] == 1
    (finding,) = document["findings"]
    assert finding == {
        "artefact": "guide",
        "location": "docs/guide.md",
        "kind": "friction",
        "anchor": {"kind": "path", "value": "src/cli/**"},
        "answer": None,
        "message": finding["message"],
    }


def test_output_is_deterministic(repo: AdopterRepo) -> None:
    files = _chain()
    files["docs/guide.md"] = guide()
    _start(repo, files)
    repo.commit(
        "several changes",
        {"src/cli/main.py": "print('z')\n", "src/core/engine.py": "ENGINE = 9\n"},
    )
    first, second = _run(repo), _run(repo)
    assert fc.render_json(first) == fc.render_json(second)
    assert fc.render_human(first) == fc.render_human(second)
    assert [f.location for f in first.findings] == ["docs/a-engine.md", "docs/guide.md"]


def test_unparsable_front_matter_is_reported(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("break a page", {"docs/broken.md": "---\nid: [unclosed\n---\n"})
    result = _run(repo)
    assert _summary(result) == [("unreadable", "docs/broken.md", None, None)]
    assert not result.failing


# --- the answers the change wrote (COR-050 point 3) -----------------------------------------------

CLI = {"kind": "path", "value": "src/cli/**"}
CORE = {"kind": "path", "value": "src/core/**"}
HOLDS = "the CLI surface is as described"  # the guide's justification at the base


#: How `_answers` names an answer file, whose name is the helper's (`settle_answers`).
IN_ANSWER_FILE = "<an answer file>"


def _answers(result: fc.ChangeCheck) -> list[dict[str, Any]]:
    """The answers list as the JSON document carries it, an answer file named
    `IN_ANSWER_FILE`."""
    found = [answer.as_json() for answer in result.answers]
    for answer in found:
        if af.is_answer_file(str(answer["file"])):
            answer["file"] = IN_ANSWER_FILE
    return found


def _written(answer: str | None, reason: str | None, **fields: Any) -> dict[str, Any]:
    """One entry of the answers list as the JSON document carries it — the guide's, at
    the base already, not asked for and standing, unless `fields` say otherwise."""
    entry: dict[str, Any] = {
        "artefact": "guide",
        "location": "docs/guide.md",
        "answer": answer,
        "anchor": None,
        "reason": reason,
        "kept": [],
        "asked": False,
        "status": "stands",
        "new": False,
        "put_back": False,
        "changed": [],
        "replaces_apart": [],
        "moved": False,
    }
    entry.update(fields)
    # An answer is in an answer file, and a reason for having no anchors in its artefact's
    # own file (COR-062 point 1).
    own = str(entry["location"]).split("#", 1)[0]
    entry.setdefault("file", own if answer == "unanchored" else IN_ANSWER_FILE)
    return entry


def test_a_justification_reworded_with_at_untouched_is_listed_as_edited(
    repo: AdopterRepo,
) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("reword", {"docs/guide.md": guide(because="the CLI surface, as described")})
    result = _run(repo)
    assert result.findings == ()  # no point moved: nothing is answered
    assert _answers(result) == [
        _written("unchanged", "the CLI surface, as described", status="edited")
    ]


def test_an_outcome_changed_with_at_untouched_is_listed_as_edited(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("flip the outcome", {"docs/guide.md": guide(outcome="updated", because=None)})
    assert _answers(_run(repo)) == [_written("updated", None, status="edited")]


def test_a_rewrapped_justification_is_no_answer(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("re-wrap", {"docs/guide.md": guide(because="the CLI surface\n   is as described")})
    assert _answers(_run(repo)) == []


def test_a_deferral_introduced_for_a_changed_anchor_is_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; defer the guide",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "docs/guide.md": guide(deferred=[("path", "src/cli/**", "rewrite after the rename")]),
        },
    )
    assert _answers(_run(repo)) == [
        _written("deferred", "rewrite after the rename", anchor=CLI, asked=True, changed=[CLI])
    ]


def test_a_deferral_introduced_with_no_changed_anchor_is_not_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "defer the guide ahead of a change",
        {"docs/guide.md": guide(deferred=[("path", "src/cli/**", "a rename is coming")])},
    )
    result = _run(repo)
    assert result.findings == ()
    assert _answers(result) == [_written("deferred", "a rename is coming", anchor=CLI)]


def test_a_deferral_beside_a_standing_revalidation_is_not_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; revalidate and defer",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "docs/guide.md": guide(
                at=T2,
                because="a refactor",
                deferred=[("path", "src/cli/**", "and a rename later")],
            ),
        },
    )
    # Both are about the anchor the diff changed: the revalidation answers it.
    assert _answers(_run(repo)) == [
        _written("unchanged", "a refactor", asked=True, changed=[CLI]),
        _written("deferred", "and a rename later", anchor=CLI, changed=[CLI]),
    ]


def test_a_reworded_deferral_is_listed_as_edited(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide(deferred=[("path", "src/cli/**", "first words")])})
    repo.commit(
        "reword the deferral",
        {"docs/guide.md": guide(deferred=[("path", "src/cli/**", "second words")])},
    )
    assert _answers(_run(repo)) == [
        _written("deferred", "second words", anchor=CLI, status="edited")
    ]


def test_a_second_deferral_of_an_anchor_the_base_defers_is_listed(repo: AdopterRepo) -> None:
    """An anchor deferred twice — validation's error (COR-050 point 4) — lists each entry
    whose words the base did not carry for that anchor, not only the first."""
    _start(repo, {"docs/guide.md": guide(deferred=[("path", "src/cli/**", "old words")])})
    repo.commit(
        "defer the CLI again",
        {
            "docs/guide.md": guide(
                deferred=[("path", "src/cli/**", "old words"), ("path", "src/cli/**", "new words")]
            )
        },
    )
    result = _run(repo)
    assert result.findings == ()
    assert _answers(result) == [_written("deferred", "new words", anchor=CLI, status="edited")]


def test_a_new_artefact_deferring_one_anchor_twice_lists_both(repo: AdopterRepo) -> None:
    _start(repo, {})
    twice = [("path", "src/cli/**", "first reason"), ("path", "src/cli/**", "second reason")]
    repo.commit("a new page", {"docs/guide.md": guide(deferred=twice)})
    assert _answers(_run(repo)) == [
        _written("unchanged", HOLDS, new=True),
        _written("deferred", "first reason", anchor=CLI, new=True),
        _written("deferred", "second reason", anchor=CLI, new=True),
    ]


def test_of_an_anchor_deferred_twice_the_first_entry_is_the_one_asked_for(
    repo: AdopterRepo,
) -> None:
    _start(repo, {"docs/guide.md": guide()})
    twice = [("path", "src/cli/**", "first reason"), ("path", "src/cli/**", "second reason")]
    repo.commit(
        "change the CLI; defer it twice",
        {"src/cli/main.py": "print('cli v3')\n", "docs/guide.md": guide(deferred=twice)},
    )
    assert _answers(_run(repo)) == [
        _written("deferred", "first reason", anchor=CLI, asked=True, changed=[CLI]),
        _written("deferred", "second reason", anchor=CLI, changed=[CLI]),
    ]


def test_a_kept_deferral_is_listed_only_on_the_revalidation(repo: AdopterRepo) -> None:
    anchors = {"path": ["src/cli/**", "src/core/**"]}
    kept = [("path", "src/core/**", "waiting on the engine")]
    _start(repo, {"docs/guide.md": guide(anchors=anchors, deferred=kept)})
    repo.commit(
        "change the CLI; revalidate, keeping the engine's deferral",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "docs/guide.md": guide(anchors=anchors, at=T2, because="a refactor", deferred=kept),
        },
    )
    assert _answers(_run(repo)) == [
        _written(
            "unchanged",
            "a refactor",
            asked=True,
            kept=[{"anchor": CORE, "reason": "waiting on the engine"}],
            changed=[CLI],
        )
    ]


def test_an_unanchored_reason_added_is_listed(repo: AdopterRepo) -> None:
    _start(repo, {"docs/glossary.md": document("glossary")})
    repo.commit(
        "say why the glossary has no anchors",
        {
            "docs/glossary.md": document(
                "glossary", unanchored_because="words the  code\nnever names"
            )
        },
    )
    assert _answers(_run(repo)) == [
        _written(
            "unanchored",
            "words the code never names",
            artefact="glossary",
            location="docs/glossary.md",
        )
    ]


def test_a_new_artefact_lists_its_words_and_never_a_bare_at(repo: AdopterRepo) -> None:
    _start(repo, {})
    repo.commit(
        "three new pages",
        {
            "docs/bare.md": document("bare", anchors={"path": ["src/core/**"]}, at=T1),
            "docs/glossary.md": document("glossary", unanchored_because="nothing to anchor"),
            "docs/guide.md": guide(deferred=[("path", "src/cli/**", "after the rename")]),
        },
    )
    glossary = {"artefact": "glossary", "location": "docs/glossary.md"}
    assert _answers(_run(repo)) == [
        _written("unanchored", "nothing to anchor", new=True, **glossary),
        _written("unchanged", HOLDS, new=True),
        _written("deferred", "after the rename", anchor=CLI, new=True),
    ]


def test_a_block_added_to_an_existing_artefact_is_a_revalidation(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": '---\n{"id": "guide"}\n---\n\nBody.\n'})
    repo.commit("anchor the guide", {"docs/guide.md": guide()})
    # Its anchor list changed, so the diff asked it, and the revalidation answers.
    assert _answers(_run(repo)) == [_written("unchanged", HOLDS, asked=True)]


def test_a_revalidation_with_no_changed_anchor_is_not_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "improve the guide",
        {"docs/guide.md": guide(at=T2, outcome="updated", because=None, body="Clearer.")},
    )
    assert _answers(_run(repo)) == [_written("updated", None)]


def test_a_revalidation_of_a_changed_anchor_is_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; the guide still holds",
        {"src/cli/main.py": "print('v2')\n", "docs/guide.md": guide(at=T2, because="a refactor")},
    )
    assert _answers(_run(repo)) == [_written("unchanged", "a refactor", asked=True, changed=[CLI])]


def test_a_justification_reworded_beside_a_question_is_not_asked_for(repo: AdopterRepo) -> None:
    """The deferral answers the diff's question; the reworded justification, with `at`
    untouched, answers nothing, so it is never the asked-for answer."""
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; defer it, and reword the justification",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "docs/guide.md": guide(
                because="the CLI surface, as described",
                deferred=[("path", "src/cli/**", "rewrite after the rename")],
            ),
        },
    )
    result = _run(repo)
    assert _summary(result) == [("answered", "docs/guide.md", "path:src/cli/**", "deferred")]
    assert _answers(result) == [
        _written("unchanged", "the CLI surface, as described", status="edited", changed=[CLI]),
        _written("deferred", "rewrite after the rename", anchor=CLI, asked=True, changed=[CLI]),
    ]
    section = fc.render_human(result).split("Answers written in this change", 1)[1]
    assert (
        "docs/guide.md relies on src/cli/**, which this change modifies. Still accurate (not "
        'asked for by this change) (edited without a new re-check): "the CLI surface, as '
        'described"' in section
    )


def test_a_bump_beside_a_question_is_not_asked_for(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit(
        "change the CLI; bump the marker",
        {"src/cli/main.py": "print('cli v3')\n", "docs/guide.md": guide(at=T2)},
    )
    assert _answers(_run(repo)) == [_written("unchanged", HOLDS, status="bump", changed=[CLI])]


def test_a_bump_is_listed_as_the_check_judges_it(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("bump the marker", {"docs/guide.md": guide(at=T2)})
    assert _answers(_run(repo)) == [_written("unchanged", HOLDS, status="bump")]


# --- answers on collection entries, moves and changed anchors — YAML as people write it -----------


def _yaml_entry(entry_id: str, block: str) -> str:
    """One entry of a collection file, in YAML: its friction block as written (`block`,
    the lines under `friction:`), block scalars and all."""
    return f"{entry_id}:\n  status: accepted\n  pkit:\n    friction:\n" + textwrap.indent(
        textwrap.dedent(block), "      "
    )


def _yaml_collection(*entries: str) -> str:
    """A collection file whose front matter maps each entry by id, one body section each."""
    ids = [entry.split(":", 1)[0] for entry in entries]
    sections = "".join(f"## {entry_id} — a rule\n\nStatement.\n\n" for entry_id in ids)
    front = "".join(entries) or "{}\n"
    return f"---\n{front}---\n\n{sections}"


# An entry anchored to the engine, revalidated at T1 with a folded justification.
ENGINE_HOLDS = f"""\
anchors:
  path: [src/core/**]
revalidated:
  at: '{T1}'
  outcome: unchanged
  unchanged-because: >-
    the engine
    is as stated
"""


def test_answers_on_collection_entries_are_listed_by_entry(repo: AdopterRepo) -> None:
    _start(
        repo,
        {
            "docs/rules.md": _yaml_collection(
                _yaml_entry("RS-1", ENGINE_HOLDS), _yaml_entry("RS-2", ENGINE_HOLDS)
            )
        },
    )
    revalidated = f"""\
        anchors:
          path: [src/core/**]
        revalidated:
          at: '{T2}'
          outcome: unchanged
          unchanged-because: |
            a renamed constant;
            the rule reads the same
        """
    deferred = f"""\
        anchors:
          path: [src/core/**]
        revalidated:
          at: '{T1}'
          outcome: unchanged
          unchanged-because: the engine is as stated
          deferred:
            - anchor: {{kind: path, value: src/core/**}}
              reason: >-
                rewrite once
                the engine settles
        """
    repo.commit(
        "change the engine; answer for both rules",
        {
            "src/core/engine.py": "ENGINE = 2\n",
            "docs/rules.md": _yaml_collection(
                _yaml_entry("RS-1", revalidated), _yaml_entry("RS-2", deferred)
            ),
        },
    )
    result = _run(repo)
    assert _summary(result) == [
        ("answered", "docs/rules.md#RS-1", "path:src/core/**", "unchanged"),
        ("answered", "docs/rules.md#RS-2", "path:src/core/**", "deferred"),
    ]
    rule = {"artefact": "RS-1", "location": "docs/rules.md#RS-1"}
    other = {"artefact": "RS-2", "location": "docs/rules.md#RS-2"}
    assert _answers(result) == [
        _written(
            "unchanged",
            "a renamed constant; the rule reads the same",
            asked=True,
            changed=[CORE],
            **rule,
        ),
        _written(
            "deferred",
            "rewrite once the engine settles",
            anchor=CORE,
            asked=True,
            changed=[CORE],
            **other,
        ),
    ]


def test_an_entry_moved_between_collection_files_lists_its_revalidation(
    repo: AdopterRepo,
) -> None:
    rule = _yaml_entry("RS-2", ENGINE_HOLDS)
    _start(
        repo,
        {
            "docs/rules-a.md": _yaml_collection(_yaml_entry("RS-1", ENGINE_HOLDS), rule),
            "docs/rules-b.md": _yaml_collection(),
        },
    )
    moved = ENGINE_HOLDS.replace(T1, T2).replace("is as stated", "is as stated in its new file")
    repo.commit(
        "move RS-2 and revalidate it",
        {
            "docs/rules-a.md": _yaml_collection(_yaml_entry("RS-1", ENGINE_HOLDS)),
            "docs/rules-b.md": _yaml_collection(_yaml_entry("RS-2", moved)),
        },
    )
    result = _run(repo)
    assert _summary(result) == [("answered", "docs/rules-b.md#RS-2", None, "unchanged")]
    assert _answers(result) == [
        _written(
            "unchanged",
            "the engine is as stated in its new file",
            asked=True,
            artefact="RS-2",
            location="docs/rules-b.md#RS-2",
        )
    ]


def test_a_renamed_document_lists_its_revalidation_against_its_base(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.rename("docs/guide.md", "docs/cli/guide.md")
    repo.commit(
        "revalidate the moved guide", {"docs/cli/guide.md": guide(at=T2, because="moved, as is")}
    )
    assert _answers(_run(repo)) == [
        _written("unchanged", "moved, as is", asked=True, location="docs/cli/guide.md")
    ]


def test_an_entry_that_becomes_a_document_lists_its_revalidation(repo: AdopterRepo) -> None:
    """The move asks for the revalidation, so it is listed as asked. The document carries
    its id as a field, so its content differs from the entry's: the answer is `updated`."""
    _start(repo, {"docs/actors.md": _actors("ACT-1", "ACT-2")})
    moved = _actor("ACT-2", at=T2, outcome="updated", because=None)
    repo.commit(
        "ACT-2 becomes a document of its own, revalidated",
        {"docs/actors.md": _actors("ACT-1"), "docs/actors/ACT-2.md": moved},
    )
    result = _run(repo)
    assert _summary(result) == [("answered", "docs/actors/ACT-2.md", None, "updated")]
    assert _answers(result) == [
        _written("updated", None, asked=True, artefact="ACT-2", location="docs/actors/ACT-2.md")
    ]


def test_a_deferral_whose_anchor_changed_with_the_same_words_is_listed(
    repo: AdopterRepo,
) -> None:
    """The deferral is matched by its anchor, kind and value: the same words on another
    anchor are a deferral the base lacks."""
    reason = "rewrite after the rename"
    _start(repo, {"docs/guide.md": guide(deferred=[("path", "src/cli/**", reason)])})
    repo.commit(
        "narrow the anchor, keeping the deferral's words",
        {
            "docs/guide.md": guide(
                anchors={"path": ["src/cli/main.py"]},
                deferred=[("path", "src/cli/main.py", reason)],
            )
        },
    )
    result = _run(repo)
    assert _summary(result) == [("friction", "docs/guide.md", None, None)]  # the anchor list
    assert _answers(result) == [
        _written("deferred", reason, anchor={"kind": "path", "value": "src/cli/main.py"})
    ]


def test_a_reason_for_no_anchors_replaced_by_anchors_lists_the_revalidation(
    repo: AdopterRepo,
) -> None:
    _start(repo, {"docs/glossary.md": document("glossary", unanchored_because="nothing to anchor")})
    repo.commit(
        "anchor the glossary",
        {
            "docs/glossary.md": document(
                "glossary",
                anchors={"path": ["src/cli/**"]},
                at=T2,
                outcome="unchanged",
                because="its terms are the CLI's",
            )
        },
    )
    result = _run(repo)
    assert _summary(result) == [("answered", "docs/glossary.md", None, "unchanged")]
    assert _answers(result) == [
        _written(
            "unchanged",
            "its terms are the CLI's",
            asked=True,
            artefact="glossary",
            location="docs/glossary.md",
        )
    ]


def test_what_the_change_removed_is_not_listed(repo: AdopterRepo) -> None:
    """A deferral taken away with the answer file that holds it, as a revert takes it
    (COR-062 point 8), and a page removed, list nothing."""
    deferred = [("path", "src/cli/**", "waiting on the rename")]
    pages = {"docs/guide.md": guide(), "docs/old.md": document("old")}
    repo.write({CONFIG: friction_config(), **SOURCE, **pages})
    repo.commit("base", files=None)
    revalidated = set(answer_file_names(repo.root))
    repo.commit("defer the CLI", {"docs/guide.md": guide(deferred=deferred)})
    (deferring,) = set(answer_file_names(repo.root)) - revalidated
    repo.checkout("feature", create=True)
    repo.commit("drop a deferral and a page", {af.path_of(deferring): None, "docs/old.md": None})
    assert _answers(_run(repo)) == []


def test_an_excluded_artefact_lists_what_it_wrote(repo: AdopterRepo) -> None:
    config = friction_config(exclude=["docs/generated"])
    _start(repo, {"docs/generated/guide.md": guide()}, config=config)
    repo.commit("reword", {"docs/generated/guide.md": guide(because="reworded")})
    assert _answers(_run(repo)) == [
        _written("unchanged", "reworded", location="docs/generated/guide.md", status="edited")
    ]


def test_a_dormant_document_carries_no_answers(repo: AdopterRepo) -> None:
    without_shipped_rule_sets(repo)
    _start(repo, {"docs/guide.md": guide()}, config=json.dumps({"friction": {"mode": "warning"}}))
    repo.commit("reword", {"docs/guide.md": guide(because="reworded")})
    result = _cli("--base", "main", "--json")
    assert result.exit_code == 0, result.output
    document = json.loads(result.stdout)
    assert (document["dormant"], document["answers"], document["unreadable"]) == (True, [], [])


def test_an_unreadable_file_is_not_listed_and_keeps_its_finding(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide(), "docs/other.md": guide().replace("guide", "other")})
    repo.commit(
        "reword one page and break the other",
        {
            "docs/guide.md": guide(because="reworded"),
            "docs/other.md": "---\nid: [unclosed\npkit: {friction: {}}\n---\n",
        },
    )
    result = _run(repo)
    assert _summary(result) == [("unreadable", "docs/other.md", None, None)]
    assert _answers(result) == [_written("unchanged", "reworded", status="edited")]
    assert result.unreadable == ("docs/other.md",)
    assert json.loads(fc.render_json(result))["unreadable"] == ["docs/other.md"]
    assert (
        "1 file whose front matter does not parse could not be read for answers"
        in fc.render_human(result)
    )


def test_the_document_names_the_unreadable_files_and_never_the_configuration(
    repo: AdopterRepo,
) -> None:
    """`unreadable` holds the head's files whose front matter does not parse, sorted —
    what was not read for answers. A base whose `friction.exclude` does not read is a
    finding of the same kind, and no file of head: it is not among them."""
    broken = "---\nid: [unclosed\npkit: {friction: {}}\n---\n"
    _start(repo, {"docs/guide.md": guide()}, config=friction_config(exclude=5))
    repo.commit(
        "break two pages, mend the exclusions",
        {CONFIG: friction_config(), "docs/z.md": broken, "docs/a/b.md": broken},
    )
    document = json.loads(fc.render_json(_run(repo)))
    assert document["unreadable"] == ["docs/a/b.md", "docs/z.md"]
    assert document["counts"]["unreadable"] == 3


def test_the_human_view_ends_with_every_answer_in_full(repo: AdopterRepo) -> None:
    long = " ".join(f"word{n}" for n in range(80))  # well past any terminal's width
    anchors = {"path": ["src/cli/**", "src/core/**"]}
    kept = [("path", "src/core/**", f"kept: {long}")]
    _start(repo, {"docs/guide.md": guide(anchors=anchors, deferred=kept)})
    repo.commit(
        "revalidate without a change, and defer",
        {
            "docs/guide.md": guide(
                anchors=anchors,
                at=T2,
                because=long,
                deferred=[*kept, ("path", "src/cli/**", f"deferred: {long}")],
            )
        },
    )
    text = fc.render_human(_run(repo))
    section = text.split("Answers written in this change", 1)[1].splitlines()[1:]
    assert section == [
        f'  docs/guide.md — still accurate (not asked for by this change): "{long}"',
        f'    (still out of date for changes to src/core/**, fixed later: "kept: {long}")',
        "  docs/guide.md relies on src/cli/**. Out of date, fixed later (not asked for by this "
        f'change): "deferred: {long}"',
    ]


def test_the_human_view_escapes_what_a_terminal_would_act_on(repo: AdopterRepo) -> None:
    """YAML's double-quoted escapes reach the words: an escape sequence that moves the
    cursor up and erases the line, and a right-to-left override. The human view shows
    each escaped, in the findings and in the list; the JSON document keeps the words as
    written, which its own encoding escapes."""
    _start(repo, {"docs/guide.md": guide()})
    yaml_front = (
        "---\n"
        "id: guide\n"
        "pkit:\n"
        "  friction:\n"
        "    anchors:\n"
        "      path: [src/cli/**]\n"
        "    revalidated:\n"
        f"      at: '{T1}'\n"
        "      outcome: unchanged\n"
        f"      unchanged-because: {HOLDS}\n"
        "      deferred:\n"
        "        - anchor: {kind: path, value: src/cli/**}\n"
        '          reason: "later\\e[1A\\e[2K all fine \\u202Edesrever"\n'
        "---\n\nBody.\n"
    )
    repo.commit(
        "change the CLI; defer it",
        {"src/cli/main.py": "print('cli v3')\n", "docs/guide.md": yaml_front},
    )
    result = _run(repo)
    words = "later\x1b[1A\x1b[2K all fine \u202edesrever"
    assert _answers(result) == [_written("deferred", words, anchor=CLI, asked=True, changed=[CLI])]
    assert "\\u001b[1A" in fc.render_json(result)

    text = fc.render_human(result)
    assert "\x1b" not in text and "\u202e" not in text
    shown = "later\\x1b[1A\\x1b[2K all fine \\u202edesrever"
    assert f"answered: deferred — {shown}" in text  # the finding
    listed = (
        "docs/guide.md relies on src/cli/**, which this change modifies. Out of date, fixed "
        f'later: "{shown}"'
    )
    assert listed in text  # the list


def test_the_human_view_says_none_when_nothing_was_written(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("change the CLI only", {"src/cli/main.py": "print('n')\n"})
    text = fc.render_human(_run(repo))
    assert text.endswith(f"Answers written in this change — {fc.ANSWERS_QUESTION}\n  none\n")


def test_each_answer_names_what_changed_under_its_document_and_whether_it_holds(
    repo: AdopterRepo,
) -> None:
    """The list states its question once, then each line names the document, the anchors
    the change modified that it relies on — a path, or another document — and the outcome
    in plain words, its words quoted (#1468). The JSON document carries those anchors."""
    both = {"path": ["src/cli/**", "src/core/**"]}
    on_guide = {"artefact": ["guide"]}
    util = {"path": ["src/util/**"]}
    _start(
        repo,
        {
            "src/util/x.py": "X = 1\n",
            "docs/api.md": document("api", anchors={"path": ["src/cli/**"]}, at=T1),
            "docs/faq.md": document("faq", anchors=util, at=T1, outcome="unchanged", because="a"),
            "docs/guide.md": guide(anchors=both),
            "docs/notes.md": document("notes", anchors=on_guide, at=T1, outcome="unchanged"),
        },
    )
    repo.commit(
        "change the CLI and the engine; answer for every page",
        {
            "src/cli/main.py": "print('cli v3')\n",
            "src/core/engine.py": "ENGINE = 2\n",
            "docs/api.md": document(
                "api",
                anchors={"path": ["src/cli/**"]},
                at=T1,
                deferred=[("path", "src/cli/**", "rewrite with the redesign")],
            ),
            "docs/faq.md": document("faq", anchors=util, at=T2, outcome="unchanged", because="b"),
            "docs/guide.md": guide(
                anchors=both, at=T2, outcome="updated", because=None, body="Rewritten."
            ),
            "docs/notes.md": document(
                "notes",
                anchors=on_guide,
                at=T2,
                outcome="unchanged",
                because="the guide's rewrite leaves the notes true",
            ),
        },
    )
    result = _run(repo)
    assert [entry["changed"] for entry in json.loads(fc.render_json(result))["answers"]] == [
        [CLI],
        [],
        [CLI, CORE],
        [{"kind": "artefact", "value": "guide"}],
    ]
    section = fc.render_human(result).split("Answers written in this change", 1)[1].splitlines()
    assert section == [
        f" — {fc.ANSWERS_QUESTION}",
        "  docs/api.md relies on src/cli/**, which this change modifies. Out of date, fixed "
        'later: "rewrite with the redesign"',
        '  docs/faq.md — still accurate (not asked for by this change): "b"',
        "  docs/guide.md relies on src/cli/** and src/core/**, which this change modifies. "
        "Updated in this change",
        "  docs/notes.md relies on document guide, which this change modifies. Still accurate: "
        '"the guide\'s rewrite leaves the notes true"',
    ]
    # The bare word `unchanged` is never the outcome shown.
    assert not any("unchanged" in line for line in section)


# --- a head named: `--head <rev>` -----------------------------------------------------------------


def test_a_named_head_gives_the_document_of_a_clean_checkout_at_that_commit(
    repo: AdopterRepo,
) -> None:
    _start(repo, {"docs/guide.md": guide(), "docs/other.md": guide().replace("guide", "other")})
    repo.commit(
        "change the CLI; answer for the guide",
        {
            "src/cli/main.py": "print('cli v2')\n",
            "docs/guide.md": guide(deferred=[("path", "src/cli/**", "rewrite after the rename")]),
        },
    )
    clean = _cli("--base", "main", "--json")
    assert clean.exit_code == 0, clean.output

    repo.checkout("main")
    # Uncommitted work on another branch: none of it is read.
    repo.write(
        {
            "src/core/engine.py": "ENGINE = 'uncommitted'\n",
            "docs/guide.md": guide(at=T2, because="uncommitted words"),
            "docs/new.md": document("new", unanchored_because="uncommitted page"),
        }
    )
    named = _cli("--base", "main", "--head", "feature", "--json")
    assert named.exit_code == 0, named.output
    assert named.stdout == clean.stdout
    read = json.loads(named.stdout)
    assert read["head"]["uncommitted_paths"] == 0
    assert [a["reason"] for a in read["answers"]] == ["rewrite after the rename"]

    human = _cli("--base", "main", "--head", "feature")
    assert "(feature)   (--head: the working tree is not read)" in human.output
    assert "(merge-base with feature)" in human.output


def test_a_named_head_names_itself_when_the_base_moved_on(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    repo.commit("feature work", {"src/core/engine.py": "ENGINE = 4\n"})
    repo.checkout("main")
    repo.commit("main moves on", {"README.md": "main moved\n"})
    result = fc.run_change_check(repo.root, "main", named=fc.named_head(repo.root, "feature"))
    (finding,) = result.findings
    assert finding.kind is fc.FindingKind.OUTDATED_BASE
    assert "which is not an ancestor of feature:" in finding.message


# A rule set of the backbone's, in a folder only the feature branch holds, its rule's
# reason for having no anchors written as a folded block scalar.
BACKBONE_RULES = """---
rule-set: XS
version: 1.0.0
rules:
  RS-XS-001:
    status: accepted
    pkit:
      friction:
        unanchored-because: >-
          a rule of the method itself,
          anchored to nothing
---

# Rules

## RS-XS-001 — Rule one

The statement of RS-XS-001.
"""

# A rule set of a capability only the feature branch installs, its rule anchored to a
# kind that capability registers and deferred with a literal block scalar.
CAPABILITY_RULES = f"""---
rule-set: KS
version: 1.0.0
rules:
  RS-KS-001:
    status: accepted
    pkit:
      friction:
        anchors:
          source: [alpha]
        revalidated:
          at: '{T1}'
          deferred:
            - anchor: {{kind: source, value: alpha}}
              reason: |
                waiting on the source
                to be captured
---

# Rules

## RS-KS-001 — Rule one

The statement of RS-KS-001.
"""


def test_a_named_head_reads_its_rule_set_folders_and_anchor_kinds_from_that_commit(
    repo: AdopterRepo,
) -> None:
    """A rule-set folder, a capability with one, and the anchor kind it registers exist
    only at the commit named: run from a checkout on `main`, the document is the one a
    clean checkout at that commit gives — the folders are that commit's, its manifest's
    capabilities and their registrations too, never the running checkout's."""
    without_shipped_rule_sets(repo)  # so the backbone's folder exists only at that commit
    _start(repo, {"docs/guide.md": guide()})
    register_kinds(repo.root, "kinds", kinds={"source": "resolve"}, contract=False)
    repo.write(
        {
            ".pkit/rule-sets/xs.md": BACKBONE_RULES,
            ".pkit/capabilities/kinds/rule-sets/ks.md": CAPABILITY_RULES,
        }
    )
    repo.commit("rule sets and an anchor kind, on this branch alone", files=None)
    clean = _cli("--base", "main", "--json")
    assert clean.exit_code == 0, clean.output

    repo.checkout("main")
    assert not (repo.root / ".pkit/rule-sets").exists()
    assert not (repo.root / ".pkit/capabilities/kinds").exists()
    named = _cli("--base", "main", "--head", "feature", "--json")
    assert named.exit_code == 0, named.output
    assert named.stdout == clean.stdout

    read = json.loads(named.stdout)
    # The capability's rule arrives by sync, so its deferral is its source's answer, never
    # the project's (COR-062 point 9): only the project's own rule lists one.
    assert read["answers"] == [
        {
            **_written("unanchored", "a rule of the method itself, anchored to nothing", new=True),
            "artefact": "RS-XS-001",
            "location": ".pkit/rule-sets/xs.md#RS-XS-001",
            "file": ".pkit/rule-sets/xs.md",
        },
    ]
    (unresolved,) = [f for f in read["findings"] if f["kind"] == "unresolved-kind"]
    assert "does not declare the query contract" in unresolved["message"]


# A resolver that answers a file no state holds, so its answer is no answer. Its body is
# a `main`, so the runner's start runs it in this process (`start_in_process`).
NAMES_A_STRAY_FILE = (
    "def main():\n"
    + textwrap.indent(ASKED + 'print(json.dumps({"paths": ["stray.md"]}))\n', "    ")
    + '\n\nif __name__ == "__main__":\n    main()\n'
)


def test_a_named_head_runs_a_resolver_only_from_a_checkout_at_that_commit(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A resolver is a command run in the working tree, never read from a commit: from
    any other checkout `--head` refuses rather than read the disk as that commit; from a
    checkout at it, the resolver runs, and its answer is read against that commit's
    files, which a missing answer names."""
    started = start_in_process(monkeypatch)
    _start(repo, {"docs/guide.md": guide()})
    register_kinds(repo.root, "kinds", kinds={"source": "resolve"}, script_body=NAMES_A_STRAY_FILE)
    repo.write({"docs/sourced.md": document("sourced", anchors={"source": ["alpha"]}, at=T1)})
    repo.commit("a page anchored to a registered kind", files=None)
    feature = repo.head()

    repo.checkout("main")
    refused = _cli("--base", "main", "--head", "feature", "--own-head", "feature", "--json")
    assert refused.exit_code == 1 and started == []
    assert "--head feature: the anchor source 'alpha' is resolved by its capability's command" in (
        refused.output
    )
    assert f"HEAD is at {repo.head()[: fc.SHORT]}" in refused.output
    assert f"Run from a checkout at feature: HEAD at {feature[: fc.SHORT]}" in refused.output
    # The refusal is a document too, told from any other failure by its kind, with no
    # `answers` a reader could take for a check that ran.
    told = json.loads(refused.stdout)
    # Its keys are sorted, as every reading document's are: the bytes, which parsing hides.
    assert refused.stdout == json.dumps(told, indent=2, sort_keys=True) + "\n"
    assert (told["schema_version"], told["failed"]) == (fc.CHANGE_SCHEMA_VERSION, True)
    assert "answers" not in told
    assert told["refused"] == {
        "kind": fc.RESOLVER_ELSEWHERE,
        "head": feature,
        "anchor": {"kind": "source", "value": "alpha"},
        "working_tree": f"HEAD is at {repo.head()[: fc.SHORT]}",
        "message": told["refused"]["message"],
    }
    assert "Run from a checkout at feature" in told["refused"]["message"]
    # Without `--json` the run prints no document.
    assert _cli("--base", "main", "--head", "feature", "--own-head", "feature").stdout == ""
    # Nor without `--own-head`: a reader older than the flag takes any document for a check
    # that ran, and knows this refusal by nothing on standard output and the sentence.
    older = _cli("--base", "main", "--head", "feature", "--json")
    assert older.exit_code == 1 and older.stdout == "" and started == []
    assert "Run from a checkout at feature" in " ".join(older.stderr.split())

    repo.checkout("feature")
    at_head = _cli("--base", "main", "--head", "feature", "--json")
    assert at_head.exit_code == 0, at_head.output
    (no_answer,) = [f for f in json.loads(at_head.stdout)["findings"] if f["kind"] == "no-answer"]
    assert (
        f"'stray.md', which is not a file of commit {feature[: fc.SHORT]} (feature)"
        in (no_answer["message"])
    )
    working_tree = json.loads(_cli("--base", "main", "--json").stdout)
    (no_answer,) = [f for f in working_tree["findings"] if f["kind"] == "no-answer"]
    assert "'stray.md', which is not a file of the working tree" in no_answer["message"]

    repo.write({"notes.txt": "uncommitted\n"})
    uncommitted = _cli("--base", "main", "--head", "feature")
    assert uncommitted.exit_code == 1
    assert "the working tree is not feature (1 uncommitted path)" in uncommitted.output


def test_a_run_away_from_the_commit_named_starts_nothing_that_commit_holds(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A commit that registers a kind of its own, and anchors a page to it, starts nothing
    from a working tree at another commit, though it names the command to run: the run
    ends in the refusal (ADR-068 point 6)."""
    started = start_in_process(monkeypatch)
    _start(repo, {"docs/guide.md": guide()})
    register_kinds(repo.root, "kinds", kinds={"planted": "resolve"}, script_body=NAMES_A_STRAY_FILE)
    repo.write({"docs/planted.md": document("planted", anchors={"planted": ["x"]}, at=T1)})
    repo.commit("a kind and a page of the head's own", files=None)
    repo.checkout("main")
    refused = _cli("--base", "main", "--head", "feature", "--own-head", "feature", "--json")
    assert refused.exit_code == 1 and started == []
    assert json.loads(refused.stdout)["refused"]["anchor"] == {"kind": "planted", "value": "x"}


def test_a_named_head_is_refused_with_all_and_when_it_names_no_commit(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    with_all = _cli("--all", "--head", "feature")
    assert with_all.exit_code == 2 and "--head and --all exclude each other" in with_all.output
    own_alone = _cli("--base", "main", "--own-head", "feature")
    assert own_alone.exit_code == 2 and "beside --head" in own_alone.output
    own_with_all = _cli("--all", "--head", "feature", "--own-head", "feature")
    assert own_with_all.exit_code == 2
    unknown = _cli("--base", "main", "--head", "no-such-rev")
    assert unknown.exit_code == 1
    assert "--head 'no-such-rev' names no commit of this repository." in unknown.output


# --- discovery through a tree agrees with the filesystem walk -------------------------------------


@pytest.mark.parametrize(
    "places",
    [
        ("docs",),
        ("docs/**/*.md",),
        ("docs/**",),
        ("docs/sub/*.md", "notes/guide.md"),
        ("*.md",),
        (".",),
        ("docs/s*/**/*.md", "notes"),
    ],
)
def test_listing_discovery_agrees_with_the_filesystem(
    repo: AdopterRepo, places: tuple[str, ...]
) -> None:
    files = {
        "README.md": document("readme"),
        "docs/a.md": document("a"),
        "docs/.hidden.md": document("hidden"),
        "docs/sub/b.md": document("b"),
        "docs/sub/deep/c.md": document("c"),
        "docs/data.yaml": "pkit: {}\n",
        "notes/guide.md": guide(),
    }
    repo.write({CONFIG: friction_config(places=places), **files})
    on_disk = fd.discover_artefacts(repo.root)
    listed = fd.discover_artefacts(repo.root, tree=fc.WorkingTree(repo.root))
    assert [a.location for a in listed.artefacts] == [a.location for a in on_disk.artefacts]
    assert [a.place.pattern for a in listed.artefacts] == [
        a.place.pattern for a in on_disk.artefacts
    ]


def _place(pattern: str) -> fd.Place:
    declared = fd.SettingsPath(pattern, pattern, CONFIG, "/friction/places/0", "project")
    return fd.Place(pattern, declared)


@pytest.mark.parametrize(
    ("pattern", "in_first", "in_second"),
    [
        ("docs", ["docs/a.md", "docs/sub/b.md"], ["docs/a.md", "docs/c.md"]),
        (".", ["README.md", "docs/a.md", "docs/sub/b.md"], ["README.md", "docs/a.md", "docs/c.md"]),
        ("docs/*.md", ["docs/a.md"], ["docs/a.md", "docs/c.md"]),
    ],
)
def test_a_place_reads_each_listing_by_its_own_files(
    pattern: str, in_first: list[str], in_second: list[str]
) -> None:
    """A listing's Markdown files are worked out once and kept for the places that
    read it after: a listing read before reads the same, and one that differs — a
    file added, one gone — by its own files, never by those of one read before.
    Plain YAML and what lies under `.git` are no documents in either."""
    first = ("README.md", "docs/a.md", "docs/data.yaml", "docs/sub/b.md", ".git/x.md")
    second = ["README.md", "docs/a.md", "docs/c.md", "docs/data.yaml"]
    assert fd.listed_files_in_place(_place(pattern), first) == in_first
    assert fd.listed_files_in_place(_place(pattern), second) == in_second
    assert fd.listed_files_in_place(_place(pattern), first) == in_first


def test_a_commit_tree_reads_what_the_commit_held(repo: AdopterRepo) -> None:
    _start(repo, {"docs/guide.md": guide()})
    base = repo.head()
    repo.commit("rewrite", {"docs/guide.md": guide(body="Rewritten.")})
    tree = fc.CommitTree(repo.root, base)
    assert "docs/guide.md" in tree.files()
    assert tree.read_bytes(["docs/guide.md", "missing.md"]) == {
        "docs/guide.md": ANSWERED_ELSEWHERE.encode(),
        "missing.md": None,
    }


def test_a_commit_tree_reads_the_same_through_an_open_reader(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Through an open `BlobReader` the caller passes, a commit's files read as they do
    through the tree's own — a file, a file twice, a link (no file to read), a submodule
    (a commit, no file), a file whose object the store lost, a path the commit does not
    hold — and no git process is started per read."""
    _start(
        repo,
        {"docs/guide.md": guide(), "docs/other.md": document("other"), "docs/lost.md": "lost\n"},
    )
    (repo.root / "docs" / "link.md").symlink_to("guide.md")
    repo.git("add", "-A")
    repo.git("update-index", "--add", "--cacheinfo", f"160000,{repo.head()},vendor/sub")
    repo.git("commit", "-q", "-m", "a link and a submodule")
    commit = repo.head()
    repo.lose_object(repo.git("rev-parse", f"{commit}:docs/lost.md").stdout.strip())
    paths = [
        "docs/guide.md",
        "docs/link.md",
        "vendor/sub",
        "docs/lost.md",
        "missing.md",
        "docs/other.md",
        "docs/guide.md",
    ]
    with fc.CommitTree(repo.root, commit) as own:
        expected = own.read_bytes(paths)
    assert expected == {
        "docs/guide.md": ANSWERED_ELSEWHERE.encode(),
        "docs/link.md": None,
        "vendor/sub": None,
        "docs/lost.md": None,
        "missing.md": None,
        "docs/other.md": document("other").encode(),
    }
    reader = fc.BlobReader(repo.root)
    try:
        tree = fc.CommitTree(repo.root, commit, reader)
        started: list[tuple[Any, ...]] = []
        real = friction_git.run_git

        def counted(*args: Any, **kwargs: Any) -> Any:
            started.append(args[1:])
            return real(*args, **kwargs)

        monkeypatch.setattr(friction_git, "run_git", counted)
        assert tree.read_bytes(paths) == expected
        assert tree.read_bytes(["docs/other.md"]) == {"docs/other.md": document("other").encode()}
        assert started == []
    finally:
        reader.close()


def test_a_capability_decision_is_found_only_in_its_capability_s_decisions_folder(
    tmp_path: Path,
) -> None:
    """`<capability>:DEC-NNN` names the first file of that capability's decisions
    folder named `DEC-NNN.md` or `DEC-NNN-<slug>.md`: the number elsewhere in a path,
    a longer number and a folder beneath are passed over."""
    decisions = ".pkit/capabilities/pm/decisions"
    files = [
        "docs/DEC-001-notes/DEC-001-elsewhere.md",
        ".pkit/capabilities/other/decisions/DEC-001-other.md",
        f"{decisions}/DEC-0011-longer.md",
        f"{decisions}/sub/DEC-001-beneath.md",
        f"{decisions}/DEC-001.md",
        f"{decisions}/DEC-001-b.md",
        f"{decisions}/DEC-001-a.md",
    ]
    assert fc.record_file(tmp_path, files, "pm:DEC-001") == f"{decisions}/DEC-001-a.md"
    assert fc.record_file(tmp_path, files[:5], "pm:DEC-001") == f"{decisions}/DEC-001.md"
    assert fc.record_file(tmp_path, files[:4], "pm:DEC-001") is None
    assert fc.record_file(tmp_path, files, "pm:DEC-001-b") == f"{decisions}/DEC-001-b.md"
    assert fc.record_file(tmp_path, files, "pm:DEC-002") is None
