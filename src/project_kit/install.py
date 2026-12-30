"""Install helpers for `pkit init`, `pkit sync` and `pkit upgrade`.

The Python port of `cmd_init` from `.pkit/cli/pkit`. Behaviour preserved
exactly: same target-root resolution, same area iteration order, same
adapter-side mechanics, same .claude/settings.json backup-then-merge
flow. `--dry-run` support per COR-004.
"""

from __future__ import annotations

import atexit
import os
import shlex
import shutil
import stat
import subprocess
import sysconfig
from collections.abc import Iterable, Mapping, Sequence
from contextlib import ExitStack, nullcontext
from dataclasses import dataclass
from enum import StrEnum
from importlib.resources import as_file, files
from pathlib import Path, PurePath
from typing import Any

import click

from project_kit import agents_pkit, project_config, session_guard, treecopy, workspace
from project_kit.lifecycle_ownership import OWNERSHIP_MODULE
from project_kit.router import (
    DISTRIBUTION_GIT_URL,
    can_exec_source_dispatcher,
    dispatcher_repair,
    is_route_bypassed,
    is_routed_child,
    is_source_checkout,
    looks_like_pkit_install,
    pin_file_path,
    source_dispatcher,
    source_dispatcher_missing,
    write_version_pin,
)

# Settings-file template seeded into adopter projects when no
# project-side overrides exist. Matches the bash dispatcher's heredoc.
EMPTY_PROJECT_SETTINGS_JSON = """\
{
  "permissions": {
    "allow": [],
    "deny": []
  }
}
"""


# Seeded into `.pkit/agents/project/overlay.yaml` where it is missing: by first
# install, by a version transition (`seed_missing_paths`), and by `pkit agents
# reconcile --write`, which repairs a deleted one (ADR-065 point 11). Safe
# defaults so deploy-agents.sh succeeds out of the box; adopters tailor the
# paths to their actual layout.
AGENTS_OVERLAY_SEED = """\
# Adopter overlay for kit-shipped agents (per COR-013).
#
# Each top-level key is a *category* — a named bucket of adopter-specific
# paths. Kit-shipped agents reference these categories via `<name>`
# placeholders in their frontmatter and body. The deploy-agents primitive
# resolves each placeholder with the values listed here at deploy time.
#
# Customise this file for your project's actual file paths. The defaults
# below assume a generic repo layout — change them to the docs your team
# actually uses.

workflow-docs:
  - README.md

project-root-docs:
  - README.md

# Architecture documentation roots (per COR-024). The architect agent
# reads these; populate with the docs your team treats as architectural.
# Conventional default points at docs/architecture/ when that tree exists.
architecture-docs:
  - README.md

# ADR records location (per COR-024 + COR-025). The architect agent owns
# this directory; `pkit new decision adr <slug>` stamps records here. The
# directory is not created on install — author your first ADR via the
# command, which prompts you to create the directory first.
adr-records:
  - docs/architecture/decisions/

# Process-authoring targets (per ADR-051). The `process-author` agent's write
# authority: your own process-definition files and predicate-script locations,
# at FILE granularity — not whole capability subtrees, and never `package.yaml`
# (the process commands own predicate registration). Ships as an explicit empty
# list, so the agent deploys owning nothing until you nominate paths; an entry
# that resolves into sync-managed content is refused at deploy time.
process-authoring-targets: []

# Per-agent overrides (optional): replace categories for a specific agent,
# and set the model / effort it runs at (absent = inherit from the caller).
# overrides:
#   product-manager:
#     workflow-docs:
#       - docs/roadmap.md
#   critic:
#     model: sonnet        # inherit, an alias (sonnet, opus, haiku, …) or claude-…
#     effort: medium       # inherit, low, medium, high, xhigh or max
"""


# Kit-shipped areas propagated into adopters on `pkit init` and refreshed
# on `pkit sync` (per COR-001). One source of truth — add a new area
# here and both `pkit init` and `pkit sync` pick it up. Order is the
# iteration order at install/sync time.
PROPAGATED_AREAS: tuple[str, ...] = (
    "decisions",
    "skills",
    "cli",
    "adapters",
    "scratchpad",
    "agents",
    "schemas",
    "permissions",
    "rules",
    "process",
    # The lifecycle area carries `ownership.py` — the single implementation of
    # "does sync manage this path?" that adapters' agent resolvers import in the
    # adopter's tree (ADR-051 Decision point 3, realized the ADR-003 way). It
    # must therefore reach adopters, which also lands the area README that the
    # propagated `rules/core.md` already cites for the migration-script contract.
    "lifecycle",
    # Backbone migrations must reach the adopter tree: `pkit upgrade` reads
    # `<target>/.pkit/migrations/backbone/` *after* its propagation step to run
    # pending backbone migrations (ADR-033 §4 — fixes a pre-existing omission
    # where migrations were read from the source kit but never propagated). The
    # step runs before the migration steps in `run_upgrade`, so listing the area
    # here is sufficient for ordering. `capabilities` is deliberately NOT
    # here: capability source is bundled (a distribution medium) but installed
    # on demand, not auto-propagated to every adopter (ADR-033 §3).
    "migrations",
    # The backbone's method rule sets, its loaded set `OPS` among them (ADR-075 point 1):
    # the location rule reads every Markdown file of `.pkit/rule-sets/` as a set the
    # backbone ships. The one area added past the hold below, as its exception names
    # (ADR-065 point 13).
    "rule-sets",
)

# The one core area a project's own area can share a name with today, and the
# file that tells the core one apart (ADR-065 point 13). `lifecycle` first
# shipped in v1.149.0, with `ownership.py` in the same commit, and the core area
# has held that file since. Every other area above but `rule-sets` has shipped
# since v1.134.0. No release adds another core area or a core adapter until #1600
# builds the full check: `tests/test_area_name_clash.py` holds the set of areas
# above, and of the adapters the bundle ships, to today's. `rule-sets` is the one
# exception the hold names (ADR-065 point 13).
LIFECYCLE_AREA = OWNERSHIP_MODULE.parent.name
LIFECYCLE_MARK = OWNERSHIP_MODULE.name


@dataclass(frozen=True)
class InstallContext:
    """Resolved roots for an install run."""

    target_root: Path
    source_kit: Path
    dry_run: bool


def _git_toplevel(cwd: Path) -> Path | None:
    """`git rev-parse --show-toplevel` from `cwd`, resolved; `None` when git is
    unusable *from here* — the binary is absent, or git declines (cwd is not in a
    repository git will vouch for: either a clean "not a repository" or a
    dubious-ownership refusal). A decline falls through to the validated walk-up,
    where broken-vs-dubious is disambiguated per candidate (ADR-001).
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            cwd=cwd,
            check=False,
        )
    except FileNotFoundError:
        return None
    if result.returncode == 0 and result.stdout.strip():
        return Path(result.stdout.strip()).resolve()
    return None


class _GitVerdict(StrEnum):
    """What git says about a structurally-real repository candidate (ADR-001).

    `ACCEPTED` — git vouches for it. `DUBIOUS` — git refuses it on ownership
    grounds (safe.directory). `BROKEN` — git fails on it for any other reason (a
    corrupt `HEAD`, a dangling `gitdir:` pointer, an unreadable config), so no
    `safe.directory` remedy applies. `ABSENT` — no git binary to ask.
    """

    ACCEPTED = "accepted"
    DUBIOUS = "dubious"
    BROKEN = "broken"
    ABSENT = "absent"


# The phrases git prints when it refuses a repository on ownership grounds:
# "detected dubious ownership in repository at ..." (current releases) and
# "unsafe repository ('...' is owned by someone else)" (git 2.35.2, the first
# release with the check). Read under the C locale so a translated message cannot hide it.
_GIT_OWNERSHIP_REFUSAL_MARKERS = ("dubious ownership", "unsafe repository")
_GIT_FATAL_EXIT = 128


def _git_verdict(candidate: Path) -> _GitVerdict:
    """Ask git whether it will vouch for `candidate` as a work tree, and if not,
    why (ADR-001; issue #914).

    Callers reach this only for a candidate that already passed the
    subprocess-free structural check (`_looks_like_git_repo`), so a failure here
    is a real-looking repository git will not open. Git exits 128 for both an
    ownership refusal and a broken repository, so exit status alone cannot tell
    them apart; the diagnosis reads git's message, pinned to the C locale.

    The message only chooses the *diagnosis*, never the outcome: `init` refuses a
    `DUBIOUS` and a `BROKEN` candidate alike, so a git release that rewords its
    ownership refusal degrades to a less specific remedy, not to an install in
    the wrong place. The probe never overrides `safe.directory` (no `-c` or
    `GIT_CONFIG*` bypass): a repository git refuses on ownership grounds must not
    have its config read on the operator's behalf.
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(candidate), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            check=False,
            # GIT_CEILING_DIRECTORIES stops git's upward search at the
            # candidate: a `.git` git cannot open must not be answered by an
            # enclosing repository (healthy → a false ACCEPTED; dubious → an
            # ownership remedy naming the wrong path). A valid candidate is
            # always found at the candidate itself, so ACCEPTED is unaffected.
            env={
                **os.environ,
                "LC_ALL": "C",
                "GIT_CEILING_DIRECTORIES": str(candidate.parent),
            },
        )
    except FileNotFoundError:
        return _GitVerdict.ABSENT
    if result.returncode == 0:
        return _GitVerdict.ACCEPTED
    stderr = result.stderr.lower()
    if result.returncode == _GIT_FATAL_EXIT and any(
        marker in stderr for marker in _GIT_OWNERSHIP_REFUSAL_MARKERS
    ):
        return _GitVerdict.DUBIOUS
    return _GitVerdict.BROKEN


