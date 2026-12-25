"""The ceiling, and a seat's pace on its state issue (DEC-082 points 1, 6 and 8, DEC-083).

`set-pace` sets or clears a seat's pace, as the seat that directs it or as a person,
and `seats` shows the pace each seat runs at and where it comes from. The tests write
through the one and read through the other, so each runs the events, the fold and the
ceiling's reading together. `clone_pace.read` gives any command the pace that binds in
its clone. GitHub is the in-memory fake of the state-issue tests, and the backbone's
reading of the default branch and git are the seats tests' fakes, with a project
configuration added.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests import test_pm_seats as seats
from tests.test_pm_seats import (
    SEATS,
    VERSIONS,
    FakeRepo,
    _backbone,
    _claim,
    _repo,
    _script,
    audit_log,
    default_branch,
    instance_identity,
    si,
)

SET = _script("set-pace.py")
Identity, instance_claims, pace = SET.Identity, SET.instance_claims, SET.pace


CONFIG_REL = ".pkit/capabilities/project-management/project/config.yaml"
WORKER = 12
#: The seats, with worker-1 directed by the planner's seat.
DIRECTED = [dict(seat) for seat in SEATS]
DIRECTED[1]["directed_by"] = "planner"

ME = Identity(github_login="me", email=None, kind="user")
#: The bot's account an App installation's token acts as.
APP = "robot[bot]"
ROBOT = Identity(github_login=APP, email=None, kind="bot")
UNTOLD = Identity(github_login=None, email=None, unresolved_cause="it timed out", cause="timeout")


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})
    monkeypatch.setattr(default_branch, "_warned", set())


def _root(tmp_path: Path, name: str) -> Path:
    path = tmp_path / name / ".pkit" / "capabilities" / "project-management"
    (path / "project").mkdir(parents=True)
    return path


@pytest.fixture
def lead(tmp_path: Path) -> Path:
    """The clone that took the planner's seat, which directs worker-1."""
    root = _root(tmp_path, "lead")
    instance_identity.ensure_clone_key(root)
    instance_identity.write_seat_hint(root, "planner")
    return root


@pytest.fixture
def desk(tmp_path: Path) -> Path:
    """A person's clone, which holds no seat and has no key."""
    return _root(tmp_path, "desk")


@pytest.fixture
def repo(lead: Path) -> FakeRepo:
    key = instance_identity.read_clone_key(lead)
    assert key is not None
    return _repo(planner=("me", key))


def _git(
    config: str | None = None,
    listed: list[dict] | None = DIRECTED,
    members: tuple[str, ...] = ("me", "you", APP),
    extra: dict[str, Any] | None = None,
) -> Any:
    """The seats tests' git, with the project configuration ``config`` on the default
    branch, None for none."""
    held = seats._git(listed, members, extra)

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        if CONFIG_REL not in args[-1]:
            return held(args)
        if args[0] == "ls-tree":
            found = "" if config is None else f"{CONFIG_REL}\0"
            return subprocess.CompletedProcess(args, 0, found, "")
        return subprocess.CompletedProcess(args, 0, config or "", "")

    return run


def _set(root: Path, repo: FakeRepo, value: str | None = None, **kw: Any) -> int:
    """Set worker-1's pace to ``value``, or clear it, from the clone ``root``."""
    asked, problem = SET.asked_for(
        value,
        clear=kw.pop("clear", False),
        clear_directing=kw.pop("clear_directing", False),
        person=kw.pop("person", False),
    )
    assert asked is not None, problem
    kw.setdefault("invoker", ME)
    kw.setdefault("yes", True)
    kw.setdefault("git", _git())
    return SET.set_pace(
        root,
        name=kw.pop("name", "worker-1"),
        asked=asked,
        gh=repo,
        run=_backbone(),
        versions=VERSIONS,
        **kw,
    )


def _event(repo: FakeRepo, author: str, **fields: Any) -> dict[str, Any]:
    """A pace's event on worker-1's state issue, as a hand or another version wrote it."""
    name = si.PACE if "value" in fields else si.PACE_CLEAR
    ev = audit_log.event(name, key="worker-1", **fields)
    return repo.post(WORKER, audit_log.build(ev, versions=VERSIONS), author=author)


