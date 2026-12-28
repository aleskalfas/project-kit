"""The setting's words, shown once on each machine, and the mark that they were (ADR-126
point 7)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.backbone_documents import document_of, invoke
from tests.delegation_project import CONFIG, LAND, on_this_machine, project, push

NO_ANSWER = 3


@pytest.fixture
def marks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Where this test's machine keeps its marks."""
    return on_this_machine(monkeypatch, tmp_path / "person")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, marks: Path) -> GitRepo:
    made = project(tmp_path, LAND)
    monkeypatch.chdir(made.root)
    return made


def _run(exit_code: int = 0) -> dict[str, Any]:
    result = invoke("delegation", "words", "--json")
    assert result.exit_code == exit_code, result.output
    return document_of(result)


def _said() -> str:
    return "\n".join(_run()["words"])


def test_the_first_run_shows_the_words_and_stops_and_a_later_one_decides(
    repo: GitRepo, marks: Path
) -> None:
    first = _run()
    assert (first["mark_kept"], first["decides"]) == (True, False)
    assert [mark.as_posix() for mark in marks.iterdir()] == [first["mark"]]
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
        "No merge is handed on yet",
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
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, marks: Path
) -> None:
    monkeypatch.chdir(project(tmp_path, None).root)
    assert "Nothing is handed on" in _said()
    assert (_run()["decides"], _run()["why"]) == (False, "the setting hands nothing on")


def test_in_continuous_integration_no_mark_is_left_and_nothing_decided(
    repo: GitRepo, marks: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CI", "true")
    found = _run(NO_ANSWER)
    assert (found["mark_kept"], found["decides"]) == (False, False)
    assert not marks.exists()
    monkeypatch.delenv("CI")
    _run()
    monkeypatch.setenv("CI", "true")
    assert not _run(NO_ANSWER)["decides"]


def test_a_mark_that_cannot_be_written_decides_nothing_and_says_what_to_run(
    repo: GitRepo, marks: Path
) -> None:
    marks.parent.parent.mkdir()
    marks.parent.write_text("a file where the folder would be", encoding="utf-8")
    for _again in range(2):
        found = _run(NO_ANSWER)
        assert (found["mark_kept"], found["decides"]) == (False, False)
        assert "run `pkit delegation words` yourself" in found["why"]


@pytest.mark.parametrize(
    "held", ["not json", "[]", '{"schema_version": 1}', '{"schema_version": 9, "words": "V"}']
)
def test_a_mark_that_does_not_read_counts_as_none(repo: GitRepo, held: str) -> None:
    first = _run()
    Path(first["mark"]).write_text(held.replace("V", first["version"]), encoding="utf-8")
    assert not _run()["decides"]
    assert _run()["decides"]


def test_the_configuration_folder_counts_only_as_a_whole_path(
    repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_CONFIG_HOME", "relative")
    mark = Path(_run()["mark"])
    assert mark.parent == tmp_path / "home" / ".config" / "pkit" / "delegation"
    assert not (repo.root / "relative").exists()


def test_one_mark_serves_every_clone_and_holds_no_credential(
    repo: GitRepo, marks: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(clone)], check=True)
    addresses = {
        repo.root: "https://ann:s3cret@host.example/team/tool.git?token=s3cret",
        clone: "git@host.example:team/tool.git",
    }
    decided: list[bool] = []
    for root, address in addresses.items():
        subprocess.run(["git", "config", "remote.origin.url", address], cwd=root, check=True)
        monkeypatch.chdir(root)
        decided.append(_run()["decides"])
    assert decided == [False, True]
    (mark,) = marks.iterdir()
    assert "s3cret" not in mark.name + mark.read_text(encoding="utf-8")


def test_two_projects_never_share_a_mark_by_an_address_relative_to_each(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, marks: Path
) -> None:
    for name in ("one", "two"):
        (tmp_path / name).mkdir()
        made = project(tmp_path / name, LAND)
        made.git("config", "remote.origin.url", "../origin.git")
        monkeypatch.chdir(made.root)
        assert not _run()["decides"]
    assert len(list(marks.iterdir())) == 2


def test_with_no_default_branch_to_read_there_is_no_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, marks: Path
) -> None:
    made = project(tmp_path, LAND, remote=False)
    made.git("remote", "add", "origin", str(tmp_path / "gone.git"))
    monkeypatch.chdir(made.root)
    assert "problem" in _run(NO_ANSWER)
    assert not marks.exists()


def test_the_view_for_a_person_ends_with_what_this_run_may_do(repo: GitRepo) -> None:
    first = invoke("delegation", "words").stdout.splitlines()[-1]
    assert first.startswith("This run decides nothing in your place")
    assert invoke("delegation", "words").stdout.splitlines()[-1] == (
        "This run may decide what they hand on."
    )
    assert json.loads(invoke("delegation", "words", "--json").stdout)["decides"]