def _looks_like_git_repo(git_entry: Path) -> bool:
    """Subprocess-free structural check that a `.git` entry is a *real* repository
    marker, not a broken/vestigial one (ADR-001; issue #787).

    A sibling in spirit to `looks_like_pkit_install`: both let the root walks
    reject a plausible-looking-but-hollow marker without spawning a process, so
    the walk continues past it. Two shapes qualify:

    - a `.git/` **directory** carrying both `objects/` and `refs/` (a real repo);
    - a `.git` **file** whose content is a `gitdir:` pointer (a worktree /
      submodule marker) — the pointer target is not required to exist, matching
      git's own tolerance of a dangling worktree link.

    Anything else — an empty `.git/`, a directory missing `objects/` or `refs/`,
    a file without a `gitdir:` line — is broken/vestigial and fails. Because it
    needs no `git` binary, this is the shared correctness floor that holds even
    when git is absent, preserving project-kit's no-git guarantee.
    """
    if git_entry.is_dir():
        return (git_entry / "objects").is_dir() and (git_entry / "refs").is_dir()
    if git_entry.is_file():
        try:
            content = git_entry.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return False
        if not content.startswith("gitdir:"):
            return False
        return bool(content[len("gitdir:") :].strip())
    return False


@dataclass(frozen=True)
class _RootResolution:
    """Neutral resolution facts shared by `find_target_root` and
    `resolve_init_target` (ADR-001).

    Deliberately carries no init-consent classification: the shared floor must
    not leak init's one-shot policy into the many read-only callers. Each
    projection maps these facts onto its own return contract.
    """

    root: Path | None  # resolved project root, or None if nothing valid was found
    dubious: bool = False  # root is a real repo git refused (dubious ownership)
    broken: bool = False  # root is a real-looking repo git cannot open (not ownership)
    is_pkit_install: bool = False  # resolved via an install-marked .pkit, no valid git


def _resolve_root(cwd: Path) -> _RootResolution:
    """Git-first, then a structurally-validated walk-up — the shared correctness
    floor behind both `find_target_root` and `resolve_init_target` (ADR-001; the
    COR-007 extraction of three near-identical walks).

    Stage 1 — `git rev-parse --show-toplevel` from cwd is authoritative when it
    succeeds. Stage 2 (git absent or declined) — walk up *validating* each
    candidate rather than trusting a bare `.git` on sight (the #787 bug: a
    workspace folder with a broken/vestigial `.git` was resolved as a root):

    - a structurally-real `.git` (per `_looks_like_git_repo`) resolves the root;
      when git is present it arbitrates valid (accepted) vs `dubious` (refused on
      ownership grounds) vs `broken` (git cannot open it for another reason), and
      when absent structure alone is authoritative;
    - an install-marked `.pkit/` with no valid git resolves it as a pkit install;
    - a broken/vestigial `.git` is skipped and the walk continues upward;
    - nothing valid anywhere → `root=None`.
    """
    cwd_resolved = cwd.resolve()

    toplevel = _git_toplevel(cwd)
    if toplevel is not None:
        return _RootResolution(root=toplevel)

    cur = cwd_resolved
    while True:
        if _looks_like_git_repo(cur / ".git"):
            # Structurally a repo. Git, when present, arbitrates whether it is one
            # git will vouch for (valid), one it refuses on ownership grounds
            # (dubious), or one it cannot open at all (broken); with the binary
            # absent, structure is authoritative.
            verdict = _git_verdict(cur)
            if verdict == _GitVerdict.DUBIOUS:
                return _RootResolution(root=cur, dubious=True)
            if verdict == _GitVerdict.BROKEN:
                return _RootResolution(root=cur, broken=True)
            return _RootResolution(root=cur)
        if looks_like_pkit_install(cur / ".pkit"):
            return _RootResolution(root=cur, is_pkit_install=True)
        if cur == cur.parent:
            return _RootResolution(root=None)
        cur = cur.parent


def find_target_root(start: Path | None = None) -> Path | None:
    """Resolve the project root by `git rev-parse --show-toplevel` first, then by
    a structurally-validated walk-up. A thin projection over `_resolve_root` — the
    shared correctness floor (ADR-001).

    Returns the resolved root or `None`: read-only callers (`sync` / `status` /
    `upgrade` / the authoring commands) want a dumb root-or-none answer and must
    not carry init's consent policy. A structurally-real repository git merely
    *refused* (dubious ownership) still resolves — it is a real root git declined
    to confirm, not a broken one. A structurally-real repository git cannot open
    for another reason resolves the same way, as it did before #914 split its
    diagnosis from dubious ownership. A structurally broken/vestigial `.git` no
    longer resolves (the #787 floor fix); an install-marked `.pkit/` still resolves a no-git
    project (#656 — a bare/foreign `.pkit` is skipped).

    Note: the pre-`click` router (`router._enclosing_project`) still matches a
    bare `.git` on existence — it is the stdlib-only, no-subprocess hot path
    (ADR-039) and cannot adopt the `git -C` validation here. Reconciling the three
    resolvers onto one shared structural validator is deferred to the
    monorepo-subproject ADR (ADR-001).
    """
    cwd = start if start is not None else Path.cwd()
    return _resolve_root(cwd).root


class InitTargetReason(StrEnum):
    """Why `resolve_init_target` picked the target it did — the classification
    `pkit init` announces (and guides on) before installing (issues #780, #787).

    A `StrEnum` so each member doubles as its announce token and callers (and
    tests) can compare against the plain string. `GIT_ROOT` is the safe happy path
    (target *is* the current directory); the others each carry a distinct consent
    outcome (the CLI gate maps them): install at a resolved parent behind a
    confirm, refuse-and-guide a dubious repository, or refuse-and-redirect an
    already-adopted ancestor.
    """

    GIT_ROOT = "git-root"  # cwd is itself the git worktree root — install here
    GIT_SUBFOLDER = "git-subfolder"  # cwd is inside a valid worktree, below its root
    DUBIOUS_OWNERSHIP = "dubious-ownership"  # a real repo git refused (safe.directory) — guide
    BROKEN_GIT = "broken-git"  # a real-looking repo git cannot open (not ownership) — guide
    PKIT_INSTALL = "pkit-install"  # an ancestor is an install-marked .pkit — redirect to sync
    NONE = "none"  # no repo and no install-marked ancestor — target is cwd


def resolve_init_target(start: Path | None = None) -> tuple[Path, InitTargetReason]:
    """Resolve where `pkit init` would install, plus *why* — the reason drives the
    announce/confirm/guide gate in the `init` command (issues #780, #787).

    The init-consent projection of `_resolve_root`: same validated resolution as
    `find_target_root`, but classified into the guided outcomes init needs
    (`find_target_root` stays a dumb root-or-none floor — ADR-001).
    Never returns `None`: init runs *before* `.pkit/` exists and must be able to
    offer to install here, so an unresolved walk falls back to CWD (`NONE`).

    - `GIT_ROOT` / `GIT_SUBFOLDER` — cwd is a valid repo root / a subfolder of one
      (target is the repo root; `--here` is refused as a split-brain).
    - `DUBIOUS_OWNERSHIP` — a structurally-real repo git refused (dubious
      ownership); the CLI guides rather than dropping a shadowed `.pkit/`.
    - `BROKEN_GIT` — a structurally-real repo git cannot open for a reason other
      than ownership; the CLI guides to repairing it, not to `safe.directory`.
    - `PKIT_INSTALL` — an already-adopted ancestor; the CLI refuses and redirects
      to `pkit sync` (init is one-shot / one-root per COR-004).
    - `NONE` — target is cwd (a fresh non-git folder).
    """
    cwd = start if start is not None else Path.cwd()
    cwd_resolved = cwd.resolve()
    resolution = _resolve_root(cwd)

    if resolution.root is None:
        return cwd_resolved, InitTargetReason.NONE
    if resolution.dubious:
        return resolution.root, InitTargetReason.DUBIOUS_OWNERSHIP
    if resolution.broken:
        return resolution.root, InitTargetReason.BROKEN_GIT
    if resolution.is_pkit_install:
        return resolution.root, InitTargetReason.PKIT_INSTALL
    if resolution.root == cwd_resolved:
        return resolution.root, InitTargetReason.GIT_ROOT
    return resolution.root, InitTargetReason.GIT_SUBFOLDER


