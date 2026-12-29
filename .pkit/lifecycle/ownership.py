"""Tier-ownership predicates the lifecycle layer owns (per COR-031 / ADR-051).

**Stdlib only at module level.** The packaging build hook loads this file by
path in an isolated build environment where third-party packages are not
importable, so every non-stdlib import must stay inside the function that
needs it (see :func:`_load_yaml`). `test_ownership_has_no_third_party_module_level_import`
enforces it.

**Propagated neutral code, not an area's content.** This module owns the
project's ownership questions — *is this path the kit's to manage, so an agent
may not claim write authority over it?* (:func:`is_sync_managed`) and *is this
path adopter-owned by tier alone?* (:func:`is_adopter_owned_by_tier`) — for
every consumer that needs one of them. Note the first despite its name: `pkit
sync` does not call it, and never has. Sync decides what it writes through the
copy path's own ownership handling; this predicate's one production consumer is
the ADR-051 write-authority guard. The name invited the other reading and cost
a misfiled report (#823), so read the question, not the identifier. The two are
deliberately distinct: the first additionally depends on capability
*registration* and treats everything outside `.pkit/` as not-its, so a caller
asking about tier must not read it off it. The guard itself asks a wider
question built on the first, *does this grant reach what sync overwrites?*
(:func:`grant_reaches`), and this module also says which categories it binds
(:func:`bound_categories`), so a resolver passes a category and asks (ADR-088
point 7). A third, *does this path arrive
here as a synced copy?* (:func:`is_synced_copy`), is the one documentation
places ask; it asks a capability's origin, then builds on the first. Each
answer has exactly one definition here; what matters is that no consumer
re-derives either, not that there is only one question. It lives here (in-tree,
propagated) rather than in `src/project_kit/`
for the reason ADR-003 records: an adapter's deploy resolver runs *in the
adopter's tree*, where the global `pkit` runtime is not importable. Code both
the backbone CLI and a propagated adapter script can import is the only home
that keeps **one** definition of each. ADR-051 requires exactly that: a
per-adapter re-derivation would fork the ownership predicate and silently skip
the check on any future harness. The packaging build hook is the same lesson at
a different altitude — the wheel manifest carried its own idea of which paths
were adopter-owned, disagreed with this module, and nothing could notice
(#813).

Dependency direction is inward, as in ADR-003: the backbone CLI imports this,
each adapter's resolver imports this, and this module imports neither.

**The one rule for comparing a repository path** (:func:`repository_path`,
ADR-110 point 1). Every part that compares a value the agents overlay gives as
a path compares by it, and by no rule of its own. It works on the entry's text
alone, follows none of its links and asks nothing of what the tree holds; only
the root the caller gives is resolved. It loads nothing, so the packaging
build's isolated load answers it as it answers the tier predicate.

**What a capability's agent names** is read through the agents area's reader of
overlay values, `.pkit/agents/overlay_values.py`, the one reader of which entry
names a category. This module loads it lazily, from the agents area of the tree
it sits in, and only where it reads which categories a capability's agent names
in `owns` (:func:`capability_agent_categories`). That reader never loads this
module. Where it cannot be loaded, this module raises :class:`CategoriesUnread`
rather than answer with core's categories alone, which would leave a
capability's agent's grant unchecked.

:func:`is_sync_managed` is *conservative under `.pkit/`*: everything the kit tree
holds reads as the kit's unless it falls in an enumerated adopter-owned
carve-out. A false "not the kit's" is the costlier error — it hands an agent
write authority over content the next refresh overwrites — which is why the
bias points this way. But the other direction was understated here as costing
only "a rejected overlay entry the adopter can re-point": when the misjudged
path is the adopter's *own* file, there is nowhere else to point and they are
locked out of it (#823). The bias stays; it is only safe while the map is right
about the adopter's tier.

Not to be confused with `capabilities._is_kit_propagated_path`, which answers a
different question (*is this text kit's own example prose?*, for citation
scanning) and deliberately ignores capability origin.
"""

from __future__ import annotations

import functools
import importlib.util
import sys
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from types import ModuleType

# Capability origin (COR-031), duplicated from the lifecycle vocabulary as plain
# strings so this module stays import-free. These are wire values in
# `.pkit/manifest.yaml`, not internal constants — they cannot drift without a
# manifest schema change.
ORIGIN_KIT_SHIPPED = "kit-shipped"
ORIGIN_INCUBATED_IN_REPO = "incubated-in-repo"
ORIGIN_EXTERNALLY_SOURCED = "externally-sourced"  # COR-041: pulled whole, at a pin

