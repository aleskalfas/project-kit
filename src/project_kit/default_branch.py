"""The default branch: declared once, resolved one way (COR-054).

A project declares the branch its pull requests merge into once, in the
backbone configuration — `repository.default-branch`, `main` when absent
(point 1) — and every reader of settled state takes its answer here (point
5), directly or through `pkit repository base`:

- **The default branch** (`resolve`): the declared name, then the commit it
  resolves to (point 2) — the remote-tracking reference of the remote the
  shared work is pushed to: the local branch's upstream, else `origin/<name>`;
  else, only when there is no such remote, the local branch, which a reader
  says it used (`warnings`). When none names a commit the answer carries none
  and says why, with the fixes; nothing is guessed (point 4). The one case
  that is not a failure to read is a branch with no commit yet — no remote,
  and HEAD is that branch before its first commit — which the answer marks
  `unborn`: it holds nothing yet, so a reader of what it holds reads nothing
  (COR-052 point 6). A remote not named `origin` is found only as the
  branch's upstream. Asked for a standing value rather than a comparison —
  a data point's filler reads the default branch and never a base (COR-054
  point 3) — the problem names the fetch and the declaration as its fixes,
  never a base (`resolve`'s `standing`).
- **Any branch named as a base** resolves the same way (`resolve_branch`); a
  remote-tracking reference (`origin/main`) or any other revision (a commit, a
  tag, `refs/heads/<name>`) is read as named.
- **The base of a comparison** (`base`): the reference a run names — an
  explicit one, else `$PKIT_CHECK_BASE` — or else the default branch (point
  3); the commit it names, where HEAD left it (their merge-base, the *fork*)
  and whether it moved on since. The friction change check, the migration and
  changeset checks and `pkit repository base` read it here, so no other
  module resolves a base or computes where HEAD left it. A reader comparing
  another commit than HEAD — the change check's `--head`, the reading's
  `--head` — names it, and the fork is taken against that commit instead; a
  named head this clone does not hold is the base's problem, and nothing is
  resolved or compared.
- **The reading** (`settled`): both at once, and what a reader says of them —
  the default branch resolved once, its resolution reused as the base when no
  base is named — and HEAD (`head`). The default branch is read there as a
  standing value reads it, so its problem never names a base, which only the
  base's does. One run of a command reads it once and passes it on.

Each branch name is read in one `git for-each-ref` — the local branch,
`origin/<name>` and the local branch's upstream — and where HEAD left a base in
one `git merge-base`, so a reading starts a handful of git processes, not one
per reference it considers.

The override is a base, never a declaration: `$PKIT_CHECK_BASE` changes what a
comparison compares with, and never what `resolve` answers — nor what a command
that allocates from settled state reads, since such a command reads `resolve`.
A query the backbone runs — a validator, a data point's filler — never sees
the override at all (`validators.QUERY_DROPPED_ENV`), nor `$PKIT_CHECK_HEAD`,
the change's own head a pipeline names beside it for the change check alone.

**The history at hand** (`head`, `is_shallow`): HEAD's commit, or why it names
none — none yet, HEAD being a branch before its first commit (`Head.unborn`),
or git cannot read it here (`Head.problem`): history that exists and was not
read is never history that does not exist (COR-052 point 6) — and whether this
clone's history is cut short. Only a reader knows how much history it needs,
so the backbone says the clone is shallow and the reader judges whether that
stops it.

Reading is forgiving (COR-048 point 4): a configuration that does not parse, or
a value that is not a branch name, reads as the default; the value is kept in
`DefaultBranch.warning` for a reading command to print, and `pkit validate`
reports the file. Git is asked, never written to, and a git that cannot run is
an answer without commits — for HEAD, and for a branch, one that says so — never
an exception. Where git cannot run, or cannot list a branch's references here —
no repository, one it refuses, or a reference naming a missing object — and
nothing else answers, the problem of the default branch, and of a branch
`resolve_branch` resolves, says that in plain words, with git's own reason, in
place of the fixes. A base named for a run keeps its own refusal (`_named`).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from project_kit.project_config import PROJECT_CONFIG_RELPATH, read_config

if TYPE_CHECKING:
    from project_kit.config_at_commit import KeyAtCommit

#: The configuration block and key the default branch is declared under (point 1).
BLOCK = "repository"
KEY = "default-branch"
DOTTED_KEY = f"{BLOCK}.{KEY}"

#: The name read when none is declared (point 1).
DEFAULT_NAME = "main"

#: Git's default name for the remote a clone was made from — where a branch
#: without an upstream is looked for (point 2).
REMOTE = "origin"

#: The environment variable a pipeline sets once to name every comparison's base (point 3).
CHECK_BASE_ENV = "PKIT_CHECK_BASE"

#: The environment variable a pipeline sets beside it to name the change's own head, where
#: it checks out a merge of the change with its base (COR-062 point 4; ADR-068 point 6).
#: Only the friction change check reads it (`friction_check.own_head`); no base reads it.
CHECK_HEAD_ENV = "PKIT_CHECK_HEAD"

#: A branch name as git accepts one (`git check-ref-format --branch`) and as the
#: declaration takes it: not an option, not `HEAD` or `@`, no component opening
#: with `.` or closing with `.lock`, no `..`, `@{`, `//`, control character,
#: whitespace or any of `~^:?*[\`, not ending with `/` or `.` — and not a
#: remote-tracking or full reference (`origin/main`, `refs/heads/main`), which
#: name a reference rather than the branch. The configuration schema's pattern
#: for the key is the same.
BRANCH_NAME = re.compile(
    r"^(?![-/.])(?!origin/)(?!refs/)(?!HEAD$)(?!@$)(?!.*\.\.)(?!.*@\{)(?!.*//)"
    r"(?!.*/\.)(?!.*\.lock(?:/|$))(?!.*[/.]$)[^\x00-\x20\x7f~^:?*\[\\]+$"
)

#: Where a default branch's name came from.
DECLARED = "configuration"
DEFAULTED = "default"

#: Where a comparison's base came from.
OPTION = "option"
ENVIRONMENT = "environment"
DEFAULT_BRANCH = "default-branch"

#: Which reference a branch was read from (point 2).
RESOLVED_REMOTE = "remote"
RESOLVED_LOCAL = "local"


def is_branch_name(value: object) -> bool:
    """Whether `value` is a branch name the declaration takes (`BRANCH_NAME`)."""
    return isinstance(value, str) and BRANCH_NAME.fullmatch(value) is not None


@dataclass(frozen=True)
class Resolved:
    """A branch name resolved to a commit (point 2), or why it is not (point 4).

    `ref` is the reference read — `<remote>/<name>`, or `<name>` for the local
    branch — and `resolved` which of the two it is; both `None`, with the
    `problem`, when neither names a commit. `unborn` when the branch has no
    commit yet: no remote, and HEAD is that branch before its first commit."""

    name: str
    ref: str | None
    commit: str | None
    resolved: str | None
    problem: str | None
    unborn: bool = False


@dataclass(frozen=True)
class DefaultBranch:
    """The default branch as declared and resolved (points 1, 2 and 4)."""

    name: str
    source: str  # DECLARED or DEFAULTED
    ref: str | None
    commit: str | None
    resolved: str | None  # RESOLVED_REMOTE or RESOLVED_LOCAL; `None` when nothing resolves
    problem: str | None  # why it names no commit here, with the fixes
    warning: str | None = None  # a declared value read as the default, and why
    unborn: bool = False  # no commit yet: no remote, HEAD on it before its first commit

    @property
    def warnings(self) -> list[str]:
        """What a reader of the default branch prints on standard error: a declaration
        read as the default (COR-048 point 4), and — since a local branch can lag the
        shared one or carry work nobody pushed (point 2) — a branch read from the local
        branch."""
        said: list[str] = [self.warning] if self.warning else []
        if self.resolved == RESOLVED_LOCAL:
            said.append(_local(f"the default branch {self.name!r}", self.name))
        return said

    def as_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "source": self.source,
            "ref": self.ref,
            "commit": self.commit,
            "resolved": self.resolved,
            "problem": self.problem,
            "unborn": self.unborn,
        }


@dataclass(frozen=True)
class Base:
    """What a comparison against settled state compares with (points 3 and 4).

    `ref` is the reference read — as named, or as the branch resolved — or the
    name when nothing resolves. `tip` is the commit `ref` names; `fork` the
    merge-base of the tip and HEAD, where HEAD left the base; `outdated`
    whether the tip moved on since (it is not an ancestor of HEAD);
    `resolved` which reference a branch was read from — `None` for a revision
    read as named. `problem` is the first reason no comparison can be made — a head
    named instead of HEAD that names no commit here, the base names no commit, HEAD
    names none yet, or the two share no history — and `None` when one can; the
    fields after the first missing one are then `None`, and with a head that names
    none, every field but `ref` and `source`.
    """

    ref: str
    source: str  # OPTION, ENVIRONMENT or DEFAULT_BRANCH
    tip: str | None
    fork: str | None
    outdated: bool | None
    resolved: str | None
    problem: str | None

    @property
    def warning(self) -> str | None:
        """What a reader of a named base says of it, on standard error: a base read from
        the local branch, which can lag the shared one (point 2)."""
        if self.resolved != RESOLVED_LOCAL:
            return None
        return _local(f"the base {self.ref!r}", self.ref)

    def as_json(self) -> dict[str, Any]:
        return {
            "ref": self.ref,
            "source": self.source,
            "tip": self.tip,
            "fork": self.fork,
            "outdated": self.outdated,
            "resolved": self.resolved,
            "problem": self.problem,
        }


@dataclass(frozen=True)
class Head:
    """HEAD at hand (`head`): its commit, or why it names none — `unborn` when HEAD
    is a branch before its first commit, so there is no history yet; else `problem`,
    why git cannot read it here, so there is history this clone did not read
    (COR-052 point 6)."""

    commit: str | None
    unborn: bool
    problem: str | None

    def as_json(self) -> dict[str, Any]:
        return {"commit": self.commit, "unborn": self.unborn, "problem": self.problem}


@dataclass(frozen=True)
class Settled:
    """One reading of settled state (point 5): the default branch, and the base a
    comparison reads — read together (`settled`), so the default branch is resolved
    once for both, and for what a reader says of them — and HEAD, whose history a
    reader of the reading may need to know exists."""

    default_branch: DefaultBranch
    base: Base
    head: Head

    @property
    def warnings(self) -> list[str]:
        """What a reader of settled state prints on standard error: a declaration read as
        the default (COR-048 point 4), and — since a local branch can lag the shared one
        or carry work nobody pushed (point 2) — a base read from the local branch: the
        default branch when no base is named, else the named one."""
        branch, found = self.default_branch, self.base
        if found.source == DEFAULT_BRANCH:
            return branch.warnings
        said: list[str] = [branch.warning] if branch.warning else []
        if found.warning is not None:
            said.append(found.warning)
        return said

    def as_json(self) -> dict[str, Any]:
        """`pkit repository base`'s document: `default_branch` as `resolve` answers it
        for a standing value, `base` as `base` answers it for HEAD or the head a
        reader names, and `head` as `head` answers it."""
        return {
            "schema_version": SCHEMA_VERSION,
            "default_branch": self.default_branch.as_json(),
            "base": self.base.as_json(),
            "head": self.head.as_json(),
        }


# --- the declaration (point 1) ---------------------------------------------------------------


def declared(target_root: Path) -> tuple[str, str, str | None]:
    """The declared name, where it came from, and — for a value read as the
    default — why: `(name, source, warning)`, forgivingly (COR-048 point 4)."""
    block = read_config(target_root).get(BLOCK)
    value: Any = cast(Mapping[str, Any], block).get(KEY) if isinstance(block, Mapping) else None
    if value is None:
        return DEFAULT_NAME, DEFAULTED, None
    if is_branch_name(value):
        return value, DECLARED, None
    return (
        DEFAULT_NAME,
        DEFAULTED,
        f"{DOTTED_KEY} {value!r} is not a branch name; read as {DEFAULT_NAME!r} — "
        f"`pkit validate` fails on it",
    )


# --- the resolution (points 2 and 4) --------------------------------------------------------


def resolve(target_root: Path, *, standing: bool = False) -> DefaultBranch:
    """The default branch: declared, then resolved as point 2 orders it.

    `standing` asks for it as a reader that no base reaches reads it — a data
    point's filler, or a command that allocates past it and takes no base of its
    own, such as `pkit new decision` (COR-054 point 3) — so a problem names the
    fetch and the declaration as its fixes, and never a base."""
    declaration = declared(target_root)
    refs = _branch_refs(target_root, declaration[0])
    return _default_branch(target_root, declaration, refs, standing=standing)


@dataclass(frozen=True)
class Shared:
    """A branch as a remote holds it: the remote, the branch's name there, and the full
    remote-tracking reference this clone keeps of it."""

    remote: str
    branch: str
    tracking: str


def shared(target_root: Path, name: str) -> Shared | None:
    """Where the shared branch that `name` resolves to is fetched from, in the order
    `resolve` reads it: the local branch's upstream, else `origin`'s branch of that name.
    None where no remote holds one, so there is nothing to fetch."""
    form = "%(upstream)%09%(upstream:remotename)%09%(upstream:remoteref)"
    listed = _git(target_root, "for-each-ref", f"--format={form}", f"refs/heads/{name}")
    lines = listed.stdout.splitlines() if listed is not None and listed.returncode == 0 else []
    for line in lines:
        tracking, remote, ref = [*line.split("\t"), "", ""][:3]
        if tracking.startswith("refs/remotes/") and remote and ref.startswith("refs/heads/"):
            return Shared(remote, ref.removeprefix("refs/heads/"), tracking)
    if _has_remote(target_root, REMOTE):
        return Shared(REMOTE, name, f"refs/remotes/{REMOTE}/{name}")
    return None


def _default_branch(
    target_root: Path,
    declaration: tuple[str, str, str | None],
    refs: _BranchRefs,
    *,
    standing: bool,
) -> DefaultBranch:
    """`resolve` from the declaration and one listing of the branch's references."""
    name, source, warning = declaration
    found = _resolve_listed(
        target_root, refs, f"the default branch {name!r}", comparison=not standing
    )
    return DefaultBranch(
        name,
        source,
        found.ref,
        found.commit,
        found.resolved,
        found.problem,
        warning,
        found.unborn,
    )