def scan_pkit_installs(cwd: Path, target: Path) -> list[Path]:
    """Directories from `cwd` up to and including `target` whose `.pkit/` is a
    real install (`looks_like_pkit_install`, not bare existence).

    Feeds `pkit init`'s announcement and its off-target-install refusal (issue
    #780): an install found *between* CWD and the resolved target, when the
    target itself has none, means a bare `pkit init` would create a second,
    split-brain install straddling the operator's current directory. Returned
    deepest-first. `target` is an ancestor-or-equal of `cwd` for every
    `resolve_init_target` outcome, so the walk terminates at `target`; a
    defensive filesystem-root guard bounds it regardless.
    """
    cwd_resolved = cwd.resolve()
    target_resolved = target.resolve()
    found: list[Path] = []
    cur = cwd_resolved
    while True:
        if looks_like_pkit_install(cur / ".pkit"):
            found.append(cur)
        if cur == target_resolved or cur == cur.parent:
            break
        cur = cur.parent
    return found


# A real source checkout's `.pkit/` is distinguished from anything else by the
# presence of its `decisions/` subtree — the same discriminator
# `_refuse_if_source_kit_missing` applies. A bare-existence check is not enough:
# the bundled `_kit/` also exists, but checkout-first resolution (ADR-033 §2)
# must return the *checkout* when one is present.
def _looks_like_source_checkout(candidate: Path) -> bool:
    return (candidate / "decisions").is_dir()


# Process-lifetime materialisation of the bundled `_kit/` tree, used only when
# the package is imported from a zipped/zipimport wheel (where `files()` yields
# a path inside the zip that has no on-disk form). `as_file()` extracts it to a
# temp dir whose lifetime is bounded by the `with` block; returning a path from
# inside a closed block would hand callers a deleted directory. We hold the
# context open for the whole process via a module-level `ExitStack` flushed at
# interpreter exit, and cache the materialised path so we extract at most once.
# The common `uv tool` install is unzipped — real files in site-packages — so
# this path is never taken there (see `_bundled_source_kit`).
_BUNDLE_EXITSTACK = ExitStack()
atexit.register(_BUNDLE_EXITSTACK.close)
_materialised_bundle: Path | None = None


def _bundled_source_kit() -> Path:
    """Return the bundled methodology tree at `project_kit/_kit/` (ADR-033).

    For an unzipped install (the `uv tool` case — real files in site-packages),
    `files()` yields a directory that already exists on disk; return it
    directly. For a zipped wheel, materialise the tree once to a
    process-lifetime temp dir and return that. Either way the returned path is
    valid for the rest of the process — never a path from inside a closed
    `as_file()` context.
    """
    global _materialised_bundle

    resource = files("project_kit").joinpath("_kit")
    on_disk = Path(str(resource))
    if on_disk.is_dir():
        return on_disk

    if _materialised_bundle is None:
        _materialised_bundle = _BUNDLE_EXITSTACK.enter_context(as_file(resource))
    return _materialised_bundle


def source_checkout_root() -> Path | None:
    """The project-kit checkout that owns the running interpreter, or `None`.

    Derived from `__file__` (`<repo>/src/project_kit/install.py`, so the repo is
    two parents up) and accepted only when that repo carries a real source
    `.pkit/`. `None` means the package runs from an installed wheel with no
    checkout around it (the bundled-content case).

    This is a property of *where the code is*, not of the working directory —
    with an editable install it points at the same checkout from any cwd, which
    is exactly why the version/release commands must not derive the repository
    they operate on from it (#877; see `find_target_root` for that root).
    """
    checkout = Path(__file__).resolve().parents[2]
    if _looks_like_source_checkout(checkout / ".pkit"):
        return checkout
    return None


def find_source_kit() -> Path:
    """Return the methodology source kit's `.pkit/`-equivalent directory.

    Checkout-first (ADR-033 §2): when invoked from a real project-kit checkout
    (`source_checkout_root`), return its `.pkit/` — preserving dev live-edit and
    self-host. Otherwise (the official `uv tool` install, where no checkout
    `.pkit/` exists) fall back to the bundled `project_kit/_kit/` shipped in the
    wheel.

    This is the kit *content* the CLI ships (templates, decisions, the bundled
    tree) — the thing `pkit init` / `sync` copy *from*. It is not the project
    being operated on; that is `find_target_root`, resolved from the working
    directory.
    """
    checkout = source_checkout_root()
    if checkout is not None:
        return checkout / ".pkit"
    return _bundled_source_kit()


def is_self_host(target_root: Path, source_kit: Path) -> bool:
    """Sync's test for the methodology's source repository (ADR-059 point 2).

    The source repository is the one whose `.pkit/` is the methodology's own
    tree. This test recognises it as the parent of *source_kit*, the tree the
    running code resolves (`find_source_kit`), and is exact whenever the
    running code is that repository's own. A bundled tree never has a project
    as its parent, so under an installed distribution this is never true.
    Sync's self-host path, upgrade's self-host branch and init's refusal ask it
    here.

    Code that must answer without knowing which code runs — the entry-point
    router, before any code is chosen, and the propagated ownership predicate —
    recognises the source by the marker test instead (`router.is_source_checkout`:
    the package source beside the `.pkit/` tree); route 1 is what keeps the two
    answers equal (ADR-059 point 4).
    """
    return target_root.resolve() == source_kit.parent.resolve()


# What sync and upgrade would do in the gap, and what the checkout's own code
# does instead; a capability verb that refuses there names its own harm (#1090).
PROPAGATION_HARM = "copy that tree over the one it is built from"
SELF_HOST_SYNC = "which re-runs the deploy primitives and propagates nothing"


def refuse_propagation_into_source(
    target_root: Path,
    source_kit: Path,
    *,
    command: str,
    would: str = PROPAGATION_HARM,
    own_code_does: str | None = SELF_HOST_SYNC,
) -> None:
    """Refuse to propagate over the methodology's source repository (ADR-059; #1070).

    The gap ADR-059 names: sync's test (`is_self_host`) says *target_root* is
    not the source, yet the marker test (`router.is_source_checkout`) says it
    is. The running code is then not the repository's own, and propagating its
    tree would copy a foreign `.pkit/` over the tree it is built from. Sync and
    upgrade call this right after their self-host branch, where sync's test has
    said no and the markers can still be asked — in upgrade, before its bypass
    guard, because both bypass paths into the gap skip what follows that guard.
    The capability verbs that write — install, upgrade, register — call it
    before anything else, since each copies or registers a capability with the
    running code's tree (#1090).

    *command* names the refusing command, as the operator would re-run it;
    *would* says what it would do to the source in the gap; *own_code_does*,
    when given, what the checkout's own code does instead.

    Nothing overrides the refusal. The gap is a defect path, not a choice:
    no `--force` overrides it, and the routing bypass is itself a way into the
    gap. The remedy is to run the checkout's own
    code, which the message names.
    """
    if is_self_host(target_root, source_kit) or not is_source_checkout(target_root):
        return
    dispatcher = source_dispatcher(target_root).relative_to(target_root)
    restored = ", once its dispatcher is restored" if source_dispatcher_missing(target_root) else ""
    remedy = (
        f"Run this checkout's own code instead{restored}: `{dispatcher} {command}` "
        f"from {target_root}"
    )
    if own_code_does:
        remedy += f", {own_code_does}"
    lines = [
        f"refusing to run `{command}` in {target_root}: it is the methodology's source "
        "repository, and the running pkit is not its own code.",
        "The marker test says it is the source: the package source sits beside its `.pkit/` tree.",
        f"Sync's test says it is not: the running code's methodology tree is "
        f"{source_kit}, not {target_root / '.pkit'}.",
        f"`{command}` would {would} (ADR-059). "
        "Nothing was written, and no flag overrides this refusal.",
        "How this run reached the source with other code:",
        *(f"  - {cause}" for cause in _source_gap_causes(target_root)),
        f"{remedy}.",
    ]
    raise click.ClickException("\n       ".join(lines))