# Overlay categories a **core** record introduces that carry *write* authority
# (they appear in a core agent's `owns:`) and name paths only the adopter can
# enumerate. Three properties follow from that, and every consumer reads them
# from here:
#
#   1. Entries are checked against `grant_reaches` — the no-shared-files
#      invariant at the agent surface (ADR-051 Decision point 2, ADR-088 point 7).
#   2. The category has **no conventional default**: core cannot guess an
#      adopter's layout, so `pkit agents adopt` cannot serve it and the honest
#      remediation is `pkit agents reconcile --write` (ADR-051 Implications).
#   3. It ships as an explicit empty list, which resolves to an empty `owns:`
#      and deploys the agent **inert** (a bare or absent key does not resolve
#      and the agent is skipped instead).
#
# Single-consumer by convention (ADR-051 Decision point 7): each entry here is
# referenced by exactly the one agent whose record introduced it. A *core* agent
# citing a write-carrying category some other record introduced is a review-time
# red flag. Adopter-defined categories are not listed here and stay the
# adopter's to share across their own agents.
#
# Point 7's test binds these and, beside them, every category in the `owns` of
# an agent a capability ships (`bound_categories`, ADR-088 point 7).
WRITE_CARRYING_CATEGORIES: frozenset[str] = frozenset(
    {
        "process-authoring-targets",  # ADR-051 — the `process-author` agent's teeth
    }
)

# The mark of a category a capability declares: its name, then this, then a word
# of its own (COR-073 point 1). No component's name and no category of core's or
# a project's holds it, so the dot alone tells a capability's category apart.
CAPABILITY_CATEGORY_SEPARATOR = "."

# The characters that make an overlay entry a glob. Point 7's test reads a glob as
# the folder that holds its first glob character (ADR-088 point 7).
_GLOB_CHARACTERS = "*?["

# Overlay categories that have a conventional folder, the ones `pkit agents
# adopt` can fill: it creates the folder and records it (COR-049 point 4). The
# backbone keeps each one's sub-path in `docs_roots.CONVENTIONAL_SUBPATHS`; the
# names are held here as well because the deploy resolver, which runs where the
# backbone is not importable, names `adopt` only for these. A test pins the two
# equal. Every other undefined category, a project's own among them, has no
# folder for `adopt` to create (#2469).
CONVENTIONAL_FOLDER_CATEGORIES: frozenset[str] = frozenset(
    {
        "architecture-docs",
        "adr-records",
    }
)

# Adopter-owned files that sit directly under `.pkit/` rather than inside an
# area's `project/` tree. Each is written by the lifecycle or by the adopter,
# never propagated from kit source, so the conservative default below must not
# claim them.
_ADOPTER_OWNED_KIT_FILES: frozenset[str] = frozenset(
    {
        "manifest.yaml",  # install-state: recorded backbone version + registry.
        "version-pin",  # the adopter's per-project version pin (ADR-049).
        ".gitignore",  # regenerated per-adopter from runtime_ignore (ADR-009).
    }
)

# Files of the rules area that are no synced copy of `core.md`'s kind: the project's
# own `project.md`, and the capabilities' rules index, `capabilities.md`, which the
# lifecycle renders for each project from what is installed, as it renders
# `.gitignore` (ADR-076 point 2). Neither is propagated from the methodology's source,
# and the packaging leaves the source's own out of the bundle.
_PROJECT_RULES_FILES: frozenset[str] = frozenset(
    {
        "project.md",  # the project's own operational rules (COR-014).
        "capabilities.md",  # rendered per project from the installed capabilities (ADR-076).
    }
)

# Scratchpad state folders are adopter-owned per COR-012: init stubs them, sync
# never touches their contents.
_SCRATCHPAD_STATE_DIRS: frozenset[str] = frozenset({"active", "done", "dropped"})


def _load_yaml(text: str):
    """Parse YAML, importing the parser lazily.

    Deliberately not a module-level import. The tier predicate
    (:func:`is_adopter_owned_by_tier`) is pure string logic, and the packaging
    build hook loads this module in an isolated build environment where no
    third-party runtime dependency is installed. Only the manifest read below
    needs a parser, so only that path pays for one — a pure predicate should not
    require a YAML library to import.
    """
    from ruamel.yaml import YAML  # lazy by design — see the docstring above

    return YAML(typ="safe").load(text)


# --- the predicates ----------------------------------------------------------


