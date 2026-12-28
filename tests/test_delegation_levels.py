"""What `pkit delegation levels` says is handed on, for files and for a change (ADR-126
points 3 and 4)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from project_kit.answer_files import FOLDER
from project_kit.delegation import levels
from tests.adopter_repo import GitRepo
from tests.backbone_documents import document_of, invoke
from tests.delegation_project import CONFIG, LAND, project, push

NO_ANSWER = 3
USAGE = 2


@pytest.fixture
def land(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """The project at land, each condition the setting gives a merge met."""
    return _entered(project(tmp_path, LAND), monkeypatch)


def _entered(repo: GitRepo, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    monkeypatch.chdir(repo.root)
    return repo


def _paths(*args: str) -> dict[str, dict[str, Any]]:
    document = document_of(invoke("delegation", "levels", *args, "--json"))
    return {each["path"]: each for each in document["paths"]}


def _changed(repo: GitRepo, files: Mapping[str, str | None], *args: str) -> dict[str, Any]:
    """The answer for a change of `files` on a branch from the tip, the host's tip named."""
    tip = repo.head()
    repo.checkout("work", create=True)
    repo.commit("a change", files)
    return _of_change("--base", "main", "--head", "work", "--host-tip", tip, *args)


def _of_change(*args: str) -> dict[str, Any]:
    return document_of(invoke("delegation", "levels", *args, "--json"))["change"]


def _reasons(change: Mapping[str, Any]) -> list[str]:
    return [each["reason"] for each in change["reasons"]]


# --- named files -----------------------------------------------------------------------


@pytest.mark.usefixtures("land")
def test_an_answer_is_handed_on_where_its_file_takes_answer_or_higher() -> None:
    found = _paths("notes/one.md", "./src/app.py", "src/payments/pay.py", "src/new.py")
    assert {p: (e["level"], e["area"], e["answers_handed_on"]) for p, e in found.items()} == {
        "notes/one.md": ("answer", "notes", True),
        "src/app.py": ("land", None, True),
        "src/payments/pay.py": ("ask", "payments", False),
        "src/new.py": ("land", None, True),
    }
    assert found["src/payments/pay.py"]["why"] == "its level is ask"
    assert [found[path]["at_tip"] for path in ("src/app.py", "src/new.py")] == [True, False]


def test_an_answer_stays_a_person_s_with_no_delegate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _entered(project(tmp_path, "delegation: {level: answer}\n"), monkeypatch)
    found = _paths("src/app.py")["src/app.py"]
    assert (found["answers_handed_on"], found["why"]) == (False, "the setting names no delegate")


@pytest.mark.usefixtures("land")
def test_the_person_s_word_takes_the_answers_back() -> None:
    assert not _paths("src/app.py", "--lower", "ask")["src/app.py"]["answers_handed_on"]


@pytest.mark.parametrize(
    "args",
    [
        ("src",),  # a folder's files may take other levels
        ("src/payments/",),
        ("/etc/hosts",),
        ("../other/file",),
        ("",),
        (),
        ("src/app.py", "--head", "HEAD"),
        ("--head", "HEAD"),
        ("--host-tip", "x"),
        ("src/app.py", "--lower", "accept"),
    ],
)
@pytest.mark.usefixtures("land")
def test_what_names_no_file_and_no_change_is_a_usage_error(args: tuple[str, ...]) -> None:
    assert invoke("delegation", "levels", *args).exit_code == USAGE


# --- a change --------------------------------------------------------------------------


def test_a_merge_that_meets_every_condition_waits_on_the_signs_alone(land: GitRepo) -> None:
    """The backbone reads no sign yet, so it hands no merge on (project-kit#4196)."""
    change = _changed(land, {"src/app.py": "app = 2\n"})
    assert (change["handed_on"], _reasons(change)) == (False, [levels.SIGNS])
    assert [(sign["sign"], sign["read"]) for sign in change["holds"]] == [(None, False)]


def test_each_altered_file_comes_with_its_level_and_both_paths_of_a_move(land: GitRepo) -> None:
    change = _changed(
        land,
        {
            "src/payments/pay.py": None,
            "src/pay.py": "pay = 1\n",
            "tests/test_app.py": "def test_app(): assert True\n",
        },
    )
    files = {f["path"]: (f["level"], f["test"], f["moved_to"]) for f in change["files"]}
    assert files == {
        "src/payments/pay.py": ("ask", False, "src/pay.py"),
        "src/pay.py": ("land", False, None),
        "tests/test_app.py": ("land", True, None),
    }
    assert _reasons(change) == [levels.BELOW_LAND, levels.SIGNS]


def test_the_answer_file_a_change_adds_takes_no_level_of_the_merge(land: GitRepo) -> None:
    held = LAND.replace(
        "    notes:", f"    answers: {{paths: ['{FOLDER}/**'], level: ask}}\n    notes:"
    )
    old = f"{FOLDER}/20260101T000000Z-aaaaaaaa.yaml"
    land.commit("hold the answers' folder", {CONFIG: held, old: "answers: []\n"})
    push(land)
    new = f"{FOLDER}/20260102T000000Z-bbbbbbbb.yaml"
    change = _changed(land, {new: "answers: []\n"})
    assert [file["own_answer"] for file in change["files"]] == [True]
    assert levels.BELOW_LAND not in _reasons(change)
    land.commit("alter an answer that is there", {old: "answers: [x]\n"})
    again = _of_change("--base", "main", "--head", "work")
    assert levels.BELOW_LAND in _reasons(again)


