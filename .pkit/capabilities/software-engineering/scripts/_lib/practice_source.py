"""The pages of good practice and the kinds a project declares, as one commit holds them
(ADR-116 points 3 and 6).

- **Both points are resolved by the backbone** in the copy, each through `pkit connections
  resolve` (`_lib.connections`). It runs as the `pkit` serving this command, never as the one
  the copy ships or pins, and takes the copy for the project's root (`_in_the_copy`).
- **The outcome of the kinds** is read as ADR-116 point 3 says: no file is no kind, the
  project's file is the declaration, and a provider that names no such point predates it.
  Anything else leaves the answer unresolved (`Unresolved`).
- **A repair** is told by taking the project's file away: where the point then resolves, or
  ends with nothing filling it, that file alone was the cause. So it is where the project's
  list alone names a page the commit does not hold. A change that touches only the project's
  own files for the two points is answered without the broken one.
"""

from __future__ import annotations

import json
import os
import posixpath
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import connections
from _lib.commit_tree import CommitTree, Unresolved, mappings
from _lib.connections import PointUnreadable
from _lib.practice import Exclusion, Kind, Page, Selection, select

ROLE = "pkit::good-practice"
PAGES = "pkit::good-practice:pages"
KINDS = "pkit::good-practice:kinds"

#: How long one resolution may take, in seconds, before it is given up on.
RESOLVE_TIMEOUT = 120

#: How the backbone says a point ended, and who gave an entry, of what this module reads.
RESOLVED, UNFILLED, UNDEFINED = "resolved", "unfilled", "undefined"
PROJECT_FILLER, THE_DEFAULT = "project filler", "the default"

#: Variables of the caller's that would have git or the backbone read another repository.
_LEFT_OUT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "PKIT_RUN_CACHE")


@dataclass(frozen=True)
class Practice:
    """What the commit gives of the two points: the declared kinds, the pages that reach the
    agents and those set aside, the text of each that does, by its path, and each point
    answered as though its file were empty."""

    kinds: tuple[Kind, ...] = ()
    selection: Selection = field(default_factory=lambda: Selection((), ()))
    texts: Mapping[str, str] = field(default_factory=dict)
    repaired: tuple[str, ...] = ()


def read(tree: CommitTree, paths: Sequence[str]) -> Practice:
    """The pages and kinds the commit gives a reader that asks about `paths`; `paths` alone
    decide whether a broken file of the project's is being repaired (ADR-116 point 6). Raises
    `Unresolved`, with every point's reason, where it gives no answer."""
    if not any(ROLE in _roles(package) for package in tree.packages().values()):
        return Practice()
    document = _resolve(PAGES, tree)
    if document.get("outcome") == UNDEFINED:
        raise Unresolved(
            f"{PAGES} is undefined though a capability that provides {ROLE} is installed: "
            f"{_why(document)}",
            "select the provider under `connections.providers` in .pkit/project/config.yaml, "
            "or mend its package, as `pkit validate` reports it",
        )
    repaired: list[str] = []
    problems: list[Unresolved] = []
    pages: list[Page] = []
    kinds: tuple[Kind, ...] = ()
    provider = str(document.get("provider"))
    try:
        if document.get("outcome") == RESOLVED:
            pages = [_page(entry) for entry in _objects(document, "entries")]
        else:
            _repair(PAGES, document, tree, paths)
            repaired.append(PAGES)
    except Unresolved as exc:
        problems.append(exc)
    names: tuple[str, ...] = ()
    if KINDS in _accepts(tree, provider):
        names = _names(tree, provider)
        try:
            found = _declared(tree, paths)
            if found is None:
                repaired.append(KINDS)
            else:
                kinds = found
        except Unresolved as exc:
            problems.append(exc)
    if problems:
        raise Unresolved(
            "; ".join(p.why for p in problems), "; ".join(dict.fromkeys(p.fix for p in problems))
        )
    selection = select(pages, kinds, names)
    texts = _texts(tree, selection.pages, document, paths)
    if texts is None:
        return Practice(kinds, Selection((), selection.set_aside), {}, (*repaired, PAGES))
    return Practice(kinds, selection, texts, tuple(repaired))


