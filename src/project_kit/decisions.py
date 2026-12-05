"""Decision-record authoring (the deterministic part of `pkit new decision`).

First a Python port of the bash dispatcher's `cmd_new_decision`, which
it replaced for the `core` and `project` namespaces: the same
namespace/slug validation, next-number computation per namespace,
frontmatter shape, four section headers, git-config-derived author
resolution and "Stamped: ..." output line. The stamp also writes a first
point under the Decision, as a point heading (COR-058 point 1), so a new
record starts with its points in the heading form.
The conversational layer (drafting the body, discipline self-checks) is
the `decision-author` skill's job per COR-005's "Skill / command pairing".

The `adr` namespace (per COR-025) extends this surface: ADR records live
outside `.pkit/` at the adopter-declared `<adr-records>` overlay location
(`.pkit/agents/project/overlay.yaml` → `adr-records[0]`). An explicit value
wins, and the stamping command refuses it if it points inside `.pkit/` or
doesn't exist on disk. While the category is unset, the command derives the
location from the internal documentation root and records it in the overlay
before the first record lands there (COR-049 points 3 to 5) — asking first
when the folder already holds documents.

Beyond the three fixed namespaces, the command accepts a **capability
name** (Feature #162): `pkit new decision <capability> <slug>` stamps a
`DEC-NNN` record under `.pkit/capabilities/<capability>/decisions/`, with
the next number scoped to that capability (each capability is its own
DEC id-space). The capability must exist; the command refuses otherwise.
It refuses too, writing nothing, where that folder arrives in the project as
a synced copy, as the tree's ownership predicate answers (`is_synced_copy`):
the next sync would overwrite the record (core rule 1). So does a `core`
record outside the methodology's source repository. The refusal names the
`project` and `adr` namespaces, where the project's own decision goes.

**The number** is one past the highest that the namespace's folder holds, in
the working tree or on the default branch, each read from a record's file name
(`_next_number`). A command that allocates from settled state reads the
default branch and allocates past it (COR-054 point 3), so a branch cut
before another branch's record merged numbers past that record, once the
default branch is fetched. The default branch is the backbone's one
resolution (`default_branch.resolve`), and its files are read from git
objects (`friction_git.CommitTree`), so nothing is checked out. The variable a
pipeline sets for its checks never reaches it, and the command takes no base
of its own. Where the default branch resolves to no commit, or its files
cannot be read, the stamp says so on standard error and numbers past the
working tree alone (point 4). It gives the reason, and the fixes the
backbone names, if any. A default branch with no commit yet holds nothing,
which is no failure to read it: the stamp says so through `say`, beside its
other notices, and numbers past the working tree. A default branch read from
the local branch, and a declaration read as the default, are said as every
reader says them (`DefaultBranch.warnings`).
"""

from __future__ import annotations

import datetime as _dt
import re
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Literal

import click

from project_kit import (
    agent_overlay_values,
    agents_overlay,
    default_branch,
    docs_roots,
    lifecycle_ownership,
)
from project_kit.capability_namespace import resolve_capability_dir
from project_kit.friction_git import SHORT, CommitTree, run_git

# The three fixed namespaces. A `new decision` namespace argument that is none
# of these is interpreted as a capability name (DEC id-space).
FixedNamespace = Literal["core", "project", "adr"]
# `Namespace` widens to `str` because a capability name is also accepted.
Namespace = str

_FIXED_NAMESPACES: tuple[str, ...] = ("core", "project", "adr")

_OVERLAY_PATH = Path(".pkit") / "agents" / "project" / "overlay.yaml"
#: The overlay's file, as a state's tree names it.
OVERLAY_RELPATH = _OVERLAY_PATH.as_posix()

#: The overlay category the `adr` namespace stamps into (COR-024 / COR-025).
_ADR_CATEGORY = "adr-records"

_SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


# Stamped on every new decision record: the front matter, the four sections, and a
# first point in the Decision, written as a point heading (COR-058 point 1).
DECISION_TEMPLATE = """\
---
id: {prefix}-{nnn}
title: <short imperative title>
status: proposed
date: {today}
author: {author}
---

## Context

## Decision

### 1. Point title

## Rationale

## Implications
"""


def _warn(message: str) -> None:
    """What the stamp says of the default branch, on standard error."""
    click.echo(f"warning: {message}", err=True)


