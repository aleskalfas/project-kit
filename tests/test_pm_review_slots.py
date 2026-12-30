"""`review-pr` holds the agent's calls to the clone's slots, and leaves a person's run alone
(DEC-082 point 7; ADR-100 points 5 to 9; ADR-125 point 1; #4107).

Each run is `review-pr`'s own, from its arguments to the run command it starts for each
reviewer. That command is a `pkit` of the test's on PATH, which holds the lock it is
passed and waits until the test lets it go. The backbone's answers on processes and on the
default branch are the test's too (`tests/fake_register.py`)."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import test_pm_review_pr as reviews
from tests.fake_register import Backbone, files

if str(reviews.SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(reviews.SCRIPTS_DIR))

from _lib import agent_call, backbone, processes, register, waits_key

REVIEWERS = ("pm-reviewer", "docs-reviewer", "code-reviewer")

#: The run command of one reviewer: it says it started and with what, holds the lock it
#: was passed as the real one does, and answers once the test's `go` is there.
RUN_COMMAND = """
import json, os, sys, time
from pathlib import Path
from project_kit import run_lock
where = Path(os.environ["REVIEW_RUNS"])
argv, name = sys.argv[1:], sys.argv[-1]
sys.stdin.read()
if "--lock" in argv:
    run_lock.hold(int(argv[argv.index("--lock") + 1]))
(where / f"started-{name}").write_text(json.dumps(argv))
deadline = time.monotonic() + 30
while not (where / "go").exists() and time.monotonic() < deadline:
    time.sleep(0.02)
print(json.dumps({
    "schema_version": 1, "agent": name, "runner": "r", "ending": "finished", "exit_code": 0,
    "output": f"Reviewer agent (local, {name}): APPROVED\\n", "diagnostics": "", "reason": "",
    "refused_calls": [], "confined": False, "commit": None, "check": None, "files": None,
    "excluded": [],
}))
"""


@pytest.fixture(scope="module")
def rpr() -> Any:
    spec = importlib.util.spec_from_file_location("pm_review_pr_slots", reviews.SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_review_pr_slots"] = module
    spec.loader.exec_module(module)
    return module


class Clone:
    """A clone a review runs in: the review, its reviewers' run commands and its register."""

    def __init__(self, rpr: Any, where: Path, answers: Backbone, runs: Path) -> None:
        self.rpr = rpr
        self.answers = answers
        self.folder = register.folder_of(where / ".pkit/capabilities/project-management")
        self.runs = runs
        self.root = where

    def review(self, *argv: str) -> Any:
        """A review whose reviewers answer at once."""
        (self.runs / "go").touch()
        return self.rpr.review(["147", "--no-native", *argv])

    def started(self) -> dict[str, list[str]]:
        """Each reviewer whose run command started, with what it was passed."""
        found = sorted(self.runs.glob("started-*"))
        return {p.name.removeprefix("started-"): json.loads(p.read_text()) for p in found}

    def count(self) -> Any:
        return register.count(self.folder, run=self.answers)

    def until(self, holds: Callable[[], bool]) -> None:
        deadline = time.monotonic() + 20
        while not holds():
            assert time.monotonic() < deadline, "the review did not get there"
            time.sleep(0.02)


