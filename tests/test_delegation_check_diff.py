"""What `pkit delegation check-diff` calls a raise, and which raise it fails (ADR-126
point 6)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.adopter_repo import GitRepo
from tests.backbone_documents import invoke
from tests.delegation_project import CONFIG, LAND, copied, project, push

NO_ANSWER = 3

NOT_RAISED = "does not raise the delegation setting"

#: A setting at answer whose areas stand below and at the project's level.
ANSWER = """\
delegation:
  level: answer
  areas:
    payments:
      paths: ["src/payments/**", "src/bank/**"]
      level: ask
    notes:
      paths: ["notes/**", "docs/**"]
      level: answer
  tests: ["tests/**"]
  packages: [{file: pyproject.toml, keys: [project.dependencies]}]
  declaration:
    delegate: keeper
    merge-publishes: false
    reviewers: {merge: [judge]}
"""

#: A setting at land with no delegate, and no area at answer that needs one.
LAND_ALONE = LAND.replace("    delegate: keeper\n", "").replace("level: answer", "level: ask")


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> GitRepo:
    return project(tmp_path_factory.mktemp("built"), ANSWER)


@pytest.fixture
def repo(built: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    monkeypatch.delenv("PKIT_CHECK_BASE", raising=False)
    made = copied(built, tmp_path)
    monkeypatch.chdir(made.root)
    return made


def _checked(repo: GitRepo, before: str | None, after: str | None) -> tuple[int, str]:
    """The check's exit and what it says, for a change of the setting not committed yet."""
    if before != ANSWER:
        repo.commit("another setting", {CONFIG: before})
        push(repo)
    repo.write({CONFIG: after})
    result = invoke("delegation", "check-diff")
    return result.exit_code, result.stdout


@pytest.mark.parametrize(
    ("was", "now", "says"),
    [
        ("level: answer\n  areas", "level: land\n  areas", "level goes from answer to land"),
        ("  tests:", "  stops: off\n  tests:", "stops go from few to off"),
        (
            "      level: answer\n  tests",
            "      level: land\n  tests",
            "area notes goes from answer to land",
        ),
        (
            "  tests:",
            "    new: {paths: [src/x], level: land}\n  tests:",
            "area new is added at land",
        ),
        (
            '    payments:\n      paths: ["src/payments/**", "src/bank/**"]\n      level: ask\n',
            "",
            "area payments, at ask, is removed",
        ),
        (', "src/bank/**"]', "]", "area payments, at ask, loses paths"),
        ('"src/bank/**"]', '"src/till/**"]', "area payments changes its paths"),
        ("delegate: keeper", "delegate: reader", "delegate goes from keeper to reader"),
        ("[judge]", "[judge, reader]", "merge reviewers go from judge to judge, reader"),
        ("merge-publishes: false", "merge-publishes: [VERSION]", "says of publishing changes"),
        ('["tests/**"]', '["tests/unit/**"]', "where the project's tests lie"),
        ("[project.dependencies]", "[project.name]", "name the project's packages"),
    ],
)
def test_each_way_a_setting_is_raised_is_named_with_its_words(
    repo: GitRepo, was: str, now: str, says: str
) -> None:
    assert ANSWER.count(was) == 1
    exit_code, said = _checked(repo, ANSWER, ANSWER.replace(was, now))
    assert (exit_code, says in said) == (0, True), said
    assert "What the person who authorises it is shown:" in said
    assert "The project's level is" in said


def test_an_area_that_gains_paths_above_the_projects_level_raises_it(
    repo: GitRepo,
) -> None:
    before = ANSWER.replace("  level: answer\n  areas", "  level: ask\n  areas")
    after = before.replace('"docs/**"]', '"docs/**", "src/**"]')
    assert "notes, at answer, gains paths" in _checked(repo, before, after)[1]


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("level: answer\n  areas", "level: ask\n  areas"),
        ("  tests:", "  stops: full\n  tests:"),
        ("  tests:", "    new: {paths: [src/x], level: answer}\n  tests:"),
        # An area's paths, where the area stands at the project's level or below it.
        ('"docs/**"]', '"docs/**", "src/**"]'),
        ('"src/bank/**"]', '"src/bank/**", "src/till/**"]'),
        (', "docs/**"]', "]"),
        ('    notes:\n      paths: ["notes/**", "docs/**"]\n      level: answer\n', ""),
        # A list told in more places blinds no sign.
        ('["tests/**"]', '["tests/**", "checks/**"]'),
        ("[{file: pyproject", "[{file: uv.lock}, {file: pyproject"),
        ('["notes/**", "docs/**"]', '["docs/**", "notes/**"]'),
    ],
)
def test_a_lowering_and_a_change_that_hands_nothing_more_on_pass_unnamed(
    repo: GitRepo, was: str, now: str
) -> None:
    assert ANSWER.count(was) == 1
    exit_code, said = _checked(repo, ANSWER, ANSWER.replace(was, now))
    assert (exit_code, NOT_RAISED in said) == (0, True), said