def stamp_decision(
    target_root: Path,
    namespace: Namespace,
    slug: str,
    *,
    yes: bool = False,
    say: Callable[[str], None] = click.echo,
    warn: Callable[[str], None] = _warn,
) -> Path:
    """Stamp a new decision-record stub.

    `core`/`project` namespaces stamp under `<target>/.pkit/decisions/<namespace>/`
    with `COR`/`PRJ` prefix. `adr` namespace stamps with `ADR` prefix at the
    overlay's explicit `adr-records`, resolved as `resolve_adr_records_dir` does;
    while that category is unset, at the location derived from the internal
    documentation root, which is recorded in the overlay first and said through
    `say` (`_record_derived_adr_records`; `yes` is the consent that recording
    takes over a folder already holding documents). Any other `namespace` value
    is treated as a **capability name** (Feature #162): the record stamps under
    `.pkit/capabilities/<namespace>/decisions/` with the `DEC` prefix, numbered
    independently within that capability. A `core` folder, or a capability's,
    that arrives in the project as a synced copy is refused (`_refuse_synced_copy`).

    The number is one past the highest the namespace's folder holds in the working
    tree or on the default branch (`_next_number`). What the stamp says of the
    default branch — that it could not be read, so the number comes from the working
    tree alone, or that it was read from the local branch — goes through `warn`,
    which prints `warning: <message>` on standard error unless a caller passes its own.
    A default branch with no commit yet is no failure to read it, so that it holds no
    record is said through `say`.

    Returns the stamped file path. Raises `click.ClickException` for any
    user-facing precondition failure (invalid slug, missing decisions dir,
    duplicate slug, overlay misconfiguration, unknown capability, a `core` folder
    or a capability the project receives as a synced copy, no consent to the
    recording), and
    `click.Abort` when the recording is declined at the prompt. Writes the file
    synchronously.
    """
    if not _SLUG_RE.match(slug):
        raise click.ClickException(
            "slug must be kebab-case (lowercase letters, digits, single hyphens)."
        )

    derived: str | None = None  # an adr location to record before stamping, if derived
    if namespace == "adr":
        prefix = "ADR"
        decisions_dir, derived = _adr_records_dir_for_stamp(target_root)
    elif namespace in ("core", "project"):
        prefix = "COR" if namespace == "core" else "PRJ"
        decisions_dir = target_root / ".pkit" / "decisions" / namespace
        if not decisions_dir.is_dir():
            raise click.ClickException(f"{decisions_dir} does not exist.")
        if namespace == "core":
            _refuse_synced_copy(
                target_root,
                "the core namespace",
                decisions_dir,
                slug,
                "A core decision is recorded in the methodology's source repository.",
            )
    else:
        prefix = "DEC"
        decisions_dir = _resolve_capability_decisions_dir(target_root, namespace, slug)

    if any(decisions_dir.glob(f"{prefix}-*-{slug}.md")):
        raise click.ClickException(
            f"a record with slug {slug!r} already exists in the {namespace} namespace."
        )

    settled = _settled_names(target_root, decisions_dir)
    next_num = _next_number(decisions_dir, prefix, settled.names)
    nnn = f"{next_num:03d}"

    notice = None
    if derived is not None:
        notice = _record_derived_adr_records(target_root, derived, slug, yes=yes)

    target = decisions_dir / f"{prefix}-{nnn}-{slug}.md"
    today = _today()
    author = _resolve_author()

    target.write_text(
        DECISION_TEMPLATE.format(prefix=prefix, nnn=nnn, today=today, author=author),
        encoding="utf-8",
    )
    for message in settled.said(f"{prefix}-{nnn}"):
        warn(message)
    if settled.empty is not None:
        say(
            f"the default branch {settled.empty!r} has no commit yet, so it holds no record: "
            f"{prefix}-{nnn} is numbered past the working tree (COR-054 point 4)."
        )
    if notice is not None:
        say(notice)
        say(f"run `pkit sync` to deploy the agent(s) that reference {_ADR_CATEGORY}.")
    return target