def is_adopter_owned_by_tier(rel_posix: str) -> bool:
    """True when a `.pkit/`-relative path is adopter-owned *by tier alone*.

    The registration-independent half of :func:`is_sync_managed`: it answers
    "does this path sit on the project side of the no-shared-files split?"
    without consulting any manifest, any origin, or any adopter's tree.

    Two consumers need exactly this, and they must not disagree:

    * **Packaging.** A distribution may carry kit-owned capability *source* (a
      distribution medium, ADR-033) but must never carry the source project's
      own project-side state — that is how one project's config, activation
      switches and audit journals reached every adopter (#811 / #812).
    * **The test that keeps packaging honest**, which asserts the built
      distribution contains no such path.

    Why not `is_sync_managed` for those two: it also returns False for
    everything *outside* `.pkit/` (so `src/`, which legitimately ships, reads as
    "not managed"), and for capability content whose origin is unregistered —
    neither of which is a statement about tier. A packaging rule keyed on it
    would either reject legitimate content or depend on the build machine's
    manifest state.

    `rel_posix` is a FILE path relative to `.pkit/` (e.g.
    `capabilities/pm/project/x.yaml`). That precondition is load-bearing: the
    depth-free `project/` case reads every part *except the last*, so handing
    it a directory path that names the tier itself — `agents/project` —
    answers False, while the bare top-level `project` answers True through an
    earlier case. (Other cases do read the final part: `rules/project.md` and
    the top-level-file set are matched by name, and `scratchpad/active`
    answers True as a directory. The precondition is about the `project/`
    case, which is the one a packaging caller leans on.) A
    caller asking "is this directory the adopter's tier?" is asking a
    different question and must not use this predicate to answer it.
    """
    parts = [p for p in rel_posix.strip("/").split("/") if p]
    if not parts:
        return False
    # Adopter-owned top-level files (install state, version pin, .gitignore).
    if len(parts) == 1 and parts[0] in _ADOPTER_OWNED_KIT_FILES:
        return True
    # `.pkit/project/` and `.pkit/<area>/project/`.
    if parts[0] == "project":
        return True
    if parts[0] == "rules" and len(parts) == 2 and parts[1] in _PROJECT_RULES_FILES:
        return True
    if parts[0] == "scratchpad" and len(parts) > 1 and parts[1] in _SCRATCHPAD_STATE_DIRS:
        return True
    # A `project/` directory ANYWHERE under `.pkit/` is the adopter tier for
    # THIS predicate. Depth is not part of the rule: today that covers
    # `<area>/project/` (depth 1), `capabilities/<name>/project/` (depth 2)
    # and `adapters/<harness>/settings/project/` (depth 3), and it will cover
    # whatever nesting an area adopts next without another edit here.
    #
    # This deliberately DIFFERS from `_ADOPTER_TIER_DIRS`, which `is_sync_managed`
    # uses: that rule is positional, so a `project/` directory inside a kit-owned
    # refresh root (`agents/core/project/…`) is the kit's there and the adopter's
    # here. No such path exists today. Reconciling the two — one tier definition
    # behind both predicates — is #838; do not read this comment as endorsing the
    # depth-free rule for ownership generally.
    #
    # This was originally written as two positional cases and MISSED the
    # depth-3 adapter settings — so the wheel kept shipping this project's own
    # permission allow-list (`Bash(uv:*)`, `Bash(ruff:*)`, …) into every
    # adopter, the exact defect #813 exists to close, while the sdist's
    # `**/project` glob excluded it. Two artifacts of one version disagreeing by
    # rule is how the miss surfaced. The Claude Code adapter's own README
    # (`.pkit/adapters/claude-code/README.md`, not the area-level one) is
    # explicit that this tier is "the adopter's project-specific additions".
    if "project" in parts[:-1]:
        return True
    return False


# The adopter's tier, declared by POSITION. Depth is not the rule (#823) — and
# neither is the bare presence of a `project` component. The boundary is a
# property of where the copy paths draw their ownership line, and they draw it
# at exactly these five places — keep this list and the tuple below in step:
#
#   `install.py` `_install_area`     -> `.pkit/project/`, `.pkit/<area>/project/`
#                                       (`project` is in its unconditional
#                                       `_handled` set, for EVERY area including
#                                       `adapters`)
#   `install.py` component registry  -> `.pkit/adapters/<harness>/project/`, the
#                                       per-component manifest it writes there
#                                       (the component registry writes it;
#                                       `upgrade.py` reads it)
#   `install.py` `_install_adapter`  -> the adapter settings pair (seeded on init,
#                                       never written on sync)
#   `capabilities.py` `_capability_owned` -> a capability's TOP-LEVEL `project/`,
#                                       pinned verbatim by ADR-012 Decision 2
#
# A `project/` component at no declared position sits inside a kit-owned refresh
# root — `<area>/core/`, `<area>/_defs/`, or below a capability's top level — and
# is overwritten and orphan-pruned like any other kit content. Calling such a
# path the adopter's would hand an agent write authority over content the next
# refresh deletes. Note this is about *position*, not nesting depth: the adapter
# entries above are deep and are still the adopter's.
#
# Each position is pinned by `test_the_two_predicates_agree_on_paths_this_repo_does
# _not_have`, which declares its paths rather than discovering them — so deleting
# an entry here fails a test rather than silently narrowing the adopter's tier.
# That test exists because the real-tree walk could not see the adapter positions:
# project-kit is the source repo and has no `.pkit/adapters/<name>/project/`.
#
# Why enumeration rather than a depth-free `"project" in parts` test: under that
# test `agents/core/project/notes.md` carries two tier markers claiming opposite
# owners, so COR-001's exactly-one-owner invariant needs a precedence rule — and
# no precedence rule reproduces the copy paths. First-marker-wins gets
# `agents/core/project/` right and `capabilities/pm/schemas/project/` wrong;
# last-marker-wins gets both wrong. An enumeration cannot contradict itself.
_ADOPTER_TIER_DIRS: tuple[tuple[str, ...], ...] = (
    ("project",),
    ("*", "project"),  # `.pkit/<area>/project/`, adapters included
    ("capabilities", "*", "project"),
    ("adapters", "*", "project"),  # per-component manifest (install.py)
    ("adapters", "*", "settings", "project"),
)

