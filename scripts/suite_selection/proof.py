"""The proof by planted faults that selection is on only while it holds (ADR-114 point 7).

    uv run python -m scripts.suite_selection proof FAULTS [--workers N]

FAULTS is a JSON file, a list of faults, each planted in a recent merged change:

    [{"id": "...", "change": "<the merge commit>", "file": "<a file it changed>",
      "find": "...", "replace": "..."}]

Write the faults before running the command, which shows no selection before it plants
them. For each fault, it places the change as CI would have, with the selector of this
checkout, unchanged:

- **the map** is the newest one a passing traced run on `main` kept, made at or before
  the change's base;
- **the selection** is computed for the change, in a worktree at its merge. A change the
  selection would run whole is to be replaced;
- **the fault** is planted in the worktree, `find` replaced by `replace` once, and the
  tests the selection keeps run. A test that fails, and passes with the fault taken
  out, catches it;
- **a fault the selection does not catch** is planted again with the tests it left out:
  one of them that catches it is a *miss*, a gap to mend in the map's making or the
  run-all cases. A fault no test catches is to be replaced.

The proof passes where every fault was caught, by at least three changes, among their
files a capability's script, a capability's library and a core file the templates copy.
It then prints the switch that turns selection on, with the digest of what it proved
(`switch.proven_digest`), for the change that sets it on to commit with its report. It
refuses to run on a checkout whose selector, run-all cases, recorder or traced workflow
differ from its commit, since only the committed selector is proven.

Exit codes: 0 the proof passed; 1 a miss; 2 a fault or a change to replace, a kind of
file not covered, or a usage error.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from scripts import short_check, spot_check
from scripts.short_check import Full
from scripts.suite_selection import change, decision, document, github, reach_map, run_all, switch
from scripts.suite_selection.document import Selection

ROOT = switch.ROOT

CAUGHT, MISSED, NOT_CAUGHT, WHOLE = "caught", "a miss", "caught by no test", "runs whole"

#: The kinds of file the proof's changes must cover, each a test of a path.
CAPABILITY_SCRIPT = "a capability's script"
CAPABILITY_LIBRARY = "a capability's library"
CORE_FILE = "a core file the templates copy"
KINDS = (CAPABILITY_SCRIPT, CAPABILITY_LIBRARY, CORE_FILE)

#: How many merged changes the proof needs at least.
CHANGES = 3


class Refused(Exception):
    """The proof cannot run, and why."""


@dataclass(frozen=True)
class Fault:
    id: str
    change: str
    file: str
    find: str
    replace: str


@dataclass(frozen=True)
class Planted:
    """What became of one fault, and the tests that caught it or missed it."""

    fault: Fault
    outcome: str
    tests: Sequence[str] = ()


def kind_of(path: str) -> str | None:
    """Which kind of file the proof must cover `path` is, or None."""
    parts = path.split("/")
    if path.startswith(".pkit/capabilities/") and len(parts) > 4 and parts[3] == "scripts":
        return CAPABILITY_LIBRARY if parts[4] == "_lib" else CAPABILITY_SCRIPT
    if path.startswith(".pkit/") and not path.startswith((".pkit/capabilities/", ".pkit/project/")):
        return CORE_FILE if run_all.runs_all(path) is None else None
    return None


def read_faults(text: str) -> list[Fault]:
    try:
        faults = [Fault(**entry) for entry in json.loads(text)]
    except (ValueError, TypeError) as exc:
        raise Refused(f"the faults cannot be read: {exc}") from exc
    if not faults:
        raise Refused("the file lists no fault")
    return faults


def verdict(planted: Sequence[Planted]) -> tuple[int, list[str]]:
    """The exit code of the proof, and what it lacks."""
    lacks: list[str] = []
    if any(p.outcome == MISSED for p in planted):
        return 1, ["a fault the selection missed: mend the gap and prove again"]
    lacks += [f"replace {p.fault.id}: it is {p.outcome}" for p in planted if p.outcome != CAUGHT]
    caught = [p for p in planted if p.outcome == CAUGHT]
    if len({p.fault.change for p in caught}) < CHANGES:
        lacks.append(f"faults in at least {CHANGES} merged changes must be caught")
    covered = {kind_of(p.fault.file) for p in caught}
    lacks += [f"no caught fault lies in {kind}" for kind in KINDS if kind not in covered]
    return (0 if not lacks else 2), lacks


# --- one fault ------------------------------------------------------------------------


def prove(
    fault: Fault,
    api: github.Api,
    repository: str,
    download: github.Download,
    scratch: Path,
    workers: str,
) -> Planted:
    base = _git(ROOT, "rev-parse", f"{fault.change}^1").strip()
    found = github.newest_map(api, repository, lambda c: _ancestor(c, base))
    folder = scratch / f"map-{found.id}"
    if not (folder / reach_map.MAP_FILE).is_file():
        download(found.id, github.MAP_ARTIFACT, folder)
    reach = reach_map.read(folder / reach_map.MAP_FILE)
    with _worktree(fault.change, scratch) as tree:
        changed = change.between(tree, reach.commit, "HEAD")
        selection = decision.select(reach, changed, run_all.reasons(changed, tree), off=None)
        if not selection.selected:
            return Planted(fault, WHOLE)
        with spot_check.planted(_bug(fault, tree), tree):
            kept = _failing(tree, selection, scratch / "kept", workers)
            if kept:
                caught = _without_fault(tree, kept, scratch / "kept-again", workers, fault)
                if caught:
                    return Planted(fault, CAUGHT, caught)
            complement = Selection(True, "the tests left out", _kept_known(reach, selection))
            others = _failing(tree, complement, scratch / "left-out", workers)
        missed = _passing(tree, others, scratch / "left-out-again", workers)
        return Planted(fault, MISSED, missed) if missed else Planted(fault, NOT_CAUGHT)


def _bug(fault: Fault, tree: Path) -> spot_check.Bug:
    bug = spot_check.Bug(fault.id, fault.file, fault.find, fault.replace)
    try:
        spot_check.read_bugs(json.dumps([bug.__dict__]), tree)
    except spot_check.Refused as exc:
        raise Refused(str(exc)) from exc
    return bug


def _kept_known(reach: reach_map.ReachMap, selection: Selection) -> list[str]:
    left_out = set(selection.left_out)
    return [t for t in reach.tests if t not in left_out]


def _failing(tree: Path, selection: Selection, scratch: Path, workers: str) -> list[str]:
    """The tests that fail in `tree` under `selection`."""
    scratch.mkdir(parents=True, exist_ok=True)
    chosen = scratch / document.FILE
    document.write(chosen, selection)
    subprocess.run(
        [
            "uv",
            "run",
            "--directory",
            str(tree),
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "-n",
            workers,
            f"--test-selection={chosen}",
            f"--test-report={scratch / 'report'}",
        ],
        check=False,
    )
    return _failed(scratch / "report")


def _without_fault(
    tree: Path, tests: Sequence[str], scratch: Path, workers: str, fault: Fault
) -> list[str]:
    """Of `tests`, those that pass in `tree` with `fault` taken out again."""
    path = tree / fault.file
    planted = path.read_text(encoding="utf-8")
    path.write_text(planted.replace(fault.replace, fault.find, 1), encoding="utf-8")
    try:
        return _passing(tree, tests, scratch, workers)
    finally:
        path.write_text(planted, encoding="utf-8")


def _passing(tree: Path, tests: Sequence[str], scratch: Path, workers: str) -> list[str]:
    """Of `tests`, those that pass in `tree` as it stands."""
    if not tests:
        return []
    scratch.mkdir(parents=True, exist_ok=True)
    listed = scratch / "tests.txt"
    listed.write_text("\n".join(tests) + "\n", encoding="utf-8")
    subprocess.run(
        [
            "uv",
            "run",
            "--directory",
            str(tree),
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "-n",
            workers,
            f"@{listed}",
            f"--test-report={scratch / 'report'}",
        ],
        check=False,
    )
    failed = set(_failed(scratch / "report"))
    return [t for t in tests if t not in failed]


def _failed(report: Path) -> list[str]:
    try:
        said = json.loads((report / "ran.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused(f"the run wrote no report in {report}: {exc}") from exc
    return [str(t) for t in said.get("failed") or []]


@contextmanager
def _worktree(commit: str, scratch: Path) -> Iterator[Path]:
    tree = scratch / f"tree-{commit[:12]}"
    _git(ROOT, "worktree", "add", "--detach", "--quiet", str(tree), commit)
    try:
        yield tree
    finally:
        _git(ROOT, "worktree", "remove", "--force", str(tree))


def _ancestor(older: str, newer: str) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    return done.returncode == 0


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise Refused(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def unchanged_selector() -> None:
    """Refuse where the checkout's selector, run-all cases, recorder or traced workflow
    differ from its commit: only the committed selector is proven."""
    dirty = _git(ROOT, "status", "--porcelain", "--", *switch.PROVEN).strip()
    if dirty:
        raise Refused(f"the selector differs from its commit, so it cannot be proven:\n{dirty}")


def main(argv: Sequence[str], api: github.Api = short_check.gh_api) -> int:
    parser = argparse.ArgumentParser(prog="python -m scripts.suite_selection proof")
    parser.add_argument("faults", type=Path)
    parser.add_argument("--workers", default="auto")
    parser.add_argument("--repository", help="owner/name; by default the one gh sees here")
    args = parser.parse_args(argv)
    try:
        unchanged_selector()
        faults = read_faults(args.faults.read_text(encoding="utf-8"))
        repository = (
            args.repository
            or subprocess.run(
                ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        )
        planted: list[Planted] = []
        with tempfile.TemporaryDirectory() as scratch:
            download = github.gh_download(repository)
            for fault in faults:
                planted.append(prove(fault, api, repository, download, Path(scratch), args.workers))
                print(f"{fault.id}: {planted[-1].outcome}", flush=True)
    except (
        Refused,
        Full,
        OSError,
        reach_map.Unreadable,
        change.Unknown,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"proof: {exc}", file=sys.stderr)
        return 2
    code, lacks = verdict(planted)
    print(
        json.dumps(
            [
                {
                    "id": p.fault.id,
                    "change": p.fault.change,
                    "file": p.fault.file,
                    "kind": kind_of(p.fault.file),
                    "outcome": p.outcome,
                    "tests": list(p.tests),
                }
                for p in planted
            ],
            indent=1,
        )
    )
    for line in lacks:
        print(f"proof: {line}", file=sys.stderr)
    if code == 0:
        print("the switch that turns selection on:")
        print(json.dumps({"selection": switch.ON, "proven": switch.proven_digest()}))
    return code
