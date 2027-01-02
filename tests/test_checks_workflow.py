"""`.github/workflows/checks.yml`: the required check, its parts and its verdict.

The merge queue (#1011): the status `main` requires is the `checks` job. Where
`main` merges through a queue, the queue waits for that status on the merge it is
about to make, so the workflow must run on the queue's `merge_group` event as well
as on pull requests and pushes. The changeset guard, which needs the pull request's
labels, stays on pull requests. The whole-repository friction report gates nothing
and is a workflow of its own (`test_friction_tracking_issue.py`).

The short check (#1798, ADR-067): a step decides, before any part, whether the run
is full or short, and cannot fail the run. On a pull request the base's decider
decides, checked out beside the tree and run against it; a base with none leaves
the run full, and answers `full`; on any other event this tree's decider only says
why the run is full. Its shell runs here for real, against a stub `uv`. Only a
pull request runs the short form, by the workflow's own gate.

The parts (#2308, #2715, ADR-078):

- **the deciding job** decides, pins the base and names the form, and nothing else.
  It alone may read runs and pull requests, and of the steps that run the project's
  code only its deciding step holds the token. The base it pins, and the form it
  names, run here for real on each event;
- **the quick checks' job** runs `--quick` in both forms, and the changeset guard on
  a pull request; **the remainder's job** runs `--rest` or `--short` by the form;
  **the slices** run only in the full form. Each part reads the pinned base and the
  pull request's head, times itself, names its failures and says that it passed,
  last (`scripts/ci_parts.py run`, run here against a stub aggregator);
- **`checks`** runs last, whatever became of the parts, and its two steps hold the
  two forms under the names the decider reads (`scripts/short_check.py`). Its
  verdict (`scripts/ci_parts.py verdict`) runs here for each outcome of each part,
  each missing output and each output that attests another step, on each event;
- **only a new head cancels**, and a run on `main` or in the merge queue takes a
  group of its own; each job but `checks` stops after 45 minutes, `checks` after 5;
- **the reviewers start** on a job this workflow names: the check project-kit's
  configuration names to start the review is the quick checks' (#2638, #2715);
- **the drawings** (#2837, visual-communication DEC-024 point 5): on a pull request
  alone, once the quick checks have ended, a job draws each piece's HTML pages from
  the pull request's head commit, and keeps them as `visual-drawings-<head>`. Its
  token only reads, it holds no secret, it sets nothing that bears on the browser's
  sandbox, and `checks` does not wait on it;
- **the selection** (#3845, ADR-114): on a pull request alone, the deciding job runs
  the base's selector, as it runs the base's decider, keeps the selection for every
  part, and names the short form only while `main` is green; the slices and the
  remainder read it on a pull request alone; after a push to `main` whose tests did
  not pass, a job looks for a miss, its second step alone holding the token. The
  traced workflow's six parts make the map once every part passed.

`test_short_check.py` holds the decision.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML
from scripts import ci_parts, short_check, visual_drawings
from scripts.suite_selection import document, github, reach_map
from scripts.suite_selection.misses import TEST_PART

from tests import slices
from tests.adopter_repo import sign_nothing

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "checks.yml"
PM_CONFIG = (
    Path(__file__).resolve().parents[1]
    / ".pkit"
    / "capabilities"
    / "project-management"
    / "project"
    / "config.yaml"
)

#: The jobs of the workflow, the slices among them, and the parts `checks` judges.
SLICES = 5
SLICE_JOBS = [f"slice-{i}" for i in range(1, SLICES + 1)]
JOBS = ["decide", "quick", "rest", *SLICE_JOBS, "checks"]
DRAWINGS = "drawings"
MISSES = "misses"
EVENTS = ["pull_request", "merge_group", "push"]
TRACED = WORKFLOW.with_name("test-reach.yml")
SELECTION_FILE = (
    "${{ github.event_name == 'pull_request' && needs.decide.outputs.selection != '' "
    "&& format('{0}/test-selection/selection.json', runner.temp) || '' }}"
)

PINNED_BASE = "${{ needs.decide.outputs.base }}"
PR_HEAD = "${{ github.event.pull_request.head.sha }}"
FULL_FORM = "github.event_name != 'pull_request' || needs.decide.outputs.form != 'short'"
SHORT_FORM = "github.event_name == 'pull_request' && needs.decide.outputs.form == 'short'"


@pytest.fixture(scope="module")
def workflow() -> dict[str, Any]:
    # YAML 1.2, so the `on:` key stays the string "on".
    return YAML(typ="safe").load(WORKFLOW.read_text(encoding="utf-8"))


def _job(workflow: dict[str, Any], name: str) -> dict[str, Any]:
    return workflow["jobs"][name]


def _step(job: dict[str, Any], name_prefix: str) -> dict[str, Any]:
    return next(s for s in job["steps"] if str(s.get("name", "")).startswith(name_prefix))


def _by_id(job: dict[str, Any], step_id: str) -> dict[str, Any]:
    return next(s for s in job["steps"] if s.get("id") == step_id)


def _all_steps(workflow: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return [(name, step) for name, job in workflow["jobs"].items() for step in job["steps"]]


def _shell(script: str, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """A step's shell, as GitHub runs one that names no shell."""
    return subprocess.run(
        ["bash", "-e", "-c", script], cwd=cwd, env=env, capture_output=True, text=True, check=False
    )


# --- the triggers and the jobs ----------------------------------------------------------


def test_checks_run_on_the_merge_the_queue_is_about_to_make(workflow) -> None:
    triggers = workflow["on"]
    assert triggers["merge_group"] == {"types": ["checks_requested"]}
    assert triggers["push"]["branches"] == ["main"]


def _github_branch_filter_matches(pattern: str, branch: str) -> bool:
    """Whether a workflow's branch filter takes `branch`, as GitHub reads the pattern:
    `**` matches any characters, `*` any but `/`. Only those two are read here, so a
    pattern using another of GitHub's special characters fails the test."""
    special = set("?+[]!")
    assert not special & set(pattern), f"a pattern this reading does not know: {pattern}"
    regex = "".join(
        ".*" if part == "**" else "[^/]*" if part == "*" else re.escape(part)
        for part in re.split(r"(\*\*|\*)", pattern)
    )
    return re.fullmatch(regex, branch) is not None


@pytest.mark.parametrize(
    ("base", "runs"),
    [
        ("main", True),
        ("integration/product-development-first-version", True),
        ("integration/a/b", True),
        ("integration", False),
        ("feat/4041-a-change", False),
        ("release/2.2.0", False),
    ],
)
def test_a_pull_request_into_main_or_an_integration_branch_runs_the_checks(
    workflow, base: str, runs: bool
) -> None:
    """A Task built on an integration branch lands on a passing `checks`, as one built on
    `main` does (project-management DEC-013)."""
    patterns = workflow["on"]["pull_request"]["branches"]
    assert any(_github_branch_filter_matches(p, base) for p in patterns) is runs


def test_the_jobs_are_the_deciding_job_the_parts_and_checks(workflow) -> None:
    assert list(workflow["jobs"]) == [*JOBS, DRAWINGS, MISSES]
    for name in JOBS[1:-1]:
        assert _job(workflow, name)["needs"] == "decide", name
    assert _job(workflow, "checks")["needs"] == JOBS[:-1]


def test_the_required_job_runs_whatever_became_of_the_others(workflow) -> None:
    """GitHub counts a required check whose job was skipped as passing, so `checks` runs
    after a part failed, was skipped or cancelled, and on every event."""
    assert _job(workflow, "checks")["if"] == "always()"


def test_every_step_of_checks_runs_on_a_cancelled_run(workflow) -> None:
    """A step with no condition is skipped once the run is cancelled, so the checkout and
    the setting-up run on `always()` too, or the verdict would find no script to run and
    write no summary."""
    for step in _job(workflow, "checks")["steps"]:
        assert str(step.get("if", "")).startswith("always()"), step.get("name")


def test_the_runs_read_are_this_workflow_s_and_one_job_is_named_checks(workflow) -> None:
    """The decider reads the job named `checks`: no other job takes the name."""
    assert WORKFLOW.name == short_check.WORKFLOW_FILE
    assert f".github/workflows/{WORKFLOW.name}" == short_check.WORKFLOW_PATH
    assert "name" not in _job(workflow, short_check.JOB)
    names = [job.get("name", key) for key, job in workflow["jobs"].items()]
    assert names.count(short_check.JOB) == 1


def test_the_required_workflow_holds_no_friction_report(workflow) -> None:
    """The report gates nothing, and keeps an issue `checks` has no permission for."""
    assert "permissions" not in workflow
    assert "env" not in workflow


