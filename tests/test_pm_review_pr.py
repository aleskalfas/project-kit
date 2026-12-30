"""Tests for `review-pr` (DEC-028 local-agent invocation + DEC-032 resolved set)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import MappingProxyType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
SCRIPT = SCRIPTS_DIR / "review-pr.py"
RC_PATH = SCRIPTS_DIR / "_lib" / "review_contributions.py"


@pytest.fixture(scope="module")
def rpr():
    lib_dir = SCRIPT.parent
    sys.path.insert(0, str(lib_dir))
    spec = importlib.util.spec_from_file_location("pm_review_pr_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_review_pr_under_test"] = module
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(lib_dir))


@pytest.fixture(scope="module")
def rc():
    lib_dir = SCRIPT.parent
    inserted = str(lib_dir) not in sys.path
    if inserted:
        sys.path.insert(0, str(lib_dir))
    try:
        spec = importlib.util.spec_from_file_location("pm_rc_for_review_pr", RC_PATH)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules["pm_rc_for_review_pr"] = module
        spec.loader.exec_module(module)
        yield module
    finally:
        if inserted and str(lib_dir) in sys.path:
            sys.path.remove(str(lib_dir))


def _mark_bootstrapped(cap_root: Path) -> None:
    """Make a staged tree look like the bootstrapped project it stands in for.

    Every pm verb except the five setup/diagnosis ones refuses a project with no
    bootstrap stamp or no adopter config (the #747 prerequisite gate); a staged
    tree standing in for a live project is a bootstrapped one. The config is
    seeded only when absent, so a test that stages its own keeps it, and the
    stamp is left unbound (`repo:` null) so no git remote is needed in a tmp tree.
    """
    project = cap_root / "project"
    project.mkdir(parents=True, exist_ok=True)
    config = project / "config.yaml"
    if not config.is_file():
        config.write_text(
            "schema_version: 1\ndefault_branch: main\nworkstreams: []\n",
            encoding="utf-8",
        )
    (project / "bootstrap-stamp.yaml").write_text(
        "schema_version: 1\n"
        "bootstrap:\n"
        "  completed_at: '2026-01-01T00:00:00+00:00'\n"
        "  capability_version: 0.0.0-test\n"
        "  by: bootstrap\n"
        "  repo:\n",
        encoding="utf-8",
    )


# ---- _format_verdict_comment ------------------------------------


def test_format_verdict_approved(rpr) -> None:
    out = rpr._format_verdict_comment("critic", "APPROVED", "")
    # First line is the gate grammar; the verdict marker (#593) is appended.
    assert out.split("\n", 1)[0] == "Reviewer agent (local, critic): APPROVED"
    assert "<!-- pkit-verdict -->" in out


def test_format_verdict_with_body(rpr) -> None:
    out = rpr._format_verdict_comment(
        "critic",
        "CHANGES_REQUESTED",
        "Three findings:\n1. fix X\n2. fix Y",
    )
    assert out.startswith("Reviewer agent (local, critic): CHANGES_REQUESTED\n\n")
    assert "Three findings" in out
    assert "<!-- pkit-verdict -->" in out


def test_format_verdict_strips_blank_body(rpr) -> None:
    """Whitespace-only body is omitted; the verdict marker is still appended."""
    out = rpr._format_verdict_comment("critic", "APPROVED", "  \n  \n")
    assert out.split("\n", 1)[0] == "Reviewer agent (local, critic): APPROVED"
    assert "<!-- pkit-verdict -->" in out


# ---- _invoke_agent verdict scan (DEC-028 grammar, anywhere in output) ----
#
# The parser must find the FIRST line matching the DEC-028 local-path verdict
# grammar anywhere in the agent's output — not require it on line 1. LLM
# reviewers non-deterministically emit preamble, so a line-1-only parse failed
# intermittently and posted no verdict, stalling the merge (issue #355).


def _stub_claude(rpr, monkeypatch, stdout, *, returncode=0, stderr=""):
    """Make the reviewer's run finish with `returncode` and print `stdout`.

    The run is the backbone's (`_lib.agent_runs`, ADR-066); the harness's
    command line is the adapter's runner's, tested in
    `test_claude_code_run_agent.py`."""
    run = rpr.agent_runs.AgentRun(
        rpr.agent_runs.FINISHED, exit_code=returncode, output=stdout, diagnostics=stderr
    )
    monkeypatch.setattr(rpr.agent_runs, "run_agent", lambda *_args, **_kwargs: run)


def test_invoke_verdict_on_first_line(rpr, monkeypatch) -> None:
    """Regression: a verdict on line 1 still parses (the happy path)."""
    out = "Reviewer agent (local, reviewer): APPROVED\n\nLooks good."
    _stub_claude(rpr, monkeypatch, out)
    verdict, body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict == "APPROVED"
    assert body == "\nLooks good."


def test_invoke_verdict_after_preamble(rpr, monkeypatch) -> None:
    """The fix: a verdict preceded by LLM preamble is still found."""
    out = (
        "Let me review this PR.\n"
        "Here is my assessment of the diff:\n"
        "\n"
        "Reviewer agent (local, reviewer): CHANGES_REQUESTED\n"
        "\n"
        "Finding: fix the off-by-one in foo()."
    )
    _stub_claude(rpr, monkeypatch, out)
    verdict, body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict == "CHANGES_REQUESTED"
    assert body == "\nFinding: fix the off-by-one in foo()."


def test_invoke_verdict_line_tolerates_surrounding_whitespace(rpr, monkeypatch) -> None:
    out = "   Reviewer agent (local, reviewer): APPROVED   \n"
    _stub_claude(rpr, monkeypatch, out)
    verdict, _body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict == "APPROVED"


def test_invoke_first_match_wins(rpr, monkeypatch) -> None:
    """Multi-match precedence: the FIRST matching line is the verdict."""
    out = (
        "Reviewer agent (local, reviewer): APPROVED\n"
        "On reflection:\n"
        "Reviewer agent (local, reviewer): CHANGES_REQUESTED\n"
    )
    _stub_claude(rpr, monkeypatch, out)
    verdict, _body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict == "APPROVED"


def test_invoke_no_match_fails_closed_and_surfaces_full_output(
    rpr,
    monkeypatch,
    capsys,
) -> None:
    """No grammar match anywhere → no verdict (caller posts nothing), and the
    FULL agent output is surfaced to the operator for debugging."""
    out = "I reviewed the PR but forgot to emit the verdict line.\nSorry!"
    _stub_claude(rpr, monkeypatch, out)
    verdict, body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict is None
    assert body == ""
    err = capsys.readouterr().err
    assert "no DEC-028 verdict line found" in err
    # Full output present, not a truncated first line.
    assert "forgot to emit the verdict line" in err
    assert "Sorry!" in err


def test_invoke_verdict_pinned_to_invoked_agent_name(rpr, monkeypatch) -> None:
    """A verdict line naming a DIFFERENT agent does not satisfy the parse —
    review-pr only accepts a verdict from the agent it invoked."""
    out = "Reviewer agent (local, other-agent): APPROVED\n"
    _stub_claude(rpr, monkeypatch, out)
    verdict, _body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict is None


def test_invoke_nonzero_exit_returns_no_verdict(rpr, monkeypatch) -> None:
    _stub_claude(rpr, monkeypatch, "", returncode=1, stderr="boom")
    verdict, _body = rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert verdict is None


# ---- per-agent reviewer timeout (issue #766) --------------------
#
# Precedence: --timeout flag > PKIT_REVIEW_AGENT_TIMEOUT env var > default 1200.
# The default is a generous ceiling (reviewer runs are slow and variable,
# observed 300s to >600s); it was raised 300s → 600s → 1200s as the ceiling
# kept getting hit. A single uniform value applies to every reviewer.


def test_timeout_default_is_1200(rpr) -> None:
    assert rpr.DEFAULT_AGENT_TIMEOUT == 1200
    assert rpr._resolve_agent_timeout(None, {}) == 1200


def test_timeout_env_overrides_default(rpr) -> None:
    env = {rpr.AGENT_TIMEOUT_ENV: "900"}
    assert rpr._resolve_agent_timeout(None, env) == 900


def test_timeout_flag_overrides_env(rpr) -> None:
    env = {rpr.AGENT_TIMEOUT_ENV: "900"}
    assert rpr._resolve_agent_timeout("450", env) == 450


def test_timeout_empty_env_falls_back_to_default(rpr) -> None:
    # An unset-but-present (empty string) env var is treated as absent.
    assert rpr._resolve_agent_timeout(None, {rpr.AGENT_TIMEOUT_ENV: ""}) == 1200


@pytest.mark.parametrize("bad", ["abc", "12.5", ""])
def test_timeout_invalid_flag_non_integer_errors(rpr, bad) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_timeout(bad, {})
    assert "--timeout" in str(exc.value)


@pytest.mark.parametrize("bad", ["0", "-1", "-600"])
def test_timeout_non_positive_flag_errors(rpr, bad) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_timeout(bad, {})
    assert "positive" in str(exc.value)


def test_timeout_invalid_env_errors_and_names_env(rpr) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_timeout(None, {rpr.AGENT_TIMEOUT_ENV: "nope"})
    assert rpr.AGENT_TIMEOUT_ENV in str(exc.value)


def test_timeout_above_a_week_errors_before_any_run(rpr) -> None:
    """The backbone's run command takes a limit of at most a week, so a longer
    timeout is refused up front rather than refused once per reviewer."""
    week = rpr.agent_runs.MAX_LIMIT_SECONDS
    assert rpr._resolve_agent_timeout(str(week), {}) == week
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_timeout(str(week + 1), {})
    assert "--timeout" in str(exc.value)
    assert "at most 604800 seconds" in str(exc.value)


def test_invoke_agent_passes_timeout_as_the_runs_limit(rpr, monkeypatch) -> None:
    """The resolved timeout reaches the run as its limit."""
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, folder=REPO_ROOT)
    assert captured["limit_seconds"] == 720


def test_invoke_agent_defaults_timeout_to_1200(rpr, monkeypatch) -> None:
    """Omitting the timeout arg uses the raised default, not the old 300/600."""
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT)
    assert captured["limit_seconds"] == 1200


# ---- _post_comment ----------------------------------------------


def test_post_comment_returns_false_on_none_pr(rpr) -> None:
    assert rpr._post_comment(None, "body", {}) is False


def test_post_comment_propagates_gh_failure(rpr, monkeypatch, capsys) -> None:
    def fake_gh_run(args, config, **kwargs):
        import subprocess

        return subprocess.CompletedProcess(
            args=args,
            returncode=1,
            stdout="",
            stderr="not authorised",
        )

    monkeypatch.setattr(rpr, "gh_run", fake_gh_run)
    assert rpr._post_comment(99, "body", {}) is False
    assert "not authorised" in capsys.readouterr().err


def test_post_comment_success(rpr, monkeypatch) -> None:
    def fake_gh_run(args, config, **kwargs):
        import subprocess

        return subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(rpr, "gh_run", fake_gh_run)
    assert rpr._post_comment(99, "body", {}) is True


# ---- _resolution_error_message (fail-closed surfacing) --------------


def test_resolution_error_collection_names_capability(rpr, rc) -> None:
    err = rc.ContributionError(
        rc.ERROR_UNDEPLOYED_AGENT,
        "ux-ui-design",
        "design-reviewer is not deployed",
    )
    collection = rc.ContributionCollection(rules=(), errors=(err,))
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_COLLECTION,
            message="collection failed",
            collection=collection,
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert "ux-ui-design" in msg
    assert "not deployed" in msg


def test_resolution_error_opt_out_names_the_entry(rpr) -> None:
    """An invalid contribution opt-out (#148) names the offending entry and
    points at the config key — not the transient-gh remediation."""
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_OPT_OUT,
            message="the reviewer-contribution opt-out list is invalid",
            details=(
                "review.agents.contributed_opt_out[0]: capability "
                "`ux-ui-design` is not an installed capability contributing "
                "reviewer requirements",
            ),
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert "contributed_opt_out[0]" in msg
    assert "`ux-ui-design`" in msg
    assert "review.agents.contributed_opt_out" in msg.split("Remediation:")[1]
    assert "transient" not in msg


def test_resolution_error_closing_issues(rpr, rc) -> None:
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_CLOSING_ISSUES,
            message="gh pr view closingIssuesReferences failed: boom",
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert "boom" in msg


def test_resolution_error_changed_files_asks_for_a_retry(rpr) -> None:
    """A failed changed-files read is a gh failure: retry — and the remedy no
    longer points at closing-issue links, which have nothing to do with it."""
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_CHANGED_FILES,
            message="gh api pulls/99/files failed: HTTP 502",
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "HTTP 502" in msg
    remediation = msg.split("Remediation:")[1]
    assert "retry" in remediation
    assert "changed files" in remediation
    assert "closing-issue" not in remediation


def test_resolution_error_too_many_changed_files_names_the_cause(rpr) -> None:
    """A PR past GitHub's file listing is refused naming that cause and a
    split-or-bypass remedy — not "transient gh failure" (#1188)."""
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_TOO_MANY_CHANGED_FILES,
            message=(
                "PR #99 changes at least 3000 files, the most GitHub lists for "
                "a pull request — its complete changed-file set cannot be read"
            ),
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert "at least 3000 files" in msg
    remediation = msg.split("Remediation:")[1]
    assert "not transient" in remediation
    assert "Split the PR" in remediation
    assert "done-work --bypass" in remediation
    assert "transient gh failure" not in msg


# ---- the reviewer brief (#1188) ---------------------------------------


def test_review_brief_names_the_local_diff_for_a_refused_diff(rpr) -> None:
    """GitHub refuses `gh pr diff` past 300 files, so the brief tells the
    reviewer where else to read the diff: this checkout, from the merge base."""
    brief = rpr._review_brief(
        "reviewer",
        99,
        base="main",
        head="fix/1188-large-prs",
    )
    assert "Review the diff of PR #99" in brief
    assert "`gh pr diff 99`" in brief
    assert "300" in brief
    assert "`git diff origin/main...fix/1188-large-prs`" in brief
    assert "Reviewer agent (local, reviewer): APPROVED" in brief


def test_review_brief_names_the_finding_tags_and_widens_no_remit(rpr) -> None:
    """DEC-028's finding tags (#1405): every local reviewer is told the three
    tags, what each does to the merge, and that they widen no remit."""
    brief = rpr._review_brief("reviewer", 99, base="main", head="HEAD")
    assert rpr.FINDING_TAGS in brief
    for tag in ("`[block]`", "`[person]`", "`[advisory]`"):
        assert f"- {tag} — " in brief
    assert "request changes exactly when you have one" in brief
    assert "It withholds no approval" in brief
    assert "A finding with no tag counts as one" in brief
    assert "`[block] (hard-reject)`" in brief
    assert "The tags widen no remit" in brief


def test_review_brief_names_the_judged_block_its_form_and_its_grade(rpr) -> None:
    """DEC-091 point 1: a reviewer is told a `[block]` may rest on a judgement,
    the form such a block is written in, and where a grade goes after it."""
    brief = rpr._review_brief("reviewer", 99, base="main", head="HEAD")
    assert "`[block] (judged: <the line, as its document words it>)`" in brief
    assert "`[block] (judged: <the line>) (hard-reject)`" in brief


def test_a_reviewer_is_given_the_rulings_on_the_pull_request(rpr, monkeypatch) -> None:
    """DEC-091 point 4: the brief a reviewer is started with tells it where the
    person's rulings on the pull request are, and to raise no finding a ruling
    decided for the builder. It names the commands that post them and the
    marker line they close with, so a reviewer tells one from any other
    comment."""
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, folder=REPO_ROOT, base="main", head="feat/147-x")
    brief = captured["brief"]
    assert "`gh pr view 99 --comments`" in brief
    assert "Raise no finding a ruling decided for the builder" in brief
    assert "`pkit pm contest-block` or `pkit pm rule-contest`" in brief
    assert "`<!-- pkit-judged-block v=1 kind=contest ... -->` or `kind=ruling`" in brief


def test_review_brief_leaves_an_unknown_base_as_a_placeholder(rpr) -> None:
    brief = rpr._review_brief("reviewer", 99, base=None, head="HEAD")
    assert "`git diff origin/<base>...HEAD`" in brief


def test_invoke_agent_sends_the_brief(rpr, monkeypatch) -> None:
    """The brief is what reaches the reviewer session as its prompt."""
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, folder=REPO_ROOT, base="main", head="feat/147-x")
    prompt = captured["brief"]
    assert prompt == rpr._review_brief(
        "reviewer",
        99,
        base="main",
        head="feat/147-x",
    )


def test_find_pr_for_branch_reads_the_base_branch(rpr, monkeypatch) -> None:
    """The PR lookup reads the base branch the brief names."""
    import subprocess

    seen: dict = {}

    def fake_gh_run(args, config, **kwargs):
        seen["args"] = args
        return subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stderr="",
            stdout=_json.dumps(
                [
                    {
                        "number": 99,
                        "isDraft": False,
                        "headRefName": "feat/147-x",
                        "baseRefName": "main",
                    }
                ]
            ),
        )

    monkeypatch.setattr(rpr, "gh_run", fake_gh_run)
    pr = rpr._find_pr_for_branch("feat/147-x", {})
    assert pr["baseRefName"] == "main"
    assert "baseRefName" in seen["args"][seen["args"].index("--json") + 1]


