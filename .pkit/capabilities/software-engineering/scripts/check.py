#!/usr/bin/env python3
"""software-engineering capability — check: the floor's check
([software-engineering:DEC-005-floor-of-checks] points 2 to 6 and 9).

Runs every bundle the floor's slot, `pkit::code-checks:bundles`, holds on the files a
change touches, and fails on a finding that fails. Steps:

1. **The base and the head** (`_lib.change`). The base is read through `pkit repository
   base`, `--base` naming one for this run; the head is the working tree, or the commit
   `--head` names. Where either cannot be read, the check fails and says so, and runs
   nothing.
2. **The bundles** (`_lib.bundles`). The point is read through `pkit connections
   resolve`. With no bundle installed it holds nothing, and each touched file is reported
   as covered by none. Each removal the project made, and each of the project's entries
   the means would refuse, is stated.
3. **The files each bundle checks.** The touched files it covers that exist at the head.
   A change to a file of its environment touches every file it covers.
4. **Each bundle runs** through `pkit connections run`, one call for the head side, with
   the input document of the companion schema on standard input: the tree under check,
   the repository's checkouts, the files, and the environment the run has active. A head
   that is a commit is copied into the agent workspace first, as a base is.
5. **Its answer** is read: each finding, each missing tool, and each tool's settings in
   force compared with the bundle's own. Where they fall short, the check fails for the
   file and prints the line that extends the bundle's settings (DEC-005 point 9).

What this build does not do yet: it runs the head side alone, so every finding a bundle
reports on a touched file is new and fails, where DEC-005 point 7 judges only what the
change added against its base (project-kit#3634). Nor does it read the floor's project
file, its exclusions, its reasons or a longer bound (project-kit#3634).

Standard library only, on Python 3.9 (`_lib`). It writes only its own folder in the agent
workspace, and removes it when it ends.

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
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import bundles as bundles_mod
from _lib import change, patterns, reach
from _lib import report as rep

#: The variable that names the environment a run has active.
ACTIVE_ENVIRONMENT = "VIRTUAL_ENV"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering check",
        description=(
            "Run the floor of checks on the files a change touches, and fail on a finding "
            "that fails (software-engineering DEC-005)."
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
    touched = _within_reach(report, floor, touched)
    try:
        point = bundles_mod.read_point()
    except bundles_mod.PointUnreadable as exc:
        report.findings.append(rep.Finding(rep.NEW, rep.UNREADABLE, str(exc)))
        _report_uncovered(report, touched, [])
        return report
    _report_the_point(report, point)
    try:
        _run_bundles(report, root, head, touched, point.bundles, floor)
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


def _files_of(
    bundle: bundles_mod.Bundle, touched: list[change.Touched], at_head: list[str]
) -> list[str]:
    """The files a bundle checks at the head: every file it covers where the change
    touches a file of its environment, else the touched files it covers that exist."""
    covers = bundle.covers
    if any(patterns.matches_any(t.path, bundle.environment) for t in touched):
        return [path for path in at_head if patterns.matches_any(path, covers)]
    present = set(at_head)
    return [
        t.path
        for t in touched
        if not t.deleted and t.path in present and patterns.matches_any(t.path, covers)
    ]


def _run_bundles(
    report: rep.Report,
    root: Path,
    head: change.Head,
    touched: list[change.Touched],
    installed: list[bundles_mod.Bundle],
    floor: reach.Reach,
) -> None:
    if not installed:
        return
    at_head = [path for path in change.files_at_head(root, head) if not floor.out_of_reach(path)]
    checkouts = change.checkouts(root)
    with change.Workspace(root) as workspace:
        tree = root if head.commit is None else None
        for bundle in installed:
            files = _files_of(bundle, touched, at_head)
            run = rep.BundleRun(bundle.id, bundle.origin, files)
            report.bundles.append(run)
            if not files:
                continue
            if tree is None:
                tree = workspace.copy_of(root, str(head.commit), "head")
            data = {
                "side": "head",
                "tree": str(tree),
                "checkouts": checkouts,
                "files": files,
                "environment": os.environ.get(ACTIVE_ENVIRONMENT) or None,
            }
            run.ran = True
            envelope = bundles_mod.run_bundle(bundle.id, data)
            answer = bundles_mod.read_answer(envelope, project=bundle.is_project)
            if isinstance(answer, str):
                report.findings.append(
                    rep.Finding(
                        rep.NEW,
                        rep.NO_ANSWER,
                        f"its command gave no answer: {answer}",
                        bundle=bundle.id,
                    )
                )
                continue
            run.environment = answer.environment
            _read_answer(report, bundle, answer)


def _read_answer(
    report: rep.Report, bundle: bundles_mod.Bundle, answer: bundles_mod.Answer
) -> None:
    """The bundle's findings, its missing tools, and each file whose settings in force fall
    short of the bundle's."""
    report.findings.extend(rep.from_bundle(bundle.id, f) for f in answer.findings)
    for missing in answer.missing:
        report.findings.append(
            rep.Finding(
                rep.NEW,
                rep.MISSING_TOOL,
                f"{missing['tool']} cannot be run in the project's environment: "
                f"{missing['install']}",
                bundle=bundle.id,
                tool=str(missing["tool"]),
            )
        )
    own = {str(s["tool"]): set(s["rules"]) for s in answer.bundle_settings}
    for settings in answer.settings:
        tool = str(settings["tool"])
        short = sorted(own.get(tool, set()) - set(settings["rules"]))
        if not short:
            continue
        line = _line_of(bundle, tool)
        named = ", ".join(short[:5]) + (f" and {len(short) - 5} more" if len(short) > 5 else "")
        read = settings.get("configuration")
        where = f"the configuration {read}" if read else "no configuration"
        extend = "; add the line that extends them below" if line is not None else ""
        for path in settings["files"]:
            report.findings.append(
                rep.Finding(
                    rep.NEW,
                    rep.SETTINGS,
                    f"the settings in force, from {where}, leave out {len(short)} of the "
                    f"bundle's rules: {named}{extend}",
                    bundle=bundle.id,
                    tool=tool,
                    file=str(path),
                )
            )
        if line is not None:
            report.add_line(line)


def _line_of(bundle: bundles_mod.Bundle, tool: str) -> rep.Line | None:
    declared = bundle.tool(tool)
    line: Any = declared.get("line") if declared is not None else None
    if not isinstance(line, Mapping):
        return None
    return rep.Line(bundle.id, tool, str(line.get("text", "")), str(line.get("place", "")))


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