def test_each_job_but_checks_stops_after_45_minutes_and_checks_after_5(workflow) -> None:
    for name in [*JOBS[:-1], DRAWINGS, MISSES]:
        assert _job(workflow, name)["timeout-minutes"] == 45, name
    assert _job(workflow, "checks")["timeout-minutes"] == 5


def test_only_a_new_head_cancels_and_main_and_the_queue_get_groups_of_their_own(workflow) -> None:
    """The runs on a pull request share a group; only a `synchronize` run's first attempt
    cancels what runs in it. A run on `main` or in the merge queue is keyed on its own
    run's id, so nothing cancels it or drops it while it waits (ADR-078 point 9)."""
    concurrency = workflow["concurrency"]
    assert concurrency["group"] == (
        "${{ github.event_name == 'pull_request' && "
        "format('checks-pr-{0}', github.event.pull_request.number) || "
        "format('checks-run-{0}', github.run_id) }}"
    )
    assert concurrency["cancel-in-progress"] == (
        "${{ github.event_name == 'pull_request' && github.event.action == 'synchronize' "
        "&& github.run_attempt == '1' }}"
    )
    for job in workflow["jobs"].values():
        assert "concurrency" not in job


# --- the token and what the parts read ----------------------------------------------------


def test_only_the_deciding_job_and_the_finder_of_misses_read_runs_and_pull_requests(
    workflow,
) -> None:
    for name in ("decide", MISSES):
        assert _job(workflow, name)["permissions"] == {
            "contents": "read",
            "actions": "read",
            "pull-requests": "read",
        }, name
    for name in [*JOBS[1:], DRAWINGS]:
        assert _job(workflow, name)["permissions"] == {"contents": "read"}, name


def test_every_checkout_keeps_the_token_out_and_only_the_decider_holds_it(workflow) -> None:
    """The checkouts keep the token out of the clone's configuration, so no later step
    reads it there, and of the steps that run the project's code only the deciding
    step is handed it."""
    checkouts = [
        step
        for _, step in _all_steps(workflow)
        if step.get("uses", "").startswith("actions/checkout@")
    ]
    assert len(checkouts) == len(JOBS) + 2
    for step in checkouts:
        assert step["uses"] == "actions/checkout@v4"
        assert step["with"]["persist-credentials"] is False
    holders = [
        (job, step.get("id") or step.get("name"))
        for job, step in _all_steps(workflow)
        if "github.token" in json.dumps(step)
    ]
    assert holders == [
        ("decide", "form"),
        ("decide", "select"),
        (MISSES, "Judge the tests that failed twice"),
    ]
    for job in workflow["jobs"].values():
        assert "env" not in job


def test_no_step_puts_an_expression_in_a_shell_line(workflow) -> None:
    """A value in a `run:` line would be run as shell: each step reads what GitHub
    names from its environment."""
    for job, step in _all_steps(workflow):
        if "run" in step:
            assert "${{" not in step["run"], (job, step.get("name"))


def test_every_part_reads_the_pinned_base_and_the_pull_request_s_own_head(workflow) -> None:
    """One base for every part, the one the deciding job pinned, and the change's own
    head beside it, as the change checks read them (ADR-068 point 6)."""
    parts = [
        _by_id(_job(workflow, "quick"), "quick"),
        _by_id(_job(workflow, "rest"), "short"),
    ]
    for step in parts:
        assert step["env"] == {"PKIT_CHECK_BASE": PINNED_BASE, "PKIT_CHECK_HEAD": PR_HEAD}
    tests = [
        _by_id(_job(workflow, "rest"), "rest"),
        *(_by_id(_job(workflow, name), "part") for name in SLICE_JOBS),
    ]
    for step in tests:
        assert step["env"] == {
            "PKIT_CHECK_BASE": PINNED_BASE,
            "PKIT_CHECK_HEAD": PR_HEAD,
            "PKIT_TEST_SELECTION": SELECTION_FILE,
        }
    guard = _by_id(_job(workflow, "quick"), "guard")
    assert guard["env"]["PKIT_CHECK_BASE"] == PINNED_BASE
    assert _job(workflow, "decide")["outputs"]["base"] == "${{ steps.base.outputs.sha }}"


def test_every_part_sets_up_as_the_whole_run_did(workflow) -> None:
    for name in JOBS[1:-1]:
        steps = [str(step.get("name", step.get("uses"))) for step in _job(workflow, name)["steps"]]
        assert steps[:5] == [
            steps[0],
            "Set up Python",
            "Install uv",
            "Install project (clean resolve)",
            "Sync (provisions the query commands)",
        ], name
        assert _job(workflow, name)["steps"][0]["with"]["fetch-depth"] == 0


def test_the_deciding_job_sets_up_no_project_and_runs_no_check(workflow) -> None:
    runs = [step["run"] for step in _job(workflow, "decide")["steps"] if "run" in step]
    assert not any("uv sync" in run or "pkit sync" in run or "check.sh" in run for run in runs)
    assert not any("ci_parts.py" in run for run in runs)


# --- the deciding job ---------------------------------------------------------------------


def _decider(workflow: dict[str, Any]) -> dict[str, Any]:
    return _by_id(_job(workflow, "decide"), "form")


def test_the_deciding_job_pins_decides_then_names_and_the_decision_fails_nothing(
    workflow,
) -> None:
    ids = [step.get("id") for step in _job(workflow, "decide")["steps"]]
    assert ids.index("base") < ids.index("form") < ids.index("named") == len(ids) - 1
    decide = _decider(workflow)
    assert decide["continue-on-error"] is True
    assert "if" not in decide
    assert decide["env"]["PKIT_DECIDER_BASE"] == "${{ github.event.pull_request.base.ref }}"
    assert ids.index("form") < ids.index("select") < ids.index("named")
    assert _job(workflow, "decide")["outputs"] == {
        "form": "${{ steps.named.outputs.form }}",
        "mode": "${{ steps.form.outputs.mode }}",
        "outcome": "${{ steps.form.outcome }}",
        "base": "${{ steps.base.outputs.sha }}",
        "selection": "${{ steps.select.outputs.selection }}",
        "main": "${{ steps.select.outputs.main }}",
    }


@pytest.mark.parametrize(
    ("event", "mode", "main", "form"),
    [
        ("pull_request", "short", "green", "short"),
        ("pull_request", "full", "green", "full"),
        ("pull_request", "", "green", "full"),
        ("pull_request", "short", "red", "full"),
        ("pull_request", "short", "unknown", "full"),
        ("pull_request", "short", "", "full"),
        ("merge_group", "short", "green", "full"),
        ("push", "short", "green", "full"),
        ("push", "", "", "full"),
    ],
)
def test_only_a_pull_request_s_decider_names_the_short_form_and_only_while_main_is_green(
    workflow, tmp_path: Path, event: str, mode: str, main: str, form: str
) -> None:
    named = _by_id(_job(workflow, "decide"), "named")
    assert named["env"] == {
        "PKIT_FORM_MODE": "${{ steps.form.outputs.mode }}",
        "PKIT_MAIN": "${{ steps.select.outputs.main }}",
    }
    output = tmp_path / "output"
    summary = tmp_path / "summary"
    env = {
        "PATH": os.environ["PATH"],
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(summary),
    }

    done = _shell(
        named["run"],
        tmp_path,
        {**env, "GITHUB_EVENT_NAME": event, "PKIT_FORM_MODE": mode, "PKIT_MAIN": main},
    )

    assert done.returncode == 0, done.stderr
    assert output.read_text() == f"form={form}\n"
    denied = event == "pull_request" and mode == "short" and main != "green"
    said = summary.read_text() if summary.exists() else ""
    assert ("the short check is denied" in said) == denied


class Merge:
    """A clone whose HEAD is a merge of a head onto a base, as GitHub checks one out."""

    def __init__(self, root: Path) -> None:
        self.root = root / "clone"
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(self.root)]
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True)
        sign_nothing(self.root)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "root"], check=True)
        subprocess.run([*git, "checkout", "-q", "-b", "topic"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "head"], check=True)
        subprocess.run([*git, "checkout", "-q", "main"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "base"], check=True)
        self.base = self.rev("HEAD")
        subprocess.run([*git, "merge", "-q", "--no-ff", "-m", "merge", "topic"], check=True)
        self.merge = self.rev("HEAD")
        self.output = root / "output"

    def rev(self, ref: str) -> str:
        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", ref],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def pin(self, script: str, event: str, **env: str) -> subprocess.CompletedProcess[str]:
        return _shell(
            script,
            self.root,
            {
                "PATH": os.environ["PATH"],
                "HOME": str(self.root.parent),
                "GITHUB_OUTPUT": str(self.output),
                "GITHUB_EVENT_NAME": event,
                "PKIT_QUEUE_BASE": "",
                "PKIT_PUSHED": "",
                **env,
            },
        )