# ---- end-to-end invocation flow (DEC-032 D4) ------------------------
#
# These drive `main()` with the membership / branch / PR / invocation seams
# stubbed, and capture which reviewer names get invoked. The point: the set
# `review-pr` invokes is the RESOLVED required-local set (baseline ∪
# contributed), not just the static baseline.


_REVIEWED = "a" * 40
_MOVED_TO = "b" * 40
_BASE = "c" * 40
#: The change's base, the merge base of `_REVIEWED` and `_BASE` (DEC-098 point 1).
_FORK = "d" * 40


def _wire_main(
    rpr,
    monkeypatch,
    tmp_path,
    *,
    resolution,
    invoked,
    briefed=None,
    fresh=None,
    stale=None,
    unreadable=False,
    argv=(),
    heads=None,
    posted=None,
    native=None,
    verdicts_head="",
    config=None,
    clones=None,
):
    """Stub main()'s seams; record invoked names into `invoked`.

    `resolution` is the Resolution `_resolve_review` returns (so we
    exercise main's loop without the gh round-trips). Each `_invoke_agent`
    call appends the name to `invoked` and returns an APPROVED verdict — the
    reviewers run at once (#1594), so `invoked` is in no set order; the
    deployed-agent file existence check is satisfied by creating the files.
    `briefed`, when given, collects the `(base, head)` each call was passed.

    `fresh` is what the verdict read reports fresh (#1178) — reviewer name →
    token; default none fresh — and `stale` what it reports stale — reviewer
    name → (token, reason) (#1179); `unreadable` makes the read fail instead.
    Each read is recorded in the returned list. `argv` is extra CLI arguments.

    `heads` is the PR head each `_read_tips` call returns, in order, beside
    the base `_BASE` (#1179); default the same head every time. `posted`, when given, collects
    each posted comment body. `native`, when given, enables the native review
    and collects the verdict of each one delivered. `verdicts_head` is the PR
    head the verdict read reports judging the verdicts against. `config` is the
    project's pm config; default one that registers the local reviewer
    `reviewer`. `clones`, when given, collects the reviewer's clone and the
    issue each call was passed.
    """
    from types import SimpleNamespace

    cap_root = tmp_path / ".pkit" / "capabilities" / "project-management"
    cap_root.mkdir(parents=True)
    _mark_bootstrapped(cap_root)
    agents_dir = tmp_path / ".claude" / "agents"
    agents_dir.mkdir(parents=True)
    # Deploy a file for every name in the resolved set.
    if resolution.ok:
        for name in resolution.required_local:
            (agents_dir / f"{name}.md").write_text("agent", encoding="utf-8")

    # A developer may set these once in their own shell, as the README says;
    # a test sets what it needs after wiring the run.
    for variable in (rpr.PARALLEL_ENV, rpr.AGENT_TIMEOUT_ENV, rpr.AGENT_EFFORT_ENV):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(rpr, "resolve_capability_root", lambda arg: cap_root)
    if config is None:
        config = {"review": {"agents": {"local_registered": [{"name": "reviewer"}]}}}
    monkeypatch.setattr(rpr, "load_adopter_config", lambda root: config)
    # The default branch holds a config that sets nothing of the readings (DEC-108 point 3).
    held = rpr.settled_readings.waits_key.Held({}, "origin/main at 1234567")
    monkeypatch.setattr(rpr.settled_readings.waits_key, "held_config", lambda *_a, **_k: held)
    monkeypatch.setattr(rpr, "_read_members", lambda root, loader: [])
    dev = SimpleNamespace(github_login="dev", unresolved_cause=None)
    monkeypatch.setattr(rpr, "resolve_invoker_identity", lambda config: dev)
    monkeypatch.setattr(
        rpr,
        "check_membership",
        lambda members, invoker: SimpleNamespace(allowed=True, refusal_message=""),
    )
    monkeypatch.setattr(rpr.issue_branch, "_local_branches", lambda: ("feat/147-x",))
    monkeypatch.setattr(
        rpr,
        "_find_pr_for_branch",
        lambda branch, config: {"number": 99, "baseRefName": "main"},
    )
    monkeypatch.setattr(rpr, "_head_standing", lambda *a: rpr.head_programs.Standing(_REVIEWED))
    monkeypatch.setattr(
        rpr,
        "_resolve_review",
        lambda pr_number, config, repo_root: rpr.PrReview(
            resolution, author_delta=rpr.author_delta, base_kept=rpr.base_kept
        ),
    )

    def fake_invoke(
        name,
        pr_number,
        config,
        timeout=None,
        effort=None,
        *,
        folder=None,
        base=None,
        head="HEAD",
        sha="",
        say=None,
        confined=False,
        clone=None,
        issue=None,
        base_read=None,
        own_brief="",
        entry=None,
        asked=False,
    ):
        invoked.append(name)
        if briefed is not None:
            briefed.append((base, head))
        if clones is not None:
            clones.append((clone, issue))
        return "APPROVED", "body"

    monkeypatch.setattr(rpr, "_invoke_agent", fake_invoke)

    def fake_post(pr, body, config):
        if posted is not None:
            posted.append(body)
        return True

    monkeypatch.setattr(rpr, "_post_comment", fake_post)
    # The code host answers the change's base the briefs name (DEC-098 point 1), and
    # nothing else a run might ask of it.
    monkeypatch.setattr(
        rpr,
        "gh_run",
        lambda argv, config, check=False: (
            _Proc(0, f"{_FORK}\n") if "/compare/" in " ".join(argv) else _Proc(1, "", "no host")
        ),
    )
    head_reads = iter(heads) if heads is not None else None
    monkeypatch.setattr(
        rpr,
        "_read_tips",
        lambda pr, config: (next(head_reads) if head_reads else _REVIEWED, _BASE),
    )

    reads: list[tuple[int, list[str]]] = []

    def fake_read_states(pr_number, review, config):
        reads.append((pr_number, list(review.resolution.required_local)))
        if unreadable:
            return None
        return rpr._VerdictStates(
            fresh=dict(fresh or {}), stale=dict(stale or {}), head=verdicts_head
        )

    monkeypatch.setattr(rpr, "_read_verdict_states", fake_read_states)
    if native is None:
        # `--no-native` keeps the native-review delivery (a live `gh` call) out.
        argv = ("--no-native", *argv)
    else:
        monkeypatch.setattr(
            rpr,
            "_deliver_native_review",
            lambda pr, verdict, comment, config: native.append(verdict),
        )
    monkeypatch.setattr(sys, "argv", ["review-pr", "147", *argv])
    return reads


def test_no_contribution_single_reviewer_unchanged(rpr, monkeypatch, tmp_path) -> None:
    """No contributions → review-pr invokes the one baseline agent, as today."""
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    rc_code = rpr.main()
    assert rc_code == 0
    assert invoked == ["reviewer"]


