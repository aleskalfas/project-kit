"""The suite's slices, as a full run in CI cuts them (ADR-078 points 5 and 6).

A slice, `scripts/check.sh --shard i/N`, runs the i-th of N shares of the suite's
parallel pass. `tests/conftest.py` hands pytest the options below, and this
module does the rest.

- **The cut.** The tests left once the `serial` mark's filter has run, in the
  order pytest collects them, are cut into N runs of consecutive tests. A test
  weighs its time in the table of test times, `tests/test_times.json`. A test
  the table lacks weighs the mean of the table's times for the tests
  collected, and an entry no test bears is ignored. Each test lies in the share
  where the middle of its weight falls, so a share misses its Nth of the total
  by at most one test's time.
- **The same cut in every slice.** The cut reads only the tests collected and
  the table, both fixed by the run's commit, and holds no randomness. So the
  slices of one run agree, and a contributor can run a slice again.
- **What a slice reports.** A digest of the cut's inputs: the ids of the tests
  collected, in the order the cut follows, with the table and N. Beside it, the
  number of tests collected, the number the share held, how many entries the
  table holds, how many tests collected it lacks, and how many the selection
  left out.
- **The selection first** (ADR-114). Where a pull request's run selected, the
  tests its selection leaves out are left out before the cut, so the cut covers
  the tests kept, and a share may hold none of them. A selection that is off is
  applied to nothing: it only names a failing test it would have left out.

The options:

- `--shard i/N` runs the i-th share. Where the share is empty, pytest exits 5,
  and the aggregator fails the slice, unless the selection left out every test
  of its share.
- `--test-report DIR` writes what the run did into DIR. The process that runs
  the session writes `ran.json`, each test's time, the tests that failed, and those
  of them a selection that is off would have left out. With `--shard`, each
  process that collects writes `cut.json`, the cut's report.
- `--shard-table PATH` reads another table than the committed one.
- `--test-selection FILE` reads the selection the deciding job kept
  (`scripts/suite_selection/document.py`).

**The table** is written by a command, from the times each slice of a full run in
CI keeps as an artifact of the run (`.github/workflows/checks.yml`). By default
it reads the newest full run on `main` that passed and kept them:

    uv run python -m tests.slices table [--run ID]

The command asks `gh` for the run and its artifacts, and says how far apart the
run's runners were, by comparing its tests' times with the same tests' in up to
ten other such runs (`tests/runner_speeds.py`). Whoever refreshes the table reviews
it like any change (the tests README, "Running the suite").
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import pytest
from scripts.suite_selection import document
from scripts.suite_selection.document import Selection

from tests.runner_speeds import runners_apart

#: The committed table of test times.
TABLE = Path(__file__).resolve().with_name("test_times.json")

#: What the digest covers is versioned, so a change to it changes every digest.
DIGEST_FORMAT = "pkit-test-slices 1"

#: The files a run writes under `--test-report`.
CUT_REPORT = "cut.json"
RAN_REPORT = "ran.json"

#: The workflow whose runs keep the times, and the names of the artifacts they keep.
WORKFLOW_FILE = "checks.yml"
ARTIFACT = re.compile(r"test-times-(\d+)-of-(\d+)")

#: How many of `main`'s runs the command looks through for runs that kept the times.
RUNS_READ = 30

#: How many other runs that kept the times the command compares the run's tests with.
OTHER_RUNS = 10

_SHARD = re.compile(r"([1-9][0-9]*)/([1-9][0-9]*)")


@dataclass(frozen=True)
class Shard:
    """The i-th of N shares, counted from 1."""

    index: int
    count: int

    @classmethod
    def parse(cls, text: str) -> Shard:
        matched = _SHARD.fullmatch(text)
        if matched is None or int(matched[1]) > int(matched[2]):
            raise ValueError(f"a shard is i/N, with 1 <= i <= N, not {text!r}")
        return cls(int(matched[1]), int(matched[2]))

    def __str__(self) -> str:
        return f"{self.index}/{self.count}"


# --- the table ----------------------------------------------------------------------


def read_table(path: Path) -> dict[str, int]:
    """Each test's time in the table at `path`, in milliseconds, by its id."""
    document = json.loads(path.read_text(encoding="utf-8"))
    tests = cast("Mapping[str, Mapping[str, float]]", document["tests"])
    return {
        _test_id(module, name): round(seconds * 1000)
        for module, names in tests.items()
        for name, seconds in names.items()
    }