def test_the_base_is_pinned_to_one_commit_on_each_event(workflow, tmp_path: Path) -> None:
    """A pull request's base is the first parent of the merge checked out; the queue's,
    the commit its merge is built on; a push's, the pushed commit itself."""
    step = _by_id(_job(workflow, "decide"), "base")
    assert step["env"] == {
        "PKIT_QUEUE_BASE": "${{ github.event.merge_group.base_sha }}",
        "PKIT_PUSHED": "${{ github.sha }}",
    }
    clone = Merge(tmp_path)
    cases = [
        ("pull_request", {}, clone.base),
        ("merge_group", {"PKIT_QUEUE_BASE": clone.base[:12]}, clone.base),
        ("push", {"PKIT_PUSHED": clone.merge}, clone.merge),
    ]
    for event, env, pinned in cases:
        clone.output.write_text("")

        done = clone.pin(step["run"], event, **env)

        assert done.returncode == 0, (event, done.stderr)
        assert clone.output.read_text() == f"sha={pinned}\n", event


@pytest.mark.parametrize(
    ("event", "env"),
    [("merge_group", {}), ("merge_group", {"PKIT_QUEUE_BASE": "f" * 40}), ("push", {})],
    ids=["no-queue-base", "a-base-not-in-the-clone", "no-pushed-commit"],
)
def test_a_base_that_cannot_be_pinned_fails_the_deciding_job_and_names_none(
    workflow, tmp_path: Path, event: str, env: dict[str, str]
) -> None:
    clone = Merge(tmp_path)

    done = clone.pin(_by_id(_job(workflow, "decide"), "base")["run"], event, **env)

    assert done.returncode != 0
    assert not clone.output.exists() or "sha=" not in clone.output.read_text()


# The deciding step's shell, run for real against a stub `uv` that logs what it ran
# and where, over a clone whose `origin/main` holds a decider or not.
STUB_UV = '#!/bin/sh\necho "$PWD|$*" >> "$STUB_LOG"\n'


#: The bases a pull request may target: `main`, or an integration branch
#: (project-management DEC-013).
BASES = ["main", "integration/a-first-version"]