def resolve_adr_records_dir(target_root: Path) -> Path:
    """Resolve the ADR-records directory from the agents overlay (per COR-024/COR-025).

    Reads `.pkit/agents/project/overlay.yaml`, takes the first entry of the
    top-level `adr-records:` list, validates that the resolved path is
    outside `.pkit/` (per COR-025's location rationale), and confirms the
    directory exists on disk. Refuses with a helpful message at each gate
    — never auto-creates the directory (typos shouldn't become directories;
    path placement is a deliberate decision).

    This is the readers' resolution: it derives nothing from the documentation
    roots (COR-049 point 3). Only the stamp chooses a location for an unset
    category (`stamp_decision`).

    Per-agent overrides for `adr-records` are not consulted here; the
    canonical write target is the top-level overlay key. Adopters who
    set conflicting per-agent overrides should reconcile them by hand.
    """
    return _explicit_adr_records_dir(target_root, _load_overlay(target_root))


class AdrFolderUntold(click.ClickException):
    """Which folder the overlay names for the ADR id-space cannot be told (ADR-110 point
    1): the tree holds no reader of overlay values, or no rule for comparing a repository
    path, that the command can call, or the overlay does not read. `location` is what
    could not be read, relative to the root, and `why` what its reader said."""

    def __init__(self, location: str, why: str) -> None:
        super().__init__(f"cannot tell which folder holds the ADR records: {why}")
        self.location = location
        self.why = why


def adr_records_dir_or_none(target_root: Path) -> Path | None:
    """The ADR-records directory for a part that reads records, or `None` where the
    project has none to read: no overlay, no `adr-records`, or a folder the readers
    refuse (`resolve_adr_records_dir`).

    Raises `AdrFolderUntold` where which folder the overlay names cannot be told, so
    that no part reads that as no folder and checks no ADR in silence (COR-075 point 9;
    ADR-110 point 1).
    """
    try:
        return resolve_adr_records_dir(target_root)
    except agent_overlay_values.Unreachable as exc:
        reader = (Path(".pkit") / agent_overlay_values.READER).as_posix()
        raise AdrFolderUntold(reader, exc.message) from exc
    except lifecycle_ownership.Unreachable as exc:
        raise AdrFolderUntold(lifecycle_ownership.OWNERSHIP_MODULE.as_posix(), exc.message) from exc
    except agent_overlay_values.OverlayUnread as exc:
        raise AdrFolderUntold(OVERLAY_RELPATH, exc.message) from exc
    except click.ClickException:
        return None  # the overlay names no folder to read: no ADR here


def adr_folder_untold(target_root: Path) -> AdrFolderUntold | None:
    """Why which folder the overlay names for the ADR id-space cannot be told, or `None`
    where it can (`adr_records_dir_or_none`), for a part that says so beside what it
    answers."""
    try:
        adr_records_dir_or_none(target_root)
    except AdrFolderUntold as untold:
        return untold
    return None


def adr_folder_named(target_root: Path, overlay: Any) -> str | None:
    """The folder of the ADR id-space that *overlay*, as the reader of overlay values
    reads it (ADR-110 point 1), names at its top level, relative to the root by the one
    rule for comparing a repository path: `None` where it names none a state could hold.
    The numbering check's reading asks here at a commit, where no folder is on disk.
    Raises `lifecycle_ownership.Unreachable` where the tree holds no such rule."""
    values: tuple[str, ...] | None = overlay.top_level(_ADR_CATEGORY).values
    if not values:
        return None
    rule = lifecycle_ownership.require_ownership(target_root).repository_path
    folder: str | None = rule(target_root, values[0])
    inside = folder is not None and folder.split("/")[0] == ".pkit"
    return None if folder in (None, ".") or inside else folder


def adr_folder_unread(target_root: Path, overlay: Any) -> str | None:
    """Why *overlay* writes an ADR folder `adr_folder_named` does not take, or `None`
    where it takes it or nothing is written. So a reader told of no folder can tell a
    project with none from a folder it could not read."""
    values: tuple[str, ...] | None = overlay.top_level(_ADR_CATEGORY).values
    if not values or adr_folder_named(target_root, overlay) is not None:
        return None
    return f"writes `{_ADR_CATEGORY}` as {list(values)!r}, which names no folder a state could hold"


def _load_overlay(target_root: Path) -> Any:
    """The agents overlay as the reader of overlay values reads it (ADR-110 point 1),
    each text parsed once in a process, refusing a missing file or one that does not
    read."""
    if not (target_root / _OVERLAY_PATH).is_file():
        raise click.ClickException(
            f"{_OVERLAY_PATH} not found. ADR support requires the agents overlay; see COR-024."
        )
    return agent_overlay_values.read(target_root)


