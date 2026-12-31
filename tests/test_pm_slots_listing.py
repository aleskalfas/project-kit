"""`seats` shows this clone's slots, what holds them, and whether a command found the
session it runs in (DEC-082 points 7, 8 and 10; ADR-100 point 9; ADR-106 point 1; #4107)."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import pm_seats_world as world
from tests.fake_register import Backbone, files
from tests.pm_state_issue_fakes import FakeRepo

if str(world.SCRIPTS) not in sys.path:
    sys.path.insert(0, str(world.SCRIPTS))

from _lib import default_branch, instance_identity, processes, register

OWN = os.getpid()
LISTING = world.script("seats.py")
#: Reads this clone's slots at a ceiling of 4, by the clone it is given.
List = Callable[..., tuple[int, str]]


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})


@pytest.fixture
def backbone() -> Backbone:
    return Backbone(found=True)


@pytest.fixture(params=["a clone with no seat", "a seat's clone", "no topology"])
def clone(request: pytest.FixtureRequest, tmp_path: Path) -> tuple[Path, FakeRepo, Any]:
    """A clone, its tracker and its default branch, whose ceiling is 4."""
    root = world.clone_root(tmp_path, "clone")
    key = instance_identity.ensure_clone_key(root)
    listed = None if request.param == "no topology" else world.DIRECTED
    if request.param == "a seat's clone":
        instance_identity.write_seat_hint(root, "planner")
        return (
            root,
            world.seat_issues(planner=("me", key)),
            world.branch_git(listed, config="subagents: 4\n"),
        )
    return root, world.seat_issues(), world.branch_git(listed, config="subagents: 4\n")


@pytest.fixture
def listing(clone: tuple[Path, FakeRepo, Any], backbone: Backbone, capsys: Any) -> List:
    root, repo, git = clone

    def run() -> tuple[int, str]:
        capsys.readouterr()
        code = LISTING.list_seats(
            root, login="me", gh=repo, run=backbone, git=git, versions=world.VERSIONS
        )
        return code, capsys.readouterr().out

    return run


def test_the_listing_says_the_slots_and_that_it_found_the_session(
    listing: List, clone: Any, backbone: Backbone
) -> None:
    folder = register.folder_of(clone[0])
    code, out = listing()
    assert code == 0 and "slots: 0 of 4 slots taken, 4 free" in out
    assert "session: found, so the commands hold the agent's calls to these slots." in out
    entered = register.enter_run(
        folder, "the review of #12", wanted=3, cap=None, pace=4, run=backbone
    )
    with entered.run:
        out = listing()[1]
        assert "slots: 3 of 4 slots taken, 1 free" in out
        assert "  the review of #12: 3 slots, entered 20" in out
        assert "hold:" not in out
    assert "slots: 0 of 4 slots taken" in listing()[1]


def test_a_hold_is_listed_apart_with_its_reason_and_its_way_out(
    listing: List, clone: Any, backbone: Backbone
) -> None:
    folder = register.folder_of(clone[0])
    entered = register.enter_run(
        folder, "the review of #12", wanted=1, cap=None, pace=4, run=backbone
    )
    os.close(entered.run.lock)
    backbone.states[OWN], backbone.boot = processes.CANNOT_TELL, "another boot"
    code, out = listing()
    assert code == 0 and "slots: 1 of 4 slots taken, 3 free" in out
    (entry,) = [name for name in files(folder) if name.startswith("run-") and "lock" not in name]
    hold = out[out.index("  hold: ") :]
    assert str(folder / entry) in hold
    assert f"the command, process {OWN}: p:{OWN} cannot-tell; it was entered in another" in hold
    assert "way out: a later count that can tell, or a person" in hold
    backbone.states[OWN] = processes.ENDED
    assert "slots: 0 of 4 slots taken" in listing()[1], "a count removes what has ended"


def test_where_no_session_is_found_the_agent_is_told_to_keep_its_own_count(
    listing: List, backbone: Backbone
) -> None:
    backbone.found = False
    declared = listing()[1]
    assert "session: none found (no session runs this command), so no command holds" in declared
    backbone.adapter = None
    undeclared = listing()[1]
    assert "session: none can be looked for (no session runs this command)" in undeclared
    assert all("keeps its own count" in out for out in (declared, undeclared))


def test_a_session_with_no_name_says_what_ends_a_helpers_entry(
    listing: List, backbone: Backbone
) -> None:
    backbone.process, backbone.process_why = None, "the command does not descend from it"
    out = listing()[1]
    assert "session: found" in out and "stands until its lead ends it" in out


def test_a_register_that_cannot_be_read_is_said(listing: List, clone: Any, tmp_path: Path) -> None:
    lock = register.folder_of(clone[0]) / "register-lock.json"
    lock.symlink_to(tmp_path / "elsewhere")
    code, out = listing()
    assert code == 3 and str(lock) in out and "session: found" in out
    assert not (tmp_path / "elsewhere").exists()


def test_a_clone_whose_seat_is_not_confirmed_has_no_slot_free(
    tmp_path: Path, backbone: Backbone, capsys: Any
) -> None:
    root = world.clone_root(tmp_path, "clone")
    instance_identity.ensure_clone_key(root)
    instance_identity.write_seat_hint(root, "planner")
    LISTING.list_seats(
        root,
        login="me",
        gh=world.seat_issues(),
        run=backbone,
        git=world.branch_git(world.DIRECTED, config="subagents: 4\n"),
        versions=world.VERSIONS,
    )
    assert "slots: 0 slots taken, and none free until this" in capsys.readouterr().out
