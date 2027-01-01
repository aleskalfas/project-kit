"""The files of a web page a change adds that no kind of software the project declares covers
([software-engineering:DEC-013-pages-by-kind-of-software] points 2 to 4).

A kind's page of good practice binds only on the files a declared kind covers, so a page
nobody declared is built and reviewed without the web frontend's. The floor's check says so,
and never fails on it: the person may have said no to the kind, which no file records
([software-engineering:DEC-015-kinds-declared-by-engineer] point 4).

- **The kinds are the base's,** as they bind on the change: those `pkit software-engineering
  pages` answers at the commit the head left the base at. The answer is asked for only where
  the change adds a file of a web page.
- **A path the base did not hold is added,** a renamed file's among them.
- **An answer that cannot be read** is reported too, never taken for no kind.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from functools import partial
from pathlib import Path
from typing import Any

from _lib import backbone, change, web_files
from _lib import report as rep
from _lib.practice import Exclusion, Kind

#: The version of the answer's document this reading understands.
ANSWER_VERSION = 1

_ADDED = frozenset("A?CR")


class _KindsUnreadable(Exception):
    """The kinds the project declares at the base cannot be read."""


def report(
    found: rep.Report,
    root: Path,
    base: change.Base,
    head: change.Head,
    touched: Iterable[change.Touched],
) -> None:
    """Add to `found` a reported finding for each file of a web page the change adds that no
    declared kind covers."""
    added: dict[str, str] = {}
    for item in touched:
        if item.status in _ADDED:
            told = web_files.told(item.path, partial(change.text_at, root, head, item.path))
            if told is not None:
                added[item.path] = told
    if not added:
        return
    try:
        kinds = _declared(change.base_commit(root, base, head))
    except _KindsUnreadable as exc:
        found.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.KINDS_UNREAD,
                f"whether a declared kind of software covers the {len(added)} file(s) of a web "
                f"page this change adds cannot be told: {exc}",
            )
        )
        return
    for path, told in added.items():
        if not any(kind.holds(path) for kind in kinds):
            found.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.UNDECLARED_KIND,
                    f"no kind of software the project declares covers this {told}, so the web "
                    f"frontend's page of good practice does not bind on it",
                    file=path,
                )
            )


def _declared(commit: str) -> tuple[Kind, ...]:
    """The kinds the project declares at `commit`, with the files each covers."""
    argv = ["pkit", "software-engineering", "pages", "--commit", commit, "--json"]
    asked = f"`{' '.join(argv)}`"
    try:
        proc = backbone.run(argv, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise _KindsUnreadable("`pkit` is not on PATH") from exc
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    if not isinstance(document, Mapping):
        detail = (proc.stderr or "").strip().splitlines()
        raise _KindsUnreadable(
            f"{asked} exited {proc.returncode} without its document"
            + (f": {detail[-1]}" if detail else "")
        )
    version = document.get("schema_version")
    if type(version) is not int or version != ANSWER_VERSION:
        raise _KindsUnreadable(
            f"{asked} answered schema_version {version!r}; this command reads {ANSWER_VERSION}"
        )
    if document.get("outcome") != "resolved":
        raise _KindsUnreadable(f"{document.get('why')} (fix: {document.get('fix')})")
    try:
        return tuple(_kind(entry) for entry in document["kinds"])
    except (KeyError, TypeError) as exc:
        raise _KindsUnreadable(f"{asked} answered `kinds` in a form this does not read") from exc


def _kind(entry: Mapping[str, Any]) -> Kind:
    return Kind(
        entry["kind"],
        tuple(entry["covers"]),
        tuple(Exclusion(left_out["pattern"], left_out["reason"]) for left_out in entry["excludes"]),
    )
