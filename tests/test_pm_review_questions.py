"""`review-pr` asks its two questions only where the person's setting hands merges on
([project-management:DEC-109-merges-on-the-setting] points 1, 3 and 4).

The command runs whole on a small project that holds the setting, the backbone answers for
the change in this process, and only the reviewers' runs and the code host are stood in
for.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.delegation_project import LAND, project
from tests.in_process import load, route_pkit
from tests.test_pm_review_pr import _wire_main

(review_pr, backbone, two_answers) = load(
    "project-management", "review-pr.py", "backbone", "two_answers"
)

APPROVES = "Reviewer agent (local, {name}): APPROVED\n\nLooks right.\n\n"
COULD_NOT = "Reviewer agent (local, {name}): CHANGES_REQUESTED\n\nCould not review: no diff\n"

#: Settings that hand no merge on: none, one at answer, and one at land that names no
#: merge reviewer.
HANDS_NOTHING_ON = {
    "none": "name: a-project\n",
    "answer": LAND.replace("level: land", "level: answer"),
    "no-merge-reviewer": LAND.partition("    reviewers:")[0],
}


@dataclass
class _Reviewed:
    run: Any
    out: str
    err: str
    briefs: list[str] = field(default_factory=list)
    posted: list[str] = field(default_factory=list)


Review = Callable[..., _Reviewed]


@pytest.fixture
def review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Review:
    """A review of one change, in a project with the setting `setting`, each reviewer
    printing what `says` gives it."""
    invoke = review_pr._invoke_agent
    route_pkit(monkeypatch, backbone)

    def build(
        setting: str, says: Mapping[str, str], *, head: str = "", argv: tuple[str, ...] = ()
    ) -> _Reviewed:
        repo: GitRepo = project(tmp_path, setting)
        repo.checkout("work", create=True)
        changed = repo.commit("the change", {"src/app.py": "app = 2\n"})
        found = _Reviewed(None, "", "")
        _wire_main(
            review_pr,
            monkeypatch,
            repo.root,
            resolution=review_pr.Resolution(required_local=tuple(says)),
            invoked=[],
            posted=found.posted,
            heads=[head or changed] * 9,
            argv=argv,
        )

        def run_agent(name: str, brief: str, **_kwargs: Any) -> Any:
            found.briefs.append(brief)
            runs = review_pr.agent_runs
            return runs.AgentRun(runs.FINISHED, exit_code=0, output=says[name].format(name=name))

        monkeypatch.setattr(review_pr, "_invoke_agent", invoke)
        monkeypatch.setattr(review_pr.agent_runs, "run_agent", run_agent)
        found.run = review_pr.review()
        found.out, found.err = capsys.readouterr()
        return found

    return build


def test_where_merges_are_handed_on_each_reviewer_is_asked_and_its_answers_kept(
    review: Review,
) -> None:
    ends = "Loosens: yes: drops a check\nAlways waits: no\n"
    found = review(LAND, {"reviewer": APPROVES + ends, "judge": APPROVES + "Loosens: no\n"})
    assert all(two_answers.QUESTIONS in brief for brief in found.briefs)
    answers = found.run.answers
    assert (answers["reviewer"].loosens.word, answers["reviewer"].loosens.what) == (
        "yes",
        ("drops a check",),
    )
    assert not answers["judge"].loosens.missing
    assert answers["judge"].always_waits.missing
    assert "  [reviewer] loosens — yes: drops a check; always waits — no\n" in found.out
    # The answers decide nothing yet: both verdicts are posted as they were given.
    assert found.run.exit_code == 0
    assert ends.strip() in found.posted[0]


def test_a_reviewer_that_could_not_review_has_failed_and_refused_nothing(review: Review) -> None:
    found = review(LAND, {"reviewer": COULD_NOT, "judge": APPROVES})
    assert found.run.failed == {"reviewer": "it could not review the change: no diff"}
    assert list(found.run.posted) == ["judge"]
    assert found.run.exit_code == 3
    assert "[reviewer] it could not review the change: no diff; no verdict to post." in found.err


@pytest.mark.parametrize("setting", HANDS_NOTHING_ON.values(), ids=HANDS_NOTHING_ON)
def test_where_no_merge_is_handed_on_a_review_runs_and_reads_as_before(
    review: Review, setting: str
) -> None:
    """Nothing is asked, a reviewer that says it could not review requests changes as it
    always did, and neither the run nor what it prints names the questions."""
    ends = "Loosens: no\nAlways waits: no\n"
    found = review(setting, {"reviewer": APPROVES + ends, "judge": COULD_NOT})
    assert len(found.briefs) == 2
    for brief in found.briefs:
        assert "Loosens" not in brief
        assert "Could not review" not in brief
        assert brief.endswith(review_pr.RULINGS.format(pr=99))
    assert {name: token for name, (token, _body) in found.run.posted.items()} == {
        "reviewer": "APPROVED",
        "judge": "CHANGES_REQUESTED",
    }
    assert found.run.exit_code == 0
    assert (found.run.failed, found.run.answers, found.run.unasked) == ({}, {}, "")
    assert found.err == ""
    printed = [line for line in found.out.splitlines() if line.startswith("  [")]
    assert printed == ["  [reviewer] posted APPROVED", "  [judge] posted CHANGES_REQUESTED"]


def test_where_the_setting_cannot_be_told_nothing_is_asked_and_the_run_keeps_why(
    review: Review,
) -> None:
    found = review(LAND, {"reviewer": APPROVES}, head="e" * 40)
    assert two_answers.QUESTIONS not in found.briefs[0]
    assert not found.run.asked
    assert "eeeeeee" in found.run.unasked


def test_a_dry_run_asks_the_backbone_nothing(review: Review, monkeypatch) -> None:
    def refused(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("the setting was read")

    monkeypatch.setattr(review_pr.delegation_levels, "hands_merges_on", refused)
    assert review(LAND, {"reviewer": APPROVES}, argv=("--dry-run",)).run.would_run == ["reviewer"]


@pytest.mark.parametrize(
    ("setting", "path", "handed_on"),
    [
        pytest.param(LAND, "src/app.py", True, id="land"),
        pytest.param(LAND, "src/payments/pay.py", True, id="a-file-below-land"),
        pytest.param(LAND, "VERSION", True, id="a-file-that-releases"),
        pytest.param(LAND + "  stops: full\n", "src/app.py", False, id="full"),
        pytest.param(LAND.replace("level: land", "level: high"), "src/app.py", False, id="fault"),
        pytest.param(
            LAND.replace("level: land", "level: ask", 1).replace("level: answer", "level: land"),
            "notes/one.md",
            True,
            id="an-area-at-land",
        ),
        pytest.param(
            LAND.replace("level: land", "level: ask", 1).replace("level: answer", "level: land"),
            "src/app.py",
            False,
            id="outside-the-area-at-land",
        ),
    ],
)
def test_what_holds_only_this_change_leaves_merges_handed_on(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    setting: str,
    path: str,
    handed_on: bool,
) -> None:
    route_pkit(monkeypatch, backbone)
    repo = project(tmp_path, setting)
    repo.checkout("work", create=True)
    head = repo.commit("the change", {path: "changed\n"})
    found = review_pr.delegation_levels.hands_merges_on("main", head, cwd=repo.root)
    assert found == (handed_on, "")