# `("*", "project")` must not swallow `capabilities`, whose second component is a
# capability NAME rather than an area subdir; `("capabilities", "*", "project")`
# above states that position properly. Adapters are deliberately NOT excluded:
# an earlier revision skipped them too and thereby *narrowed* the tier, flipping
# `.pkit/adapters/project/` from the adopter's to the kit's — the #823 defect one
# directory over. `_install_area` puts `project` in its unconditional `_handled`
# set for every area including `adapters`, so the kit never writes or prunes
# there, and COR-003 gives every area a `project/` sibling. A hypothetical
# adapter *named* `project` would collide with the area tier; the methodology's
# own convention is what forbids that name, not this rule.
_AREAS_EXCLUDED_FROM_WILDCARD: frozenset[str] = frozenset({"capabilities"})


def _on_adopter_tier(parts: list[str]) -> bool:
    """True when *parts* names an adopter tier directory, or anything inside it.

    *parts* is a `.pkit/`-relative component list. Matching is by **prefix**, so
    the tier directory itself answers True as well as its contents — which the
    write-authority consumer needs, since overlay entries are usually
    directories rather than files.
    """
    for pattern in _ADOPTER_TIER_DIRS:
        if len(parts) < len(pattern):
            continue
        if pattern == ("*", "project") and parts[0] in _AREAS_EXCLUDED_FROM_WILDCARD:
            continue
        if all(want in ("*", have) for want, have in zip(pattern, parts, strict=False)):
            return True
    return False


def is_sync_managed(target_root: Path | str, raw_path: str) -> bool:
    """True when *raw_path* is kit-owned content the adopter must not claim.

    **Despite the name, `pkit sync` does not call this.** Sync decides what it
    writes through the copy path's own ownership handling — adopter-owned files
    are seeded only when absent and never overwritten — so a wrong answer here
    does not put an adopter's file at risk. The one production consumer is the
    agent-overlay write-authority check (ADR-051): a write-carrying category may
    not name content the kit owns.

    That matters because the name misleads in a specific, costly way. #823 was
    filed as "sync will overwrite the adopter's settings", reasoning from this
    name and this docstring; the measured consequence was the opposite — an
    adopter locked out of granting write authority over their own file. Read
    this as *is this the kit's to manage?*, and when reporting a defect in it,
    measure the consumer rather than the name.

    *raw_path* is an overlay entry as written — target-root-relative (the normal
    form), absolute, with or without a trailing slash. An entry that resolves
    outside the tree is not sync-managed (it is simply not the kit's).

    The tier map, in the order it is applied:

    - Anything outside `.pkit/` — adopter territory, never propagated.
    - The adopter tier at any of its **declared positions** (`_ADOPTER_TIER_DIRS`,
      checked before the capabilities branch below, which is why that branch's
      own `project/` case is now an unreachable restatement) — `.pkit/project/`,
      `.pkit/<area>/project/` (adapters included),
      `.pkit/capabilities/<name>/project/`,
      `.pkit/adapters/<harness>/project/` (the per-component manifest) and
      `.pkit/adapters/<harness>/settings/project/` — plus
      `.pkit/rules/project.md`, the capabilities' rules index
      `.pkit/rules/capabilities.md`, `.pkit/scratchpad/{active,done,dropped}/` and
      the adopter-owned top-level files above: the project side of the
      no-shared-files split (COR-001). A `project/` component elsewhere is
      *inside* a kit-owned refresh root and is not the adopter's. This step
      answers a capability's `project/` tree too — adopter-owned **by tier**,
      admissible even when the capability itself is kit-shipped (ADR-051) —
      which is why the capability branch's own copy of that case never runs.
    - `.pkit/capabilities/<name>/…` — sync-managed only when the
      capability is *registered* with origin `kit-shipped`. An
      `incubated-in-repo` capability is the adopter's own (COR-031 D1), and one
      that is **not registered at all** — a just-authored subtree in the
      bootstrap window — has nothing managing it either.
    - Everything else under `.pkit/` — sync-managed (core areas included).
    """
    root = Path(target_root)
    rel = _relative_posix(root, raw_path)
    if rel is None:
        return False

    parts = rel.split("/")
    if parts[0] != ".pkit":
        return False
    if len(parts) == 1:
        return False  # `.pkit` itself is a container, not content.

    if len(parts) == 2 and parts[1] in _ADOPTER_OWNED_KIT_FILES:
        return False
    if parts[1] == "project":
        return False  # `.pkit/project/` — the adopter's own config tree.
    # The adopter tier, by POSITION. Checked before the capabilities dispatch, so
    # `capabilities/<name>/project/` is answered here rather than there. What keeps
    # a capability literally *named* `project` from being misread is not the
    # ordering — that is what exposes it — but `_AREAS_EXCLUDED_FROM_WILDCARD`
    # holding `capabilities` out of the `("*", "project")` pattern.
    if _on_adopter_tier(parts[1:]):
        return False
    if parts[1] == "capabilities":
        return _capability_path_is_sync_managed(root, parts)
    if len(parts) == 3 and parts[1] == "rules" and parts[2] in _PROJECT_RULES_FILES:
        return False  # project.md, the project's own, and the index rendered for it.
    if parts[1] == "scratchpad" and len(parts) >= 3 and parts[2] in _SCRATCHPAD_STATE_DIRS:
        return False
    return True


