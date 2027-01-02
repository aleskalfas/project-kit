#!/usr/bin/env python3
"""software-engineering capability — look: a page file opened in a real browser at a phone's
size, a sideways phone's and a computer's, every button and every link that stays on the page
pressed, its plain faults reported and pictures saved to look at
([software-engineering:DEC-022-page-looked-at-in-browser]).

The builder runs it on each change to what a person sees or does on a page, and after the
last edit, then opens every picture before a person sees the page.

- **The page** is an HTML file of the project. The browser is handed only what lies in its
  folder, or in the wider project folder `--folder` names, under an invented address
  (`_lib.look_files`).
- **The browser** is one of Chrome's engine the machine already has, or the one `--browser`
  names, with its own sandbox on, driven over a pipe, reaching no network (`_lib.browser`).
- **The pictures** go in the agent workspace, under
  `.agent-workspace/software-engineering/look/`, in a folder of the page's own that each run
  replaces. The browser's throwaway profile lies beside, in the command's own folder of runs,
  removed when it ends (`_lib.workspace`).
- **Where no browser can run,** or the look cannot go on in one that ran, it says why, and
  the page counts as not looked at, never as passed.

Usage:
  pkit software-engineering look <page> [--folder <folder>] [--browser <program>]
                                 [--leave-out <name> <reason>]... [--json]

  --folder <folder>             a wider folder of the project the page is handed from
  --browser <program>           the browser to start, in place of the first one found
  --leave-out <name> <reason>   a button or link not to press, by its name, for a reason
                                the report shows; given once for each
  --json                        the report as one document, whose form the capability's
                                README states

Example:
  pkit software-engineering look site/index.html --leave-out "Delete all" "it empties the data"

Exit codes:
  0  passed: no fault
  1  failed: a fault the report names
  2  usage error
  3  not looked at: no browser could run, or the look could not go on, and the report says why
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import change
from _lib import look_report as rep
from _lib.browser import BrowserStopped, find_browser
from _lib.look_files import Folder, OutsideFolder
from _lib.look_run import look_at
from _lib.workspace import CAPABILITY_WORKSPACE, Workspace

#: Where each page's pictures go, under the capability's folder of the agent workspace.
PICTURES = CAPABILITY_WORKSPACE / "look"

#: The folder of the command's runs, which holds each run's throwaway browser profile.
RUNS = "look-runs"

EXIT_PASSED = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_NOT_LOOKED_AT = 3


def main(argv: Sequence[str] | None = None) -> int:
    args = _arguments(argv)
    page = Path(args.page).resolve()
    folder_path = Path(args.folder).resolve() if args.folder else page.parent
    if not page.is_file():
        return _usage(f"{args.page} is no file")
    if not folder_path.is_dir():
        return _usage(f"{args.folder} is no folder")
    folder = Folder(folder_path)
    try:
        folder.address_of(page)
    except OutsideFolder as exc:
        return _usage(str(exc))
    leave_out = {name: reason for name, reason in args.leave_out or ()}
    if any(not reason.strip() for reason in leave_out.values()):
        return _usage("each --leave-out needs a reason the report can show")
    root = _root()
    pictures = _fresh_pictures_folder(root, page)
    try:
        program = find_browser(Path(args.browser) if args.browser else None)
    except BrowserStopped as stop:
        report = rep.Report(page=_shown(root, page), pictures_folder=_shown(root, pictures))
        report.stop = rep.Stop(str(stop), stop.sandboxed, stop.as_root)
    else:
        with Workspace(root, RUNS) as work:
            report = look_at(page, folder, program, pictures, work.folder, leave_out, _progress)
        report.page = _shown(root, page)
        report.pictures_folder = _shown(root, pictures)
    if args.json:
        print(json.dumps(report.document(), indent=2, ensure_ascii=False))
    else:
        print(report.text())
    return {
        rep.PASSED: EXIT_PASSED,
        rep.FAILED: EXIT_FAILED,
        rep.NOT_LOOKED_AT: EXIT_NOT_LOOKED_AT,
    }[report.outcome]


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering look",
        description=(
            "Open a page file in a real browser at a phone's size, a sideways phone's and a"
            " computer's; press every button and every link that stays on the page; report"
            " text that runs off a side, a page a phone shrinks, errors in scripts, what"
            " covers a button and files the page cannot have; and save pictures to look at."
            " Exits 0 passed, 1 failed, 2 on a usage error, 3 where no browser could run or"
            " the look could not go on."
        ),
        epilog=(
            'Example: pkit software-engineering look site/index.html --leave-out "Delete all"'
            ' "it empties the data"'
        ),
    )
    parser.add_argument("page", help="the HTML file to look at")
    parser.add_argument("--folder", help="a wider folder of the project the page is handed from")
    parser.add_argument("--browser", help="the browser to start, in place of the first found")
    parser.add_argument(
        "--leave-out",
        nargs=2,
        action="append",
        metavar=("NAME", "REASON"),
        help="a button or link not to press, by its name, for a reason the report shows",
    )
    parser.add_argument("--json", action="store_true", help="print the report as one document")
    return parser.parse_args(argv)


def _usage(message: str) -> int:
    print(f"pkit software-engineering look: {message}", file=sys.stderr)
    return EXIT_USAGE


def _root() -> Path:
    """The root of the working tree the command runs in, or where it runs outside one."""
    try:
        return change.repository_root(Path.cwd())
    except change.BaseUnreadable:
        return Path.cwd()


def _fresh_pictures_folder(root: Path, page: Path) -> Path:
    """The page's own folder of pictures, emptied of an earlier run's."""
    try:
        name = page.relative_to(root).as_posix().replace("/", "--")
    except ValueError:
        name = page.name
    folder = root / PICTURES / name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    return folder


def _shown(root: Path, path: Path) -> str:
    """`path` from the repository's root, or whole where it lies outside it."""
    return path.relative_to(root).as_posix() if root in path.parents else str(path)


def _progress(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


if __name__ == "__main__":
    sys.exit(main())
