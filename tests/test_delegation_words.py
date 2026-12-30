"""The setting's words, shown once in each clone, and the mark that they were (ADR-126
point 7)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.backbone_documents import document_of, invoke
from tests.delegation_project import CONFIG, LAND, project, push, worktree

NO_ANSWER = 3


@pytest.fixture(autouse=True)
def outside_a_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CI", raising=False)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    made = project(tmp_path, LAND)
    monkeypatch.chdir(made.root)
    return made


def _mark(main_checkout: Path) -> Path:
    """Where the clone of this main checkout keeps its mark."""
    return (main_checkout / ".git" / "pkit-delegation.json").resolve()


def _clone(tmp_path: Path) -> Path:
    """Another clone of the project `repo` holds."""
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(clone)], check=True)
    return clone


def _run(exit_code: int = 0, *options: str) -> dict[str, Any]:
    result = invoke("delegation", "words", "--json", *options)
    assert result.exit_code == exit_code, result.output
    return document_of(result)


def _said() -> str:
    return "\n".join(_run()["words"])


def test_the_first_run_shows_the_words_and_stops_and_a_later_one_decides(repo: GitRepo) -> None:
    first = _run()
    assert (first["mark_kept"], first["decides"]) == (True, False)
    assert first["mark"] == _mark(repo.root).as_posix()
    assert _mark(repo.root).is_file()
    second = _run()
    assert (second["mark_kept"], second["decides"], second["why"]) == (True, True, None)
    assert second["words"] == first["words"]


def test_the_words_say_what_is_handed_on_to_whom_and_what_stays(repo: GitRepo) -> None:
    said = _said()
    for part in (
        "level is land",
        "payments (src/payments/**) is at ask",
        "keeper decides",
        "reviewer the project chose",
        "judge, reader approve",
        "only where nothing found in the change must wait for you",
        "stops are at few",
        "releases or publishes: VERSION",
        "stay yours",
        "told afterwards",
        "To lower the level at once",
    ):
        assert part in said


def test_at_off_the_words_say_that_undoing_does_not_undo_what_ran(repo: GitRepo) -> None:
    repo.commit("off", {CONFIG: LAND.replace("  tests:", "  stops: off\n  tests:")})
    push(repo)
    assert "does not undo what ran meanwhile" in _said()


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("level: answer", "level: land"),
        ("  tests:", "  stops: off\n  tests:"),
        ("merge: [judge, reader]", "merge: [judge]"),
        ("merge-publishes: [VERSION]", "merge-publishes: false"),
        ("src/payments/**", "src/pay/**"),
    ],
)
def test_a_value_the_words_state_stops_the_next_run_again(
    repo: GitRepo, was: str, now: str
) -> None:
    _run()
    assert _run()["decides"]
    repo.commit("another setting", {CONFIG: LAND.replace(was, now)})
    push(repo)
    assert not _run()["decides"]
    assert _run()["decides"]


def test_what_the_words_do_not_state_stops_nobody(repo: GitRepo) -> None:
    """Defaults are written out, so saying one aloud changes nothing either."""
    _run()
    more = LAND.replace("keys: [project.dependencies]", "keys: [project.name]")
    more = more.replace("  tests:", "  stops: few\n  tests:").replace("tests/**", "test/**")
    repo.commit("another package key", {CONFIG: more})
    push(repo)
    assert _run()["decides"]


def test_a_lowering_for_one_run_shows_no_words_again(repo: GitRepo) -> None:
    _run()
    repo.write({CONFIG: "delegation: {level: ask}\n"})
    assert _run()["decides"]


def test_a_setting_that_hands_nothing_on_decides_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project(tmp_path, None).root)
    assert "Nothing is handed on" in _said()
    assert (_run()["decides"], _run()["why"]) == (False, "the setting hands nothing on")


@pytest.mark.parametrize(
    ("was", "now", "decides"),
    [
        ("    delegate: keeper\n", "", True),  # merges are handed on with no delegate
        ("    delegate: keeper\n    merge-publishes: [VERSION]\n", "", False),
        ("    delegate: keeper\n", "    merge-publishes: true\n", False),
    ],
)
def test_a_setting_that_hands_on_merges_alone_lets_a_run_decide(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, was: str, now: str, decides: bool
) -> None:
    config = LAND.replace(was, now)
    if "true" in now:
        config = config.replace("    merge-publishes: [VERSION]\n", "")
    monkeypatch.chdir(project(tmp_path, config).root)
    _run()
    assert _run()["decides"] is decides


def test_the_words_say_what_the_setting_leaves_unsaid_for_a_merge(repo: GitRepo) -> None:
    untold = LAND.replace('  tests: ["tests/**"]\n', "")
    repo.commit("no tests told", {CONFIG: untold})
    push(repo)
    said = "does not say where the project's tests lie, so no merge is handed on"
    assert said in _said()


def test_in_continuous_integration_no_mark_is_left_and_nothing_decided(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CI", "true")
    found = _run(NO_ANSWER)
    assert (found["mark_kept"], found["decides"]) == (False, False)
    assert not _mark(repo.root).exists()
    monkeypatch.delenv("CI")
    _run()
    monkeypatch.setenv("CI", "true")
    assert not _run(NO_ANSWER)["decides"]


def test_a_mark_that_cannot_be_written_decides_nothing_and_says_what_to_run(
    repo: GitRepo,
) -> None:
    _mark(repo.root).mkdir()  # a folder where the file would be
    for _again in range(2):
        found = _run(NO_ANSWER)
        assert (found["mark_kept"], found["decides"]) == (False, False)
        assert "run `pkit delegation words` yourself" in found["why"]
    assert not list(_mark(repo.root).parent.glob(".pkit-delegation*"))


@pytest.mark.parametrize(
    "held", ["not json", "[]", '{"schema_version": 1}', '{"schema_version": 9, "words": "V"}']
)
def test_a_mark_that_does_not_read_counts_as_none(repo: GitRepo, held: str) -> None:
    first = _run()
    Path(first["mark"]).write_text(held.replace("V", first["version"]), encoding="utf-8")
    assert not _run()["decides"]
    assert _run()["decides"]


def test_every_checkout_of_a_clone_shares_one_mark(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(worktree(repo, "linked").root)
    first = _run()
    assert (first["mark"], first["decides"]) == (_mark(repo.root).as_posix(), False)
    monkeypatch.chdir(repo.root)
    assert _run()["decides"]


def test_each_clone_of_a_project_shows_the_words_itself(
    repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _run()
    assert _run()["decides"]
    monkeypatch.chdir(_clone(tmp_path))
    assert not _run()["decides"]
    assert _run()["decides"]


def test_a_component_that_judges_in_a_clone_of_its_own_marks_the_one_the_run_started_in(
    repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    judging = _clone(tmp_path)
    monkeypatch.chdir(judging)
    started_in = ("--started-in", str(worktree(repo, "started").root))
    first = _run(0, *started_in)
    assert (first["mark"], first["decides"]) == (_mark(repo.root).as_posix(), False)
    assert _run(0, *started_in)["decides"]
    assert not _mark(judging).exists()


def test_a_run_started_in_no_checkout_gets_no_answer(repo: GitRepo, tmp_path: Path) -> None:
    (tmp_path / "plain").mkdir()
    found = _run(NO_ANSWER, "--started-in", str(tmp_path / "plain"))
    assert "no git checkout" in found["problem"]
    assert not _mark(repo.root).exists()


def test_nothing_is_written_to_the_persons_own_folders(
    repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    person = tmp_path / "person"
    person.mkdir()
    monkeypatch.setenv("HOME", str(person))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(person / "config"))
    assert _run()["mark_kept"]
    assert list(person.iterdir()) == []


def test_with_no_default_branch_to_read_there_is_no_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = project(tmp_path, LAND, remote=False)
    made.git("remote", "add", "origin", str(tmp_path / "gone.git"))
    monkeypatch.chdir(made.root)
    assert "problem" in _run(NO_ANSWER)
    assert not _mark(made.root).exists()


def test_the_view_for_a_person_ends_with_what_this_run_may_do(repo: GitRepo) -> None:
    first = invoke("delegation", "words").stdout.splitlines()[-1]
    assert first.startswith("This run decides nothing in your place")
    assert invoke("delegation", "words").stdout.splitlines()[-1] == (
        "This run may decide what they hand on."
    )
    assert json.loads(invoke("delegation", "words", "--json").stdout)["decides"]