def sync_managed_offences(target_root: Path | str, category: str, values: list[str]) -> list[str]:
    """The entries of *category* that reach what sync overwrites (ADR-088 point 7).

    A resolver passes the category and its values, and asks: this module alone
    decides whether the test binds the category (`bound_categories`) and which
    entries it refuses (`grant_reaches`), so no adapter derives either. Empty for
    a category the test does not bind: an agent legitimately *reads* kit-shipped
    paths through a read-carrying category.
    """
    if category not in bound_categories(target_root):
        return []
    return [v for v in values if grant_reaches(target_root, v)]


def bound_categories(target_root: Path | str) -> frozenset[str]:
    """The categories point 7's test binds, in any channel of any definition.

    Core's write-carrying categories, and each category in the `owns` of an agent
    a capability ships, whatever the capability's origin, declared or not
    (COR-073 point 2). The capability's definition decides it, so a project's
    definition of the same name, which wins at the deploy, is bound as well, as
    is any other definition that names the category.
    """
    return WRITE_CARRYING_CATEGORIES | capability_agent_categories(target_root)


def capability_agent_categories(target_root: Path | str) -> frozenset[str]:
    """Each category the `owns` of an agent a capability ships names, read from
    every capability folder in the tree.

    An agent is found as the deploy finds it: `agents/<name>.md`, or
    `agents/<name>/<name>.md`. Which categories a definition names is the agents
    area's reader of overlay values' answer, loaded from this module's own tree;
    a definition whose front matter does not read names nothing. Raises
    :class:`CategoriesUnread` where that reader cannot be loaded, and only where
    some capability ships an agent.
    """
    caps = Path(target_root) / ".pkit" / "capabilities"
    if not caps.is_dir():
        return frozenset()
    found: set[str] = set()
    for capability in sorted(p for p in caps.iterdir() if p.is_dir()):
        agents = capability / "agents"
        if not agents.is_dir():
            continue
        for entry in sorted(agents.iterdir()):
            source = entry / f"{entry.name}.md" if entry.is_dir() else entry
            if source.suffix != ".md" or not source.is_file():
                continue
            reader = _overlay_values()
            try:
                text = reader.front_matter_text(source.read_text(encoding="utf-8"))
                front = _load_yaml(text) if text is not None else None
            except Exception:
                continue  # a definition that does not read names nothing
            found.update(
                named.category for named in reader.named_categories(front) if "owns" in named.fields
            )
    return frozenset(found)


class CategoriesUnread(Exception):
    """Which categories a capability's agent names cannot be told: the agents
    area's reader of overlay values cannot be loaded. The message names it, why,
    and the fix."""


def grant_reaches(target_root: Path | str, raw_path: str) -> bool:
    """True when the grant *raw_path* reaches what sync overwrites (ADR-088 point 7).

    A grant may not reach content :func:`is_sync_managed` counts as the
    methodology's, nor a registered externally-sourced capability's folder
    outside its `project/` (COR-041). *Reach* means that either path holds the
    other, as the exactly-one-owner check reads overlap (ADR-051 point 3): a
    grant of `.pkit/` or of the repository's root lets the agent write every
    file below it. A glob is read as the folder that holds its first glob
    character. An entry that is empty, or lies outside the repository, reaches
    nothing of the methodology's.
    """
    root = Path(target_root)
    parts = _grant_parts(root, raw_path)
    if parts is None:
        return False
    if _holds_sync_managed(parts):
        return True
    if is_sync_managed(root, "/".join(parts)):
        return True
    return _reaches_externally_sourced(root, parts)


# --- synced copies -----------------------------------------------------------
#
# A third question, beside the two above: *does this path arrive here as a
# copy?* — written by a sync from the methodology's source, or pulled whole
# from the external source a capability is pinned to (COR-041). Documentation places ask it
# (living-docs DEC-001 point 1): a synced copy is never a place, so that a sync
# never shows up as friction in the project's own history. It is not the
# write-authority question — in the methodology's own source repository the
# kit's trees stay the kit's to manage (ADR-051), yet none of them is a copy,
# because the tree *is* the source a sync would copy from (ADR-055 point 3). An
# externally-sourced capability is authored in another repository, so its
# files are a copy in every repository, the methodology's source included.