@pytest.mark.parametrize(
    ("before", "raised"),
    [(ANSWER, True), ("delegation: {level: land, stops: off, tests: []}\n", False)],
)
def test_the_whole_block_removed_is_a_raise_only_where_it_held_a_role(
    repo: GitRepo, before: str, raised: bool
) -> None:
    exit_code, said = _checked(repo, before, None)
    assert (exit_code, "with the roles it names" in said) == (0, raised)


@pytest.mark.parametrize(
    ("after", "lacking"),
    [
        ("delegation: {level: answer}\n", ["answer needs a delegate"]),
        (
            "delegation: {level: land}\n",
            ["a merge reviewer", "`declaration.merge-publishes`", "`tests`", "`packages`"],
        ),
        (LAND.replace("[VERSION]", "true"), ["`declaration.merge-publishes`"]),
        (LAND.replace("[judge, reader]", "[keeper]"), ["a merge reviewer other than"]),
        (LAND, []),
        # What answer needs may come later, save where the change raises an area to it.
        (LAND_ALONE, []),
        (LAND.replace("    delegate: keeper\n", ""), ["answer needs a delegate"]),
    ],
)
def test_a_raise_that_lacks_what_its_level_needs_fails(
    repo: GitRepo, after: str, lacking: list[str]
) -> None:
    exit_code, said = _checked(repo, None, after)
    assert "RAISES the delegation setting" in said
    assert exit_code == (1 if lacking else 0)
    for part in lacking:
        assert part in said


def test_a_setting_that_cannot_be_read_fails_since_nobody_can_tell(
    repo: GitRepo,
) -> None:
    exit_code, said = _checked(repo, ANSWER, "delegation: {level: high}\n")
    assert (exit_code, "cannot be read" in said) == (1, True)


def test_a_branch_cut_before_a_raise_landed_is_not_taken_to_change_it(repo: GitRepo) -> None:
    repo.checkout("work", create=True)
    head = repo.commit("a change", {"src/app.py": "app = 2\n"})
    repo.checkout("main")
    repo.commit("the person lowers it", {CONFIG: "delegation: {level: ask}\n"})
    push(repo)
    repo.checkout("work")
    for named in ((), ("--head", head)):
        result = invoke("delegation", "check-diff", *named)
        assert (result.exit_code, NOT_RAISED in result.stdout) == (0, True)


def test_a_commit_is_read_as_its_merge_lands_and_not_as_the_working_tree(repo: GitRepo) -> None:
    repo.checkout("work", create=True)
    raised = ANSWER.replace("  tests:", "  stops: off\n  tests:")
    head = repo.commit("a raise", {CONFIG: raised})
    repo.write({CONFIG: ANSWER})
    assert NOT_RAISED in invoke("delegation", "check-diff").stdout
    assert "stops go from few to off" in invoke("delegation", "check-diff", "--head", head).stdout


def test_with_nothing_to_compare_it_gives_no_answer(repo: GitRepo) -> None:
    for named in (("--base", "nowhere"), ("--head", "nowhere")):
        assert invoke("delegation", "check-diff", *named).exit_code == NO_ANSWER
    repo.checkout("work", create=True)
    head = repo.commit("one side", {CONFIG: ANSWER.replace("level: ask", "level: answer")})
    repo.checkout("main")
    repo.commit("the other", {CONFIG: ANSWER.replace("level: ask", "level: land")})
    push(repo)
    result = invoke("delegation", "check-diff", "--head", head)
    assert (result.exit_code, "conflicts" in result.stderr) == (NO_ANSWER, True)
