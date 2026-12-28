"""The setting a run acts on: the default branch's tip, what lowers it, and who fills
each role (ADR-126 points 2 and 3)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from project_kit.delegation import reading as dr
from project_kit.delegation.setting import Level, Stops
from project_kit.friction_git import run_git
from tests.adopter_repo import GitRepo
from tests.delegation_project import CONFIG, LAND, project, push, worktree

APP = "src/app.py"
NOTE = "notes/one.md"


def _level(found: dr.Reading, path: str = APP) -> Level:
    return found.level_of(path)[0]


# --- the tip (point 2) -----------------------------------------------------------------


def test_the_setting_is_the_tip_s_never_a_change_s_own(tmp_path: Path) -> None:
    repo = project(tmp_path, "delegation: {level: ask}\n")
    repo.checkout("raise", create=True)
    repo.commit("raise it", {CONFIG: LAND})
    found = dr.read(repo.root)
    assert (found.setting.level, _level(found)) == (Level.ASK, Level.ASK)
    assert found.tip != repo.head()


def test_an_unpushed_raise_on_the_default_branch_counts_for_nothing(tmp_path: Path) -> None:
    repo = project(tmp_path, None)
    repo.commit("raise it", {CONFIG: LAND})
    assert _level(dr.read(repo.root)) == Level.ASK
    push(repo)
    assert _level(dr.read(repo.root)) == Level.LAND


@pytest.mark.parametrize(
    "config",
    [
        "delegation: {level: land\n",  # it does not parse
        f"{LAND}delegation: {{level: land}}\n",  # it repeats a key
        "delegation: {level: land, level: answer}\n",
        "delegation: {level: land, stop: few}\n",
        f"delegations: {{level: ask}}\n{LAND}",
        "- delegation\n",
    ],
)
def test_a_fault_at_the_tip_makes_everything_read_ask_and_is_named(
    tmp_path: Path, config: str
) -> None:
    found = dr.read(project(tmp_path, config).root)
    assert found.faults
    assert (_level(found), found.deciding_delegate) == (Level.ASK, None)


def test_with_no_remote_the_local_branch_answers_and_no_merge_may_rest_on_it(
    tmp_path: Path,
) -> None:
    repo = project(tmp_path, LAND, remote=False)
    found = dr.read(repo.root)
    assert (found.tip, found.shared, _level(found)) == (repo.head(), False, Level.LAND)


@pytest.mark.parametrize("declared", ["other", "not a branch"])
def test_with_no_remote_a_tip_that_declares_another_branch_reads_ask(
    tmp_path: Path, declared: str
) -> None:
    """The local branch counts only where its own configuration names it: here the working
    tree says `main` again, and the commit does not."""
    named = f"{LAND}repository: {{default-branch: {declared}}}\n"
    repo = project(tmp_path, named, remote=False)
    repo.write({CONFIG: LAND})
    found = dr.read(repo.root)
    assert (found.tip, _level(found)) == (None, Level.ASK)
    assert found.faults


def test_a_remote_of_any_name_keeps_the_local_branch_from_answering(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND, remote=False)
    repo.git("remote", "add", "upstream", str(tmp_path / "elsewhere.git"))
    found = dr.read(repo.root)
    assert (found.tip, _level(found)) == (None, Level.ASK)


# --- a lowering in a working tree (point 2) --------------------------------------------


def test_a_block_lowered_in_the_checkout_counts_at_once(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    lowered = LAND.replace("level: land", "level: answer").replace(
        "  areas:", "  stops: full\n  areas:"
    )
    repo.write({CONFIG: lowered})
    found = dr.read(repo.root)
    assert (_level(found), _level(found, NOTE), found.stops) == (
        Level.ANSWER,
        Level.ANSWER,
        Stops.FULL,
    )
    repo.checkout("lower", create=True)
    repo.commit("lower it", {CONFIG: lowered})
    assert _level(dr.read(repo.root)) == Level.ANSWER


def test_a_block_that_raises_one_area_and_lowers_another_only_lowers(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    mixed = LAND.replace("level: answer", "level: land").replace("level: land", "level: ask", 1)
    repo.write({CONFIG: mixed})
    found = dr.read(repo.root)
    assert _level(found) == Level.ASK
    assert _level(found, NOTE) == Level.ANSWER


def test_a_branch_cut_before_a_raise_lowers_nothing(tmp_path: Path) -> None:
    repo = project(tmp_path, "name: x\n")
    repo.checkout("work", create=True)
    repo.checkout("main")
    repo.commit("raise it", {CONFIG: LAND})
    push(repo)
    repo.checkout("work")
    repo.write({CONFIG: "name: another\n"})  # a change elsewhere in the file
    found = dr.read(repo.root)
    assert found.lowerings == ()
    assert _level(found) == Level.LAND


@pytest.mark.parametrize(
    "written", [None, "name: x\n", "delegation: {level: land\n", f"delegaton: {{}}\n{LAND}"]
)
def test_a_block_removed_or_unreadable_in_the_checkout_reads_ask_for_the_run(
    tmp_path: Path, written: str | None
) -> None:
    repo = project(tmp_path, LAND)
    repo.write({CONFIG: written})
    assert _level(dr.read(repo.root)) == Level.ASK


def test_a_configuration_that_cannot_be_opened_reads_ask_for_the_run(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    (repo.root / CONFIG).unlink()
    (repo.root / CONFIG).mkdir()
    assert _level(dr.read(repo.root)) == Level.ASK


def test_a_changed_block_whose_branch_shares_no_history_counts(tmp_path: Path) -> None:
    """Where git cannot tell the commit the checkout left the tip at, a block that differs
    from the tip's counts as changed."""
    repo = project(tmp_path, LAND)
    repo.git("checkout", "-q", "--orphan", "apart")
    repo.commit("another start", {CONFIG: "delegation: {level: ask}\n"})
    assert _level(dr.read(repo.root)) == Level.ASK