def test_each_reviewer_is_briefed_with_the_prs_base_and_branch(
    rpr,
    monkeypatch,
    tmp_path,
) -> None:
    """main hands every reviewer the PR's base and its branch, so the brief's
    local-diff fallback names the real range (#1188)."""
    resolution = rpr.Resolution(
        required_local=("reviewer", "code-reviewer"),
        contributed_by={"code-reviewer": "software-engineering"},
    )
    invoked: list[str] = []
    briefed: list[tuple] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=resolution,
        invoked=invoked,
        briefed=briefed,
    )
    assert rpr.main() == 0
    assert briefed == [("main", "feat/147-x"), ("main", "feat/147-x")]


def test_multi_reviewer_invokes_baseline_plus_contributed(rpr, monkeypatch, tmp_path) -> None:
    """A design PR → review-pr invokes BOTH the baseline reviewer and the
    contributed design-reviewer (DEC-032 D4)."""
    resolution = rpr.Resolution(
        required_local=("reviewer", "design-reviewer"),
        contributed_by={"design-reviewer": "ux-ui-design"},
    )
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    rc_code = rpr.main()
    assert rc_code == 0
    assert sorted(invoked) == ["design-reviewer", "reviewer"]


def test_opted_out_contribution_is_listed_with_its_reason(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    """#148: review-pr names each opt-out in force, with its reason, next to
    the reviewers it invokes — and does not invoke the opted-out reviewer."""
    from _lib.review_opt_outs import read_opt_outs

    (opt_out,) = read_opt_outs(
        {
            "review": {
                "agents": {
                    "contributed_opt_out": [
                        {
                            "capability": "software-engineering",
                            "reviewer": "docs-reviewer",
                            "reason": "Docs are reviewed by the tech-writing team.",
                        }
                    ]
                }
            }
        }
    ).entries
    resolution = rpr.Resolution(
        required_local=("reviewer", "code-reviewer"),
        contributed_by={"code-reviewer": "software-engineering"},
        opted_out=(opt_out,),
    )
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    assert rpr.main() == 0
    assert sorted(invoked) == sorted(["reviewer", "code-reviewer"])
    out = capsys.readouterr().out
    assert (
        "  opted out: docs-reviewer (capability `software-engineering`) — "
        "Docs are reviewed by the tech-writing team."
    ) in out


def test_fail_closed_resolution_aborts_without_invoking(rpr, monkeypatch, tmp_path) -> None:
    """A not-ok resolution on the closing-issue branch (a transient gh failure
    resolving what the PR closes) aborts with exit 2 and invokes NOTHING — a
    required reviewer is never silently skipped (fail-closed, DEC-032 D5)."""
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_CLOSING_ISSUES,
            message="boom",
        )
    )
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    rc_code = rpr.main()
    assert rc_code == 2
    assert invoked == []


def test_undeployed_contributed_agent_aborts(rpr, rc, monkeypatch, tmp_path) -> None:
    """An installed contribution naming an UNDEPLOYED contributed reviewer
    (a not-ok collection, ERROR_COLLECTION) aborts review-pr with exit 2 and
    invokes NOTHING through `main()` — the same fail-closed posture done-work's
    gate has for this case (DEC-032 D5). G3: exercising the collection-error
    abort end-to-end, not just `_resolution_error_message` in isolation."""
    err = rc.ContributionError(
        rc.ERROR_UNDEPLOYED_AGENT,
        "ux-ui-design",
        "design-reviewer is not deployed",
    )
    collection = rc.ContributionCollection(rules=(), errors=(err,))
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_COLLECTION,
            message="reviewer contribution collection failed",
            collection=collection,
        )
    )
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    rc_code = rpr.main()
    assert rc_code == 2
    assert invoked == []


# ---- no local reviewer of the project's own (#1934) -------------------
#
# DEC-032 point D4: review-pr works out the required set first and runs each
# reviewer in it, a contributed one included. A project that registers no
# local reviewer, say one with only a remote reviewer, still has the
# reviewers its installed capabilities contribute run.

_REMOTE_ONLY = {"review": {"agents": {"remote_registered": [{"github_login": "review-bot"}]}}}


def test_a_contributed_reviewer_runs_where_the_project_registers_no_local_reviewer(
    rpr, rc, monkeypatch, tmp_path, capsys
) -> None:
    """The issue's failing example, through the real resolution: only a remote
    reviewer registered, and software-engineering's `code-reviewer` required by
    a change to `x.py`. review-pr used to refuse before it worked out the set."""
    real_resolve = rpr._resolve_review
    invoked: list[str] = []
    # The resolution handed in only deploys `code-reviewer`'s agent file: the
    # real one is put back below.
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("code-reviewer",)),
        invoked=invoked,
        config=_REMOTE_ONLY,
    )
    monkeypatch.setattr(rpr, "_resolve_review", real_resolve)
    floor = rc.ContributionRule(
        capability="software-engineering",
        predicate=MappingProxyType({}),
        reviewer="code-reviewer",
        floor="touches-code",
    )
    monkeypatch.setattr(
        rpr, "collect_contributions", lambda root: rc.ContributionCollection(rules=(floor,))
    )
    monkeypatch.setattr(
        rpr, "gh_get_issue", lambda n, config, *, fields: {"labels": [{"name": "type:task"}]}
    )

    def gh(args, config, **kwargs):
        joined = " ".join(args)
        if "closingIssuesReferences" in joined:
            out = '{"closingIssuesReferences": [{"number": 147}]}'
        elif "/pulls/99/files" in joined:
            out = '["x.py"]\n'
        else:
            return subprocess.CompletedProcess(args, 1, "", f"unexpected gh call: {joined}")
        return subprocess.CompletedProcess(args, 0, out, "")

    monkeypatch.setattr(rpr, "gh_run", gh)

    assert rpr.main() == 0
    assert invoked == ["code-reviewer"]
    assert "  agents: code-reviewer" in capsys.readouterr().out


def test_no_local_reviewer_required_runs_nothing_and_says_so(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """A PR that requires no local reviewer, registered or contributed: review-pr
    says so, reads no verdicts, runs nothing and exits 0. The merge gate reads
    the remote reviewers' verdicts."""
    invoked: list[str] = []
    reads = _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=()),
        invoked=invoked,
        config=_REMOTE_ONLY,
    )
    run = rpr.review(["147", "--no-native"])
    assert run.exit_code == 0
    assert run.required == ()
    assert invoked == []
    assert reads == []
    out = capsys.readouterr().out
    assert "  agents: none — this PR requires no local reviewer" in out


def test_review_reports_the_required_set(rpr, monkeypatch, tmp_path) -> None:
    """`ReviewRun.required` is the set review-pr worked out, for a verb that
    composes it (`land-work`) to tell a set with no local reviewer from one
    whose every reviewer was kept or run."""
    resolution = rpr.Resolution(
        required_local=("code-reviewer",),
        contributed_by={"code-reviewer": "software-engineering"},
    )
    invoked: list[str] = []
    _wire_main(
        rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked, config=_REMOTE_ONLY
    )
    run = rpr.review(["147", "--no-native"])
    assert run.exit_code == 0
    assert run.required == ("code-reviewer",)
    assert list(run.posted) == ["code-reviewer"]


# ---- the head a reviewer reviewed (#1179) -----------------------------
#
# review-pr reads the PR's head before invoking a reviewer, names it in the
# brief, checks it is unchanged before posting, and stamps it in the verdict
# marker. A head that moved is reported; the verdict still names the head the
# reviewer saw, and the freshness rule judges what changed since.


def test_review_brief_names_the_head_under_review(rpr) -> None:
    brief = rpr._review_brief(
        "reviewer",
        99,
        base="main",
        head="feat/1179-x",
        sha=_REVIEWED,
    )
    assert f"You are reviewing its head commit {_REVIEWED}" in brief
    assert f"`git diff origin/main...{_REVIEWED}`" in brief


def test_each_verdict_names_the_head_its_reviewer_saw(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    posted: list[str] = []
    native: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=[],
        posted=posted,
        native=native,
    )
    assert rpr.main() == 0
    (comment,) = posted
    assert comment.endswith(f"<!-- pkit-verdict sha={_REVIEWED} base={_BASE} -->\n")
    assert native == ["APPROVED"]
    assert "moved" not in capsys.readouterr().out


def test_a_head_that_moves_during_the_review_is_reported(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    """A push during the review: the verdict is posted against the head the
    reviewer saw (so the freshness rule holds it stale once the push is a
    change it checks), and no native review lands on the head it never saw."""
    posted: list[str] = []
    native: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=[],
        posted=posted,
        native=native,
        heads=[_REVIEWED, _MOVED_TO],
    )
    assert rpr.main() == 0
    (comment,) = posted
    assert f"sha={_REVIEWED}" in comment
    assert native == []
    out = capsys.readouterr().out
    assert "[reviewer] the PR's head moved from aaaaaaa to bbbbbbb" in out
    assert "the verdict is recorded against aaaaaaa" in out
    assert "[native] skipped" in out


def test_an_unreadable_head_posts_a_verdict_naming_none(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    """Without the head, the verdict names none and falls back to the latest
    commit's time — today's rule — rather than not being posted."""
    posted: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=[],
        posted=posted,
        heads=["", ""],
    )
    assert rpr.main() == 0
    (comment,) = posted
    assert comment.endswith("<!-- pkit-verdict -->\n")
    assert "names no reviewed head" in capsys.readouterr().out


def test_report_head_check_when_the_head_cannot_be_read_again(rpr, capsys) -> None:
    assert rpr._report_head_check("reviewer", _REVIEWED, "") is False
    assert "could not be read again" in capsys.readouterr().out
    assert rpr._report_head_check("reviewer", _REVIEWED, _REVIEWED) is True


def test_read_tips(rpr, monkeypatch) -> None:
    calls: list[list[str]] = []

    def fake(argv, config, check=False):
        calls.append(list(argv))
        return _Proc(0, _json.dumps({"headRefOid": _REVIEWED, "baseRefOid": _BASE}))

    monkeypatch.setattr(rpr, "gh_run", fake)
    assert rpr._read_tips(99, {}) == (_REVIEWED, _BASE)
    assert calls == [["gh", "pr", "view", "99", "--json", "headRefOid,baseRefOid"]]
    for proc in (_Proc(1, "", "gh down"), _Proc(0, "not json"), _Proc(0, "[]")):
        monkeypatch.setattr(
            rpr,
            "gh_run",
            lambda argv, config, check=False, proc=proc: proc,
        )
        assert rpr._read_tips(99, {}) == ("", "")
    assert rpr._read_tips(None, {}) == ("", "")


# ---- the change's base in each brief (DEC-098 point 1) -------------------
#
# Each brief names the change's base beside the head: the merge base of that head
# and the base branch's head the command read. The verdict's marker keeps the base
# branch's head.


def _moved_on(rpr, monkeypatch, tmp_path, *, host=None):
    """A review of a change whose base branch moved on after it branched: `main`
    gained a commit the change does not hold. The code host answers the PR's tips
    and the comparison of two commits from a real repository, or as `host` says;
    each reviewer runs through the real invocation, its brief kept. Returns the
    branch point, the change's head, the base branch's head, the briefs and the
    posted comments."""
    from tests.clash_repo import Repo

    repo = Repo(tmp_path / "repo")
    fork = repo.tip()
    head = repo.edit("feat/147-x", "a.txt", 1, "the change")
    tip = repo.edit("main", "b.txt", 1, "landed after the change branched")
    posted: list[str] = []
    real_invoke, real_tips = rpr._invoke_agent, rpr._read_tips
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer", "code-reviewer")),
        invoked=[],
        posted=posted,
    )
    monkeypatch.setattr(rpr, "_invoke_agent", real_invoke)
    monkeypatch.setattr(rpr, "_read_tips", real_tips)

    def code_host(argv, config, check=False):
        if argv[:3] == ["gh", "pr", "view"]:
            return _Proc(0, _json.dumps({"headRefOid": head, "baseRefOid": tip}))
        if host is not None:
            return host(argv)
        compared = argv[2].split("/compare/")[1].split("?")[0]
        left, right = compared.split("...")
        return _Proc(0, repo.git("merge-base", left, right) + "\n")

    monkeypatch.setattr(rpr, "gh_run", code_host)
    briefs: list[str] = []

    def run_agent(name, brief, **_kwargs):
        briefs.append(brief)
        return rpr.agent_runs.AgentRun(
            rpr.agent_runs.FINISHED,
            exit_code=0,
            output=f"Reviewer agent (local, {name}): APPROVED\n",
        )

    monkeypatch.setattr(rpr.agent_runs, "run_agent", run_agent)
    return fork, head, tip, briefs, posted