class Decider:
    """A clone of an `origin` whose base branch, `main` by default, holds the decider
    or not, and the step's environment."""

    def __init__(self, root: Path, *, base_has_decider: bool, base: str = "main") -> None:
        origin = root / "origin"
        (origin / "scripts").mkdir(parents=True)
        if base_has_decider:
            (origin / "scripts" / "short_check.py").write_text("# the base's\n")
        else:
            (origin / "scripts" / "check.sh").write_text("# no decider yet\n")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "init", "-q", "-b", base, str(origin)], check=True)
        sign_nothing(origin)
        subprocess.run([*git, "-C", str(origin), "add", "-A"], check=True)
        subprocess.run([*git, "-C", str(origin), "commit", "-q", "-m", "base"], check=True)
        self.checkout = root / "checkout"
        subprocess.run(["git", "clone", "-q", str(origin), str(self.checkout)], check=True)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        (bin_dir / "uv").write_text(STUB_UV)
        (bin_dir / "uv").chmod(0o755)
        self.log = root / "uv.log"
        self.summary = root / "summary"
        self.summary.touch()
        self.output = root / "output"
        self.output.touch()
        self.temp = root / "runner-temp"
        self.temp.mkdir()
        self.env = {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(root),
            "STUB_LOG": str(self.log),
            "RUNNER_TEMP": str(self.temp),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "GITHUB_OUTPUT": str(self.output),
            "PKIT_DECIDER_BASE": base,
        }

    def run(self, script: str, event: str) -> subprocess.CompletedProcess[str]:
        return _shell(script, self.checkout, {**self.env, "GITHUB_EVENT_NAME": event})

    def ran(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []


@pytest.mark.parametrize("base", BASES)
def test_on_a_pull_request_the_base_s_decider_decides_against_this_tree(
    workflow, tmp_path: Path, base: str
) -> None:
    decider = Decider(tmp_path, base_has_decider=True, base=base)

    done = decider.run(_decider(workflow)["run"], "pull_request")

    assert done.returncode == 0, done.stderr
    copy = decider.temp / "decider"
    assert (copy / "scripts" / "short_check.py").read_text() == "# the base's\n"
    assert decider.ran() == [
        f"{decider.checkout}|run --project {copy} --frozen python {copy}/scripts/short_check.py"
    ]


def test_a_base_with_no_decider_leaves_the_run_full_and_says_so(workflow, tmp_path: Path) -> None:
    decider = Decider(tmp_path, base_has_decider=False)

    done = decider.run(_decider(workflow)["run"], "pull_request")

    assert done.returncode == 0, done.stderr
    assert decider.ran() == []
    assert "the full run" in decider.summary.read_text()
    assert "no decider" in decider.summary.read_text()
    # An answer, so `checks` adds no line saying that no answer was given.
    assert decider.output.read_text() == "mode=full\n"


@pytest.mark.parametrize("event", ["push", "merge_group"])
def test_on_any_other_event_this_tree_s_decider_only_says_why_the_run_is_full(
    workflow, tmp_path: Path, event: str
) -> None:
    decider = Decider(tmp_path, base_has_decider=True)

    done = decider.run(_decider(workflow)["run"], event)

    assert done.returncode == 0, done.stderr
    assert decider.ran() == [f"{decider.checkout}|run python scripts/short_check.py"]
    assert not (decider.temp / "decider").exists()


def test_a_base_that_cannot_be_checked_out_fails_the_step_and_decides_nothing(
    workflow, tmp_path: Path
) -> None:
    decider = Decider(tmp_path, base_has_decider=True)
    decider.env["PKIT_DECIDER_BASE"] = "no-such-branch"

    done = decider.run(_decider(workflow)["run"], "pull_request")

    assert done.returncode != 0
    assert decider.ran() == []


# --- the parts ----------------------------------------------------------------------------


def test_the_two_forms_exclude_each_other_and_only_a_pull_request_runs_the_short_one(
    workflow,
) -> None:
    """The event gate is the workflow's, outside the decider: a decider that said
    `short` on a push to `main` or a queued merge would still leave the run full."""
    quick = _job(workflow, "quick")
    assert "if" not in quick and "if" not in _by_id(quick, "quick")
    rest = _job(workflow, "rest")
    assert _by_id(rest, "rest")["if"] == FULL_FORM
    assert _by_id(rest, "short")["if"] == SHORT_FORM
    for name in SLICE_JOBS:
        assert _job(workflow, name)["if"] == FULL_FORM
    checks = _job(workflow, "checks")
    assert _step(checks, short_check.FULL_STEP)["if"] == f"always() && ({FULL_FORM})"
    assert _step(checks, short_check.SHORT_STEP)["if"] == f"always() && {SHORT_FORM}"


def test_each_part_runs_its_part_of_the_aggregator(workflow) -> None:
    assert _by_id(_job(workflow, "quick"), "quick")["run"] == (
        "python scripts/ci_parts.py run --quick"
    )
    rest = _job(workflow, "rest")
    assert _by_id(rest, "rest")["run"] == "python scripts/ci_parts.py run --rest"
    assert _by_id(rest, "short")["run"] == "python scripts/ci_parts.py run --short"
    for index, name in enumerate(SLICE_JOBS, 1):
        step = _by_id(_job(workflow, name), "part")
        assert step["run"] == f"python scripts/ci_parts.py run --shard {index}/{SLICES}"


def test_the_slices_differ_only_in_which_slice_they_run(workflow) -> None:
    def generic(name: str, index: int) -> str:
        text = json.dumps(_job(workflow, name))
        return text.replace(f"{index}/{SLICES}", "i/N").replace(f"{index} of {SLICES}", "i of N")

    first = generic(SLICE_JOBS[0], 1)
    for index, name in enumerate(SLICE_JOBS, 1):
        assert generic(name, index).replace(f"-{index}-of-", "-1-of-") == first
        assert _job(workflow, name)["name"] == f"slice {index} of {SLICES}"


def test_each_slice_hands_on_its_report_and_keeps_its_times(workflow) -> None:
    for index, name in enumerate(SLICE_JOBS, 1):
        job = _job(workflow, name)
        assert job["outputs"] == {
            key: f"${{{{ steps.part.outputs.{key} }}}}"
            for key in (
                "passed",
                "digest",
                "collected",
                "share",
                "listed",
                "unlisted",
                "left_out",
                "seconds",
            )
        }
        keep = _step(job, "Keep the slice's test times")
        assert keep["uses"] == "actions/upload-artifact@v4"
        assert keep["if"] == "${{ !cancelled() }}"
        assert slices.ARTIFACT.fullmatch(keep["with"]["name"])
        assert keep["with"]["name"] == f"test-times-{index}-of-{SLICES}"
        assert keep["with"]["path"] == "${{ runner.temp }}/test-reports/parallel/"


def test_the_remainder_hands_on_one_attestation(workflow) -> None:
    """Two attestations side by side would match neither form."""
    assert _job(workflow, "rest")["outputs"] == {
        "passed": "${{ steps.rest.outputs.passed }}${{ steps.short.outputs.passed }}",
        "seconds": "${{ steps.rest.outputs.seconds || steps.short.outputs.seconds }}",
    }


def test_the_quick_checks_hand_on_their_attestation_and_the_guard_s(workflow) -> None:
    assert _job(workflow, "quick")["outputs"] == {
        "passed": "${{ steps.quick.outputs.passed }}",
        "seconds": "${{ steps.quick.outputs.seconds }}",
        "guard": "${{ steps.guard.outputs.passed }}",
    }


def test_the_changeset_guard_keeps_to_pull_requests_runs_in_both_forms_and_says_it_passed(
    workflow,
) -> None:
    guard = _by_id(_job(workflow, "quick"), "guard")
    assert not any(step.get("id") == "guard" for step in _job(workflow, "rest")["steps"])
    assert guard["name"].startswith("Changeset guard")
    assert guard["if"] == (
        "${{ !cancelled() && github.event_name == 'pull_request' "
        "&& steps.sync.outcome == 'success' }}"
    )
    lines = guard["run"].splitlines()
    assert lines == [
        'uv run pkit release check --base "$PKIT_CHECK_BASE"',
        f'echo "passed={ci_parts.GUARD}" >> "$GITHUB_OUTPUT"',
    ]


# --- checks -------------------------------------------------------------------------------


def test_checks_holds_the_two_forms_under_the_names_the_decider_reads(workflow) -> None:
    """The decider tells a run's form by these two steps of the `checks` job: keep both
    names, and no other job's steps take them (ADR-078 point 4)."""
    checks = _job(workflow, "checks")
    full = _step(checks, short_check.FULL_STEP)
    short = _step(checks, short_check.SHORT_STEP)
    assert full["name"] == short_check.FULL_STEP
    assert short["name"] == short_check.SHORT_STEP
    assert full["run"] == f"python scripts/ci_parts.py verdict full --slices {SLICES}"
    assert short["run"] == "python scripts/ci_parts.py verdict short"
    for step in (full, short):
        assert step["env"] == {"PKIT_NEEDS": "${{ toJSON(needs) }}"}
    others = [
        step.get("name")
        for job, step in _all_steps(workflow)
        if job != "checks" and step.get("name") in (short_check.FULL_STEP, short_check.SHORT_STEP)
    ]
    assert others == []


# The verdict over the jobs' outcomes and outputs, as `needs` hands them to `checks`.
DIGEST = "sha256:" + "d" * 64
SHARE = 50
COLLECTED = SHARE * SLICES


def _slice(index: int) -> dict[str, Any]:
    return {
        "result": "success",
        "outputs": {
            "passed": f"check.sh --shard {index}/{SLICES} {DIGEST}",
            "digest": DIGEST,
            "collected": str(COLLECTED),
            "share": str(SHARE),
            "listed": str(COLLECTED),
            "unlisted": "0",
            "seconds": "754",
        },
    }


def _needs(event: str, form: str = "full") -> dict[str, Any]:
    guard = {"guard": ci_parts.GUARD} if event == "pull_request" else {}
    rest = "check.sh --rest" if form == "full" else "check.sh --short"
    quick = {"passed": "check.sh --quick", "seconds": "150", **guard}
    needs: dict[str, Any] = {
        "decide": {
            "result": "success",
            "outputs": {"form": form, "mode": form, "outcome": "success", "base": "b" * 40},
        },
        "quick": {"result": "success", "outputs": quick},
        "rest": {"result": "success", "outputs": {"passed": rest, "seconds": "390"}},
    }
    if form == "full":
        needs |= {name: _slice(i) for i, name in enumerate(SLICE_JOBS, 1)}
    else:
        needs |= {name: {"result": "skipped", "outputs": {}} for name in SLICE_JOBS}
    return needs


def _verdict(form: str, needs: dict[str, Any], event: str) -> ci_parts.Verdict:
    return ci_parts.verdict(form, SLICES, needs, event)


@pytest.mark.parametrize("event", EVENTS)
def test_a_full_run_whose_parts_all_said_they_passed_passes_and_shows_each_part_s_time(
    event: str,
) -> None:
    found = _verdict("full", _needs(event), event)

    assert found.passed, found.summary
    assert "### `checks`: the full run, passed" in found.summary
    for index in range(1, SLICES + 1):
        row = f"| slice {index} of {SLICES} | `success` | 12 min 34 s | ran {SHARE} |"
        assert row in found.summary
    assert "| the quick checks | `success` | 2 min 30 s | `check.sh --quick` |" in found.summary
    assert "| the remainder | `success` | 6 min 30 s | `check.sh --rest` |" in found.summary
    assert ("the changeset guard" in found.summary) == (event == "pull_request")
    assert "The slices agree" in found.summary


def test_a_short_check_on_a_pull_request_passes_without_the_slices() -> None:
    found = _verdict("short", _needs("pull_request", "short"), "pull_request")

    assert found.passed, found.summary
    assert "the short check, passed" in found.summary
    assert "| the quick checks | `success` | 2 min 30 s | `check.sh --quick` |" in found.summary


@pytest.mark.parametrize("event", ["merge_group", "push"])
def test_only_a_pull_request_may_take_the_short_form(event: str) -> None:
    found = _verdict("short", _needs(event, "short"), event)

    assert not found.passed
    assert "only a pull request may take the short form" in found.summary


PARTS = ["decide", "quick", "rest", *SLICE_JOBS]


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize("part", PARTS)
@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", None])
def test_a_part_that_did_not_end_in_success_fails_the_full_run(
    event: str, part: str, result: str | None
) -> None:
    """A part that failed, was cancelled, was skipped, or never ran at all."""
    needs = _needs(event)
    if result is None:
        del needs[part]
    else:
        needs[part]["result"] = result

    assert not _verdict("full", needs, event).passed


@pytest.mark.parametrize("part", ["decide", "quick", "rest"])
@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", None])
def test_a_part_that_did_not_end_in_success_fails_the_short_check(
    part: str, result: str | None
) -> None:
    needs = _needs("pull_request", "short")
    if result is None:
        del needs[part]
    else:
        needs[part]["result"] = result

    assert not _verdict("short", needs, "pull_request").passed


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize(
    ("part", "output"),
    [
        ("decide", "form"),
        ("quick", "passed"),
        ("rest", "passed"),
        *((name, key) for name in SLICE_JOBS for key in ("passed", "digest", "collected", "share")),
    ],
)
def test_a_missing_output_fails_the_full_run(event: str, part: str, output: str) -> None:
    """A job ends in success with a step its condition skipped: only the step's own
    output says it ran and passed."""
    needs = _needs(event)
    del needs[part]["outputs"][output]

    assert not _verdict("full", needs, event).passed


@pytest.mark.parametrize(("form"), ["full", "short"])
def test_a_pull_request_whose_changeset_guard_said_nothing_fails(form: str) -> None:
    needs = _needs("pull_request", form)
    del needs["quick"]["outputs"]["guard"]

    found = _verdict(form, needs, "pull_request")

    assert not found.passed
    assert "the changeset guard did not say it passed" in found.summary


@pytest.mark.parametrize("event", ["merge_group", "push"])
def test_the_changeset_guard_is_a_pull_request_s_alone(event: str) -> None:
    needs = _needs(event)

    assert "guard" not in needs["quick"]["outputs"]
    assert _verdict("full", needs, event).passed


@pytest.mark.parametrize("event", EVENTS)
@pytest.mark.parametrize(
    ("part", "output", "said"),
    [
        ("rest", "passed", "check.sh --short"),
        ("rest", "passed", "check.sh --rest" + "check.sh --short"),
        ("rest", "passed", "passed"),
        ("rest", "passed", "check.sh --quick"),
        ("quick", "passed", "check.sh --rest"),
        ("quick", "passed", "check.sh --short"),
        ("slice-1", "passed", f"check.sh --shard 2/{SLICES} {DIGEST}"),
        ("slice-2", "passed", f"check.sh --shard 2/{SLICES + 1} {DIGEST}"),
        ("slice-1", "passed", f"check.sh --shard 1/{SLICES} sha256:{'e' * 64}"),
        ("slice-1", "passed", f"check.sh --shard 1/{SLICES}"),
        ("slice-1", "passed", "check.sh --rest"),
    ],
    ids=[
        "the-remainder-ran-the-short-check",
        "both-forms-ran",
        "no-attestation",
        "the-quick-checks-for-the-remainder",
        "the-remainder-for-the-quick-checks",
        "the-short-check-for-the-quick-checks",
        "another-slice",
        "another-count",
        "another-digest",
        "no-digest",
        "the-remainder-s",
    ],
)
def test_an_output_that_attests_another_step_fails_the_full_run(
    event: str, part: str, output: str, said: str
) -> None:
    needs = _needs(event)
    needs[part]["outputs"][output] = said

    assert not _verdict("full", needs, event).passed


@pytest.mark.parametrize(
    ("said", "named"),
    [("check.sh --rest", "short"), ("check.sh --short", "full"), ("check.sh --short", "")],
    ids=["the-remainder-ran-the-full-form", "the-decider-named-full", "the-decider-named-none"],
)
def test_a_short_check_that_attests_the_other_form_fails(said: str, named: str) -> None:
    needs = _needs("pull_request", "short")
    needs["rest"]["outputs"]["passed"] = said
    needs["decide"]["outputs"]["form"] = named

    assert not _verdict("short", needs, "pull_request").passed


@pytest.mark.parametrize(
    "said", ["", "check.sh --rest", "check.sh --short"], ids=["nothing", "the-rest", "the-short"]
)
def test_a_short_check_whose_quick_checks_attest_another_step_fails(said: str) -> None:
    """The short check repeats their lines, but the job that starts the review must
    itself have run them."""
    needs = _needs("pull_request", "short")
    needs["quick"]["outputs"]["passed"] = said

    assert not _verdict("short", needs, "pull_request").passed


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"slice-2": {"digest": "sha256:" + "e" * 64}}, "one digest"),
        ({"slice-2": {"collected": str(COLLECTED - 1)}}, "one number of tests collected"),
        ({"slice-2": {"share": str(SHARE - 1)}}, f"not the {COLLECTED} collected"),
        ({"slice-1": {"share": str(SHARE + 1)}}, f"not the {COLLECTED} collected"),
    ],
    ids=["digests", "collections", "a-share-short", "a-share-over"],
)
def test_slices_that_do_not_add_up_to_what_was_collected_fail(
    change: dict[str, dict[str, str]], why: str
) -> None:
    needs = _needs("push")
    for part, outputs in change.items():
        needs[part]["outputs"] |= outputs
        if "digest" in outputs:
            needs[part]["outputs"]["passed"] = (
                f"check.sh --shard {part[-1]}/{SLICES} {outputs['digest']}"
            )

    found = _verdict("full", needs, "push")

    assert not found.passed
    assert why in found.summary


