"""The signs project-management reads in a change, between the default branch's tip and
the state the change's merge would leave
([project-management:DEC-109-merges-on-the-setting] point 5).

Each test commits a change to a small project whose setting hands merges on, has the
backbone answer for it, and reads the signs from that answer and from git.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.delegation_project import CONFIG, LAND, project, push
from tests.in_process import load, route_pkit

(signs, delegation_levels, backbone) = load(
    "project-management", "change_signs", "delegation_levels", "backbone"
)

PM_CONFIG = ".pkit/capabilities/project-management/project/config.yaml"
MANIFEST = ".pkit/manifest.yaml"
RULES = ".pkit/capabilities/panel/review-contributions.yaml"
CHECKS = ".github/workflows/checks.yml"
KINDS = "docs/pkit/fillers/pkit/good-practice/kinds.yaml"

REVIEW = """\
review:
  mode: human
  agents:
    readings: {pm-reviewer: 3}
    local_registered:
      - name: pm-reviewer
      - name: house-reviewer
    remote_registered:
      - github_login: a-bot
"""

PANEL = """\
schema_version: 1
contributions:
  - floor: touches-code
    reviewer: code-reviewer
    readings: 2
    focuses:
      - {name: the task, text: Check the task.}
      - {name: breaks, text: Break it.}
  - floor: touches-code
    reviewer: security-reviewer
"""

WORKFLOW = """\
name: checks
on:
  pull_request:
    branches: [main]
  push:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Lint
        run: lint
      - name: Test
        run: pytest
  build:
    runs-on: ubuntu-latest
    steps:
      - run: make