class Listed:
    """What `seats` printed, run from the clone ``root``."""

    def __init__(self, capsys: Any, root: Path, repo: FakeRepo, git: Any = None) -> None:
        capsys.readouterr()
        self.code = seats.LIST.list_seats(
            root, login="me", gh=repo, run=_backbone(), git=git or _git(), versions=VERSIONS
        )
        said = capsys.readouterr()
        self.out, self.err = said.out, said.err

    def pace(self, name: str = "worker-1") -> str:
        """The seat's pace and where it comes from, as its line shows it, or empty where
        the line shows none."""
        line = next(row for row in self.out.splitlines() if f". {name} (" in row)
        parts = line.removesuffix("  ← this clone").split("; ")
        return next((part for part in parts if part.startswith("pace ")), "")

    def ceiling(self) -> str:
        """The line that says the ceiling, or empty where none does."""
        lines = self.out.splitlines()
        return next((row for row in lines if row.startswith("ceiling: ")), "")


# ---- the ceiling (DEC-082 points 1 and 8) --------------------------------------------


@pytest.mark.parametrize(
    ("config", "shown"),
    [
        pytest.param(None, "4", id="no-configuration"),
        pytest.param("schema_version: 2\n", "4", id="absent"),
        pytest.param("subagents: 2\n", "2", id="a-number"),
        pytest.param("subagents: off\n", "off", id="off"),
        pytest.param("subagents: max\n", "max", id="max"),
    ],
)
def test_a_seat_with_no_setting_runs_at_the_ceiling_the_default_branch_holds(
    lead: Path, repo: FakeRepo, capsys: Any, config: str | None, shown: str
) -> None:
    # The working tree's own value never counts (DEC-082 point 1).
    (lead / "project" / "config.yaml").write_text("subagents: 9\n", encoding="utf-8")
    listed = Listed(capsys, lead, repo, _git(config))
    assert listed.code == 0
    assert listed.pace() == f"pace {shown}, the ceiling"
    assert listed.ceiling().startswith(f"ceiling: {shown} (")
    assert "holds no seat" not in listed.out


@pytest.mark.parametrize("value", ["0", "-1", "many", "'2'", "true", "", "[2]"])
def test_a_ceiling_that_does_not_read_gives_a_pace_of_one_and_says_why(
    lead: Path, repo: FakeRepo, capsys: Any, value: str
) -> None:
    listed = Listed(capsys, lead, repo, _git(f"subagents: {value}\n"))
    assert listed.pace() == "pace 1, the ceiling"
    assert "`subagents` does not read at origin/main at c0ffee" in listed.err