def test_a_collection_a_tenth_below_the_table_warns_and_fails_nothing() -> None:
    needs = _needs("push")
    listed, unlisted = COLLECTED * 9 // 8, COLLECTED // 8
    for name in SLICE_JOBS:
        needs[name]["outputs"] |= {"listed": str(listed), "unlisted": str(unlisted)}

    found = _verdict("full", needs, "push")

    assert found.passed, found.summary
    assert f"a tenth fewer than the {listed} the table names" in found.summary
    lacks = f"the table lacks {unlisted} of the {COLLECTED} tests collected; a tenth or more"
    assert lacks in found.summary


def test_a_deciding_job_that_named_no_form_fails_and_checks_says_the_run_is_full() -> None:
    """The deciding job failed before it named a form: no part started, and the full
    form's step runs and fails (ADR-078 point 4)."""
    needs = _needs("pull_request")
    needs["decide"] = {"result": "failure", "outputs": {}}
    for name in ["quick", "rest", *SLICE_JOBS]:
        needs[name] = {"result": "skipped", "outputs": {}}

    found = _verdict("full", needs, "pull_request")

    assert not found.passed
    assert "the deciding job named no form (it ended in `failure`)" in found.summary
    assert "gave no answer (it ended in `failure`), so the run is full" in found.summary


def test_a_decider_that_gave_no_answer_leaves_the_run_full_and_checks_says_so() -> None:
    needs = _needs("pull_request")
    needs["decide"]["outputs"] |= {"mode": "", "outcome": "failure"}

    found = _verdict("full", needs, "pull_request")

    assert found.passed, found.summary
    assert "gave no answer (it ended in `failure`), so the run is full (ADR-067)" in found.summary


def test_a_decider_that_answered_adds_no_such_line() -> None:
    assert "gave no answer" not in _verdict("full", _needs("push"), "push").summary


def test_what_a_part_said_is_set_in_code_spans() -> None:
    needs = _needs("push")
    needs["rest"]["outputs"]["passed"] = "<b>`hello`</b>"

    found = _verdict("full", needs, "push")

    assert "`<b>'hello'</b>`" in found.summary


@pytest.mark.parametrize("form", ["full", "short"])
def test_the_verdict_step_reads_needs_and_fails_as_its_verdict_does(
    tmp_path: Path, form: str
) -> None:
    summary = tmp_path / "summary"
    needs = _needs("pull_request", form)
    env = {
        "PKIT_NEEDS": json.dumps(needs),
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    args = ["verdict", form, *(["--slices", str(SLICES)] if form == "full" else [])]

    assert ci_parts.main(args, env) == 0
    assert "passed" in summary.read_text()
    needs["rest"]["result"] = "failure"
    assert ci_parts.main(args, {**env, "PKIT_NEEDS": json.dumps(needs)}) == 1
    assert ci_parts.main(args, {**env, "PKIT_NEEDS": "not json"}) == 1


# --- a part, run against a stub aggregator ------------------------------------------------

# Prints a line for each check, `FAILED` for those $STUB_FAILED names, writes the
# reports $STUB_REPORTS holds, and exits with $STUB_STATUS.
STUB_CHECK = """#!/bin/sh
echo "args: $*"
for label in $STUB_FAILED; do echo "-- $label: FAILED"; done
echo "-- lint: ok"
if [ -n "$STUB_REPORTS" ]; then
  mkdir -p "$PKIT_TEST_REPORTS"
  cp -R "$STUB_REPORTS"/. "$PKIT_TEST_REPORTS"
fi
exit "${STUB_STATUS:-0}"
"""


class Part:
    """A runner's temporary folder, its output and summary files, and a stub aggregator."""

    def __init__(self, root: Path) -> None:
        self.check = root / "check.sh"
        self.check.write_text(STUB_CHECK)
        self.check.chmod(0o755)
        self.temp = root / "temp"
        self.temp.mkdir()
        self.output = root / "output"
        self.summary = root / "summary"
        self.reports = root / "reports"
        self.env = {
            "PATH": os.environ["PATH"],
            "RUNNER_TEMP": str(self.temp),
            "GITHUB_OUTPUT": str(self.output),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "STUB_REPORTS": "",
        }

    def report(self, name: str, ran: dict[str, Any], cut: dict[str, Any] | None = None) -> None:
        folder = self.reports / name
        folder.mkdir(parents=True)
        (folder / slices.RAN_REPORT).write_text(json.dumps(ran))
        if cut is not None:
            (folder / slices.CUT_REPORT).write_text(json.dumps(cut))
        self.env["STUB_REPORTS"] = str(self.reports)

    def run(self, *part: str, **env: str) -> int:
        return ci_parts.run_part(list(part), {**self.env, **env}, self.check)

    def outputs(self) -> list[tuple[str, str]]:
        lines = self.output.read_text().splitlines() if self.output.exists() else []
        return [(key, value) for key, _, value in (line.partition("=") for line in lines)]


CUT = {"shard": "1/2", "digest": DIGEST, "collected": 3, "held": 2, "listed": 3, "unlisted": 1}
RAN = {"tests": {"tests/test_a.py::test_x": 1.5, "tests/test_a.py::test_y": 0.25}, "failed": []}


def test_a_slice_that_passed_hands_on_its_report_and_says_it_passed_last(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    part = Part(tmp_path)
    part.report("parallel", RAN, CUT)

    assert part.run("--shard", "1/2") == 0

    outputs = part.outputs()
    assert outputs[-1] == ("passed", f"check.sh --shard 1/2 {DIGEST}")
    said = dict(outputs)
    assert {k: said[k] for k in ("digest", "collected", "share", "listed", "unlisted")} == {
        "digest": DIGEST,
        "collected": "3",
        "share": "2",
        "listed": "3",
        "unlisted": "1",
    }
    assert said["seconds"].isdigit()
    assert "args: --shard 1/2" in capfd.readouterr().out
    summary = part.summary.read_text()
    assert "slice 1 of 2 of the suite's parallel pass: passed" in summary
    assert "Its share held 2 of the 3 tests collected" in summary
    assert "Run it again" not in summary


def test_a_slice_that_failed_names_its_failures_says_how_to_run_it_again_and_not_that_it_passed(
    tmp_path: Path,
) -> None:
    part = Part(tmp_path)
    part.report("parallel", {**RAN, "failed": ["tests/test_a.py::test_y"]}, CUT)

    assert part.run("--shard", "1/2", STUB_STATUS="1", STUB_FAILED="tests") == 1

    keys = [key for key, _ in part.outputs()]
    assert "passed" not in keys
    assert {"seconds", "digest", "share"} <= set(keys)
    summary = part.summary.read_text()
    assert "slice 1 of 2 of the suite's parallel pass: did not pass" in summary
    assert "- `tests/test_a.py::test_y`" in summary
    assert "- `tests`" in summary
    assert "Run it again: `./scripts/check.sh --shard 1/2`." in summary


@pytest.mark.parametrize(
    ("ran", "cut"),
    [(RAN, None), ({"tests": {}, "failed": []}, CUT), (None, None)],
    ids=["no-cut", "no-test-ran", "no-report"],
)
def test_a_slice_that_passed_without_reporting_what_it_ran_did_not_pass(
    tmp_path: Path, ran: dict[str, Any] | None, cut: dict[str, Any] | None
) -> None:
    part = Part(tmp_path)
    if ran is not None:
        part.report("parallel", ran, cut)

    assert part.run("--shard", "1/2") == 1
    assert "passed" not in dict(part.outputs())


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("digest", f"{DIGEST}\npassed=check.sh --shard 2/2 {DIGEST}"),
        ("digest", "sha256:short"),
        ("collected", "3\nshare=99"),
        ("collected", -1),
        ("collected", True),
        ("listed", "three"),
        ("unlisted", None),
    ],
    ids=[
        "digest-two-lines",
        "digest-short",
        "collected-two-lines",
        "collected-negative",
        "collected-bool",
        "listed-words",
        "unlisted-none",
    ],
)
def test_a_report_value_out_of_its_form_is_handed_on_empty(
    tmp_path: Path, key: str, value: object
) -> None:
    part = Part(tmp_path)
    part.report("parallel", RAN, {**CUT, key: value})

    status = part.run("--shard", "1/2")

    lines = part.output.read_text().splitlines()
    assert all("=" in line and line.partition("=")[0] in OUTPUT_KEYS for line in lines)
    said = dict(part.outputs())
    assert said[key] == ""
    if key == "digest":
        assert status == 1
        assert "passed" not in said


