#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""software-engineering capability — check-settings: the validator that asks for attention
where the project's configuration does not extend a bundle's settings
([software-engineering:DEC-005-floor-of-checks] point 9).

For each tool of an installed bundle that takes a line, it reads the text of the files the
repository tracks under the names the tool reads its configuration from, the project's
own: not the bundle's settings files, nor any file the core or an installed capability
owns (`_lib.reach`). Where none of them names the bundle's settings file, it gives a
warning naming the line to add and where it goes. A warning asks for attention and never
fails `pkit validate`, so a project that has just installed a bundle validates (COR-055
points 4 and 5).

It also gives a warning for each entry of the floor's project file that gives no reason,
and one where the file cannot be read (`_lib.floor_file`). It reads the file's YAML itself
(`_lib.floor_yaml`), since it reads no environment of the person's and so may run in its
own.

It reads only the text, in the working tree. The settings in force are the floor's check's
alone (DEC-005 point 10), so it never runs a bundle's command, and a configuration that
names the file yet loosens it is the check's to report.

A query: read-only, offline. Its environment is uv's, which `pkit sync` prepares. Run as
the `software-engineering:settings` member of `pkit validate` with `--json`, which prints
the findings document; without it, one line per finding for people.

Exit codes:
  0  answered
  1  the point could not be read: no answer
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import bundles as bundles_mod
from _lib import floor_file, floor_yaml, reach
from _lib.connections import PointUnreadable


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering check-settings",
        description=(
            "Warn where the project's configuration of a bundle's tool holds no line "
            "extending the bundle's settings (software-engineering DEC-005 point 9)."
        ),
    )
    parser.add_argument("--json", action="store_true", help="Print the findings document.")
    args = parser.parse_args()
    try:
        point = bundles_mod.read_point()
    except PointUnreadable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    root = Path.cwd()
    floor = reach.Reach(root)
    own = [path for path in tracked_files(root) if not floor.out_of_reach(path)]
    findings, checked = settings_findings(point.bundles, own, root)
    findings.extend(reason_findings(root))
    summary = [
        f"{bundles_mod.POINT}: {len(point.bundles)} bundle(s), {checked} tool(s) that take a "
        f"line, {len(findings)} without it"
    ]
    if args.json:
        print(json.dumps({"summary": summary, "findings": findings}, indent=2))
    else:
        for line in summary:
            print(line)
        for finding in findings:
            print(f"{finding['severity']}  {finding['location']}  {finding['message']}")
    return 0


def tracked_files(root: Path) -> list[str]:
    """The files the repository tracks, relative to its root."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=False
    )
    return [path for path in listed.stdout.split("\0") if path]


def settings_findings(
    installed: list[bundles_mod.Bundle], tracked: list[str], root: Path
) -> tuple[list[dict[str, Any]], int]:
    """A warning for each tool that takes a line and whose configuration, as the repository
    tracks it, names its bundle's settings file nowhere; and how many tools were read."""
    findings: list[dict[str, Any]] = []
    checked = 0
    for bundle in installed:
        for tool in bundle.tools:
            line = tool.get("line")
            if not isinstance(line, Mapping):
                continue
            checked += 1
            names = {str(n) for n in line.get("configuration", [])}
            shipped = {str(p) for p in bundle.value.get("settings", [])}
            files = [
                path for path in tracked if path.rsplit("/", 1)[-1] in names and path not in shipped
            ]
            settings = str(line.get("settings", ""))
            if any(settings in _text(root / path) for path in files):
                continue
            where = files[0] if files else sorted(names)[0]
            findings.append(
                {
                    "severity": "warning",
                    "location": where,
                    "message": (
                        f"{tool.get('name')}'s configuration holds no line extending the "
                        f"settings of the bundle {bundle.id!r} ({settings}), so the floor's "
                        f"check fails on each file it covers: add `{line.get('text')}` "
                        f"{line.get('place')}, in a change the project reviews "
                        f"(software-engineering DEC-005 point 9)"
                    ),
                }
            )
    return findings, checked


def reason_findings(root: Path) -> list[dict[str, Any]]:
    """A warning for each entry of the floor's project file that gives no reason, and one
    where the file cannot be read (DEC-005 point 9)."""
    path = root / floor_file.PATH
    if path.is_file():
        floor = floor_file.from_answer(floor_yaml.answer(_text(path)))
    else:
        floor = floor_file.Floor()
    if floor.problem is not None:
        return [_warning(f"{floor.problem}, so the floor's check fails")]
    entries = [
        *(
            f"the exclusion of {', '.join(e.paths)} from the bundle {e.bundle!r}"
            for e in floor.exclusions
            if e.reason is None
        ),
        *(
            f"the loosening of {e.setting} for {e.tool} in the bundle {e.bundle!r}"
            for e in floor.loosenings
            if e.reason is None
        ),
    ]
    return [
        _warning(
            f"{entry} gives no reason; the floor's check fails on it where the change made it "
            f"so (software-engineering DEC-005 point 8)"
        )
        for entry in entries
    ]


def _warning(message: str) -> dict[str, Any]:
    return {"severity": "warning", "location": floor_file.PATH, "message": message}


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


if __name__ == "__main__":
    sys.exit(main())
