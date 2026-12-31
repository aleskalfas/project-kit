"""project-management: the agent keeps its slots full, within its clone's pace (#3462).

DEC-082 decides how many runs the project-manager agent keeps going at once. The pm skill's
work loop says how, and the storyboard walks it. The commands do the counting, so the tests
act the storyboard's scenarios through the commands: what a scenario quotes is what a
command prints when run as the scenario has it.

- **a worker,** Scenario 16: two reviews fill its slots, its directing seat lowers its pace
  while they run, a third review waits for a slot, and starts once one frees
- **a session with no seat,** Scenario 17: the ceiling, and a session no command can tell
- **the loop's own answers:** the exits it acts on are the commands', and the free slots go
  first to the work in flight
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from tests import pm_agent_texts as texts
from tests import pm_seats_world as world
from tests.fake_register import Backbone

if str(world.SCRIPTS) not in sys.path:
    sys.path.insert(0, str(world.SCRIPTS))

from _lib import agent_call, default_branch, instance_identity, register

SEATS = world.script("seats.py")
REVIEW = world.script("review-pr.py")

WORKER_SCENARIO = "## Scenario 16: A worker that keeps its slots full"
NO_SEAT_SCENARIO = "## Scenario 17: A session with no seat, and the person's word on its pace"
#: What the scenarios' configuration holds: no `subagents`, so the ceiling is 4.
CONFIG = "schema_version: 2\n"


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})
    monkeypatch.setattr(default_branch, "_warned", set())


class Session:
    """The agent's session in the clone ``root``, and what each command it runs prints."""

    def __init__(self, root: Path, repo: Any, git: Any, capsys: Any) -> None:
        self.root, self.repo, self.git, self.capsys = root, repo, git, capsys
        self.backbone = Backbone(found=True)

    def seats(self) -> str:
        """What `seats` prints."""
        self.capsys.readouterr()
        code = SEATS.list_seats(
            self.root,
            login="me",
            gh=self.repo,
            run=self.backbone,
            git=self.git,
            versions=world.VERSIONS,
        )
        assert code == 0
        return self.capsys.readouterr().out

    def review(self, issue: int, *, cap: int) -> tuple[Any, str]:
        """The entry of a review of three reviewers that `review-pr` starts, and what it
        prints of the slots."""
        self.capsys.readouterr()
        entered = agent_call.enter_review(
            self.root,
            f"the review of #{issue}",
            reviewers=3,
            cap=cap,
            helper=None,
            login="me",
            gh=self.repo,
            run=self.backbone,
            git=self.git,
            versions=world.VERSIONS,
        )
        return entered, self.capsys.readouterr().out.strip()


@pytest.fixture
def worker(tmp_path: Path, capsys: Any) -> tuple[Session, Path]:
    """The session of a worker's clone, and the clone of the planner that directs it."""
    planner, clone = world.clone_root(tmp_path, "planner"), world.clone_root(tmp_path, "worker-1")
    repo = world.seat_issues(
        planner=("me", instance_identity.ensure_clone_key(planner)),
        worker_1=("me", instance_identity.ensure_clone_key(clone)),
    )
    instance_identity.write_seat_hint(planner, "planner")
    instance_identity.write_seat_hint(clone, "worker-1")
    return Session(clone, repo, world.branch_git(world.DIRECTED, config=CONFIG), capsys), planner


def _quoted(scenario: str, said: str) -> str:
    """``said``, which the storyboard's ``scenario`` quotes as what a command prints."""
    assert f"`{said}`" in texts.section(texts.read(texts.STORYBOARD), scenario), said
    return said


# ---- Scenario 16: a worker ----------------------------------------------------------------


def test_a_worker_fills_its_slots_and_a_lowered_pace_stops_nothing(
    worker: tuple[Session, Path],
) -> None:
    session, planner = worker

    def quoted(said: str) -> str:
        return _quoted(WORKER_SCENARIO, said)

    listed = session.seats()
    assert quoted("pace 4, the ceiling") in listed
    assert quoted("slots: 0 of 4 slots taken, 4 free") in listed
    assert quoted("session: found") in listed

    first, _said = session.review(341, cap=4)
    second, said = session.review(342, cap=1)
    assert (first.slots, second.slots) == (3, 1)
    assert said == quoted(
        "slots: 1 at once, counted against pace 4, the ceiling "
        "(before it, 3 of 4 slots taken, 1 free)"
    )

    # The directing seat lowers the pace while both run: each keeps the slots it holds.
    assert world.set_pace(planner, session.repo, "2", git=session.git) == 0
    listed = session.seats()
    assert quoted("pace 2, set by the seat planner") in listed
    assert quoted("slots: 4 of 2 slots taken, 0 free") in listed
    assert (first.slots, second.slots) == (3, 1)

    # A third review waits for a slot, and takes the one that frees.
    with pytest.raises(agent_call.NotStarted) as waits:
        session.review(345, cap=4)
    assert waits.value.full
    assert str(waits.value) == quoted(
        "no slot is free at pace 2, set by the seat planner: 4 of 2 slots taken, 0 free"
    )
    first.leave()
    third, _said = session.review(345, cap=4)
    assert third.slots == 1
    second.leave()
    third.leave()
    assert register.count(register.folder_of(session.root), run=session.backbone).taken == 0


# ---- Scenario 17: a session with no seat ---------------------------------------------------


def test_a_session_with_no_seat_runs_at_the_ceiling_and_is_told_where_its_calls_are_not_found(
    tmp_path: Path, capsys: Any
) -> None:
    session = Session(
        world.clone_root(tmp_path, "clone"),
        world.seat_issues(),
        world.branch_git(None, config=CONFIG),
        capsys,
    )
    listed = session.seats()
    for said in ("ceiling: 4", "slots: 0 of 4 slots taken, 4 free"):
        assert _quoted(NO_SEAT_SCENARIO, said) in listed
    session.backbone.found = False
    assert _quoted(NO_SEAT_SCENARIO, "session: none found") in session.seats()
    # No command holds such a session, so the count is the agent's own.
    assert session.review(360, cap=4) == (None, "")


# ---- what the loop acts on -----------------------------------------------------------------


def test_the_loop_acts_on_the_exits_the_commands_give() -> None:
    slots = texts.flat(texts.section(texts.read(texts.LOOP), "## Your slots"))
    enter = world.script("enter-helper.py")
    assert f"Exit {enter.NOT_FREE} means that fewer slots are free than the share" in slots
    assert f"Exit {enter.NO_SESSION} means that nothing was entered" in slots
    assert f"`review-pr` exits {REVIEW.EXIT_NO_SLOT}" in slots


def test_the_free_slots_go_first_to_the_work_in_flight() -> None:
    """The order of DEC-082 point 4, which no command keeps for the agent."""
    slots = texts.section(texts.read(texts.LOOP), "## Your slots")
    order = [
        slots.index(f"**{first}")
        for first in (
            "What your work in flight waits for",
            "A Task a directive named",
            "A plan's reviewer",
            "New Tasks",
        )
    ]
    assert order == sorted(order)