def _texts(
    tree: CommitTree, pages: Sequence[Page], document: Mapping[str, Any], paths: Sequence[str]
) -> dict[str, str] | None:
    """The text of each page at the commit, by the page's path, or None where the change
    repairs the project's list, `document`'s, which alone names pages the commit does not
    hold. Raises `Unresolved` for any other page it does not hold (ADR-116 point 6)."""
    found: dict[str, str] = {}
    lost: list[Page] = []
    why: list[str] = []
    for page in pages:
        try:
            found[page.path] = tree.text(page.path)
        except (OSError, UnicodeDecodeError) as exc:
            lost.append(page)
            why.append(f"the page {page.id!r}, {page.path}, cannot be read at the commit ({exc})")
    if not lost:
        return found
    own = _own_file(document)
    named = own or f"the project's file for {PAGES}"
    if all(page.origin == PROJECT_FILLER for page in lost):
        if own is not None and _repairs(own, paths):
            return None
        raise Unresolved(
            "; ".join(why),
            f"correct {named}, in a change that edits only that file, and land it first",
        )
    files = ", ".join(page.path for page in lost)
    raise Unresolved(
        "; ".join(why),
        f"restore {files}, as `pkit sync` does for a file a capability ships",
    )


def _declared(tree: CommitTree, paths: Sequence[str]) -> tuple[Kind, ...] | None:
    """The declared kinds, none where nothing fills the point, or None where the declaration
    is what the change repairs."""
    document = _resolve(KINDS, tree)
    outcome, origin = document.get("outcome"), document.get("origin")
    if outcome == UNFILLED:
        return ()
    if outcome != RESOLVED:
        _repair(KINDS, document, tree, paths)
        return None
    if origin != PROJECT_FILLER:
        raise Unresolved(
            f"{KINDS} takes its value from {origin!r}, not from the project's own file: a "
            f"capability declares no kind for a project",
            f"remove the contribution to {KINDS} from {origin}, or uninstall it",
        )
    value = document.get("value")
    if not isinstance(value, Mapping):
        raise Unresolved(f"{KINDS} resolved to no mapping of kinds", "run `pkit validate`")
    return tuple(
        Kind(
            str(name),
            tuple(str(pattern) for pattern in entry.get("covers", ())),
            tuple(
                Exclusion(str(left_out["pattern"]), str(left_out["reason"]))
                for left_out in mappings(entry.get("excludes"))
            ),
        )
        for name, entry in value.items()
    )


def _repair(
    point: str, document: Mapping[str, Any], tree: CommitTree, paths: Sequence[str]
) -> None:
    """Return where the change repairs `point`, whose resolution failed; raise `Unresolved`
    where it does not. It repairs it where the project's own file is the whole cause, and
    every path asked about is the project's file for one of the two points."""
    why = f"{point} does not resolve: {_why(document)}"
    own = _own_file(document)
    if own is None or not _is_the_cause(point, own, tree):
        raise Unresolved(why, "mend what `pkit validate` reports on it")
    if _repairs(own, paths):
        return
    raise Unresolved(
        why,
        f"mend {own}, as `pkit validate` reports it, in a change that edits only that file, "
        f"and land it first",
    )


def _own_file(document: Mapping[str, Any]) -> str | None:
    """The project's own file for the point, by its path, None where it has none."""
    fillers = _objects(document, "fillers", required=False)  # an undefined point has none
    return next((str(f.get("name")) for f in fillers if f.get("source") == PROJECT_FILLER), None)


def _repairs(own: str, paths: Sequence[str]) -> bool:
    """Whether every path asked about is the project's file for one of the two points, which
    lie side by side, `own` among them."""
    folder = posixpath.dirname(own)
    files = (f"{folder}/pages.yaml", f"{folder}/kinds.yaml")
    return bool(paths) and all(path in files for path in paths)