def _missing_adr_records() -> click.ClickException:
    return click.ClickException(
        f"overlay key 'adr-records' is missing or empty in {_OVERLAY_PATH}. "
        "Add a path like:\n\n"
        "  adr-records:\n"
        "    - docs/architecture/decisions/\n\n"
        "See COR-024 (overlay placeholder) and COR-025 (ADR decision space)."
    )


def _explicit_adr_records_dir(target_root: Path, overlay: Any) -> Path:
    """The directory the overlay's `adr-records` names, refused at each gate.

    Its first entry is compared by the one rule for comparing a repository path
    (ADR-110 point 1), so an absolute path within the repository is taken. A relative
    entry is written from the project's root, and the rule's root is the top of the
    repository the project lies in, where git finds one, so an ADR folder beside a
    project below the top is taken as it was before the rule."""
    adr_records: tuple[str, ...] | None = overlay.top_level(_ADR_CATEGORY).values
    if not adr_records:
        raise _missing_adr_records()
    rule = lifecycle_ownership.require_ownership(target_root).repository_path
    entry = adr_records[0].strip()
    top = _comparison_top(target_root)
    written = entry if entry.startswith("/") or not entry else f"{target_root.resolve()}/{entry}"
    from_top: str | None = rule(top, written)
    if from_top is None:
        raise click.ClickException(
            f"overlay key 'adr-records' names {adr_records[0]!r} in {_OVERLAY_PATH}, which is "
            "no path within the repository. See COR-024 / COR-025."
        )
    first_path = entry.rstrip("/") or entry
    candidate = _outside_pkit(target_root, (top / from_top).as_posix(), shown=first_path)

    if not candidate.is_dir():
        raise click.ClickException(
            f"adr-records directory {first_path!r} does not exist. "
            f"Create it first: mkdir -p {first_path}"
        )

    return candidate


def _comparison_top(target_root: Path) -> Path:
    """The root an `adr-records` entry is compared from: the top of the repository the
    project lies in, else the project's root."""
    try:
        return _repository_top(target_root)
    except click.ClickException:
        return target_root.resolve()


def _outside_pkit(
    target_root: Path, rel: str, *, derived_from: Path | None = None, shown: str | None = None
) -> Path:
    """`rel` resolved under the project root, refused when it lies inside `.pkit/`:
    ADR records describe the adopter's project, not the methodology (COR-025).
    `derived_from` names the internal root a derived path came from, and `shown` the
    entry as written, for the message."""
    candidate = (target_root / rel).resolve()
    rel = shown if shown is not None else rel
    pkit_root = (target_root / ".pkit").resolve()
    if candidate == pkit_root or pkit_root in candidate.parents:
        origin = (
            f" (derived from the internal documentation root, {derived_from.as_posix()})"
            if derived_from is not None
            else ""
        )
        raise click.ClickException(
            f"adr-records path {rel!r}{origin} is inside .pkit/. ADR records must live "
            "outside .pkit/ — they describe the adopter's project, not the methodology "
            "(per COR-025)."
        )
    return candidate


def _adr_records_dir_for_stamp(target_root: Path) -> tuple[Path, str | None]:
    """Where `new decision adr` stamps, and the location it records first, if any.

    An `adr-records` key in the overlay is explicit and wins, resolved and refused
    as the readers resolve it (`resolve_adr_records_dir`); the second value is then
    None. With no such key the location is derived from the internal documentation
    root (COR-049 points 3 and 4) and returned as its repository-relative path too,
    for the stamp to record (point 5). The derived folder may not exist yet.
    """
    overlay = _load_overlay(target_root)
    if overlay.top_level(_ADR_CATEGORY).key is not None:
        return _explicit_adr_records_dir(target_root, overlay), None
    overrides: dict[str, dict[str, Any]] = overlay.overrides
    if any(_ADR_CATEGORY in block for block in overrides.values()):
        # A per-agent override names the category with no top-level key beside it:
        # a divergence to reconcile by hand, so nothing is recorded or stamped.
        raise _missing_adr_records()
    rel = docs_roots.conventional_locations(target_root)[_ADR_CATEGORY]
    internal = docs_roots.resolve_roots(target_root).internal
    return _outside_pkit(target_root, rel, derived_from=internal), rel