def _source_gap_causes(target_root: Path) -> list[str]:
    """The ways this run could have missed route 1 in the source at *target_root*.

    Route 1 runs a source checkout's own code whenever the router runs and can
    exec the checkout's dispatcher, so a run in the gap skipped the router, had
    routing suppressed, or met a dispatcher it could not exec. The environment
    and the dispatcher say which; each that holds is named, and the path with no
    trace of its own — a start that never went through the router — only when
    none does.
    """
    causes: list[str] = []
    if is_route_bypassed(os.environ):
        causes.append(
            "routing is bypassed (PKIT_NO_ROUTE=1). Set by hand, or by `pkit pin "
            "<version>` or a pinned `pkit upgrade`, which run a newer release's "
            "`upgrade` this way (ADR-049). A pin is meaningless in the source; to "
            "move this checkout to a release, update it with git."
        )
    if is_routed_child(os.environ):
        causes.append(
            "routing is suppressed (PKIT_ROUTED=1), inherited from a pkit run the "
            "router re-executed into a project's pinned version."
        )
    if not can_exec_source_dispatcher(target_root):
        dispatcher = source_dispatcher(target_root)
        state = "missing" if source_dispatcher_missing(target_root) else "not executable"
        causes.append(
            f"the dispatcher {dispatcher} is {state}, so the router fell back to the "
            f"running binary. Repair it: {dispatcher_repair(target_root)}."
        )
    if not causes:
        causes.append(
            "pkit did not start through the router here: other code was started "
            "directly — another checkout's dispatcher (a `pkit` linked to it), or "
            "`python -m project_kit` from another checkout or installation."
        )
    return causes


def install_kit(target_root: Path, dry_run: bool = False, refuse_proposals: bool = False) -> None:
    """Run `pkit init` against `target_root`. Refuses to run if `.pkit/`
    already exists, if the source kit doesn't look like a real source
    tree, or if the target is the source itself (project-kit
    self-hosts). With `refuse_proposals`, the explicit flag, it writes the
    key that turns the landing check's refusal on (ADR-081 point 5).

    Run by a release candidate, it refuses unless routing is bypassed, and pins
    the project it installs at the candidate, last of its writes (ADR-089 point
    7, ADR-064 point 3). The candidate's upgrade through the bypass finishes such
    an install cut short.
    """
    from project_kit import harness_support
    from project_kit.candidates import is_candidate, refuse_init
    from project_kit.manifest import read_kit_version

    source_kit = find_source_kit()
    ctx = InstallContext(target_root=target_root, source_kit=source_kit, dry_run=dry_run)

    _refuse_if_already_initialised(ctx)
    _refuse_if_source_kit_missing(ctx)
    _refuse_if_target_is_source(ctx)
    _refuse_reserved_adapter_names(ctx)
    _refuse_shared_component_names(ctx)
    version = read_kit_version(source_kit)
    refuse_init(version, target_root, bypassed=is_route_bypassed(os.environ))

    click.echo(f"Installing project-kit into {target_root}")
    click.echo(f"  source: {source_kit}")
    if dry_run:
        click.echo("  (dry-run — no changes will be written)")
    click.echo()

    _mkdir(target_root / ".pkit", ctx)
    # First install records the backbone's two states in a transition's order
    # (ADR-065 point 4): the target before anything is copied, the completion
    # last. An interrupted install then reads as incomplete, and the next
    # `pkit upgrade` finishes it.
    _record_install_target(ctx)
    for area in PROPAGATED_AREAS:
        src = source_kit / area
        if src.is_dir():
            _install_area(src, target_root / ".pkit" / area, ctx)
    # The seed paths, before deploy reads the overlay and merge the adapter's
    # project settings (ADR-065 point 11).
    seed_missing_paths(ctx)
    if refuse_proposals:
        _write_refuse_proposals(ctx)

    # Every adapter the copy placed is registered, and recorded at the version
    # it ships, before deploy, the render and provisioning read the registry.
    if ctx.dry_run:
        click.echo("  would register each adapter at the version it ships (.pkit/manifest.yaml)")
    else:
        register_adapters(target_root)
    # A first install lists every rule core's set binds (ADR-076 point 6).
    _echo_newly_bound(ctx, {}, [("backbone", source_kit)])
    settings_backed_up = _backup_existing_claude_settings(ctx)
    render_rules_index(ctx)
    run_installed_adapter_primitives(ctx)

    _render_runtime_ignore(ctx)
    refresh_private_region(ctx)
    ensure_agent_workspace(ctx)
    ensure_local_folder(ctx)
    provision_query_commands(ctx)
    _record_install_completion(ctx)
    if is_candidate(version):
        _pin_the_candidate(ctx, version)
    if not dry_run:
        # What the harness leaves unmet, from the files just installed: a warning,
        # never a failure (COR-047 point 8). A dry run installed none to read.
        click.echo(harness_support.report_at_boundary(target_root), nl=False)
    _print_next_steps(ctx, settings_backed_up=settings_backed_up, pkit_found=pkit_on_path())
    warn_if_session_elsewhere(target_root, command="init")


def _pin_the_candidate(ctx: InstallContext, version: str) -> None:
    """Pin the project that an `init` run by the release candidate *version*
    installed, at that candidate, after the completion. A project on a candidate
    always stays pinned, so the router keeps it on the candidate's code whatever
    pkit is installed (ADR-089 point 7, ADR-064 point 3). The write goes through
    the pin's one writer, `router.write_version_pin`."""
    pin_path = pin_file_path(ctx.target_root).relative_to(ctx.target_root)
    if ctx.dry_run:
        click.echo(f"  {'would pin':<12} {pin_path} -> {version} (a release candidate's install)")
        return
    write_version_pin(ctx.target_root, version)
    click.echo(f"  {'pinned':<12} {pin_path} -> {version} (a release candidate's install)")


def ensure_agent_workspace(ctx: InstallContext) -> None:
    """Create the agent workspace and its local git exclusion (#1043).

    A core step shared by `init` and `sync` — self-host included, so the
    methodology's own checkout gets the folder too. Idempotent; see
    `project_kit.workspace` for why the exclusion goes in the local exclude file
    rather than through the merge primitive.
    """
    for verb, detail in workspace.ensure(ctx.target_root, dry_run=ctx.dry_run):
        click.echo(f"  {verb:<12} {detail}")


def ensure_local_folder(ctx: InstallContext) -> None:
    """Make `.pkit-local/`, where pkit keeps the working trees it makes (ADR-127 point 4).

    A core step shared by `init` and `sync`, as the agent workspace's is. A folder it
    refuses is a line, never a failure: `pkit workspace add` refuses it again. Local
    import: the module reads git through the cleanup's, which stays off the install
    hot path.
    """
    from project_kit import local_folder

    for verb, detail in local_folder.ensure(ctx.target_root, dry_run=ctx.dry_run):
        click.echo(f"  {verb:<12} {detail}")


def provision_query_commands(ctx: InstallContext, *, component: str | None = None) -> None:
    """Resolve every registered query command's environment once, online (#1092).

    A core step shared by `init` and `sync` — self-host included, where it is
    what readies the methodology's own checkout for an offline `pkit validate`.
    Runs after the manifest is stamped, so every registered component is read.
    The capability verbs that bring one capability in — `capabilities install`,
    `register` and `upgrade` — run it for that *component* alone, after it is
    registered, so its query commands answer offline without a `pkit sync`
    (#1090). Idempotent, and never a failure: a command that cannot be
    provisioned is a warning line. See `project_kit.provisioning`. Local import,
    like the renderer's: the package reader stays off the install hot path.
    """
    from project_kit import provisioning

    for verb, detail in provisioning.ensure(
        ctx.target_root, dry_run=ctx.dry_run, component=component
    ):
        click.echo(f"  {verb:<12} {detail}")


def _render_runtime_ignore(ctx: InstallContext) -> None:
    """Wholesale-regenerate `.pkit/.gitignore` at the CORE tier (ADR-009 rule 7).

    Runs *after* the manifest is stamped so the component walk sees every
    registered adapter/capability. Deliberately a core step — NOT an adapter
    primitive — so backbone + capability `runtime_ignore:` declarations render
    even when no adapter is installed (the layering inversion ADR-009 forbids).
    Local import to keep `visibility`'s heavier deps off the install hot path
    and avoid an import-time cycle.
    """
    from project_kit import visibility

    click.echo(visibility.render_runtime_ignore(ctx.target_root, dry_run=ctx.dry_run))


def render_rules_index(ctx: InstallContext) -> None:
    """Render the capabilities' rules index, `.pkit/rules/capabilities.md`, whole, at the
    core tier (ADR-076 point 2).

    Derivable state: rendered from `pkit rule-sets loaded` and the registered adapters'
    `loaded_rules:` wherever the lifecycle regenerates derivable state, after the
    manifest is written, so the render reads what is registered. A file at the path that
    is no index is never written over. Local import, as the other renders'.
    """
    from project_kit import loaded_rules

    click.echo(loaded_rules.write_index(ctx.target_root, dry_run=ctx.dry_run))