def resolve_strict(target_root: Path) -> DefaultBranch:
    """The default branch in the stricter mode (point 5, refinement per COR-078), for
    a reader that must not rest on a branch nobody reviewed, such as the cleanup's
    reading of the standing consents (ADR-121 point 8).

    It resolves as `resolve` does, a standing value's reading, but never answers with
    the local branch: where only that names a commit, the answer carries none and says
    why. It answers only where the configuration at the resolved tip declares the same
    branch, an absent declaration declaring `main`, and where the clone holds the
    remote's own record of its default branch (`refs/remotes/<remote>/HEAD`), that
    record names it too. Otherwise the problem names which source named which branch,
    and, for the remote's record, the command that reads it again."""
    branch = resolve(target_root, standing=True)
    if branch.commit is None or branch.ref is None:
        return branch
    if branch.resolved == RESOLVED_LOCAL:
        return _strictly_refused(
            branch,
            f"the default branch {branch.name!r} resolves only to the local branch, which "
            "carries what nobody reviewed: the strict reading reads only the shared remote's "
            "branch",
        )
    at_tip = declared_at(target_root, branch.commit)
    if at_tip != branch.name:
        return _strictly_refused(
            branch,
            f"the working tree's configuration names {branch.name!r} as the default branch, "
            f"but the configuration at {branch.ref} ({branch.commit[:_SHORT]}) names "
            f"{at_tip!r}",
        )
    remote = _remote_of(target_root, branch.ref, branch.name)
    recorded = remote_head(target_root, remote) if remote is not None else None
    if recorded is not None and recorded != branch.name:
        return _strictly_refused(
            branch,
            f"the configuration names {branch.name!r} as the default branch, but this clone's "
            f"record of the remote's default branch, refs/remotes/{remote}/HEAD, names "
            f"{recorded!r}; that record may be stale from before the remote's default branch "
            f"was renamed — `git remote set-head {remote} --auto` reads it again",
        )
    return branch