def test_the_clone_s_main_checkout_lowers_a_run_in_a_linked_worktree(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    linked = worktree(repo, "work")
    assert _level(dr.read(linked.root)) == Level.LAND
    repo.write({CONFIG: "delegation: {level: ask}\n"})
    found = dr.read(linked.root)
    assert _level(found) == Level.ASK
    assert [low.place for low in found.lowerings] == [repo.root.resolve().as_posix()]


def test_a_value_the_parser_cannot_build_reads_ask_for_the_run(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    linked = worktree(repo, "work")
    repo.write({CONFIG: "delegation: {level: !!int land}\n"})
    found = dr.read(linked.root)
    assert _level(found) == Level.ASK
    assert "does not parse" in found.lowerings[0].faults[0].message


def test_a_component_that_judges_elsewhere_names_the_checkout_the_run_started_in(
    tmp_path: Path,
) -> None:
    repo = project(tmp_path, LAND)
    started, judging = worktree(repo, "started"), worktree(repo, "judging")
    started.write({CONFIG: "delegation: {level: ask}\n"})
    assert _level(dr.read(judging.root)) == Level.LAND
    assert _level(dr.read(judging.root, started_in=started.root)) == Level.ASK


def test_a_clone_around_a_bare_repository_has_only_the_first_checkout_to_read(
    tmp_path: Path,
) -> None:
    project(tmp_path, LAND)
    bare = tmp_path / "clone.git"
    subprocess.run(
        ["git", "clone", "-q", "--bare", str(tmp_path / "origin.git"), str(bare)], check=True
    )
    clone = GitRepo(bare)
    clone.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
    clone.git("fetch", "-q", "origin")
    clone.git("worktree", "add", "-q", "-b", "work", str(tmp_path / "work"), "main")
    found = dr.read(tmp_path / "work")
    assert (found.lowerings, _level(found)) == ((), Level.LAND)


def test_a_run_started_in_no_checkout_gets_no_answer(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    (tmp_path / "plain").mkdir()
    with pytest.raises(dr.NoAnswer, match="no git checkout"):
        dr.read(repo.root, started_in=tmp_path / "plain")


# --- the person's word (point 2) -------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "level", "stops"),
    [
        (("ask",), Level.ASK, Stops.FEW),
        (("land",), Level.ANSWER, Stops.FEW),
        (("full",), Level.ANSWER, Stops.FULL),
        (("off",), Level.ANSWER, Stops.FEW),
        (("few", "ask"), Level.ASK, Stops.FEW),
        (("answer",), Level.ANSWER, Stops.FEW),
    ],
)
def test_the_person_s_word_only_lowers(
    tmp_path: Path, words: tuple[str, ...], level: Level, stops: Stops
) -> None:
    repo = project(tmp_path, "delegation: {level: answer}\n")
    found = dr.read(repo.root, lower=words)
    assert (_level(found), found.stops) == (level, stops)


# --- the roles (point 3) ---------------------------------------------------------------


def test_a_role_is_filled_by_an_agent_the_tip_holds(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    found = dr.read(repo.root)
    assert (found.deciding_delegate, found.deciding_reviewers) == ("keeper", ("judge", "reader"))
    repo.write({".pkit/agents/project/keeper.md": None, ".pkit/agents/project/judge.md": None})
    assert dr.read(repo.root).deciding_delegate == "keeper"
    repo.commit("drop two agents")
    push(repo)
    found = dr.read(repo.root)
    assert (found.deciding_delegate, found.deciding_reviewers) == (None, ("reader",))


def test_an_agent_the_registry_s_capability_ships_fills_a_role(tmp_path: Path) -> None:
    """The stand-in root holds what the picker reads: the registry decides whether a
    capability's definition counts."""
    named = LAND.replace("delegate: keeper", "delegate: helper")
    repo = project(tmp_path, named)
    shipped = ".pkit/capabilities/tools/agents/helper/helper.md"
    repo.commit("a folder no registry names", {shipped: "---\nname: helper\n---\n"})
    push(repo)
    assert dr.read(repo.root).deciding_delegate is None
    entry = "components:\n- kind: capability\n  name: tools\n  manifest: x\n"
    manifest = ".pkit/capabilities/tools/project/manifest.yaml"
    repo.commit("install it", {".pkit/manifest.yaml": entry, manifest: "name: tools\n"})
    push(repo)
    assert dr.read(repo.root).deciding_delegate == "helper"


def test_a_merge_reviewer_that_is_the_delegate_counts_as_none(tmp_path: Path) -> None:
    named = LAND.replace("merge: [judge, reader]", "merge: [keeper]")
    found = dr.read(project(tmp_path, named).root)
    assert found.deciding_reviewers == ()
    assert found.merge_reviewers[0].unfilled == "it is the delegate"


@pytest.mark.parametrize(
    ("old", "decides"), [("keeper", "keeper"), ("judge", None), ("[keeper]", None)]
)
def test_another_name_in_the_old_place_leaves_nobody_the_delegate(
    tmp_path: Path, old: str, decides: str | None
) -> None:
    repo = project(tmp_path, f"{LAND}friction: {{delegate: {old}}}\n")
    assert dr.read(repo.root).deciding_delegate == decides


def test_the_old_place_alone_names_nobody(tmp_path: Path) -> None:
    repo = project(tmp_path, "delegation: {level: answer}\nfriction: {delegate: keeper}\n")
    found = dr.read(repo.root)
    assert found.deciding_delegate is None
    assert "no longer counts" in found.no_delegate


def test_reading_changes_nothing_in_the_repository(tmp_path: Path) -> None:
    repo = project(tmp_path, LAND)
    before = run_git(repo.root, "status", "--porcelain", "--ignored").stdout
    dr.read(repo.root)
    assert run_git(repo.root, "status", "--porcelain", "--ignored").stdout == before