@pytest.mark.parametrize(
    ("was", "now", "reason"),
    [
        ("merge: [judge, reader]", "merge: [keeper]", levels.MERGE_REVIEWER),
        ("merge: [judge, reader]", "merge: [nobody]", levels.MERGE_REVIEWER),
        ("merge-publishes: [VERSION]", "merge-publishes: true", levels.MERGE_PUBLISHES),
        ("    merge-publishes: [VERSION]\n", "", levels.MERGE_PUBLISHES),
        ("  tests:", "  stops: full\n  tests:", levels.STOPS_FULL),
        ('  tests: ["tests/**"]\n', "", levels.TESTS),
        (
            "  packages:\n    - file: pyproject.toml\n      keys: [project.dependencies]\n",
            "",
            levels.PACKAGES,
        ),
    ],
)
def test_each_thing_the_setting_lacks_keeps_the_merge_with_a_person(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, was: str, now: str, reason: str
) -> None:
    assert was in LAND
    repo = _entered(project(tmp_path, LAND.replace(was, now)), monkeypatch)
    change = _changed(repo, {"src/app.py": "app = 2\n"})
    assert _reasons(change) == [reason, levels.SIGNS]


def test_a_fault_hands_nothing_on_and_the_answer_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _entered(project(tmp_path, LAND.replace("land", "high")), monkeypatch)
    change = _changed(repo, {"src/app.py": "app = 2\n"})
    assert _reasons(change) == [levels.FAULT, levels.BELOW_LAND, levels.SIGNS]
    assert "delegation/level" in change["reasons"][0]["says"]


def test_a_project_with_no_remote_hands_on_answers_and_no_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _entered(project(tmp_path, LAND, remote=False), monkeypatch)
    assert _paths("src/app.py")["src/app.py"]["answers_handed_on"]
    assert _reasons(_changed(repo, {"src/app.py": "app = 2\n"})) == [
        levels.NO_REMOTE,
        levels.SIGNS,
    ]


def test_the_tip_must_be_the_one_the_host_holds(land: GitRepo) -> None:
    tip = land.head()
    land.checkout("work", create=True)
    head = land.commit("a change", {"src/app.py": "app = 2\n"})
    named = ("--base", "origin/main", "--head", head)
    assert _reasons(_of_change(*named, "--host-tip", tip)) == [levels.SIGNS]
    for wrong in ((), ("--host-tip", head), ("--host-tip", tip[:12])):
        assert _reasons(_of_change(*named, *wrong)) == [levels.HOST_TIP, levels.SIGNS]


@pytest.mark.parametrize("base", ["release", "no-such-branch", "HEAD"])
def test_a_merge_into_another_branch_is_never_handed_on(land: GitRepo, base: str) -> None:
    land.git("branch", "release")
    tip = land.head()
    change = _of_change("--base", base, "--head", "main", "--host-tip", tip)
    assert _reasons(change) == [levels.OTHER_BASE, levels.SIGNS]


def test_the_change_is_judged_as_its_merge_into_the_tip_lands(land: GitRepo) -> None:
    """A file only the default branch altered since the branch left it is not the change's."""
    land.checkout("work", create=True)
    land.commit("a change", {"src/app.py": "app = 2\n"})
    land.checkout("main")
    land.commit("another landed", {"notes/one.md": "# Two\n"})
    tip = push(land)
    change = _of_change("--base", "main", "--head", "work", "--host-tip", tip)
    assert [file["path"] for file in change["files"]] == ["src/app.py"]


def test_where_it_cannot_tell_it_gives_no_answer_with_an_exit_of_its_own(land: GitRepo) -> None:
    land.checkout("work", create=True)
    land.commit("one side", {"src/app.py": "app = 2\n"})
    land.checkout("main")
    land.commit("the other", {"src/app.py": "app = 3\n"})
    push(land)
    for head, said in (("work", "conflicts on src/app.py"), ("nowhere", "names no commit")):
        result = invoke("delegation", "levels", "--base", "main", "--head", head, "--json")
        assert result.exit_code == NO_ANSWER
        document = document_of(result)
        assert set(document) == {"schema_version", "problem"}
        assert said in document["problem"]


def test_the_view_for_a_person_says_who_decides_and_why(land: GitRepo) -> None:
    said = invoke("delegation", "levels", "src/payments/pay.py", "notes/one.md").stdout
    assert "src/payments/pay.py: ask, by the area payments — a person" in said
    assert "notes/one.md: answer, by the area notes — the delegate" in said
    land.checkout("work", create=True)
    land.commit("a change", {"src/payments/pay.py": "pay = 2\n"})
    said = invoke("delegation", "levels", "--base", "main", "--head", "work").stdout
    assert "a person's to decide" in said
    assert "Not every file the change alters takes land: src/payments/pay.py (ask)." in said