def resolve_reviewed(target_root: Path) -> DefaultBranch:
    """The default branch for the delegation reading (ADR-126 point 2): the strict mode's
    answer (`resolve_strict`) where the repository has a remote, whatever its name.

    Without one, the local branch, only where the configuration at that branch's tip
    declares it, or declares none and it is the default name. A value there that is no
    branch name declares neither, so it is refused."""
    if _has_any_remote(target_root):
        return resolve_strict(target_root)
    branch = resolve(target_root, standing=True)
    if branch.commit is None:
        return branch
    at_tip = _declaration_at(target_root, branch.commit)
    if at_tip.warning is not None:
        return _strictly_refused(branch, at_tip.warning)
    if at_tip.value != branch.name:
        return _strictly_refused(
            branch,
            f"the working tree's configuration names {branch.name!r} as the default branch, "
            f"but the configuration at its tip ({branch.commit[:_SHORT]}) names "
            f"{str(at_tip.value)!r}",
        )
    return branch


def _strictly_refused(branch: DefaultBranch, problem: str) -> DefaultBranch:
    """`branch` with no commit, refused by the strict reading for `problem`."""
    return DefaultBranch(branch.name, branch.source, None, None, None, problem, branch.warning)


def declared_at(target_root: Path, commit: str) -> str:
    """The default branch the configuration at `commit` declares: its
    `repository.default-branch`, or `main` where it declares none or a value that is no
    branch name, as a reading reads it (COR-048 point 4)."""
    return str(_declaration_at(target_root, commit).value)


