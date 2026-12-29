"""The change check lists each deferral the change drops (COR-085 point 2).

Each test commits a base on `main` whose answer files defer an anchor, changes it on
`feature`, and reads the list as the reviewer of the change's answers reads it: from
`pkit friction check`, in either form.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit.cli import main
from project_kit.deferral_reasons import as_it_was, holds, joined
from tests.adopter_repo import AdopterRepo
from tests.friction_documents import CONFIG, SOURCE, T1, T2, document, friction_config
from tests.test_answer_files import CLI, GUIDE, answer_path, answers, bare_guide, collection, entry

EXPORT = "the list of commands misses `export` until #12"
IMPORT = "the list of commands misses `import` until #15"

#: The guide revalidated in `a0`, and out of date in one respect.
DEFERRED = answers(entry(at=T1, deferred=((CLI, EXPORT),)))

#: The guide's anchors but the CLI's.
WITHOUT_CLI = document("guide", anchors={"path": ["src/core/**"]})


@pytest.fixture
def repo(committed_adopter: AdopterRepo) -> AdopterRepo:
    return committed_adopter


def _start(repo: AdopterRepo, files: dict[str, str], mode: str = "enforcing") -> None:
    repo.write({CONFIG: friction_config(mode=mode), **SOURCE, GUIDE: bare_guide(), **files})
    repo.commit("base", files=None)
    repo.checkout("feature", create=True)


def _check(*arguments: str) -> tuple[int, str]:
    result = CliRunner().invoke(main, ["friction", "check", "--base", "main", *arguments])
    return result.exit_code, result.stdout


def _dropped() -> list[dict[str, Any]]:
    """The list, from the check's machine-readable form."""
    return json.loads(_check("--json")[1])["dropped"]


def _entry(how: str, reason: str = EXPORT, **fields: Any) -> dict[str, Any]:
    return {
        "artefact": "guide",
        "location": GUIDE,
        "anchor": {"kind": "path", "value": "src/cli/**"},
        "reason": reason,
        "how": how,
        "now": [],
        "moved_to": None,
        **fields,
    }


def _again(**fields: Any) -> str:
    """An answer file of the change's: the guide revalidated again, `a0` read."""
    return answers(entry(at=T2, because="read again", read=("a0",), **fields))


# --- how each went ---------------------------------------------------------------------


def test_a_deferral_an_answer_leaves_out_is_listed_in_its_words_and_fails_nothing(
    repo: AdopterRepo,
) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.commit("revalidate the guide", {answer_path("x"): _again()})
    assert _dropped() == [_entry("left-out")]
    code, human = _check()
    assert code == 0 and "Deferrals dropped in this change" in human
    line = "docs/guide.md was out of date for changes to src/cli/** (an answer leaves it out)"
    assert f'{line}: "{EXPORT}"' in human


def test_a_deferral_given_other_words_is_listed_beside_them(repo: AdopterRepo) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.commit("reword it", {answer_path("x"): _again(deferred=((CLI, IMPORT),))})
    assert _dropped() == [_entry("reworded", now=[IMPORT])]
    assert f'(now: "{IMPORT}")' in _check()[1]


@pytest.mark.parametrize(
    ("change", "how"),
    [
        pytest.param({GUIDE: WITHOUT_CLI, answer_path("x"): _again()}, "anchor-gone", id="anchor"),
        pytest.param({GUIDE: None}, "artefact-gone", id="artefact"),
        pytest.param({answer_path("a0"): None}, "answer-removed", id="answer-file"),
        pytest.param(
            {answer_path("a0"): answers(entry("docs/other.md", at=T1))},
            "answer-removed",
            id="answer-file-rewritten",
        ),
    ],
)
def test_a_deferral_gone_with_what_held_it_says_so(
    repo: AdopterRepo, change: dict[str, str | None], how: str
) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.commit("take it away", change)
    assert _dropped() == [_entry(how)]


def test_an_artefact_removed_and_added_back_drops_what_the_earlier_one_deferred(
    repo: AdopterRepo,
) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.commit("remove the guide", {GUIDE: None})
    repo.commit("a new guide", {GUIDE: bare_guide(body="Another.")})
    assert _dropped() == [_entry("artefact-gone")]