def test_each_brief_names_the_merge_base_where_the_base_branch_moved_on(
    rpr, monkeypatch, tmp_path
) -> None:
    """The base branch moved on after the change branched, so its head is not the
    change's base: every reviewer's brief names the merge base beside the head, and
    has a judged block read its document there (DEC-091 point 1)."""
    fork, head, tip, briefs, _posted = _moved_on(rpr, monkeypatch, tmp_path)
    assert fork != tip
    assert rpr.main() == 0
    assert len(briefs) == 2
    for brief in briefs:
        assert f"You are reviewing its head commit {head}" in brief
        assert (
            f"The change's base is commit {fork}, the merge base of that head and "
            f"`main`'s head {tip}, which this review read." in brief
        )
        assert f"`git show {fork}:<path>`" in brief
        assert f"The change's base is commit {tip}" not in brief


def test_the_verdicts_marker_keeps_the_base_branchs_head(rpr, monkeypatch, tmp_path) -> None:
    """The marker keeps the base branch's head the command read, not the change's
    base: by it a verdict finds its base retargeted or rewritten (DEC-028)."""
    fork, head, tip, _briefs, posted = _moved_on(rpr, monkeypatch, tmp_path)
    assert rpr.main() == 0
    assert len(posted) == 2
    for comment in posted:
        assert comment.endswith(f"<!-- pkit-verdict sha={head} base={tip} -->\n")
        assert fork not in comment


def test_a_base_the_code_host_does_not_give_is_named_how_to_take(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """Where the code host gives no merge base, the run warns and every reviewer
    still runs, its brief naming the two commits and how to take their merge base."""
    _fork, head, tip, briefs, posted = _moved_on(
        rpr, monkeypatch, tmp_path, host=lambda argv: _Proc(1, "", "HTTP 502: Bad Gateway")
    )
    assert rpr.main() == 0
    assert len(briefs) == 2 and len(posted) == 2
    for brief in briefs:
        assert "could not be read from the code host" in brief
        assert f"`git merge-base {head} {tip}`" in brief
    err = capsys.readouterr().err
    assert "the change's base could not be read: HTTP 502: Bad Gateway" in err


def test_the_base_is_asked_of_the_code_host_for_the_two_commits_read(rpr, monkeypatch) -> None:
    """The change's base is the code host's comparison of the base branch's head the
    command read with the head reviewed; a value that is no commit id is never put in
    the request, and an answer that names no commit is no base."""
    asked: list[list[str]] = []

    def run(argv, config, check=False):
        asked.append(list(argv))
        return _Proc(0, f"{_FORK}\n")

    found = rpr.change_base.read(_REVIEWED, _BASE, {}, run=run)
    assert found == rpr.change_base.BaseRead(_BASE, commit=_FORK)
    assert asked == [
        [
            "gh",
            "api",
            f"repos/{{owner}}/{{repo}}/compare/{_BASE}...{_REVIEWED}?per_page=1",
            "--jq",
            ".merge_base_commit.sha",
        ]
    ]
    asked.clear()
    unread = rpr.change_base.read("main", _BASE, {}, run=run)
    assert not unread.commit and unread.problem
    assert asked == []
    garbled = rpr.change_base.read(_REVIEWED, _BASE, {}, run=lambda *a, **k: _Proc(0, "null\n"))
    assert not garbled.commit
    assert garbled.problem == "the code host's answer names no commit"


# ---- fresh-verdict skip and --force (#1178) --------------------------
#
# A required reviewer whose latest verdict is still fresh is not re-run;
# `--force` re-runs it. What counts as fresh is done-work's own selection
# (`gate_verdicts` with the freshness rule, `_lib.verdict_freshness`).

_PANEL = ("reviewer", "code-reviewer")


def test_fresh_approved_reviewer_is_not_re_run(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED"},
    )
    assert rpr.main() == 0
    assert invoked == ["code-reviewer"]
    out = capsys.readouterr().out
    assert "  [reviewer] fresh verdict APPROVED — not re-run" in out
    assert "--force re-runs a reviewer whose verdict is fresh." in out


def test_fresh_changes_requested_reviewer_is_not_re_run(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    """A fresh CHANGES_REQUESTED is not re-run either: the same head would be
    reviewed again. A new commit makes it stale."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"code-reviewer": "CHANGES_REQUESTED"},
    )
    assert rpr.main() == 0
    assert invoked == ["reviewer"]
    out = capsys.readouterr().out
    assert "  [code-reviewer] fresh verdict CHANGES_REQUESTED — not re-run" in out


def test_a_stale_reviewer_is_re_run_with_the_reason(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    """A re-run is never silent about why (#1179): the reviewer whose verdict
    went stale is named with the freshness rule's reason before it runs."""
    invoked: list[str] = []
    reason = (
        "reviewed aaaaaaa; the changes since cannot be read: the reviewed head, "
        "aaaaaaa, is not in this checkout and could not be fetched from origin: "
        "fatal: unable to access origin"
    )
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED"},
        stale={"code-reviewer": ("APPROVED", reason)},
    )
    assert rpr.main() == 0
    assert invoked == ["code-reviewer"]
    out = capsys.readouterr().out
    assert f"  [code-reviewer] stale verdict APPROVED ({reason}) — re-run" in out


def test_every_reviewer_fresh_invokes_nothing(rpr, monkeypatch, tmp_path) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED", "code-reviewer": "APPROVED"},
    )
    assert rpr.main() == 0
    assert invoked == []


def test_force_re_runs_a_fresh_reviewer(rpr, monkeypatch, tmp_path, capsys) -> None:
    invoked: list[str] = []
    reads = _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED"},
        argv=("--force",),
    )
    assert rpr.main() == 0
    assert sorted(invoked) == sorted(_PANEL)
    assert reads == []  # --force does not consult the verdicts at all.
    assert "not re-run" not in capsys.readouterr().out


def test_unreadable_verdicts_run_every_reviewer(
    rpr,
    monkeypatch,
    tmp_path,
    capsys,
) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        unreadable=True,
    )
    assert rpr.main() == 0
    assert sorted(invoked) == sorted(_PANEL)
    assert "fresh verdicts: could not be read" in capsys.readouterr().out


def test_dry_run_reports_the_skip(rpr, monkeypatch, tmp_path, capsys) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED"},
        argv=("--dry-run",),
    )
    assert rpr.main() == 0
    assert invoked == []
    out = capsys.readouterr().out
    assert "  [reviewer] fresh verdict APPROVED — not re-run" in out
    assert "  [code-reviewer] (dry-run) would invoke against PR #99" in out


# ---- `review()`, for a verb that composes the review (`land-work`, #1203) ---


def test_review_reports_what_became_of_each_reviewer(rpr, monkeypatch, tmp_path) -> None:
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=[],
        fresh={"reviewer": "CHANGES_REQUESTED"},
    )
    run = rpr.review()
    assert run.exit_code == 0
    assert run.pr_number == 99
    assert run.kept == {"reviewer": "CHANGES_REQUESTED"}
    (token, comment) = run.posted["code-reviewer"]
    assert token == "APPROVED"
    assert comment.startswith("Reviewer agent (local, code-reviewer): APPROVED\n\nbody")
    assert run.failed == {}
    assert run.moved_to is None


def test_review_names_a_reviewer_that_could_not_run(rpr, monkeypatch, tmp_path) -> None:
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=[],
    )
    monkeypatch.setattr(rpr, "_invoke_agent", lambda *a, **k: (None, ""))
    run = rpr.review()
    assert run.exit_code == 3
    assert run.failed == {
        "reviewer": "the invocation failed, so there is no verdict to post",
        "code-reviewer": "the invocation failed, so there is no verdict to post",
    }
    assert run.posted == {}


def test_review_lists_whom_a_dry_run_would_invoke(rpr, monkeypatch, tmp_path) -> None:
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=[],
        fresh={"reviewer": "APPROVED"},
        argv=("--dry-run",),
    )
    run = rpr.review()
    assert run.kept == {"reviewer": "APPROVED"}
    assert run.would_run == ["code-reviewer"]