def _declaration_at(target_root: Path, commit: str) -> KeyAtCommit:
    """The declaration as the configuration at `commit` holds it, with why a value there
    was read as the default."""
    from project_kit.config_at_commit import key_at
    from project_kit.friction_git import CommitTree

    with CommitTree(target_root, commit) as tree:
        return key_at(
            target_root,
            tree,
            DOTTED_KEY,
            default=DEFAULT_NAME,
            accepts=is_branch_name,
            expected="a branch name",
        )


def remote_head(target_root: Path, remote: str) -> str | None:
    """The branch the clone's record of `remote`'s default branch names
    (`refs/remotes/<remote>/HEAD`), or None where the clone holds no such record."""
    completed = _git(target_root, "symbolic-ref", "--quiet", f"refs/remotes/{remote}/HEAD")
    if completed is None or completed.returncode != 0:
        return None
    full = completed.stdout.strip()
    prefix = f"refs/remotes/{remote}/"
    return full.removeprefix(prefix) if full.startswith(prefix) else None


def _remote_of(target_root: Path, ref: str, name: str) -> str | None:
    """The remote of the remote-tracking reference `ref` (short, `<remote>/<branch>`),
    which resolves the branch `name`."""
    if ref.endswith(f"/{name}"):
        return ref.removesuffix(f"/{name}")
    branch = _without_remote(target_root, ref)
    return ref.removesuffix(f"/{branch}") if branch else None


def resolve_branch(target_root: Path, name: str, *, subject: str | None = None) -> Resolved:
    """The branch `name` resolved (point 2): the remote-tracking reference of its
    upstream, else `origin/<name>`, when it names a commit; else, only when there is
    no such remote, the local branch. Each is looked up by its full reference, so a
    tag or another ref of the same short name never stands in for the branch."""
    return _resolve_listed(target_root, _branch_refs(target_root, name), subject)


