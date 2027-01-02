#!/usr/bin/env python3
"""software-engineering capability — check: the floor's check
([software-engineering:DEC-005-floor-of-checks] points 2 to 10).

Runs every bundle the floor's slot, `pkit::code-checks:bundles`, holds on the files a
change touches, at the head and at the base, and fails only on what the change added.
Steps:

1. **The base and the head** (`_lib.change`). The base is read through `pkit repository
   base`, `--base` naming one for this run; the head is the working tree, or the commit
   `--head` names. What the head is compared with is where it left the base. Where either
   cannot be read, the check fails and says so, and runs nothing.
2. **A web page nobody declared** (`_lib.undeclared`). Each page, style and browser script
   the change adds that no kind of software the project declares covers is reported, and
   fails nothing.
3. **The bundles** (`_lib.bundles`). The point is read through `pkit connections
   resolve`. With no bundle installed it holds nothing, and each touched file is reported
   as covered by none. Each removal the project made, and each of the project's entries
   the means would refuse, is stated.
4. **The floor's project file** (`_lib.floor_file`), read at the head and at the base: its
   exclusions, the reasons for its loosenings, and any longer bound. Each is reported. The
   file is YAML, so each side's text is handed to `pkit software-engineering read-floor`,
   which answers it as JSON.
5. **The files each bundle checks** (`_lib.judge.plan`). At the head, the touched files it
   covers that exist; at the base, the files those were and the touched files the change
   removed or changed there. A change to a file of its environment touches every file it
   covers. The files an exclusion leaves out of the bundle are reported as excluded.
6. **Each line's origin at the base** (`_lib.origins`), from a copy of the base in the
   agent workspace; then the copy takes the head's files of the environment of the bundles
   that run, so both sides are measured under one environment. Where a bundle that runs
   names the folder its language's packages are installed in, each copy is given links to
   them (`_lib.installed`; DEC-023 point 2).
7. **Each bundle runs twice** through `pkit connections run`, once for each side, with the
   input document of the companion schema on standard input, under its bound or the
   project's longer one. A head that is a commit is copied too.
8. **What the change added** (`_lib.compare`, `_lib.judge`): each finding and each item
   over its limit is `new` or `held` against the base; each form of suppression, each
   exclusion and each loosening is reported with its reason; one with no reason fails
   where the change made it so. A missing tool, a bundle that gives no answer, and a
   configuration that does not extend the bundle's settings fail, the last with the line
   that extends them (DEC-005 point 9). Each copy finding takes its standing block by
   block, from where its lines came at the base as the head's formatter writes it
   (`_lib.copy_step`; DEC-012).

Standard library only, on Python 3.9, under the bare `python3`, so it keeps the
environment the person has active and passes it to each bundle (`_lib`). It writes only
its own folder in the agent workspace, and removes it when it ends.

Usage:
  pkit software-engineering check [--base <ref>] [--head <rev>] [--json]

Exit codes:
  0  passed: no finding fails
  1  failed: a finding fails, or the base, the head or the point could not be read
  2  usage error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import bundles as bundles_mod
from _lib import (
    change,
    contract,
    copy_step,
    floor_file,
    installed,
    judge,
    origins,
    patterns,
    reach,
    undeclared,
)
from _lib import report as rep
from _lib.connections import PointUnreadable
from _lib.workspace import Workspace


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering check",
        description=(
            "Run the floor of checks on the files a change touches, and fail on what the "
            "change added against its base (software-engineering DEC-005)."
        ),
    )
    parser.add_argument(
        "--base",
        default=None,
        help="The base to compare with, for this run; the default branch where not given.",
    )
    parser.add_argument(
        "--head",
        default=None,
        help="A commit to check in place of the working tree.",
    )
    parser.add_argument("--json", action="store_true", help="Print the check's document.")
    args = parser.parse_args()

    report = run_check(Path.cwd(), args.base, args.head)
    if args.json:
        print(json.dumps(report.document(), indent=2, sort_keys=True))
    else:
        sys.stdout.write(report.text())
    return 0 if report.passed else 1


def run_check(start: Path, base_ref: str | None, head_named: str | None) -> rep.Report:
    """The check's report on the change at `start` (module docstring)."""
    report = rep.Report()
    try:
        root = change.repository_root(start)
        base = change.read_base(base_ref)
        head = change.resolve_head(root, head_named)
        touched = change.touched(root, base, head)
    except change.BaseUnreadable as exc:
        report.findings.append(rep.Finding(rep.NEW, rep.UNREADABLE, str(exc)))
        return report
    report.base = {
        "ref": base.ref,
        "tip": base.tip,
        "fork": base.fork if head.commit is None else None,
    }
    report.head = {"commit": head.commit, "named": head.named}
    floor = reach.Reach(root)
    changed = frozenset(t.path for t in touched)
    touched = _within_reach(report, floor, touched)
    undeclared.report(report, root, base, head, touched)
    try:
        point = bundles_mod.read_point()
    except PointUnreadable as exc:
        report.findings.append(rep.Finding(rep.NEW, rep.UNREADABLE, str(exc)))
        _report_uncovered(report, touched, [])
        return report
    _report_the_point(report, point)
    try:
        _run_bundles(report, root, base, head, touched, changed, point.bundles, floor)
    except change.BaseUnreadable as exc:
        report.findings.append(rep.Finding(rep.NEW, rep.UNREADABLE, str(exc)))
    _report_uncovered(report, touched, point.bundles)
    return report