def refresh_private_region(ctx: InstallContext) -> None:
    """Re-render pkit's region of the local exclude file from the footprint, where the
    project is private (ADR-009 point 3): a component the step installed may declare
    footprint the region did not hold. A project that is not private, or not a git
    repository, is left as it is."""
    from project_kit import visibility

    line = visibility.refresh_private_region(ctx.target_root, dry_run=ctx.dry_run)
    if line is not None:
        click.echo(line)


def _echo_newly_bound(
    ctx: InstallContext, before: Mapping[str, Any], delivered: Sequence[tuple[str, Path]]
) -> None:
    """Print what a step newly binds of each loaded set it delivers (ADR-076 point 6)."""
    from project_kit import loaded_rules

    loaded_rules.echo_bound(ctx.target_root, loaded_rules.bound_by(before, delivered))


def _record_install_target(ctx: InstallContext) -> None:
    """Write `.pkit/manifest.yaml` at the source kit's backbone version, its target,
    before anything is copied (ADR-065 point 4). No component is registered yet,
    and no completion is recorded until the install's last step.

    Local import to avoid an import-time cycle: `project_kit.sync` imports
    `project_kit.install`, and `project_kit.manifest` is intentionally lighter
    than both — it's fine to import here at call time.
    """
    from project_kit.manifest import read_kit_version, record_backbone_target

    backbone_version = read_kit_version(ctx.source_kit)
    if ctx.dry_run:
        click.echo(
            f"  {'would record':<12} .pkit/manifest.yaml backbone_version {backbone_version} "
            "(the target, before anything is copied)"
        )
        return
    record_backbone_target(ctx.target_root, backbone_version)
    click.echo(
        f"  {'recorded':<12} .pkit/manifest.yaml backbone_version {backbone_version} (the target)"
    )


def _record_install_completion(ctx: InstallContext) -> None:
    """Record `completed_version` equal to `backbone_version`, the install's last
    write (ADR-065 point 4): from here the project reads as complete."""
    from project_kit.manifest import read_kit_version, record_completed_version

    backbone_version = read_kit_version(ctx.source_kit)
    if ctx.dry_run:
        click.echo(
            f"  {'would record':<12} .pkit/manifest.yaml completed_version {backbone_version} "
            "(the completion, last)"
        )
        return
    record_completed_version(ctx.target_root, backbone_version)
    click.echo(
        f"  {'recorded':<12} .pkit/manifest.yaml completed_version {backbone_version} "
        "(the install is complete)"
    )


def register_adapters(target_root: Path) -> list[str]:
    """Register each adapter under `.pkit/adapters/` that the backbone manifest does
    not register, and record it at the version its copy ships (ADR-065 point 2).

    First install registers every adapter it copies this way (COR-010: install
    adds a registry entry), and a version transition registers an adapter its
    target adds, after propagation. An adapter already registered is left to the
    transition, which records one with no manifest at its bundled version. Returns
    the names registered, in name order. Writes nothing when no manifest exists.
    """
    from project_kit.manifest import (
        ComponentRegistryEntry,
        adapter_manifest_rel,
        read_backbone_manifest,
        record_adapter_version,
        write_backbone_manifest,
    )

    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return []
    registered = {c.name for c in backbone.components if c.kind == "adapter"}
    added = [d.name for d in _installed_adapter_dirs(target_root) if d.name not in registered]
    if not added:
        return []
    backbone.components.extend(
        ComponentRegistryEntry(kind="adapter", name=name, manifest=adapter_manifest_rel(name))
        for name in added
    )
    write_backbone_manifest(target_root, backbone)
    for name in added:
        version = record_adapter_version(
            target_root, name, target_root / ".pkit" / "adapters" / name / "package.yaml"
        )
        at = f" at {version}" if version is not None else " (its package names no version)"
        click.echo(f"  {'registered':<12} adapter {name!r}{at}")
    return added


def sync_remedy(project_root: Path, cwd: Path | None = None) -> str:
    """The backticked `pkit sync` command that refreshes `project_root` when run
    from `cwd` (default: the current directory).

    `pkit sync` has no `--root`: it refreshes whichever project `find_target_root`
    resolves from where it runs. From a directory that resolves to `project_root`
    the bare command is the remedy; from anywhere else it would refresh another
    project or fail with "not in a project tree", so the remedy names the
    project's location, shell-quoted: `cd <root> && pkit sync` (#913).
    """
    here = cwd if cwd is not None else Path.cwd()
    if find_target_root(here) == project_root.resolve():
        return "`pkit sync`"
    return f"`cd {shlex.quote(str(project_root))} && pkit sync`"


def refuse_if_pkit_present(target_root: Path, cwd: Path | None = None) -> None:
    """Raise a `ClickException` if `target_root` already has a `.pkit` entry.

    `init` never installs over an existing `.pkit` — the fresh copy would collide
    with it — so any entry at that path blocks the install. The two cases get
    different remedies: a real install (`looks_like_pkit_install`) is already a
    project-kit project and refreshes through `pkit sync`; anything else (a stray
    or partial `.pkit/` with neither `manifest.yaml` nor `decisions/`, or a
    non-directory at that path) is not a project-kit install at all, so `sync`
    cannot adopt it and the operator must move it aside (#913).

    Public so the `init` command runs it *before* its confirm prompt: the
    operator is never asked to confirm an install that would then be refused.
    `install_kit` runs it again as its own guard for direct callers. The sync
    redirect is phrased for `cwd` (default: the current directory) — see
    `sync_remedy` — so it still works when `--root` named a project elsewhere.
    """
    pkit_dir = target_root / ".pkit"
    if looks_like_pkit_install(pkit_dir):
        raise click.ClickException(
            f"{target_root} is already a project-kit project.\n"
            f"       Run {sync_remedy(target_root, cwd)} to refresh it."
        )
    if pkit_dir.is_dir():
        raise click.ClickException(
            f"{pkit_dir}/ exists but is not a project-kit install — it has neither "
            f"manifest.yaml nor decisions/.\n"
            f"       pkit init will not install over it. Move it aside (or delete it, if "
            f"it holds nothing\n"
            f"       you need), then re-run the same command."
        )
    if pkit_dir.exists() or pkit_dir.is_symlink():
        raise click.ClickException(
            f"{pkit_dir} exists but is not a directory, so it cannot be a project-kit "
            f"install.\n"
            f"       pkit init will not install over it. Move it aside (or delete it, if "
            f"it holds nothing\n"
            f"       you need), then re-run the same command."
        )


def _refuse_if_already_initialised(ctx: InstallContext) -> None:
    refuse_if_pkit_present(ctx.target_root)


def refuse_if_source_kit_incomplete(source_kit: Path) -> None:
    """Raise a clean `ClickException` if `source_kit` is not a usable kit tree.

    The discriminator (`decisions/` present) is the same one
    `find_source_kit` uses to recognise a checkout and `_refuse_if_source_kit_missing`
    uses to gate init. Sync and upgrade call this at entry — *before*
    `read_kit_version` / propagation — so a future incomplete bundle (or any
    resolution that points somewhere without the methodology content) surfaces
    as a clear operator-facing error rather than a raw `FileNotFoundError`
    deep inside propagation (ADR-033; issue #333).
    """
    if not _looks_like_source_checkout(source_kit):
        raise click.ClickException(
            f"methodology source not found at {source_kit} (no decisions/ subdirectory).\n"
            f"       The pkit binary could not resolve its bundled content. Reinstall "
            f"project-kit, or run from a project-kit checkout."
        )


def _refuse_if_source_kit_missing(ctx: InstallContext) -> None:
    refuse_if_source_kit_incomplete(ctx.source_kit)


def _refuse_if_target_is_source(ctx: InstallContext) -> None:
    if is_self_host(ctx.target_root, ctx.source_kit):
        raise click.ClickException(
            f"source and target are the same project ({ctx.target_root}).\n"
            f"       project-kit self-hosts directly; running pkit init on project-kit\n"
            f"       itself is a no-op."
        )


def _refuse_reserved_adapter_names(ctx: InstallContext) -> None:
    """Refuse a source that ships an adapter under a reserved name, before anything
    is written: init installs every adapter the source ships and registers it
    under its directory's name (`register_adapters`), so it would register
    that one too. The reasons are `pkit new adapter`'s (`scaffolds.RESERVED_ADAPTER_NAMES`);
    the rename is the source's. Local import: the scaffolds import the dispatcher,
    which imports this module."""
    from project_kit.scaffolds import RESERVED_ADAPTER_NAMES

    adapters = ctx.source_kit / "adapters"
    if not adapters.is_dir():
        return
    for adapter_dir in sorted(p for p in adapters.iterdir() if p.is_dir()):
        reason = RESERVED_ADAPTER_NAMES.get(adapter_dir.name)
        if reason is not None:
            raise click.ClickException(
                f"the methodology source at {ctx.source_kit} ships adapter "
                f"{adapter_dir.name!r} under a reserved name: {reason}. Nothing was "
                f"installed; the adapter is its source's to rename."
            )