def _resolve_listed(
    target_root: Path, refs: _BranchRefs, subject: str | None, *, comparison: bool = True
) -> Resolved:
    """`resolve_branch` from what one listing of the branch's references said. A
    problem names a base as a fix only for a `comparison`."""
    name = refs.name
    what = subject or f"the branch {name!r}"
    upstream = refs.upstream
    tried: list[str] = []
    candidates = ([upstream[0]] if upstream else []) + [refs.tracking]
    for full in dict.fromkeys(candidates):
        short = full.removeprefix("refs/remotes/")
        tried.append(short)
        commit = refs.commits.get(full)
        if commit is not None:
            return Resolved(name, short, commit, RESOLVED_REMOTE, None)
    remote = upstream[1] if upstream else (REMOTE if _has_remote(target_root, REMOTE) else None)
    fixes = _fixes(
        declarable=subject is None or subject.startswith("the default branch"),
        comparison=comparison,
    )
    local = refs.commits.get(refs.local)
    if remote is not None:
        anyway = (
            f"; to compare with it anyway, name `refs/heads/{name}` as the base"
            if comparison
            else ""
        )
        unread = (
            f" The local branch {name!r} is not read while a remote holds the shared one — "
            f"it can lag it or carry work nobody pushed{anyway}."
            if local is not None
            else ""
        )
        return Resolved(
            name,
            None,
            None,
            None,
            f"{what} resolves to no commit here: {_either(tried)} names none — "
            f"{_any_of([f'fetch it (`git fetch {remote} {name}`)', *fixes])}.{unread}",
        )
    if local is not None:
        return Resolved(name, name, local, RESOLVED_LOCAL, None)
    if _unborn(target_root, name):
        return Resolved(
            name, None, None, None, f"{what} has no commit yet: commit first.", unborn=True
        )
    if refs.unread is not None:
        # Git could not list the references — no git, no repository it can read, or a
        # damaged reference — so git's reason, in plain words, stands for the fixes.
        return Resolved(name, None, None, None, f"{what} cannot be read: {refs.unread}.")
    return Resolved(
        name,
        None,
        None,
        None,
        f"{what} resolves to no commit here: there is no remote and no local branch "
        f"{name!r} — {_any_of(fixes)}.",
    )


def _either(refs: list[str]) -> str:
    quoted = [repr(ref) for ref in refs]
    return quoted[0] if len(quoted) == 1 else f"neither {quoted[0]} nor {quoted[1]}"


def _any_of(fixes: list[str]) -> str:
    return fixes[0] if len(fixes) == 1 else f"{', '.join(fixes[:-1])}, or {fixes[-1]}"


def _fixes(*, declarable: bool, comparison: bool = True) -> list[str]:
    """What else fixes a branch that resolves nowhere: the default branch can be
    declared, and a comparison — never a standing value — can name another base."""
    declare = f"declare the right one (`{DOTTED_KEY}` in {PROJECT_CONFIG_RELPATH.as_posix()})"
    name = f"name {'a' if declarable else 'another'} base with --base or {CHECK_BASE_ENV}"
    fixes = [declare] if declarable else []
    return [*fixes, name] if comparison else fixes


# --- the base of a comparison (point 3) ------------------------------------------------------


def base(target_root: Path, explicit: str | None = None, *, head_rev: str = "HEAD") -> Base:
    """The base a comparison against settled state compares HEAD with (point 3) — or
    `head_rev`, a commit a reader names instead (the change check's `--head`):
    `explicit`, else `$PKIT_CHECK_BASE`, else the default branch — its commit, the
    fork and whether it moved on, or the problem that stops a comparison."""
    return _base(target_root, explicit, None, head_rev)


def _base(
    target_root: Path, explicit: str | None, branch: DefaultBranch | None, head_rev: str = "HEAD"
) -> Base:
    """`base`, reading the default branch from `branch` when the caller resolved it
    already — so one run resolves it once — and resolving it only when it is the base.
    A named head that names no commit here stops it first, so nothing is resolved."""
    named, source = _base_named(explicit)
    unheld = None if head_rev == "HEAD" else _unheld_head(target_root, head_rev)
    if unheld is not None:
        if named is None:
            named = branch.name if branch is not None else declared(target_root)[0]
        return _refused(named, source, unheld)
    if named is not None:
        return _named(target_root, named, source, head_rev)
    branch = resolve(target_root) if branch is None else branch
    if branch.ref is None or branch.commit is None:
        return Base(branch.name, DEFAULT_BRANCH, None, None, None, None, branch.problem)
    return _compared(
        target_root, branch.ref, DEFAULT_BRANCH, branch.commit, branch.resolved, head_rev
    )


def _base_named(explicit: str | None) -> tuple[str | None, str]:
    """The base a run names and where it came from: `explicit`, else
    `$PKIT_CHECK_BASE` when set to a value, else none — the default branch."""
    if explicit is not None:
        return explicit, OPTION
    from_environment = os.environ.get(CHECK_BASE_ENV)
    if from_environment:
        return from_environment, ENVIRONMENT
    return None, DEFAULT_BRANCH