def test_an_entry_moved_to_another_file_drops_its_deferral_even_deferred_again_there(
    repo: AdopterRepo,
) -> None:
    """Its history starts again where it lands (COR-062 point 10), so the reviewer is shown
    the old deferral, and where the entry is now (COR-085 point 3)."""
    _start(
        repo,
        {
            "docs/a.md": collection("n1", "n2"),
            "docs/b.md": collection("m1"),
            answer_path("a0"): answers(entry("docs/a.md#n1", deferred=((CLI, EXPORT),))),
        },
    )
    repo.commit(
        "move n1",
        {
            "docs/a.md": collection("n2"),
            "docs/b.md": collection("m1", "n1"),
            answer_path("x"): answers(entry("docs/b.md#n1", at=T2, deferred=((CLI, EXPORT),))),
        },
    )
    assert _dropped() == [
        _entry("artefact-gone", artefact="n1", location="docs/a.md#n1", moved_to="docs/b.md#n1")
    ]


# --- what is no drop -------------------------------------------------------------------


def test_a_deferral_kept_in_its_words_is_not_listed(repo: AdopterRepo) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    kept = EXPORT.replace(" ", "\n", 1)  # whitespace apart
    repo.commit("revalidate the guide", {answer_path("x"): _again(deferred=((CLI, kept),))})
    assert _dropped() == []
    assert "Deferrals dropped" not in _check()[1]


def test_a_deferral_on_a_file_that_moved_is_not_listed(repo: AdopterRepo) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.git("mv", GUIDE, "docs/moved.md")
    repo.commit("move the guide", files=None)
    assert _dropped() == []


def test_two_made_apart_kept_in_one_entry_are_neither_dropped_nor_reworded(
    repo: AdopterRepo,
) -> None:
    """The command's own answer to two deferrals of one anchor made apart counts as each
    kept as it was (COR-085 point 1): the reviewer is asked nothing of it."""
    _start(
        repo,
        {
            answer_path("a0"): DEFERRED,
            answer_path("a1"): answers(entry(deferred=((CLI, IMPORT),))),
        },
    )
    words = ["friction", "revalidate", "guide", "--outcome", "unchanged", "--because", "again"]
    written = CliRunner().invoke(main, [*words, "--yes"])
    assert written.exit_code == 0, written.output
    repo.commit("revalidate the guide", files=None)
    document_ = json.loads(_check("--json")[1])
    assert document_["dropped"] == []
    (answer,) = document_["answers"]
    assert answer["answer"] == "unchanged"
    assert [k["reason"] for k in answer["kept"]] == [f"{EXPORT} — also: {IMPORT}"]


def test_dropping_one_of_two_made_apart_lists_that_one(repo: AdopterRepo) -> None:
    _start(
        repo,
        {
            answer_path("a0"): DEFERRED,
            answer_path("a1"): answers(entry(deferred=((CLI, IMPORT),))),
        },
    )
    again = entry(at=T2, because="read again", read=("a0", "a1"), deferred=((CLI, EXPORT),))
    repo.commit("revalidate the guide", {answer_path("x"): answers(again)})
    assert _dropped() == [_entry("reworded", IMPORT, now=[EXPORT])]


def test_a_document_that_does_not_read_is_not_said_to_drop_its_deferrals(
    repo: AdopterRepo,
) -> None:
    _start(repo, {answer_path("a0"): DEFERRED})
    repo.commit("break the guide", {GUIDE: "---\nid: [\n---\n\nBody.\n"})
    found = json.loads(_check("--json")[1])
    assert found["dropped"] == [] and found["unreadable"] == [GUIDE]


# --- the words of a reason ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "reason", "held"),
    [
        ("misses export until #12", "until #12", True),
        ("misses export until #123", "until #12", False),
        ("misses  export\nuntil #12", "misses export until #12", True),
        (joined(["a one", "b two", "c three"]), joined(["a one", "c three"]), True),
        (joined(["a one", "b two"]), joined(["a one", "c three"]), False),
        ("until #12", None, True),
    ],
)
def test_words_hold_a_reason_by_whole_words_and_by_part(
    words: str, reason: str | None, held: bool
) -> None:
    assert holds(words, reason) is held


def test_joined_reasons_hold_each_given_and_say_none_twice() -> None:
    first, second = joined(["a one", "b two"]), joined(["a one", "c three"])
    both = joined([first, second])
    assert both.count("a one") == 1 and holds(both, first) and holds(both, second)
    assert joined(["until #12", "misses export until #12"]) == "misses export until #12"
    assert joined(["only\none "]) == "only\none "  # one alone stays as it is written


def test_a_reason_is_as_it_was_only_where_each_part_was_said() -> None:
    assert as_it_was(joined(["a one", "b two"]), ["b two", "a one"])
    assert not as_it_was("a one and more", ["a one"])
    assert not as_it_was("one", ["a one"])