def _test_id(module: str, name: str) -> str:
    return f"{module}::{name}" if name else module


def table_document(times: Mapping[str, float], source: Mapping[str, str]) -> dict[str, Any]:
    """The table for `times`, each test's seconds by its id, grouped by module and in
    order. `source` names the run the times come from."""
    tests: dict[str, dict[str, float]] = {}
    for test in sorted(times):
        module, _, name = test.partition("::")
        tests.setdefault(module, {})[name] = round(times[test], 2)
    return {
        "about": (
            "The time each test of the suite's parallel pass took in a full run in CI, "
            "which the slices are cut by (ADR-078 point 5). Written by "
            "`uv run python -m tests.slices table`, never by hand."
        ),
        **source,
        "tests": tests,
    }


# --- the cut ------------------------------------------------------------------------


def weights(ids: Sequence[str], table: Mapping[str, int]) -> list[int]:
    """Each test's weight in milliseconds: its time in the table, or the mean of the
    times the table holds for the tests collected where the table lacks it: most tests
    are quick, so the median would weigh a new module of slow tests as almost nothing.
    An entry no test bears weighs in nothing. Every test weighs at least one millisecond."""
    listed = [table[test] for test in ids if test in table]
    mean = sum(listed) // len(listed) if listed else 1
    return [max(1, table.get(test, mean)) for test in ids]