@pytest.fixture
def clone(rpr: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Clone:
    """The agent's call in a clone with no seat, at a ceiling of 2."""
    invoke = rpr._invoke_agent
    resolution = rpr.Resolution(required_local=REVIEWERS)
    root = tmp_path / "clone"
    reviews._wire_main(rpr, monkeypatch, root, resolution=resolution, invoked=[])
    monkeypatch.setattr(rpr, "_invoke_agent", invoke)
    held = waits_key.Held({"subagents": 2}, "origin/main at c0ffee")
    monkeypatch.setattr(waits_key, "held_config", lambda *_a, **_k: held)
    answers = Backbone(found=True)
    monkeypatch.setattr(backbone, "_run", answers)
    runs, bin_dir = tmp_path / "runs", tmp_path / "bin"
    runs.mkdir()
    bin_dir.mkdir()
    pkit = bin_dir / "pkit"
    pkit.write_text(f"#!{sys.executable}\n{RUN_COMMAND}", encoding="utf-8")
    pkit.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("REVIEW_RUNS", str(runs))
    return Clone(rpr, root, answers, runs)


pytestmark = pytest.mark.process(
    "each reviewer's run command is a process that is named and inherits the entry's lock"
)


def test_the_agents_review_runs_within_the_free_slots_and_is_entered_while_it_runs(
    clone: Clone, capsys: Any
) -> None:
    ended: list[Any] = []
    review = threading.Thread(target=lambda: ended.append(clone.rpr.review(["147", "--no-native"])))
    review.start()
    try:
        clone.until(lambda: len(clone.started()) == 2)
        clone.until(lambda: len(_entry(clone)["parts"]) == 2)
        counted = clone.count()
        assert (counted.taken, len(counted.standings), counted.holds) == (2, 1, ())
        assert len(clone.started()) == 2, "the third reviewer waits for a slot"
        # The run's lock tells of it where no process can be read.
        clone.answers.all_nameless = True
        for pid in [p["pid"] for p in (_entry(clone)["command"], *_entry(clone)["parts"])]:
            clone.answers.states[pid] = processes.CANNOT_TELL
        assert (clone.count().taken, clone.count().holds) == (2, ())
        with pytest.raises(agent_call.NotStarted):
            _enter(clone, reviewers=1)
    finally:
        (clone.runs / "go").touch()
        review.join()
    assert ended[0].exit_code == 0 and sorted(ended[0].posted) == sorted(REVIEWERS)
    assert all("--lock" in argv for argv in clone.started().values())
    assert files(clone.folder) == []
    said = capsys.readouterr().out
    assert "slots: 2 at once, counted against pace 2, the ceiling (before it, 0 of 2 slots" in said


def _entry(clone: Clone) -> dict[str, Any]:
    found = [p for p in clone.folder.glob("run-*.json") if "lock" not in p.name]
    return json.loads(found[0].read_text()) if found else {"parts": []}


def _enter(clone: Clone, reviewers: int, helper: str | None = None) -> Any:
    return agent_call.enter_review(
        clone.folder.parents[1],
        "another review",
        reviewers=reviewers,
        cap=None,
        helper=helper,
        login="dev",
        gh=lambda *_a, **_k: pytest.fail("a clone with no seat reads no tracker"),
    )


@pytest.mark.parametrize("adapter", ["a-harness", None])
def test_a_persons_review_is_entered_nowhere_and_refused_nothing(
    clone: Clone, adapter: str | None, capsys: Any
) -> None:
    """At a terminal, where no session runs the command, and in a project whose adapter
    does not say how one is found."""
    with _enter(clone, reviewers=2):
        clone.answers.found, clone.answers.adapter = False, adapter
        there = files(clone.folder)
        capsys.readouterr()
        assert clone.review().exit_code == 0
        assert files(clone.folder) == there
        assert sorted(clone.started()) == sorted(REVIEWERS)
        assert not any("--lock" in argv for argv in clone.started().values())
        assert "slots:" not in capsys.readouterr().out


def test_a_review_past_the_pace_starts_no_reviewer_and_says_so(clone: Clone, capsys: Any) -> None:
    with _enter(clone, reviewers=2):
        run = clone.review()
    assert (run.exit_code, clone.started()) == (clone.rpr.EXIT_NO_SLOT, {})
    said = capsys.readouterr()
    for name in REVIEWERS:
        assert f"[{name}] not run — no slot is free at pace 2, the ceiling: 2 of 2" in said.err


def test_the_cap_passed_holds_a_review_below_the_free_slots(clone: Clone, capsys: Any) -> None:
    assert clone.review("--parallel", "1").exit_code == 0
    assert "slots: 1 at once" in capsys.readouterr().out


def test_a_helpers_review_runs_within_its_share(clone: Clone, capsys: Any) -> None:
    """The share stands whole, so at a full pace the helper's review still runs, one
    reviewer at a time at a share of one."""
    helper, _ = register.enter_helper(
        clone.folder,
        "a review",
        share=1,
        pace=2,
        session=processes.session(run=clone.answers),
        run=clone.answers,
    )
    with _enter(clone, reviewers=1):
        assert clone.review("--helper", helper.name).exit_code == 0
        assert f"slots: 1 at once, within the share of {helper.name}" in capsys.readouterr().out
        with _enter(clone, reviewers=1, helper=helper.name):
            assert clone.review("--helper", helper.name).exit_code == clone.rpr.EXIT_NO_SLOT
            assert f"in the share of {helper.name}, 1 slot, all held" in capsys.readouterr().err
        assert register.end_helper(clone.folder, helper.name)
        assert clone.review("--helper", helper.name).exit_code == 0
        said = capsys.readouterr().out
        assert "counted against pace 2" in said and f"No live entry stands as {helper.name}" in said


def test_a_hold_is_listed_whether_or_not_a_slot_is_free(clone: Clone, capsys: Any) -> None:
    entered = _enter(clone, reviewers=1)
    os.close(entered.lock)
    clone.answers.states[os.getpid()] = processes.CANNOT_TELL
    clone.answers.boot = "another boot"
    capsys.readouterr()
    assert clone.review("--dry-run").exit_code == 0
    assert "hold:" not in capsys.readouterr().err, "a dry run counts nothing"
    clone.answers.nameless.add(os.getpid())
    with _enter(clone, reviewers=1):
        listed = capsys.readouterr().err
        assert "hold: another review: 1 slot, entered 20" in listed
        assert f"process {os.getpid()}" in listed and "way out:" in listed
    assert clone.review().exit_code == 0
    assert "hold: another review: 1 slot" in capsys.readouterr().err


def test_two_reviews_started_together_at_a_pace_of_one_start_one(
    clone: Clone, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = waits_key.Held({"subagents": "off"}, "origin/main at c0ffee")
    monkeypatch.setattr(waits_key, "held_config", lambda *_a, **_k: held)
    entered: list[Any] = []
    refused: list[Any] = []
    together = threading.Barrier(2)

    def one() -> None:
        together.wait()
        try:
            entered.append(_enter(clone, reviewers=3))
        except agent_call.NotStarted as why:
            refused.append(why)

    threads = [threading.Thread(target=one) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert (len(entered), len(refused)) == (1, 1)
    assert entered[0].slots == 1 and refused[0].full
    entered[0].leave()


def test_a_register_that_cannot_be_read_lets_no_reviewer_start(
    clone: Clone, tmp_path: Path, capsys: Any
) -> None:
    clone.folder.symlink_to(tmp_path)
    run = clone.review()
    assert (run.exit_code, clone.started()) == (2, {})
    assert "the register of this clone's runs cannot be read" in run.reason
    assert str(clone.folder) in capsys.readouterr().err


def test_a_name_no_helper_was_given_is_a_usage_error(clone: Clone) -> None:
    with pytest.raises(SystemExit) as stopped:
        clone.review("--helper", "../clone")
    assert stopped.value.code == 2