def _refuse_shared_component_names(ctx: InstallContext) -> None:
    """Refuse a source that ships an adapter and a capability of one name, before
    anything is written: init registers every adapter the source ships, and the
    capability of that name could then never be installed beside it
    (`capabilities.refuse_name_held_by_other_kind`). Names are read as the
    directories under the source's `adapters/` and `capabilities/`, as init
    registers an adapter under its directory's name; the reason is
    `capabilities.SHARED_NAME_REASON`, and the rename is the source's. Local
    import: the dispatcher imports this module, and the capabilities module stays
    off its path."""
    from project_kit.capabilities import SHARED_NAME_REASON

    def names(area: str) -> set[str]:
        directory = ctx.source_kit / area
        if not directory.is_dir():
            return set()
        return {p.name for p in directory.iterdir() if p.is_dir()}

    shared = sorted(names("adapters") & names("capabilities"))
    if shared:
        raise click.ClickException(
            f"the methodology source at {ctx.source_kit} ships an adapter and a capability "
            f"named {shared[0]!r}: {SHARED_NAME_REASON}. Nothing was installed; one of the "
            f"two is its source's to rename."
        )


def _install_area(src: Path, dst: Path, ctx: InstallContext, *, overwrite: bool = False) -> None:
    """Copy a single area's kit-shipped content into the adopter tree.

    `overwrite=False` (init): refuses to copy over existing trees, so
    re-running init is the structural error COR-004 specifies.
    `overwrite=True` (the propagation step of sync and of a transition):
    refreshes kit-owned content in place, leaving project-owned content
    untouched.

    It creates no seed path: an area's `project/` folder, the scratchpad's
    state folders, the agents overlay and an adapter's project settings are
    `seed_missing_paths`'s, which first install and a transition run and sync
    does not (ADR-065 point 11).
    """
    area_name = src.name
    _mkdir(dst, ctx)

    verb = "refreshed" if overwrite else "installed"

    # The file that tells the core `lifecycle` area from a project's own area of
    # that name is written first, so an interrupted copy leaves the area empty or
    # holding it, and never reads as a clash of area names (ADR-065 point 13).
    mark = src / LIFECYCLE_MARK
    if area_name == LIFECYCLE_AREA and mark.is_file():
        _copy_file(mark, dst / LIFECYCLE_MARK, ctx)
        click.echo(f"  {verb:<12} .pkit/{area_name}/{LIFECYCLE_MARK}")

    readme = src / "README.md"
    if readme.is_file():
        _copy_file(readme, dst / "README.md", ctx)

    for sub in ("core", "_defs"):
        sub_src = src / sub
        if sub_src.is_dir():
            _copy_tree(sub_src, dst / sub, ctx, overwrite=overwrite)
            click.echo(f"  {verb:<12} .pkit/{area_name}/{sub}/")

    if area_name == "cli":
        pkit_src = src / "pkit"
        if pkit_src.is_file():
            _copy_file(pkit_src, dst / "pkit", ctx, executable=True)
            click.echo(f"  {verb:<12} .pkit/cli/pkit")

    if area_name == "adapters":
        for adapter_src in sorted(p for p in src.iterdir() if p.is_dir()):
            _install_adapter(adapter_src, dst / adapter_src.name, ctx, overwrite=overwrite)

    # Propagate any remaining kit-owned content the area keeps as flat
    # top-level files or non-standard subdirs. Most areas follow the
    # COR-011 layout (content under `core/`, already copied above), but
    # some are not COR-011 areas: `permissions/` ships flat code
    # (`decide.py`, `projection.py`) + a `profiles/` dir, and `schemas/`
    # ships flat `*.yaml` / `*.schema.json`. Without this pass those never
    # reach adopters — breaking the whole permission subsystem (the
    # decision core + catalog the CLI imports). Skip what is already
    # handled (README, core/_defs), adopter-owned (`project/`, scratchpad
    # state), specially handled (adapter subdirs, `cli/pkit`), or a Python
    # cache (`treecopy.is_python_cache`, the rule every copy path asks).
    _handled = {"README.md", "core", "_defs", "project"}
    if area_name == "adapters":
        _handled |= {p.name for p in src.iterdir() if p.is_dir()}
    elif area_name == "cli":
        _handled.add("pkit")
    elif area_name == "scratchpad":
        _handled |= {"active", "done", "dropped"}
    elif area_name == "rules":
        # project.md is adopter-owned (per the rules area README): the adopter
        # authors their project-specific rules there; kit sync must never
        # overwrite it. Exclude it from the flat-content pass so sync only
        # propagates core.md. On init (overwrite=False), project.md is
        # absent in fresh adopters so the file-presence guard below handles it.
        # capabilities.md, the capabilities' rules index, is rendered for each
        # project from what it installs (`render_rules_index`, ADR-076 point 2),
        # never copied from the source's own.
        _handled |= {"project.md", "capabilities.md"}
    elif area_name == LIFECYCLE_AREA:
        _handled.add(LIFECYCLE_MARK)  # written first, above
    for entry in sorted(src.iterdir()):
        if entry.name in _handled or treecopy.is_python_cache(PurePath(entry.name)):
            continue
        target = dst / entry.name
        if entry.is_dir():
            _copy_tree(entry, target, ctx, overwrite=overwrite)
            click.echo(f"  {verb:<12} .pkit/{area_name}/{entry.name}/")
        elif entry.is_file():
            _copy_file(entry, target, ctx)
            click.echo(f"  {verb:<12} .pkit/{area_name}/{entry.name}")


# The scratchpad's state folders (COR-012): seed paths, never propagated.
_SCRATCHPAD_STATE_DIRS = ("active", "done", "dropped")


def _write_refuse_proposals(ctx: InstallContext) -> None:
    """Write the key that turns the landing check's refusal on. The flag that asked for it
    is the consent (COR-048 point 5), and the install makes no offer (ADR-081 point 5)."""
    if ctx.dry_run:
        click.echo(f"  would write {project_config.REFUSE_PROPOSALS_KEY}: true")
        return
    segments = tuple(project_config.REFUSE_PROPOSALS_KEY.split("."))
    project_config.write_config(
        ctx.target_root,
        lambda data: project_config.set_path(data, segments, True),
        consent=project_config.Consent(yes=True),
    )
    click.echo(f"  wrote {project_config.REFUSE_PROPOSALS_KEY}: true")


def seed_missing_paths(ctx: InstallContext, *, capabilities: Iterable[str] = ()) -> None:
    """Create each seed path that is missing, and never write over one that exists.

    The one seeding step first install and a version transition of the backbone
    run (ADR-065 point 11, COR-059 point 8). Sync runs none: a seed the project
    deleted on purpose returns at the next transition, not on every routine run.
    The seed paths:

    - each area's `project/` folder, where the area ships one, with a `.gitkeep`
    - the scratchpad's state folders, each with a `.gitkeep` (COR-012)
    - the agents overlay, `.pkit/agents/project/overlay.yaml` (COR-013)
    - each adapter's `settings/project/` folder and its `settings.json`
    - the `project/` folder of each shipped capability in *capabilities*

    The areas and adapters are those the running pkit's bundle ships. A path
    that exists, file or folder, is left as it is: the folder's contents and
    the file's text are the project's.
    """
    pkit = ctx.target_root / ".pkit"
    for area in PROPAGATED_AREAS:
        src = ctx.source_kit / area
        if not src.is_dir():
            continue
        if (src / "project").is_dir():
            _seed_folder(pkit / area / "project", ctx)
        if area == "scratchpad":
            for state_dir in _SCRATCHPAD_STATE_DIRS:
                _seed_folder(pkit / area / state_dir, ctx)
        if area == "agents":
            _seed_file(pkit / area / "project" / "overlay.yaml", AGENTS_OVERLAY_SEED, ctx)
        if area == "adapters":
            for adapter_src in sorted(p for p in src.iterdir() if p.is_dir()):
                if (adapter_src / "settings" / "project").is_dir():
                    _seed_file(
                        pkit / area / adapter_src.name / "settings" / "project" / "settings.json",
                        EMPTY_PROJECT_SETTINGS_JSON,
                        ctx,
                    )
    for name in capabilities:
        _seed_folder(pkit / "capabilities" / name / "project", ctx)


def _seed_folder(path: Path, ctx: InstallContext) -> None:
    """Create the seed folder *path* with a `.gitkeep`, if it is missing."""
    if path.exists():
        return
    _mkdir(path, ctx)
    _touch(path / ".gitkeep", ctx)
    verb = "would stub" if ctx.dry_run else "stubbed"
    click.echo(f"  {verb:<12} {path.relative_to(ctx.target_root)}/")


def _seed_file(path: Path, content: str, ctx: InstallContext) -> None:
    """Write the seed file *path* with *content*, if it is missing."""
    if path.exists():
        return
    _write_text(path, content, ctx)
    verb = "would seed" if ctx.dry_run else "seeded"
    click.echo(f"  {verb:<12} {path.relative_to(ctx.target_root)}")