OUTPUT_KEYS = {
    "passed",
    "seconds",
    "digest",
    "collected",
    "share",
    "listed",
    "unlisted",
    "left_out",
}


@pytest.mark.parametrize("which", ["--quick", "--rest", "--short"])
def test_the_quick_checks_and_the_remainder_say_what_they_ran_last(
    tmp_path: Path, which: str
) -> None:
    part = Part(tmp_path)

    assert part.run(which) == 0

    assert part.outputs()[-1] == ("passed", f"check.sh {which}")
    assert [key for key, _ in part.outputs()] == ["seconds", "passed"]


@pytest.mark.parametrize(
    ("which", "title"),
    [
        ("--quick", "the quick checks: every line but the test step and the console fences"),
        ("--rest", "the remainder: the console fences and the tests marked serial"),
    ],
)
def test_a_part_s_summary_says_what_the_part_is(tmp_path: Path, which: str, title: str) -> None:
    part = Part(tmp_path)

    assert part.run(which) == 0

    assert f"### `check.sh {which}`, {title}: passed" in part.summary.read_text()


def test_the_quick_checks_name_each_failing_line(tmp_path: Path) -> None:
    part = Part(tmp_path)

    assert part.run("--quick", STUB_STATUS="1", STUB_FAILED="validate prose") == 1

    assert "passed" not in dict(part.outputs())
    summary = part.summary.read_text()
    assert "- `validate`\n- `prose`" in summary
    assert "Run it again: `./scripts/check.sh --quick`." in summary


def test_the_remainder_names_each_failing_line_and_each_failing_test(tmp_path: Path) -> None:
    part = Part(tmp_path)
    part.report(
        "serial",
        {"tests": {"tests/test_s.py::test_alone": 3.0}, "failed": ["tests/test_s.py::test_alone"]},
    )

    assert part.run("--rest", STUB_STATUS="1", STUB_FAILED="validate prose") == 1

    assert "passed" not in dict(part.outputs())
    summary = part.summary.read_text()
    assert "- `validate`\n- `prose`" in summary
    assert "- `tests/test_s.py::test_alone`" in summary
    assert "Run it again: `./scripts/check.sh --rest`." in summary


def test_the_check_that_starts_the_reviewers_is_the_quick_checks(
    workflow: dict[str, Any],
) -> None:
    """A name no check bears never passes, so a job renamed here would leave the
    reviewers waiting for every check, with nothing to say so (#2638)."""
    config = YAML(typ="safe").load(PM_CONFIG.read_text(encoding="utf-8"))
    assert config["review"]["agents"]["start_after_checks"] == [_job(workflow, "quick")["name"]]


# --- the drawings -------------------------------------------------------------------------


def _drawings(workflow: dict[str, Any]) -> dict[str, Any]:
    return _job(workflow, DRAWINGS)


def test_the_drawings_run_on_a_pull_request_alone_once_the_quick_checks_end(workflow) -> None:
    """Whatever became of the quick checks, so a failed line still leaves the pages drawn,
    and after them, so a run holds no more runners at once than its parts (ADR-078
    point 9)."""
    job = _drawings(workflow)
    assert job["needs"] == "quick"
    assert job["if"] == "${{ !cancelled() && github.event_name == 'pull_request' }}"


def test_checks_does_not_wait_on_the_drawings(workflow) -> None:
    """No required check stands on them: a stop holds no status `main` requires."""
    assert DRAWINGS not in _job(workflow, "checks")["needs"]


def test_the_drawings_are_of_the_pull_request_s_head_commit(workflow) -> None:
    job = _drawings(workflow)
    checkout = job["steps"][0]
    assert checkout["uses"] == "actions/checkout@v4"
    assert checkout["with"]["ref"] == PR_HEAD
    assert checkout["with"]["persist-credentials"] is False
    assert _by_id(job, "draw")["env"] == {"PKIT_DRAWN_COMMIT": PR_HEAD}


def test_the_drawings_set_up_as_a_part_does(workflow) -> None:
    steps = [str(step.get("name", step.get("uses"))) for step in _drawings(workflow)["steps"]]
    assert steps[1:5] == [
        "Set up Python",
        "Install uv",
        "Install project (clean resolve)",
        "Sync (provisions the query commands)",
    ]


def test_the_drawings_hold_no_secret_and_their_token_only_reads(workflow) -> None:
    job = _drawings(workflow)
    assert job["permissions"] == {"contents": "read"}
    held = json.dumps(job)
    assert "secrets." not in held
    assert "github.token" not in held
    assert "env" not in job


def test_the_drawings_run_the_look_as_the_project_writes_it(workflow) -> None:
    draw = _by_id(_drawings(workflow), "draw")
    assert draw["run"] == 'uv run python scripts/visual_drawings.py "$RUNNER_TEMP/visual-drawings"'
    assert visual_drawings.command("p") == [
        "uv",
        "run",
        "pkit",
        "visual",
        "look",
        "p",
        "--renderer",
        "html",
        "--every-language",
        "--every-key",
    ]


#: What would bear on the browser's own sandbox: a flag that turns it off, a variable
#: Chrome reads to find or skip one, or a setting of the runner's kernel or its profiles.
SANDBOX_SETTINGS = ("sandbox", "zygote", "single-process", "sysctl", "userns", "apparmor", "sudo")


def test_the_drawings_pass_no_flag_and_no_setting_that_bears_on_the_browser_s_sandbox(
    workflow,
) -> None:
    """The job, and the look its script runs, which sets no variable of its own."""
    held = json.dumps(_drawings(workflow)).lower()
    assert not [word for word in SANDBOX_SETTINGS if word in held]
    looked = " ".join(visual_drawings.command("p")).lower()
    assert not [word for word in SANDBOX_SETTINGS if word in looked]
    script = Path(str(visual_drawings.__file__)).read_text(encoding="utf-8")
    assert "env=" not in script and "environ[" not in script


