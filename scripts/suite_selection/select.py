"""The deciding job's selection: which tests a pull request's full run runs (ADR-114).

`.github/workflows/checks.yml` runs the base's copy of this command in the deciding job,
once per run, in the base's tree, with the pull request's checkout named and the token
the job holds:

    uv run --project <base> --frozen python -m scripts.suite_selection select \\
        --checkout <the pull request's checkout> --out <folder>

It writes the selection to `<folder>/selection.json` (`document`), which the job keeps
as the artifact `test-selection` for every part, and two outputs:

- `selection=selected` where the parts run only the tests the change can reach, and
  `selection=whole` where they run the whole suite;
- `main=green` or `main=red`, by `main`'s newest finished run of `checks` on a push,
  or `main=unknown`. The job names the short form only where `main` is green.

Its summary says what the run runs and why, and what share of the suite's tests and
of their time the selection holds, or would hold. Only a pull request selects, and
every doubt runs the whole suite. It exits 0 whatever it decides.
"""

from __future__ import annotations

import argparse
import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from scripts import short_check
from scripts.short_check import Full
from scripts.suite_selection import change, decision, document, github, reach_map, run_all, switch
from scripts.suite_selection.document import Selection
from tests.slices import TABLE, read_table

PULL_REQUEST = "pull_request"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Outcome:
    """What the command decided: the selection, whether `main` is green, and the tests
    the map it read knows, none where it read none."""

    selection: Selection
    main: str
    known: Sequence[str] = ()


def decide(
    env: Mapping[str, str],
    checkout: Path,
    scratch: Path,
    api: github.Api,
    download: github.Download,
    root: Path = switch.ROOT,
) -> Outcome:
    """The selection for this run, and `main`'s state; every doubt runs the whole suite."""
    event = env.get("GITHUB_EVENT_NAME", "")
    if event != PULL_REQUEST:
        return Outcome(decision.whole(f"a `{event}` run never selects"), UNKNOWN)
    main = UNKNOWN
    try:
        repository = env["GITHUB_REPOSITORY"]
        main = github.main_state(api, repository)
        if main == github.RED:
            return Outcome(
                decision.whole(
                    "the whole suite runs, since `main`'s newest finished run of `checks` failed"
                ),
                main,
            )
        off = _off(api, repository, checkout, root)
        found = github.newest_map(api, repository, lambda c: _ancestor(checkout, c, "HEAD"))
        download(found.id, github.MAP_ARTIFACT, scratch / "map")
        reach = reach_map.read(scratch / "map" / reach_map.MAP_FILE)
        if reach.commit != found.commit:
            raise Full("the map names another commit than the run that kept it")
        changed = change.between(checkout, reach.commit, "HEAD")
        reasons = run_all.reasons(changed, checkout)
        return Outcome(
            decision.select(reach, changed, reasons, off=off, map_run=found.url),
            main,
            sorted(reach.tests),
        )
    except (Full, KeyError, reach_map.Unreadable, change.Unknown, switch.Unreadable) as exc:
        return Outcome(decision.whole(f"the whole suite runs on a doubt: {exc}"), main)


def _off(api: github.Api, repository: str, checkout: Path, root: Path) -> str | None:
    """Why selection is off, or a miss stands, or None where it is on."""
    state = switch.read(root)
    if not state.on:
        return state.why
    switched = switch.set_at(root)
    return github.miss_standing(api, repository, lambda c: _ancestor(checkout, switched, c))


def _ancestor(repository: Path, older: str, newer: str) -> bool:
    """Whether `older` is `newer` or one of its ancestors, in `repository`."""
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer],
        cwd=repository,
        capture_output=True,
        check=False,
    )
    return done.returncode == 0


# --- the report -----------------------------------------------------------------------


def summary(outcome: Outcome, times: Mapping[str, int]) -> str:
    """The deciding job's section on the selection: what runs, why, and its share."""
    found = outcome.selection
    if found.selected:
        title = "the tests the change can reach"
    elif found.would_be:
        title = "the whole suite, and the selection it would have run"
    else:
        title = "the whole suite"
    lines = [f"### The test selection: {title}", "", f"{_shown(found.why)}."]
    tests = outcome.known
    if found.left_out:
        left_out = set(found.left_out)
        kept = [t for t in tests if t not in left_out]
        total = sum(times.get(t, 0) for t in tests) or 1
        share = sum(times.get(t, 0) for t in kept) / total
        verb = "holds" if found.selected else "would hold"
        lines += [
            "",
            f"The selection {verb} {len(kept):,} of the {len(tests):,} tests the map knows, "
            f"{share:.0%} of their time in the table of test times, and every test the map "
            "does not know.",
        ]
    if found.map_run:
        lines += ["", f"The map: {found.map_run}, of {found.map_commit[:12]}."]
    lines += ["", f"`main`'s newest run of `checks` on a push: {outcome.main}.", "", "ADR-114."]
    return "\n".join(lines) + "\n"


def _shown(text: str) -> str:
    """Text that may quote a path the change names, its control characters escaped, as
    the decider's summary escapes them."""
    return short_check._shown(text)


def main(
    argv: Sequence[str],
    env: Mapping[str, str] | None = None,
    api: github.Api = short_check.gh_api,
    download: Callable[[str], github.Download] = github.gh_download,
) -> int:
    env = os.environ if env is None else env
    parser = argparse.ArgumentParser(prog="python -m scripts.suite_selection select")
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        outcome = decide(
            env,
            args.checkout.resolve(),
            args.out,
            api,
            download(env.get("GITHUB_REPOSITORY", "")),
        )
    except Exception as exc:  # any fault of its own is a doubt too, so the suite runs whole
        outcome = Outcome(
            decision.whole(f"the selection could not be made ({type(exc).__name__}: {exc})"),
            UNKNOWN,
        )
    document.write(args.out / document.FILE, outcome.selection)
    report = summary(outcome, _times())
    print(report, end="")
    _append(env, "GITHUB_STEP_SUMMARY", report)
    mode = "selected" if outcome.selection.selected else "whole"
    _append(env, "GITHUB_OUTPUT", f"main={outcome.main}\nselection={mode}\n")
    return 0


def _times() -> Mapping[str, int]:
    try:
        return read_table(TABLE)
    except (OSError, ValueError, KeyError):
        return {}


def _append(env: Mapping[str, str], name: str, text: str) -> None:
    if env.get(name):
        with open(env[name], "a", encoding="utf-8") as out:
            out.write(text)