def _install_adapter(src: Path, dst: Path, ctx: InstallContext, *, overwrite: bool = False) -> None:
    """Copy one adapter's kit-owned files into the project (ADR-065 point 4).

    The copy carries every file the core layer reads from the project's copy
    of an adapter: each file at the adapter's top level, its README, its
    `package.yaml` (the compatibility check's range, COR-010), its declaration
    of which permission dimensions its harness enforces
    (`permission-enforcement.yaml`, which `pkit permissions` reads) and its
    scripts, and its core settings. Scripts (`*.sh`, `*.py`) keep their
    executable bit, so a shebang works directly. It carries no `migrations/`:
    a transition reads an adapter's migrations from the bundle, as it reads a
    capability's. The adapter's `project/` and `settings/project/` are the
    project's, and no copy touches them.
    """
    adapter_name = src.name
    _mkdir(dst, ctx)

    # Every top-level file, a Python cache aside. The bash orchestrator may
    # call Python helpers self-contained via PEP 723 inline metadata (see
    # deploy-agents.sh + _resolve_agent.py), so both kinds of script run from
    # the project's side.
    src_files = sorted(
        p for p in src.iterdir() if p.is_file() and not treecopy.is_python_cache(PurePath(p.name))
    )
    for file in src_files:
        _copy_file(file, dst / file.name, ctx, executable=file.suffix in (".sh", ".py"))

    # Sync mode: drop any top-level file in dst whose source counterpart no
    # longer exists. The adapter's top level is kit-owned (COR-001). Init
    # never runs into orphans (fresh tree), so gate on overwrite to keep
    # init's behaviour unchanged.
    if overwrite and dst.is_dir():
        kept = {p.name for p in src_files}
        for orphan in sorted(p for p in dst.iterdir() if p.is_file()):
            if orphan.name not in kept:
                _remove_file(orphan, ctx, label=f".pkit/adapters/{adapter_name}/{orphan.name}")

    # The adapter's own settings. Its `settings/project/` and the
    # `settings.json` there are the project's: a seed path, which
    # `seed_missing_paths` creates where it is missing and no copy touches.
    settings_src = src / "settings"
    if settings_src.is_dir():
        settings_dst = dst / "settings"
        _mkdir(settings_dst, ctx)
        core_src = settings_src / "core"
        if core_src.is_dir():
            _copy_tree(core_src, settings_dst / "core", ctx, overwrite=overwrite)

    verb = "refreshed" if overwrite else "installed"
    click.echo(f"  {verb:<12} .pkit/adapters/{adapter_name}/")


def _backup_existing_claude_settings(ctx: InstallContext) -> bool:
    """Back up a `.claude/settings.json` that predates the install, before the
    merge writes it. True when there was one to back up, so the closing next
    steps name the backup only where it exists (#2083)."""
    settings = ctx.target_root / ".claude" / "settings.json"
    if not settings.is_file():
        return False
    backup = settings.with_suffix(".json.pre-pkit")
    _copy_file(settings, backup, ctx)
    click.echo(f"  {'backed-up':<12} .claude/settings.json -> .claude/settings.json.pre-pkit")
    return True


def _run_adapter_primitive(script: Path, ctx: InstallContext, *args: str) -> None:
    if ctx.dry_run:
        command = shlex.join([str(script.relative_to(ctx.target_root)), *args])
        click.echo(f"  {'would run':<12} {command}")
        return
    if not script.is_file():
        return
    # Run without raising on non-zero. The primitive prints its own
    # status lines (created/exists/error/...) which already explain any
    # partial failure. We surface the failure cleanly via a
    # ClickException so the operator sees `Error: ...` instead of a
    # Python traceback, but the script's own output stays intact.
    # The agents deploy alone is handed an environment, and only where a definition names
    # an agent category (ADR-124 point 1).
    handing = (
        agents_pkit.deploy_environment(ctx.target_root, script.parent.name)
        if script.name == AGENT_DEPLOY_PRIMITIVE
        else nullcontext()
    )
    with handing as env:
        result = subprocess.run([str(script), *args], cwd=ctx.target_root, env=env)
    if result.returncode != 0:
        rel = script.relative_to(ctx.target_root)
        raise click.ClickException(
            f"adapter primitive {rel} exited with status "
            f"{result.returncode}. See the output above for details."
        )


# Names of adapter primitive scripts that init and sync invoke in order.
# Each is optional: a primitive missing from a given adapter is silently
# skipped (per `_run_adapter_primitive`'s file-presence guard). Ordering
# matters: settings merge precedes content deploys because some skills
# may rely on settings being in place. Adding a new primitive: extend
# this list and document the new script's contract in the adapter README.
# An adapter that ships `AGENT_DEPLOY_PRIMITIVE` deploys agents, so validation
# reads its declaration of tool access (ADR-086 point 6).
AGENT_DEPLOY_PRIMITIVE = "deploy-agents.sh"
_ADAPTER_PRIMITIVES = (
    "merge-settings.sh",
    "merge-claude-md.sh",
    "deploy-skills.sh",
    AGENT_DEPLOY_PRIMITIVE,
)


# The adapter primitive that removes one capability's deployed skills and
# agents from its harness, called with the capability's name as its one
# argument. Discovered by name in each adapter's directory, as the deploy
# primitives are. It runs where they cannot help: a capability unregistered
# while its subtree stays on disk, which a filesystem-keyed deploy re-run does
# not see as gone. Unlike them its absence is reported, never skipped
# silently — an adapter without it leaves the capability active in its harness.
ADAPTER_UNDEPLOY_PRIMITIVE = "undeploy-capability.sh"


def _installed_adapter_dirs(target_root: Path) -> list[Path]:
    """Each installed adapter's directory, `.pkit/adapters/<name>/`, in name order."""
    adapters_root = target_root / ".pkit" / "adapters"
    if not adapters_root.is_dir():
        return []
    return sorted(p for p in adapters_root.iterdir() if p.is_dir())


def run_installed_adapter_primitives(ctx: InstallContext) -> None:
    """Invoke each installed adapter's primitive scripts in turn.

    Called by `install_kit` after the first-time copy and by
    `pkit sync` after the refresh pass — both need the harness side
    (re-)materialised. Adapters are discovered by walking
    `.pkit/adapters/<name>/`; the scripts must be idempotent so re-runs
    on a stable state report "exists" rather than "created". Every deploy
    then warns of the hook needs no provider binds
    (`report_unsatisfied_needs`).
    """
    for adapter_dir in _installed_adapter_dirs(ctx.target_root):
        for name in _ADAPTER_PRIMITIVES:
            _run_adapter_primitive(adapter_dir / name, ctx)
    report_unsatisfied_needs(ctx)


def report_unsatisfied_needs(ctx: InstallContext) -> None:
    """Warn of each `needs:` entry whose hook binds no provider (COR-013 point 4).

    The check is the one `pkit refs validate` makes (`refs.unsatisfied_needs`), over
    the agents and skills on disk once they are deployed. Each need is one `warning`
    line naming the agent or skill and the hook: a hook no skill answers and no
    package provides, or one whose providers collide at its winning tier. The report
    writes nothing and fails nothing, as the deploy's other reports. A front matter or
    a `package.yaml` that cannot be read is one `warning` line in its place. A dry run
    deploys nothing, so it reports nothing. Local import: the reference graph imports
    this module.
    """
    if ctx.dry_run:
        return
    from ruamel.yaml.error import YAMLError

    from project_kit import refs

    try:
        artifacts = refs.load_artifacts(ctx.target_root)
        needs = refs.unsatisfied_needs(artifacts, refs.load_hook_providers(ctx.target_root))
    except (OSError, UnicodeDecodeError, YAMLError) as exc:
        reason = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        click.echo(
            f"  {'warning':<12} hook needs not checked: a front matter or package.yaml "
            f"could not be read ({reason})."
        )
        return
    for need in needs:
        click.echo(f"  {'warning':<12} {need.describe(ctx.target_root)}")


def undeploy_capability_from_adapters(ctx: InstallContext, capability: str) -> tuple[str, ...]:
    """Run each installed adapter's undeploy primitive for *capability*.

    Adapters are discovered as `run_installed_adapter_primitives` discovers
    them; each runs `ADAPTER_UNDEPLOY_PRIMITIVE <capability>`, which removes
    the skills the adapter deployed for that capability and nothing else. It
    removes no agent: once the capability is unregistered, the deploy its
    caller runs removes each copy written from the capability's definitions
    (ADR-087 point 4). The lifecycle names the capability only — where a
    harness keeps skills is the adapter's knowledge (COR-013).

    An adapter that ships no undeploy primitive is reported by a `warning`
    line naming it, and its name is returned, so no caller can miss that its
    harness still carries the capability. A primitive that fails raises, as a
    deploy primitive does.
    """
    lacking: list[str] = []
    for adapter_dir in _installed_adapter_dirs(ctx.target_root):
        script = adapter_dir / ADAPTER_UNDEPLOY_PRIMITIVE
        if not script.is_file():
            lacking.append(adapter_dir.name)
            click.echo(
                f"  {'warning':<12} adapter {adapter_dir.name!r} ships no "
                f"{ADAPTER_UNDEPLOY_PRIMITIVE}: capability {capability!r} stays deployed in "
                "its harness. Remove its skills there by hand."
            )
            continue
        _run_adapter_primitive(script, ctx, capability)
    return tuple(lacking)