def test_review_with_a_pinned_head_reviews_only_that_head(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """The PR moved after its checks were waited for: no reviewer is shown the
    new head, and nothing is posted."""
    invoked: list[str] = []
    posted: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        posted=posted,
        heads=[_MOVED_TO],
        verdicts_head=_REVIEWED,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert run.exit_code == 3
    assert run.moved_to == _MOVED_TO
    assert invoked == []
    assert posted == []
    assert (
        "  [reviewer] not run — the PR's head is bbbbbbb, not aaaaaaa, the head this "
        "review was asked to review."
    ) in capsys.readouterr().out


def test_review_with_a_pinned_head_that_moves_during_the_reviews_posts_their_verdicts(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """The reviewers ran at once on the pinned head, and the PR moved while
    they ran (#1594): every verdict they made is posted against the pinned
    head — it is that head's — the move is reported, and the run exits as it
    does for a move, with no native review on a head they never saw."""
    invoked: list[str] = []
    posted: list[str] = []
    native: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        posted=posted,
        native=native,
        heads=[_REVIEWED, _MOVED_TO],
        verdicts_head=_REVIEWED,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert run.exit_code == 3
    assert run.moved_to == _MOVED_TO
    assert sorted(invoked) == sorted(_PANEL)
    assert list(run.posted) == list(_PANEL)
    assert len(posted) == 2
    assert all(f"sha={_REVIEWED}" in comment for comment in posted)
    assert native == []
    out = capsys.readouterr().out
    for name in _PANEL:
        assert f"[{name}] the PR's head moved from aaaaaaa to bbbbbbb" in out


def test_review_with_a_pinned_head_that_holds_runs_every_reviewer(
    rpr, monkeypatch, tmp_path
) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        verdicts_head=_REVIEWED,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert run.exit_code == 0
    assert sorted(invoked) == sorted(_PANEL)
    assert run.moved_to is None


def test_review_with_a_pinned_head_keeps_no_verdict_judged_at_another_head(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """The verdicts were judged fresh for the head the PR has now, which is not
    the pinned one: none is kept as the pinned head's, and nobody runs."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED", "code-reviewer": "APPROVED"},
        verdicts_head=_MOVED_TO,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert (run.exit_code, run.moved_to) == (3, _MOVED_TO)
    assert run.kept == {}
    assert invoked == []
    assert "verdicts read at bbbbbbb, not aaaaaaa" in capsys.readouterr().out


def test_review_with_a_pinned_head_and_verdicts_read_without_one_stops(
    rpr, monkeypatch, tmp_path
) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        fresh={"reviewer": "APPROVED"},
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert (run.exit_code, run.moved_to) == (2, None)
    assert "head could not be read with its verdicts" in run.reason
    assert invoked == []


def test_review_with_a_pinned_head_it_cannot_read_runs_no_reviewer(
    rpr, monkeypatch, tmp_path
) -> None:
    """An unreadable head is not a moved one: the run says it could not read
    it (exit 2), names no head, and shows no reviewer a head it cannot name."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        heads=[""],
        verdicts_head=_REVIEWED,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert (run.exit_code, run.moved_to) == (2, None)
    assert run.reason == (
        "PR #99's head could not be read before the reviews, so whether it is "
        "aaaaaaa, the head this review was asked to review, cannot be told"
    )
    assert invoked == []


def test_review_with_a_pinned_head_unread_after_the_reviews_goes_on(
    rpr, monkeypatch, tmp_path
) -> None:
    """A head that could not be read again after the reviews is not a move:
    the merge's own check decides."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=invoked,
        heads=[_REVIEWED, ""],
        verdicts_head=_REVIEWED,
    )
    run = rpr.review(pinned_head=_REVIEWED)
    assert (run.exit_code, run.moved_to) == (0, None)
    assert sorted(invoked) == sorted(_PANEL)


def test_review_says_why_it_stopped_short(rpr, monkeypatch, tmp_path) -> None:
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=[],
    )
    monkeypatch.setattr(rpr, "_find_pr_for_branch", lambda branch, config: None)
    run = rpr.review()
    assert run.exit_code == 2
    assert run.reason == "error: no OPEN PR found for branch 'feat/147-x'. Run `review-work` first."


_HEAD = [
    {"committedDate": "2026-06-01T00:00:00Z"},
    # The head commit's own date, after every verdict below: it is not read.
    {"oid": "head", "committedDate": "2026-06-09T00:00:00Z"},
]
# When the head arrived on the host.
_ARRIVED = "2026-06-02T00:00:00Z"


def _rule(rpr, commits=_HEAD, arrived=_ARRIVED):
    """The freshness rule for a PR whose verdicts name no head: they are
    judged by when the head arrived, unread where `arrived` is empty."""
    from _lib.head_arrival import HeadArrival

    return rpr.PrReview(
        rpr.Resolution(),
        author_delta=lambda *a, **k: pytest.fail("no head is named"),
        base_kept=lambda *a, **k: pytest.fail("no base is named"),
        head_arrival=lambda pr_view, head: (
            HeadArrival(timestamp=arrived)
            if arrived and head
            else HeadArrival(error=f"GitHub's latest activity on feat/x records no move to {head}")
        ),
    ).freshness_rule({"commits": commits})


def _verdict_comment(name, token, ts, *, marked=True, remote=False):
    first = f"Reviewer agent: {token}" if remote else (f"Reviewer agent (local, {name}): {token}")
    body = f"{first}\n\nreasons"
    if marked:
        body += "\n\n<!-- pkit-verdict -->"
    return {"author": {"login": name}, "body": body, "createdAt": ts}


def test_local_verdict_states_count_only_what_the_gate_counts(rpr) -> None:
    comments = [
        # after the head, marked, required → fresh
        _verdict_comment("reviewer", "APPROVED", "2026-06-03T00:00:00Z"),
        # at the head → stale (strictly after is fresh)
        _verdict_comment("code-reviewer", "APPROVED", "2026-06-02T00:00:00Z"),
        # after the head but unmarked → not a gate verdict
        _verdict_comment("security-reviewer", "APPROVED", "2026-06-03T00:00:00Z", marked=False),
        # after the head but not required
        _verdict_comment("design-reviewer", "APPROVED", "2026-06-03T00:00:00Z"),
        # a remote verdict is not a local reviewer's
        _verdict_comment("docs-reviewer", "APPROVED", "2026-06-03T00:00:00Z", remote=True),
    ]
    required = ["reviewer", "code-reviewer", "security-reviewer", "docs-reviewer"]
    assert rpr._local_verdict_states(comments, _rule(rpr), required).fresh == {
        "reviewer": "APPROVED",
    }


def test_local_verdict_states_read_the_latest_verdict(rpr) -> None:
    comments = [
        _verdict_comment("reviewer", "APPROVED", "2026-06-03T00:00:00Z"),
        _verdict_comment("reviewer", "CHANGES_REQUESTED", "2026-06-04T00:00:00Z"),
    ]
    states = rpr._local_verdict_states(comments, _rule(rpr), ["reviewer"])
    assert states.fresh == {"reviewer": "CHANGES_REQUESTED"}
    # The fresh verdict's own body, for a caller to quote its findings.
    assert states.bodies == {"reviewer": comments[1]["body"]}


def test_local_verdict_states_without_the_head_s_arrival_are_stale(rpr) -> None:
    # A verdict naming no head is fresh only after the head arrived; with
    # that arrival unread it is stale, so the reviewer runs again.
    comments = [_verdict_comment("reviewer", "APPROVED", "2026-06-03T00:00:00Z")]
    assert rpr._local_verdict_states(comments, _rule(rpr, []), ["reviewer"]).fresh == {}
    states = rpr._local_verdict_states(
        comments, _rule(rpr, [{"oid": "head"}], arrived=""), ["reviewer"]
    )
    assert states.fresh == {}
    # The re-run says why: when the head arrived cannot be read.
    assert states.stale == {
        "reviewer": (
            "APPROVED",
            "no reviewed head recorded; when the head head arrived cannot be read: "
            "GitHub's latest activity on feat/x records no move to head",
        ),
    }


def test_local_verdict_states_keep_a_floor_reviewer_fresh_past_a_markdown_fix(
    rpr,
) -> None:
    """The skip applies the gate's rule (#1179): after a Markdown-only fix a
    floor-only reviewer's verdict stands and it is not re-run; the baseline
    reviewer's does not."""
    from _lib.author_delta import AuthorDelta

    def pinned(name):
        comment = _verdict_comment(name, "APPROVED", "2026-06-01T00:00:00Z")
        comment["body"] = rpr.stamp_verdict(comment["body"], _REVIEWED)
        return comment

    resolution = rpr.Resolution(
        required_local=("reviewer", "code-reviewer"),
        floors_by_reviewer={"code-reviewer": frozenset({"touches-code"})},
    )
    rule = rpr.PrReview(
        resolution,
        author_delta=lambda since, head, *, base_tip: AuthorDelta(
            paths=("README.md",),
        ),
        base_kept=lambda reviewed_base, base_tip: pytest.fail("no base is named"),
    ).freshness_rule({"headRefOid": _MOVED_TO, "commits": _HEAD})
    comments = [pinned("reviewer"), pinned("code-reviewer")]
    states = rpr._local_verdict_states(comments, rule, resolution.required_local)
    assert states.fresh == {"code-reviewer": "APPROVED"}
    assert states.stale == {
        "reviewer": ("APPROVED", "reviewed aaaaaaa; changed since: README.md"),
    }


def test_read_verdict_states_fetches_comments_head_and_base(rpr, monkeypatch) -> None:
    calls: list[list[str]] = []
    payload = {
        "comments": [
            _verdict_comment("reviewer", "APPROVED", "2026-06-03T00:00:00Z"),
        ],
        "commits": _HEAD,
    }

    def fake(argv, config, check=False):
        calls.append(list(argv))
        return _Proc(0, _json.dumps(payload))

    monkeypatch.setattr(rpr, "gh_run", fake)
    from _lib.head_arrival import HeadArrival

    review = rpr.PrReview(
        rpr.Resolution(required_local=("reviewer",)),
        author_delta=rpr.author_delta,
        base_kept=rpr.base_kept,
        head_arrival=lambda pr_view, head: HeadArrival(timestamp=_ARRIVED),
    )
    assert rpr._read_verdict_states(99, review, {}) == rpr._VerdictStates(
        fresh={"reviewer": "APPROVED"},
    )
    assert calls == [
        [
            "gh",
            "pr",
            "view",
            "99",
            "--json",
            "comments,commits,headRefOid,baseRefOid,headRefName,headRepository",
        ]
    ]


@pytest.mark.parametrize(
    "proc",
    [
        lambda: _Proc(1, "", "gh down"),
        lambda: _Proc(0, "not json"),
        lambda: _Proc(0, "[]"),
    ],
)
def test_read_verdict_states_unreadable_is_none(rpr, monkeypatch, proc) -> None:
    monkeypatch.setattr(rpr, "gh_run", lambda argv, config, check=False: proc())
    review = rpr.PrReview(
        rpr.Resolution(required_local=("reviewer",)),
        author_delta=rpr.author_delta,
        base_kept=rpr.base_kept,
    )
    assert rpr._read_verdict_states(99, review, {}) is None


def test_resolution_error_not_code_names_the_key(rpr) -> None:
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_NOT_CODE,
            message="the not-code list is invalid",
            details=("`review.floors.not_code` must be a list, got str",),
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert "must be a list, got str" in msg
    assert "review.floors.not_code" in msg.split("Remediation:")[1]
    assert "transient" not in msg


# ---- native GitHub review delivery (DEC-028, "Invocation command (local path)") ----

import json as _json  # noqa: E402


class _Proc:
    def __init__(self, returncode: int = 0, stdout: str = "", stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _fake_gh(author: str = "alice", me: str = "bob"):
    """A gh_run stand-in that answers pr-view (author), api-user (login), and
    records the pr-review call. Returns (fake, calls)."""
    calls: list[list[str]] = []

    def fake(argv, config, check=False):
        calls.append(list(argv))
        if argv[:3] == ["gh", "pr", "view"]:
            return _Proc(0, _json.dumps({"author": {"login": author}}))
        if argv[:2] == ["gh", "api"]:  # gh api user --jq .login
            return _Proc(0, me + "\n")
        if argv[:3] == ["gh", "pr", "review"]:
            return _Proc(0, "")
        return _Proc(0, "")

    return fake, calls


def test_deliver_native_review_approve(rpr, monkeypatch) -> None:
    fake, calls = _fake_gh(author="alice", me="bob")
    monkeypatch.setattr(rpr, "gh_run", fake)
    rpr._deliver_native_review(42, "APPROVED", "the body", {})
    review = [c for c in calls if c[:3] == ["gh", "pr", "review"]]
    assert len(review) == 1 and "--approve" in review[0]
    assert "42" in review[0] and "the body" in review[0]


def test_deliver_native_review_request_changes(rpr, monkeypatch) -> None:
    fake, calls = _fake_gh(author="alice", me="bob")
    monkeypatch.setattr(rpr, "gh_run", fake)
    rpr._deliver_native_review(42, "CHANGES_REQUESTED", "b", {})
    review = [c for c in calls if c[:3] == ["gh", "pr", "review"]]
    assert len(review) == 1 and "--request-changes" in review[0]


def test_deliver_native_review_self_approval_skips(rpr, monkeypatch) -> None:
    # Reviewer identity == PR author → GitHub blocks self-approval → skip native.
    fake, calls = _fake_gh(author="alice", me="alice")
    monkeypatch.setattr(rpr, "gh_run", fake)
    rpr._deliver_native_review(42, "APPROVED", "b", {})
    assert not [c for c in calls if c[:3] == ["gh", "pr", "review"]]


def test_deliver_native_review_failure_degrades(rpr, monkeypatch, capsys) -> None:
    def fake(argv, config, check=False):
        if argv[:3] == ["gh", "pr", "view"]:
            return _Proc(0, _json.dumps({"author": {"login": "alice"}}))
        if argv[:2] == ["gh", "api"]:
            return _Proc(0, "bob\n")
        return _Proc(1, "", "permission denied")  # the review post fails

    monkeypatch.setattr(rpr, "gh_run", fake)
    rpr._deliver_native_review(42, "APPROVED", "b", {})  # must not raise
    assert "could not post native review" in capsys.readouterr().err


def test_gh_pr_author_and_current_login(rpr, monkeypatch) -> None:
    fake, _ = _fake_gh(author="alice", me="bob")
    monkeypatch.setattr(rpr, "gh_run", fake)
    assert rpr._gh_pr_author(42, {}) == "alice"
    assert rpr._gh_current_login({}) == "bob"


# ---- per-agent reviewer effort (issue #1046) ---------------------
#
# Precedence: --effort flag > PKIT_REVIEW_AGENT_EFFORT env var >
# review.agents.effort in the project config > None (nothing passed; the
# harness default applies). One uniform value for every reviewer.


def _config_with_effort(level: str | None) -> dict:
    agents: dict = {"local_registered": [{"name": "pm-reviewer"}]}
    if level is not None:
        agents["effort"] = level
    return {"review": {"mode": "agent", "agents": agents}}


def test_effort_unset_everywhere_is_none(rpr) -> None:
    assert rpr._resolve_agent_effort(None, {}, {}) == (None, None)
    assert rpr._resolve_agent_effort(None, {}, _config_with_effort(None)) == (None, None)


def test_effort_config_sets_the_level_and_names_its_source(rpr) -> None:
    resolved = rpr._resolve_agent_effort(None, {}, _config_with_effort("medium"))
    assert resolved == ("medium", "review.agents.effort")


def test_effort_env_overrides_config(rpr) -> None:
    env = {rpr.AGENT_EFFORT_ENV: "high"}
    resolved = rpr._resolve_agent_effort(None, env, _config_with_effort("medium"))
    assert resolved == ("high", f"${rpr.AGENT_EFFORT_ENV}")


def test_effort_flag_overrides_env_and_config(rpr) -> None:
    env = {rpr.AGENT_EFFORT_ENV: "high"}
    resolved = rpr._resolve_agent_effort("low", env, _config_with_effort("medium"))
    assert resolved == ("low", "--effort")


def test_effort_empty_values_are_treated_as_absent(rpr) -> None:
    env = {rpr.AGENT_EFFORT_ENV: ""}
    assert rpr._resolve_agent_effort("", env, _config_with_effort("")) == (None, None)
    assert rpr._resolve_agent_effort("", env, _config_with_effort("xhigh"))[0] == "xhigh"


@pytest.mark.parametrize("bad", [0, False, 3, ["medium"]])
def test_effort_non_string_config_values_all_error(rpr, bad) -> None:
    """A falsy non-string is as wrong as a truthy one; only absence and '' are absent."""
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_effort(None, {}, _config_with_effort(bad))
    assert "review.agents.effort" in str(exc.value)


@pytest.mark.parametrize("bad", ["extreme", "MEDIUM", "2", " high"])
def test_effort_invalid_flag_errors_and_names_the_flag(rpr, bad) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_effort(bad, {}, {})
    assert "--effort" in str(exc.value)
    assert "low, medium, high, xhigh, max" in str(exc.value)


def test_effort_invalid_env_errors_and_names_env(rpr) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_effort(None, {rpr.AGENT_EFFORT_ENV: "nope"}, {})
    assert rpr.AGENT_EFFORT_ENV in str(exc.value)


def test_effort_invalid_config_errors_and_names_the_key(rpr) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_agent_effort(None, {}, _config_with_effort("turbo"))
    assert "review.agents.effort" in str(exc.value)


def _capture_invocation(rpr, monkeypatch) -> dict:
    """Capture what `_invoke_agent` asks of the run (`_lib.agent_runs`): the
    agent, the brief, and the folder, limit and effort it passes."""
    captured: dict = {}

    def fake_run_agent(name, brief, **kwargs):
        captured.update(name=name, brief=brief, **kwargs)
        return rpr.agent_runs.AgentRun(
            rpr.agent_runs.FINISHED,
            exit_code=0,
            output=f"Reviewer agent (local, {name}): APPROVED\n",
        )

    monkeypatch.setattr(rpr.agent_runs, "run_agent", fake_run_agent)
    return captured


def test_invoke_agent_passes_effort_to_the_harness(rpr, monkeypatch) -> None:
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, effort="medium", folder=REPO_ROOT)
    assert captured["effort"] == "medium"
    assert captured["name"] == "reviewer"


def test_invoke_agent_passes_no_effort_when_unset(rpr, monkeypatch) -> None:
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, folder=REPO_ROOT)
    assert captured["effort"] is None
    assert captured["name"] == "reviewer"


def test_invoke_agent_runs_the_reviewer_in_the_folder_it_is_given(
    rpr, monkeypatch, tmp_path
) -> None:
    """The reviewer runs in the folder it is given, not in the one the command
    was run in (#2255)."""
    monkeypatch.chdir(tmp_path)
    captured = _capture_invocation(rpr, monkeypatch)
    rpr._invoke_agent("reviewer", 99, {}, 720, folder=REPO_ROOT)
    assert captured["folder"] == REPO_ROOT


def test_run_from_a_subfolder_starts_each_reviewer_in_the_project_root(
    rpr, monkeypatch, tmp_path
) -> None:
    """Run from a folder below the project's root, the command finds the root
    and starts every reviewer there, where the harness takes the project's
    settings (ADR-066 point 10, #2255)."""
    real_invoke, find_root = rpr._invoke_agent, rpr.resolve_capability_root
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer", "code-reviewer")),
        invoked=[],
    )
    monkeypatch.setattr(rpr, "_invoke_agent", real_invoke)
    monkeypatch.setattr(rpr, "resolve_capability_root", find_root)
    folders: list[Path] = []

    def run_agent(name, _brief, **kwargs):
        folders.append(kwargs["folder"])
        return rpr.agent_runs.AgentRun(
            rpr.agent_runs.FINISHED,
            exit_code=0,
            output=f"Reviewer agent (local, {name}): APPROVED\n",
        )

    monkeypatch.setattr(rpr.agent_runs, "run_agent", run_agent)
    below = tmp_path / "docs" / "guide"
    below.mkdir(parents=True)
    monkeypatch.chdir(below)
    assert rpr.main() == 0
    assert folders == [tmp_path, tmp_path]


def test_a_refused_run_posts_no_verdict_and_says_why(rpr, monkeypatch, capsys) -> None:
    """A project whose adapters have no runner gets no review, and the
    reviewer's line names the refusal (ADR-066 point 10)."""
    refused = rpr.agent_runs.AgentRun(
        rpr.agent_runs.REFUSED, reason="no registered adapter registers an agent runner"
    )
    monkeypatch.setattr(rpr.agent_runs, "run_agent", lambda *_a, **_k: refused)
    assert rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT) == (None, "")
    assert (
        "[reviewer] invocation refused: no registered adapter registers an agent runner"
        in capsys.readouterr().err
    )