def _within_reach(
    report: rep.Report, floor: reach.Reach, touched: list[change.Touched]
) -> list[change.Touched]:
    """The touched files the project owns; the others are counted in one reported
    finding, with why (DEC-005 point 8)."""
    kept = [t for t in touched if not floor.out_of_reach(t.path)]
    left = len(touched) - len(kept)
    if left:
        why = f"; {floor.problem}, so every file under .pkit/ is left out" if floor.problem else ""
        report.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.OUT_OF_REACH,
                f"{left} touched file(s) left out: the core or an installed capability owns "
                f"them, so no change of the project's may fix them{why}",
            )
        )
    return kept


def _report_the_point(report: rep.Report, point: bundles_mod.Point) -> None:
    """The facts of the point the check states: each removal with its reason, each of the
    project's entries the means would refuse, and each tool two bundles name."""
    for removal in point.removals:
        report.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.REMOVED,
                f"the project removed this bundle: {removal.get('reason', '')}",
                bundle=str(removal.get("id")),
            )
        )
    for entry in point.set_aside:
        report.findings.append(
            rep.Finding(
                rep.NEW,
                rep.REFUSED,
                f"the project's bundle is not run: {entry.get('reason', '')}",
                bundle=str(entry.get("id")) if entry.get("id") is not None else None,
            )
        )
    owners: dict[str, list[str]] = {}
    for bundle in point.bundles:
        for tool in bundle.tools:
            owners.setdefault(str(tool.get("name", "")).lower(), []).append(bundle.id)
    for tool, named_by in sorted(owners.items()):
        if len(named_by) > 1:
            report.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.SHARED_TOOL,
                    f"the bundles {' and '.join(named_by)} each name the tool {tool!r}, and "
                    f"each runs it; a project that wants one removes the other with its "
                    f"reason (DEC-005 point 4)",
                )
            )


def _read_floor(
    report: rep.Report, root: Path, head: change.Head, base_commit: str
) -> judge.Floors:
    """The floor's project file at the head and at the base. One the head cannot read fails
    the check, and is read as holding nothing; one the base cannot read holds nothing."""
    at_head = floor_file.parse(change.text_at(root, head, floor_file.PATH))
    if at_head.problem is not None:
        report.findings.append(rep.Finding(rep.NEW, rep.UNREADABLE, at_head.problem))
        at_head = floor_file.Floor()
    at_base = floor_file.parse(change.show(root, base_commit, floor_file.PATH))
    if at_base.problem is not None:
        at_base = floor_file.Floor()
    return judge.Floors(at_head, at_base)


