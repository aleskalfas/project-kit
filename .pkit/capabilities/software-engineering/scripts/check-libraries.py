#!/usr/bin/env python3
"""software-engineering capability — check-libraries: the check of libraries
([software-engineering:DEC-016-technology-choices] points 2 and 3; COR-081 point 4).

Reads every package a change adds to a project's lock files, or moves to another version, and
passes only where each is safe to take without a person. Steps:

1. **The bounds** (`_lib.libraries_bounds`), the person's, on the file `--bounds` names.
2. **The languages.** Each reader of the slot `pkit::code-checks:registries`
   (`_lib.libraries_registry`), with the bundle of the floor's slot that has its id. A
   language whose reader the project removed, or whose bundle is not installed, fails the
   check, since nobody reads its packages. So does one whose bundle names packages at the
   head, and which has no reader.
3. **What the change moves** (`_lib.libraries_change`): each bundle's answer for the packages,
   at the base and at the head (`_lib.libraries_packages`), compared.
4. **The table** at the head (`_lib.libraries_table`), whose names the bundle gives in its
   language's one form.
5. **The judgement** (`_lib.libraries_judge`): by the files, by the registry, which the reader
   asks over the network, and by the plugins of the environment, which must be the one
   installed from the head's lock.

Whatever cannot be read fails the check, and so does a source that does not answer.

Installing a package can run its code, so a pipeline runs the check twice: with
`--before-install`, which leaves the plugins out, then, once it passed and the lock is
installed, without it. The check installs nothing itself.

With `--propose`, it judges names a design proposes instead (`_lib.libraries_proposal`).

Standard library only, on Python 3.9, under the bare `python3`, as the floor's check is
(`_lib`). It writes only its own folder in the agent workspace, and removes it when it ends.

Usage:
  pkit software-engineering check-libraries --bounds <file> [--base <ref>] [--head <rev>]
      [--before-install] [--json]
  pkit software-engineering check-libraries --bounds <file> --propose <language>:<package>...
      [--json]

Exit codes:
  0  passed
  1  failed: a package or a file fails, or something could not be read
  2  usage error, bounds that cannot be read among them
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import bundles as bundles_mod
from _lib import (
    change,
    contract,
    libraries_bounds,
    libraries_change,
    libraries_judge,
    libraries_packages,
    libraries_proposal,
    libraries_registry,
    libraries_settings,
    libraries_table,
    patterns,
)
from _lib import libraries_report as rep
from _lib.connections import PointUnreadable
from _lib.workspace import Workspace


def main() -> int:
    parser = _parser()
    args = parser.parse_args()
    if args.propose and (args.base or args.head or args.before_install):
        parser.error("--propose judges names, and takes none of --base, --head, --before-install")
    try:
        text = sys.stdin.read() if args.bounds == "-" else Path(args.bounds).read_text("utf-8")
        bounds = libraries_bounds.parse(text)
    except (OSError, UnicodeDecodeError, libraries_bounds.BoundsUnreadable) as exc:
        parser.error(f"the bounds {args.bounds} cannot be read: {exc}")
    measures = libraries_judge.Measures(bounds, libraries_settings.read(), _now())
    if args.propose:
        report = run_proposal(args.propose, measures)
    else:
        report = run_change(Path.cwd(), args.base, args.head, measures, args.before_install)
    if args.json:
        print(json.dumps(report.document(), indent=2, sort_keys=True))
    else:
        sys.stdout.write(report.text())
    return 0 if report.passed else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering check-libraries",
        description=(
            "Read every package a change adds or moves, and pass only where each is safe to "
            "take without a person (software-engineering DEC-016 point 3)."
        ),
        epilog=(
            "example: pkit software-engineering check-libraries --bounds bounds.json "
            "--propose python:pendulum"
        ),
    )
    parser.add_argument(
        "--bounds",
        required=True,
        help="The person's bounds, a JSON file, or - for standard input: `table`, `licences`, "
        "`minimum_age_days` and `kept`.",
    )
    parser.add_argument("--base", help="The base to compare with; the default branch otherwise.")
    parser.add_argument("--head", help="A commit to check in place of the working tree.")
    parser.add_argument(
        "--before-install",
        action="store_true",
        help="Leave out the plugins, which need the environment installed from the lock.",
    )
    parser.add_argument(
        "--propose",
        action="append",
        type=_proposed,
        metavar="LANGUAGE:PACKAGE",
        help="Judge a name a design proposes, such as python:pendulum; may be repeated.",
    )
    parser.add_argument("--json", action="store_true", help="Print the check's document.")
    return parser


def _proposed(given: str) -> tuple[str, str]:
    language, _, package = given.partition(":")
    if not language or not package:
        raise argparse.ArgumentTypeError(f"{given!r} is not <language>:<package>")
    return language, package


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --- the names a design proposes ------------------------------------------------------------


def run_proposal(
    proposed: Sequence[tuple[str, str]], measures: libraries_judge.Measures
) -> rep.Report:
    report = rep.Report(rep.PROPOSAL, measures.bounds)
    try:
        slot = libraries_registry.read_slot()
    except PointUnreadable as exc:
        report.fail(rep.UNREADABLE, str(exc))
        return report
    readers = {reader.id: reader for reader in slot.readers}
    for language in dict.fromkeys(language for language, _ in proposed):
        names = [name for of, name in proposed if of == language]
        if language in readers:
            libraries_proposal.run(report, readers[language], names, measures)
        else:
            what = f"no installed capability reads a registry for {language}: {', '.join(names)}"
            report.fail(rep.NO_READER, what, language)
    return report


# --- a change -------------------------------------------------------------------------------


def run_change(
    start: Path,
    base_ref: str | None,
    head_named: str | None,
    measures: libraries_judge.Measures,
    before_install: bool = False,
) -> rep.Report:
    """The check's report on the change at `start` (module docstring)."""
    report = rep.Report(rep.BEFORE_INSTALL if before_install else rep.CHANGE, measures.bounds)
    try:
        root = change.repository_root(start)
        base = change.read_base(base_ref)
        head = change.resolve_head(root, head_named)
        commit = change.base_commit(root, base, head)
        report.base = {"ref": base.ref, "tip": base.tip, "compared": commit}
        report.head = {"commit": head.commit, "named": head.named}
        languages = _languages(report)
        table = _table(report, root, head)
        touched = frozenset(t.path for t in change.touched(root, base, head))
        _judge(report, _Change(root, head, commit, touched, table, measures), languages)
    except (change.BaseUnreadable, PointUnreadable) as exc:
        report.fail(rep.UNREADABLE, str(exc))
    return report