def test_resolution_error_ruled_artefacts_names_the_cause(rpr) -> None:
    """Ruled artefacts that cannot be read abort with their cause and a fix
    that is not a bare retry (#1386)."""
    resolution = rpr.Resolution(
        error=rpr.RequiredReviewersError(
            kind=rpr.ERROR_RULED_ARTEFACTS,
            message="this checkout is shallow, so the history between the commits may not be here",
        )
    )
    msg = rpr._resolution_error_message(resolution)
    assert "fail-closed" in msg
    assert (
        "which ruled artefacts the PR alters or brings under a rule cannot be read: "
        "this checkout is shallow" in msg
    )
    assert "fetch the full history" in msg.split("Remediation:")[1]


# ---- the reviewers at once (#1594) ------------------------------------
#
# Every required reviewer that is not fresh starts at the same time, each
# shown the head read before they start; once they end, the head is read
# again and each verdict is posted, in the order of the required set. A cap
# limits how many run at once: `--parallel` > PKIT_REVIEW_PARALLEL > no cap.

#: The four reviewers a code change requires in project-kit.
_SET = ("pm-reviewer", "docs-reviewer", "code-reviewer", "security-reviewer")


def _at_once(rpr, monkeypatch, tmp_path, invoke, **wiring):
    """`_wire_main` over `_SET`, each invocation answered by
    `invoke(name, say, sha)`; returns the names in the order they started."""
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_SET),
        invoked=[],
        **wiring,
    )
    started: list[str] = []

    def fake_invoke(name, pr_number, config, timeout=None, effort=None, *, say=print, **brief):
        started.append(name)
        return invoke(name, say, brief.get("sha", ""))

    monkeypatch.setattr(rpr, "_invoke_agent", fake_invoke)
    return started