def _is_the_cause(point: str, own: str, tree: CommitTree) -> bool:
    """Whether `point` is whole once the project's file `own` is taken from the copy."""
    (tree.folder / own).unlink(missing_ok=True)
    return _resolve(point, tree).get("outcome") in (RESOLVED, UNFILLED)


def _resolve(point: str, tree: CommitTree) -> Mapping[str, Any]:
    """The document of `point`, resolved in the copy."""
    try:
        return connections.resolve(
            point, cwd=tree.folder, env=_in_the_copy(tree.folder), timeout=RESOLVE_TIMEOUT
        )
    except PointUnreadable as exc:
        raise Unresolved(
            f"{point} cannot be read at the commit: {exc}", "run `pkit validate`, and mend it"
        ) from exc


def _in_the_copy(folder: Path) -> dict[str, str]:
    """The caller's environment, in which `pkit` runs unrouted and takes `folder` for the
    project's root: git looks for no repository above it."""
    kept = {name: value for name, value in os.environ.items() if name not in _LEFT_OUT}
    return {
        **kept,
        "PKIT_NO_ROUTE": "1",
        "GIT_CEILING_DIRECTORIES": str(folder.resolve().parent),
    }


def _objects(
    document: Mapping[str, Any], key: str, *, required: bool = True
) -> list[Mapping[str, Any]]:
    """The objects the point's document lists under `key`, none where it is absent and not
    `required`."""
    point = str(document.get("address"))
    try:
        return connections.objects(document, key, connections.command(point), required=required)
    except PointUnreadable as exc:
        raise Unresolved(str(exc), "run `pkit validate`") from exc


def _page(entry: Mapping[str, Any]) -> Page:
    """One entry of the resolved list. The schema of the commit's provider has checked its
    value, so a key it lacks is a point this reading does not know."""
    value, origin = entry.get("value"), str(entry.get("origin", ""))
    if not isinstance(value, Mapping) or not isinstance(value.get("page"), str):
        raise Unresolved(f"{PAGES} lists an entry that names no page", "run `pkit validate`")
    kind, covers = value.get("kind"), value.get("covers")
    return Page(
        id=str(entry.get("id")),
        path=value["page"],
        kind=None if kind is None else str(kind),
        covers=None if covers is None else tuple(str(pattern) for pattern in covers),
        contributed=origin not in (PROJECT_FILLER, THE_DEFAULT),
        origin=origin,
    )


def _why(document: Mapping[str, Any]) -> str:
    """Why a point did not resolve, with the reason of each filler that could not answer."""
    if document.get("outcome") == UNDEFINED:
        return str(document.get("why") or "no reason given")
    inert = [f for f in _objects(document, "fillers") if f.get("state") == "inert"]
    reasons = [f"{f.get('name')}: {f.get('reason')}" for f in inert if f.get("reason")]
    return "; ".join([str(document.get("why") or "no reason given"), *reasons])


def _roles(package: Mapping[str, Any]) -> Sequence[Any]:
    declared = package.get("connections")
    roles = declared.get("roles") if isinstance(declared, Mapping) else None
    return roles if isinstance(roles, list) else ()


def _accepts(tree: CommitTree, provider: str) -> Mapping[str, Any]:
    """The points `provider` defines at the commit, by address."""
    found: Any = tree.packages().get(provider, {})
    for key in ("connections", "extension-points", "accepts"):
        found = found.get(key) if isinstance(found, Mapping) else None
    return found if isinstance(found, Mapping) else {}


def _names(tree: CommitTree, provider: str) -> tuple[str, ...]:
    """The kinds' names at the commit: the enumeration in the companion schema of the
    declaration of kinds, the one list (ADR-116 point 1)."""
    definition = _accepts(tree, provider)[KINDS]
    schema = definition.get("schema") if isinstance(definition, Mapping) else None
    path = f".pkit/capabilities/{provider}/schemas/{schema}"
    try:
        names = json.loads(tree.text(path))["$defs"]["kind"]["enum"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Unresolved(
            f"{path} gives no list of the kinds' names", f"restore {path}, as `pkit sync` does"
        ) from exc
    return tuple(str(name) for name in names)