# The methodology's source repository, told apart the way the entry-point router
# tells it (`project_kit.router.is_source_checkout`): the package source beside
# the `.pkit/` tree. An adopter has `.pkit/`, never the package source. The
# in-tree dispatcher is not a marker — a checkout whose dispatcher was deleted
# is still the source. The source repository is the one whose `.pkit/` is the
# methodology's own tree (ADR-059 in project-kit's architecture decisions). The
# tool recognises it by sync's self-host test, which this module cannot ask: it
# cannot import the tool that knows which code is running. These markers are
# the tree side's test, and the router's first route keeps the two answers
# equal. The paths are this distribution's literals, listed in the lifecycle
# README's "The methodology's literals". Tests hold this copy to the router's
# markers and to sync's own decision.
_SOURCE_MARKERS: tuple[tuple[str, ...], ...] = (
    ("src", "project_kit", "__init__.py"),  # a file: the package source
    (".pkit",),  # a directory: the methodology's tree
)


def is_methodology_source(target_root: Path | str) -> bool:
    """True when *target_root* is the methodology's own source repository.

    There sync propagates nothing — its self-host path re-runs the deploy
    primitives only — so no tree authored in it is a synced copy. An
    externally-sourced capability is authored elsewhere, so `is_synced_copy`
    asks its origin before this test.
    """
    root = Path(target_root)
    package, tree = (root.joinpath(*marker) for marker in _SOURCE_MARKERS)
    return package.is_file() and tree.is_dir()


def is_synced_copy(target_root: Path | str, raw_path: str) -> bool:
    """True when *raw_path* arrives in this repository as a synced copy.

    Keyed on origin, never on the path. A path is a synced copy in two cases:

    - It lies in a registered `externally-sourced` capability's subtree,
      outside its `project/` tier, in any repository (COR-041). The capability
      is authored in another repository and brought to its pin here, so even
      the methodology's source holds it as a copy.
    - It is sync-managed — a backbone tree, or a registered `kit-shipped`
      capability's subtree outside its `project/` tier (`is_sync_managed`) —
      *and* this repository is not the methodology's source
      (`is_methodology_source`), where those trees are authored.

    An `incubated-in-repo` or unregistered capability is never a copy
    (COR-031 D1). *raw_path* is a path as an overlay entry or a configuration
    value writes it, not a glob.
    """
    if _is_externally_sourced(Path(target_root), raw_path):
        return True
    return is_sync_managed(target_root, raw_path) and not is_methodology_source(target_root)


def _is_externally_sourced(root: Path, raw_path: str) -> bool:
    """True when *raw_path* lies in a registered `externally-sourced`
    capability's subtree, outside its `project/` tier (the consumer's, ADR-040).
    """
    rel = _relative_posix(root, raw_path)
    if rel is None:
        return False
    parts = rel.split("/")
    if len(parts) < 3 or parts[0] != ".pkit" or parts[1] != "capabilities":
        return False
    if _on_adopter_tier(parts[1:]):
        return False
    return _registered_capability_origin(root, parts[2]) == ORIGIN_EXTERNALLY_SOURCED


# --- messages ----------------------------------------------------------------
#
# Message text lives beside the predicate so every harness's resolver reports
# the same rejection in the same words, for the same reason the predicate is
# shared: a per-adapter copy drifts.


def rejection_message(category: str, offences: list[str]) -> list[str]:
    """Lines explaining why *offences* cannot appear in *category*.

    First line is the one-line reason (a resolver may use it as a status);
    the rest is remediation.
    """
    listed = ", ".join(offences)
    return [
        f"category <{category}> names path(s) that reach sync-managed content: {listed}",
        f"<{category}> grants write authority, so no path in it may lie in, or hold, what "
        "`pkit sync` overwrites, nor a capability pulled from an external source.",
        "Fix: list in its place the files and folders the agent writes, in",
        "     .pkit/agents/project/overlay.yaml, then re-run `pkit sync`.",
    ]