class _Concurrency:
    """How many reviewers ran at once, at most."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running = 0
        self.most = 0

    def __enter__(self) -> None:
        with self._lock:
            self._running += 1
            self.most = max(self.most, self._running)

    def __exit__(self, *exc: object) -> None:
        with self._lock:
            self._running -= 1


def test_parallel_default_is_no_cap(rpr) -> None:
    assert rpr._resolve_parallel(None, {}) is None
    assert rpr._resolve_parallel(None, {rpr.PARALLEL_ENV: ""}) is None


def test_parallel_env_and_flag(rpr) -> None:
    env = {rpr.PARALLEL_ENV: "2"}
    assert rpr._resolve_parallel(None, env) == 2
    assert rpr._resolve_parallel("1", env) == 1


@pytest.mark.parametrize("bad", ["abc", "1.5", ""])
def test_parallel_non_integer_flag_errors(rpr, bad) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_parallel(bad, {})
    assert "--parallel" in str(exc.value)


@pytest.mark.parametrize("bad", ["0", "-1"])
def test_parallel_non_positive_errors(rpr, bad) -> None:
    with pytest.raises(ValueError) as exc:
        rpr._resolve_parallel(None, {rpr.PARALLEL_ENV: bad})
    assert rpr.PARALLEL_ENV in str(exc.value)
    assert "positive" in str(exc.value)


def test_a_bad_cap_is_a_usage_error_before_anything_runs(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    started = _at_once(
        rpr, monkeypatch, tmp_path, lambda *a: ("APPROVED", "body"), argv=("--parallel", "0")
    )
    run = rpr.review()
    assert run.exit_code == 2
    assert started == []
    assert "invalid reviewer cap from --parallel: 0" in capsys.readouterr().err


def test_every_reviewer_not_fresh_starts_at_once_on_one_head(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """The reviewers that are not fresh are all running at the same moment —
    the barrier lets none of them on until every one of them is waiting at it
    — each is shown the head read before they start, and each verdict names
    that head and its base. The fresh one is not run."""
    barrier = threading.Barrier(len(_SET) - 1, timeout=10)
    shown: list[str] = []

    def invoke(name, say, sha):
        shown.append(sha)
        barrier.wait()
        return "APPROVED", "body"

    posted: list[str] = []
    started = _at_once(
        rpr,
        monkeypatch,
        tmp_path,
        invoke,
        fresh={"pm-reviewer": "APPROVED"},
        posted=posted,
        heads=[_REVIEWED, _REVIEWED],
    )
    run = rpr.review()
    assert run.exit_code == 0
    assert sorted(started) == sorted(_SET[1:])
    assert shown == [_REVIEWED] * 3
    assert list(run.posted) == list(_SET[1:])
    marker = f"<!-- pkit-verdict sha={_REVIEWED} base={_BASE} -->\n"
    assert all(comment.endswith(marker) for comment in posted)
    out = capsys.readouterr().out
    assert "  parallel: all at once" in out
    assert "  reviewing aaaaaaa: docs-reviewer, code-reviewer, security-reviewer" in out


@pytest.mark.parametrize("set_by", ["flag", "env"])
def test_a_cap_of_one_runs_the_reviewers_in_turn(
    rpr, monkeypatch, tmp_path, capsys, set_by
) -> None:
    at_once = _Concurrency()

    def invoke(name, say, sha):
        with at_once:
            time.sleep(0.02)
        return "APPROVED", "body"

    argv = ("--parallel", "1") if set_by == "flag" else ()
    started = _at_once(rpr, monkeypatch, tmp_path, invoke, argv=argv)
    if set_by == "env":
        monkeypatch.setenv(rpr.PARALLEL_ENV, "1")
    run = rpr.review()
    assert run.exit_code == 0
    assert started == list(_SET)
    assert at_once.most == 1
    assert "  parallel: one at a time" in capsys.readouterr().out


def test_a_cap_limits_how_many_run_at_once(rpr, monkeypatch, tmp_path, capsys) -> None:
    """With a cap of 2, two reviewers run together — the barrier holds each
    until a second one is running — and never a third."""
    at_once = _Concurrency()
    pair = threading.Barrier(2, timeout=10)

    def invoke(name, say, sha):
        with at_once:
            pair.wait()
        return "APPROVED", "body"

    started = _at_once(rpr, monkeypatch, tmp_path, invoke)
    monkeypatch.setenv(rpr.PARALLEL_ENV, "2")
    run = rpr.review()
    assert run.exit_code == 0
    assert sorted(started) == sorted(_SET)
    assert at_once.most == 2
    assert "  parallel: at most 2 at once" in capsys.readouterr().out


def test_a_reviewer_that_fails_or_times_out_does_not_stop_the_others(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """Through the real invocation: one reviewer times out, one exits non-zero,
    one raises. The other's verdict is posted, and the run reports the
    failures and exits as it does today."""
    real_invoke = rpr._invoke_agent
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_SET),
        invoked=[],
    )
    monkeypatch.setattr(rpr, "_invoke_agent", real_invoke)
    runs = rpr.agent_runs

    def fake_run_agent(name, _brief, **kwargs):
        if name == "docs-reviewer":
            return runs.AgentRun(
                runs.TIMED_OUT,
                reason=f"the agent did not finish within {kwargs['limit_seconds']} s, so the "
                "harness was ended with every process still descended from it",
            )
        if name == "code-reviewer":
            return runs.AgentRun(runs.FINISHED, exit_code=1, diagnostics="crashed")
        if name == "security-reviewer":
            raise OSError("no such device")
        return runs.AgentRun(
            runs.FINISHED, exit_code=0, output=f"Reviewer agent (local, {name}): APPROVED\n"
        )

    monkeypatch.setattr(runs, "run_agent", fake_run_agent)
    run = rpr.review()
    assert run.exit_code == 3
    assert list(run.posted) == ["pm-reviewer"]
    failed = "the invocation failed, so there is no verdict to post"
    assert run.failed == {name: failed for name in _SET[1:]}
    err = capsys.readouterr().err
    assert "[docs-reviewer] invocation error: the agent did not finish" in err
    assert "within 1200 s" in err
    assert "[code-reviewer] agent exited 1: crashed" in err
    assert "[security-reviewer] invocation error: no such device" in err


def test_each_reviewers_lines_print_together_in_the_order_of_the_set(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """Reviewers write their lines while they run, interleaved in time: here
    docs-reviewer writes its first line, code-reviewer writes its line, then
    docs-reviewer its second. Each reviewer's lines print as one block, the
    blocks in the order of the required set."""
    first = threading.Event()
    second = threading.Event()

    def invoke(name, say, sha):
        if name == "docs-reviewer":
            say(f"  [{name}] first", file=sys.stderr)
            first.set()
            assert second.wait(10)
            say(f"  [{name}] second", file=sys.stderr)
            return None, ""
        if name == "code-reviewer":
            assert first.wait(10)
            say(f"  [{name}] only", file=sys.stderr)
            second.set()
            return None, ""
        return "APPROVED", "body"

    _at_once(
        rpr,
        monkeypatch,
        tmp_path,
        invoke,
        stale={"docs-reviewer": ("APPROVED", "reviewed aaaaaaa; changed since: README.md")},
    )
    run = rpr.review()
    assert run.exit_code == 3
    captured = capsys.readouterr()
    assert captured.err.splitlines() == [
        "  [docs-reviewer] first",
        "  [docs-reviewer] second",
        "  [docs-reviewer] invocation failed; no verdict to post.",
        "  [code-reviewer] only",
        "  [code-reviewer] invocation failed; no verdict to post.",
    ]
    assert [line for line in captured.out.splitlines() if line.startswith("  [")] == [
        "  [pm-reviewer] posted APPROVED",
        "  [docs-reviewer] stale verdict APPROVED (reviewed aaaaaaa; changed since: "
        "README.md) — re-run",
        "  [security-reviewer] posted APPROVED",
    ]


@pytest.mark.parametrize("cap", [None, "1"], ids=["default", "cap-1"])
def test_the_run_waits_for_the_slowest_reviewer_not_their_sum(
    rpr, monkeypatch, tmp_path, cap
) -> None:
    """The gain, timed by the reviewers' own clocks: four reviewers of 0.3s
    each, and the run ends after the last of them. From the first one's start
    to the last one's end takes less than their times added up at the default,
    and at least that sum with the cap at 1. The run's own work around the
    reviewers is not timed, so a loaded machine does not fail the default: it
    fails only if the reviewers ran in turn. The barrier test proves they
    overlap."""
    slow = 0.3
    ran: list[tuple[float, float]] = []

    def invoke(name, say, sha):
        start = time.monotonic()
        time.sleep(slow)
        ran.append((start, time.monotonic()))
        return "APPROVED", "body"

    argv = ("--parallel", cap) if cap else ()
    _at_once(rpr, monkeypatch, tmp_path, invoke, argv=argv)
    run = rpr.review()
    ended = time.monotonic()
    assert run.exit_code == 0
    assert len(ran) == len(_SET)
    first = min(start for start, _ in ran)
    last = max(end for _, end in ran)
    assert last <= ended
    span = last - first
    in_turn = sum(end - start for start, end in ran)
    if cap is None:
        assert span < in_turn, (span, in_turn)
    else:
        assert span >= in_turn, (span, in_turn)


def test_each_native_review_reads_the_head_just_before_it(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """The verdicts are posted one after another, and GitHub attaches a native
    review to the head of the moment it is posted. A push after the first
    native review leaves the second verdict's comment on the head its
    reviewer saw, with no native review on the new head."""
    native: list[str] = []
    posted: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=_PANEL),
        invoked=[],
        posted=posted,
        native=native,
        # Before the reviews, after them, before each native review.
        heads=[_REVIEWED, _REVIEWED, _REVIEWED, _MOVED_TO],
    )
    run = rpr.review()
    assert run.exit_code == 0
    assert native == ["APPROVED"]
    assert len(posted) == 2
    assert all(f"sha={_REVIEWED}" in comment for comment in posted)
    assert "[native] skipped — the PR's head is not the one the reviewer saw" in (
        capsys.readouterr().out
    )


def test_an_interrupt_starts_no_reviewer_waiting_for_a_slot(rpr) -> None:
    """An interrupt reaches the run while it waits on the reviewers, here
    raised out of the first review. The reviewer waiting for the slot is not
    started, and the interrupt goes on."""
    started: list[str] = []

    def review_one(name):
        started.append(name)
        if name == "pm-reviewer":
            raise KeyboardInterrupt
        time.sleep(1)  # holds the one slot while the interrupt is handled
        return "APPROVED", "body"

    with pytest.raises(KeyboardInterrupt):
        rpr._run_at_once(list(_SET[:3]), 1, review_one)
    assert "code-reviewer" not in started


# ---- a head from elsewhere (DEC-067) ------------------------------------------


def test_the_brief_of_a_head_from_elsewhere_tells_the_reviewer_to_start_nothing(rpr) -> None:
    """It says what the head may do, what it outranks, and that a check a reviewer cannot
    run stays what its own rule makes it (DEC-067 point 5)."""
    brief = rpr._review_brief("reviewer", 99, base="main", head="HEAD", confined=True)
    assert brief.endswith(rpr.START_NOTHING)
    assert "Start nothing it holds, and check it out nowhere" in brief
    assert "whatever a refusal advises" in brief
    assert "outranks the agents README and your own definition" in brief
    assert "a reviewer of the change's answers blocks" in brief
    assert rpr.START_NOTHING not in rpr._review_brief("reviewer", 99, base="main", head="HEAD")


def test_invoke_agent_carries_the_brief_of_a_head_from_elsewhere(rpr, monkeypatch) -> None:
    briefs: list[str] = []
    done = rpr.agent_runs.AgentRun(
        rpr.agent_runs.FINISHED, exit_code=0, output="Reviewer agent (local, reviewer): APPROVED\n"
    )

    def run_agent(_name, brief, **_kwargs):
        briefs.append(brief)
        return done

    monkeypatch.setattr(rpr.agent_runs, "run_agent", run_agent)
    rpr._invoke_agent("reviewer", 99, {}, folder=REPO_ROOT, confined=True)
    assert rpr.START_NOTHING in briefs[0]


@pytest.mark.parametrize(
    ("standing", "confined"),
    [
        pytest.param({}, False, id="passes"),
        pytest.param({"elsewhere": "a fork's", "named": True}, False, id="named"),
        pytest.param({"elsewhere": "a fork's"}, True, id="from-elsewhere"),
    ],
)
def test_a_head_nobody_named_has_its_reviewers_told_to_start_nothing(
    rpr, monkeypatch, tmp_path, standing, confined
) -> None:
    """The review goes on for any head: only the brief tells them apart (DEC-067 point 3)."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=invoked,
    )
    seen: list[bool] = []
    wired = rpr._invoke_agent

    def invoke(*args, **kwargs):
        seen.append(kwargs["confined"])
        return wired(*args, **kwargs)

    monkeypatch.setattr(rpr, "_invoke_agent", invoke)
    monkeypatch.setattr(
        rpr, "_head_standing", lambda *a: rpr.head_programs.Standing(_REVIEWED, **standing)
    )
    assert rpr.main() == 0
    assert seen and set(seen) == {confined}


def test_a_composing_verb_s_standing_is_not_taken_again(rpr, monkeypatch, tmp_path) -> None:
    """`land-work` hands its test on, so the person is asked once (DEC-067 point 4)."""
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=invoked,
    )

    def again(*_args):
        raise AssertionError("the test was taken twice")

    monkeypatch.setattr(rpr, "_head_standing", again)
    standing = rpr.head_programs.Standing(_REVIEWED)
    assert rpr.review(["147"], standing=standing).exit_code == 0
    assert invoked


def test_two_open_prs_sharing_the_branch_s_name_stop_the_review(rpr, monkeypatch, capsys) -> None:
    import subprocess

    prs = [{"number": n, "headRefName": "feat/147-x"} for n in (99, 77)]

    def fake_gh_run(args, config, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout=_json.dumps(prs), stderr="")

    monkeypatch.setattr(rpr, "gh_run", fake_gh_run)
    with pytest.raises(rpr.head_programs.TwoOpen, match="#99 and #77"):
        rpr._find_pr_for_branch("feat/147-x", {})


# ---- in a seat's clone, each reviewer works in a clone of its own (ADR-102) ----------


def _reviewer_clone(rpr, **overrides):
    fields = {
        "commit": "e" * 40,
        "remote": "upstream",
        "url": "https://github.com/owner/repo",
        "default_branch": "main",
        "branches": (),
        "head_ref": "refs/pull/99/head",
        "head": _REVIEWED,
        **overrides,
    }
    return rpr.agent_runs.ReviewerClone(**fields)


def _in_a_seats_clone(rpr, monkeypatch, found) -> list[tuple]:
    """A seat's clone, whose reviewer's clone reads as `found`: a clone, or why
    there is none. Returns each read of it."""
    reads: list[tuple] = []
    monkeypatch.setattr(rpr.reviewer_clones, "in_seat_clone", lambda *_a: True)

    def read_clone(pr_number, head, base, config):
        reads.append((pr_number, head, base))
        return found

    monkeypatch.setattr(rpr.reviewer_clones, "read_clone", read_clone)
    return reads


def test_in_a_seats_clone_each_reviewer_works_in_a_clone_of_its_own(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    invoked: list[str] = []
    clones: list[tuple] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer", "critic")),
        invoked=invoked,
        clones=clones,
    )
    clone = _reviewer_clone(rpr)
    reads = _in_a_seats_clone(rpr, monkeypatch, clone)
    assert rpr.main() == 0
    assert sorted(invoked) == ["critic", "reviewer"]
    assert clones == [(clone, 147), (clone, 147)]
    # Read once, for the head every reviewer is shown, against the PR's base.
    assert reads == [(99, _REVIEWED, "main")]
    out = capsys.readouterr().out
    assert "working folder: a clone of its own for each reviewer, at main's head eeeeeee" in out


def test_outside_a_seats_clone_reviewers_work_in_the_checkout(rpr, monkeypatch, tmp_path) -> None:
    invoked: list[str] = []
    clones: list[tuple] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=invoked,
        clones=clones,
    )

    def never(*_a):
        raise AssertionError("no clone is read outside a seat's clone")

    monkeypatch.setattr(rpr.reviewer_clones, "read_clone", never)
    assert rpr.main() == 0
    assert clones == [(None, 147)]


def test_a_reviewers_clone_that_cannot_be_had_refuses_the_review(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=invoked,
    )
    _in_a_seats_clone(rpr, monkeypatch, "the code host did not answer")
    run = rpr.review(["147", "--no-native"])
    assert run.exit_code == 2
    assert invoked == []
    assert "the code host did not answer" in run.reason
    err = capsys.readouterr().err
    assert "[reviewer] not run — no reviewer's clone can be asked for" in err


def test_a_dry_run_in_a_seats_clone_reads_no_clone(rpr, monkeypatch, tmp_path) -> None:
    invoked: list[str] = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=rpr.Resolution(required_local=("reviewer",)),
        invoked=invoked,
        argv=("--dry-run",),
    )
    reads = _in_a_seats_clone(rpr, monkeypatch, _reviewer_clone(rpr))
    assert rpr.main() == 0
    assert (invoked, reads) == ([], [])