def _record_derived_adr_records(target_root: Path, rel: str, slug: str, *, yes: bool) -> str:
    """Record the derived `adr-records` location before the first record is stamped
    there, and create the folder (COR-049 point 5). Returns the recording notice.

    Over a folder that already holds documents, recording the category puts them
    within reach of every agent that references it, so it takes the consent
    `agents adopt` asks: `yes`, else one question at a terminal, else a refusal
    naming this command with `--yes`. Declined or refused, nothing is recorded and
    nothing is stamped. Over a folder that is absent or holds nothing, running the
    command is the consent.
    """
    if agents_overlay.holds_entries(target_root / rel):
        agents_overlay.recording_consent(
            target_root,
            [(_ADR_CATEGORY, rel)],
            [],
            yes=yes,
            rerun=f"pkit new decision adr {slug} --yes",
        ).confirm("Record it")
    if not docs_roots.record_location(
        target_root, docs_roots.BACKBONE, _ADR_CATEGORY, rel, by="pkit new decision adr"
    ):
        # The overlay's top level gave the category a value after all, or does not
        # read, so nothing is recorded; stamp nothing at a location left unrecorded.
        raise _missing_adr_records()
    (target_root / rel).mkdir(parents=True, exist_ok=True)
    return docs_roots.recording_notice(target_root, docs_roots.BACKBONE, _ADR_CATEGORY, rel)


def _resolve_capability_decisions_dir(target_root: Path, capability: str, slug: str) -> Path:
    """Resolve a capability's `decisions/` directory, refusing if the capability is absent
    or the folder arrives here as a synced copy.

    The existence contract and the refusal are the shared capability-namespace
    ones (`capability_namespace.resolve_capability_dir`). A folder that arrives as
    a synced copy is the methodology's, or its external source's, and the next sync
    overwrites what is written there (core rule 1), so the stamp refuses it before
    it writes anything (`_refuse_synced_copy`). The `decisions/` subdirectory is
    created if the capability exists but hasn't held a DEC record yet — stamping
    the first DEC into a capability is a normal first step, not an error.
    """
    cap_dir = resolve_capability_dir(target_root, capability, _FIXED_NAMESPACES)
    decisions_dir = cap_dir / "decisions"
    _refuse_synced_copy(
        target_root,
        f"capability {capability!r}",
        decisions_dir,
        slug,
        "A decision of the capability itself is recorded where the capability is authored.",
    )
    decisions_dir.mkdir(parents=True, exist_ok=True)
    return decisions_dir


def _refuse_synced_copy(
    target_root: Path, subject: str, folder: Path, slug: str, authored: str
) -> None:
    """Refuse to stamp into *folder* when it arrives in this project as a synced copy.

    The question is the tree's own predicate, asked through
    `lifecycle_ownership.synced_copy_refusal`: `.pkit/decisions/core/` in a project
    that is not the methodology's source, a kit-shipped capability's folder there
    too, and an externally-sourced one's in any project. The core records, an
    incubated capability, and a kit-shipped one in the methodology's source, are
    authored where they stand, so they stamp. *subject* names what arrives as a
    copy, and *authored* where its own decisions are recorded. The refusal names
    the `project` and `adr` namespaces, where the project's own decision goes.
    """
    refusal = lifecycle_ownership.synced_copy_refusal(
        target_root,
        folder,
        subject,
        f"Record the project's own decision with `pkit new decision project {slug}`, or "
        f"with `pkit new decision adr {slug}` for one about what the project builds. {authored}",
    )
    if refusal is not None:
        raise click.ClickException(refusal)


def _next_number(decisions_dir: Path, prefix: str, settled: Iterable[str] = ()) -> int:
    """One past the highest NNN of the `<prefix>-NNN-*.md` records that the working tree's
    `decisions_dir` holds or `settled` names — the file names the default branch holds
    in that folder (`_settled_names`) — defaulting to 1."""
    working = (path.name for path in decisions_dir.glob(f"{prefix}-*.md") if path.is_file())
    return max(_numbers((*working, *settled), prefix), default=0) + 1


