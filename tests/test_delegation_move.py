"""The upgrade's move of the delegate's name into the setting (ADR-126 point 8): the plan
the backbone gives, and the migration that writes it."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from project_kit.delegation import move
from tests.adopter_repo import GitRepo
from tests.delegation_project import CONFIG, project

REPO_ROOT = Path(__file__).resolve().parents[1]
MIGRATION = REPO_ROOT / ".pkit" / "migrations" / "backbone" / "3.0.0" / "002-move-delegate-name.sh"
BASH = "/bin/bash" if Path("/bin/bash").is_file() else shutil.which("bash") or "bash"

#: A configuration as a person lays one out: comments, spacing and quoting of their own.
BEFORE = """\
# our project
name:   "example"   # as we say it

friction:
  # who answers
  delegate: keeper
  mode: enforcing
  places:
  - docs/**

project: {ours: yes}
"""
AFTER = """\
# our project
name:   "example"   # as we say it

friction:
  # who answers
  mode: enforcing
  places:
  - docs/**

project: {ours: yes}
delegation:
  level: answer
  declaration:
    delegate: keeper
"""


def _plan(tmp_path: Path, config: str) -> move.Plan:
    return move.plan(project(tmp_path, config, remote=False).root)


def test_the_name_moves_at_answer_and_every_other_byte_is_kept(tmp_path: Path) -> None:
    found = _plan(tmp_path, BEFORE)
    assert (found.action, found.text) == (move.MOVE, AFTER)


def test_the_report_says_what_the_move_brings_and_how_to_undo_it(tmp_path: Path) -> None:
    said = "\n".join(_plan(tmp_path, BEFORE).says)
    for part in (
        "level answer",
        "rest on the reviewer the project chose",
        "once in each clone",
        "declares that it reads COR-072",
        "The level land",
        "To lower the level",
        "To withdraw the delegate",
    ):
        assert part in said


def test_the_report_warns_of_a_definition_that_does_not_take_the_role(tmp_path: Path) -> None:
    said = "\n".join(_plan(tmp_path, BEFORE.replace("keeper", "judge")).says)
    assert "does not declare that it reads COR-072" in said


def test_a_friction_key_that_held_the_name_alone_goes_with_it(tmp_path: Path) -> None:
    found = _plan(tmp_path, "name: x\nfriction:\n  delegate: keeper\n")
    assert found.text == (
        "name: x\ndelegation:\n  level: answer\n  declaration:\n    delegate: keeper\n"
    )


def test_a_block_that_names_no_delegate_takes_the_name_and_keeps_its_level(
    tmp_path: Path,
) -> None:
    found = _plan(
        tmp_path,
        "delegation:\n  level: ask  # for now\nfriction:\n  delegate: keeper\n  mode: warning\n",
    )
    assert found.action == move.MOVE
    assert found.text == (
        "delegation:\n  level: ask  # for now\n  declaration:\n    delegate: keeper\n"
        "friction:\n  mode: warning\n"
    )


def test_the_same_name_in_both_places_leaves_only_the_setting_s(tmp_path: Path) -> None:
    setting = "delegation:\n  declaration: {delegate: keeper}\n"
    found = _plan(tmp_path, f"{setting}friction:\n  delegate: keeper\n")
    assert (found.action, found.text) == (move.REMOVE, setting)


def test_two_names_change_nothing_and_say_that_nobody_decides(tmp_path: Path) -> None:
    found = _plan(
        tmp_path,
        "delegation: {declaration: {delegate: judge}}\nfriction: {delegate: keeper}\n",
    )
    assert (found.action, found.text) == (move.TWO_NAMES, None)
    assert "nobody decides" in found.says[0]


@pytest.mark.parametrize(
    "config",
    [
        "friction:\n  delegate: keeper  # named by Ann\n  mode: warning\n",
        "friction:\n  delegate: The Keeper\n",
        "friction:\n  delegate: [keeper]\n",
        "friction:\r\n  delegate: keeper\r\n  mode: warning\r\n",
        "delegation: {level: high}\nfriction: {delegate: keeper}\n",
        "delegaton: {level: ask}\nfriction: {delegate: keeper}\n",
        "friction: {delegate: keeper\n",
    ],
)
def test_what_no_exact_edit_fits_is_left_for_a_person(tmp_path: Path, config: str) -> None:
    found = _plan(tmp_path, config)
    assert (found.action, found.text) == (move.BY_HAND, None)
    assert "delegation.declaration.delegate" in "\n".join(found.says)


#: The name beside another key, in YAML's explicit form, whose lines no exact edit takes out.
EXPLICIT = "friction:\n  ? delegate\n  : keeper\n  mode: enforcing\n"
SETTING = "delegation:\n  declaration: {delegate: keeper}\n"


@pytest.mark.parametrize(
    "config",
    [
        pytest.param(EXPLICIT, id="explicit-key-first"),
        pytest.param(
            "friction:\n  mode: enforcing\n  ? delegate\n  : keeper\n", id="explicit-key-last"
        ),
        pytest.param(
            "base: &shared\n  delegate: keeper\n  mode: enforcing\nfriction: *shared\n",
            id="the-block-is-an-alias",
        ),
        pytest.param(
            "base: &shared {delegate: keeper}\nfriction:\n  <<: *shared\n  mode: enforcing\n",
            id="the-name-comes-through-a-merge-key",
        ),
        pytest.param(
            "friction: &shared\n  delegate: keeper\nother: *shared\n",
            id="another-key-shares-the-block",
        ),
    ],
)
def test_a_move_that_would_change_another_setting_is_left_for_a_person(
    tmp_path: Path, config: str
) -> None:
    found = _plan(tmp_path, config)
    assert (found.action, found.text) == (move.BY_HAND, None)
    assert "Move 'keeper' by hand from `friction.delegate`" in found.says[1]


def test_a_name_the_setting_holds_already_is_left_for_a_person_to_remove(tmp_path: Path) -> None:
    found = _plan(tmp_path, SETTING + EXPLICIT)
    assert (found.action, found.text) == (move.BY_HAND, None)
    assert "Remove `friction.delegate` by hand" in found.says[1]


def test_a_name_in_the_explicit_form_goes_with_the_block_it_held_alone(tmp_path: Path) -> None:
    found = _plan(tmp_path, f"{SETTING}friction:\n  ? delegate\n  : keeper\nname: x\n")
    assert (found.action, found.text) == (move.REMOVE, f"{SETTING}name: x\n")


@pytest.mark.parametrize("config", [None, "", "name: x\n", "friction: {mode: warning}\n", AFTER])
def test_with_no_name_in_the_old_place_there_is_nothing_to_move(
    tmp_path: Path, config: str | None
) -> None:
    found = move.plan(project(tmp_path, config, remote=False).root)
    assert (found.action, found.text) == (move.NOTHING, None)


# --- the migration ---------------------------------------------------------------------


def _migrate(repo: GitRepo) -> str:
    done = subprocess.run(
        [BASH, str(MIGRATION)],
        cwd=repo.root,
        env={**os.environ, "ROOT": str(repo.root)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


@pytest.mark.usefixtures("pkit_on_path")
def test_the_migration_writes_the_plan_once(tmp_path: Path) -> None:
    repo = project(tmp_path, BEFORE, remote=False)
    path = repo.root / CONFIG
    path.chmod(0o640)
    said = _migrate(repo)
    assert "[ok] The delegate 'keeper' moved" in said
    assert path.read_text(encoding="utf-8") == AFTER
    assert path.stat().st_mode & 0o777 == 0o640
    assert "[skip]" in _migrate(repo)
    assert path.read_text(encoding="utf-8") == AFTER


@pytest.mark.usefixtures("pkit_on_path")
def test_the_migration_leaves_two_names_and_says_so(tmp_path: Path) -> None:
    config = "delegation: {declaration: {delegate: judge}}\nfriction: {delegate: keeper}\n"
    repo = project(tmp_path, config, remote=False)
    assert "[warn]" in _migrate(repo)
    assert (repo.root / CONFIG).read_text(encoding="utf-8") == config


@pytest.mark.usefixtures("pkit_on_path")
def test_the_migration_keeps_a_setting_beside_a_name_it_cannot_take_out(tmp_path: Path) -> None:
    repo = project(tmp_path, EXPLICIT, remote=False)
    said = _migrate(repo)
    assert "[warn]" in said
    assert "Move 'keeper' by hand from `friction.delegate`" in said
    assert (repo.root / CONFIG).read_text(encoding="utf-8") == EXPLICIT


def test_with_no_plan_to_read_the_migration_warns_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = project(tmp_path, BEFORE, remote=False)
    broken = tmp_path / "bin"
    broken.mkdir()
    (broken / "pkit").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (broken / "pkit").chmod(0o755)
    monkeypatch.setenv("PATH", f"{broken}{os.pathsep}{os.environ['PATH']}")
    assert "[warn]" in _migrate(repo)
    assert (repo.root / CONFIG).read_text(encoding="utf-8") == BEFORE