Language = tuple[libraries_registry.Reader, bundles_mod.Bundle]


@dataclass(frozen=True)
class _Languages:
    """Each reader of a registry with the bundle that names its packages, and each
    capability's bundle that has no reader, whose packages, if it names any, nobody reads."""

    read: list[Language]
    alone: list[bundles_mod.Bundle]

    @property
    def bundles(self) -> list[bundles_mod.Bundle]:
        return [*(bundle for _, bundle in self.read), *self.alone]


def _languages(report: rep.Report) -> _Languages:
    """The languages installed; a reader without its bundle, or removed, fails."""
    slot = libraries_registry.read_slot()
    installed = {bundle.id: bundle for bundle in bundles_mod.read_point().bundles}
    for language, reason in slot.removed:
        what = f"the project removed the reader of {language}'s registry: {reason}"
        report.fail(rep.NO_READER, what, language)
    for reader in slot.readers:
        if reader.id not in installed:
            what = f"no installed bundle says which packages the project's {reader.id} files name"
            report.fail(rep.NO_READER, what, reader.id)
    if not slot.readers and not slot.removed:
        report.fail(rep.NO_READER, "no installed capability reads a registry")
    told = {*(reader.id for reader in slot.readers), *(language for language, _ in slot.removed)}
    return _Languages(
        [(reader, installed[reader.id]) for reader in slot.readers if reader.id in installed],
        [b for b in installed.values() if b.id not in told and not b.is_project],
    )


def _table(report: rep.Report, root: Path, head: change.Head) -> libraries_table.Table:
    """The table at the head; one that cannot be read fails, and holds no line."""
    path = report.bounds.table
    if head.commit is None and change.leads_out(root, path):
        report.fail(rep.TABLE, f"{path} is not read: a link there leaves the repository")
        return libraries_table.Table(path, exists=True)
    try:
        return libraries_table.parse(path, change.text_at(root, head, path))
    except libraries_table.TableUnreadable as exc:
        report.fail(rep.TABLE, str(exc))
        return libraries_table.Table(path, exists=True)