def _run_bundles(
    report: rep.Report,
    root: Path,
    base: change.Base,
    head: change.Head,
    touched: list[change.Touched],
    changed: frozenset[str],
    bundles: list[bundles_mod.Bundle],
    floor: reach.Reach,
) -> None:
    """Each bundle run on its files and judged; `touched` is the touched files within the
    floor's reach, and `changed` every path the change touched."""
    if not bundles:
        return
    base_commit = change.base_commit(root, base, head)
    floors = _read_floor(report, root, head, base_commit)
    judge.report_floor_file(report, floors, bundles)
    every_head = change.files_at_head(root, head)
    every_base = change.files_at_head(root, change.Head(commit=base_commit))
    at_head = [path for path in every_head if not floor.out_of_reach(path)]
    at_base = [path for path in every_base if not floor.out_of_reach(path)]
    plans = [judge.plan(b, touched, at_head, at_base, floors.head) for b in bundles]
    for plan in plans:
        judge.report_excluded(report, plan)
        report.bundles.append(plan.run)
    running = [plan for plan in plans if plan.runs]
    if not running:
        return
    checkouts = change.checkouts(root)
    folders = [plan.bundle.packages_folder for plan in running if plan.bundle.packages_folder]
    renamed = {t.path: t.origin for t in touched if t.status == "R" and t.origin}
    held = installed.Change(frozenset(every_head), frozenset(every_base), renamed)
    packages = installed.find(root, checkouts, folders, held)
    for plan in running:
        judge.report_unlinked(report, plan, packages)
    environment = sorted({p for plan in running for p in plan.bundle.environment})
    head_environment = [p for p in every_head if patterns.matches_any(p, environment)]
    base_environment = [p for p in every_base if patterns.matches_any(p, environment)]
    scope = _scope(plans, touched, changed)
    read = judge.read_from_copies(plans, {*every_head, *every_base})
    with Workspace(root, "check-runs", read) as workspace:
        head_tree = root if head.commit is None else workspace.copy_of(root, head.commit, "head")
        base_tree = workspace.copy_of(root, base_commit, "base")
        texts = _read(scope, head_tree, base_tree, {*head_environment, *base_environment})
        traced = origins.trace(texts.head, texts.base, scope.renamed)
        moved = packages.moved()
        change.overlay(base_tree, head_tree, head_environment, base_environment, moved)
        if head_tree != root:
            packages.lay(head_tree)
        packages.lay(base_tree, base=True)
        active = bundles_mod.active_environment()
        sides = contract.Sides(root, head_tree, base_tree, checkouts, active, packages)
        copying = copy_step.Context(sides, scope, texts, traced, floor, workspace)
        for plan in running:
            judge.run_plan(report, plan, sides, traced, floors, workspace, base_commit, copying)


def _scope(
    plans: list[judge.Plan], touched: list[change.Touched], changed: frozenset[str]
) -> origins.Scope:
    """The files the trace reads on each side, every bundle's, with the renames among the
    touched files and every path the change touched."""
    return origins.Scope(
        head=sorted({path for plan in plans for path in plan.files}),
        base=sorted({path for plan in plans for path in plan.base_files}),
        renamed={t.path: t.origin for t in touched if t.status in ("R", "C") and t.origin},
        touched=changed,
    )


def _read(
    scope: origins.Scope, head_tree: Path, base_tree: Path, replaced: set[str]
) -> origins.Texts:
    """The lines of the scope's files on each side, read from the base's copy before it takes
    the head's environment; `replaced` is the paths it then takes from the head or loses."""
    return origins.Texts(
        head={path: change.read_lines(head_tree, path) for path in scope.head},
        base={path: change.read_lines(base_tree, path) for path in scope.base},
        replaced=frozenset(replaced),
    )


def _report_uncovered(
    report: rep.Report, touched: list[change.Touched], installed: list[bundles_mod.Bundle]
) -> None:
    """Each touched file no installed bundle covers, reported with its path."""
    for item in touched:
        if any(patterns.matches_any(item.path, b.covers) for b in installed):
            continue
        report.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.UNCOVERED,
                "no installed bundle covers it, so the floor did not check it",
                file=item.path,
            )
        )


if __name__ == "__main__":
    sys.exit(main())