def _unheld_head(target_root: Path, head_rev: str) -> str | None:
    """Why the head a reader names instead of HEAD names no commit here, naming it
    and the fix, or `None` when it names one."""
    if not head_rev or head_rev.startswith("-"):
        return f"the head {head_rev!r} is not a revision name."
    if commit_of(target_root, head_rev) is not None:
        return None
    return (
        f"the head {head_rev!r} does not resolve to a commit in this repository: fetch it "
        f"(e.g. `{_fetch_hint(target_root, head_rev)}`), or name another with --head."
    )


def _named(target_root: Path, ref: str, source: str, head_rev: str = "HEAD") -> Base:
    """A base named for one run: a remote-tracking reference as named; a branch name
    resolved as the default branch is (point 2); any other revision as named."""
    if not ref or ref.startswith("-"):
        return _refused(ref, source, f"the base {ref!r} is not a revision name.")
    tracking = commit_of(target_root, f"refs/remotes/{ref}")
    if tracking is not None:
        return _compared(target_root, ref, source, tracking, RESOLVED_REMOTE, head_rev)
    refs = _branch_refs(target_root, ref) if is_branch_name(ref) else None
    if refs is not None and refs.known:
        found = _resolve_listed(target_root, refs, f"the base {ref!r}")
        if found.ref is None or found.commit is None:
            return _refused(ref, source, found.problem or f"the base {ref!r} resolves nowhere.")
        return _compared(target_root, found.ref, source, found.commit, found.resolved, head_rev)
    tip = commit_of(target_root, ref)
    if tip is None:
        return _refused(
            ref,
            source,
            f"the base {ref!r} does not resolve to a commit in this repository: fetch it "
            f"(e.g. `{_fetch_hint(target_root, ref)}`), or name another with --base or "
            f"{CHECK_BASE_ENV}.",
        )
    return _compared(target_root, ref, source, tip, None, head_rev)


def branch_named(target_root: Path, ref: str) -> str | None:
    """The branch a base named for a run names, or `None` where it names none, such as a
    commit, a tag, `origin/HEAD` or `origin/main~0`. A remote's copy counts by its branch's
    name, so `origin/main` and `refs/remotes/origin/main` name `main`. What is left of a
    name counts only as a branch name (`is_branch_name`), so a doubt gives `None`. It is
    read from the name as given and resolves no branch, so a reader that must tell a
    branch by its name alone asks here (ADR-081 point 3)."""
    name = _branch_part(target_root, ref)
    return name if is_branch_name(name) else None


def _branch_part(target_root: Path, ref: str) -> str | None:
    """What is left of a base's name once its reference's prefix or its remote is taken off."""
    if ref.startswith("refs/heads/"):
        return ref.removeprefix("refs/heads/")
    tracking = ref.removeprefix("refs/remotes/")
    if tracking != ref or commit_of(target_root, f"refs/remotes/{ref}") is not None:
        return _without_remote(target_root, tracking)
    return ref if is_branch_name(ref) and _branch_refs(target_root, ref).known else None


def _without_remote(target_root: Path, tracking: str) -> str | None:
    """A remote-tracking name without its remote, which may hold a slash of its own, or
    `None` where no remote git lists holds it, so where the branch's name starts is unknown."""
    listed = _git(target_root, "remote")
    remotes = listed.stdout.split() if listed is not None and listed.returncode == 0 else []
    for remote in sorted(remotes, key=len, reverse=True):
        if tracking.startswith(f"{remote}/"):
            return tracking.removeprefix(f"{remote}/")
    return None


def _compared(
    target_root: Path, ref: str, source: str, tip: str, resolved: str | None, head_rev: str = "HEAD"
) -> Base:
    """Where HEAD — or the `head_rev` a reader names — left `tip` and whether it moved on
    since, or why not. The merge-base is asked of the head by name; only when git finds
    none is the head looked at, to tell a branch with no commit yet from one that shares
    no history with the base."""
    found = _git(target_root, "merge-base", tip, head_rev)
    fork = found.stdout.strip() if found is not None and found.returncode == 0 else ""
    if not fork and commit_of(target_root, head_rev) is None:
        return Base(
            ref,
            source,
            tip,
            None,
            None,
            resolved,
            "HEAD names no commit yet; a branch is compared with its base, so commit first."
            if head_rev == "HEAD"
            else f"the head {head_rev!r} names no commit of this repository.",
        )
    if not fork:
        return Base(
            ref,
            source,
            tip,
            None,
            None,
            resolved,
            f"{head_rev} and the base {ref!r} share no history to compare; in a shallow clone, "
            f"fetch the history back to where the branch left the base (e.g. `git fetch "
            f"--unshallow`).",
        )
    return Base(ref, source, tip, fork, fork != tip, resolved, None)


def _refused(ref: str, source: str, problem: str) -> Base:
    return Base(ref, source, None, None, None, None, problem)


# --- what a reader says ----------------------------------------------------------------------