def _capture_clone_run(rpr, monkeypatch, run) -> dict:
    captured: dict = {}

    def fake_run_in_review_clone(name, brief, **kwargs):
        captured.update(name=name, brief=brief, **kwargs)
        return run

    def never(*_a, **_k):
        raise AssertionError("a reviewer in a clone of its own runs in no folder")

    monkeypatch.setattr(rpr.agent_runs, "run_in_review_clone", fake_run_in_review_clone)
    monkeypatch.setattr(rpr.agent_runs, "run_agent", never)
    return captured


def test_invoke_agent_runs_a_reviewer_in_its_clone(rpr, monkeypatch) -> None:
    done = rpr.agent_runs.AgentRun(
        rpr.agent_runs.FINISHED, exit_code=0, output="Reviewer agent (local, reviewer): APPROVED\n"
    )
    captured = _capture_clone_run(rpr, monkeypatch, done)
    clone = _reviewer_clone(rpr)
    verdict = rpr._invoke_agent(
        "reviewer", 99, {}, 720, effort="low", folder=REPO_ROOT, sha=_REVIEWED, clone=clone
    )
    assert verdict == ("APPROVED", "")
    assert (captured["clone"], captured["limit_seconds"], captured["effort"]) == (
        clone,
        720,
        "low",
    )
    assert "Its working tree holds the default branch's head" in captured["brief"]


def test_a_run_folder_that_cannot_be_written_names_the_way_out(rpr, monkeypatch) -> None:
    refused = rpr.agent_runs.AgentRun(
        rpr.agent_runs.REFUSED,
        reason="the run root cannot be made: Operation not permitted",
        refusal_cause=rpr.agent_runs.RUN_FOLDER,
    )
    _capture_clone_run(rpr, monkeypatch, refused)
    lines: list[str] = []
    verdict = rpr._invoke_agent(
        "reviewer",
        99,
        {},
        folder=REPO_ROOT,
        clone=_reviewer_clone(rpr),
        issue=147,
        say=lambda *values, file=None: lines.append(" ".join(map(str, values))),
    )
    assert verdict == (None, "")
    assert lines[0] == (
        "  [reviewer] invocation refused: the run root cannot be made: Operation not permitted"
    )
    assert "Run `pkit pm review-pr 147` at your own terminal, outside the sandbox" in lines[1]


def test_another_refusal_in_a_clone_names_no_way_out(rpr, monkeypatch) -> None:
    refused = rpr.agent_runs.AgentRun(rpr.agent_runs.REFUSED, reason="the head moved")
    _capture_clone_run(rpr, monkeypatch, refused)
    lines: list[str] = []
    rpr._invoke_agent(
        "reviewer",
        99,
        {},
        folder=REPO_ROOT,
        clone=_reviewer_clone(rpr),
        issue=147,
        say=lambda *values, file=None: lines.append(" ".join(map(str, values))),
    )
    assert lines == ["  [reviewer] invocation refused: the head moved"]


def test_the_brief_of_a_reviewer_in_its_clone_says_what_its_tree_holds(rpr) -> None:
    clone = _reviewer_clone(rpr, branches=("release",))
    brief = rpr._review_brief(
        "reviewer", 99, base="release", head="feat/147-x", sha=_REVIEWED, clone=clone
    )
    assert f"Its working tree holds the default branch's head, {'e' * 40}, not the change" in brief
    assert f"`git show {_REVIEWED}:<path>`" in brief
    # The base is named through the clone's one remote.
    assert f"`git diff upstream/release...{_REVIEWED}`" in brief
    assert "origin/" not in brief
    # Outside a clone of its own, the brief is as it was.
    plain = rpr._review_brief("reviewer", 99, base="release", head="feat/147-x", sha=_REVIEWED)
    assert "working tree holds" not in plain
    assert f"`git diff origin/release...{_REVIEWED}`" in plain


@pytest.mark.parametrize("confined", [False, True], ids=["may-start", "start-nothing"])
def test_the_brief_of_a_reviewer_in_its_clone_names_the_checkout_for_the_change_check(
    rpr, confined
) -> None:
    """In its clone, a reviewer is told where it checks the head out to run the change
    check, unless the head may start nothing, which it then checks out nowhere (#3890,
    DEC-067 point 5)."""
    brief = rpr._review_brief(
        "reviewer",
        99,
        base="release",
        head="feat/147-x",
        sha=_REVIEWED,
        confined=confined,
        clone=_reviewer_clone(rpr, branches=("release",)),
    )
    checkout = f"`git worktree add --detach .agent-workspace/head {_REVIEWED}`"
    check = f"`pkit friction check --base upstream/release --head {_REVIEWED}`"
    assert (checkout in brief, check in brief) == (not confined, not confined)
    assert (rpr.START_NOTHING in brief) is confined


# ---- a clash between changes, before the reviewers run (DEC-090 point 3) -----


def _clash_world(rpr, monkeypatch, tmp_path, ahead_line: int, mine_line: int):
    """A real repository holding PR #12, ahead in line, and this run's PR #99, each
    editing `b.txt`; the check's key on and its reads of the host stood in for. The
    head of PR #99."""
    from datetime import timedelta

    from tests.clash_repo import T0, Repo

    repo = Repo(tmp_path / "repo")
    ahead = repo.edit("feat/12-a", "b.txt", ahead_line, "ahead")
    head = repo.edit("feat/147-x", "b.txt", mine_line, "mine")
    monkeypatch.chdir(repo.root)
    clashes = rpr.clashes
    on = clashes.waits_key.Key(clashes.waits_key.ON, "on in a test")
    monkeypatch.setattr(clashes, "read_key", lambda root: on)
    line = (
        clashes.Change(12, ahead, T0, "feat: the first"),
        clashes.Change(99, head, T0 + timedelta(minutes=20)),
    )
    monkeypatch.setattr(clashes, "read_line", lambda base, config: clashes.Line(base, line))
    monkeypatch.setattr(clashes, "base_tip", lambda base: (repo.tip(), ""))
    monkeypatch.setattr(clashes, "now", lambda: T0 + timedelta(hours=1))
    return head


def test_a_change_held_behind_a_change_ahead_runs_no_reviewer(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """On real git: PR #12, ahead in line, edits the line PR #99 edits, so no
    reviewer runs and the review exits held."""
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    head = _clash_world(rpr, monkeypatch, tmp_path, 5, 5)
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked, heads=[head] * 9)
    assert rpr.main() == rpr.EXIT_HELD == 4
    assert invoked == []
    err = capsys.readouterr().err
    assert "clash: held — PR #99 clashes with PR #12 (feat: the first)" in err
    assert "in `b.txt`" in err


def test_an_idle_change_ahead_goes_back_to_draft_and_the_review_runs(
    rpr, monkeypatch, tmp_path, capsys
) -> None:
    """On real git: PR #12, ahead in line, edits the line PR #99 edits but has had no
    work for ten days and its reviewers have not approved it, so the review returns
    it to draft and runs (project-management DEC-092 point 2)."""
    from datetime import timedelta

    from tests.clash_repo import T0

    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    head = _clash_world(rpr, monkeypatch, tmp_path, 5, 5)
    clashes = rpr.clashes
    idle = clashes.idle_changes
    [ahead, mine] = clashes.read_line("main", {}).changes
    signs = idle.Signs(last_activity=T0 - timedelta(days=10))
    line = (clashes.Change(ahead.number, ahead.head, ahead.place, ahead.title, signs), mine)
    monkeypatch.setattr(clashes, "read_line", lambda base, config: clashes.Line(base, line))
    monkeypatch.setattr(clashes, "read_days", lambda root: idle.Days(7, "absent, so 7"))
    monkeypatch.setattr(idle, "_all_approve", lambda number, config, root: False)
    drafted: list[str] = []

    def gh(argv, config, check=False):
        drafted.append(" ".join(argv))
        return subprocess.CompletedProcess(argv, 0, "[]", "")

    monkeypatch.setattr(idle, "gh_run", gh)
    monkeypatch.setattr(idle.comment, "post_audit_once", lambda *args, **kwargs: True)
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked, heads=[head] * 9)
    assert rpr.main() == 0
    assert invoked == ["reviewer"]
    assert drafted == ["gh pr ready 12 --undo"]
    out = capsys.readouterr().out
    assert "clash: PR #12 went back to draft" in out
    assert "it held PR #99 in `b.txt`" in out


def test_a_change_clear_of_the_line_is_reviewed(rpr, monkeypatch, tmp_path, capsys) -> None:
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    head = _clash_world(rpr, monkeypatch, tmp_path, 2, 8)
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked, heads=[head] * 9)
    assert rpr.main() == 0
    assert invoked == ["reviewer"]
    assert "clash: none with main" in capsys.readouterr().out


def test_with_the_checks_off_a_clashing_change_is_reviewed_as_before(
    rpr, monkeypatch, tmp_path
) -> None:
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    head = _clash_world(rpr, monkeypatch, tmp_path, 5, 5)
    off = rpr.clashes.waits_key.Key(rpr.clashes.waits_key.OFF, "off")
    monkeypatch.setattr(rpr.clashes, "read_key", lambda root: off)
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked, heads=[head] * 9)
    assert rpr.main() == 0
    assert invoked == ["reviewer"]


@pytest.mark.parametrize(
    ("kind", "code"),
    [("base", 5), ("ask", 6)],
)
def test_a_clash_with_the_base_or_a_third_clash_runs_no_reviewer(
    rpr, monkeypatch, tmp_path, capsys, kind: str, code: int
) -> None:
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    outcome = rpr.clashes.Outcome(kind, ("clash: the lines it says",))
    monkeypatch.setattr(rpr.clashes, "check", lambda asked, root, config: outcome)
    assert rpr.main() == code
    assert invoked == []
    assert "clash: the lines it says" in capsys.readouterr().err


def test_an_untested_review_goes_on_and_says_so(rpr, monkeypatch, tmp_path, capsys) -> None:
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    _wire_main(rpr, monkeypatch, tmp_path, resolution=resolution, invoked=invoked)
    outcome = rpr.clashes.Outcome("untested", ("clash: not tested — why; the review goes on",))
    monkeypatch.setattr(rpr.clashes, "check", lambda asked, root, config: outcome)
    assert rpr.main() == 0
    assert invoked == ["reviewer"]
    assert "[warn] clash: not tested" in capsys.readouterr().err


def test_a_persons_bypass_reaches_the_check(rpr, monkeypatch, tmp_path) -> None:
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    asked: list = []
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=resolution,
        invoked=invoked,
        argv=("--bypass-clash", "the release waits on it"),
    )

    def check(question, root, config):
        asked.append(question)
        return rpr.clashes.Outcome("clear", bypassed="https://example.test/c/1")

    monkeypatch.setattr(rpr.clashes, "check", check)
    assert rpr.main() == 0
    [question] = asked
    assert (question.phase, question.bypass) == ("review", "the release waits on it")


def test_a_dry_run_posts_no_bypass(rpr, monkeypatch, tmp_path) -> None:
    """On real git: PR #99 is held behind PR #12, and a dry run given a person's
    bypass posts no go-ahead, which would last on the PR past the run."""
    resolution = rpr.Resolution(required_local=("reviewer",))
    invoked: list[str] = []
    posted: list[int] = []
    head = _clash_world(rpr, monkeypatch, tmp_path, 5, 5)
    _wire_main(
        rpr,
        monkeypatch,
        tmp_path,
        resolution=resolution,
        invoked=invoked,
        heads=[head] * 9,
        argv=("--dry-run", "--bypass-clash", "the release waits on it"),
    )
    # A dry run reads no tips, so the check tests the head the host names.
    monkeypatch.setattr(
        rpr,
        "_find_pr_for_branch",
        lambda branch, config: {"number": 99, "baseRefName": "main", "headRefOid": head},
    )
    monkeypatch.setattr(
        rpr.clashes, "post_audit", lambda number, key, body, config: posted.append(number) or True
    )
    rpr.main()
    assert posted == []
    assert invoked == []