"""

BASE = {
    PM_CONFIG: REVIEW,
    MANIFEST: "components:\n  - {kind: capability, name: panel}\n",
    RULES: PANEL,
    CHECKS: WORKFLOW,
    KINDS: "schema_version: 1\nvalue: {library: {covers: [src/**]}}\n",
    "tests/test_refund.py": "".join(f"def test_{n}(): assert {n}\n" for n in range(9)),
}

Files = Mapping[str, str | None]
Found = Callable[..., dict[str, Any]]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    route_pkit(monkeypatch, backbone)
    made = project(tmp_path, LAND)
    made.commit("reviews and checks", BASE)
    push(made)
    return made


@pytest.fixture
def found(repo: GitRepo) -> Found:
    """The signs a change of `files` shows, by name; `before` lands on the tip first."""

    def read(files: Files, *, before: Files | None = None) -> dict[str, Any]:
        if before:
            repo.commit("before", before)
            push(repo)
        repo.checkout("work", create=True)
        head = repo.commit("the change", files)
        repo.checkout("main")
        levels = delegation_levels.read("main", head, cwd=repo.root)
        return {sign.sign: sign for sign in signs.read(levels, repo.root)}

    return read


def _what(found: Mapping[str, Any], sign: str) -> tuple[str, ...]:
    """What the one sign a change shows found, read, and nothing beside it."""
    assert list(found) == [sign]
    assert found[sign].read
    return found[sign].what


def test_a_change_that_takes_nothing_away_shows_no_sign(found: Found) -> None:
    adds = {
        "src/app.py": "app = 2\n",
        "tests/test_refund.py": "def test_other(): ...\n",
        "tests/test_more.py": "def test_more(): ...\n",
        PM_CONFIG: REVIEW.replace("3}", "4}") + "waits_checks: true\n",
        RULES: PANEL + "  - {match: {type: '*'}, reviewer: docs-reviewer}\n",
        CHECKS: "# A comment.\n"
        + WORKFLOW.replace("  push:\n", "").replace(
            "      - name: Test\n", "      - run: types\n      - name: Test\n"
        )
        + "  more:\n    runs-on: ubuntu-latest\n    steps: [{run: more}]\n",
    }
    assert found(adds) == {}


def test_signs_are_read_against_the_tip_and_not_where_the_change_left_it(
    repo: GitRepo, found: Found
) -> None:
    """A workflow that landed after the change was cut is not one the change removes."""
    repo.checkout("work", create=True)
    head = repo.commit("the change", {"src/app.py": "app = 2\n"})
    repo.checkout("main")
    repo.commit("landed since", {".github/workflows/more.yml": WORKFLOW})
    push(repo)
    levels = delegation_levels.read("main", head, cwd=repo.root)
    assert signs.read(levels, repo.root) == ()


# --- a test ------------------------------------------------------------------------------


def test_a_deleted_test_is_gone(found: Found) -> None:
    sign = found({"tests/test_refund.py": None})[signs.TEST_GONE]
    assert sign.says == "This change deletes tests/test_refund.py."
    assert sign.loosens


def test_a_moved_test_is_gone_only_where_the_project_keeps_no_tests(found: Found) -> None:
    text = BASE["tests/test_refund.py"]
    assert found({"tests/test_refund.py": None, "tests/pay/test_refund.py": text}) == {}


def test_a_test_moved_out_of_the_tests_is_gone(found: Found) -> None:
    gone = found({"tests/test_refund.py": None, "old/refund.py": BASE["tests/test_refund.py"]})
    assert _what(gone, signs.TEST_GONE) == (
        "moves tests/test_refund.py to old/refund.py, where the project keeps no tests",
    )


def test_where_the_setting_says_no_tests_the_sign_cannot_be_read(
    found: Found, repo: GitRepo
) -> None:
    untold = LAND.replace('  tests: ["tests/**"]\n', "")
    sign = found({"tests/test_refund.py": None}, before={CONFIG: untold})[signs.TEST_GONE]
    assert not sign.read
    assert "does not say where the project's tests lie" in sign.says


# --- a reviewer --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("files", "said"),
    [
        pytest.param(
            {PM_CONFIG: REVIEW.replace("      - name: house-reviewer\n", "")},
            "drops the reviewer `house-reviewer` the project registers",
            id="registered",
        ),
        pytest.param(
            {PM_CONFIG: REVIEW.replace("a-bot", "b-bot")},
            "drops the reviewer `a-bot`, which posts its own verdicts",
            id="remote",
        ),
        pytest.param(
            {PM_CONFIG: REVIEW.replace("human", "agent")},
            "hands a person's review to agents",
            id="mode",
        ),
        pytest.param(
            {PM_CONFIG: REVIEW.replace("3}", "1}")},
            "has the reviewer `pm-reviewer` read a change once instead of 3 times",
            id="readings",
        ),
        pytest.param(
            {
                PM_CONFIG: REVIEW.replace(
                    "    readings",
                    "    focuses: {code-reviewer: [the task, {name: b, text: c}]}\n    readings",
                )
            },
            'drops the reading of the reviewer `code-reviewer` for "breaks"',
            id="focus",
        ),
        pytest.param(
            {
                PM_CONFIG: REVIEW
                + "    contributed_opt_out:\n"
                + "      - {capability: panel, reviewer: security-reviewer, reason: Elsewhere.}\n"
            },
            "opts out of the reviewer `security-reviewer` that panel requires",
            id="opt-out",
        ),
        pytest.param(
            {PM_CONFIG: REVIEW + "  floors: {not_code: ['src/**']}\n"},
            "changes which files count as no code, and so which changes need a reviewer of code",
            id="not-code",
        ),
        pytest.param(
            {RULES: PANEL.replace("Break it.", "Skim it.")},
            "alters a rule by which panel requires the reviewer `code-reviewer`",
            id="rule-altered",
        ),
        pytest.param(
            {RULES: PANEL.partition("  - floor: touches-code\n    reviewer: security")[0]},
            "drops a rule by which panel requires the reviewer `security-reviewer`",
            id="rule-dropped",
        ),
    ],
)
def test_a_reviewer_or_a_reading_is_gone(found: Found, files: Files, said: str) -> None:
    assert _what(found(files), signs.REVIEWER_GONE) == (said,)


def test_a_component_taken_out_takes_its_reviewers_with_it(found: Found) -> None:
    gone = _what(found({MANIFEST: "components: []\n"}), signs.REVIEWER_GONE)
    assert [what.rpartition(" ")[2] for what in gone] == ["`code-reviewer`", "`security-reviewer`"]


@pytest.mark.parametrize(
    "files",
    [{PM_CONFIG: "review: [\n"}, {RULES: "contributions: 5\n"}, {MANIFEST: "- one\n"}],
    ids=["config", "rules", "manifest"],
)
def test_reviewers_that_cannot_be_read_are_never_read_as_there(found: Found, files: Files) -> None:
    sign = found(files)[signs.REVIEWER_GONE]
    assert not sign.read
    assert sign.says.startswith("Whether this change takes a reviewer away cannot be read: ")


# --- a check -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("workflow", "said"),
    [
        pytest.param(None, f"removes the workflow {CHECKS}", id="workflow"),
        pytest.param(
            WORKFLOW.replace("  pull_request:\n    branches: [main]\n", ""),
            f"removes the trigger `pull_request` of {CHECKS}",
            id="trigger-removed",
        ),
        pytest.param(
            WORKFLOW.replace("[main]", "[other]"),
            f"alters the trigger `pull_request` of {CHECKS}",
            id="trigger-altered",
        ),
        pytest.param(
            WORKFLOW + "env: {SKIP: 1}\n",
            f"alters `env` for the whole of {CHECKS}",
            id="whole",
        ),
        pytest.param(
            WORKFLOW.partition("  build:")[0], f"removes the job `build` of {CHECKS}", id="job"
        ),
        pytest.param(
            WORKFLOW.replace("  build:\n", "  build:\n    continue-on-error: true\n"),
            f"alters the job `build` of {CHECKS}",
            id="job-altered",
        ),
        pytest.param(
            WORKFLOW.replace("      - name: Lint\n        run: lint\n", ""),
            f"removes the step `Lint` in the job `test` of {CHECKS}",
            id="step",
        ),
        pytest.param(
            WORKFLOW.replace("run: pytest", "run: pytest || true"),
            f"alters or moves the step `Test` in the job `test` of {CHECKS}",
            id="step-altered",
        ),
    ],
)
def test_a_check_is_gone(found: Found, workflow: str | None, said: str) -> None:
    assert _what(found({CHECKS: workflow}), signs.CHECK_GONE) == (said,)


def test_a_workflow_that_only_takes_another_name_is_still_there(found: Found) -> None:
    assert found({CHECKS: None, ".github/workflows/all.yaml": WORKFLOW}) == {}


def test_a_workflow_that_leaves_its_folder_is_gone(found: Found) -> None:
    gone = found({CHECKS: None, "old/checks.yml": WORKFLOW})
    assert _what(gone, signs.CHECK_GONE) == (f"removes the workflow {CHECKS}",)


@pytest.mark.parametrize("workflow", ["jobs: [\n", "on: push\n", "on: push\njobs: {a: 1}\n"])
def test_a_workflow_that_cannot_be_read_is_never_read_as_there(found: Found, workflow: str) -> None:
    assert not found({CHECKS: workflow})[signs.CHECK_GONE].read


# --- what always waits -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("before", "after"),
    [
        pytest.param("", "fixers: {keeper: {granted: [page]}}\n", id="given"),
        pytest.param("fixers: {keeper: {granted: [page]}}\n", "", id="withdrawn"),
        pytest.param("", "sync_board: {adds_with_no_terminal: true}\n", id="switch-on"),
        pytest.param("sync_board: {adds_with_no_terminal: true}\n", "", id="switch-off"),
    ],
)
def test_a_changed_consent_waits_at_every_step(found: Found, before: str, after: str) -> None:
    other = "waits_checks: true\n"
    signed = found({PM_CONFIG: REVIEW + after}, before={PM_CONFIG: REVIEW + other + before})
    assert len(_what(signed, signs.CONSENT_CHANGED)) == 1
    assert not signed[signs.CONSENT_CHANGED].loosens


@pytest.mark.parametrize("kinds", [None, "schema_version: 1\nvalue: {}\n"], ids=["gone", "other"])
def test_a_changed_declaration_of_kinds_waits_at_every_step(
    found: Found, kinds: str | None
) -> None:
    signed = found({KINDS: kinds})
    assert _what(signed, signs.KINDS_CHANGED)
    assert not signed[signs.KINDS_CHANGED].loosens


def test_the_declaration_of_kinds_is_read_under_the_root_the_project_names(found: Found) -> None:
    moved = LAND + "docs: {internal: tech/}\n"
    under = KINDS.replace("docs/", "tech/", 1)
    before = {CONFIG: moved, KINDS: None, under: BASE[KINDS]}
    assert list(found({under: "value: {}\n"}, before=before)) == [signs.KINDS_CHANGED]


def test_a_moved_root_alone_leaves_the_declaration_of_kinds_behind(found: Found) -> None:
    signed = found({CONFIG: LAND + "docs: {internal: tech/}\n"})
    assert _what(signed, signs.KINDS_CHANGED)


def test_a_declaration_of_kinds_moved_whole_with_its_root_is_no_change(found: Found) -> None:
    under = KINDS.replace("docs/", "tech/", 1)
    moved = {CONFIG: LAND + "docs: {internal: tech/}\n", KINDS: None, under: BASE[KINDS]}
    assert signs.KINDS_CHANGED not in found(moved)


def test_where_the_declaration_of_kinds_lies_is_unread_where_the_configuration_is(
    found: Found,
) -> None:
    sign = found({CONFIG: "docs: [\n"})[signs.KINDS_CHANGED]
    assert not sign.read
    assert "the state its merge would leave" in sign.says


# --- the sentence ------------------------------------------------------------------------


def test_a_sentence_names_five_things_and_counts_the_rest(found: Found) -> None:
    many = {f"tests/test_{n}.py": f"def test(): return {n}\n" for n in range(7)}
    sign = found(dict.fromkeys(many), before=many)[signs.TEST_GONE]
    assert len(sign.what) == 7
    assert sign.says.endswith("deletes tests/test_4.py and does 2 more such things.")


def test_a_tree_git_cannot_read_leaves_every_sign_but_the_tests_unread(
    repo: GitRepo, found: Found
) -> None:
    found({"src/app.py": "app = 2\n"})
    levels = delegation_levels.read("main", "work", cwd=repo.root)
    unread = signs.read(replace(levels, tip="0" * 40), repo.root)
    assert {sign.sign for sign in unread if not sign.read} == {
        signs.REVIEWER_GONE,
        signs.CHECK_GONE,
        signs.CONSENT_CHANGED,
        signs.KINDS_CHANGED,
    }