def assign(ids: Sequence[str], table: Mapping[str, int], count: int) -> list[int]:
    """The share, from 0, of each test in `ids`, in order. Each test lies in the share
    where the middle of its weight falls, so the shares are runs of consecutive
    tests, and each misses its Nth of the total by at most one test's weight."""
    weighed = weights(ids, table)
    total = sum(weighed)
    shares: list[int] = []
    before = 0
    for weight in weighed:
        shares.append(min(count - 1, count * (2 * before + weight) // (2 * total)))
        before += weight
    return shares


def cut(ids: Sequence[str], table: Mapping[str, int], count: int) -> list[list[str]]:
    """The tests of each of the `count` shares, in order."""
    shares: list[list[str]] = [[] for _ in range(count)]
    for test, share in zip(ids, assign(ids, table, count), strict=True):
        shares[share].append(test)
    return shares


def digest(ids: Sequence[str], table: Mapping[str, int], count: int) -> str:
    """The digest of the cut's inputs: the ids in the order the cut follows, the table
    and the number of shares. It names no share, so every slice of a run reports it."""
    hashed = hashlib.sha256(f"{DIGEST_FORMAT}\n{count}\n".encode())
    hashed.update(json.dumps(table, sort_keys=True, separators=(",", ":")).encode())
    for test in ids:
        hashed.update(f"\n{test}".encode())
    return f"sha256:{hashed.hexdigest()}"


# --- the plugin ---------------------------------------------------------------------


def addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("slices", "the suite's slices (tests/slices.py, ADR-078)")
    group.addoption(
        "--shard",
        metavar="i/N",
        help="run only the i-th of N shares of the tests collected, cut by the table of times",
    )
    group.addoption(
        "--shard-table",
        metavar="PATH",
        default=str(TABLE),
        help="the table of test times the cut reads (default: tests/test_times.json)",
    )
    group.addoption(
        "--test-report",
        metavar="DIR",
        help="write each test's time and the tests that failed, and the cut, into DIR",
    )
    group.addoption(
        "--test-selection",
        metavar="FILE",
        help="leave out the tests the selection FILE leaves out, where it selected (ADR-114)",
    )


def configure(config: pytest.Config) -> None:
    """Register the slices' hooks where an option asks for them."""
    shard = cast("str | None", config.getoption("shard"))
    report = cast("str | None", config.getoption("test_report"))
    chosen = cast("str | None", config.getoption("test_selection"))
    if shard is None and report is None and chosen is None:
        return
    try:
        parsed = Shard.parse(shard) if shard is not None else None
    except ValueError as exc:
        raise pytest.UsageError(f"--shard: {exc}") from exc
    try:
        selection = document.read(Path(chosen)) if chosen is not None else None
    except document.Unreadable as exc:
        raise pytest.UsageError(f"--test-selection: {exc}") from exc
    table = Path(cast("str", config.getoption("shard_table")))
    plugin = Slices(config, parsed, table, Path(report).resolve() if report else None, selection)
    config.pluginmanager.register(plugin, "pkit-slices")


class Slices:
    """Leaves out what a selection leaves out, cuts the collected tests where `--shard`
    asks, and reports what ran where `--test-report` asks."""

    def __init__(
        self,
        config: pytest.Config,
        shard: Shard | None,
        table: Path,
        report: Path | None,
        selection: Selection | None = None,
    ) -> None:
        self.config = config
        self.shard = shard
        self.table = table
        self.report = report
        self.selection = selection
        #: An xdist worker collects and runs; the session's own process reports what ran.
        self.worker = hasattr(config, "workerinput")
        self.times: dict[str, float] = {}
        self.failed: list[str] = []

    # After every other plugin's, so the selection and the cut follow the mark's filter.
    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(
        self, config: pytest.Config, items: list[pytest.Item]
    ) -> None:
        left_out = self._select(config, items)
        if self.shard is None:
            return
        table = read_table(self.table)
        ids = [item.nodeid for item in items]
        shares = assign(ids, table, self.shard.count)
        mine = self.shard.index - 1
        kept = [item for item, share in zip(items, shares, strict=True) if share == mine]
        dropped = [item for item, share in zip(items, shares, strict=True) if share != mine]
        if dropped:
            config.hook.pytest_deselected(items=dropped)
        items[:] = kept
        if self.report is not None:
            _write(
                self.report / CUT_REPORT,
                {
                    "shard": str(self.shard),
                    "digest": digest(ids, table, self.shard.count),
                    "collected": len(ids),
                    "held": len(kept),
                    "listed": len(table),
                    "unlisted": sum(test not in table for test in ids),
                    "left_out": left_out,
                },
            )

    def _select(self, config: pytest.Config, items: list[pytest.Item]) -> int:
        """Leave out of `items` the tests a selection that selected leaves out, and
        return how many it left out."""
        if self.selection is None or not self.selection.selected:
            return 0
        leave = set(self.selection.left_out)
        dropped = [item for item in items if item.nodeid in leave]
        if dropped:
            config.hook.pytest_deselected(items=dropped)
            items[:] = [item for item in items if item.nodeid not in leave]
        return len(dropped)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if self.report is None or self.worker:
            return
        self.times[report.nodeid] = self.times.get(report.nodeid, 0.0) + report.duration
        if report.failed and report.nodeid not in self.failed:
            self.failed.append(report.nodeid)

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        if self.report is None or self.worker:
            return
        times = {test: round(seconds, 3) for test, seconds in self.times.items()}
        missed: list[str] = []
        if self.selection is not None and self.selection.would_be:
            would_be = set(self.selection.left_out)
            missed = [test for test in self.failed if test in would_be]
        _write(
            self.report / RAN_REPORT,
            {"tests": times, "failed": self.failed, "would_be_missed": missed},
        )
        if exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED and self._emptied_by_selection():
            session.exitstatus = pytest.ExitCode.OK

    def _emptied_by_selection(self) -> bool:
        """Whether this slice's share is empty only because the selection left out each
        of its tests, as the cut's report says."""
        if self.shard is None or self.report is None:
            return False
        try:
            said = json.loads((self.report / CUT_REPORT).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return said.get("held") == 0 and int(said.get("left_out") or 0) > 0

    def pytest_terminal_summary(self, terminalreporter: Any) -> None:
        if self.shard is None or self.report is None:
            return
        try:
            said = json.loads((self.report / CUT_REPORT).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        left_out = said.get("left_out") or 0
        terminalreporter.write_line(
            f"slice {said['shard']}: {said['held']} of the {said['collected']} tests "
            f"collected, digest {said['digest']}; the table lacks {said['unlisted']} of them"
            + (f"; the selection left out {left_out} more" if left_out else "")
        )


def _write(path: Path, document: Mapping[str, Any]) -> None:
    """Write `document` to `path` whole: each process that collects writes the same cut,
    so a reader sees one of them, never a part."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.{os.getpid()}")
    partial.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    os.replace(partial, path)


# --- the command that writes the table ----------------------------------------------


class Refused(Exception):
    """The table cannot be written from the run asked for, and why."""


Gh = Callable[[Sequence[str]], str]


def gh(args: Sequence[str]) -> str:
    """`gh <args>`, its standard output. Raises Refused when it fails."""
    try:
        done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Refused(f"gh could not be run: {exc}") from exc
    if done.returncode != 0:
        raise Refused(f"gh {' '.join(args[:2])} exited {done.returncode}: {done.stderr.strip()}")
    return done.stdout


def _api(run: Gh, path: str) -> Mapping[str, Any]:
    answer = json.loads(run(["api", "-H", "Accept: application/vnd.github+json", path]))
    if not isinstance(answer, Mapping):
        raise Refused(f"GitHub's answer to {path} is not an object")
    return cast("Mapping[str, Any]", answer)


def slices_kept(run: Gh, repository: str, run_id: int) -> int | None:
    """How many slices of the run kept their times, where every one of them did."""
    listed = _api(run, f"repos/{repository}/actions/runs/{run_id}/artifacts?per_page=100")
    found: set[tuple[int, int]] = set()
    for artifact in cast("list[Mapping[str, Any]]", listed.get("artifacts") or []):
        matched = ARTIFACT.fullmatch(str(artifact.get("name")))
        if matched and not artifact.get("expired"):
            found.add((int(matched[1]), int(matched[2])))
    counts = {count for _, count in found}
    if len(counts) != 1:
        return None
    (count,) = counts
    return count if found == {(i, count) for i in range(1, count + 1)} else None


def runs_kept(run: Gh, repository: str) -> Iterator[tuple[int, int]]:
    """The runs of the workflow on a push to `main` that passed and whose slices kept
    their times, newest first, among the newest `RUNS_READ`: each run's id and how many
    slices it had."""
    listed = _api(
        run,
        f"repos/{repository}/actions/workflows/{WORKFLOW_FILE}/runs"
        f"?branch=main&event=push&status=success&per_page={RUNS_READ}",
    )
    for found in cast("list[Mapping[str, Any]]", listed.get("workflow_runs") or []):
        count = slices_kept(run, repository, int(found["id"]))
        if count is not None:
            yield int(found["id"]), count


def newest_run(run: Gh, repository: str) -> int:
    """The newest run of the workflow on a push to `main` that passed and whose slices
    kept their times."""
    for run_id, _count in runs_kept(run, repository):
        return run_id
    raise Refused(
        f"none of the {RUNS_READ} newest runs on main that passed kept the times of its slices"
    )


def download(run: Gh, repository: str, run_id: int, count: int, into: Path) -> list[Path]:
    """Download the reports each of the run's `count` slices kept into folders under
    `into`, and return them, the i-th slice's i-th."""
    folders: list[Path] = []
    for index in range(1, count + 1):
        name = f"test-times-{index}-of-{count}"
        folders.append(into / str(run_id) / name)
        run(["run", "download", str(run_id), "-R", repository, "-n", name, "-D", str(folders[-1])])
    return folders


def times_of(folders: Sequence[Path]) -> tuple[dict[str, float], list[dict[str, float]]]:
    """Each test's time from the slices' reports, the i-th slice's in the i-th folder,
    and the times each slice ran. Raises Refused where the slices do not make up one
    cut."""
    times: dict[str, float] = {}
    by_slice: list[dict[str, float]] = []
    digests: set[str] = set()
    for index, folder in enumerate(folders, 1):
        cut_said = json.loads((folder / CUT_REPORT).read_text(encoding="utf-8"))
        ran = json.loads((folder / RAN_REPORT).read_text(encoding="utf-8"))
        if cut_said["shard"] != f"{index}/{len(folders)}":
            raise Refused(f"the report of slice {index}/{len(folders)} is {cut_said['shard']}'s")
        digests.add(cut_said["digest"])
        tests = cast("Mapping[str, float]", ran["tests"])
        for test, seconds in tests.items():
            if test in times:
                raise Refused(f"{test} ran in two slices")
            times[test] = seconds
        by_slice.append(dict(tests))
    if len(digests) != 1:
        raise Refused("the slices of the run did not cut the same tests")
    return times, by_slice


def other_runs_times(run: Gh, repository: str, run_id: int, into: Path) -> list[dict[str, float]]:
    """Each test's time in each of up to `OTHER_RUNS` runs that kept the times, other
    than `run_id`, newest first. A run whose reports cannot be read, or do not make up
    one cut, is passed over."""
    others: list[dict[str, float]] = []
    for other, count in runs_kept(run, repository):
        if other == run_id:
            continue
        try:
            times, _by_slice = times_of(download(run, repository, other, count, into))
        except (Refused, KeyError, ValueError, OSError):
            continue
        others.append(times)
        if len(others) == OTHER_RUNS:
            break
    return others


@dataclass(frozen=True)
class Written:
    """What the command wrote: the address of the run the times come from, how many
    tests the table holds, how far apart the run's runners were, None where that could
    not be told, and how many other runs that reading compared the run with."""

    address: str
    tests: int
    apart: float | None
    compared: int


def write_table(run: Gh, repository: str, run_id: int | None, out: Path | None = None) -> Written:
    """Write the table, the committed one unless `out` names another, from the run
    `run_id`, or the newest that kept the times, and say how far apart its runners
    were, against other runs that kept the times."""
    out = TABLE if out is None else out
    run_id = newest_run(run, repository) if run_id is None else run_id
    meta = _api(run, f"repos/{repository}/actions/runs/{run_id}")
    if meta.get("path") != f".github/workflows/{WORKFLOW_FILE}":
        raise Refused(f"run {run_id} is not a run of {WORKFLOW_FILE}")
    count = slices_kept(run, repository, run_id)
    if count is None:
        raise Refused(f"run {run_id} did not keep the times of every slice")
    with tempfile.TemporaryDirectory() as scratch:
        times, by_slice = times_of(download(run, repository, run_id, count, Path(scratch)))
        others = other_runs_times(run, repository, run_id, Path(scratch))
    source = {
        "run": str(meta.get("html_url")),
        "event": str(meta.get("event")),
        "branch": str(meta.get("head_branch")),
        "commit": str(meta.get("head_sha")),
    }
    document = table_document(times, source)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return Written(source["run"], len(times), runners_apart(by_slice, others), len(others))


def main(argv: Sequence[str] | None = None, run: Gh = gh) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tests.slices", description="The suite's slices (ADR-078)."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    table = commands.add_parser(
        "table", help="write tests/test_times.json from the times a full run in CI kept"
    )
    table.add_argument(
        "--run",
        type=int,
        help="the run's id; by default the newest run on a push to main that passed and kept them",
    )
    table.add_argument("--repository", help="owner/name; by default the one gh sees here")
    args = parser.parse_args(argv)
    try:
        repository = (
            args.repository
            or run(["repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).strip()
        )
        written = write_table(run, repository, args.run)
    except (Refused, ValueError, KeyError, OSError) as exc:
        print(f"tests.slices table: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {TABLE}: {written.tests} tests, from {written.address}")
    print(_how_far_apart(written))
    return 0


def _how_far_apart(written: Written) -> str:
    guide = '(tests/README.md, "Keeping the table")'
    others = f"{written.compared} other run{'' if written.compared == 1 else 's'}"
    if written.apart is None:
        why = (
            "no other run on main kept its slices' times"
            if not written.compared
            else f"a slice shares no test with the {others} that kept them"
        )
        return f"could not tell how far apart the run's runners were, since {why} {guide}"
    return (
        f"the run's runners were about {written.apart:.0%} apart, by its tests' times against "
        f"the same tests' in {others}; over a tenth apart, take another run {guide}"
    )


if __name__ == "__main__":
    sys.exit(main())