def undefined_category_remediation(category: str) -> list[str] | None:
    """Remediation lines for an *undefined* category with no conventional folder, or None.

    None means "this category has a conventional folder; the generic
    `pkit agents adopt` advice applies". Any other category has no folder for
    `adopt` to create, so the lines name what works instead (#2469). A
    capability's category, told by its dot alone, is filled by the commands that
    write its default (ADR-088 point 6). For a write-carrying category that is
    structural — core cannot enumerate the adopter's paths (ADR-051
    Implications) — and `reconcile --write` fills it with an empty list; for the
    rest, the project sets the paths itself.
    """
    if CAPABILITY_CATEGORY_SEPARATOR in category:
        return [
            f"<{category}> is a capability's category: its install writes the default the",
            "capability declares for it, and so do the fill commands.",
            "Fix: run `pkit agents reconcile` to see what it would write, then",
            "     `pkit agents reconcile --write` or `pkit agents adopt <agent>`,",
            "     then re-run `pkit sync`.",
        ]
    if category in WRITE_CARRYING_CATEGORIES:
        return [
            f"`pkit agents adopt` cannot serve <{category}> — it names paths only you",
            "can enumerate, so there is no conventional default to create.",
            "Fix: run `pkit agents reconcile --write` (it fills the category with an",
            "     empty list — the agent then deploys inert), then list your own paths",
            "     in .pkit/agents/project/overlay.yaml and re-run `pkit sync`.",
        ]
    if category in CONVENTIONAL_FOLDER_CATEGORIES:
        return None
    return [
        f"<{category}> has no conventional folder to create.",
        "Fix: set its paths in .pkit/agents/project/overlay.yaml, or run",
        "     `pkit agents reconcile --write` to add a commented stub and set them",
        "     there, then re-run `pkit sync`.",
    ]


# --- internals ---------------------------------------------------------------


#: What :func:`repository_path` answers for the repository's root itself.
REPOSITORY_ROOT = "."


def repository_path(target_root: Path | str, raw_path: str) -> str | None:
    """*raw_path*, a path as the agents overlay or a configuration value writes it,
    as the one rule every part compares such a path by normalises it (ADR-110
    point 1): a POSIX path relative to the repository's root, `.` for the root
    itself, or None where it names no path in the repository.

    The rule works on the entry's text, follows none of its links, and asks
    nothing of whether the path exists:

    - surrounding whitespace is removed;
    - empty and `.` segments are dropped, so a leading `./`, a trailing `/` and a
      doubled `/` go;
    - a `..` segment removes the segment before it;
    - a path written absolute is taken relative to the repository's root where,
      after the segments above, it lies within that root as the caller gives it
      or with its links followed, the one thing the rule resolves.

    An empty text, and a path that a `..` or an absolute form places outside the
    root, is None. A backslash is a character of the path, never a separator. The
    rule normalises no glob.
    """
    text = raw_path.strip()
    if not text:
        return None
    absolute = text.startswith("/")
    parts: list[str] = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                if absolute:
                    continue  # `/..` is `/`
                return None  # escapes the repository
            parts.pop()
            continue
        parts.append(part)
    if absolute:
        written = PurePosixPath("/", *parts)
        for top in _root_forms(Path(target_root)):
            if written == top:
                return REPOSITORY_ROOT
            if top in written.parents:
                return written.relative_to(top).as_posix()
        return None
    return "/".join(parts) or REPOSITORY_ROOT


def _root_forms(root: Path) -> list[PurePosixPath]:
    """The repository's root as the caller gives it, made absolute, and with its
    links followed."""
    forms = [PurePosixPath(root.absolute().as_posix())]
    try:
        resolved = PurePosixPath(root.resolve().as_posix())
    except OSError:
        return forms
    if resolved not in forms:
        forms.append(resolved)
    return forms


def _relative_posix(root: Path, raw_path: str) -> str | None:
    """An overlay entry by the rule for comparing paths, or None where it is empty,
    names the root itself, or lies outside *root*: in each case there is no
    content of the kit tree it names."""
    rel = repository_path(root, raw_path)
    return None if rel in (None, REPOSITORY_ROOT) else rel


def _grant_parts(root: Path, raw_path: str) -> list[str] | None:
    """A grant as root-relative path components, by the rule for comparing paths,
    a glob read as the folder that holds its first glob character: `[]` for the
    root, None for an empty entry or one outside the repository."""
    text = raw_path.strip()
    if not text:
        return None
    first = min((i for i in (text.find(c) for c in _GLOB_CHARACTERS) if i >= 0), default=-1)
    if first >= 0:
        head = text[:first]
        folder = head if head.endswith("/") else head.rpartition("/")[0]
        text = folder or "."
    rel = repository_path(root, text)
    if rel is None:
        return None
    return [] if rel == REPOSITORY_ROOT else rel.split("/")


def _holds_sync_managed(parts: list[str]) -> bool:
    """True when the path *parts* names strictly holds what sync overwrites.

    Only the repository's root and `.pkit/` do. Every core area under `.pkit/` is
    the methodology's, so both always hold some of it. Below them, a path
    :func:`is_sync_managed` answers False for never holds one it answers True for:
    the adopter's tier, its files and an unmanaged capability's subtree hold only
    content of the same owner. A test walks this tree to keep that so.
    """
    return parts in ([], [".pkit"])


def _reaches_externally_sourced(root: Path, parts: list[str]) -> bool:
    """True when *parts* lies in, or holds, a registered externally-sourced
    capability's folder outside its `project/` (COR-041)."""
    if len(parts) >= 3:
        return _is_externally_sourced(root, "/".join(parts))
    if parts not in ([], [".pkit"], [".pkit", "capabilities"]):
        return False
    return ORIGIN_EXTERNALLY_SOURCED in _registered_capability_origins(root).values()