def test_the_drawings_are_kept_named_by_the_commit_drawn_whatever_the_looks_did(
    workflow,
) -> None:
    keep = _drawings(workflow)["steps"][-1]
    assert keep["uses"] == "actions/upload-artifact@v4"
    assert keep["if"] == "${{ !cancelled() && steps.draw.outcome != 'skipped' }}"
    assert keep["with"]["name"] == f"visual-drawings-{PR_HEAD}"
    assert keep["with"]["path"] == "${{ runner.temp }}/visual-drawings/"
    assert visual_drawings.ARTEFACT.format(commit="abc") == "visual-drawings-abc"


def test_the_name_the_drawings_are_kept_under_is_the_one_the_capability_names() -> None:
    """The capability's pages, its stop and its skill name the same artefact."""
    root = Path(__file__).resolve().parents[1] / ".pkit" / "capabilities" / "visual-communication"
    named = visual_drawings.ARTEFACT.format(commit="<commit>")
    assert named in (root / "outputs.md").read_text(encoding="utf-8")
    assert named in (root / "skills" / "visual-author" / "build-loop.md").read_text(
        encoding="utf-8"
    )
    viewing = (root / "scripts" / "_lib" / "viewing.py").read_text(encoding="utf-8")
    assert f'DRAWINGS = "{named}"' in viewing


# --- the drawings' script -----------------------------------------------------------------

#: How the stand-in look ends for a piece of each name, and what it prints on standard error.
ENDS = {"stopped": (3, "stopped: a sandbox stopped the browser"), "refused": (1, "error: no lock")}


class LookStandIn:
    """The look in place of the process the script runs: it writes the piece's folder as a
    look would, records what it was handed, and ends as the piece's name says."""

    def __init__(self) -> None:
        self.ran: list[tuple[list[str], Path]] = []

    def __call__(self, argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        self.ran.append((list(argv), cwd))
        piece = argv[5]
        folder = cwd / visual_drawings.LOOK_FOLDER / f"{piece}.html"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "report.json").write_text(json.dumps({"piece": piece}), encoding="utf-8")
        code, said = ENDS.get(piece, (0, ""))
        return subprocess.CompletedProcess(argv, code, f"look: {piece}\n", said)


def _workspace(root: Path, names: list[str], location: str | None = None) -> None:
    """A project whose visual workspace holds a piece of each name, and a folder that is
    none."""
    config = root / visual_drawings.CONFIG
    config.parent.mkdir(parents=True)
    config.write_text(
        f"schema_version: 1\nlocation: {location}\n" if location else "schema_version: 1\n",
        encoding="utf-8",
    )
    pieces = root / (location or visual_drawings.DEFAULT_LOCATION) / "pieces"
    for name in names:
        (pieces / name).mkdir(parents=True)
        (pieces / name / "piece.yaml").write_text("schema_version: 1\n", encoding="utf-8")
    (pieces / "no-piece").mkdir(parents=True)


@pytest.fixture
def looks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> LookStandIn:
    """The stand-in look, run from the project's root, `tmp_path / "project"`, with the
    summary in `tmp_path`."""
    standing = LookStandIn()
    monkeypatch.setattr(visual_drawings, "run", standing)
    (tmp_path / "project").mkdir()
    monkeypatch.chdir(tmp_path / "project")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    monkeypatch.setenv("PKIT_DRAWN_COMMIT", "0123abcd")
    return standing


def test_the_script_finds_each_piece_of_the_location_the_configuration_records(
    tmp_path: Path,
) -> None:
    _workspace(tmp_path, ["sockets", "showcase"], location="work/visual")
    assert visual_drawings.pieces(tmp_path) == ["showcase", "sockets"]


def test_the_script_takes_the_default_location_where_none_is_recorded(tmp_path: Path) -> None:
    _workspace(tmp_path, ["figure"])
    assert visual_drawings.location(tmp_path) == tmp_path / "visual"
    assert visual_drawings.pieces(tmp_path) == ["figure"]


def test_every_piece_drawn_keeps_each_folder_and_passes(looks: LookStandIn, tmp_path: Path) -> None:
    root = tmp_path / "project"
    _workspace(root, ["one", "two"])
    out = tmp_path / "out"
    assert visual_drawings.main([str(out)]) == 0
    assert sorted(path.name for path in out.iterdir()) == ["one.html", "two.html"]
    assert looks.ran == [(visual_drawings.command(name), root) for name in ("one", "two")]
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "Kept as the artefact `visual-drawings-0123abcd`, of commit `0123abcd`" in summary
    assert "| `one` | drew |" in summary and "| `two` | drew |" in summary


@pytest.mark.usefixtures("looks")
def test_a_stop_fails_the_job_and_its_report_is_kept_with_the_rest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _workspace(tmp_path / "project", ["drawn", "refused", "stopped"])
    out = tmp_path / "out"
    assert visual_drawings.main([str(out)]) == 1
    assert sorted(path.name for path in out.iterdir()) == [
        "drawn.html",
        "refused.html",
        "stopped.html",
    ]
    assert (out / "stopped.html" / "report.json").is_file()
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "| `stopped` | stopped |" in summary and "| `refused` | refused |" in summary
    assert "stopped: a sandbox stopped the browser" in summary
    assert "error: no lock" in summary
    errors = capsys.readouterr().err.splitlines()
    assert errors == [
        "error: the look of `refused` refused",
        "error: the look of `stopped` stopped",
    ]


@pytest.mark.usefixtures("looks")
def test_a_workspace_with_no_piece_draws_nothing_and_passes(tmp_path: Path) -> None:
    _workspace(tmp_path / "project", [])
    out = tmp_path / "out"
    assert visual_drawings.main([str(out)]) == 0
    assert out.is_dir() and list(out.iterdir()) == []
    assert "holds no piece" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_the_script_takes_one_folder_to_keep_the_drawings_in() -> None:
    assert visual_drawings.main([]) == 2


# --- the selection (ADR-114) ------------------------------------------------------------


def _selector(workflow: dict[str, Any]) -> dict[str, Any]:
    return _by_id(_job(workflow, "decide"), "select")


class Selector(Decider):
    """A clone of an `origin` whose base branch, `main` by default, holds the selector
    or not."""

    def __init__(self, root: Path, *, base_has_selector: bool, base: str = "main") -> None:
        super().__init__(root, base_has_decider=True, base=base)
        if base_has_selector:
            origin = root / "origin"
            (origin / "scripts" / "suite_selection").mkdir()
            (origin / "scripts" / "suite_selection" / "__init__.py").write_text("# the base's\n")
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(origin)]
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "selector"], check=True)
            subprocess.run(["git", "-C", str(self.checkout), "fetch", "-q"], check=True)
        self.env["PKIT_SELECTOR_BASE"] = base


def test_the_selector_runs_on_a_pull_request_alone_holds_the_token_and_fails_nothing(
    workflow,
) -> None:
    select = _selector(workflow)
    assert select["name"] == github.SELECT_STEP
    assert _job(workflow, "decide")["name"] == github.DECIDE_JOB
    assert select["if"] == "github.event_name == 'pull_request'"
    assert select["continue-on-error"] is True
    assert select["env"] == {
        "GH_TOKEN": "${{ github.token }}",
        "PKIT_SELECTOR_BASE": "${{ github.event.pull_request.base.ref }}",
    }


@pytest.mark.parametrize("base", BASES)
def test_the_base_s_selector_selects_in_the_base_s_tree_against_this_checkout(
    workflow, tmp_path: Path, base: str
) -> None:
    selector = Selector(tmp_path, base_has_selector=True, base=base)

    done = selector.run(_selector(workflow)["run"], "pull_request")

    assert done.returncode == 0, done.stderr
    copy = selector.temp / "selector"
    assert (copy / "scripts" / "suite_selection" / "__init__.py").read_text() == "# the base's\n"
    assert selector.ran() == [
        f"{copy}|run --project {copy} --frozen python -m scripts.suite_selection select "
        f"--checkout {selector.checkout} --out {selector.temp}/test-selection"
    ]


def test_a_base_with_no_selector_runs_the_whole_suite_and_says_so(workflow, tmp_path: Path) -> None:
    selector = Selector(tmp_path, base_has_selector=False)

    done = selector.run(_selector(workflow)["run"], "pull_request")

    assert done.returncode == 0, done.stderr
    assert selector.ran() == []
    assert "no selector" in selector.summary.read_text()
    assert selector.output.read_text() == "main=unknown\n"