def warnings(target_root: Path, explicit: str | None = None) -> list[str]:
    """What a reader of settled state prints on standard error (`Settled.warnings`)."""
    return settled(target_root, explicit).warnings


def _local(what: str, name: str) -> str:
    return (
        f"{what} is read from the local branch {name!r}: this repository has no remote to "
        f"read the shared one from, and a local branch can lag it or carry work nobody "
        f"pushed (COR-054 point 2)"
    )


# --- the reading command (point 5) -----------------------------------------------------------

#: The version of the reading's document (`Settled.as_json`). It rises only when one
#: of the document's own keys, or a value of one of its sets, goes, a break the
#: changeset declares at `major`; never for a key or a value added. No key or value
#: comes to mean anything else, in place or by coming back (ADR-097 points 4 and 5).
SCHEMA_VERSION = 1


def settled(
    target_root: Path, explicit: str | None = None, *, head_rev: str = "HEAD", strict: bool = False
) -> Settled:
    """The reading (point 5): the default branch, resolved once, and the base a
    comparison reads — `explicit`, else `$PKIT_CHECK_BASE`, else that same
    resolution of the default branch — and HEAD. A reader that compares another
    commit than HEAD names it as `head_rev` (the change check's `--head`, the
    reading's `--head`): the base's fork is taken against it, and `head` stays HEAD
    at hand; a head that names no commit here is the base's problem.

    The default branch is read as a standing value reads it: a data point's filler
    reads it here, and no base reaches a filler (COR-054 point 3), so its problem
    names the fetch and the declaration. As the base it keeps a comparison's fixes,
    which name a base too.

    `strict` reads the default branch in the stricter mode (`resolve_strict`), and
    takes the base from that reading where no base is named."""
    if strict:
        branch = resolve_strict(target_root)
        return Settled(branch, _base(target_root, explicit, branch, head_rev), head(target_root))
    declaration = declared(target_root)
    refs = _branch_refs(target_root, declaration[0])
    branch = _default_branch(target_root, declaration, refs, standing=True)
    compared = (
        branch
        if branch.commit is not None
        else _default_branch(target_root, declaration, refs, standing=False)
    )
    return Settled(branch, _base(target_root, explicit, compared, head_rev), head(target_root))


def render_json(document: Mapping[str, Any]) -> str:
    """The reading's document as stable JSON: keys sorted, the same bytes for the same state."""
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


#: How many characters of a commit the human view shows.
_SHORT = 12

#: Where a base came from, in the human view.
_BASE_SOURCES = {
    OPTION: "--base",
    ENVIRONMENT: f"${CHECK_BASE_ENV}",
    DEFAULT_BRANCH: "the default branch",
}


def render_human(document: Mapping[str, Any], *, head_rev: str = "HEAD") -> str:
    """Two lines for the reading's document: the default branch, and the base, saying
    where HEAD — or the head `head_rev` a reader named — left it."""
    branch = document["default_branch"]
    if branch["commit"]:
        resolved = f"{branch['ref']} at {branch['commit'][:_SHORT]} ({branch['resolved']})"
    else:
        resolved = f"no commit — {branch['problem']}"
    lines = [f"Default branch: {branch['name']} ({branch['source']}) → {resolved}"]
    found = document["base"]
    line = f"Base: {found['ref']} ({_BASE_SOURCES.get(found['source'], found['source'])})"
    if found["problem"] is not None:
        line += f" — {found['problem']}"
    else:
        line += f" at {found['tip'][:_SHORT]}; {head_rev} left it at {found['fork'][:_SHORT]}"
        if found["outdated"]:
            line += " (it moved on since)"
    lines.append(line)
    return "\n".join(lines) + "\n"


# --- git ------------------------------------------------------------------------------------


