"""What the selector, the finder of misses and the proof read of GitHub (ADR-114).

Each reading answers one question, from GitHub's own record of the workflows' runs
and the artifacts they kept, through `gh` and the token the job holds. A reading that
cannot answer raises `short_check.Full`, the decider's doubt, which runs the whole
suite, as it makes the short check full:

- **whether `main` is red:** its newest finished run of `checks` on a push failed;
- **the newest trusted map:** kept by a passing run of the traced workflow on a push
  to `main` of this repository, and no other run;
- **whether a miss stands:** a run of `checks` on a push to `main` kept a miss, on a
  commit that holds the switch as it was last set;
- **what a landing's pull request selected:** the selection its last full run kept.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

from scripts import short_check
from scripts.short_check import Full, PullRequest
from scripts.suite_selection import document
from scripts.suite_selection.document import Selection

Api = short_check.Api

#: Fetches one named artifact of a run into a folder: the run's id, the name, the folder.
Download = Callable[[int, str, Path], None]

#: The traced run's workflow, the artifact holding its map, and the branch it runs on.
TRACED_WORKFLOW = ".github/workflows/test-reach.yml"
MAP_ARTIFACT = "test-reach-map"
MAIN = "main"

#: The artifact a run of `checks` on `main` keeps where it found a miss.
MISS_ARTIFACT = "selection-miss"

#: The deciding job of `checks`, and its step that selects, by the names GitHub shows.
DECIDE_JOB = "decide the form"
SELECT_STEP = "Select the tests the change can reach"

GREEN, RED = "green", "red"


@dataclass(frozen=True)
class MapRun:
    """A passing traced run on `main` that kept a map: its id, address and commit."""

    id: int
    url: str
    commit: str


def main_state(api: Api, repository: str) -> str:
    """Whether `main`'s newest finished run of `checks` on a push passed, `GREEN`, or
    did not, `RED`."""
    listed = _mapping(
        api(
            f"repos/{repository}/actions/workflows/{short_check.WORKFLOW_FILE}/runs"
            f"?branch={MAIN}&event=push&status=completed&per_page=1"
        )
    ).get("workflow_runs")
    runs = [
        _mapping(run) for run in (cast("list[Any]", listed) if isinstance(listed, list) else [])
    ]
    if not runs or not _of(runs[0], repository, short_check.WORKFLOW_PATH):
        raise Full("no finished run of `checks` on a push to `main` can be read")
    return GREEN if runs[0].get("conclusion") == "success" else RED


def newest_map(
    api: Api, repository: str, usable: Callable[[str], bool] = lambda _commit: True
) -> MapRun:
    """The newest map a passing traced run on a push to `main` of `repository` kept,
    of a commit `usable` accepts."""
    for artifact, run in _artifacts_of(api, repository, MAP_ARTIFACT):
        if artifact.get("expired") or not _of(run, repository, TRACED_WORKFLOW):
            continue
        commit = str(run.get("head_sha") or "")
        if run.get("conclusion") == "success" and usable(commit):
            return MapRun(int(run["id"]), str(run.get("html_url") or ""), commit)
    raise Full("no passing traced run on `main` kept a map that can be used")


def miss_standing(api: Api, repository: str, holds_switch: Callable[[str], bool]) -> str | None:
    """Why a miss stands, or None: a run of `checks` on a push to `main` kept one, on a
    commit `holds_switch` says holds the switch as it was last set. A record whose own
    file has expired still counts, since only its run is read."""
    for _artifact, run in _artifacts_of(api, repository, MISS_ARTIFACT):
        if _of(run, repository, short_check.WORKFLOW_PATH) and holds_switch(
            str(run.get("head_sha") or "")
        ):
            return (
                f"a miss found on `main` ({run.get('html_url')}) stands, so selection is off "
                "until a change sets it on anew"
            )
    return None


def _artifacts_of(
    api: Api, repository: str, name: str
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    """The artifacts named `name`, newest first, each with the run that kept it."""
    listed = _mapping(
        api(f"repos/{repository}/actions/artifacts?name={quote(name)}&per_page=100")
    ).get("artifacts")
    if not isinstance(listed, list):
        raise Full(f"the artifacts named `{name}` cannot be listed")
    artifacts = [_mapping(a) for a in cast("list[Any]", listed) if _mapping(a).get("name") == name]
    artifacts.sort(key=lambda a: str(a.get("created_at") or ""), reverse=True)
    found: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    for artifact in artifacts:
        run_id = _mapping(artifact.get("workflow_run")).get("id")
        if isinstance(run_id, int):
            found.append((artifact, _mapping(api(f"repos/{repository}/actions/runs/{run_id}"))))
    return found


def _of(run: Mapping[str, Any], repository: str, workflow: str) -> bool:
    """A run of `workflow`, on a push to `main` of `repository`."""
    return (
        run.get("path") == workflow
        and run.get("event") == "push"
        and run.get("head_branch") == MAIN
        and _mapping(run.get("repository")).get("full_name") == repository
        and _mapping(run.get("head_repository")).get("full_name") == repository
        and isinstance(run.get("id"), int)
    )


# --- a landing ------------------------------------------------------------------------


def landing_pull_request(api: Api, repository: str, commit: str) -> PullRequest | None:
    """The pull request whose merge made `commit` on `main`, or None where none did."""
    listed = api(f"repos/{repository}/commits/{commit}/pulls")
    if not isinstance(listed, list):
        raise Full(f"the pull requests of {commit[:7]} cannot be read")
    merged = [
        _mapping(p)
        for p in cast("list[Any]", listed)
        if _mapping(p).get("merge_commit_sha") == commit and _mapping(p).get("merged_at")
    ]
    if not merged:
        return None
    if len(merged) > 1:
        raise Full(f"more than one pull request merged as {commit[:7]}")
    pr = merged[0]
    head, base = _mapping(pr.get("head")), _mapping(pr.get("base"))
    number = pr.get("number")
    if not isinstance(number, int):
        raise Full(f"the pull request merged as {commit[:7]} has no number")
    return PullRequest(number, str(head.get("sha")), str(head.get("ref")), str(base.get("ref")))


def last_full_selection(
    api: Api, repository: str, pr: PullRequest, download: Download, scratch: Path
) -> Selection | None:
    """What the last full run of `checks` on `pr` selected, or None where it did not
    run the selector."""
    commits = _commits_of(api, repository, pr)
    listed = _mapping(
        api(
            f"repos/{repository}/actions/workflows/{short_check.WORKFLOW_FILE}/runs"
            f"?event=pull_request&branch={quote(pr.branch, safe='')}&per_page=100"
        )
    ).get("workflow_runs")
    runs = [_mapping(r) for r in (cast("list[Any]", listed) if isinstance(listed, list) else [])]
    ours = [
        r
        for r in runs
        if r.get("path") == short_check.WORKFLOW_PATH and r.get("head_sha") in commits
    ]
    ours.sort(key=lambda r: int(r.get("run_number") or 0), reverse=True)
    for run in ours:
        found, kind = short_check.form(api, repository, run)
        if kind == short_check.PASSED_OVER:
            continue
        if not _selected_in(api, repository, found.id):
            return None
        into = scratch / str(found.id)
        download(found.id, document.ARTIFACT, into)
        try:
            return document.read(into / document.FILE)
        except document.Unreadable as exc:
            raise Full(f"the selection {found.named()} kept cannot be read: {exc}") from exc
    raise Full(f"no full run of `checks` on #{pr.number} was found")


def _commits_of(api: Api, repository: str, pr: PullRequest) -> set[str]:
    listed = api(f"repos/{repository}/pulls/{pr.number}/commits?per_page=100")
    if not isinstance(listed, list) or len(cast("list[Any]", listed)) >= 100:
        raise Full(f"the commits of #{pr.number} cannot be listed whole")
    return {str(_mapping(c).get("sha")) for c in cast("list[Any]", listed)}


def _selected_in(api: Api, repository: str, run_id: int) -> bool:
    """Whether the run's deciding job ran its step that selects."""
    jobs = _mapping(api(f"repos/{repository}/actions/runs/{run_id}/jobs?per_page=100")).get("jobs")
    named = [
        _mapping(j)
        for j in (cast("list[Any]", jobs) if isinstance(jobs, list) else [])
        if _mapping(j).get("name") == DECIDE_JOB
    ]
    if len(named) != 1:
        raise Full(f"run {run_id} has no single job `{DECIDE_JOB}`")
    steps = named[0].get("steps")
    for step in cast("list[Any]", steps) if isinstance(steps, list) else []:
        held = _mapping(step)
        if held.get("name") == SELECT_STEP:
            return held.get("conclusion") not in (None, "skipped")
    return False


# --- gh -------------------------------------------------------------------------------


def gh_download(repository: str) -> Download:
    """A `Download` through `gh run download`."""

    def download(run_id: int, name: str, into: Path) -> None:
        into.mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run(
                [
                    "gh",
                    "run",
                    "download",
                    str(run_id),
                    "-R",
                    repository,
                    "-n",
                    name,
                    "-D",
                    str(into),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=short_check.API_TIMEOUT * 5,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Full(
                f"the artifact `{name}` of run {run_id} could not be fetched: {exc}"
            ) from exc
        if done.returncode != 0:
            raise Full(
                f"the artifact `{name}` of run {run_id} could not be fetched: "
                f"{done.stderr.strip()[-300:]}"
            )

    return download


def _mapping(value: object) -> Mapping[str, Any]:
    return cast("Mapping[str, Any]", value) if isinstance(value, Mapping) else {}