def _numbers(names: Iterable[str], prefix: str) -> Iterable[int]:
    """The NNN of each `<prefix>-NNN-<slug>.md` file name: the digits between the prefix
    and the next hyphen. A name that is none is left out."""
    for name in names:
        if not (name.startswith(f"{prefix}-") and name.endswith(".md")):
            continue
        num_str = name.removeprefix(f"{prefix}-").split("-", 1)[0]
        try:
            yield int(num_str, base=10)
        except ValueError:
            continue


@dataclass(frozen=True)
class _Settled:
    """What the default branch holds in a namespace's folder: the file names, what a
    reader of it says (`DefaultBranch.warnings`), why it was not read, if it was not, and
    its name when it has no commit yet, so holds nothing (`empty`)."""

    names: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    problem: str | None = None
    empty: str | None = None

    def said(self, record_id: str) -> list[str]:
        """What the stamp of `record_id` says of the default branch: its warnings, then,
        when it was not read, the reason and that the number is the working tree's alone
        (COR-054 point 4)."""
        if self.problem is None:
            return list(self.warnings)
        alone = (
            f"{self.problem} {record_id} is numbered past the working tree alone, so a record "
            f"on the default branch may already hold its number (COR-054 point 4)."
        )
        return [*self.warnings, alone]


def _settled_names(target_root: Path, decisions_dir: Path) -> _Settled:
    """The file names the default branch holds directly in `decisions_dir`, read from git
    objects at the commit the backbone resolves it to (COR-054 points 2 and 3).

    The branch is read as a standing value reads it: no base reaches it, so its problem
    names the fetch and the declaration as fixes, never a base. Where git cannot find a
    repository here — none, no git to run, or one it refuses — that is the reason given,
    since no fix to the branch would help. A branch with no commit yet holds nothing,
    which is no failure to read it, and so does a folder outside the repository. The
    folder is placed from the repository's top, so a project root below it, or an ADR
    folder beside it, is read all the same."""
    branch = default_branch.resolve(target_root, standing=True)
    warnings = tuple(branch.warnings)
    if branch.unborn:
        return _Settled(warnings=warnings, empty=branch.name)
    if branch.commit is None:
        try:
            run_git(target_root, "rev-parse", "--git-dir")
        except click.ClickException as exc:
            problem = f"the default branch {branch.name!r} cannot be read: {_said(exc)}."
        else:
            problem = branch.problem or f"the default branch {branch.name!r} resolves to no commit."
        return _Settled(warnings=warnings, problem=problem)
    unread = f"the default branch {branch.name!r} ({branch.ref} at {branch.commit[:SHORT]})"
    try:
        top = _repository_top(target_root)
    except click.ClickException as exc:
        return _Settled(warnings=warnings, problem=f"{unread} could not be read: {_said(exc)}.")
    try:
        folder = PurePosixPath(decisions_dir.resolve().relative_to(top).as_posix())
    except ValueError:
        return _Settled(warnings=warnings)
    try:
        files = CommitTree(top, branch.commit).files()
    except click.ClickException as exc:
        return _Settled(warnings=warnings, problem=f"{unread} could not be read: {_said(exc)}.")
    names = tuple(PurePosixPath(rel).name for rel in files if PurePosixPath(rel).parent == folder)
    return _Settled(names=names, warnings=warnings)


def _repository_top(target_root: Path) -> Path:
    """The top of the repository the project is in, resolved. A commit's files are listed
    from there, each by its path from the top."""
    listed = run_git(target_root, "rev-parse", "--show-toplevel").stdout
    return Path(listed.decode("utf-8", "surrogateescape").strip()).resolve()


def _said(exc: click.ClickException) -> str:
    return exc.message.rstrip(".")


def _resolve_author() -> str:
    """Read `git config user.name` and `user.email`; format as `Name <email>`.

    Falls back to `Name` (no email), then `<unknown>` if neither available.
    Mirrors the bash dispatcher's resolution order.
    """
    name = _git_config("user.name")
    email = _git_config("user.email")
    if name and email:
        return f"{name} <{email}>"
    if name:
        return name
    return "<unknown>"


def _today() -> str:
    """Today's date as ISO 8601 (`YYYY-MM-DD`). Indirected for test pinning."""
    return _dt.date.today().isoformat()


def _git_config(key: str) -> str:
    try:
        result = subprocess.run(["git", "config", key], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()