def test_the_selection_is_kept_for_every_part_and_for_the_finder_of_misses(workflow) -> None:
    keep = _step(_job(workflow, "decide"), "Keep the selection")
    assert keep["uses"] == "actions/upload-artifact@v4"
    assert keep["if"] == (
        "github.event_name == 'pull_request' && steps.select.outputs.selection != ''"
    )
    assert keep["with"]["name"] == document.ARTIFACT
    assert keep["with"]["path"] == f"${{{{ runner.temp }}}}/test-selection/{document.FILE}"
    assert keep["with"]["retention-days"] == 90


def test_the_slices_and_the_remainder_fetch_the_selection_on_a_pull_request_alone(
    workflow,
) -> None:
    fetched = {
        "rest": (
            "github.event_name == 'pull_request' && needs.decide.outputs.form != 'short' "
            "&& needs.decide.outputs.selection != ''"
        ),
        **{
            name: "github.event_name == 'pull_request' && needs.decide.outputs.selection != ''"
            for name in SLICE_JOBS
        },
    }
    for name, condition in fetched.items():
        fetch = _step(_job(workflow, name), "Fetch the test selection")
        assert fetch["uses"] == "actions/download-artifact@v4"
        assert fetch["if"] == condition
        assert fetch["with"] == {
            "name": document.ARTIFACT,
            "path": "${{ runner.temp }}/test-selection",
        }
    assert SELECTION_FILE.endswith(f"/test-selection/{document.FILE}', runner.temp) || '' }}}}")


def test_the_finder_of_misses_runs_after_a_push_whose_tests_did_not_pass(workflow) -> None:
    misses = _job(workflow, MISSES)
    assert misses["needs"] == ["decide", "rest", *SLICE_JOBS]
    failed = " || ".join(f"needs.{name}.result != 'success'" for name in [*SLICE_JOBS, "rest"])
    assert misses["if"] == f"${{{{ always() && github.event_name == 'push' && ({failed}) }}}}"
    assert MISSES not in _job(workflow, "checks")["needs"]
    rerun = _step(misses, "Run the tests that failed once more")
    assert "env" in rerun and "GH_TOKEN" not in rerun["env"]
    assert "misses rerun" in rerun["run"]
    judge = _step(misses, "Judge the tests that failed twice")
    assert judge["env"] == {"GH_TOKEN": "${{ github.token }}"}
    keep = _step(misses, "Keep the miss")
    assert keep["with"]["name"] == github.MISS_ARTIFACT
    assert keep["with"]["path"] == "${{ runner.temp }}/misses/miss.json"


def test_the_remainder_keeps_its_reports_on_a_push_for_the_finder_of_misses(workflow) -> None:
    keep = _step(_job(workflow, "rest"), "Keep the remainder's test reports")
    assert keep["if"] == "${{ !cancelled() && github.event_name == 'push' }}"
    assert keep["with"]["name"].startswith("test-")
    fetch = _step(_job(workflow, MISSES), "Fetch the parts' test reports")
    assert fetch["with"]["pattern"] == "test-*"


def test_the_finder_of_misses_reads_each_part_s_report_from_the_artifact_it_keeps(
    workflow,
) -> None:
    """A part is judged by its own report, so each is named by the job that kept it."""
    kept = {
        "rest": _step(_job(workflow, "rest"), "Keep the remainder's test reports"),
        **{name: _step(_job(workflow, name), "Keep the slice's test times") for name in SLICE_JOBS},
    }
    rerun = _step(_job(workflow, MISSES), "Run the tests that failed once more")["run"]
    for part, keep in kept.items():
        assert TEST_PART.fullmatch(part)
        name = keep["with"]["name"]
        assert f'--report {part}="$RUNNER_TEMP/reports/{name}"' in rerun
    assert rerun.count("--report ") == len(kept)


# --- the traced run (ADR-114 point 2) -----------------------------------------------------


@pytest.fixture(scope="module")
def traced() -> dict[str, Any]:
    return YAML(typ="safe").load(TRACED.read_text(encoding="utf-8"))


def test_the_traced_run_runs_on_each_push_to_main_one_at_a_time(traced) -> None:
    assert f".github/workflows/{TRACED.name}" == github.TRACED_WORKFLOW
    assert traced["on"] == {"push": {"branches": [github.MAIN]}}
    assert traced["concurrency"] == {"group": "test-reach", "cancel-in-progress": False}
    for job in traced["jobs"].values():
        assert job["permissions"] == {"contents": "read"}


def test_the_traced_run_keeps_a_map_only_once_every_part_passed(traced) -> None:
    trace, built = traced["jobs"]["trace"], traced["jobs"]["map"]
    parts = trace["strategy"]["matrix"]["part"]
    assert parts == ["1/5", "2/5", "3/5", "4/5", "5/5", "serial"]
    assert trace["strategy"]["fail-fast"] is False
    assert built["needs"] == "trace"
    assert "if" not in built
    command = _step(built, "Build the map")["run"]
    assert f"--parts {len(parts)}" in command
    keep = _step(built, "Keep the map")
    assert keep["with"]["name"] == github.MAP_ARTIFACT
    assert keep["with"]["path"].endswith(f"/{reach_map.MAP_FILE}")
    assert keep["with"]["if-no-files-found"] == "error"


def test_the_traced_parts_run_the_suite_as_the_slices_cut_it_and_the_serial_tests_alone(
    traced, tmp_path: Path
) -> None:
    step = _step(traced["jobs"]["trace"], "Run the part traced")
    assert step["env"] == {"PKIT_PART": "${{ matrix.part }}"}
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "uv").write_text(STUB_UV)
    (bin_dir / "uv").chmod(0o755)
    log = tmp_path / "uv.log"
    for part in traced["jobs"]["trace"]["strategy"]["matrix"]["part"]:
        env = {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "STUB_LOG": str(log),
            "RUNNER_TEMP": str(tmp_path),
            "PKIT_PART": part,
        }
        assert _shell(step["run"], tmp_path, env).returncode == 0
    ran = [line.partition("|")[2] for line in log.read_text().splitlines()]
    records = f"--out {tmp_path}/records"
    assert ran == [
        *(
            f"run python -m tests.reach run {records} -- -q -n auto -m not serial --shard={i}/5"
            for i in range(1, 6)
        ),
        f"run python -m tests.reach run {records} --allow-empty -- -q -m serial",
    ]


# --- a part and the verdict, with a selection (ADR-114) ------------------------------------


def test_a_slice_whose_share_the_selection_emptied_passes_and_says_what_it_left_out(
    tmp_path: Path,
) -> None:
    part = Part(tmp_path)
    part.report("parallel", {"tests": {}, "failed": []}, {**CUT, "held": 0, "left_out": 40})

    assert part.run("--shard", "1/2") == 0

    said = dict(part.outputs())
    assert said["passed"] == f"check.sh --shard 1/2 {DIGEST}"
    assert (said["share"], said["left_out"]) == ("0", "40")
    assert "The selection left out 40 more" in part.summary.read_text()


def test_a_slice_that_ran_nothing_and_left_out_nothing_does_not_pass(tmp_path: Path) -> None:
    part = Part(tmp_path)
    part.report("parallel", {"tests": {}, "failed": []}, {**CUT, "held": 0, "left_out": 0})

    assert part.run("--shard", "1/2") == 1
    assert "passed" not in dict(part.outputs())


def test_a_part_names_each_would_be_miss_and_fails_nothing_for_it(tmp_path: Path) -> None:
    part = Part(tmp_path)
    missed = "tests/test_a.py::test_y"
    part.report("serial", {"tests": {missed: 1.0}, "failed": [], "would_be_missed": [missed]})

    assert part.run("--rest") == 0

    summary = part.summary.read_text()
    assert "Would-be misses (1)" in summary
    assert f"`{missed}`" in summary


@pytest.mark.parametrize("event", ["merge_group", "push"])
def test_a_run_that_selected_on_another_event_than_a_pull_request_fails(event: str) -> None:
    needs = _needs(event)
    needs["decide"]["outputs"]["selection"] = ci_parts.SELECTED

    found = _verdict("full", needs, event)

    assert not found.passed
    assert "only a pull request's run may" in found.summary


def test_a_pull_request_s_run_that_selected_passes_and_says_it_selected() -> None:
    needs = _needs("pull_request")
    needs["decide"]["outputs"]["selection"] = ci_parts.SELECTED

    found = _verdict("full", needs, "pull_request")

    assert found.passed, found.summary
    assert "The run selected its tests" in found.summary