#: The tag the release-tag workflow keeps on the highest release's commit (PRJ-004),
#: through `scripts/latest_tag.py`.
LATEST_TAG = "latest"


def recommended_install_command() -> str:
    """The install of pkit's highest release, the canonical form (PRJ-004), over
    the repository's public HTTPS URL (PRJ-015 point 1).

    It names the tag `latest`, which by design only the release-tag workflow
    writes, and only onto a release's commit. So, like a release tag's, the
    install ties a version to one content, and a project's recorded version names
    what it holds (ADR-065 point 12). An install with no tag is the development
    install.
    """
    return f"uv tool install {DISTRIBUTION_GIT_URL}@{LATEST_TAG}"


def _running_scripts_folder() -> Path:
    """The scripts folder of the environment this pkit runs from."""
    return Path(sysconfig.get_path("scripts"))


def _same_folder(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except (OSError, RuntimeError):
        return a.absolute() == b.absolute()


def pkit_on_path() -> bool:
    """True when a `pkit` is installed on the PATH, so `init` leaves out its
    step that installs one (#2083).

    The running environment's own scripts folder does not count. `uv run`, which
    the source dispatcher's bootstrap uses, and `uvx` put it first on the PATH
    for one run, and the next shell has no `pkit` from it. Folders are compared,
    not files: the `pkit` that `uv tool install` puts on the PATH is a link into
    the tool's environment, from a folder of its own.
    """
    own = _running_scripts_folder()
    for entry in os.get_exec_path():
        if not entry or _same_folder(Path(entry), own):
            continue
        if shutil.which("pkit", path=entry) is not None:
            return True
    return False


def _adapter_project_settings(ctx: InstallContext) -> list[str]:
    """Each adapter's project settings file, as the seeding step writes it."""
    adapters = ctx.source_kit / "adapters"
    if not adapters.is_dir():
        return []
    return [
        f".pkit/adapters/{adapter.name}/settings/project/settings.json"
        for adapter in sorted(p for p in adapters.iterdir() if p.is_dir())
        if (adapter / "settings" / "project").is_dir()
    ]


def _print_next_steps(ctx: InstallContext, *, settings_backed_up: bool, pkit_found: bool) -> None:
    """Print the next steps that hold for the project `init` set up (#2083).

    Each step is a title and its further lines. The install of pkit is left out
    where a `pkit` is installed on the PATH already (*pkit_found*), and the settings
    backup is named only where `init` made one (*settings_backed_up*). No step
    names a capability's configuration, since first install installs none. The
    last step is a new session at the project's root, which loads what `init`
    wrote (#3005).
    """
    steps: list[tuple[str, list[str]]] = []
    if not pkit_found:
        # The install the CLI reference recommends ("Installing pkit on PATH"), of
        # the highest release. A test holds the two to the same command (#1376).
        steps.append(
            (
                "(Once per machine) Install pkit on PATH:",
                [
                    "",
                    f"       {recommended_install_command()}",
                    "",
                    "     One install serves every project on this machine that uses",
                    "     project-kit. pkit finds the current project from the folder you",
                    f"     run it in. The tag `{LATEST_TAG}` names the highest release.",
                    f"     uv fetches `{LATEST_TAG}` afresh, while a git clone that holds an",
                    f"     old `{LATEST_TAG}` must force-fetch it. For another release, see",
                    '     .pkit/cli/README.md, section "Installing pkit on PATH".',
                ],
            )
        )
    settings_files = _adapter_project_settings(ctx)
    if settings_files:
        steps.append(
            (
                "Add your project's own allows and denies, if any, to:",
                [f"       {path}" for path in settings_files],
            )
        )
    if settings_backed_up:
        steps.append(
            (
                "Review .claude/settings.json — kit baseline merged with prior content.",
                ["     Backup at .claude/settings.json.pre-pkit if you need to compare or revert."],
            )
        )
    else:
        steps.append(
            (
                "Review .claude/settings.json, which init created with the kit baseline.",
                [],
            )
        )
    private_step = len(steps) + 2
    steps.append(
        (
            "Add to your .gitignore (if not already):",
            [
                "       .claude/settings.local.json",
                "       .claude/worktrees/",
                "       !.claude/skills/",
                f"       {workspace.EXCLUDE_ENTRY}",
                "     init leaves these lines to you: your .gitignore is your project's own",
                "     file, which pkit never writes (ADR-009). The agent workspace is",
                "     already excluded in this clone's local exclude file; the .gitignore",
                "     line covers every clone, including one that never runs `pkit sync`.",
                f"     Skip it if you keep pkit private (step {private_step}).",
            ],
        )
    )
    steps.append(
        (
            "To keep pkit private — invisible to a shared repo whose team",
            ["     hasn't adopted it — run `pkit visibility private` (per ADR-009)."],
        )
    )
    steps.append(
        (
            "Start a new session at the project's root:",
            [
                "",
                f"       {ctx.target_root}",
                "",
                "     A new session loads the settings, agents and rules init wrote.",
            ],
        )
    )

    click.echo()
    click.echo("Install complete. Recommended next steps:")
    for number, (title, lines) in enumerate(steps, start=1):
        click.echo()
        click.echo(f"  {number}. {title}")
        for line in lines:
            click.echo(line)


def warn_if_session_elsewhere(target_root: Path, *, command: str) -> None:
    """Warn where this session's project folder is not *target_root* (#3005).

    The harness loads a project's settings, agents and rules in a session
    started at the project's root, the folder it names the session's anchor
    (`session_guard`). A repository cloned into a folder below the one the
    session started in is the case this names. Outside any session, where no
    anchor is set, and in a session started at the root, it says nothing.
    Called by `init` and `sync`, under `--dry-run` too, so it speaks of what
    they write.
    """
    anchor = session_guard.session_anchor()
    if anchor is None or _same_folder(Path(anchor), target_root):
        return
    click.echo()
    click.echo(
        f"⚠ WARNING: this session's project folder is {anchor}, not {target_root}.\n"
        f"       The harness will not load the settings, agents and rules `pkit {command}`\n"
        f"       writes there until a session starts at {target_root}."
    )


# --- Filesystem primitives (each respects ctx.dry_run) -------------------


def _mkdir(path: Path, ctx: InstallContext) -> None:
    if ctx.dry_run:
        return
    path.mkdir(parents=True, exist_ok=True)


def _copy_file(src: Path, dst: Path, ctx: InstallContext, *, executable: bool = False) -> None:
    if ctx.dry_run:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if executable:
        mode = dst.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        dst.chmod(mode)


def _copy_tree(src: Path, dst: Path, ctx: InstallContext, *, overwrite: bool = False) -> None:
    if ctx.dry_run:
        return
    if overwrite:
        # Sync mode: refresh in place through the ownership-aware primitive
        # so renamed/removed source files don't linger as orphans, without a
        # bulk `rmtree` first. The callers only point us at purely kit-owned
        # trees (`core/`, adapter `settings/core/`) — nothing here is
        # adopter-owned, so `nothing_owned` makes this a plain overwrite +
        # orphan-prune (equivalent to the prior rmtree + copytree, but never
        # destroying before copying). One copy mechanic, shared with the
        # capability refresh (per COR-001 / the tree-refresh ADR).
        treecopy.refresh_owned_tree(src, dst, is_owned=treecopy.nothing_owned)
        return
    # Init mode: fresh copy. copytree raises FileExistsError if dst already
    # exists — that raise is load-bearing (re-running init is the structural
    # error COR-004 specifies), so it is preserved untouched. It leaves out
    # Python's caches, as the refresh does (one rule, `treecopy`).
    shutil.copytree(src, dst, ignore=treecopy.ignore_python_caches)


def _write_text(path: Path, content: str, ctx: InstallContext) -> None:
    if ctx.dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _touch(path: Path, ctx: InstallContext) -> None:
    if ctx.dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)


def _remove_file(path: Path, ctx: InstallContext, *, label: str | None = None) -> None:
    if ctx.dry_run:
        click.echo(f"  {'would remove':<12} {label or path}")
        return
    path.unlink()
    click.echo(f"  {'removed':<12} {label or path}")