def test_a_configuration_that_does_not_parse_gives_a_pace_of_one(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    listed = Listed(capsys, lead, repo, _git("subagents: [\n"))
    assert listed.pace() == "pace 1, the ceiling"
    assert "does not parse" in listed.err


def test_a_clone_with_no_seat_runs_at_the_ceiling(desk: Path, repo: FakeRepo, capsys: Any) -> None:
    for git in (_git("subagents: 3\n"), _git("subagents: 3\n", listed=None)):
        listed = Listed(capsys, desk, repo, git)
        assert listed.code == 0
        assert listed.ceiling().startswith("ceiling: 3 (")
        assert listed.ceiling().endswith("This clone holds no seat, so it runs at the ceiling")


def test_a_clone_whose_seat_is_not_confirmed_is_told_that_nothing_new_starts(
    lead: Path, capsys: Any
) -> None:
    listed = Listed(capsys, lead, _repo(planner=("you", "k7")))
    assert "holds no seat" not in listed.out
    assert "nothing new starts here until the seat is confirmed" in listed.err


# ---- the settings that count (DEC-082 point 6) ---------------------------------------

#: One act: who, and the arguments of its run.
PERSON_CLEARS = ("person", {"clear": True})
PERSON_CLEARS_DIRECTING = ("person", {"clear_directing": True})
SEAT_CLEARS = ("seat", {"clear": True})


def _person(value: str) -> tuple[str, dict[str, Any]]:
    return "person", {"value": value}


def _seat(value: str) -> tuple[str, dict[str, Any]]:
    return "seat", {"value": value}


@pytest.mark.parametrize(
    ("acts", "shown"),
    [
        pytest.param([_person("2")], "2, set by a person", id="a-persons-stands"),
        pytest.param([_seat("3")], "3, set by the seat planner", id="the-directing-seats"),
        pytest.param([_seat("off")], "off, set by the seat planner", id="off"),
        pytest.param(
            [_person("3"), _seat("2")], "2, set by the seat planner", id="a-seat-lowers-below-it"
        ),
        pytest.param([_seat("1"), _person("3")], "3, set by a person", id="a-persons-voids-lower"),
        pytest.param(
            [_seat("1"), _person("3"), _seat("2")],
            "2, set by the seat planner",
            id="a-later-setting-lowers-again",
        ),
        pytest.param([_person("2"), _person("3")], "3, set by a person", id="a-person-sets-anew"),
        pytest.param([_person("2"), PERSON_CLEARS], "4, the ceiling", id="a-person-clears-theirs"),
        pytest.param(
            [_seat("1"), _person("3"), PERSON_CLEARS], "4, the ceiling", id="the-voided-stays-void"
        ),
        pytest.param(
            [_person("3"), _seat("2"), PERSON_CLEARS],
            "2, set by the seat planner",
            id="a-clear-of-theirs-leaves-a-later-seats",
        ),
        pytest.param(
            [_seat("2"), PERSON_CLEARS_DIRECTING], "4, the ceiling", id="a-person-clears-the-seats"
        ),
        pytest.param(
            [_person("3"), _seat("2"), PERSON_CLEARS_DIRECTING],
            "3, set by a person",
            id="that-clear-leaves-the-persons",
        ),
        pytest.param([_seat("2"), SEAT_CLEARS], "4, the ceiling", id="a-seat-clears-its-own"),
        pytest.param(
            [_person("3"), _seat("2"), SEAT_CLEARS],
            "3, set by a person",
            id="a-seats-clear-leaves-the-persons",
        ),
    ],
)
def test_the_lowest_setting_that_counts_binds(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any, acts: list, shown: str
) -> None:
    before = len(repo.bodies(WORKER))
    for who, run in acts:
        assert _set(desk if who == "person" else lead, repo, **run) == 0
    assert Listed(capsys, lead, repo).pace() == f"pace {shown}"
    # Each setting or clear adds one comment to the seat's log.
    assert len(repo.bodies(WORKER)) == before + len(acts)


def test_a_lowered_ceiling_binds_at_the_next_read(lead: Path, repo: FakeRepo, capsys: Any) -> None:
    assert _set(lead, repo, "3") == 0
    assert Listed(capsys, lead, repo, _git("subagents: 2\n")).pace() == "pace 2, the ceiling"
    assert Listed(capsys, lead, repo, _git("subagents: max\n")).pace() == (
        "pace 3, set by the seat planner"
    )


def test_a_directing_seat_no_longer_named_stops_counting(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(lead, repo, "2") == 0
    assert Listed(capsys, lead, repo, _git(listed=SEATS)).pace() == "pace 4, the ceiling"
    assert Listed(capsys, lead, repo).pace() == "pace 2, set by the seat planner"


def test_a_setting_from_any_other_seat_counts_for_nothing(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(lead, repo, "3") == 0
    _event(repo, "you", value="1", setter="directing-seat", seat="tester", clone="k9")
    assert Listed(capsys, lead, repo).pace() == "pace 3, set by the seat planner"


def test_a_release_of_either_seat_leaves_the_settings(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    _claim(repo, WORKER, "worker-1", ("you", "k7"))
    assert _set(desk, repo, "3") == 0
    assert _set(lead, repo, "2") == 0
    for name in ("worker-1", "planner"):
        assert (
            seats.RELEASE.release_by_force(
                desk,
                name=name,
                reason="its session died",
                login="me",
                gh=repo,
                yes=True,
                run=_backbone(),
                git=_git(),
                versions=VERSIONS,
            )
            == 0
        )
    listed = Listed(capsys, desk, repo)
    assert "#12: free; pace 2, set by the seat planner" in listed.out


def test_a_setting_that_does_not_read_counts_for_nothing_and_is_named(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(desk, repo, "3") == 0
    _event(repo, "me", value="zero", setter="person")
    listed = Listed(capsys, lead, repo)
    assert listed.pace() == "pace 3, set by a person"
    assert "a pace set by a person on the state issue of the seat worker-1 does not read" in (
        listed.err
    )
    assert _set(desk, repo, "3") == 0  # a later setting takes its place
    assert "does not read" not in Listed(capsys, lead, repo).err


# ---- a person's setting needs a user's account (DEC-083 point 1) -----------------------


def test_a_persons_act_from_a_bots_account_voids_and_clears_nothing(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(lead, repo, "2") == 0
    _event(repo, APP, value="4", setter="person")
    _event(repo, APP, whose="directing-seat", setter="person")
    assert Listed(capsys, lead, repo).pace() == "pace 2, set by the seat planner"


def test_a_persons_act_from_an_account_of_a_kind_unknown_leaves_the_read_incomplete(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    comment = _event(repo, "me", value="4", setter="person")
    comment["user"]["type"] = "Mannequin"
    listed = Listed(capsys, lead, repo)
    assert listed.code == 3
    assert f"a person deletes its comment {comment['id']}" in listed.out


def test_a_directing_seats_setting_counts_from_a_bots_account(lead: Path, capsys: Any) -> None:
    key = instance_identity.read_clone_key(lead)
    assert key is not None
    repo = _repo(planner=(APP, key))
    repo.author = APP
    assert _set(lead, repo, "2", invoker=ROBOT) == 0
    assert Listed(capsys, lead, repo).pace() == "pace 2, set by the seat planner"


# ---- the command that sets or clears a pace ---------------------------------------------


def test_each_setting_names_its_setter(lead: Path, desk: Path, repo: FakeRepo) -> None:
    """A person's from a clone with no key names none, and makes none (ADR-071 point 5)."""
    assert _set(lead, repo, "3") == 0
    assert _set(desk, repo, "2") == 0
    by_seat, by_person = (audit_log.parse(body) for body in repo.bodies(WORKER)[-2:])
    assert by_seat is not None and by_person is not None
    assert (by_seat.get("setter"), by_seat.get("seat"), by_seat.get("clone")) == (
        "directing-seat",
        "planner",
        instance_identity.read_clone_key(lead),
    )
    assert (by_person.get("setter"), by_person.get("clone")) == ("person", None)
    assert instance_identity.read_clone_key(desk) is None


def test_the_description_shows_the_pace(lead: Path, desk: Path, repo: FakeRepo) -> None:
    assert _set(desk, repo, "3") == 0
    assert _set(lead, repo, "2") == 0
    body = repo.issues[WORKER].body
    assert "`3`, set by a person" in body and "`2`, set by the seat `planner`" in body
    assert _set(desk, repo, clear=True) == 0
    assert "set by a person" not in repo.issues[WORKER].body


@pytest.mark.parametrize("value", ["5", "max"])
def test_a_value_past_the_ceiling_is_refused(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any, value: str
) -> None:
    for root in (lead, desk):
        assert _set(root, repo, value) == 1
        assert f"{value} is past the ceiling, 4" in capsys.readouterr().err
    assert repo.writes() == []


def test_a_directing_seats_value_past_a_persons_setting_is_refused(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(desk, repo, "2") == 0
    written = len(repo.writes())
    assert _set(lead, repo, "3") == 1
    assert "3 is past the person's setting that stands, 2" in capsys.readouterr().err
    assert len(repo.writes()) == written


def test_a_person_authorises_their_setting(desk: Path, repo: FakeRepo, capsys: Any) -> None:
    """Off a terminal with no --yes, it is refused, whatever the clone."""
    assert _set(desk, repo, "2", yes=False) == 1
    assert "is the person's to authorise" in capsys.readouterr().err
    assert repo.writes() == []


def test_the_directing_seats_clone_sets_as_that_seat_unless_a_person_asks(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(lead, repo, "2", yes=False) == 0
    assert _set(lead, repo, "3", person=True, yes=False) == 1
    assert _set(lead, repo, "3", person=True) == 0
    assert Listed(capsys, lead, repo).pace() == "pace 3, set by a person"


def test_a_clone_that_no_longer_holds_the_directing_seat_sets_nothing(
    lead: Path, capsys: Any
) -> None:
    repo = _repo(planner=("you", "k7"))
    assert _set(lead, repo, "2") == 1
    assert "this clone no longer holds the seat planner" in capsys.readouterr().err
    assert repo.writes() == []


def test_a_seat_that_directs_another_worker_sets_as_a_person_alone(
    lead: Path, repo: FakeRepo, capsys: Any
) -> None:
    """worker-2 names no directing seat, so the planner's clone sets it only on the
    person's word."""
    assert _set(lead, repo, "2", name="worker-2", yes=False) == 1
    assert "is the person's to authorise" in capsys.readouterr().err


def test_code_that_cannot_read_the_topology_in_full_uses_no_directing_seats_say(
    lead: Path, repo: FakeRepo
) -> None:
    assert _set(lead, repo, "2", git=_git(extra={"later_key": 1})) == 2
    assert repo.writes() == []


def test_what_would_change_nothing_posts_nothing(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(desk, repo, clear=True) == 0
    assert _set(lead, repo, clear=True) == 0
    assert repo.writes() == []
    assert _set(desk, repo, "2") == 0
    written = len(repo.writes())
    assert _set(desk, repo, "2") == 0
    assert "nothing was written" in capsys.readouterr().out
    assert len(repo.writes()) == written


def test_a_dry_run_writes_nothing(desk: Path, repo: FakeRepo, capsys: Any) -> None:
    assert _set(desk, repo, "2", yes=False, dry_run=True) == 0
    assert "sets: 2" in capsys.readouterr().out
    assert repo.writes() == []


def test_a_person_who_may_not_write_on_the_state_issue_is_refused(
    desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    stranger = Identity(github_login="stranger", email=None, kind="user")
    assert _set(desk, repo, "2", invoker=stranger) == 1
    assert "@stranger may not write on the seat's state issue" in capsys.readouterr().err
    assert repo.writes() == []


@pytest.mark.parametrize(
    ("name", "said"),
    [("nobody", "holds no seat named nobody"), ("old", "the seat old is retired")],
)
def test_no_pace_is_set_for_a_seat_that_runs_nothing(
    desk: Path, repo: FakeRepo, capsys: Any, name: str, said: str
) -> None:
    assert _set(desk, repo, "2", name=name) == 1
    assert said in capsys.readouterr().err


def test_a_read_or_a_post_that_fails_exits_3(desk: Path, repo: FakeRepo) -> None:
    repo.failing.add("view")
    assert _set(desk, repo, "2") == 3
    assert repo.writes() == []
    repo.failing.add("comment")
    assert _set(desk, repo, "2") == 3


@pytest.mark.parametrize("value", ["0", "-1", "many", "04", "+2", "1.5", "²"])
def test_a_value_that_is_no_pace_is_a_usage_error(value: str) -> None:
    asked, problem = SET.asked_for(value, clear=False, clear_directing=False, person=False)
    assert asked is None and "is no pace" in problem


# ---- a credential that names no user's account (DEC-083 point 2) ------------------------


def test_no_persons_setting_is_written_under_a_bots_account(
    desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    repo.author = APP
    assert _set(desk, repo, "2", invoker=ROBOT) == 1
    err = capsys.readouterr().err
    assert "from the clone of the seat planner, which directs worker-1" in err
    assert "a lower pace for every seat: `subagents`" in err
    assert "from a clone under the person's own account" in err
    assert repo.writes() == []


def test_the_refusal_names_only_the_ways_that_serve_what_was_asked(
    lead: Path, desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    """Clearing a person's setting, and raising past it, are a person's alone, and so is
    the pace of a seat that no seat directs."""
    assert _set(desk, repo, "2") == 0
    capsys.readouterr()
    a_persons_alone: list[dict[str, Any]] = [
        {"clear": True},
        {"value": "4"},
        {"value": "4", "name": "planner"},
    ]
    for kw in a_persons_alone:
        assert _set(desk, repo, invoker=ROBOT, **kw) == 1
        err = capsys.readouterr().err
        assert "which directs" not in err and "for every seat" not in err
        assert "from a clone under the person's own account" in err
    assert _set(desk, repo, invoker=ROBOT, clear_directing=True) == 1
    assert "`pkit pm set-pace worker-1 --clear`" in capsys.readouterr().err


def test_the_clone_of_the_directing_seat_is_told_to_run_as_it(lead: Path, capsys: Any) -> None:
    key = instance_identity.read_clone_key(lead)
    assert key is not None
    repo = _repo(planner=(APP, key))
    assert _set(lead, repo, "2", person=True, invoker=ROBOT) == 1
    assert "which directs worker-1 and which this clone holds" in capsys.readouterr().err


def test_an_unresolved_account_is_told_that_a_second_run_passes(
    desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    assert _set(desk, repo, "2", invoker=UNTOLD) == 1
    assert "A second run passes once GitHub answers with a user's account" in (
        capsys.readouterr().err
    )


def test_force_writes_it_and_says_that_it_counts_for_nothing(
    desk: Path, repo: FakeRepo, capsys: Any
) -> None:
    repo.author = APP
    assert _set(desk, repo, "2", invoker=ROBOT, force=True) == 0
    assert "counts for nothing: the seat worker-1 still runs at pace 4, the ceiling" in (
        capsys.readouterr().err
    )
    written = audit_log.parse(repo.bodies(WORKER)[-1])
    assert written is not None and written.get("forced") == "yes"
    assert "by force" in repo.bodies(WORKER)[-1]
    assert Listed(capsys, desk, repo).pace() == "pace 4, the ceiling"


# ---- the one function a command asks (DEC-082 points 7 and 8) ----------------------------


def _here(root: Path, repo: FakeRepo, git: Any = None) -> Any:
    return SET.clone_pace.read(
        root, gh=repo, login="me", run=_backbone(), git=git or _git(), versions=VERSIONS
    )


def test_a_command_gets_the_pace_of_its_clones_seat(
    lead: Path, desk: Path, tmp_path: Path, repo: FakeRepo
) -> None:
    worker = _root(tmp_path, "worker")
    _claim(repo, WORKER, "worker-1", ("me", instance_identity.ensure_clone_key(worker)))
    instance_identity.write_seat_hint(worker, "worker-1")
    assert _set(lead, repo, "2") == 0
    here = _here(worker, repo)
    assert (here.seat, here.pace.slots, here.said()) == (
        "worker-1",
        2,
        "pace 2, set by the seat planner",
    )
    assert _here(worker, repo, _git("subagents: off\n")).pace.slots == 1


def test_a_command_in_a_clone_with_no_seat_gets_the_ceiling(desk: Path, repo: FakeRepo) -> None:
    for git in (_git("subagents: max\n"), _git("subagents: max\n", listed=None)):
        here = _here(desk, repo, git)
        assert (here.seat, here.pace.slots, here.said()) == (None, None, "pace max, the ceiling")


def test_a_command_in_a_clone_whose_seat_is_not_confirmed_gets_no_pace(lead: Path) -> None:
    with pytest.raises(instance_claims.Unconfirmed):
        _here(lead, _repo(planner=("you", "k7")))


def test_a_pace_no_bound_holds_is_past_every_number() -> None:
    unbounded, one, off = (pace.of_text(t) for t in ("max", "1", "off"))
    assert unbounded is not None and one is not None and off is not None
    assert unbounded.past(one) and not one.past(unbounded) and not unbounded.past(unbounded)
    assert not one.past(off) and not off.past(one)
