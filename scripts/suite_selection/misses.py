"""A miss on `main`: a test a pull request's selection left out, which then failed.

ADR-114 point 9 decides what a miss is and what it does.

`.github/workflows/checks.yml` runs this after the parts of each full run on a push to
`main`, in two steps, the first holding no token:

    python -m scripts.suite_selection misses rerun --report <part>=<folder>... --out <folder>
    python -m scripts.suite_selection misses judge --out <folder>

- **rerun** reads the tests that failed from the parts' reports, and runs them once
  more. Those that fail again, it writes to `<out>/again.json`. A part that failed and
  whose own report names no failing test, as one that timed out, cannot be judged, and
  is written too, whatever the other parts' reports name.
- **judge** reads that file and GitHub: the pull request whose merge made this commit,
  and the selection its last full run kept. A test that failed again is a miss where
  that run selected and left it out. A landing with no pull request, or whose last
  full run did not select, has none. A failure that cannot be judged counts as one.

Where it finds a miss, judge writes `<out>/miss.json`, which the job keeps as the
artifact `selection-miss`, and which turns selection off for every pull request until a
change sets the switch on anew (`github.miss_standing`). It says what it found in the
job's summary, and exits 0 whatever it finds: a miss fails nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from scripts import short_check
from scripts.short_check import Full
from scripts.suite_selection import github

AGAIN = "again.json"
MISS = "miss.json"

#: The parts whose reports name the tests that ran, by their jobs' ids: each slice,
#: however many the workflow has (ADR-078 point 5), and the remainder.
TEST_PART = re.compile(r"slice-[1-9][0-9]*|rest")


@dataclass(frozen=True)
class Again:
    """The tests that failed twice, and the parts whose failures cannot be judged."""

    failed: Sequence[str]
    unjudged: Sequence[str]


def failed_in(reports: Sequence[Path]) -> list[str]:
    """The tests the parts' reports say failed, each once, in order."""
    found: list[str] = []
    for folder in reports:
        for ran in sorted(folder.rglob("ran.json")):
            try:
                said = json.loads(ran.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            held = cast("Mapping[str, Any]", said) if isinstance(said, Mapping) else {}
            for test in cast("list[Any]", held.get("failed") or []):
                if isinstance(test, str) and test not in found:
                    found.append(test)
    return found


def unjudged_parts(needs: Mapping[str, Any], named: Mapping[str, Sequence[str]]) -> list[str]:
    """The parts that ran tests and did not pass, whose own report names no failing test.

    `named` holds, by part, the tests its report says failed. A part's failure is judged
    by its own report alone: another part's failing test says nothing of a part that
    timed out before it wrote one.
    """
    return [
        part
        for part, job in needs.items()
        if TEST_PART.fullmatch(part)
        and cast("Mapping[str, Any]", job or {}).get("result") not in ("success", None)
        and not named.get(part)
    ]


def _part_report(given: str) -> tuple[str, Path]:
    part, sep, folder = given.partition("=")
    if not sep or not TEST_PART.fullmatch(part) or not folder:
        raise argparse.ArgumentTypeError(
            f"{given!r} is not <part>=<folder>, with a part of slice-<i> or rest"
        )
    return part, Path(folder)


def rerun(failed: Sequence[str], scratch: Path) -> list[str]:
    """Of `failed`, the tests that fail when run once more."""
    if not failed:
        return []
    listed = scratch / "tests.txt"
    listed.write_text("\n".join(failed) + "\n", encoding="utf-8")
    report = scratch / "again"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            f"@{listed}",
            f"--test-report={report}",
        ],
        check=False,
    )
    try:
        said = json.loads((report / "ran.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return list(failed)
    return [t for t in said.get("failed") or [] if t in failed]


@dataclass(frozen=True)
class Judged:
    """Whether a miss was found, which tests it holds, and why."""

    miss: bool
    tests: Sequence[str]
    why: str


def judge(
    again: Again,
    api: github.Api,
    repository: str,
    commit: str,
    download: github.Download,
    scratch: Path,
) -> Judged:
    """Whether the tests that failed twice on `commit` are a miss."""
    if not again.failed and not again.unjudged:
        return Judged(False, (), "no test failed when run once more")
    try:
        pr = github.landing_pull_request(api, repository, commit)
        if pr is None:
            return Judged(False, (), "no pull request landed this commit, so it has no miss")
        selection = github.last_full_selection(api, repository, pr, download, scratch)
    except Full as exc:
        return Judged(
            True, again.failed, f"the failure cannot be judged, so it counts as a miss: {exc}"
        )
    if selection is None or not selection.selected:
        return Judged(
            False, (), f"the last full run on #{pr.number} did not select, so it has no miss"
        )
    if again.unjudged:
        return Judged(
            True,
            (),
            f"{', '.join(again.unjudged)} failed and named no test, after #{pr.number}'s last "
            "full run selected, so it counts as a miss",
        )
    left_out = set(selection.left_out)
    missed = [t for t in again.failed if t in left_out]
    if not missed:
        return Judged(False, (), f"#{pr.number}'s last full run kept every test that failed twice")
    return Judged(True, missed, f"#{pr.number}'s last full run left out tests that failed twice")


def summary(judged: Judged) -> str:
    title = "a miss" if judged.miss else "no miss"
    lines = [f"### The test selection on `main`: {title}", "", f"{short_check._shown(judged.why)}."]
    if judged.tests:
        lines += ["", *(f"- `{t.replace('`', chr(39))}`" for t in judged.tests[:50])]
    if judged.miss:
        lines += [
            "",
            "Selection is off for every pull request until a change sets it on anew, once "
            "the gap is mended and planted faults prove the selector again (ADR-114 point 9).",
        ]
    return "\n".join(lines) + "\n"


def main(
    argv: Sequence[str], env: Mapping[str, str] | None = None, api: github.Api = short_check.gh_api
) -> int:
    env = os.environ if env is None else env
    parser = argparse.ArgumentParser(prog="python -m scripts.suite_selection misses")
    steps = parser.add_subparsers(dest="step", required=True)
    again_step = steps.add_parser("rerun")
    again_step.add_argument("--report", type=_part_report, action="append", default=[])
    again_step.add_argument("--out", type=Path, required=True)
    judge_step = steps.add_parser("judge")
    judge_step.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.step == "rerun":
        reports = cast("list[tuple[str, Path]]", args.report)
        named = {part: failed_in([folder]) for part, folder in reports}
        failed = failed_in([folder for _part, folder in reports])
        needs = json.loads(env.get("PKIT_NEEDS") or "{}")
        with tempfile.TemporaryDirectory() as scratch:
            twice = rerun(failed, Path(scratch))
        document = {"failed": twice, "unjudged": unjudged_parts(needs, named)}
        (args.out / AGAIN).write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
        return 0
    said = json.loads((args.out / AGAIN).read_text(encoding="utf-8"))
    again = Again(list(said.get("failed") or []), list(said.get("unjudged") or []))
    repository = env.get("GITHUB_REPOSITORY", "")
    with tempfile.TemporaryDirectory() as scratch:
        judged = judge(
            again,
            api,
            repository,
            env.get("GITHUB_SHA", ""),
            github.gh_download(repository),
            Path(scratch),
        )
    if judged.miss:
        record = {
            "commit": env.get("GITHUB_SHA", ""),
            "tests": list(judged.tests),
            "why": judged.why,
        }
        (args.out / MISS).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    report = summary(judged)
    print(report, end="")
    if env.get("GITHUB_STEP_SUMMARY"):
        with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(report)
    return 0