def commit_of(target_root: Path, name: str) -> str | None:
    """The commit `name` resolves to, or `None` — for a name that is none, or a git
    that cannot answer."""
    if not name or name.startswith("-"):
        return None
    completed = _git(target_root, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
    if completed is None or completed.returncode != 0:
        return None
    return completed.stdout.strip() or None


@dataclass(frozen=True)
class _BranchRefs:
    """What this repository holds of the branch `name`: the commit each of its
    references names — the local branch, `origin/<name>` and the local branch's
    upstream, those that name one — and that upstream, in full, with its remote
    (`None` when it tracks none, or tracks a local branch). `unread` says why git
    could not list them, in plain words (`None` when it listed them)."""

    name: str
    commits: Mapping[str, str]
    upstream: tuple[str, str] | None
    unread: str | None = None

    @property
    def local(self) -> str:
        return f"refs/heads/{self.name}"

    @property
    def tracking(self) -> str:
        return f"refs/remotes/{REMOTE}/{self.name}"

    @property
    def known(self) -> bool:
        """Whether this repository knows a branch `name`: locally, or on `origin`."""
        return self.local in self.commits or self.tracking in self.commits


#: One line of `_branch_refs`' listing: a reference, the object it names and that
#: object's type, and — for a local branch — its upstream and the upstream's remote.
_LISTING = "%(refname)%09%(objectname)%09%(objecttype)%09%(upstream)%09%(upstream:remotename)"


def _branch_refs(target_root: Path, name: str) -> _BranchRefs:
    """The branch `name`'s references, read in one `git for-each-ref`: the local branch
    and `origin/<name>`, each by its full name. An upstream that is neither — a remote
    not called `origin`, or a branch of another name — is looked up on its own, and so
    is a reference that names something other than a commit, which `commit_of` peels as
    it peels every name; neither is the common case."""
    local, tracking = f"refs/heads/{name}", f"refs/remotes/{REMOTE}/{name}"
    completed = _git(target_root, "for-each-ref", f"--format={_LISTING}", local, tracking)
    listed = completed.stdout if completed is not None and completed.returncode == 0 else ""
    unread = _unlisted(completed)
    commits: dict[str, str] = {}
    upstream: tuple[str, str] | None = None
    for line in listed.splitlines():
        refname, objectname, objecttype, full, remote = [*line.split("\t"), "", "", "", ""][:5]
        if refname not in (local, tracking):  # a pattern matches the references beneath it too
            continue
        commit = objectname if objecttype == "commit" else commit_of(target_root, refname)
        if commit:
            commits[refname] = commit
        if refname == local and full.startswith("refs/remotes/") and remote:
            upstream = (full, remote)
    if upstream is not None and upstream[0] not in (local, tracking):
        commit = commit_of(target_root, upstream[0])
        if commit is not None:
            commits[upstream[0]] = commit
    return _BranchRefs(name, commits, upstream, unread)


def _unlisted(completed: subprocess.CompletedProcess[str] | None) -> str | None:
    """Why a listing of references failed, in plain words, or `None` when it ran. A
    listing fails where git cannot run, or cannot read the references here: no
    repository, one it refuses, or a reference naming a missing object. One that
    matches nothing still succeeds. Git's own line says which, since its messages are
    translated and never parsed here."""
    if completed is None:
        return "git could not be run here"
    if completed.returncode == 0:
        return None
    said = [line.strip() for line in completed.stderr.splitlines() if line.strip()]
    detail = said[0] if said else f"exit status {completed.returncode}"
    return f"git cannot read the branches here (git says: {detail})"


def head(target_root: Path) -> Head:
    """HEAD at hand: its commit; else none yet, when HEAD names no object — a branch
    before its first commit; else why git cannot read it — HEAD names an object git
    cannot read as a commit, or git cannot answer at all (a repository it refuses or
    cannot open, none, no git)."""
    commit = commit_of(target_root, "HEAD")
    if commit is not None:
        return Head(commit, False, None)
    named = _git(target_root, "rev-parse", "--verify", "--quiet", "HEAD")
    if named is None:
        return Head(None, False, "git cannot read HEAD here: git could not be run")
    object_name = named.stdout.strip()
    if named.returncode == 1 and not object_name:
        return Head(None, True, None)
    if named.returncode == 0 and object_name:
        return Head(
            None,
            False,
            f"HEAD names {object_name[:_SHORT]}, which git cannot read as a commit here",
        )
    said = [line.strip() for line in named.stderr.splitlines() if line.strip()]
    detail = said[0] if said else f"exit status {named.returncode}"
    return Head(None, False, f"git cannot read HEAD here: {detail}")


def is_shallow(target_root: Path) -> bool:
    """Whether this clone's history is cut short — a shallow clone. A git that
    cannot answer reads as not shallow: nothing is said that git did not say."""
    completed = _git(target_root, "rev-parse", "--is-shallow-repository")
    if completed is None or completed.returncode != 0:
        return False
    return completed.stdout.strip() == "true"


def _has_remote(target_root: Path, remote: str) -> bool:
    completed = _git(target_root, "remote", "get-url", remote)
    return completed is not None and completed.returncode == 0


def _has_any_remote(target_root: Path) -> bool:
    """Whether the repository names a remote; a git that cannot say reads as one, since a
    reader then rests on nothing nobody reviewed."""
    completed = _git(target_root, "remote")
    return completed is None or completed.returncode != 0 or bool(completed.stdout.strip())


def _unborn(target_root: Path, name: str) -> bool:
    """Whether HEAD is the branch `name`, before its first commit — never a branch
    whose commit git cannot read (`head`)."""
    completed = _git(target_root, "symbolic-ref", "--quiet", "HEAD")
    on_it = completed is not None and completed.stdout.strip() == f"refs/heads/{name}"
    return on_it and head(target_root).unborn


def _fetch_hint(target_root: Path, ref: str) -> str:
    """The fetch that brings `ref` here: from the remote it names, or from `origin`."""
    remote, slash, branch = ref.partition("/")
    if slash and branch and _has_remote(target_root, remote):
        return f"git fetch {remote} {branch}"
    return f"git fetch {REMOTE} {ref}" if is_branch_name(ref) else f"git fetch {REMOTE}"


def _git(target_root: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args], cwd=target_root, capture_output=True, text=True, check=False
        )
    except OSError:
        return None