# The agents area's reader of overlay values, in the tree this module sits in:
# `<root>/.pkit/lifecycle/ownership.py` → `<root>/.pkit/agents/overlay_values.py`.
_OVERLAY_VALUES = Path(__file__).resolve().parents[1] / "agents" / "overlay_values.py"

# The reader once loaded: loaded on the first question that needs it, never at
# this module's level.
_overlay_values_loaded: list[ModuleType] = []


def _overlay_values() -> ModuleType:
    """The agents area's reader of overlay values, loaded lazily from its file,
    writing no bytecode into the tree. Raises `CategoriesUnread`."""
    if _overlay_values_loaded:
        return _overlay_values_loaded[0]
    why = None
    module = None
    if not _OVERLAY_VALUES.is_file():
        why = "it is not there"
    else:
        spec = importlib.util.spec_from_file_location("pkit_agents_overlay_values", _OVERLAY_VALUES)  # noqa: TID251  # the overlay's reader lies in the .pkit tree, no installed package
        if spec is None or spec.loader is None:
            why = "it cannot be loaded"
        else:
            module = importlib.util.module_from_spec(spec)
            previous = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                spec.loader.exec_module(module)
            except Exception as exc:
                why = f"it cannot be loaded: {exc}"
            finally:
                sys.dont_write_bytecode = previous
    if why is None and not callable(getattr(module, "named_categories", None)):
        why = "it has no named_categories"
    if why is not None or module is None:
        raise CategoriesUnread(
            "cannot tell which categories a capability's agent names in `owns`, so the "
            f"check of write grants cannot tell which categories it binds: the reader of "
            f"overlay values at {_OVERLAY_VALUES} ({why}). Fix: run `pkit sync`, which "
            "copies it with this module."
        )
    _overlay_values_loaded.append(module)
    return module


def _capability_path_is_sync_managed(root: Path, parts: list[str]) -> bool:
    """Origin-aware verdict for a path under `.pkit/capabilities/`."""
    if len(parts) < 3:
        return True  # `.pkit/capabilities/` itself — the kit-owned container.
    # Unreachable today: `_on_adopter_tier` answers `capabilities/<name>/project/`
    # before `is_sync_managed` dispatches here. Kept as a local restatement of the
    # invariant, so a future reordering cannot silently drop it — and deliberately
    # NOT widened past the top level, which ADR-012 D2 pins as the capability rule.
    if len(parts) >= 4 and parts[3] == "project":
        return False  # adopter tier inside any capability, whatever its origin.
    origin = _registered_capability_origin(root, parts[2])
    if origin is None:
        return False  # not registered — nothing reconciles it against source.
    return origin == ORIGIN_KIT_SHIPPED


def _registered_capability_origin(root: Path, name: str) -> str | None:
    """A capability's recorded origin, or None when it is not registered.

    Reads the backbone manifest's component registry — lifecycle-owned
    install-state, which is where origin lives (COR-031 D2), never inside the
    capability's own subtree. The absent-origin default is `kit-shipped` (D2),
    but an absent *registration* is distinct and returns None: ADR-051 needs the
    bootstrap window (subtree authored, not yet registered) to read as
    adopter-owned, which the CLI's own `read_capability_origin` cannot express
    because it collapses both cases to `kit-shipped`.

    An unreadable manifest yields `kit-shipped` for every capability — the
    conservative direction, matching this module's bias.
    """
    origins = _registered_capability_origins(root)
    if origins is _UNREADABLE:
        return ORIGIN_KIT_SHIPPED
    return origins.get(name)


# What `_registered_capability_origins` answers for a manifest that does not read.
_UNREADABLE: Mapping[str, str] = {}


def _registered_capability_origins(root: Path) -> Mapping[str, str]:
    """Each registered capability's recorded origin, by name: empty where no
    manifest is, and `_UNREADABLE`, itself empty, where one does not read."""
    manifest = root / ".pkit" / "manifest.yaml"
    if not manifest.is_file():
        return {}
    try:
        text = manifest.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return _UNREADABLE
    return _origins_in(text)


@functools.lru_cache(maxsize=8)
def _origins_in(manifest_text: str) -> Mapping[str, str]:
    """`_registered_capability_origins`' answer for a manifest's text. Kept by the text,
    never by the path: a command asks about hundreds of files and parses the manifest
    once, and one that rewrites the manifest between two questions still gets the new
    answer."""
    try:
        data = _load_yaml(manifest_text) or {}
    except Exception:
        return _UNREADABLE
    if not isinstance(data, dict):
        return _UNREADABLE
    components = data.get("components") or []
    if not isinstance(components, list):
        return _UNREADABLE
    origins: dict[str, str] = {}
    for entry in components:
        if not isinstance(entry, dict) or entry.get("kind") != "capability":
            continue
        origins.setdefault(str(entry.get("name", "")), str(entry.get("origin", ORIGIN_KIT_SHIPPED)))
    return origins