@dataclass(frozen=True)
class _Change:
    """The change's two sides, the paths it touches, and what its packages are held to."""

    root: Path
    head: change.Head
    base_commit: str
    touched: frozenset[str]
    table: libraries_table.Table
    measures: libraries_judge.Measures

    def files(self) -> set[str]:
        """Every file of either side."""
        base = change.Head(commit=self.base_commit)
        return {
            *change.files_at_head(self.root, self.head),
            *change.files_at_head(self.root, base),
        }


def _judge(report: rep.Report, asked: _Change, languages: _Languages) -> None:
    if not languages.bundles:
        return
    root, commit = asked.root, asked.head.commit
    read = [p for bundle in languages.bundles for p in (*bundle.covers, *bundle.environment)]
    needed = frozenset(path for path in asked.files() if patterns.matches_any(path, read))
    with Workspace(root, "library-runs", needed) as workspace:
        head_tree = root if commit is None else workspace.copy_of(root, commit, "head")
        base_tree = workspace.copy_of(root, asked.base_commit, "base")
        active = bundles_mod.active_environment()
        sides = contract.Sides(root, head_tree, base_tree, change.checkouts(root), active)
        for language in languages.read:
            _judge_language(report, asked, language, sides)
        for bundle in languages.alone:
            _judge_alone(report, bundle, sides)


def _judge_alone(report: rep.Report, bundle: bundles_mod.Bundle, sides: contract.Sides) -> None:
    """A bundle whose language has no reader: it fails where it names packages at the head, or
    fails to say whether it does."""
    envelope = _asked(bundle, sides, "head", sides.head_tree)
    if libraries_packages.does_not_answer(envelope):
        return
    found = libraries_packages.read(envelope)
    if isinstance(found, str):
        report.fail(rep.NO_ANSWER, f"the head's packages: {found}", bundle.id)
    elif found.files or found.unread:
        named = (*found.files, *(file for file, _ in found.unread))[0]
        what = f"{named} names packages, and no installed capability reads their registry"
        report.fail(rep.NO_READER, what, bundle.id)


def _judge_language(
    report: rep.Report, asked: _Change, language: Language, sides: contract.Sides
) -> None:
    reader, bundle = language
    names = asked.table.names(bundle.id)
    base = libraries_packages.read(_asked(bundle, sides, "base", sides.base_tree))
    head = libraries_packages.read(_asked(bundle, sides, "head", sides.head_tree, names), names)
    for side, answer in (("base", base), ("head", head)):
        if isinstance(answer, str):
            report.fail(rep.NO_ANSWER, f"the {side}'s packages: {answer}", reader.id)
    if isinstance(base, str) or isinstance(head, str):
        return
    moved = libraries_change.moved(base, head, asked.touched)
    packages = tuple(dict.fromkeys((p.package, p.version) for p in moved.locked))
    files = tuple(sorted({*base.files, *head.files} & asked.touched))
    report.read.append(rep.Read(reader.id, reader.registry, files, packages, head.unread))
    bounds = asked.measures.bounds
    report.findings += libraries_judge.by_the_files(reader, moved, head, asked.table, bounds)
    known = libraries_judge.asked_of(moved, reader)
    if known:
        answer = libraries_registry.ask(reader, known, counts=bool(moved.added))
        if isinstance(answer, str):
            report.fail(rep.NO_ANSWER, f"{reader.registry}: {answer}", reader.id)
        else:
            report.findings += libraries_judge.by_the_registry(
                reader, moved, answer, asked.measures
            )
    if report.asked == rep.CHANGE:
        report.findings += libraries_judge.by_the_plugins(reader, moved, head)


def _asked(
    bundle: bundles_mod.Bundle,
    sides: contract.Sides,
    side: str,
    tree: Path,
    names: Sequence[str] = (),
) -> Mapping[str, Any]:
    """The envelope of one call that asks the bundle for the packages in `tree`, and for the
    one form of each of `names`."""
    request = sides.request(side, tree, [], libraries_packages.DEPENDENCIES).document()
    return bundles_mod.run_bundle(bundle.id, {**request, "names": list(names)})


if __name__ == "__main__":
    sys.exit(main())
