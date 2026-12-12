"""The release step — the sole main-only writer of version state (PRJ-002 D3).

A *release* consumes the pending changesets under `.changes/unreleased/`,
computes each tier's new version from the current state on `main`, writes
the version numbers, broadens kit-shipped components' `requires_backbone`
(the broaden moves here per PRJ-002 D4), raises the `requires_backbone` floor
of each component a changeset declares needs a backbone — the one the release
ships, or an already-shipped one the changeset names (also PRJ-002 D4) — and,
the same way, the floor of each `requires_capabilities` entry a changeset
declares for another capability, widens the entry's upper bound where a
changeset declares the dependent runs on the version the release writes, refuses
a release that would leave a range excluding a dependency's version, generates
the changelog, which states each raised floor and widened bound, and deletes the
consumed changesets. It cuts no tag: a final release is tagged once it lands, by
`pkit version tag` (PRJ-004; ADR-092 point 6). The files it writes are one list, `release_writes`,
which the changeset guard recognises a release diff by, beside the answer files
a release PR adds for the answers its writes need.

Cutover note (PRJ-002 D-implications): this module *adds* the release-
authority path; it does not retire `pkit version bump`. Both broaden
`requires_backbone` today (broadening is idempotent) — retiring the
in-branch bump is a downstream step once this path is trusted.

Layering follows the house convention (thin CLI shim, logic in a module):
everything here is unit-testable without Click; `cli.py` resolves context,
calls these functions, and translates errors.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from collections.abc import Callable, Collection, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any, cast

import click
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version

from project_kit import (
    answer_files,
    candidates,
    command_runner,
    default_branch,
    pull_request_landing,
    session_guard,
    versioning,
)
from project_kit.changesets import (
    BACKBONE,
    CAPABILITY_BOUND_FIELD,
    CAPABILITY_FLOOR_FIELD,
    FLOOR_FIELD,
    FLOOR_RELEASE,
    Changeset,
    Component,
    discover_components,
    load_changesets,
    parse_changeset_text,
    segment_rank,
    unreleased_dir,
)
from project_kit.manifest import BACKBONE_VERSION_KEY, COMPLETED_VERSION_KEY, set_state_line
from project_kit.migrations import _VERSION_DIR_RE, minor_of, parse_version_tuple
from project_kit.router import is_source_checkout

# Repo-root-relative path prefixes whose changes count as touching the
# backbone's surface, for the changeset guard. A heuristic — see the "Limits"
# section of `.pkit/release/README.md`. Kept as reviewable data, not buried
# in logic. Component (adapter/capability) subtrees are handled separately
# via each Component.subtree, and are excluded from these prefixes.
BACKBONE_SURFACE_PREFIXES: tuple[str, ...] = (
    "src/project_kit/",
    ".pkit/VERSION",
    ".pkit/cli/",
    ".pkit/schemas/",
    ".pkit/rules/",
    ".pkit/lifecycle/",
    ".pkit/process/",
    ".pkit/permissions/",
    ".pkit/agents/core/",
    ".pkit/decisions/core/",
    ".pkit/adapters/README.md",
    ".pkit/manifest.yaml",
)

# The changelog file the release step maintains, at the repo root.
CHANGELOG_NAME = "CHANGELOG.md"


# The Keep-a-Changelog category set, in its canonical display order. This is
# the universal KaC grouping — hardcoded here because it is a fixed, shared
# convention, not a project-specific list. `Changed` is the default when a
# changeset declares no category.
CHANGELOG_CATEGORIES: tuple[str, ...] = (
    "Added",
    "Changed",
    "Deprecated",
    "Removed",
    "Fixed",
    "Security",
)
DEFAULT_CATEGORY = "Changed"

# The two shapes a changeset's `pr` takes (`.pkit/release/README.md`): the pull
# request's number, which links the entry to that pull request of the repository
# `origin` names, and a full URL, which links it as written. `release lint`
# refuses any other.
_PR_BARE_NUMBER_RE = re.compile(r"[1-9]\d*")
_PR_URL_RE = re.compile(r"https?://\S+")
# The trailing number of a `pr` URL (`.../pull/465`, `.../pull/465/files`),
# which labels the entry `[#465]`.
_PR_NUMBER_RE = re.compile(r"(\d+)\D*$")

# A GitHub `origin` in each form git records one — `https://github.com/o/r.git`,
# `git@github.com:o/r.git`, `ssh://git@github.com/o/r` — read for the owner and
# name that locate the repository's pull requests and nothing else: credentials
# the URL carries are matched past, never written into a link.
_GITHUB_REMOTE_RE = re.compile(
    r"^(?:[a-z][a-z0-9+.-]*://)?(?:[^@/]+@)?(?i:github\.com)(?::\d+)?[:/]"
    r"(?P<owner>[\w.-]+)/(?P<name>[\w.-]+?)(?:\.git)?/?$"
)
_GITHUB_URL = "https://github.com"

# What ends a changelog note as a sentence, and a Markdown list item (`- x`,
# `* x`, `+ x`, `1. x`, `1) x`) — the shapes `_with_sentence` punctuates around.
_SENTENCE_ENDS = (".", "!", "?")
_LIST_ITEM_RE = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\S")


# --- What a release writes: one list, shared by the release step and the guard
#
# `pkit release apply` writes the files `release_writes` names and nothing else,
# and the changeset guard recognises a release diff as those files and nothing
# else (`is_release_diff`), save the answer files a release PR adds for the
# answers its writes need (#2381). The list is made of what the writers write through:
# the version files `discover_components` finds, the self-host manifest, the
# changelog and the changesets directory, and the pattern of each line rewritten
# in place — the version and manifest lines below, and versioning.py's
# `requires_backbone` lines, each the pattern its writer rewrites the line
# through — which the guard admits a changed line by. A write the release step
# gains joins the list in the same change, or the guard reads every release
# making it as an ordinary surface change (#1161).

# A component's `version:` line in its package.yaml, which the release rewrites.
# Anchored to a leading indent so top-level `schema_version:` is never matched;
# regex (not a YAML round-trip) to preserve quoting, key order, and trailing
# comments — same discipline as versioning.py's requires_backbone rewrite.
_PACKAGE_VERSION_LINE_RE = re.compile(r"(?m)^(\s+version:\s*)(\d+\.\d+\.\d+)")
# The self-host manifest's `backbone_version:` and `completed_version:` lines,
# which a backbone release rewrites in place (PRJ-007; ADR-065 point 3), under
# the source kit. The completion's line is added beside the backbone's where the
# manifest has none.
_MANIFEST_BACKBONE_LINE_RE = re.compile(r"(?m)^(backbone_version:[ \t]*)(\S+)")
_MANIFEST_COMPLETED_LINE_RE = re.compile(r"(?m)^(completed_version:[ \t]*)(\S*)")
SELF_HOST_MANIFEST_NAME = "manifest.yaml"


@dataclass(frozen=True)
class ReleaseWrite:
    """One file `pkit release apply` writes, as the release's diff shows it."""

    path: str  # repo-root-relative, git's path form; ending in `/`, every file under it
    statuses: str  # the `git diff --name-status` letters the write leaves
    # The patterns of the only lines the write changes; empty when the release
    # writes the whole file. A changed line matching none is an edit riding
    # along, so the diff is not the release.
    lines: tuple[re.Pattern[str], ...] = ()
    # False for a write every release makes that is no release on its own: a
    # diff that only deletes changesets.
    marks_release: bool = True

    def covers(self, status: str, path: str) -> bool:
        """Whether a diff entry — its status letter and path — is this write."""
        named = path.startswith(self.path) if self.path.endswith("/") else path == self.path
        return named and status in self.statuses


def release_writes(source_kit: Path) -> tuple[ReleaseWrite, ...]:
    """The files `pkit release apply` writes in `source_kit`'s repo, and how:

    - each component's version file — the backbone's `VERSION` whole, a
      `package.yaml` only in its `version:` line, a `requires_backbone:` line
      of the shapes the broaden and a declared floor rewrite, and the `version:`
      line of a `requires_capabilities` entry whose floor or upper bound a
      changeset declared;
    - the self-host manifest's `backbone_version:` and `completed_version:`
      lines, on a backbone release (`_sync_self_host_manifest_backbone`, PRJ-007);
    - `CHANGELOG.md`, created or prepended;
    - the consumed changesets, deleted — in every release, but a diff deleting
      only changesets is none.

    The answer files a release PR adds for the answers its writes need are not
    among them: the release step writes no answer, and `is_release_diff` admits
    those files beside the list.
    """
    repo_root = source_kit.parent
    package_lines = (
        _PACKAGE_VERSION_LINE_RE,
        *versioning.REQUIRES_BACKBONE_RELEASE_LINES,
        versioning.REQUIRES_CAPABILITIES_RELEASE_LINE,
    )
    versions = [
        ReleaseWrite(
            _repo_rel(repo_root, component.version_path),
            "M",
            () if component.name == BACKBONE else package_lines,
        )
        for component in discover_components(source_kit)
    ]
    return (
        *versions,
        ReleaseWrite(
            _repo_rel(repo_root, source_kit / SELF_HOST_MANIFEST_NAME),
            "M",
            (_MANIFEST_BACKBONE_LINE_RE, _MANIFEST_COMPLETED_LINE_RE),
        ),
        ReleaseWrite(CHANGELOG_NAME, "AM"),
        ReleaseWrite(
            _repo_rel(repo_root, unreleased_dir(repo_root)) + "/", "D", marks_release=False
        ),
    )


@dataclass(frozen=True)
class FloorRaise:
    """What a declared floor raise does to one component's `requires_backbone`."""

    old_floor: str  # the floor the package declares
    new_floor: str  # the declared floor, or the old floor when that is already higher
    declared: str  # the highest backbone the component's changesets name (`declared_floor`)
    backbone: str  # the backbone the release ships, which `release` names
    # False when the release does not move the backbone: `release` then names the
    # current one, which may predate the change the component needs.
    backbone_moves: bool
    # The changeset whose declaration sets the floor: the first naming `declared`,
    # an explicit version before `release` when both name it (`_floor_raise`).
    setter: Changeset
    release_declared: bool  # some changeset of the component says `release`

    @property
    def names_release(self) -> bool:
        """Whether the declaration that sets the floor says `release`, rather than
        naming an explicit version."""
        return self.setter.names_release

    @property
    def raises(self) -> bool:
        """Whether the raise changes the range (it is raise-only)."""
        return self.new_floor != self.old_floor

    @property
    def lines(self) -> list[str]:
        """What `release plan` prints under the component's bump, and its `--json`
        carries for the release PR's body. The notice that the backbone does not
        move follows any `release` declaration, even one an explicit version ties:
        the need behind it may still postdate the current backbone."""
        lines = [
            f"requires_backbone floor raised to >={self.new_floor}"
            if self.raises
            else f"requires_backbone floor stays >={self.old_floor} "
            f"(already at or above {self.declared})"
        ]
        if self.release_declared and not self.backbone_moves:
            resolved = "floor raised to" if self.raises else "the declared floor resolves to"
            lines.append(
                f"backbone does not move this release; {resolved} current {self.backbone} "
                f"— confirm the needed surface shipped in {self.backbone}"
            )
        return lines

    @property
    def changelog_sentence(self) -> str | None:
        """What the component's changelog entry says of the raise; None when the
        range does not change."""
        return f"Requires backbone >={self.new_floor}." if self.raises else None


@dataclass(frozen=True)
class CapabilityFloorRaise:
    """What a declared floor raise does to one entry of a component's
    `requires_capabilities`: its floor on another capability (PRJ-002 D4)."""

    capability: str  # the capability depended on
    old_floor: str  # the floor the entry declares
    new_floor: str  # the declared floor, or the old floor when that is already higher
    declared: str  # the highest version of it the component's changesets name
    version: str  # the version this release writes for it, or carries when it does not move
    moves: bool  # whether this release moves it
    # The changeset whose declaration sets the floor: the first, in filename
    # order, naming `declared`.
    setter: Changeset

    @property
    def names_release(self) -> bool:
        """Whether the declaration that sets the floor says `release`."""
        return dict(self.setter.requires_capabilities).get(self.capability) == FLOOR_RELEASE

    @property
    def raises(self) -> bool:
        """Whether the raise changes the range (it is raise-only)."""
        return self.new_floor != self.old_floor

    @property
    def lines(self) -> list[str]:
        """What `release plan` prints under the component's bump."""
        if self.raises:
            return [f"requires_capabilities {self.capability} floor raised to >={self.new_floor}"]
        return [
            f"requires_capabilities {self.capability} floor stays >={self.old_floor} "
            f"(already at or above {self.declared})"
        ]

    @property
    def changelog_sentence(self) -> str | None:
        """What the changelog entry of the setting changeset says of the raise;
        None when the range does not change."""
        return f"Requires {self.capability} >={self.new_floor}." if self.raises else None


@dataclass(frozen=True)
class CapabilityBoundWidening:
    """What a declaration that a component runs on the version this release writes
    for another capability does to the upper bound of the component's
    `requires_capabilities` entry for it (PRJ-002 D4): `runs_on_capabilities`, or a
    `release` floor, which declares the same."""

    capability: str  # the capability depended on
    old_bound: str | None  # the entry's `<A.B.C` once its floor is raised; None: no bound
    new_bound: str | None  # the bound the release writes: widened, or the old one
    version: str  # the version this release writes for the capability
    # The changeset whose changelog entry states the widening: the first, in
    # filename order, declaring it either way.
    setter: Changeset

    @property
    def widens(self) -> bool:
        """Whether the widening changes the range (it is widen-only)."""
        return self.new_bound != self.old_bound

    @property
    def lines(self) -> list[str]:
        """What `release plan` prints under the component's bump."""
        if self.widens:
            return [
                f"requires_capabilities {self.capability} upper bound widened to "
                f"<{self.new_bound} (runs on {self.version})"
            ]
        if self.old_bound is None:
            return [
                f"requires_capabilities {self.capability} has no upper bound "
                f"(already admits {self.version})"
            ]
        return [
            f"requires_capabilities {self.capability} upper bound stays <{self.old_bound} "
            f"(already admits {self.version})"
        ]

    @property
    def changelog_sentence(self) -> str | None:
        """What the changelog entry of the setting changeset says of the widening;
        None when the range does not change."""
        return f"Runs on {self.capability} <{self.new_bound}." if self.widens else None


@dataclass(frozen=True)
class ComponentRelease:
    """A single tier's computed bump within a release."""

    component: Component
    segment: str  # the highest non-`none` segment across the tier's changesets
    old_version: str
    new_version: str
    changesets: list[Changeset]  # the source changesets (carry notes + categories)
    floor_raise: FloorRaise | None = None  # set when a changeset declares the floor field
    # One per capability the component's changesets declare a floor on, in name order.
    capability_floors: tuple[CapabilityFloorRaise, ...] = ()
    # One per capability whose upper bound its changesets widen, or declare that it
    # runs on, in name order.
    capability_bounds: tuple[CapabilityBoundWidening, ...] = ()

    @property
    def changelog_changesets(self) -> list[Changeset]:
        """The changesets the changelog entry is written from, in changeset
        order: every one but a `none` changeset, which moves no version and adds
        no line to the changelog (PRJ-002). No floor or bound sentence is lost
        with it: `compute_release` refuses a floor or a bound declared on a
        `none` changeset, so one never sets a range."""
        return [cs for cs in self.changesets if cs.segment != "none"]

    @property
    def notes(self) -> list[str]:
        """The non-empty changelog notes, in changeset order."""
        return [cs.note for cs in self.changelog_changesets if cs.note]

    @property
    def raises_floor(self) -> bool:
        """Whether a changeset declares this component needs a backbone."""
        return self.floor_raise is not None

    @property
    def floor_entry(self) -> Changeset | None:
        """The changeset whose changelog entry states the raised floor: the one
        whose declaration sets it (`FloorRaise.setter`). None when the release
        leaves the floor as it is."""
        floor = self.floor_raise
        if floor is None or not floor.raises:
            return None
        return floor.setter

    def floor_sentences(self, cs: Changeset) -> list[str]:
        """What `cs`'s changelog entry says of the ranges the release writes: the
        backbone floor, when `cs` set it, then for each capability, in name order,
        its floor and then its upper bound, each where `cs` set it."""
        sentences: list[str] = []
        floor = self.floor_raise
        if cs is self.floor_entry and floor is not None and floor.changelog_sentence:
            sentences.append(floor.changelog_sentence)
        changes: list[tuple[str, int, str]] = [
            (raise_.capability, 0, raise_.changelog_sentence)
            for raise_ in self.capability_floors
            if raise_.setter is cs and raise_.changelog_sentence
        ]
        changes.extend(
            (bound.capability, 1, bound.changelog_sentence)
            for bound in self.capability_bounds
            if bound.setter is cs and bound.changelog_sentence
        )
        sentences.extend(sentence for _, _, sentence in sorted(changes))
        return sentences


@dataclass(frozen=True)
class CapabilityVersions:
    """What a release knows of each component's version, for a floor on a
    capability and the ranges that name one: the version it writes for each
    component it moves, and the version the tree carries for each other. That is
    the installed version validation reads (`connections.installed_versions`),
    or the package's for a component the project does not register."""

    writes: Mapping[str, str] = field(default_factory=lambda: {})
    carries: Mapping[str, str] = field(default_factory=lambda: {})
    # Each such component's package file, where its own ranges are read.
    paths: Mapping[str, Path] = field(default_factory=lambda: {})

    def after(self, name: str) -> str | None:
        """The version of `name` the release leaves: written, else carried."""
        return self.writes.get(name) or self.carries.get(name)


@dataclass(frozen=True)
class ReleasePlan:
    """The full computed release: which tiers bump, and what to consume."""

    releases: list[ComponentRelease]  # tiers that actually move (segment != none)
    consumed: list[Changeset]  # every pending changeset (incl. `none`) to delete
    # The backbone version this release ships (`shipped_backbone`). A floor
    # declared `release` is raised to it.
    shipped_backbone: str
    # Each component's version after the release, for the ranges that name one.
    versions: CapabilityVersions = field(default_factory=CapabilityVersions)

    @property
    def backbone(self) -> ComponentRelease | None:
        return next((r for r in self.releases if r.component.name == BACKBONE), None)

    @property
    def is_empty(self) -> bool:
        return not self.releases

    @property
    def floor_raises(self) -> list[ComponentRelease]:
        """The moving components a changeset declares need a backbone."""
        return [r for r in self.releases if r.raises_floor]


def compute_release(source_kit: Path) -> ReleasePlan:
    """Compute the release from the current state + pending changesets.

    Groups changesets by component, takes the highest segment per component,
    and computes each moving tier's new version from its current version.
    `none`-only components are consumed but do not move. Raises
    `click.ClickException` if a changeset names an unknown component, or
    carries a floor or bound field it cannot carry (`floor_problems`,
    `capability_floor_problems`, `capability_bound_problems`) — a declaration is
    never dropped silently, and a release that would write part of one is
    refused before `apply` writes anything. It also refuses a release that would
    leave a capability whose range excludes the version it writes or carries
    for a capability it depends on (`dependency_range_problems`, PRJ-002 D4), so
    `plan` refuses it as `apply` does. A release that moves no version is not
    refused for a range: it writes nothing a range could exclude.
    """
    components = {c.name: c for c in discover_components(source_kit)}
    changesets = load_changesets(source_kit.parent)

    grouped: dict[str, list[Changeset]] = {}
    for cs in changesets:
        if cs.component not in components:
            raise click.ClickException(
                f"changeset {cs.path.name} names unknown component {cs.component!r}. "
                f"Known: {', '.join(sorted(components))}."
            )
        grouped.setdefault(cs.component, []).append(cs)

    shipped = shipped_backbone(components, changesets)
    released = (
        recorded_backbone_releases(source_kit.parent, components)
        if any(cs.requires_backbone is not None for cs in changesets)
        else frozenset[str]()
    )
    refused = [
        f"changeset {cs.path.name}: {problem}"
        for cs in changesets
        for problem in floor_problems(cs, components, shipped, released)
    ]
    versions = capability_versions(source_kit, components, grouped)
    recorded = (
        recorded_capability_releases(source_kit.parent)
        if any(cs.requires_capabilities for cs in changesets)
        else {}
    )
    refused_capabilities = [
        f"changeset {cs.path.name}: {problem}"
        for cs in changesets
        for problem in capability_floor_problems(cs, components, versions, recorded)
    ]
    refused_bounds = [
        f"changeset {cs.path.name}: {problem}"
        for cs in changesets
        for problem in capability_bound_problems(cs, components, versions)
    ]
    messages: list[str] = []
    if refused:
        messages.append("cannot raise a requires_backbone floor:\n  " + "\n  ".join(refused))
    if refused_capabilities:
        messages.append(
            "cannot raise a requires_capabilities floor:\n  " + "\n  ".join(refused_capabilities)
        )
    if refused_bounds:
        messages.append(
            "cannot widen a requires_capabilities upper bound:\n  " + "\n  ".join(refused_bounds)
        )
    if messages:
        raise click.ClickException("\n".join(messages))

    backbone_top = _top_segment(grouped.get(BACKBONE, []))
    backbone_moves = backbone_top is not None and backbone_top != "none"
    releases: list[ComponentRelease] = []
    for name in sorted(grouped, key=lambda n: (n != BACKBONE, n)):
        group = grouped[name]
        top = _top_segment(group)
        if top is None or top == "none":
            continue  # declared no-bump; consumed only
        component = components[name]
        floors = _capability_floor_raises(component, group, versions)
        releases.append(
            ComponentRelease(
                component=component,
                segment=top,
                old_version=component.version,
                new_version=versioning.next_version(component.version, top),
                changesets=group,
                floor_raise=_floor_raise(component, group, shipped, backbone_moves),
                capability_floors=floors,
                capability_bounds=_capability_bound_widenings(component, group, versions, floors),
            )
        )

    plan = ReleasePlan(
        releases=releases, consumed=changesets, shipped_backbone=shipped, versions=versions
    )
    _refuse_empty_capability_ranges(plan)
    # A release that moves no version leaves nothing a range could exclude, and
    # writes no tag: it only consumes `none` changesets.
    excluded = [] if plan.is_empty else dependency_range_problems(plan)
    if excluded:
        raise click.ClickException(
            "cannot leave a capability whose range excludes the version of a capability it "
            "depends on (PRJ-002 D4); nothing was written:\n  " + "\n  ".join(excluded)
        )
    return plan


def capability_versions(
    source_kit: Path,
    components: Mapping[str, Component],
    grouped: Mapping[str, Sequence[Changeset]],
) -> CapabilityVersions:
    """Each component's version for a release of the `grouped` changesets: the
    version it writes for each component a changeset moves (`patch` or above), and
    the version the tree carries for every component but the backbone.

    The carried version is the installed one validation reads (its manifest's,
    else its package's; `connections.installed_versions`), so a floor bounded by
    it is one validation reads as met. A component the project does not register
    carries its package's version. A name no component takes is left out."""
    from ruamel.yaml.error import YAMLError

    from project_kit.connections import installed_versions

    writes: dict[str, str] = {}
    for name, group in grouped.items():
        top = _top_segment(group)
        component = components.get(name)
        if name == BACKBONE or component is None or top is None or top == "none":
            continue
        writes[name] = versioning.next_version(component.version, cast("versioning.Segment", top))
    try:
        installed = installed_versions(source_kit.parent)
    except (YAMLError, KeyError, TypeError, ValueError):
        # A registry that does not read leaves each package's version: `pkit
        # validate` reports the registry, and the release still plans.
        installed = {}
    others = {name: c for name, c in components.items() if name != BACKBONE}
    return CapabilityVersions(
        writes=writes,
        carries={name: installed.get(name, c.version) for name, c in others.items()},
        paths={name: c.version_path for name, c in others.items()},
    )


def recorded_capability_releases(repo_root: Path) -> dict[str, frozenset[str]]:
    """The releases of each component the tree's `CHANGELOG.md` records: the
    version in each `**<component> X.Y.Z**` tag that opens an entry, the tag a
    component's release writes (`render_changelog_entry`). An explicit floor on a
    capability names one of them, or the version the tree carries (PRJ-002 D4)."""
    recorded: dict[str, set[str]] = {}
    changelog = repo_root / CHANGELOG_NAME
    if changelog.is_file():
        for line in changelog.read_text(encoding="utf-8").splitlines():
            match = _CHANGELOG_COMPONENT_TAG_RE.match(line)
            if match is not None and versioning.is_release_version(match.group(2)):
                recorded.setdefault(match.group(1), set()).add(match.group(2))
    return {name: frozenset(versions) for name, versions in recorded.items()}


def shipped_backbone(components: Mapping[str, Component], changesets: Sequence[Changeset]) -> str:
    """The backbone version a release of `changesets` ships: the new one when a
    changeset moves the backbone, else the current `.pkit/VERSION` (empty when the
    tree has none). A floor declared `release` is raised to it. One reader for the
    release, which raises to it, and the lint, which checks it can be raised to."""
    current = components.get(BACKBONE)
    if current is None:
        return ""
    top = _top_segment([cs for cs in changesets if cs.component == BACKBONE])
    if top is None or top == "none":
        return current.version
    return versioning.next_version(current.version, top)


def _top_segment(group: Sequence[Changeset]) -> str | None:
    """The highest segment among a tier's changesets; None when there are none."""
    if not group:
        return None
    return max(group, key=lambda cs: segment_rank(cs.segment)).segment


def declared_floor(cs: Changeset, shipped: str) -> str | None:
    """The backbone `cs`'s floor field names: `shipped`, the backbone the release
    ships, for `release`, else the version the field gives. None when the
    changeset carries no floor field."""
    if cs.requires_backbone is None:
        return None
    return shipped if cs.names_release else cs.requires_backbone


def _floor_raise(
    component: Component, group: Sequence[Changeset], shipped: str, backbone_moves: bool
) -> FloorRaise | None:
    """The floor raise a moving component's changesets declare, or None when none
    does: to the highest backbone they name. Read before anything is written;
    `floor_problems` has already refused a component without a floor to raise and
    any name that is not a release version.

    The declaration naming that backbone sets the floor, and its changelog entry
    says so. When an explicit version and `release` name the same backbone, the
    explicit one sets it — it vouches that backbone has shipped — and among equal
    declarations the first in filename order does, so the choice never depends on
    anything but the changesets."""
    declarations = [
        (cs, floor) for cs in group if (floor := declared_floor(cs, shipped)) is not None
    ]
    if not declarations:
        return None
    setter, declared = max(
        declarations, key=lambda d: (parse_version_tuple(d[1]), not d[0].names_release)
    )
    floor = versioning.requires_backbone_floor(component.version_path.read_text(encoding="utf-8"))
    if floor is None:
        raise click.ClickException(
            f"{component.name}: requires_backbone has no floor the release can raise"
        )
    raised = parse_version_tuple(floor) < parse_version_tuple(declared)
    return FloorRaise(
        old_floor=floor,
        new_floor=declared if raised else floor,
        declared=declared,
        backbone=shipped,
        backbone_moves=backbone_moves,
        setter=setter,
        release_declared=any(cs.names_release for cs, _ in declarations),
    )


def floor_problems(
    cs: Changeset, components: Mapping[str, Component], shipped: str, released: Collection[str]
) -> list[str]:
    """Why `cs`'s floor field cannot raise a floor; empty when it can, or when the
    changeset carries none.

    The field names the backbone the component needs: `release`, the backbone
    the release ships (`shipped`, from `shipped_backbone`), which must then be a
    release version; or an explicit release version the tree records as
    released (`released`, from `recorded_backbone_releases`) at or below the
    backbone the tree carries — one that has shipped, so the branch states a
    fact rather than predicting the release (PRJ-002 D4). It raises the floor of
    a capability or adapter whose `requires_backbone` is a range the release
    raises (`versioning.requires_backbone_floor`, the same locator the raise
    rewrites through), on a changeset that moves the component's version — a
    raised floor changes what the component requires, which is surface and is
    never shipped under an unchanged version. One reader for the release step,
    which refuses, and the lint, which reports.
    """
    if cs.requires_backbone is None:
        return []
    problems: list[str] = []
    if not cs.names_release:
        problems.extend(
            _explicit_floor_problems(cs.requires_backbone, components.get(BACKBONE), released)
        )
    if cs.component == BACKBONE:
        problems.append(
            f"`{FLOOR_FIELD}` is a component's field: the backbone has no "
            f"`requires_backbone` to raise."
        )
        return problems
    if cs.segment == "none":
        problems.append(
            f"a `none` changeset moves no version, and raising the floor of "
            f"{cs.component!r} changes what it requires — declare patch, minor or major."
        )
    component = components.get(cs.component)
    if component is None:
        problems.append(
            f"names unknown component {cs.component!r}, so there is no floor to raise. "
            f"Known: {', '.join(sorted(components))}."
        )
    elif (
        component.kind not in ("capability", "adapter")
        or versioning.requires_backbone_floor(component.version_path.read_text(encoding="utf-8"))
        is None
    ):
        problems.append(
            f"{cs.component!r} is not a capability or adapter whose `requires_backbone` "
            'has a floor the release can raise (a range of the form ">=X.Y.Z,<A.B.C" '
            'or ">=X.Y.Z").'
        )
    if cs.names_release and not versioning.is_release_version(shipped):
        problems.append(
            f"the release ships backbone {shipped!r} — the current `.pkit/VERSION`, since "
            "no changeset moves the backbone — which is not a release version "
            "(major.minor.patch), so no floor can be raised to it. Declare a backbone "
            "change in this release, name the already-shipped backbone the component "
            "needs, or release once `.pkit/VERSION` is a release version."
        )
    return problems


def _explicit_floor_problems(
    value: str, current: Component | None, released: Collection[str]
) -> list[str]:
    """Why an explicit floor value names no backbone the release can raise to; empty
    when it names a release the tree records (`recorded_backbone_releases`) at or
    below `current`, the backbone the tree carries — one that has shipped.

    The bound is the tree's own backbone: on a branch, the backbone `main` had
    when the branch was cut; in an adopter's repo, the installed one, which a pin
    or a downgrade can lower below a floor already declared. Either way the
    release is refused until the two agree, and the message says how."""
    if not versioning.is_release_version(value):
        return [_explicit_form_problem(value)]
    if current is None:
        return [
            f"names backbone {value}, but the tree has no current backbone "
            "(`.pkit/VERSION`) for it to be at or below."
        ]
    problem = backbone_version_problem(current)
    if problem is not None:
        return [f"names backbone {value}, but {problem}"]
    if not versioning.is_at_or_below(value, current.version):
        return [
            f"names backbone {value}, above the backbone this tree carries "
            f"({current.version}, its `.pkit/VERSION`): an explicit version names a "
            "backbone that has shipped, and the release is refused until the tree "
            f"carries {value} or later. If main has released {value} since this branch "
            "was cut, update the branch from main; if this tree's backbone is pinned or "
            "downgraded below it, upgrade the backbone or lower the floor. For the "
            f"backbone this release ships, say `{FLOOR_RELEASE}`."
        ]
    if value not in released:
        later = sorted(
            (r for r in released if parse_version_tuple(r) > parse_version_tuple(value)),
            key=parse_version_tuple,
        )
        hint = (
            f"the lowest release it records above {value} is {later[0]}"
            if later
            else "name one it records"
        )
        return [
            f"names backbone {value}, which this tree records no release of — the "
            f"releases it records are its {CHANGELOG_NAME} release headings and the "
            f"backbone it carries ({current.version}); {hint}."
        ]
    return []


def _explicit_form_problem(value: str, *, capability: str | None = None) -> str:
    """The problem with an explicit floor value that is not a release version, with
    a hint for the two slips YAML and habit make likely: an unquoted
    `major.minor`, which YAML reads as a number, and a part padded with a zero.
    With `capability`, the value is that capability's in `requires_capabilities`."""
    if capability is None:
        field_name, names, key = FLOOR_FIELD, "the backbone this release ships", FLOOR_FIELD
    else:
        field_name = f"{CAPABILITY_FLOOR_FIELD}.{capability}"
        names, key = f"the {capability} this release writes", capability
    problem = (
        f"`{field_name}` takes `{FLOOR_RELEASE}` ({names}) or "
        "an already-shipped release version, major.minor.patch with no pre-release "
        f"suffix or leading zero; got {value!r}."
    )
    if re.fullmatch(r"\d+(?:\.\d+)?", value):
        full = value + ".0" * (2 - value.count("."))
        return (
            f"{problem} A version has three parts, and YAML reads an unquoted "
            f"major.minor such as {value} as a number: write it in full and quoted, "
            f'`{key}: "{full}"`.'
        )
    if re.fullmatch(r"\d+\.\d+\.\d+", value):
        canonical = ".".join(str(int(part)) for part in value.split("."))
        return f"{problem} Write it without the leading zero: {canonical}."
    return problem


def backbone_version_problem(current: Component) -> str | None:
    """Why the backbone the tree carries cannot bound a declared floor — its
    `.pkit/VERSION` holds no version — or None when it can."""
    if versioning.is_version(current.version):
        return None
    return (
        f"the backbone this tree carries, {current.version!r} in `.pkit/VERSION`, is not a "
        "version (major.minor.patch[(a|b|rc)N]), so no floor can be checked against it."
    )


def recorded_backbone_releases(
    repo_root: Path, components: Mapping[str, Component]
) -> frozenset[str]:
    """The backbone releases the tree records: each version its `CHANGELOG.md`
    keys a release section on (`## X.Y.Z — date`, the heading a backbone release
    writes), and the backbone it carries (`.pkit/VERSION`) when that is a release
    version. An explicit floor must name one of them (PRJ-002 D4).

    A tree whose changelog keys no section on a version — an adopter's, whose
    releases are its own components', dated — records only the backbone it
    carries."""
    recorded: set[str] = set()
    current = components.get(BACKBONE)
    if current is not None and versioning.is_release_version(current.version):
        recorded.add(current.version)
    changelog = repo_root / CHANGELOG_NAME
    if changelog.is_file():
        for line in changelog.read_text(encoding="utf-8").splitlines():
            match = _CHANGELOG_VERSION_HEADING_RE.match(line.rstrip())
            if match is not None and versioning.is_release_version(match.group(1)):
                recorded.add(match.group(1))
    return frozenset(recorded)


def capability_floor_problems(
    cs: Changeset,
    components: Mapping[str, Component],
    versions: CapabilityVersions,
    recorded: Mapping[str, Collection[str]],
) -> list[str]:
    """Why `cs`'s `requires_capabilities` cannot raise a floor; empty when it can,
    or when the changeset carries none.

    Each capability it names takes one of two values (PRJ-002 D4): `release`, the
    version this release writes for that capability (`versions.writes`), which a
    release writes only when a pending changeset moves it; or an explicit release
    version the tree records (`recorded`, from `recorded_capability_releases`, or
    the version it carries) at or below the version the tree carries
    (`versions.carries`, the installed version validation reads). The field
    raises the floor of the one entry for that capability in the component's
    `requires_capabilities` whose range the release raises
    (`versioning.requires_capability_entry`), on a changeset that moves the
    component's version. One reader for the release step, which refuses, and the
    lint, which reports."""
    if not cs.requires_capabilities:
        return []
    problems: list[str] = []
    if cs.component == BACKBONE:
        return [
            f"`{CAPABILITY_FLOOR_FIELD}` is a capability's field: the backbone has no "
            f"`{CAPABILITY_FLOOR_FIELD}` to raise."
        ]
    if cs.segment == "none":
        problems.append(
            f"a `none` changeset moves no version, and raising a floor of {cs.component!r} "
            "on another capability changes what it requires — declare patch, minor or major."
        )
    component = components.get(cs.component)
    if component is None:
        problems.append(
            f"names unknown component {cs.component!r}, so there is no floor to raise. "
            f"Known: {', '.join(sorted(components))}."
        )
        return problems
    text = component.version_path.read_text(encoding="utf-8")
    for name, value in cs.requires_capabilities:
        problems.extend(
            _capability_floor_value_problems(cs.component, text, name, value, versions, recorded)
        )
    return problems


def _unknown_dependency_problem(
    dependent: str, name: str, versions: CapabilityVersions, key: str
) -> str | None:
    """Why `name`, in the capability field `key` of a changeset of `dependent`,
    names no capability the tree carries; None when it names one."""
    if name != BACKBONE and name in versions.carries:
        return None
    what = "the backbone" if name == BACKBONE else "no component this tree carries"
    hint = f" (for the backbone, `{FLOOR_FIELD}`)" if key == CAPABILITY_FLOOR_FIELD else ""
    return (
        f"names {name!r}, which is {what}: `{key}` names a capability {dependent!r} "
        f"depends on{hint}."
    )


def _dependency_entry_problem(
    dependent: str, package_text: str, name: str, *, writes: str, then: str
) -> str | None:
    """Why `dependent`'s `requires_capabilities` has no one entry for `name` whose
    range the release `writes` (raises, or widens); None when it has. `then` closes
    the remedy for an entry that is missing."""
    listed = _listed_dependencies(package_text, name)
    if listed == 0:
        return (
            f"names {name!r}, which {dependent!r} does not list in its "
            f"`{CAPABILITY_FLOOR_FIELD}`: add the dependency, its floor no higher than the "
            f"version the tree carries{then}"
        )
    if listed > 1:
        return (
            f"names {name!r}, which {dependent!r} lists {listed} times in its "
            f"`{CAPABILITY_FLOOR_FIELD}`: list it once."
        )
    if versioning.requires_capability_entry(package_text, name) is None:
        return (
            f"names {name!r}, whose entry in {dependent!r}'s `{CAPABILITY_FLOOR_FIELD}` the "
            f"release cannot {writes}: a block list item under the top-level key, its `name:` "
            'and `version:` on lines of their own or on the `- ` line, the version ">=X.Y.Z,'
            '<A.B.C" or ">=X.Y.Z", double-quoted.'
        )
    return None


def _capability_floor_value_problems(
    dependent: str,
    package_text: str,
    name: str,
    value: str,
    versions: CapabilityVersions,
    recorded: Mapping[str, Collection[str]],
) -> list[str]:
    """Why one capability and value of a `requires_capabilities` field cannot
    raise `dependent`'s floor on it; empty when it can."""
    unknown = _unknown_dependency_problem(dependent, name, versions, CAPABILITY_FLOOR_FIELD)
    if unknown is not None:
        return [unknown]
    problems: list[str] = []
    entry = _dependency_entry_problem(
        dependent, package_text, name, writes="raise", then=", and declare the raise."
    )
    if entry is not None:
        problems.append(entry)
    if value == FLOOR_RELEASE:
        if name not in versions.writes:
            problems.append(
                f"says `{FLOOR_RELEASE}` for {name!r}, but no pending changeset moves {name} "
                f"(patch or above), so this release writes no version of it. Name the "
                f"version of {name} that shipped the surface {dependent!r} needs."
            )
        return problems
    carried = versions.carries[name]
    if not versioning.is_release_version(value):
        problems.append(_explicit_form_problem(value, capability=name))
    elif not versioning.is_version(carried):
        problems.append(
            f"names {name} {value}, but the version this tree carries for {name}, "
            f"{carried!r}, is not a version, so no floor can be checked against it."
        )
    elif not versioning.is_at_or_below(value, carried):
        problems.append(
            f"names {name} {value}, above the version this tree carries for it ({carried}, "
            "the installed version validation reads): an explicit version names a release "
            f"that has shipped. If main has released {name} {value} since this branch was "
            f"cut, update the branch from main. For the {name} this release writes, say "
            f"`{FLOOR_RELEASE}`."
        )
    elif value != carried and value not in recorded.get(name, ()):
        later = sorted(
            (
                r
                for r in recorded.get(name, ())
                if parse_version_tuple(r) > parse_version_tuple(value)
            ),
            key=parse_version_tuple,
        )
        hint = (
            f"the lowest release it records above {value} is {later[0]}"
            if later
            else "name one it records"
        )
        problems.append(
            f"names {name} {value}, which this tree records no release of — the releases it "
            f"records are the `**{name} X.Y.Z**` entries of its {CHANGELOG_NAME} and the "
            f"version it carries ({carried}); {hint}."
        )
    return problems


def _listed_dependencies(package_text: str, name: str) -> int:
    """How many entries of a package file's `requires_capabilities` name `name`,
    whatever their shape, as YAML reads the file."""
    return sum(1 for entry in _dependency_entries(package_text) if entry.get("name") == name)


def _dependency_entries(package_text: str) -> list[dict[str, object]]:
    """The mapping entries of a package file's `requires_capabilities` list, as
    YAML reads the file; empty when it has none or is not a mapping."""
    data = cast("dict[str, object]", _load_yaml_mapping(package_text) or {})
    entries = data.get(CAPABILITY_FLOOR_FIELD)
    if not isinstance(entries, list):
        return []
    return [
        cast("dict[str, object]", entry)
        for entry in cast("list[object]", entries)
        if isinstance(entry, dict)
    ]


def _capability_floor_raises(
    component: Component, group: Sequence[Changeset], versions: CapabilityVersions
) -> tuple[CapabilityFloorRaise, ...]:
    """The floor raise on each capability a moving component's changesets name, in
    name order: to the highest version they name for it. Read before anything is
    written; `capability_floor_problems` has already refused a value that names
    nothing and an entry the release cannot raise."""
    declared: dict[str, list[tuple[Changeset, str]]] = {}
    for cs in group:
        for name, value in cs.requires_capabilities:
            version = versions.writes[name] if value == FLOOR_RELEASE else value
            declared.setdefault(name, []).append((cs, version))
    if not declared:
        return ()
    text = component.version_path.read_text(encoding="utf-8")
    raises: list[CapabilityFloorRaise] = []
    for name in sorted(declared):
        setter, version = max(declared[name], key=lambda d: parse_version_tuple(d[1]))
        entry = versioning.requires_capability_entry(text, name)
        if entry is None or entry.floor is None:
            raise click.ClickException(
                f"{component.name}: requires_capabilities has no entry for {name} whose "
                "floor the release can raise"
            )
        raised = parse_version_tuple(entry.floor) < parse_version_tuple(version)
        after = versions.after(name)
        raises.append(
            CapabilityFloorRaise(
                capability=name,
                old_floor=entry.floor,
                new_floor=version if raised else entry.floor,
                declared=version,
                version=after or "",
                moves=name in versions.writes,
                setter=setter,
            )
        )
    return tuple(raises)


def capability_bound_problems(
    cs: Changeset, components: Mapping[str, Component], versions: CapabilityVersions
) -> list[str]:
    """Why `cs`'s `runs_on_capabilities` cannot widen an upper bound; empty when it
    can, or when the changeset carries none.

    Each capability it names takes `release`, the version this release writes
    for that capability (`versions.writes`), which a release writes only when a
    pending changeset moves it (PRJ-002 D4). The field widens the upper bound of
    the one entry for that capability in the component's `requires_capabilities`
    whose range the release rewrites (`versioning.requires_capability_entry`), on
    a changeset that moves the component's version: a wider bound changes what
    the component claims to run on. One reader for the release step, which
    refuses, and the lint, which reports."""
    if not cs.runs_on_capabilities:
        return []
    if cs.component == BACKBONE:
        return [
            f"`{CAPABILITY_BOUND_FIELD}` is a capability's field: the backbone has no "
            f"`{CAPABILITY_FLOOR_FIELD}` to widen."
        ]
    problems: list[str] = []
    if cs.segment == "none":
        problems.append(
            f"a `none` changeset moves no version, and widening an upper bound of "
            f"{cs.component!r} on another capability changes what it runs on — declare "
            "patch, minor or major."
        )
    component = components.get(cs.component)
    if component is None:
        problems.append(
            f"names unknown component {cs.component!r}, so there is no upper bound to widen. "
            f"Known: {', '.join(sorted(components))}."
        )
        return problems
    text = component.version_path.read_text(encoding="utf-8")
    for name, value in cs.runs_on_capabilities:
        unknown = _unknown_dependency_problem(cs.component, name, versions, CAPABILITY_BOUND_FIELD)
        if unknown is not None:
            problems.append(unknown)
            continue
        entry = _dependency_entry_problem(cs.component, text, name, writes="widen", then=".")
        if entry is not None:
            problems.append(entry)
        if value != FLOOR_RELEASE:
            problems.append(
                f"`{CAPABILITY_BOUND_FIELD}.{name}` takes only `{FLOOR_RELEASE}`, the "
                f"version this release writes for {name}; got {value!r}."
            )
        elif name not in versions.writes:
            problems.append(
                f"says `{FLOOR_RELEASE}` for {name!r}, but no pending changeset moves {name} "
                "(patch or above), so this release writes no version of it to run on. If a "
                f"release has already shipped the {name} {cs.component!r} runs on, drop the "
                "declaration: that release widened the range, or found it wide enough."
            )
    return problems


def _capability_bound_widenings(
    component: Component,
    group: Sequence[Changeset],
    versions: CapabilityVersions,
    floors: Sequence[CapabilityFloorRaise],
) -> tuple[CapabilityBoundWidening, ...]:
    """The upper-bound widening on each capability a moving component's changesets
    declare it runs on the version this release writes of — `runs_on_capabilities`,
    or a `release` floor, which declares the same (PRJ-002 D4) — in name order.

    Each is computed on the entry as the floor raise leaves it, widen-only, up to
    the next major of that version. A capability only a `release` floor declares
    is left out when its bound already admits the version, so the plan says
    nothing of a bound nobody asked about. Read before anything is written;
    `capability_bound_problems` and `capability_floor_problems` have already
    refused a declaration that names no version this release writes."""
    declared: dict[str, Changeset] = {}
    explicit: set[str] = set()
    for cs in group:
        for name, _value in cs.runs_on_capabilities:
            declared.setdefault(name, cs)
            explicit.add(name)
        for name, value in cs.requires_capabilities:
            if value == FLOOR_RELEASE:
                declared.setdefault(name, cs)
    if not declared:
        return ()
    text = _with_floors(component.version_path.read_text(encoding="utf-8"), floors)
    bounds: list[CapabilityBoundWidening] = []
    for name in sorted(declared):
        version = versions.writes[name]
        entry = versioning.requires_capability_entry(text, name)
        if entry is None:
            raise click.ClickException(
                f"{component.name}: requires_capabilities has no entry for {name} whose "
                "upper bound the release can widen"
            )
        widened = versioning.widen_requires_capability_bound(text, name, version)
        if widened is None and name not in explicit:
            continue
        after = (
            versioning.requires_capability_entry(widened[0], name) if widened is not None else None
        )
        bounds.append(
            CapabilityBoundWidening(
                capability=name,
                old_bound=entry.upper,
                new_bound=after.upper if after is not None else entry.upper,
                version=version,
                setter=declared[name],
            )
        )
    return tuple(bounds)


#: Why `apply` refuses to tag the release it writes (ADR-092 point 6).
_FINAL_RELEASE_TAG = (
    "refusing `--tag`: a final release is tagged only once its release PR merges, by "
    "`pkit version tag --push` on the default branch, which tags the commit the release "
    "landed (ADR-092 point 6). Nothing was written."
)


def refuse_final_release_tag(tag: bool) -> None:
    """Refuse, before anything is written, a `tag` asked of the release `apply` writes:
    the release commit does not exist yet, and a final release is tagged only on the
    commit it lands, by `pkit version tag` (ADR-092 point 6)."""
    if tag:
        raise click.ClickException(_FINAL_RELEASE_TAG)


def apply_release(
    source_kit: Path,
    plan: ReleasePlan,
    *,
    tag: bool = False,
    broaden: bool = True,
    today: date | None = None,
) -> None:
    """Write the release: versions, broaden, declared floors, changelog, delete.

    The order matters — versions and the requires_backbone broaden land
    first, then the declared floors are raised (after the broaden, so a raised
    floor always sits under an upper bound that admits it), then the changelog
    is prepended, then the consumed changesets are deleted. Idempotent inputs
    only: re-running with an empty plan is a no-op.

    The broaden step has two shapes, keyed on what moved:

    - **Backbone release** — widen *every* kit-shipped component's upper bound
      to cover the new backbone minor (the long-standing PRJ-002 D4 broaden).
    - **Component release** — widen each *released* component's own upper bound
      to cover the repo's **current** backbone (`.pkit/VERSION`), i.e. the
      backbone the author is releasing under / tested against. This is #494's
      author-side auto-broaden: a component released under backbone X asserts
      compatibility with X (COR-041). Keyed on "a component moved under backbone
      X", not on being project-kit, so it fires in any adopter's repo.

    Both are **widen-only** (never narrow a wider existing bound) and
    reuse `versioning`'s regex rewrite. `broaden=False` (the `--no-broaden`
    flag) skips the step for an author who deliberately does not want to claim
    the current backbone.

    The floor raise is never automatic: it raises the lower bound of each
    moving component a changeset declares needs a backbone to the highest one
    its changesets name (`FloorRaise.declared`) — `plan.shipped_backbone` for
    `requires_backbone: release`, else the already-shipped version given —
    **raise-only**, and the changelog entry of the changeset that set it says
    so. `--no-broaden` does not skip it — the need was declared. Before
    anything is written, every raised range is computed in memory as it will be
    written — broadened first when the broaden runs, then raised — and a range
    that would admit no backbone refuses the release
    (`check_raised_ranges`).

    A floor on another capability rises the same way, raise-only and never
    automatic, in the moving component's `requires_capabilities` entry for it:
    to the version this release writes for that capability, for `release`, or
    to the already-shipped one given. Then the entry's upper bound widens where
    a changeset declares the component runs on the version this release writes
    for that capability (`runs_on_capabilities`, or a `release` floor), up to
    the next major, widen-only and never automatic; `--no-broaden` skips neither,
    since both were declared. `compute_release` has already refused a raise that
    would leave the entry's range admitting no version, and a range that would
    exclude the version the release leaves for a capability it names.

    Tagging is a separate step, matching the codebase's anchoring principle
    (bump writes; `pkit version tag` tags — per COR-004). A final release is
    tagged only on the commit it lands, which does not exist yet when `apply`
    runs, so `tag=True` refuses before anything is written
    (`refuse_final_release_tag`; ADR-092 point 6). The sequence is: `apply` →
    commit the release → merge to `main` → `pkit version tag --push` on `main`.
    """
    refuse_final_release_tag(tag)
    if plan.is_empty:
        click.echo("No pending changesets move a version — nothing to release.")
        # Still consume any `none`-only changesets so the tree is clean.
        _delete_changesets(plan.consumed)
        return

    check_raised_ranges(plan, broaden=broaden)  # the CLI prints its warnings before confirming

    backbone = plan.backbone
    _write_versions(source_kit, plan)

    if broaden:
        _broaden_at_release(source_kit, plan)
    _raise_declared_floors(source_kit, plan)
    _raise_declared_capability_floors(source_kit, plan)
    _widen_declared_capability_bounds(source_kit, plan)

    _write_changelog(source_kit.parent, plan, today or date.today())
    _delete_changesets(plan.consumed)

    if backbone is not None:
        click.echo(
            "Next: commit the release, then `pkit version tag --push` on main "
            f"to cut v{backbone.new_version} (PRJ-004)."
        )


def apply_candidate(
    source_kit: Path,
    plan: ReleasePlan,
    candidate: ReleasePlan,
    *,
    broaden: bool = True,
    today: date | None = None,
) -> None:
    """Write a release candidate: `candidate`, the plan as the candidate writes it,
    each version `plan` moves with the suffix `rcN` (ADR-089 point 1).

    Every check reads `plan`, at release versions, so a cut is refused wherever the
    final release would be: `check_raised_ranges` refuses an empty range before
    anything is written. Then it writes as `apply_release` does, but for what
    PRJ-002 D4 and D5 keep out of a candidate's tree: it raises no floor, on the
    backbone or on a capability, and deletes no changeset. The broaden and each
    declared upper bound are written as the final release writes them, at release
    versions, so the candidate's own components admit it. The changelog's section is
    headed by the candidate's version, and each component's entry is tagged with its
    candidate version.
    """
    check_raised_ranges(plan, broaden=broaden)
    _write_versions(source_kit, candidate)
    if broaden:
        _broaden_at_release(source_kit, plan)
    _widen_declared_capability_bounds(source_kit, plan)
    _write_changelog(source_kit.parent, candidate, today or date.today())


def _write_versions(source_kit: Path, plan: ReleasePlan) -> None:
    """Write the version each release of `plan` moves to: the backbone's to
    `.pkit/VERSION` and the self-host manifest (PRJ-007), and each component's to its
    package file."""
    for rel in plan.releases:
        if rel.component.name == BACKBONE:
            rel.component.version_path.write_text(f"{rel.new_version}\n", encoding="utf-8")
            click.echo(f"Backbone: {rel.old_version} -> {rel.new_version}")
            _sync_self_host_manifest_backbone(source_kit, rel.new_version)
        else:
            _write_component_version(rel)


def _broaden_at_release(source_kit: Path, plan: ReleasePlan) -> None:
    """Broaden `requires_backbone` for the moving tiers (PRJ-002 D4 + #494).

    A backbone release widens every kit-shipped component to the new backbone
    minor (the original D4 broaden). A component release widens each released
    component's own bound to cover the repo's current backbone — the version
    the author releases under (#494 / COR-041). The two are complementary, not
    exclusive: a mixed release (backbone + a component in one plan) runs the
    backbone broaden, which already covers every component including the moved
    one, so the per-component step is only reached for a component release with
    no backbone move. Either way the target is `plan.shipped_backbone` — the new
    backbone, or the current one — which `check_raised_ranges` broadens
    to in memory first.
    """
    backbone = plan.backbone
    if backbone is not None:
        # Backbone moved — widen every component to the new backbone minor.
        major, minor = (int(p) for p in backbone.new_version.split(".")[:2])
        versioning._broaden_kit_components_requires_backbone(source_kit, major, minor)
        return

    # Component-only release — widen each released component's own bound to the
    # repo's current backbone (the version being released under / tested with).
    current_backbone = plan.shipped_backbone
    for rel in plan.releases:
        if rel.component.name == BACKBONE:
            continue  # unreachable here (backbone is None), but keep the guard explicit
        rel_path = rel.component.version_path.relative_to(source_kit)
        changed = versioning.broaden_component_requires_backbone(
            rel.component.version_path, current_backbone
        )
        if changed is not None:
            click.echo(f"  broadened {rel_path}: {changed} (covers backbone {current_backbone})")


def _raise_declared_floors(source_kit: Path, plan: ReleasePlan) -> None:
    """Raise the `requires_backbone` floor of each component a changeset declares
    needs a backbone to the one declared (PRJ-002 D4). Raise-only; a floor
    already at or above it is reported and left."""
    for rel in plan.releases:
        floor = rel.floor_raise
        if floor is None:
            continue
        rel_path = rel.component.version_path.relative_to(source_kit)
        changed = versioning.raise_component_requires_backbone_floor(
            rel.component.version_path, floor.declared
        )
        if changed is None:
            click.echo(
                f"  floor of {rel_path} already admits no backbone older than {floor.declared}"
            )
        else:
            click.echo(f"  raised floor {rel_path}: {changed} (declared by a changeset)")


def _raise_declared_capability_floors(source_kit: Path, plan: ReleasePlan) -> None:
    """Raise each moving component's floor on another capability to the version
    its changesets declare (PRJ-002 D4). Raise-only; a floor already at or above
    it is reported and left."""
    for rel in plan.releases:
        rel_path = rel.component.version_path.relative_to(source_kit)
        for floor in rel.capability_floors:
            changed = versioning.raise_component_requires_capability_floor(
                rel.component.version_path, floor.capability, floor.declared
            )
            if changed is None:
                click.echo(
                    f"  floor of {rel_path} on {floor.capability} already admits no version "
                    f"older than {floor.declared}"
                )
            else:
                click.echo(
                    f"  raised floor {rel_path} on {floor.capability}: {changed} "
                    "(declared by a changeset)"
                )


def _widen_declared_capability_bounds(source_kit: Path, plan: ReleasePlan) -> None:
    """Widen each moving component's upper bound on another capability where its
    changesets declare it runs on the version this release writes (PRJ-002 D4).
    Widen-only; a bound already admitting that version is reported and left."""
    for rel in plan.releases:
        rel_path = rel.component.version_path.relative_to(source_kit)
        for bound in rel.capability_bounds:
            changed = versioning.widen_component_requires_capability_bound(
                rel.component.version_path, bound.capability, bound.version
            )
            if changed is None:
                click.echo(
                    f"  upper bound of {rel_path} on {bound.capability} already admits "
                    f"{bound.version}"
                )
            else:
                click.echo(
                    f"  widened upper bound {rel_path} on {bound.capability}: {changed} "
                    "(declared by a changeset)"
                )


def _with_floors(text: str, floors: Sequence[CapabilityFloorRaise]) -> str:
    """`text`, a moving component's package file, with each floor on a capability
    in `floors` raised, as `apply` writes it."""
    for floor in floors:
        raised = versioning.raise_requires_capability_floor(text, floor.capability, floor.declared)
        if raised is not None:
            text = raised[0]
    return text


def _with_capability_ranges(text: str, rel: ComponentRelease) -> str:
    """`text`, a moving component's package file, with each floor on a capability
    its changesets declare raised, then each upper bound they declare widened, as
    `apply` writes it."""
    text = _with_floors(text, rel.capability_floors)
    for bound in rel.capability_bounds:
        widened = versioning.widen_requires_capability_bound(text, bound.capability, bound.version)
        if widened is not None:
            text = widened[0]
    return text


def check_raised_ranges(plan: ReleasePlan, *, broaden: bool) -> list[str]:
    """Refuse, before anything is written, a floor raise that would leave a range
    admitting no backbone; return a warning for each raised range that admits its
    floor but not the backbone the release ships.

    Each raised range is computed in memory as `apply` writes it, through the
    same rewrites: broadened first when the broaden runs — to the shipped
    backbone, the target of both its shapes — then raised to the declared
    floor. The raised range must admit that floor, the lowest backbone it now
    names: a range admitting its own floor admits a backbone, and one that does
    not admits none. So the guarantee holds on every raise, with the broaden or
    without, and whatever else the package file holds. A floor already at or
    above the declared one is not raised, so its range is not the release's to
    refuse.

    One that admits its floor but not the shipped backbone is written as it is
    — an upper bound `--no-broaden` keeps as authored may exclude the newest
    backbone on purpose — but the component then ships beside a backbone its
    range refuses, which the warning says. With the broaden that cannot happen.

    A floor on another capability is not checked here: its range does not turn
    on the broaden, so `compute_release` refuses an empty one
    (`_refuse_empty_capability_ranges`), and one that excludes the version the
    release leaves for that capability (`dependency_range_problems`), before
    `plan` prints anything.
    """
    from project_kit.connections import range_admits

    shipped = plan.shipped_backbone
    warnings: list[str] = []
    for rel in plan.releases:
        floor = rel.floor_raise
        if floor is None:
            continue
        text = rel.component.version_path.read_text(encoding="utf-8")
        if broaden:
            broadened = versioning.broaden_requires_backbone(text, shipped)
            text = broadened[0] if broadened is not None else text
        try:
            raised = versioning.raise_requires_backbone_floor(text, floor.declared)
        except click.ClickException as exc:
            raise click.ClickException(f"{rel.component.name}: {exc.message}") from None
        if raised is None:
            continue
        written = versioning.requires_backbone_range(raised[0])
        if range_admits(written, floor.declared) is not True:
            remedy = (
                "widen the range's upper bound"
                if broaden
                else "drop --no-broaden, or widen the range's upper bound"
            )
            raise click.ClickException(
                f"{rel.component.name}: a changeset raises its requires_backbone floor to "
                f"{floor.declared}, but the range the release would write, {written!r}, "
                f"does not admit {floor.declared} — it would admit no backbone. Nothing was "
                f"written; {remedy}."
            )
        if range_admits(written, shipped) is not True:
            warnings.append(
                f"{rel.component.name}: the range the release writes, {written!r}, admits "
                f"the declared floor {floor.declared} but not the backbone this release "
                f"ships, {shipped}; the upper bound stays as authored"
                + (" (--no-broaden)." if not broaden else ".")
            )
    return warnings


def _refuse_empty_capability_ranges(plan: ReleasePlan) -> None:
    """Refuse, before anything is written, a floor raise on a capability that would
    leave the entry's range admitting no version of it. The range is taken as
    `apply` writes it, raised and then widened (`_with_capability_ranges`): a
    `release` floor widens the bound it passes, and an explicit one, at or below
    the version the tree carries, does not (PRJ-002 D4)."""
    from project_kit.connections import range_admits

    for rel in plan.releases:
        if not rel.capability_floors:
            continue
        try:
            text = _with_capability_ranges(
                rel.component.version_path.read_text(encoding="utf-8"), rel
            )
        except click.ClickException as exc:
            raise click.ClickException(f"{rel.component.name}: {exc.message}") from None
        for floor in rel.capability_floors:
            if not floor.raises:
                continue
            entry = versioning.requires_capability_entry(text, floor.capability)
            written = entry.range if entry is not None else None
            if range_admits(written, floor.declared) is not True:
                raise click.ClickException(
                    f"{rel.component.name}: a changeset raises its requires_capabilities floor "
                    f"on {floor.capability} to {floor.declared}, but the range the release "
                    f"would write, {written!r}, does not admit {floor.declared} — it would "
                    f"admit no version of {floor.capability}. Nothing was written; name a "
                    "version the range's upper bound admits."
                )


def dependency_range_problems(plan: ReleasePlan) -> list[str]:
    """One problem for each component the release would leave with a
    `requires_capabilities` range that excludes the version the release writes or
    carries for the capability it names, naming both (PRJ-002 D4).
    `compute_release` refuses the release on any.

    Every component in the tree that lists a dependency is read, its range taken
    as the release writes it (each floor a changeset declares raised and each
    upper bound it declares widened, in memory), and the capability it names at
    the version the release leaves (`CapabilityVersions.after`): the one it
    writes, else the one the tree carries. A name the tree carries no component
    of, and a range or version that cannot be read, are left to validation,
    which reports them."""
    from project_kit.connections import range_admits

    moving = {rel.component.name: rel for rel in plan.releases}
    problems: list[str] = []
    for name in sorted(plan.versions.paths):
        rel = moving.get(name)
        path = plan.versions.paths[name]
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if rel is not None:
            text = _with_capability_ranges(text, rel)
        for entry in _dependency_entries(text):
            dependency, version_range = entry.get("name"), entry.get("version")
            if not isinstance(dependency, str) or not isinstance(version_range, str):
                continue
            version = plan.versions.after(dependency)
            if version is None or range_admits(version_range, version) is not False:
                continue
            if dependency in plan.versions.writes:
                remedy = (
                    f"If {name} runs on {dependency} {version}, declare it on a changeset of "
                    f"{name} that moves its version — `{CAPABILITY_BOUND_FIELD}: "
                    f"{{{dependency}: {FLOOR_RELEASE}}}` — and the release widens the range; "
                    f"else hold the change of {dependency} that takes it to {version}."
                )
            else:
                remedy = (
                    f"No pending changeset moves {dependency}, so no declaration widens the "
                    f"range: correct it on a branch to admit {dependency} {version}, moving "
                    f"only the bound that excludes it (PRJ-002 D1). `pkit validate` reports "
                    "the pair out of range where both are installed."
                )
            leaves = "writes" if dependency in plan.versions.writes else "carries"
            problems.append(
                f"{name}: its range on {dependency}, {version_range!r}, excludes {dependency} "
                f"{version}, the version this release {leaves} for it. {remedy}"
            )
    return problems


def _write_component_version(rel: ComponentRelease) -> None:
    path = rel.component.version_path
    original = path.read_text(encoding="utf-8")
    updated, count = _PACKAGE_VERSION_LINE_RE.subn(rf"\g<1>{rel.new_version}", original, count=1)
    if count == 0:
        raise click.ClickException(
            f"could not find a `version:` line to rewrite in {path} "
            f"(component {rel.component.name!r})"
        )
    path.write_text(updated, encoding="utf-8")
    click.echo(f"{rel.component.name}: {rel.old_version} -> {rel.new_version}")


def _sync_self_host_manifest_backbone(source_kit: Path, new_version: str) -> None:
    """Keep the source repo's own `.pkit/manifest.yaml` recorded states current.

    project-kit self-hosts: its `.pkit/` is both the methodology *source* and a
    notional *install*, but the source repo never runs install/sync/upgrade on
    itself — so its manifest's `backbone_version` froze at genesis while
    `.pkit/VERSION` advanced, leaving `pkit status` permanently misreporting the
    self-host backbone. On a backbone bump the release is the exact moment the
    source repo's backbone moves, so it records the new value here too, as both
    `backbone_version` and `completed_version` (PRJ-007; ADR-065 point 3).

    Keyed to the backbone-bump branch: a capability-only release never reaches
    this, so neither key moves when the backbone did not. Each key's own line is
    rewritten in place, through the pattern the changeset guard admits it by
    (`release_writes`), and the completion's line is added right after the
    backbone's where the manifest has none: the components registry, schema
    version, and comments keep every byte, so the release's manifest diff is
    those lines. Each line is checked on its own, so a run that finds the
    backbone already at the new version still writes a completion left behind.
    A no-op when no manifest exists (an adopter repo running `apply` has no
    self-host manifest to maintain — this is source-repo-only mechanics).
    """
    path = source_kit / SELF_HOST_MANIFEST_NAME
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    match = _MANIFEST_BACKBONE_LINE_RE.search(text)
    if match is None:
        raise click.ClickException(
            f"could not find a `backbone_version:` line to rewrite in {path}"
        )
    updated = text
    if match.group(2) != new_version:
        updated = f"{updated[: match.start(2)]}{new_version}{updated[match.end(2) :]}"
    updated = set_state_line(
        updated, COMPLETED_VERSION_KEY, new_version, after=BACKBONE_VERSION_KEY
    )
    if updated == text:
        return
    path.write_text(updated, encoding="utf-8")
    click.echo(f"Self-host manifest backbone_version and completed_version -> {new_version}")


def render_changelog_entry(
    plan: ReleasePlan, when: date, *, repository_url: str | None = None
) -> str:
    """Render the Keep-a-Changelog block for this release.

    The section is keyed by the backbone's new version + date when the
    backbone moved, else by date alone (a component-only release has no
    backbone tag to key on). A `none` changeset adds no entry, even when its
    component moves (`ComponentRelease.changelog_changesets`, PRJ-002).
    Entries are grouped under Keep-a-Changelog
    category headings; a component that is *not* the backbone is tagged inline
    with its name + new version so a date-keyed section still surfaces which
    component moved. A raised `requires_backbone` floor is stated once per
    component, at the end of the entry of the changeset that set it
    (`ComponentRelease.floor_entry`), so an adopter reads what the component now
    needs. A raised floor on a capability follows it, each in its own sentence,
    and then the capability's widened upper bound, capabilities in name order
    (`ComponentRelease.floor_sentences`). `pr` references become
    reference-style `([#N])` links, resolved in a
    block at the foot of the section (omitted when absent): a URL links as
    written, and a pull request's number links to that pull request of
    `repository_url` (`https://github.com/<owner>/<name>`, which
    `origin_repository_url` reads). Without a repository a number still labels
    its entry but no reference is written for it, so the label links nowhere
    rather than to a broken target.
    """
    backbone = plan.backbone
    if backbone is not None:
        lines = [f"## {backbone.new_version} — {when.isoformat()}", ""]
    else:
        lines = [f"## {when.isoformat()}", ""]

    grouped: dict[str, list[str]] = {}
    refs: dict[str, str] = {}  # link label -> target, for the trailing block
    for rel in plan.releases:
        is_backbone = rel.component.name == BACKBONE
        for cs in rel.changelog_changesets:
            text = cs.note
            for sentence in rel.floor_sentences(cs):
                text = _with_sentence(text, sentence)
            if not text:
                continue
            if not is_backbone:
                text = f"**{rel.component.name} {rel.new_version}** — {text}"
            link = _pr_link(cs.pr, repository_url) if cs.pr else None
            if link is not None:
                label, target = link
                text = f"{text} ([#{label}])"
                if target is not None:
                    refs.setdefault(label, target)
            grouped.setdefault(cs.category or DEFAULT_CATEGORY, []).append(text)

    # Canonical KaC order first; any unrecognised category is preserved after,
    # so a typo is visible in the output rather than silently dropped.
    ordered = list(CHANGELOG_CATEGORIES) + [c for c in grouped if c not in CHANGELOG_CATEGORIES]
    for category in ordered:
        entries = grouped.get(category)
        if not entries:
            continue
        lines.append(f"### {category}")
        lines.extend(f"- {entry}" for entry in entries)
        lines.append("")

    if refs:
        lines.extend(f"[#{label}]: {refs[label]}" for label in sorted(refs, key=int))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _with_sentence(note: str, sentence: str) -> str:
    """`note` followed by `sentence`, punctuated as prose: a period closes a note
    that lacks one first, and a note ending in a list item gets the sentence as
    its own paragraph, so it does not read as part of the item."""
    if not note:
        return sentence
    if _LIST_ITEM_RE.match(note.splitlines()[-1]):
        return f"{note}\n\n{sentence}"
    if not note.endswith(_SENTENCE_ENDS):
        note += "."
    return f"{note} {sentence}"


def _pr_link(pr: str, repository_url: str | None) -> tuple[str, str | None] | None:
    """The `#N` label and the link target of a `pr` value; None when it has no
    number to label with. A pull request's number links to that pull request of
    `repository_url`, and to nothing without one; a URL links as written. A
    value of any other shape — which `release lint` refuses — is labelled by its
    trailing number and linked to nothing, so it cannot break a link either."""
    if _PR_BARE_NUMBER_RE.fullmatch(pr):
        return pr, (f"{repository_url}/pull/{pr}" if repository_url else None)
    match = _PR_NUMBER_RE.search(pr)
    if match is None:
        return None
    return match.group(1), (pr if _PR_URL_RE.fullmatch(pr) else None)


def is_pr_reference(pr: str) -> bool:
    """Whether a `pr` value has one of the two shapes the field takes: the pull
    request's number, or a full URL ending in it."""
    if _PR_BARE_NUMBER_RE.fullmatch(pr):
        return True
    return _PR_URL_RE.fullmatch(pr) is not None and _PR_NUMBER_RE.search(pr) is not None


def github_repository_url(remote: str) -> str | None:
    """The web address — `https://github.com/<owner>/<name>` — of the GitHub
    repository a git remote URL names, in any form git records one; None for a
    remote on any other host, or none. Built from the owner and name alone, so
    no credentials in the remote reach it."""
    match = _GITHUB_REMOTE_RE.match(remote.strip())
    if match is None:
        return None
    return f"{_GITHUB_URL}/{match['owner']}/{match['name']}"


def origin_repository_url(repo_root: Path) -> str | None:
    """The web address of the GitHub repository the `origin` remote of the
    repository at `repo_root` names (`github_repository_url`) — where a
    bare-number `pr` links; None when there is no `origin`, git cannot answer,
    or `origin` is not on GitHub."""
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            cwd=repo_root,
            check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return github_repository_url(result.stdout)


def _write_changelog(repo_root: Path, plan: ReleasePlan, when: date) -> None:
    changelog = repo_root / CHANGELOG_NAME
    repository_url = origin_repository_url(repo_root)
    if repository_url is None:
        unlinked = sum(
            1
            for rel in plan.releases
            for cs in rel.changelog_changesets
            if cs.pr and _PR_BARE_NUMBER_RE.fullmatch(cs.pr)
        )
        if unlinked:
            _warn(
                f"`origin` names no GitHub repository, so {unlinked} pull-request "
                "number(s) label their changelog entries without a link; a full URL "
                "in a changeset's `pr` links wherever the repository lives."
            )
    entry = render_changelog_entry(plan, when, repository_url=repository_url)
    title = "# Changelog\n\n"
    prior = ""
    if changelog.is_file():
        existing = changelog.read_text(encoding="utf-8")
        # Keep any existing `# ` title line; the rest is prior entries.
        if existing.startswith("# "):
            title = existing.split("\n", 1)[0] + "\n\n"
            prior = existing.split("\n", 1)[1].lstrip()
        else:
            prior = existing.lstrip()
    tail = f"\n{prior}" if prior else ""
    changelog.write_text(f"{title}{entry}{tail}", encoding="utf-8")
    click.echo(f"Updated {CHANGELOG_NAME}")


def _delete_changesets(changesets: list[Changeset]) -> None:
    for cs in changesets:
        cs.path.unlink(missing_ok=True)
    if changesets:
        click.echo(f"Consumed {len(changesets)} changeset(s).")


# --- Automation-facing summary + migration-dir alignment -----------------


def release_summary(
    source_kit: Path, plan: ReleasePlan, *, warnings: list[str] | None = None
) -> dict[str, object]:
    """A machine-readable summary of a computed release, for automation.

    Emitted as JSON by `pkit release plan --json` so the release-PR workflow
    can decide whether to open a release PR (`empty`), name the branch/tag
    (`backbone_version`), render the PR body (`releases`, each with the floor
    raise a changeset declared for it, or null, the floors on capabilities it
    declared, and the upper bounds on capabilities it widens or declared it runs
    on), and surface the migration-dir prediction warnings
    (`migration_warnings`). A range that excludes a dependency's version has no
    key: `compute_release` refuses such a release, so `plan --json` fails.
    `warnings`, where given, are the migration-dir warnings in place of those
    `plan`'s versions predict, as for a candidate, whose warnings its release
    versions give.
    """
    backbone = plan.backbone
    return {
        "empty": plan.is_empty,
        "backbone_version": backbone.new_version if backbone is not None else None,
        "releases": [
            {
                "component": rel.component.name,
                "old_version": rel.old_version,
                "new_version": rel.new_version,
                "segment": rel.segment,
                "notes": list(rel.notes),
                "requires_backbone_floor": _floor_summary(rel.floor_raise),
                "requires_capabilities_floors": [
                    _capability_floor_summary(floor) for floor in rel.capability_floors
                ],
                "requires_capabilities_bounds": [
                    _capability_bound_summary(bound) for bound in rel.capability_bounds
                ],
            }
            for rel in plan.releases
        ],
        "changesets_consumed": len(plan.consumed),
        "migration_warnings": (
            migration_dir_mismatches(source_kit, plan) if warnings is None else warnings
        ),
    }


def _capability_bound_summary(bound: CapabilityBoundWidening) -> dict[str, object]:
    """One declared upper-bound widening on a capability for `release_summary`: the
    capability, the bounds before and after (null where the range has none),
    whether the range changes, the version this release writes for the
    capability, the lines `release plan` prints, and the changelog sentence (null
    when the range does not change)."""
    return {
        "capability": bound.capability,
        "from": bound.old_bound,
        "to": bound.new_bound,
        "widened": bound.widens,
        "version": bound.version,
        "lines": bound.lines,
        "changelog": bound.changelog_sentence,
    }


def _capability_floor_summary(floor: CapabilityFloorRaise) -> dict[str, object]:
    """One declared floor raise on a capability for `release_summary`: the
    capability, the floors before and after, whether the range changes, the
    version the changesets name and whether the declaration that set it says
    `release`, the capability's version after the release and whether it moves,
    the lines `release plan` prints, and the changelog sentence (null when the
    range does not change)."""
    return {
        "capability": floor.capability,
        "from": floor.old_floor,
        "to": floor.new_floor,
        "raised": floor.raises,
        "declared": floor.declared,
        "names_release": floor.names_release,
        "version": floor.version,
        "moves": floor.moves,
        "lines": floor.lines,
        "changelog": floor.changelog_sentence,
    }


def _floor_summary(floor: FloorRaise | None) -> dict[str, object] | None:
    """One release's declared floor raise for `release_summary`: the floors before
    and after, whether the range changes, the backbone the changesets name and
    whether the declaration that set it says `release` (false: an explicit
    version), the backbone the release ships and whether it moves, the lines
    `release plan` prints for it, and the sentence the changelog entry carries
    (null when the range does not change)."""
    if floor is None:
        return None
    return {
        "from": floor.old_floor,
        "to": floor.new_floor,
        "raised": floor.raises,
        "declared": floor.declared,
        "names_release": floor.names_release,
        "backbone": floor.backbone,
        "backbone_moves": floor.backbone_moves,
        "lines": floor.lines,
        "changelog": floor.changelog_sentence,
    }


def migration_dir_mismatches(source_kit: Path, plan: ReleasePlan) -> list[str]:
    """Migration dirs whose predicted version the release won't cut: the backbone's,
    and each adapter's and capability's.

    Migration dirs are named `<X.Y.0>` and authored in the same change-set as
    the surface change they migrate (COR-010) — so their name *predicts* the
    release version before the release step computes it. A dir naming a version
    above the version its tier records (`.pkit/VERSION`, or the component's
    `package.yaml`) that the computed release will NOT produce for that tier is
    an orphaned prediction (the migration-dir-prediction coupling flagged on
    #465). Returns human-readable warnings, the backbone's first and then each
    component's by name; empty when aligned. A component whose version is not in
    `major.minor.patch` form has no released version to read past, so its dirs are
    not compared.

    Non-fatal by design: surface is a human judgment (PRJ-002 D2) and a dir may
    legitimately target a later release, so this only warns — it never blocks.
    """
    moving = {rel.component.name: rel for rel in plan.releases}
    warnings: list[str] = []
    for component in discover_components(source_kit):
        if component.name == BACKBONE:
            root, shown, subject = source_kit / "migrations" / "backbone", "backbone", BACKBONE
        elif component.subtree is not None:
            root = source_kit.parent / component.subtree / "migrations"
            shown = root.relative_to(source_kit).as_posix()
            subject = f"{component.kind} {component.name}"
        else:
            continue
        if not root.is_dir():
            continue
        try:
            current_minor = minor_of(component.version)
        except click.ClickException:
            continue
        rel = moving.get(component.name)
        computed_minor = minor_of(rel.new_version) if rel is not None else None
        for entry in sorted(root.iterdir()):
            if not (entry.is_dir() and _VERSION_DIR_RE.match(entry.name)):
                continue
            dir_minor = minor_of(entry.name)
            if dir_minor <= current_minor:
                continue  # at/below the released version — history, not a prediction
            if rel is None:
                article = "an" if subject[0] in "aeiou" else "a"
                warnings.append(
                    f"migration dir {shown}/{entry.name} predicts {article} {subject} release, but "
                    f"the computed release moves no {subject} version (stale prediction? "
                    f"see #465)."
                )
            elif dir_minor != computed_minor:
                warnings.append(
                    f"migration dir {shown}/{entry.name} does not match the computed {subject} "
                    f"release {rel.new_version} (stale version prediction? see #465)."
                )
    return warnings


# --- The surface-without-changeset CI guard (PRJ-002 implications) -------


@dataclass(frozen=True)
class GuardResult:
    """Outcome of the changeset guard for one diff."""

    touched: list[str]  # components whose surface the diff touched
    # Touched components no changeset of the diff's own names (the violations);
    # a pending changeset the diff leaves alone does not count (`diff_changesets`).
    missing: list[str]
    skipped: bool  # the escape hatch (label / --skip) was active
    release_exempt: bool = False  # the diff is only what a release writes (below)
    # Changesets whose floor — `requires_backbone` or `requires_capabilities` — this
    # diff declares for a component it neither touches nor moves (`stray_floors`).
    stray_floors: list[Changeset] = field(default_factory=lambda: [])
    # Each edit this diff makes to the range of an existing `requires_capabilities`
    # entry (`range_edits`), the ones the guard refuses among them.
    range_edits: list[RangeEdit] = field(default_factory=lambda: [])
    # Each pre-release version the tree records, which the default branch never
    # holds (`pre_releases_bound_for_the_default_branch`, ADR-089 point 3).
    pre_releases: list[RecordedPreRelease] = field(default_factory=lambda: [])

    @property
    def surface_ok(self) -> bool:
        """The surface check passes, or the escape hatch or the release exemption
        waives it."""
        return self.skipped or self.release_exempt or not self.missing

    @property
    def refused_ranges(self) -> list[RangeEdit]:
        """The range edits the guard refuses: all but the correction PRJ-002 D1
        allows and the release's own writes."""
        return [edit for edit in self.range_edits if edit.problem is not None]

    @property
    def ok(self) -> bool:
        """The escape hatch and the release exemption waive the surface check
        only: a stray floor, a refused range edit or a pre-release version fails
        the guard either way. A release diff, which only deletes changesets,
        declares no floor to be stray, and its range writes ride on the
        declarations it consumes."""
        return (
            self.surface_ok
            and not self.stray_floors
            and not self.refused_ranges
            and not self.pre_releases
        )


def changed_files(repo_root: Path, base: str) -> list[str]:
    """Repo-root-relative paths changed between `base` and HEAD.

    Uses the merge-base form (`base...HEAD`) so only the branch's own
    changes count — mirroring how the migration-coverage check scopes a PR.
    """
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


def touched_components(components: list[Component], files: list[str]) -> list[str]:
    """Which components' surface the changed `files` touched (heuristic).

    A component (adapter/capability) is touched if any changed file is under
    its subtree; the backbone is touched if any changed file matches a
    `BACKBONE_SURFACE_PREFIXES` entry. This is a path heuristic — surface is
    ultimately a human judgment (PRJ-002 D2) — so it can false-positive and
    false-negative; the `none`-changeset / label escape hatch is the override.
    """
    touched: list[str] = []
    for component in components:
        if component.name == BACKBONE:
            hit = any(_matches_prefix(f, BACKBONE_SURFACE_PREFIXES) for f in files)
        else:
            subtree = f"{component.subtree}/" if component.subtree else None
            hit = subtree is not None and any(f.startswith(subtree) for f in files)
        if hit:
            touched.append(component.name)
    return touched


def _matches_prefix(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == p or path.startswith(p) for p in prefixes)


# --- Release-PR exemption: recognise a release by what it writes ------------
#
# A release PR (opened by release-pr.yml) is `pkit release apply`'s own output:
# the version files, `requires_backbone` lines and self-host backbone_version it
# rewrites, the changelog it prepends, and the consumed `.changes/unreleased/*`
# changesets it *deletes*. That diff trips the surface guard (VERSION and
# package.yaml are surface) while the changesets it would need are exactly the
# files it just consumed — so it would fail with no `skip-changeset` label. It is
# not a *new* surface change; it is the release of already-declared ones. We
# exempt it by *content* — the change set is only what the release writes
# (`release_writes`, the list made of what the release step writes through) —
# rather than by branch name or an env signal: a content signal is
# self-contained (works locally + in CI, on any branch, in any adopter's repo),
# and naming a branch `release/*` does not produce it. The signal is
# intentionally strict: if *any* changed file or line falls outside the list
# (e.g. a stray `src/` edit), the diff is NOT the release itself and the guard
# runs normally — so the exemption can never smuggle real surface through. The
# one file beside the list is an answer file the diff adds
# (`answer_files.is_answer_file`): a release's version bumps edit files that
# documents anchor to, so `pkit friction check` asks the release PR for answers,
# and an answer file is no surface (#2381). It does not mark a release on its
# own, and an answer file the diff edits or removes is outside the list. The
# exemption waives the surface check only, never the floor tie (`GuardResult.ok`).


def _diff_name_status(repo_root: Path, revisions: Sequence[str]) -> list[tuple[str, str]]:
    """(`status`, path) for each change `git diff <revisions>` shows.

    Status is git's `--name-status` letter (`A`/`M`/`D`/…). A rename (`Rxxx`)
    yields its destination path — a release renames nothing (`release_writes`),
    so a rename is simply not the release and falls through to the normal guard.
    """
    result = subprocess.run(
        ["git", "diff", "--name-status", *revisions],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    entries: list[tuple[str, str]] = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        path = parts[-1]  # last field is the (destination) path
        entries.append((status[0], path))
    return entries


def _since(base: str) -> tuple[str]:
    """The diff from where HEAD left `base` (`base...HEAD`), mirroring
    `changed_files`' merge-base scoping."""
    return (f"{base}...HEAD",)


def _file_diff_lines(repo_root: Path, revisions: Sequence[str], path: str) -> list[str]:
    """The content (`+`/`-`) lines of one file's diff, hunk headers stripped."""
    result = subprocess.run(
        ["git", "diff", *revisions, "--", path],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    lines: list[str] = []
    for raw in result.stdout.splitlines():
        if raw.startswith(("+++", "---")):
            continue  # file headers, not content
        if raw.startswith(("+", "-")):
            lines.append(raw[1:])
    return lines


def _changes_only(
    repo_root: Path,
    revisions: Sequence[str],
    path: str,
    patterns: tuple[re.Pattern[str], ...],
) -> bool:
    """True when every line one file's diff adds or removes matches one of
    `patterns`. A blank changed line is tolerated (a whitespace-only hunk edge)."""
    return all(
        not line.strip() or any(pattern.match(line) for pattern in patterns)
        for line in _file_diff_lines(repo_root, revisions, path)
    )


def is_release_diff(source_kit: Path, base: str) -> bool:
    """True when the diff vs `base` — from where HEAD left it — is only what
    `pkit release apply` writes, and the answer files it adds for the answers
    those writes need (`release_change_problem`)."""
    return release_change_problem(source_kit, _since(base)) is None


def release_change_problem(source_kit: Path, revisions: Sequence[str]) -> str | None:
    """What makes the change `git diff <revisions>` shows more than what
    `pkit release apply` writes and the answer files it adds for the answers
    those writes need; None where it is only that — the recogniser `pkit
    release check` reads a release by, and the content half of the predicate
    a release lands by (`release_landing_problem`).

    Every changed file must be one the release writes (`release_writes`, read
    from `source_kit`'s working tree), with a status that write leaves, and —
    for a file the release rewrites in place — only the lines it rewrites
    (verified line-by-line), or an answer file the change adds
    (`answer_files.is_answer_file`, status `A`); and the change must write more
    than the consumed changesets it deletes and the answer files it adds.

    Any other change (a `src/` edit, a doc, a new file under a component subtree,
    a package.yaml line beside its version and floor, an answer file edited or
    removed) is named — the change is then no release, and the surface guard
    runs. An empty change is no release either.
    """
    repo_root = source_kit.parent
    writes = release_writes(source_kit)
    marked = False  # a write that shows a release, not only consumed changesets
    for status, path in _diff_name_status(repo_root, revisions):
        if status == "A" and answer_files.is_answer_file(path):
            continue  # the answers the release's writes need: no surface, no release
        write = next((w for w in writes if w.covers(status, path)), None)
        if write is None:
            return f"{path}, which `pkit release apply` does not write so ({status})"
        if write.lines and not _changes_only(repo_root, revisions, path, write.lines):
            return f"a line of {path} that `pkit release apply` does not write"
        marked = marked or write.marks_release
    if not marked:
        return "no version or changelog `pkit release apply` writes"
    return None


# --- A release lands only what its step wrote, onto its plan's commit -------
#
# ADR-092 point 6. A release PR consumes the changesets pending at the commit of
# the default branch its plan read, so it lands sound only onto that commit, and
# only with what `pkit release apply` wrote there, plus the answer files its
# writes need. The history does not say which commit the plan read, so `apply`
# prints a trailer line naming it, which the release commit and the release
# PR's body carry. The predicate and the trailer's reading live here, once:
# `pkit release merge` applies them at its request, and the queue's check
# (`pkit release check-queue`) to each release a squashing queue's merge holds.

#: The key of the trailer line naming the commit a release's plan read.
PLAN_COMMIT_KEY = "Release-plan-commit"

# The trailer line whole: the key, and a commit's full 40-character id.
_PLAN_COMMIT_LINE_RE = re.compile(rf"{PLAN_COMMIT_KEY}: ([0-9a-f]{{40}})")

#: The way on from every refusal of a release that cannot land as it stands.
RUN_THE_RELEASE_AGAIN = (
    "Run the release again, so that it is planned from the default branch's head, and never "
    "amend the release commit."
)


def plan_commit_line(commit: str) -> str:
    """The trailer line naming `commit`, the commit a release's plan read."""
    return f"{PLAN_COMMIT_KEY}: {commit}"


def plan_commits_named(text: str) -> list[str]:
    """Each commit a trailer line in `text` names, once, in order: a line that
    is the trailer whole, anywhere in a commit message or a pull request's
    body, wherever git would read trailers or not."""
    named: list[str] = []
    for line in text.splitlines():
        match = _PLAN_COMMIT_LINE_RE.fullmatch(line)
        if match is not None and match.group(1) not in named:
            named.append(match.group(1))
    return named


def plan_commit(repo_root: Path) -> str:
    """The commit `pkit release apply` plans from in `repo_root`: HEAD's, in
    full. Raises `click.ClickException` where git cannot name it."""
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD^{commit}"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=False,
    )
    commit = result.stdout.strip()
    if result.returncode != 0 or not commit:
        raise click.ClickException(
            "git names no commit at HEAD, so no trailer line can name the commit the release's "
            "plan read."
        )
    return commit


def release_landing_problem(
    source_kit: Path, *, lands_on: str, plan_commit: str, head: str
) -> str | None:
    """Why a release whose head is commit `head`, landing onto commit
    `lands_on`, does not land sound, or None where it does: the predicate
    every reader applies (ADR-092 point 6). It lands sound where `lands_on` is
    `plan_commit`, the commit its plan read, and its change from that commit
    holds only the files and lines `pkit release apply` writes, plus answer
    files the change adds (`release_change_problem`)."""
    if lands_on != plan_commit:
        return (
            f"it would land on {lands_on[:12]}, and its plan read {plan_commit[:12]}: the "
            "default branch has moved since the release was planned"
        )
    beyond = release_change_problem(source_kit, (plan_commit, head))
    if beyond is not None:
        return (
            f"its change from {plan_commit[:12]}, the commit its plan read, holds more than "
            f"`pkit release apply` writes: {beyond}"
        )
    return None


@dataclass(frozen=True)
class QueuedRelease:
    """A release a merge queue's merge holds, as the queue's check judged it:
    its squash commit, the commit's subject, and why it does not land sound,
    or None where it does."""

    commit: str
    subject: str
    problem: str | None


def check_queue(source_kit: Path, base: str, head: str = "HEAD") -> list[QueuedRelease]:
    """The queue's check (ADR-092 point 6): each commit from `base` to `head`,
    on `head`'s first-parent line and oldest first, whose subject is a
    `chore(release):` one — a squash commit a queue that squashes made of a
    release PR — judged by the predicate (`release_landing_problem`), with its
    parent as the commit it lands on and the trailer in its own message as the
    plan's commit. A commit without the trailer, or naming more than one plan
    commit, or with other than one parent, does not land sound. Reads git
    alone: no fetch and no pull request."""
    repo_root = source_kit.parent
    result = subprocess.run(
        [
            "git",
            "log",
            "-z",
            "--reverse",
            "--first-parent",
            "--format=%H%n%P%n%B",
            f"{base}..{head}",
        ],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    judged: list[QueuedRelease] = []
    for record in result.stdout.split("\0"):
        commit, _, rest = record.lstrip("\n").partition("\n")
        parents, _, message = rest.partition("\n")
        subject = message.partition("\n")[0]
        if not commit or not subject.startswith(RELEASE_TITLE_PREFIX):
            continue
        judged.append(
            QueuedRelease(
                commit, subject, _queued_problem(source_kit, commit, parents.split(), message)
            )
        )
    return judged


def _queued_problem(source_kit: Path, commit: str, parents: list[str], message: str) -> str | None:
    """Why release commit `commit`, with `parents` and `message`, does not
    land sound in the queue's merge, or None where it does."""
    named = plan_commits_named(message)
    problem = trailer_problem(named, "its message")
    if problem is not None:
        return problem
    if len(parents) != 1:
        return f"it has {len(parents)} parents, so it lands on no one commit"
    return release_landing_problem(
        source_kit, lands_on=parents[0], plan_commit=named[0], head=commit
    )


def trailer_problem(named: Sequence[str], where: str) -> str | None:
    """Why the commits `where` names in trailer lines (`plan_commits_named`)
    name no one plan's commit, or None where they name exactly one."""
    if not named:
        return f"{where} carries no `{PLAN_COMMIT_KEY}:` line naming the commit its plan read"
    if len(named) > 1:
        listed = ", ".join(commit[:12] for commit in named)
        return f"{where} names {len(named)} commits as the one its plan read: {listed}"
    return None


def _repo_rel(repo_root: Path, path: Path) -> str:
    """`path` as a POSIX repo-root-relative string (matches git's path form)."""
    return path.relative_to(repo_root).as_posix()


def check_changesets(source_kit: Path, base: str, *, skip: bool = False) -> GuardResult:
    """Run the changeset guard against the diff vs `base`: the surface check and
    the floor tie.

    The surface check passes when every surface-touched component is named by a
    changeset the diff itself adds or edits (`diff_changesets`; any kind,
    including `none`), when the escape hatch is active (`skip=True`, wired from
    the `skip-changeset` PR label), or when the diff is a **release PR** — only
    what `pkit release apply` writes (`is_release_diff`), which has legitimately
    consumed the changesets it would otherwise need. A pending changeset the diff
    leaves alone declares another pull request's change, so it satisfies nothing
    here, whatever component it names. The floor tie (`stray_floors`) is waived
    by neither: it judges only a floor this diff declares, which a release diff
    never does, and an escape hatch that could pass one would let any pull
    request raise any component's floor. Nor is the range tie (`range_edits`),
    which refuses an edit to an existing `requires_capabilities` entry's range
    but the correction PRJ-002 D1 allows, for the same reason. Nor, in the
    methodology's source repository, is the refusal of a pre-release version
    HEAD's tree records (`pre_releases_bound_for_the_default_branch`), which
    reads the tree, not the diff (ADR-089 point 3).
    """
    repo_root = source_kit.parent
    components = discover_components(source_kit)
    files = changed_files(repo_root, base)
    touched = touched_components(components, files)

    pending = load_changesets(repo_root)
    declared = {cs.component for cs in diff_changesets(repo_root, pending, files)}
    missing = [name for name in touched if name not in declared]
    release_exempt = bool(missing) and is_release_diff(source_kit, base)
    return GuardResult(
        touched=touched,
        missing=missing,
        skipped=skip,
        release_exempt=release_exempt,
        stray_floors=stray_floors(repo_root, base, pending, files, touched),
        range_edits=range_edits(source_kit, base, files, components),
        pre_releases=pre_releases_bound_for_the_default_branch(source_kit),
    )


def diff_changesets(
    repo_root: Path, pending: Sequence[Changeset], files: Sequence[str]
) -> list[Changeset]:
    """The pending changesets the diff adds or edits — the ones it declares.

    `files` is the diff's changed paths (`changed_files`). A changeset counts
    when its file is among them: added on the branch, edited (whatever the edit —
    the guard reads which files changed, not what changed in them), or renamed
    into place, which git names by its destination. A pending changeset the diff
    leaves alone is not the diff's — one an earlier pull request merged, or one
    merging the base brought onto the branch — and neither is one only on disk,
    not committed. Reading the diff rather than the directory is what keeps the
    guard from passing on another pull request's declaration.
    """
    changed = set(files)
    return [cs for cs in pending if _repo_rel(repo_root, cs.path) in changed]


def stray_floors(
    repo_root: Path,
    base: str,
    pending: Sequence[Changeset],
    files: Sequence[str],
    touched: Sequence[str],
) -> list[Changeset]:
    """The changesets whose floor — on the backbone, `requires_backbone`, or on
    another capability, `requires_capabilities` — the diff vs `base` declares for
    a component it neither touches nor moves (PRJ-002 D4).

    A floor says the component no longer works on an older backbone, a claim a
    change to the component makes true — or, for a need found after the
    component shipped, a release of the component carrying only the floor. So a
    declaration rides on a diff touching the component's subtree
    (`touched_components`, a path heuristic), or on a changeset that moves the
    component's version (`patch` or above); one on a `none` changeset for a
    component the diff leaves alone has neither behind it.

    The diff declares a floor when it adds or edits a changeset and the floors
    it carries differ from those the file held at the merge base — added, or
    a value or the component changed. A pending changeset an earlier pull request
    merged, or one this diff edits elsewhere (its note, say), declares nothing
    here.
    """
    candidates = [
        cs
        for cs in diff_changesets(repo_root, pending, files)
        if cs.declares_range and cs.segment == "none" and cs.component not in touched
    ]
    if not candidates:
        return []
    merge_base = _merge_base(repo_root, base)
    return [
        cs
        for cs in candidates
        if _declaration_at(repo_root, merge_base, _repo_rel(repo_root, cs.path))
        != (cs.component, cs.requires_backbone, cs.requires_capabilities, cs.runs_on_capabilities)
    ]


def _merge_base(repo_root: Path, base: str) -> str:
    """The commit the diff vs `base` is taken from (`base...HEAD`)."""
    result = subprocess.run(
        ["git", "merge-base", base, "HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    return result.stdout.strip()


def _declaration_at(
    repo_root: Path, rev: str, path: str
) -> tuple[str, str | None, tuple[tuple[str, str], ...], tuple[tuple[str, str], ...]] | None:
    """The component, floor fields and bound field of the changeset at `path` in
    `rev`; None when `rev` has no such file or holds no changeset there."""
    text = _text_at(repo_root, rev, path)
    if text is None:
        return None
    try:
        cs = parse_changeset_text(text, repo_root / path)
    except click.ClickException:
        return None
    return cs.component, cs.requires_backbone, cs.requires_capabilities, cs.runs_on_capabilities


def _text_at(repo_root: Path, rev: str, path: str) -> str | None:
    """The file at `path` in `rev`; None when `rev` has no such file."""
    result = subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=False,
    )
    return result.stdout if result.returncode == 0 else None


# --- The default branch holds release versions alone (ADR-089 point 3) --------
#
# A release candidate's versions live only in its tag: its cut commits them on
# no branch (ADR-089 point 1). A commit that records one could still reach a
# branch, by hand or by a mistaken run. So `pkit release check`, which CI runs
# on every pull request, refuses a tree that records a pre-release version, and
# `pkit release merge` refuses a release PR whose head records one. Neither
# refuses a candidate's own commit, the one its tag names. Both refuse only in
# the methodology's source repository, the one the marker test finds (ADR-059
# point 3): candidates are cut only there (ADR-089 point 2), and anywhere else an
# adopter's own component, or a default branch a tester moved to a candidate,
# may record one.


@dataclass(frozen=True)
class RecordedPreRelease:
    """A pre-release version a tree records: the backbone's, or a component's."""

    component: str
    path: str  # repo-root-relative, git's path form: the file that records it
    version: str

    @property
    def named(self) -> str:
        """The version as a refusal names it: the file, the component and the version."""
        return f"{self.path}: {self.component} at {self.version}"


def recorded_pre_releases(source_kit: Path, rev: str) -> list[RecordedPreRelease]:
    """Each pre-release version the tree at `rev` records: the backbone's in its
    `VERSION`, and each component's in its `package.yaml`, found as
    `discover_components` finds them, in its order. A pre-release is PEP 440's, so a
    development release is one too. A version that does not parse is none here,
    and validation's to refuse."""
    with _kit_at(source_kit, rev, ("package.yaml",)) as copy:
        return [
            RecordedPreRelease(
                component.name,
                component.version_path.relative_to(copy.parent).as_posix(),
                component.version,
            )
            for component in discover_components(copy)
            if _is_pre_release(component.version)
        ]


def _is_pre_release(version: str) -> bool:
    try:
        return Version(version).is_prerelease
    except InvalidVersion:
        return False


def pre_releases_bound_for_the_default_branch(source_kit: Path) -> list[RecordedPreRelease]:
    """The pre-release versions `pkit release check` refuses: each one HEAD's tree
    records, in the methodology's source repository, unless HEAD is a release
    candidate's own commit (`_is_a_candidates_own_commit`). Empty anywhere else."""
    repo_root = source_kit.parent
    if not is_source_checkout(repo_root):
        return []
    recorded = recorded_pre_releases(source_kit, "HEAD")
    if recorded and _is_a_candidates_own_commit(repo_root, "HEAD", recorded):
        return []
    return recorded


def _is_a_candidates_own_commit(
    repo_root: Path, rev: str, recorded: Sequence[RecordedPreRelease]
) -> bool:
    """Whether `rev` is the commit a release candidate's tag names: where the
    backbone records a candidate's version, `X.Y.ZrcN`, the clone's tag
    `vX.Y.ZrcN` names `rev`'s commit."""
    backbone = next((each.version for each in recorded if each.component == BACKBONE), None)
    if backbone is None or not versioning.is_candidate_version(backbone):
        return False
    tagged = _commit_named(repo_root, f"refs/tags/v{backbone}")
    return tagged is not None and tagged == _commit_named(repo_root, rev)


def _commit_named(repo_root: Path, name: str) -> str | None:
    """The commit `name` resolves to in `repo_root`, or None where it names none."""
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=False,
    )
    commit = result.stdout.strip()
    return commit if result.returncode == 0 and commit else None


def release_pr_pre_releases(pr: ReleasePrState, repo_root: Path) -> list[RecordedPreRelease]:
    """The pre-release versions release PR `pr`'s head records, which `pkit release
    merge` refuses, in the methodology's source repository. Empty anywhere else.
    Fetches the head where the clone does not hold it; raises
    `click.ClickException` where it still does not."""
    if not is_source_checkout(repo_root):
        return []
    _fetch_unless_held(repo_root, (pr.head_oid,), base=pr.base_ref, number=pr.number)
    return recorded_pre_releases(repo_root / ".pkit", pr.head_oid)


# --- A range a branch edits (PRJ-002 D1) ---------------------------------------
#
# Once a `requires_capabilities` entry exists, its floor and upper bound move at
# the release, on a changeset's declaration (PRJ-002 D1, D4). The one edit a
# branch makes to the range is the correction D1 allows: an entry whose range
# excludes the version the tree carries for the capability it names is corrected
# to admit it. The guard reads every edit the diff makes to an existing entry's
# range and refuses all but that correction and the release's own writes. No
# escape hatch waives it, as none waives the floor tie.

# A range a correction writes, as YAML reads an entry's `version:`: `>=X.Y.Z,<A.B.C`
# or `>=X.Y.Z`, the shapes the release raises and widens.
_BOUNDED_RANGE_RE = re.compile(r">=\d+\.\d+\.\d+(?:,<\d+\.\d+\.\d+)?")

# How a range moves once its entry exists, which a refused edit ends with.
_DECLARE_RANGE = (
    "Its floor and upper bound move at the release, on a changeset's declaration (PRJ-002 D1, D4)."
)


@dataclass(frozen=True)
class RangeEdit:
    """One edit a diff makes to the range of an existing `requires_capabilities`
    entry: the component whose entry it is, the capability the entry names, and
    the range at the merge base and at HEAD, as the message shows them."""

    dependent: str
    capability: str
    before: str
    after: str
    # Why the guard refuses it; None for the correction PRJ-002 D1 allows, or a
    # write of the release the diff is.
    problem: str | None = None
    corrects: bool = False  # the correction PRJ-002 D1 allows


def range_edits(
    source_kit: Path, base: str, files: Sequence[str], components: Sequence[Component]
) -> list[RangeEdit]:
    """Each edit the diff vs `base` makes to the range of a `requires_capabilities`
    entry the merge base already holds, with why the guard refuses it.

    `files` is the diff's changed paths and `components` the tree's. Each changed
    package file of a component is read at the merge base, where git reports a
    renamed one under its old path, and at HEAD. A capability's ranges are
    compared as version ranges (`_range_key`), so a re-quoting or a respelling of
    the same range is no edit. A capability the diff adds or removes is no edit
    either: D1 lets the branch that adds a dependency write its entry. Nor is
    dropping or reordering a capability's entries, which narrows nothing: a
    capability listed twice is listed once by dropping one.

    An edit passes in two cases. It is the correction PRJ-002 D1 allows
    (`_correction_problem`). Or the diff is a release (`is_release_diff`) and
    consumes a changeset of the dependent that declares the capability's floor or
    upper bound: the release writes the range on that declaration (D4). Without
    that tie, a diff that only rewrites a range line would read as a release."""
    repo_root = source_kit.parent
    changed = set(files)
    found: list[tuple[str, str, list[object], list[object]]] = []
    renamed: dict[str, str] | None = None
    merge_base = ""
    for component in components:
        if component.name == BACKBONE:
            continue
        path = _repo_rel(repo_root, component.version_path)
        if path not in changed:
            continue
        if renamed is None:
            renamed = _renamed_from(repo_root, base)
            merge_base = _merge_base(repo_root, base)
        before_text = _text_at(repo_root, merge_base, renamed.get(path, path))
        after_text = _text_at(repo_root, "HEAD", path)
        if before_text is None or after_text is None:
            continue  # a package file the base does not hold: every entry is added
        before, after = _ranges_by_name(before_text), _ranges_by_name(after_text)
        found.extend(
            (component.name, name, before[name], after[name])
            for name in sorted(before.keys() & after.keys())
            if not Counter(map(_range_key, after[name])) <= Counter(map(_range_key, before[name]))
        )
    if not found:
        return []
    carried = _carried_at(source_kit, merge_base)
    consumed = (
        _consumed_declarations(repo_root, base, merge_base)
        if is_release_diff(source_kit, base)
        else frozenset[tuple[str, str]]()
    )
    edits: list[RangeEdit] = []
    for dependent, name, before, after in found:
        problem = _correction_problem(dependent, name, before, after, carried.get(name))
        written = problem is not None and (dependent, name) in consumed
        edits.append(
            RangeEdit(
                dependent=dependent,
                capability=name,
                before=_shown(before),
                after=_shown(after),
                problem=None if written else problem,
                corrects=problem is None,
            )
        )
    return edits


def _ranges_by_name(package_text: str) -> dict[str, list[object]]:
    """The `version:` of each entry of a package file's `requires_capabilities`, by
    the name it gives, as YAML reads them; a name listed twice keeps both."""
    ranges: dict[str, list[object]] = {}
    for entry in _dependency_entries(package_text):
        name = entry.get("name")
        if isinstance(name, str):
            ranges.setdefault(name, []).append(entry.get("version"))
    return ranges


def _shown(ranges: Sequence[object]) -> str:
    """An entry's range, or a twice-listed name's ranges, as a message shows them."""
    return " and ".join("no range" if value is None else repr(value) for value in ranges)


def _range_key(value: object) -> object:
    """What a range is compared by: the version range it reads as, so a respelling
    of the same range is the same key; the value as written when it reads as none."""
    if isinstance(value, str):
        try:
            return SpecifierSet(value)
        except InvalidSpecifier:
            pass
    return ("unread", repr(value))


def _bounds(value: object) -> tuple[Version, Version | None] | None:
    """The `>=` floor and the `<` upper bound, if any, of a range made of one `>=`
    and at most one `<`, however spelled; None for any other value."""
    if not isinstance(value, str):
        return None
    try:
        specifiers = list(SpecifierSet(value))
    except InvalidSpecifier:
        return None
    floors = [s.version for s in specifiers if s.operator == ">="]
    uppers = [s.version for s in specifiers if s.operator == "<"]
    if len(floors) != 1 or len(uppers) > 1 or len(specifiers) != len(floors) + len(uppers):
        return None
    try:
        return Version(floors[0]), Version(uppers[0]) if uppers else None
    except InvalidVersion:
        return None


def _correction_problem(
    dependent: str,
    capability: str,
    before: Sequence[object],
    after: Sequence[object],
    carried: str | None,
) -> str | None:
    """Why an edit of `dependent`'s range on `capability` is not the correction
    PRJ-002 D1 allows; None when it is.

    The correction writes one entry for the capability, its range `>=X.Y.Z,<A.B.C`
    or `>=X.Y.Z`. It corrects an entry of the merge base whose range excludes
    `carried`, the version the merge base carries for the capability, and is made
    of one `>=` floor and at most one `<` upper bound. Only the bound that
    excludes `carried` moves, and only as far as it needs. A floor above it falls
    to it. An upper bound at or below it rises above it, to its next major at
    most, as the release widens a bound (`versioning.next_major`). The other bound
    stays as it was. A bound past the next major would claim a major the tree does
    not carry, and a floor below `carried` would claim versions nothing in the
    tree vouches for. Where the merge base lists the capability more than once,
    the correction may correct any one of its entries and drop the others."""
    moved = f"{dependent}: its range on {capability} moves from {_shown(before)} to {_shown(after)}"
    if len(after) != 1:
        return f"{moved}, and {dependent} lists {capability} more than once: list it once."
    if carried is None or not versioning.is_release_version(carried):
        return (
            f"{moved}. The tree carries no release of {capability} the range could be "
            f"corrected to admit. {_DECLARE_RANGE}"
        )
    problems = [
        _one_correction_problem(moved, capability, old, after[0], carried) for old in before
    ]
    if None in problems:
        return None
    return next(problem for problem in problems if problem is not None)


def _one_correction_problem(
    moved: str, capability: str, old: object, new: object, carried: str
) -> str | None:
    """Why `new` is not the correction of one range `old` of the merge base, for a
    capability the merge base carries at `carried`; None when it is
    (`_correction_problem`)."""
    from project_kit.connections import range_admits

    old_bounds = _bounds(old)
    if old_bounds is None:
        return (
            f"{moved}. A correction moves a bound of a range made of one `>=` floor and at "
            f"most one `<` upper bound, and {_shown([old])} is not one. {_DECLARE_RANGE}"
        )
    if range_admits(old, carried) is not False:
        return (
            f"{moved}. A branch corrects only a range that excludes the version the tree "
            f"carries, and {_shown([old])} admits {capability} {carried}. {_DECLARE_RANGE}"
        )
    written = isinstance(new, str) and _BOUNDED_RANGE_RE.fullmatch(new) is not None
    new_bounds = _bounds(new) if written else None
    if new_bounds is None:
        return f'{moved}. A correction writes a range ">=X.Y.Z,<A.B.C" or ">=X.Y.Z".'
    version = Version(carried)
    (old_floor, old_upper), (new_floor, new_upper) = old_bounds, new_bounds
    if old_floor > version:
        if new_floor == version and new_upper == old_upper:
            return None
        return (
            f"{moved}. {_shown([old])} excludes {capability} {carried}, the version the "
            f"tree carries, by its floor: a branch may lower the floor to {carried} and "
            "change nothing else (PRJ-002 D1)."
        )
    ceiling = versioning.next_major(carried)
    if new_floor == old_floor and new_upper is not None and version < new_upper <= Version(ceiling):
        return None
    return (
        f"{moved}. {_shown([old])} excludes {capability} {carried}, the version the tree "
        f"carries, by its upper bound: a branch may raise that bound above {carried}, to "
        f"<{ceiling} at most, and change nothing else (PRJ-002 D1)."
    )


def _renamed_from(repo_root: Path, base: str) -> dict[str, str]:
    """The path each file the diff vs `base` renames had at the merge base, by its
    path at HEAD."""
    result = subprocess.run(
        ["git", "diff", "--name-status", "-M", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    renamed: dict[str, str] = {}
    for line in result.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[0].startswith("R"):
            renamed[parts[2]] = parts[1]
    return renamed


def _carried_at(source_kit: Path, rev: str) -> dict[str, str]:
    """The version the tree at `rev` carries for each component but the backbone,
    read as `capability_versions` reads the working tree's: the backbone's version
    and every package and manifest file under the kit, as `rev` holds them."""
    with _kit_at(source_kit, rev, ("package.yaml", "manifest.yaml")) as copy:
        components = {c.name: c for c in discover_components(copy)}
        return dict(capability_versions(copy, components, {}).carries)


@contextmanager
def _kit_at(source_kit: Path, rev: str, names: tuple[str, ...]) -> Generator[Path]:
    """The kit as the tree at `rev` holds it, for as long as the context lasts:
    its backbone's `VERSION` and each file under it named one of `names`,
    written from `rev` into a temporary folder, whose copy of the kit this
    yields at the kit's own path from the folder. Nothing is checked out."""
    import tempfile

    repo_root = source_kit.parent
    kit = _repo_rel(repo_root, source_kit)
    listed = subprocess.run(
        ["git", "ls-tree", "-r", "-z", "--name-only", rev, "--", kit],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    ).stdout.split("\0")
    wanted = [path for path in listed if path == f"{kit}/VERSION" or Path(path).name in names]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for path in wanted:
            text = _text_at(repo_root, rev, path)
            if text is None:
                continue
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        yield root / kit


def _consumed_declarations(
    repo_root: Path, base: str, merge_base: str
) -> frozenset[tuple[str, str]]:
    """(dependent, capability) for each floor or upper bound on a capability that a
    changeset the diff vs `base` deletes declared at the merge base."""
    unreleased = _repo_rel(repo_root, unreleased_dir(repo_root)) + "/"
    declared: set[tuple[str, str]] = set()
    for status, path in _diff_name_status(repo_root, _since(base)):
        if status != "D" or not path.startswith(unreleased):
            continue
        text = _text_at(repo_root, merge_base, path)
        if text is None:
            continue
        try:
            cs = parse_changeset_text(text, repo_root / path)
        except click.ClickException:
            continue
        declared.update(
            (cs.component, name)
            for name, _value in (*cs.requires_capabilities, *cs.runs_on_capabilities)
        )
    return frozenset(declared)


# --- The changeset + changelog format lint (the OBJECTIVE subset) ---------
#
# A *format* lint distinct from the surface guard above: the guard asks
# "does a surface change carry a changeset?"; this asks "is the changeset /
# changelog *well-formed*?". It validates only the mechanically-checkable
# subset — category enum, `pr` shape, body shape, the floor field's value and
# carrier, changelog heading structure — and makes no attempt at the
# plain-language / no-jargon discipline, which is human judgment left to the
# guide (`.pkit/release/README.md`) and review. Same honest stance as the
# guard: a **reminder, not a proof**, with an escape hatch for the cases an
# objective rule necessarily mis-fires on. The floor field sits outside the
# hatch: it is the release's own refusal reported early, and an invalid one
# blocks every later release on `main`.

# A body that is *only* one of these bare references is the objective proxy for
# the "no in-body jargon / references" rule — an entry that says nothing to a
# reader who cannot resolve the reference. Full-match (whole stripped body).
_BARE_REF_RE = re.compile(r"(?:#\d+|ADR-\d+|DEC-\d+|COR-\d+|https?://\S+)", re.IGNORECASE)

# Accepted release-section (`## `) heading shapes. Two forms the generator
# emits (see `render_changelog_entry`): a version optionally dated, or a
# date-only section (a component-only release with no backbone key). The `—`
# em-dash is what the generator writes; a plain `-` and the canonical KaC
# `[version]` brackets are also accepted so a hand-edit in either idiom passes.
# Group 1 is the version: a backbone release the tree records
# (`recorded_backbone_releases`), or the candidate a candidate's tree records
# (`X.Y.ZrcN`, ADR-089 point 9), which `publish-notes` reads as the lint does.
_CHANGELOG_VERSION_HEADING_RE = re.compile(
    r"^## \[?(\d+\.\d+\.\d+(?:rc\d+)?)\]?(?: [—-] \d{4}-\d{2}-\d{2})?$"
)
_CHANGELOG_DATE_HEADING_RE = re.compile(r"^## \d{4}-\d{2}-\d{2}$")
# The tag that opens a component's changelog entry, `- **<component> X.Y.Z** —`
# (`render_changelog_entry`): group 1 the component, group 2 the version it
# released (`recorded_capability_releases`), or its candidate version, `X.Y.ZrcN`,
# in a candidate's tree.
_CHANGELOG_COMPONENT_TAG_RE = re.compile(r"^- \*\*([^*\s]+) (\d+\.\d+\.\d+(?:rc\d+)?)\*\* ")


@dataclass(frozen=True)
class FormatViolation:
    """One objective format problem the lint found."""

    source: str  # where it is, e.g. `changeset foo.yaml` or `CHANGELOG.md:12`
    message: str  # what is wrong (and, where useful, how to fix)


@dataclass(frozen=True)
class LintResult:
    """Outcome of the format lint across all changesets + the changelog."""

    violations: list[FormatViolation]  # the format subset the escape hatch covers
    skipped: bool  # the escape hatch was active
    # A floor or bound field the release refuses (`lint_floor`,
    # `lint_capability_floor`, `lint_capability_bound`), which the escape hatch
    # does not cover: it is for prose rules that mis-fire, and an invalid field
    # blocks every later release on `main` until it is fixed.
    floor_violations: list[FormatViolation] = field(default_factory=lambda: [])

    @property
    def ok(self) -> bool:
        return not self.floor_violations and (self.skipped or not self.violations)


def lint_changeset(cs: Changeset) -> list[FormatViolation]:
    """Objective format checks for one changeset.

    Category (when present) must be a Keep-a-Changelog group, and `pr` (when
    present) the pull request's number or a full URL ending in it
    (`is_pr_reference`). Body checks only apply to changesets that move a
    version (`segment != "none"`) — a `none` changeset never produces a
    changelog line, so its body carries no changelog-format obligation. A body
    that does become a changelog line must be non-empty, not *solely* a bare
    reference, capitalized, and end with a period.
    """
    where = f"changeset {cs.path.name}"
    violations: list[FormatViolation] = []

    if cs.category is not None and cs.category not in CHANGELOG_CATEGORIES:
        violations.append(
            FormatViolation(
                where,
                f"unknown category {cs.category!r} — expected one of "
                f"{', '.join(CHANGELOG_CATEGORIES)}.",
            )
        )

    if cs.pr is not None and not is_pr_reference(cs.pr):
        violations.append(
            FormatViolation(
                where,
                f"`pr` is {cs.pr!r} — give the pull request's number (`503`) or its "
                "full URL (`https://github.com/<owner>/<repo>/pull/503`).",
            )
        )

    if cs.segment == "none":
        return violations  # no changelog line ⇒ no body-format obligation

    body = cs.note
    if not body:
        violations.append(FormatViolation(where, "body is empty."))
        return violations  # the remaining body checks are moot without a body

    if _BARE_REF_RE.fullmatch(body):
        violations.append(
            FormatViolation(
                where,
                f"body is only the bare reference {body!r} — write a plain, "
                "user-facing sentence describing the change.",
            )
        )
    if body[0].islower():
        violations.append(FormatViolation(where, f"body should start capitalized: {body!r}."))
    if not body.endswith("."):
        violations.append(FormatViolation(where, f"body should end with a period: {body!r}."))

    return violations


def lint_floor(
    cs: Changeset, components: Mapping[str, Component], shipped: str, released: Collection[str]
) -> list[FormatViolation]:
    """The floor field of one changeset: what `compute_release` would refuse
    (`floor_problems`, against `shipped`, the backbone the release ships, and
    `released`, the backbone releases the tree records), reported where the
    changeset is written."""
    where = f"changeset {cs.path.name}"
    return [
        FormatViolation(where, problem)
        for problem in floor_problems(cs, components, shipped, released)
    ]


def lint_capability_floor(
    cs: Changeset,
    components: Mapping[str, Component],
    versions: CapabilityVersions,
    recorded: Mapping[str, Collection[str]],
) -> list[FormatViolation]:
    """The `requires_capabilities` field of one changeset: what `compute_release`
    would refuse (`capability_floor_problems`), reported where the changeset is
    written."""
    where = f"changeset {cs.path.name}"
    return [
        FormatViolation(where, problem)
        for problem in capability_floor_problems(cs, components, versions, recorded)
    ]


def lint_capability_bound(
    cs: Changeset, components: Mapping[str, Component], versions: CapabilityVersions
) -> list[FormatViolation]:
    """The `runs_on_capabilities` field of one changeset: what `compute_release`
    would refuse (`capability_bound_problems`), reported where the changeset is
    written."""
    where = f"changeset {cs.path.name}"
    return [
        FormatViolation(where, problem)
        for problem in capability_bound_problems(cs, components, versions)
    ]


def lint_changelog(text: str) -> list[FormatViolation]:
    """Objective structural checks for `CHANGELOG.md`.

    Only the heading *structure* is checked — release-section (`## `) headings
    must match the generator's shape, and category (`### `) headings must be a
    known Keep-a-Changelog group. The entry text itself is not linted (its
    plain-language quality is human judgment, per the guide).
    """
    violations: list[FormatViolation] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        where = f"{CHANGELOG_NAME}:{lineno}"
        if line.startswith("### "):
            category = line[4:].strip()
            if category not in CHANGELOG_CATEGORIES:
                violations.append(
                    FormatViolation(
                        where,
                        f"unknown category heading {category!r} — expected one of "
                        f"{', '.join(CHANGELOG_CATEGORIES)}.",
                    )
                )
        elif line.startswith("## "):
            if not (
                _CHANGELOG_VERSION_HEADING_RE.match(line) or _CHANGELOG_DATE_HEADING_RE.match(line)
            ):
                violations.append(
                    FormatViolation(
                        where,
                        f"malformed release heading {line!r} — expected "
                        "`## <version> — <date>` or `## <date>`.",
                    )
                )
    return violations


def lint_release_format(source_kit: Path, *, skip: bool = False) -> LintResult:
    """Run the objective format lint over pending changesets + `CHANGELOG.md`.

    Passes (ok) when every changeset and the changelog are well-formed, or when
    the escape hatch is active (`skip=True`, wired from a `--skip` flag / the
    `PKIT_CHANGELOG_LINT_SKIP` env var) — except for a floor field the release
    would refuse, which fails either way (`LintResult.floor_violations`). Reads
    committed files only; it needs no PR context, so it runs in the shared check
    aggregator. A floor field is checked against the components discovered under
    `source_kit`, the backbone the release would ship and the backbone releases
    the tree records (`lint_floor`), which are read only when a changeset
    carries one. A `.pkit/VERSION` that holds no version bounds no floor: it is
    reported once, as a floor violation, instead of each floor. A
    `requires_capabilities` field is checked against the version the release
    would write for each component and the version the tree carries, and the
    releases its changelog records (`lint_capability_floor`), and a
    `runs_on_capabilities` field against the versions the release would write
    (`lint_capability_bound`), read only when a changeset carries one. A range
    that excludes a dependency's version is not the lint's: PRJ-002 D4 holds the
    release on it until each dependent declares it runs on that version. The lint
    refuses that declaration until the dependency's change is pending, so
    refusing the range too would let the two land only in one pull request.
    """
    repo_root = source_kit.parent
    changesets = load_changesets(repo_root)
    floor_violations: list[FormatViolation] = []
    if any(cs.requires_backbone is not None for cs in changesets):
        components = {c.name: c for c in discover_components(source_kit)}
        current = components.get(BACKBONE)
        problem = backbone_version_problem(current) if current is not None else None
        if current is not None and problem is not None:
            where = _repo_rel(repo_root, current.version_path)
            floor_violations.append(FormatViolation(where, problem))
        else:
            shipped = shipped_backbone(components, changesets)
            released = recorded_backbone_releases(repo_root, components)
            for cs in changesets:
                floor_violations.extend(lint_floor(cs, components, shipped, released))
    if any(cs.requires_capabilities or cs.runs_on_capabilities for cs in changesets):
        components = {c.name: c for c in discover_components(source_kit)}
        grouped: dict[str, list[Changeset]] = {}
        for cs in changesets:
            grouped.setdefault(cs.component, []).append(cs)
        versions = capability_versions(source_kit, components, grouped)
        recorded = (
            recorded_capability_releases(repo_root)
            if any(cs.requires_capabilities for cs in changesets)
            else {}
        )
        for cs in changesets:
            floor_violations.extend(lint_capability_floor(cs, components, versions, recorded))
            floor_violations.extend(lint_capability_bound(cs, components, versions))

    violations: list[FormatViolation] = []
    for cs in changesets:
        violations.extend(lint_changeset(cs))

    changelog = repo_root / CHANGELOG_NAME
    if changelog.is_file():
        violations.extend(lint_changelog(changelog.read_text(encoding="utf-8")))

    return LintResult(violations=violations, skipped=skip, floor_violations=floor_violations)


# --- The sanctioned release-PR merge path (#475) -------------------------
#
# A release PR (`chore(release): vX` on a `release/*` head) closes no issue, so
# the pm capability's issue-PR merge gate — which *requires* a `Closes #N`
# reference — legitimately refuses it. That gate is universal (adopters install
# it) and must stay project-neutral: a "release PR" is project-kit's own
# release-flow concept and does not belong in it (COR-014). This is the release
# flow's own merge verb — it already owns the release-PR lifecycle
# (the release flow opens the PR and tags it post-merge). It is
# guarded to `release/*` heads so it is not a general issue-PR-gate bypass, and
# it is project-neutral: it merges a PR *by number*, deriving the repo from the
# ambient `gh` context (the git remote), with no hardcoded owner/repo.

# The head-branch prefix `release-pr.yml` uses for the release branch, and the
# Conventional-Commits title prefix it commits under — the two markers that
# identify a release PR. Both are project-kit's release-flow convention.
RELEASE_BRANCH_PREFIX = "release/"
RELEASE_TITLE_PREFIX = "chore(release):"

# CheckRun conclusions / StatusContext states that count as "not blocking a
# merge". SKIPPED and NEUTRAL are non-failures; everything else that is not
# SUCCESS (a failure, or a still-running/pending check) blocks the merge.
_CHECK_PASSING_OUTCOMES = frozenset({"SUCCESS", "NEUTRAL", "SKIPPED"})


@dataclass(frozen=True)
class ReleasePrState:
    """The GitHub PR fields the release-merge gate reads (parsed from `gh`)."""

    number: int
    title: str
    state: str  # OPEN / MERGED / CLOSED (normalised upper-case)
    head_ref: str  # the PR's head branch (headRefName)
    head_oid: str  # the head commit the gate reads (headRefOid); the merge is pinned to it
    base_ref: str  # the branch the PR merges into (baseRefName)
    cross_repository: bool  # head lives in a fork (isCrossRepository)
    url: str
    mergeable: str  # MERGEABLE / CONFLICTING / UNKNOWN (normalised upper-case)
    checks_passing: bool
    failing_checks: tuple[str, ...]  # names (+ outcome) of non-passing checks
    body: str = ""  # the PR's description, whose trailer line names its plan's commit


@dataclass(frozen=True)
class ReleaseMergeDecision:
    """The gate's verdict on a release PR."""

    action: str  # "merge" | "already-done" | "refuse"
    message: str


def _check_identity(check: dict) -> str:
    """The identity a check re-runs under — `name` (CheckRun) / `context` (StatusContext)."""
    return check.get("name") or check.get("context") or "check"


def _check_timestamp(check: dict) -> str:
    """The instant a check's latest run reports, for ordering re-runs.

    A CheckRun carries `completedAt` (terminal) / `startedAt` (running); a
    StatusContext carries `createdAt`. ISO-8601 strings sort chronologically as
    plain strings, so the raw value is enough. Missing ⇒ empty string, which
    sorts first — so a timestamped run always wins over an untimed one, and ties
    (all untimed / equal) fall through to GitHub's roughly-chronological order.
    """
    return check.get("completedAt") or check.get("startedAt") or check.get("createdAt") or ""


def dedupe_to_latest_run(rollup: list[dict]) -> list[dict]:
    """Collapse a `statusCheckRollup` to the latest run per check identity.

    GitHub retains *every* run of a check in the rollup — so a check that failed
    then re-ran green (a fix-and-repush, a label re-trigger) appears twice, and a
    naive reduction counts the stale FAILURE. This keeps only the latest run per
    identity (by timestamp; ties broken by last-listed, GitHub returning roughly
    chronological), matching how `gh pr checks` reports. Output preserves each
    identity's first-seen order so the reduced failing-check list stays stable.
    """
    latest: dict[str, dict] = {}
    for check in rollup:
        identity = _check_identity(check)
        current = latest.get(identity)
        # `>=` keeps the last-listed on a timestamp tie (chronological input).
        if current is None or _check_timestamp(check) >= _check_timestamp(current):
            latest[identity] = check
    return list(latest.values())


def summarize_checks(rollup: list[dict] | None) -> tuple[bool, tuple[str, ...]]:
    """Reduce a `statusCheckRollup` to (all-passing, non-passing-check-labels).

    Handles both node shapes GitHub returns: a CheckRun carries `status`
    (COMPLETED / IN_PROGRESS / QUEUED) + `conclusion` (SUCCESS / FAILURE / …);
    a StatusContext carries `state` (SUCCESS / FAILURE / PENDING / ERROR). A
    check passes only when its outcome is a non-failing terminal one; a
    still-running check blocks (a release PR must be green before merging). An
    empty rollup (no checks configured) is treated as passing.

    The rollup is first deduped to the latest run per check identity
    (`dedupe_to_latest_run`) — GitHub keeps stale runs, so a check that failed
    then re-ran green would otherwise wrongly block the merge (#504).
    """
    failing: list[str] = []
    for check in dedupe_to_latest_run(rollup or []):
        name = _check_identity(check)
        state = str(check.get("state") or "").upper()
        status = str(check.get("status") or "").upper()
        conclusion = str(check.get("conclusion") or "").upper()
        if state:  # StatusContext
            outcome = state
        elif status and status != "COMPLETED":  # CheckRun still running/queued
            outcome = status
        else:  # completed CheckRun
            outcome = conclusion or "PENDING"
        if outcome not in _CHECK_PASSING_OUTCOMES:
            failing.append(f"{name} ({outcome})")
    return (not failing, tuple(failing))


def parse_release_pr(raw: Mapping[str, Any]) -> ReleasePrState:
    """Build a `ReleasePrState` from the JSON `gh pr view --json …` returns."""
    passing, failing = summarize_checks(raw.get("statusCheckRollup"))
    return ReleasePrState(
        number=int(raw.get("number", 0)),
        title=str(raw.get("title", "")),
        state=str(raw.get("state", "")).upper(),
        head_ref=str(raw.get("headRefName", "")),
        head_oid=str(raw.get("headRefOid", "")),
        base_ref=str(raw.get("baseRefName", "")),
        # Absent reads as a fork: the unsafe default for the merge and the
        # delete guards is "same repository", so a missing field must not grant it.
        cross_repository=bool(raw.get("isCrossRepository", True)),
        url=str(raw.get("url", "")),
        mergeable=str(raw.get("mergeable", "")).upper(),
        checks_passing=passing,
        failing_checks=failing,
        body=str(raw.get("body") or ""),
    )


def evaluate_release_pr(pr: ReleasePrState) -> ReleaseMergeDecision:
    """Decide whether a release PR may be merged — pure, no I/O.

    Guards first that the PR *is* a release PR (a `release/*` head under a
    `chore(release):` title); a non-release PR is refused with a pointer to the
    issue-PR gate. An already-merged or closed PR reports cleanly (idempotent —
    not an error). An open release PR merges only when GitHub reports it
    mergeable and every required check is green.
    """
    refusal = release_pr_refusal(pr)
    if refusal is not None:
        return refusal
    if pr.state == "MERGED":
        return ReleaseMergeDecision(
            "already-done", f"PR #{pr.number} is already merged — nothing to do."
        )
    if pr.state == "CLOSED":
        return ReleaseMergeDecision(
            "already-done", f"PR #{pr.number} is closed (not merged) — nothing to merge."
        )
    if pr.state != "OPEN":
        return ReleaseMergeDecision(
            "refuse", f"PR #{pr.number} is in an unexpected state {pr.state!r}."
        )
    if pr.mergeable == "CONFLICTING":
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number} has merge conflicts — resolve them before merging.",
        )
    if pr.mergeable != "MERGEABLE":
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number} mergeability is {pr.mergeable or 'UNKNOWN'!r} (GitHub may "
            "still be computing it) — retry shortly.",
        )
    if not pr.checks_passing:
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number} required checks are not all green: "
            f"{', '.join(pr.failing_checks)}. Not merging a red or in-progress release PR.",
        )
    return ReleaseMergeDecision(
        "merge", f"PR #{pr.number} is a mergeable release PR with green checks."
    )


@dataclass(frozen=True)
class ReleaseMergeReport:
    """What `pkit release merge` came to: the report it prints, and its exit
    code — 0 when the merge and the clean-up are done, :data:`EXIT_ACCEPTED`
    when the merge was accepted and a later run completes it."""

    text: str
    exit_code: int = 0


#: `pkit release merge`'s exit when the merge was accepted but has not been
#: seen to land — a merge queue holds the PR, or GitHub could not be read to
#: confirm a direct merge — or when a merge or an enqueue got no answer and
#: GitHub could not be read since, so whether it was made is not known.
#: Nothing was deleted; the same command run again once GitHub answers lands
#: the PR if it has not, and deletes the head branch once it has merged.
EXIT_ACCEPTED = 4


#: A landing's end as its end document states it, decoded strictly
#: (`pull_request_landing.decode_end`): what release decides on, so it acts
#: on no state the document cannot carry.
_End = Mapping[str, Any]


def _reading(end: _End) -> Mapping[str, Any]:
    """The last reading the landing took, as its end document states it;
    empty where it names none."""
    return cast(Mapping[str, Any], end["reading"] or {})


class ReleaseNotMerged(click.ClickException):
    """The release PR left the merge queue without merging, or its head moved
    after its checks were read: nothing merged, nothing deleted."""

    exit_code = 3


def merge_release_pr(
    repo_root: Path,
    pr_number: int,
    *,
    clearance: session_guard.Clearance,
    dry_run: bool = False,
    wait_seconds: float | None = None,
    force: bool = False,
    say: Callable[[str], None] = click.echo,
) -> ReleaseMergeReport:
    """Merge a release PR through the sanctioned path.

    Fetches the PR (repo derived from the ambient `gh` context — no hardcoded
    owner/repo) and lands it through the backbone's landing sequence
    (`pull_request_landing.land`), by import: release holds no copy of it
    (ADR-061 point 5). Release's own are the release-PR refusal, its gates
    (open, mergeable, checks green), the head it pins — the one whose checks
    its gates read — its options — `force` as the landing's
    `allow_dropped_head`, and a PR already queued in a queue that would not
    make the release's commit waited for with a warning — every word of its
    reports, and what follows the merge: the head branch deleted on the
    service at the head that merged (`pull_request_landing.delete_branch`),
    then locally, only when nothing on it is missing from the merge — neither
    can fail the run, so a detached-HEAD or worktree run still completes
    (#897).

    The landing is planned first, as a dry run: a PR it finds merged has only
    its clean-up run, and one closed has nothing to merge; one it cannot read,
    one already queued at the checked head — waited for, not gated or
    enqueued again — and one queued at another head — taken out of the queue
    — skip the gates. The landing after such a plan allows no merge and no
    enqueue (`no_request`), so a PR that left the queue in between is refused
    with nothing sent, never sent a request no gate of this run saw. Every
    other plan runs the gates first, then the plan's own refusal, then the
    landing, which reads again: where the base merges
    through a queue the PR is enqueued, pinned to the checked head, and the
    run waits for the queue's merge — `wait_seconds` None as long as the
    queue estimates, 0 not at all — saying through `say` where the PR stands;
    without one it squash-merges directly, pinned the same way. Before the
    landing, in a dry run too, it refuses a release that would not land sound
    (`release_pr_problem`), and in the methodology's source repository a
    release PR whose head records a pre-release version
    (`release_pr_pre_releases`, ADR-089 point 3). A dry run
    reports from the plan and lands nothing. Does **not** tag: the flow's
    post-merge tag step cuts the backbone tag on the resulting push to `main`
    (VERSION-driven).

    How the landing ended decides the run, read from its end, never from an
    exit: merged, the clean-up, exit 0; queued or unconfirmed — the queue
    holds it, or whether it merged is not known — :data:`EXIT_ACCEPTED`,
    nothing deleted, a re-run completing it; refused, unreadable or failed,
    `click.ClickException`; its head moved, the queue dropped it, or GitHub
    never reports a merge gh accepted, :class:`ReleaseNotMerged`.

    `clearance` is the cross-repository guard's for `repo_root`, cleared once
    at the entry (`session_guard.clear`): it covers every change the run makes
    there — the landing's requests, the head branch's deletion and the local
    clean-up (ADR-061 point 6).
    """
    session_guard.require(clearance, repo_root)
    pr = parse_release_pr(_gh_pr_view(pr_number, repo_root))
    refusal = release_pr_refusal(pr)
    if refusal is not None:
        raise click.ClickException(refusal.message)
    if not pr.head_oid:
        raise click.ClickException(
            f"`gh pr view {pr.number}` names no head commit for PR #{pr.number}, so there is no "
            "head to land it at. This run asked nothing."
        )
    landing = _ReleaseLanding(pr, repo_root, clearance, wait_seconds, force, say)
    plan = landing.planned()
    number, base = pr.number, pr.base_ref or "the base branch"
    ended, would, reading = plan["ended"], plan["would"], _reading(plan)
    if ended in (pull_request_landing.END_MERGED, pull_request_landing.END_MERGED_ELSEWHERE):
        headline = (
            f"PR #{number} is already merged"
            if pr.state == "MERGED"
            else f"PR #{number} has merged ({reading['description']})"
        )
        return _after_the_merge(
            pr,
            repo_root,
            headline,
            merged_head=plan["merged_head"],
            clearance=clearance,
            dry_run=dry_run,
        )
    if ended == pull_request_landing.END_CLOSED:
        return ReleaseMergeReport(f"PR #{number} is closed (not merged) — nothing to merge.")
    if ended == pull_request_landing.END_UNREADABLE and plan["reason_kind"] is None:
        raise click.ClickException(
            f"cannot tell how {base} merges: {plan['reason']}. This run asked nothing."
        )
    if would == pull_request_landing.WAIT:
        _warn_of_the_queues_commit(pr, plan)
        if dry_run:
            return ReleaseMergeReport(
                f"[dry-run] PR #{number} is in the merge queue for {base} "
                f"({reading['description']}); would {_wait_phrase(wait_seconds)}, then delete "
                f"branch {pr.head_ref!r}; nothing changed."
            )
        say(f"  PR #{number} is already in the merge queue for {base}")
        landing.waiting("the queue to merge it")
        return landing.lands(gated=False)
    if would == pull_request_landing.DEQUEUE_REQUEST:
        if dry_run:
            return ReleaseMergeReport(
                f"[dry-run] PR #{number} is in the merge queue for {base} at head "
                f"{reading['head_oid'][:7]}, not at {pr.head_oid[:7]}, the head whose checks were "
                "read; would take it out of the queue; nothing changed."
            )
        return landing.lands(gated=False)

    decision = evaluate_release_pr(pr)
    if decision.action != "merge":
        raise click.ClickException(decision.message)
    if ended != pull_request_landing.END_PLANNED:
        return landing.reported(plan)
    unsound = release_pr_problem(pr, repo_root)
    if unsound is not None:
        raise click.ClickException(
            f"release PR #{number} would not land what its release step wrote onto the commit its "
            f"plan read: {unsound}. {RUN_THE_RELEASE_AGAIN} Nothing was merged."
        )
    recorded = release_pr_pre_releases(pr, repo_root)
    if recorded:
        named = "\n".join(f"  {each.named}" for each in recorded)
        raise click.ClickException(
            f"release PR #{number} records a pre-release version, and the default branch holds "
            f"release versions alone (ADR-089 point 3):\n{named}\n{RUN_THE_RELEASE_AGAIN} Where "
            "the default branch records a pre-release version itself, give it back its release "
            "version first. Nothing was merged."
        )
    if dry_run:
        if would == pull_request_landing.ENQUEUE_REQUEST:
            return ReleaseMergeReport(
                f"[dry-run] would enqueue PR #{number} ({pr.title!r}) in the merge queue for "
                f"{base}, {_wait_phrase(wait_seconds)}, then delete branch {pr.head_ref!r}; "
                "nothing enqueued."
            )
        return ReleaseMergeReport(
            f"[dry-run] would squash-merge PR #{number} ({pr.title!r}) and delete branch "
            f"{pr.head_ref!r}; nothing merged."
        )
    if would == pull_request_landing.ENQUEUE_REQUEST and reading["dropped_head"]:
        removal = reading["removal"]
        when = f" at {removal['at']}" if removal is not None else ""
        why = f": {removal['reason']}" if removal is not None and removal["reason"] else ""
        say(
            f"  the merge queue dropped PR #{number} at this head{when}{why}; enqueuing it again "
            "(--force)"
        )
    return landing.lands()


class _ReleaseLanding:
    """The release PR's landing through the backbone's sequence: planned
    first (:meth:`planned`), then landed (:meth:`lands`) — both with release's
    options — what release says as it goes, and release's report of how it
    ended (:meth:`reported`)."""

    def __init__(
        self,
        pr: ReleasePrState,
        repo_root: Path,
        clearance: session_guard.Clearance,
        wait_seconds: float | None,
        force: bool,
        say: Callable[[str], None],
    ) -> None:
        self.pr = pr
        self.repo_root = repo_root
        self.clearance = clearance
        self.wait_seconds = wait_seconds
        self.options = pull_request_landing.LandOptions(
            seconds=wait_seconds,
            allow_dropped_head=force,
            queued_bad_shape=pull_request_landing.SHAPE_WARN,
            first_in_queue=True,
        )
        self.say = say
        self.base = pr.base_ref or "the base branch"
        self.rerun = f"`pkit release merge {pr.number}`"
        # What the landing has done, as its events tell it: the last request
        # it sent, how many readings it took, and whether the next reading is
        # the one after a direct merge gh accepted.
        self.request = ""
        self.readings = 0
        self.after_a_merge = False

    def planned(self) -> _End:
        """The landing as a dry run — read and judged, nothing sent — as its
        end document states it. A head the landing refuses — release's view
        names it in another form than a full commit id — ends the run,
        having asked nothing."""
        number = self.pr.number
        try:
            planned = self._land(dry_run=True)
        except ValueError as exc:
            raise click.ClickException(
                f"the landing refuses the head `gh pr view {number}` names for PR #{number}: "
                f"{exc}. This run asked nothing."
            ) from None
        return self._decoded(planned, then="This run asked nothing.")

    def lands(self, *, gated: bool = True) -> ReleaseMergeReport:
        """The landing, and release's report of how it ended, from its end
        document. A landing that follows a plan that skipped the gates
        (`gated` false) allows no merge and no enqueue (`no_request`): a PR
        that left the queue between the plan and the landing gets no request
        no gate of this run saw."""
        number = self.pr.number
        end = self._decoded(
            self._land(dry_run=False, no_request=not gated),
            then=f"Nothing was deleted. Read where it stands with `pkit pull-request read "
            f"{number}` before running {self.rerun} again.",
        )
        for notice in cast(list[Mapping[str, Any]], end["warnings"]):
            if notice["reason_kind"] == pull_request_landing.NOT_READ:
                _warn(
                    f"could not confirm that PR #{number} merged: {notice['reason']}. Reading it "
                    "again."
                )
            elif notice["reason_kind"] == pull_request_landing.AUTO_MERGE_ARMED:
                _warn(
                    f"{notice['reason']}. To keep release PR #{number} from merging so, turn "
                    f"auto-merge off in its merge box, or run `gh pr merge {number} "
                    "--disable-auto`."
                )
            elif notice["reason_kind"] == pull_request_landing.ENQUEUED_INSTEAD:
                _warn(
                    f"GitHub queued release PR #{number} in the merge queue for {self.base} "
                    "instead of merging it, so the queue composes the release's commit, and "
                    "this run did not judge it: a release lands as one squash commit under its "
                    "PR title over its PR body only where the queue squashes and the "
                    "repository's squash-commit defaults are PR_TITLE and PR_BODY. Read them "
                    f"with `pkit pull-request read {number}` and `pkit pull-request "
                    f"squash-defaults`, and, once it has merged, the commit it made on "
                    f"{self.base}."
                )
        return self.reported(end)

    def _decoded(self, landed: pull_request_landing.Landing, *, then: str) -> _End:
        """`landed`'s end as a reader of its document gets it — written, read
        back and decoded strictly (`pull_request_landing.decode_end`) — so
        release decides on nothing the document cannot carry. An end that
        does not decode ends the run, saying `then`."""
        try:
            return pull_request_landing.decode_end(
                json.loads(pull_request_landing.render_json(landed.as_json()))
            )
        except pull_request_landing.NotAnEnd as exc:
            raise click.ClickException(
                f"the landing of release PR #{self.pr.number} ended in a document that states no "
                f"end ({exc}). {then}"
            ) from None

    def _land(self, *, dry_run: bool, no_request: bool = False) -> pull_request_landing.Landing:
        return pull_request_landing.land(
            self.pr.number,
            head=self.pr.head_oid,
            subject=self.pr.title,
            cwd=self.repo_root,
            clearance=self.clearance,
            options=replace(self.options, no_request=no_request),
            dry_run=dry_run,
            on_event=None if dry_run else self.heard,
        )

    # ---- what release says as the landing goes ----------------------------

    def heard(self, event: dict[str, Any]) -> None:
        """One event of the landing, said as release says it: the enqueue,
        a direct merge GitHub does not report merged, and each reading of the
        wait — not the landing's own first reading, which release's view has
        said already."""
        kind = event["event"]
        if kind == "requesting":
            self.request = str(event["request"])
        elif kind == "requested" and event["accepted"]:
            if event["request"] == pull_request_landing.ENQUEUE_REQUEST:
                self.say(f"  enqueued PR #{self.pr.number} in the merge queue for {self.base}")
                self.waiting("the queue to merge it")
            elif event["request"] == pull_request_landing.MERGE_REQUEST:
                self.after_a_merge = True
        elif kind == "reading":
            self._read(cast(Mapping[str, Any], event["reading"]))

    def _read(self, reading: Mapping[str, Any]) -> None:
        self.readings += 1
        if self.readings == 1:
            return
        if self.after_a_merge:
            self.after_a_merge = False
            if reading["merged"]:
                return
            self.say(
                f"  gh pr merge returned, but GitHub does not report PR #{self.pr.number} "
                f"merged: {self.base} may have begun to merge through a queue, which took the "
                "PR in. Waiting for it as for a queued PR."
            )
            self.waiting("GitHub to report it merged")
            return
        self.say(f"  queue:   PR #{self.pr.number} {reading['description']}")

    def waiting(self, awaited: str) -> None:
        """That the run now waits for `awaited`, and how long — said only when
        it waits at all."""
        if self.wait_seconds != 0:
            self.say(
                f"  waiting for {awaited}, "
                f"{pull_request_landing.wait_limit(self.wait_seconds)} (--no-wait returns at once)"
            )

    # ---- how it ended -------------------------------------------------------

    def reported(self, end: _End) -> ReleaseMergeReport:
        """Release's report of how the landing ended, in release's words,
        from its end document's facts: merged, the clean-up, exit 0; closed,
        nothing to merge; queued or unconfirmed, :data:`EXIT_ACCEPTED`,
        nothing deleted. Raises `click.ClickException` for a landing refused,
        unreadable or failed, and :class:`ReleaseNotMerged` for one whose
        head moved, that the queue dropped, or that GitHub never reports
        merged after a request was made."""
        pr, base, rerun = self.pr, self.base, self.rerun
        number = pr.number
        ended, reason, sent = end["ended"], end["reason"], end["sent"]
        if ended in (pull_request_landing.END_MERGED, pull_request_landing.END_MERGED_ELSEWHERE):
            through = (
                " through the merge queue" if end["path"] == pull_request_landing.PATH_QUEUE else ""
            )
            return _after_the_merge(
                pr,
                self.repo_root,
                f"Merged release PR #{number} ({pr.url}){through}.",
                merged_head=end["merged_head"],
                clearance=self.clearance,
            )
        if ended == pull_request_landing.END_CLOSED:
            return ReleaseMergeReport(f"PR #{number} is closed (not merged) — nothing to merge.")
        reading = _reading(end)
        described = reading.get("description") or "not read"
        if ended == pull_request_landing.END_QUEUED:
            if end["reason_kind"] == pull_request_landing.NOT_READ:
                return ReleaseMergeReport(
                    f"[queued] release PR #{number} was handed to the merge queue for {base}, and "
                    f"whether it has merged since could not be read: {reason}. Its head "
                    f"branch is kept; run {rerun} again once it has merged to delete it.",
                    EXIT_ACCEPTED,
                )
            return ReleaseMergeReport(
                f"[queued] release PR #{number} is in the merge queue for {base} ({described}). "
                f"Its head branch is kept until it merges: run {rerun} again once it has merged "
                "to delete it.",
                EXIT_ACCEPTED,
            )
        if ended == pull_request_landing.END_UNCONFIRMED:
            if end["reason_kind"] == pull_request_landing.UNANSWERED:
                return _unconfirmed(pr, reason)
            if sent == pull_request_landing.MERGE_REQUEST:
                return ReleaseMergeReport(
                    f"[unconfirmed] gh accepted the merge of release PR #{number} into {base}, "
                    f"but GitHub could not be read to confirm that it merged: {reason}. Nothing "
                    f"was deleted. Run {rerun} again once GitHub answers: it deletes the head "
                    "branch once the PR has merged.",
                    EXIT_ACCEPTED,
                )
            return ReleaseMergeReport(
                f"[unconfirmed] whether release PR #{number} has merged into {base}, and at which "
                f"head, is not known: {reason}. Nothing was deleted. Run {rerun} again once "
                "GitHub answers: it deletes the head branch once the PR has merged.",
                EXIT_ACCEPTED,
            )
        if ended == pull_request_landing.END_FAILED:
            if end["reason_kind"] == pull_request_landing.NOT_MADE:
                raise _not_seen_made(pr, reason)
            if self.request == pull_request_landing.ENQUEUE_REQUEST:
                raise click.ClickException(
                    f"`gh pr merge {number} --auto` failed: {reason}. Nothing was merged."
                )
            raise click.ClickException(f"`gh pr merge {number}` failed: {reason}")
        if ended == pull_request_landing.END_HEAD_MOVED:
            raise _head_moved(pr, end, rerun)
        if ended == pull_request_landing.END_DROPPED:
            removal = reading.get("removal")
            why = f" GitHub says: {removal['reason']}." if removal and removal["reason"] else ""
            raise ReleaseNotMerged(
                f"release PR #{number} left the merge queue for {base} without merging, as far as "
                f"the queue reports ({described}).{why} Nothing was deleted. Fix what made the "
                f"queue drop it, then run {rerun} again."
            )
        if ended == pull_request_landing.END_NOT_MERGED:
            closed = reading.get("pr_state") == "CLOSED"
            state = "closed without merging" if closed else "still open"
            raise ReleaseNotMerged(f"{_not_merged(number, base, sent, state)} {rerun} again.")
        if ended in (pull_request_landing.END_REFUSED, pull_request_landing.END_UNREADABLE):
            raise click.ClickException(_landing_refusal(pr, end))
        raise click.ClickException(
            f"the landing of release PR #{number} ended {ended!r}, which this command does not "
            f"know. Read where it stands with `pkit pull-request read {number}`."
        )


def _not_merged(number: int, base: str, sent: str | None, state: str) -> str:
    """Release PR `number` out of the queue on two readings with no queue
    seen (the landing's not-merged): what this run sent — a direct merge;
    an enqueue, or nothing, before `base` lost its queue — and how GitHub
    reports it, `state`; up to the re-run it names."""
    if sent == pull_request_landing.MERGE_REQUEST:
        asked = (
            f"gh accepted the merge of release PR #{number} into {base}, but GitHub reports "
            f"it {state}"
        )
    elif sent == pull_request_landing.ENQUEUE_REQUEST:
        asked = (
            f"gh accepted the enqueue of release PR #{number} into {base}, and GitHub now "
            f"reports it {state}, with no merge queue on {base}"
        )
    else:
        asked = (
            f"release PR #{number} was waited for in the merge queue for {base}, and GitHub "
            f"now reports it {state}, with no merge queue on {base}"
        )
    return f"{asked}. Nothing was deleted; look at the PR, then run"


def _unconfirmed(pr: ReleasePrState, reason: str) -> ReleaseMergeReport:
    """The report of a merge or an enqueue of the release PR that got no
    answer, with the PR unreadable since (the landing's unconfirmed,
    `unanswered`): what was asked and that whether it was made is not known,
    claiming neither that the release merged nor that it did not, and the
    command that reads the PR. Nothing was deleted; exit
    :data:`EXIT_ACCEPTED`, as for a direct merge GitHub could not be read to
    confirm, so a run once GitHub answers completes the landing."""
    number = pr.number
    base = pr.base_ref or "the base branch"
    return ReleaseMergeReport(
        f"[unconfirmed] {reason}. Whether release PR #{number} merged into {base}, "
        f"or entered its merge queue, is not known, and nothing was deleted. Read where it "
        f"stands with `pkit pull-request read {number}`, then run `pkit release merge "
        f"{number}` again: it reads the PR first, lands it if it has not, and deletes the head "
        "branch once it has merged.",
        EXIT_ACCEPTED,
    )


def _not_seen_made(pr: ReleasePrState, reason: str) -> click.ClickException:
    """The refusal of a merge or an enqueue of the release PR that got no
    answer, and that two readings since did not see made (the landing's
    failed, `not-made`): what the readings saw, that this run saw nothing
    merged — never that nothing merged, since the service may still apply the
    request — and the reading and the re-run that tell. Exit 1, as a
    refusal: nothing was deleted."""
    number = pr.number
    return click.ClickException(
        f"{reason}. This run saw nothing merged, and nothing was deleted. Read where "
        f"release PR #{number} stands with `pkit pull-request read {number}`, then run `pkit "
        f"release merge {number}` again: it reads the PR first, lands it if it has not, and "
        "deletes the head branch once it has merged."
    )


def _head_moved(pr: ReleasePrState, end: _End, rerun: str) -> ReleaseNotMerged:
    """The release PR's head moved after its checks were read: what taking it
    out of the merge queue came to, from the landing's `dequeue`. Nothing
    was deleted; exit 3."""
    number = pr.number
    moved = (
        f"release PR #{number}'s head moved from {pr.head_oid[:7]} to "
        f"{_reading(end)['head_oid'][:7]} after its checks were read"
    )
    out = cast(Mapping[str, Any] | None, end["dequeue"])
    if out is None:
        return ReleaseNotMerged(
            f"{moved}; it is in no merge queue, and nothing was merged or deleted. Run {rerun} "
            "again once the new head is green."
        )
    if out["accepted"]:
        return ReleaseNotMerged(
            f"{moved}; it was taken out of the merge queue, so nothing unchecked merges. "
            f"Nothing was deleted; run {rerun} again once the new head is green."
        )
    if out["accepted"] is None or out["reason_kind"] == pull_request_landing.NOT_READ:
        return ReleaseNotMerged(
            f"{moved}, and whether taking it out of the merge queue worked is not known "
            f"({out['reason']}): it may still merge commits nothing checked. Read where it "
            f"stands with `pkit pull-request read {number}`; if it is still queued, take it "
            f"out yourself — in the PR's merge box, or `gh pr merge {number} --disable-auto` "
            "while it waits to enter. Nothing was deleted."
        )
    if out["reason_kind"] == pull_request_landing.HAS_MERGED:
        return ReleaseNotMerged(
            f"{moved}, and it merged before it could be taken out of the merge queue: "
            f"{out['reason']}. The commits pushed after its checks were read may be in that "
            f"merge; look at it. Nothing was deleted; run {rerun} again to delete the head "
            "branch now the PR has merged."
        )
    return ReleaseNotMerged(
        f"{moved}, and taking it out of the merge queue failed ({out['reason']}): it may "
        "still merge commits nothing checked. Take it out yourself — in the PR's merge "
        f"box, or `gh pr merge {number} --disable-auto` while it waits to enter. Nothing "
        "was deleted."
    )


#: How long one `git` call that reaches the remote may run in `pkit release
#: merge`, past which it is ended and the run merges nothing.
GIT_REMOTE_SECONDS = 60.0


def release_pr_problem(pr: ReleasePrState, repo_root: Path) -> str | None:
    """Why release PR `pr` would not land sound at its request, or None where
    it would (ADR-092 point 6): read just before the request, on every base,
    from the head of the PR's base branch — the default branch — read from the
    remote, and the PR's head, the one its gates checked.

    The release commit is the one commit past the base's head, on the PR's
    head, whose message carries the trailer line (`plan_commits_named`); the
    PR's body names the same commit, and only it; and the predicate holds
    (`release_landing_problem`) with the base's head as the commit it lands
    on. Fetches the two commits where the clone does not hold them; raises
    `click.ClickException` where the remote cannot be read."""
    base = pr.base_ref
    if not base:
        return f"`gh pr view {pr.number}` names no base branch for it"
    lands_on = _remote_head(repo_root, base)
    _fetch_unless_held(repo_root, (lands_on, pr.head_oid), base=base, number=pr.number)
    carriers = [
        (commit, named)
        for commit, message in _messages_between(repo_root, lands_on, pr.head_oid)
        if (named := plan_commits_named(message))
    ]
    if not carriers:
        return (
            f"no commit of {pr.head_ref} past the head of {base} carries a "
            f"`{PLAN_COMMIT_KEY}:` line naming the commit its plan read"
        )
    if len(carriers) > 1:
        listed = ", ".join(commit[:12] for commit, _ in carriers)
        return (
            f"{len(carriers)} commits of {pr.head_ref} carry the trailer line ({listed}), not one"
        )
    release_commit, named = carriers[0]
    problem = trailer_problem(named, f"its release commit {release_commit[:12]}")
    if problem is not None:
        return problem
    in_body = plan_commits_named(pr.body)
    if not in_body:
        return (
            f"its body carries no `{PLAN_COMMIT_KEY}:` line naming the commit its plan read, "
            "which the squash commit's message takes from the body"
        )
    if in_body != named:
        listed = ", ".join(commit[:12] for commit in in_body)
        return (
            f"its body names {listed} as the commit its plan read, and its release commit "
            f"{release_commit[:12]} names {named[0][:12]}"
        )
    return release_landing_problem(
        repo_root / ".pkit", lands_on=lands_on, plan_commit=named[0], head=pr.head_oid
    )


def _remote_head(repo_root: Path, branch: str) -> str:
    """The commit `branch` is at on the remote, read now (`git ls-remote`);
    raises `click.ClickException` where it cannot be read."""
    ref = f"refs/heads/{branch}"
    answer = _git_remote(repo_root, ["ls-remote", "--exit-code", default_branch.REMOTE, ref])
    for line in answer.splitlines():
        commit, _, name = line.partition("\t")
        if name == ref and pull_request_landing.full_object_id(commit):
            return commit.lower()
    raise click.ClickException(
        f"`git ls-remote {default_branch.REMOTE} {ref}` names no commit for {branch}. Nothing "
        "was merged."
    )


def _fetch_unless_held(repo_root: Path, commits: Sequence[str], *, base: str, number: int) -> None:
    """`commits` held in the clone, fetched with `base` and PR `number`'s head
    where any is not; raises `click.ClickException` where one still is not."""
    if all(_holds(repo_root, commit) for commit in commits):
        return
    _git_remote(
        repo_root,
        [
            "fetch",
            "--no-tags",
            "--quiet",
            default_branch.REMOTE,
            f"refs/heads/{base}",
            f"refs/pull/{number}/head",
        ],
    )
    missing = [commit[:12] for commit in commits if not _holds(repo_root, commit)]
    if missing:
        raise click.ClickException(
            f"the clone does not hold {', '.join(missing)} after a fetch of {base} and PR "
            f"#{number}'s head from {default_branch.REMOTE}, so the release cannot be read. "
            "Nothing was merged."
        )


def _holds(repo_root: Path, commit: str) -> bool:
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{commit}^{{commit}}"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=False,
    )
    return result.returncode == 0


def _git_remote(repo_root: Path, args: list[str]) -> str:
    """`git <args>`, which reaches the remote, bounded by
    :data:`GIT_REMOTE_SECONDS`: its output, or `click.ClickException` where it
    fails, cannot start or is ended at its bound."""
    said = f"`git {' '.join(args)}`"
    try:
        result = command_runner.run_bounded(
            ["git", *args], cwd=repo_root, seconds=GIT_REMOTE_SECONDS
        )
    except OSError as exc:
        raise click.ClickException(f"{said} could not be run ({exc}). Nothing was merged.") from exc
    except subprocess.TimeoutExpired as exc:
        raise click.ClickException(
            f"{said} did not answer within {exc.timeout:g} s, and was ended. Nothing was merged."
        ) from None
    if result.returncode != 0:
        why = result.stderr.strip() or f"exit {result.returncode}"
        raise click.ClickException(f"{said} failed: {why}. Nothing was merged.")
    return result.stdout


def _messages_between(repo_root: Path, base: str, head: str) -> list[tuple[str, str]]:
    """(commit, message) for each commit `head` holds that `base` does not."""
    result = subprocess.run(
        ["git", "log", "-z", "--format=%H%n%B", f"{base}..{head}"],
        capture_output=True,
        text=True,
        cwd=repo_root,
        check=True,
    )
    pairs: list[tuple[str, str]] = []
    for record in result.stdout.split("\0"):
        commit, _, message = record.lstrip("\n").partition("\n")
        if commit:
            pairs.append((commit, message))
    return pairs


def release_pr_refusal(pr: ReleasePrState) -> ReleaseMergeDecision | None:
    """The refusal of a PR that is not a release PR — a `release/*` head under
    a `chore(release):` title, in this repository — else None. A PR on another
    head branch is pointed at the backbone's own landing, `pkit pull-request
    land`, never at a capability's command, which a project may not have
    installed (COR-014). A fork's author chooses its head's name and its
    title, so a PR whose head is in another repository, or that `gh` did not
    place (`parse_release_pr` reads that as a fork), is refused too (#944)."""
    if not pr.head_ref.startswith(RELEASE_BRANCH_PREFIX):
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number} head branch {pr.head_ref!r} is not a release branch "
            f"({RELEASE_BRANCH_PREFIX}*). `pkit release merge` only merges release PRs; "
            f"land any other PR with `pkit pull-request land {pr.number} --head <sha> "
            "--subject <title>`.",
        )
    if not pr.title.startswith(RELEASE_TITLE_PREFIX):
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number} title {pr.title!r} is not a release title (expected a "
            f"{RELEASE_TITLE_PREFIX!r} prefix). Refusing to merge a non-release PR "
            f"through `pkit release merge`.",
        )
    if pr.cross_repository:
        return ReleaseMergeDecision(
            "refuse",
            f"PR #{pr.number}'s head is in another repository, a fork, or `gh pr view` did not "
            "say where it is: release PRs must come from this repository. Refusing to merge it "
            "through `pkit release merge`; nothing was merged or deleted.",
        )
    return None


def _landing_refusal(pr: ReleasePrState, end: _End) -> str:
    """Why the release PR's landing was refused, or could not read what it
    needed, in release's words, from the landing's facts — the queue's commit
    shape and the head it dropped, as the landing judged them.

    The queue makes the squash commit itself, by its own merge method and
    composed from the repository's squash-commit defaults, ignoring what a
    merge command passes: nothing is enqueued on a commit shape that is not
    the release's, or cannot be read (:func:`_squash_commit_problem`). A head
    the queue already dropped is not enqueued again unchanged unless
    `--force`: its checks may have failed on the merge the queue was about to
    make, or a maintainer may have taken it out on purpose — the rule
    project-management's merge verbs keep."""
    base = pr.base_ref or "the base branch"
    kind, reading = end["reason_kind"], _reading(end)
    if end["ended"] == pull_request_landing.END_UNREADABLE and kind is None:
        return f"cannot tell how {base} merges: {end['reason']}. This run asked nothing."
    if kind == pull_request_landing.REQUEST_NOT_ALLOWED:
        described = reading.get("description") or "not read"
        return (
            f"release PR #{pr.number} left the merge queue for {base} between this run's plan "
            f"and its landing (it now reads {described}). The plan found it queued and skipped "
            "the gates, so the landing sent nothing: no merge and no enqueue goes out that no "
            f"gate of this run saw. Run `pkit release merge {pr.number}` again: it plans afresh, "
            "and runs its gates before it merges or enqueues anything."
        )
    if kind == pull_request_landing.QUEUED_AHEAD:
        queued: list[object] = list(reading.get("ahead") or [])
        ahead = ", ".join(f"#{number}" for number in queued)
        return (
            f"the merge queue for {base} holds {ahead or 'another pull request'} ahead of release "
            f"PR #{pr.number}, which would land first, so the release would land on another "
            "commit than its plan read. Nothing was enqueued. Once the queue ahead of it is "
            f"empty, run `pkit release merge {pr.number}` again; where any of them merged, "
            f"{_lower_first(RUN_THE_RELEASE_AGAIN)}"
        )
    if kind in (pull_request_landing.QUEUE_NOT_SQUASH, pull_request_landing.SQUASH_DEFAULTS):
        problem, remedy = _squash_commit_problem(end, base)
        then = f"{remedy}, then re-run. " if remedy else ""
        return f"{problem}. {then}Nothing was enqueued."
    removal = reading.get("removal")
    if kind == pull_request_landing.DROPPED_HEAD and removal is not None:
        why = f"GitHub says: {removal['reason']}" if removal["reason"] else "GitHub gives no reason"
        return (
            f"the merge queue on {base} dropped the PR at its current head "
            f"{reading['head_oid'][:7]} at {removal['at']} ({why}); the same head is not enqueued "
            "again unchanged. Fix what made the queue drop it and push, then re-run; or pass "
            "--force to enqueue this head again. Nothing was enqueued."
        )
    return f"{end['reason']}. Nothing was merged."


def _squash_commit_problem(end: _End, base: str) -> tuple[str, str]:
    """Why the squash commit `base`'s queue makes would not be the release's,
    and what fixes it, from the shape the landing judged; ("", "") when it
    would be, or none was judged.

    A release lands as one squash commit whose subject is the PR title, so
    the queue must squash and the defaults must be the PR title and body;
    defaults that cannot be read are a problem too, with no fix to name but
    reading them again."""
    shape = cast(Mapping[str, Any] | None, end["shape"])
    if shape is None:
        return "", ""
    if not shape["squashes"]:
        method = _reading(end).get("merge_method") or "an unreported method"
        return (
            f"the merge queue on {base} merges by {method}, and a release lands as one "
            "squash commit whose subject is the PR title",
            "Set the queue's merge method to squash in the repository's branch rules",
        )
    if shape["unreadable"] is not None:
        return (
            f"the repository's squash-commit defaults, which the merge queue on {base} "
            f"composes the squash commit from, cannot be read: {shape['unreadable']}",
            "",
        )
    if shape["conforms"] is False:
        return (
            f"the merge queue on {base} composes the squash commit from the repository's "
            f"defaults, title {shape['title']} and message {shape['message']}, and a release lands "
            "under its PR title over its PR body",
            "Set them with `gh api -X PATCH repos/{owner}/{repo} -f "
            "squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY`",
        )
    return "", ""


def _warn_of_the_queues_commit(pr: ReleasePrState, plan: _End) -> None:
    """A release PR already in a queue that would not make the release's
    commit lands as the queue composes it: said, with how to land it as a
    release lands."""
    base = pr.base_ref or "the base branch"
    problem, remedy = _squash_commit_problem(plan, base)
    if problem:
        _warn(
            f"release PR #{pr.number} is already in the merge queue for {base}, but "
            f"{problem}; the PR lands as the queue composes it. To land it as a release "
            f"lands, take it out of the queue (in the PR's merge box), "
            f"{_lower_first(remedy) + ', ' if remedy else ''}then run "
            f"`pkit release merge {pr.number}` again."
        )


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def _after_the_merge(
    pr: ReleasePrState,
    repo_root: Path,
    headline: str,
    *,
    merged_head: str,
    clearance: session_guard.Clearance,
    dry_run: bool = False,
) -> ReleaseMergeReport:
    """What follows the merge — the head branch deleted on the service, then
    the local clean-up — once GitHub reports the PR merged.

    `merged_head` is the head the PR merged at: the remote branch is deleted
    only while its tip is that head (`pull_request_landing.delete_branch`,
    under the `clearance` the run took at its entry), the local branch only
    when the remote one was deleted or is gone and nothing on the local one is
    missing from the merge, and a merge at a head other than the one whose
    checks were read is warned about. What became of the remote branch is
    said in one line, naming the command that deletes it later where it was
    not deleted; none of it fails the run, whose merge is durable.
    """
    if dry_run:
        return ReleaseMergeReport(
            f"[dry-run] {headline}; would delete branch {pr.head_ref!r}; nothing changed."
        )
    if merged_head and pr.head_oid and merged_head != pr.head_oid:
        _warn(
            f"release PR #{pr.number} merged at head {merged_head[:7]}, not at "
            f"{pr.head_oid[:7]}, the head whose checks were read."
        )
    deletion = pull_request_landing.delete_branch(
        pr.number, expect=merged_head, cwd=repo_root, clearance=clearance
    )
    notes = [
        _deletion_note(pr.number, merged_head, deletion, clearance),
        *_git_cleanup_local(
            pr.head_ref,
            pr.base_ref or "main",
            repo_root,
            cross_repository=pr.cross_repository,
            merged_head=merged_head,
            remote=deletion.outcome,
        ),
        *_clone_cleanup(repo_root),
    ]
    return ReleaseMergeReport(
        "\n".join(
            [
                headline if headline.endswith(".") else f"{headline}.",
                *(f"  {note}" for note in notes if note),
                "  Not tagged here: the post-merge tag step cuts the backbone tag on the push "
                "to main (VERSION-driven).",
            ]
        )
    )


def _clone_cleanup(repo_root: Path) -> list[str]:
    """The clone's cleanup at the landing's end, in this process (ADR-120 point 9): its
    words where it showed them, its line, and its warning where the clone passes its size
    limit. It waits for the run up to 5 minutes and never fails the landing."""
    from project_kit import workspace_cleanup

    return workspace_cleanup.run_for_lander(repo_root)


def _deletion_note(
    number: int,
    merged_head: str,
    deletion: pull_request_landing.BranchDeletion,
    clearance: session_guard.Clearance,
) -> str:
    """What became of the release PR's head branch on the service, as the
    report's line: where it was not deleted — kept, refused other than for a
    fork, or unconfirmed — the line names the command that deletes it later,
    at the head the PR merged at, confirming another repository only where
    this run's was."""
    said = f"{deletion.describe()}."
    if deletion.outcome in (pull_request_landing.DELETED, pull_request_landing.GONE):
        return said
    if deletion.reason_kind == pull_request_landing.CROSS_REPOSITORY:
        return said
    head = deletion.merged_head or merged_head
    confirmed = clearance.passed in (session_guard.FLAG, session_guard.TERMINAL)
    flag = f" {session_guard.CONFIRM_OPTION}" if confirmed else ""
    return (
        f"{said} To delete it later: `pkit pull-request delete-branch {number} --expect "
        f"{head}{flag}`."
    )


def _wait_phrase(seconds: float | None) -> str:
    """What a run does once the PR is queued, as a phrase."""
    if seconds == 0:
        return "return once it is queued (--no-wait)"
    return f"wait for its merge, {pull_request_landing.wait_limit(seconds)}"


def _gh_pr_view(pr_number: int, repo_root: Path) -> dict[str, Any]:
    """`gh pr view <n> --json …` from `repo_root`, parsed to a dict — bounded
    as the landing's readings are (`pull_request_landing.GH_READ_SECONDS`),
    through the command runner's one bounded start, so a `gh` that never
    answers ends the run rather than holding it. An answer that is not a JSON
    object ends the run too, having asked nothing."""
    fields = (
        "number,title,state,headRefName,headRefOid,baseRefName,isCrossRepository,"
        "mergeable,url,statusCheckRollup,body"
    )
    try:
        result = command_runner.run_bounded(
            ["gh", "pr", "view", str(pr_number), "--json", fields],
            cwd=repo_root,
            seconds=pull_request_landing.GH_READ_SECONDS,
        )
    except FileNotFoundError as exc:
        raise click.ClickException(
            "`gh` is not on PATH — install the GitHub CLI to merge a release PR."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise click.ClickException(
            f"`gh pr view {pr_number}` did not answer within {exc.timeout:g} s, and was ended. "
            "This run asked nothing."
        ) from None
    if result.returncode != 0:
        raise click.ClickException(f"`gh pr view {pr_number}` failed: {result.stderr.strip()}")
    try:
        answer = cast(object, json.loads(result.stdout))
    except json.JSONDecodeError:
        answer = None
    if not isinstance(answer, dict):
        said = result.stdout.strip()[:200] or "nothing"
        raise click.ClickException(
            f"`gh pr view {pr_number}` answered with something that is not a JSON object "
            f"({said!r}). This run asked nothing."
        )
    return cast(dict[str, Any], answer)


# The landing and the head branch's deletion on the service are
# `pull_request_landing`'s, the one mechanic the project-management
# capability's merge verbs call too. The local clean-up below still mirrors
# that capability's `scripts/_lib/pr_merge.py` (cleanup_local): the
# capability's scripts run as standalone `uv run --script`s that do not import
# `project_kit`, and the local branch is not on the hosting service. Keep the
# two in step: a fix to either (the rule of which clone is moved, the fork-PR
# guard, the merged-head guard on the local delete) belongs in both.
# `tests/test_local_clean_up_parity.py` holds them to one table of cases.


def _warn(message: str) -> None:
    click.echo(f"[warn] {message}", err=True)


def _git_cleanup_local(
    branch: str,
    base_branch: str,
    repo_root: Path,
    *,
    cross_repository: bool,
    merged_head: str,
    remote: str,
) -> list[str]:
    """Switch to the base branch, fast-forward it, delete the local head — best-effort.

    Returns status lines for the report; every failing step warns with git's
    reason and continues, so none can fail the run. Mirrors the
    project-management capability's `_lib/pr_merge.cleanup_local` (see the
    note on keeping the two in step, above `_warn`),
    except the branch returned to is the PR's own base (`baseRefName`) — the
    backbone reads no capability config.

    The clean-up moves the clone only when it is on the branch that merged
    with a clean working tree: no uncommitted changes, untracked files
    included (#2189, as landing's since #2183). A clean clone already on the
    base, where a release is usually merged from, is fast-forwarded there and
    never switched; the local head is kept, said in one line, and a
    fast-forward that fails warns and changes nothing. A clone on another
    branch, on a detached HEAD, or with uncommitted changes holds someone's
    work in progress: a checkout would carry it onto the base, for the next
    commit to land there. Such a clone is left where it is, nothing pulled
    and the local head kept, said in one line; so is one whose working tree
    git cannot read.

    When the checkout cannot happen (the base branch checked out in another
    worktree) the pull is skipped — pulling into whatever IS checked out
    would be wrong — and the local head, still the branch checked out here,
    is kept. A head with no local copy (a release PR opened by CI) is skipped
    silently rather than warned about. `-D` (not `-d`) because a
    squash-merged branch is never an ancestor of the base.

    The local branch goes only with the remote one: it is deleted only when
    `remote`, how the deletion on the service ended, is deleted or gone; one
    kept, refused or unconfirmed keeps the local branch too, said in one line.
    `merged_head` is the head the PR merged at, and is required: the local
    branch is deleted only when everything on it merged — its tip is that
    head or behind it. A branch holding commits the merge does not — work
    since, or a clone that cannot tell, as one without the merged head or
    told no head — is kept with a warning.

    `cross_repository` is required and has no default: for a fork PR the local
    delete is skipped — a local branch sharing the fork branch's name is not
    that PR's head, and `-D` would discard its unpushed work.
    """

    def _git(*argv: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *argv],
            capture_output=True,
            text=True,
            cwd=repo_root,
            check=False,
        )

    def _kept(name: str) -> str:
        tip = _git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").stdout.strip()
        return f" Local branch {name} is kept." if tip else ""

    current, why = _read_the_clone(branch, base_branch, _git)
    if why:
        return [f"left this clone where it is: {why}.{_kept(repr(branch))}"]
    if current != branch:
        # On the base with a clean working tree: fast-forwarded, never
        # switched, and the merged branch's local copy kept.
        result = _git("pull", "--ff-only", "--prune")
        if result.returncode != 0:
            _warn(
                f"git pull failed: {result.stderr.strip()}. This clone stays on {base_branch} "
                f"as it was.{_kept(branch)}"
            )
            return []
        return [
            f"brought {base_branch!r} up to date in this clone, which is on it, not on "
            f"{branch!r}, the branch that merged.{_kept(repr(branch))}"
        ]
    result = _git("checkout", base_branch)
    if result.returncode != 0:
        _warn(
            f"git checkout {base_branch} failed: {result.stderr.strip()}. This clone stays on "
            f"{branch}, and local branch {branch} is kept."
        )
        return []
    notes: list[str] = []
    result = _git("pull", "--ff-only", "--prune")
    if result.returncode != 0:
        _warn(f"git pull failed: {result.stderr.strip()}")
    else:
        notes.append(f"updated local {base_branch!r}.")
    if cross_repository:
        return notes
    tip = _git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").stdout.strip()
    if not tip:
        return notes  # no local copy (the usual case: CI opened the release PR)
    if remote not in (pull_request_landing.DELETED, pull_request_landing.GONE):
        notes.append(
            f"kept local branch {branch!r}: its branch on GitHub was not deleted ({remote}), "
            f"and the local one goes only with it (`git branch -D {branch}` once it has)."
        )
        return notes
    # The commits on the branch the merged head does not hold: none, and
    # everything on it merged. A head this clone does not have fails the
    # count, which keeps the branch too.
    unmerged = _git("rev-list", "--count", f"{merged_head}..{tip}") if merged_head else None
    if unmerged is None or unmerged.returncode != 0 or unmerged.stdout.strip() != "0":
        _warn(
            f"local branch {branch} (at {tip[:7]}) holds commits the merge at "
            f"{merged_head[:7] or 'an unknown head'} does not, or this clone cannot tell; it "
            f"is kept. Delete it yourself once nothing on it is needed "
            f"(`git branch -D {branch}`)."
        )
        return notes
    result = _git("branch", "-D", branch)
    if result.returncode != 0:
        _warn(f"git branch -D {branch} failed: {result.stderr.strip()}")
    else:
        notes.append(f"deleted local branch {branch!r}.")
    return notes


def _read_the_clone(
    branch: str, base_branch: str, git: Callable[..., subprocess.CompletedProcess[str]]
) -> tuple[str, str]:
    """The branch this clone is on ("" on a detached HEAD), and why the local
    clean-up leaves it where it is: "" when the clone is on `branch`, the
    branch that merged, or on `base_branch` with a clean working tree.

    Both are read before either is judged, as project-management's copy reads
    them (`_lib/pr_merge._read_the_clone`)."""
    current = git("symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()
    status = git("status", "--porcelain")
    if current not in (branch, base_branch):
        on = repr(current) if current else "a detached HEAD"
        return current, f"it is on {on}, not on {branch!r}, the branch that merged"
    if status.returncode != 0:
        return (
            current,
            f"git cannot tell whether its working tree is clean ({status.stderr.strip()})",
        )
    if status.stdout.strip():
        return current, "its working tree has uncommitted changes"
    return current, ""


# --- The shareability check (#494) ---------------------------------------
#
# A pre-sharing lint: is a capability ready to be consumed externally-sourced
# (COR-041)? A consumer pulls the capability whole at a pin, reads its
# manifest, and gates compatibility on the declared `requires_backbone` range
# against the consumer's backbone (ADR-040 point 4) — so the capability MUST
# declare a version, a well-formed manifest, and a parseable requires_backbone
# range before it is safe to share. This checks that objective, mechanically
# verifiable subset and reports pass / the specific gaps. It is project-neutral:
# it checks any component by name, with no project-kit-specific assumptions.

# requires_backbone must be a bounded range `>=LOW,<HIGH` — an unbounded or
# open form (`*`, `>=X` with no upper bound) cannot gate a consumer's backbone,
# so it is flagged. Mirrors the bound shape versioning.py's broaden rewrites.
_REQUIRES_BACKBONE_RANGE_RE = re.compile(r"^>=\d+\.\d+\.\d+,<\d+\.\d+\.\d+$")

# Cheaply-detectable local-only assumptions: an absolute filesystem path or a
# `file://` URL in the manifest points at something a consumer will not have.
# A heuristic reminder, not a proof — matched against the raw manifest text.
_LOCAL_PATH_RE = re.compile(
    r'(?m)(?:^|\s|["\':=])(/(?:Users|home|tmp|var|opt|private)/\S+|file://\S+)'
)


@dataclass(frozen=True)
class ShareabilityReport:
    """Outcome of the pre-sharing shareability check for one component."""

    component: str
    gaps: list[str]  # each an actionable "what is missing / malformed"
    warnings: list[str]  # non-blocking heuristics (e.g. local-path smells)

    @property
    def ok(self) -> bool:
        return not self.gaps


def check_shareable(source_kit: Path, component_name: str) -> ShareabilityReport:
    """Check that a capability is ready to be consumed externally-sourced.

    Per COR-041 a consumer pulls the capability whole, reads its manifest, and
    gates on the declared `requires_backbone` range against its own backbone
    (ADR-040). This verifies the objective preconditions for that to work:

    - the named component **exists** and carries a `package.yaml` manifest;
    - the manifest is a **well-formed** mapping with a `component` block;
    - it declares a non-empty **`version`**;
    - it declares a **bounded `requires_backbone` range** (`>=LOW,<HIGH`) the
      consumer's gate can evaluate.

    Cheaply-detectable **local-only assumptions** (absolute paths, `file://`
    URLs in the manifest) are surfaced as non-blocking *warnings* — a heuristic
    reminder, not a proof. The backbone tier is not a shareable component and is
    refused. Returns a `ShareabilityReport`; raises `click.ClickException` only
    when the named component is unknown (a usage error, not a gap).
    """
    if component_name == BACKBONE:
        raise click.ClickException(
            f"{BACKBONE!r} is the backbone tier, not a shareable component. "
            "Pass an adapter or capability name."
        )

    components = {c.name: c for c in discover_components(source_kit)}
    component = components.get(component_name)
    if component is None:
        known = [n for n in sorted(components) if n != BACKBONE]
        raise click.ClickException(
            f"unknown component {component_name!r}. "
            f"Known: {', '.join(known) if known else '(none)'}."
        )

    gaps: list[str] = []
    warnings: list[str] = []

    manifest = component.version_path
    text = manifest.read_text(encoding="utf-8")
    data = _load_yaml_mapping(text)
    if data is None:
        gaps.append(f"manifest {manifest.name} is not a well-formed YAML mapping.")
        return ShareabilityReport(component_name, gaps, warnings)

    comp_block = data.get("component")
    if not isinstance(comp_block, dict):
        gaps.append(f"manifest {manifest.name} has no `component:` mapping.")
        comp_block = {}

    version = comp_block.get("version")
    if not version or not str(version).strip():
        gaps.append("no `component.version` declared — a consumer pins by version.")

    requires_backbone = data.get("requires_backbone")
    if not requires_backbone or not str(requires_backbone).strip():
        gaps.append(
            "no `requires_backbone` declared — a consumer cannot gate compatibility "
            "against its backbone (COR-041)."
        )
    elif not _REQUIRES_BACKBONE_RANGE_RE.match(str(requires_backbone).strip()):
        gaps.append(
            f"`requires_backbone: {str(requires_backbone).strip()!r}` is not a bounded "
            "range `>=LOW,<HIGH` — the consumer's compatibility gate cannot evaluate it."
        )

    for match in _LOCAL_PATH_RE.finditer(text):
        warnings.append(
            f"manifest references what looks like a local-only path ({match.group(1)!r}) — "
            "a consumer will not have it."
        )

    return ShareabilityReport(component_name, gaps, warnings)


def _load_yaml_mapping(text: str) -> dict | None:
    """Parse `text` as YAML; return the mapping, or None if it is not one."""
    from ruamel.yaml import YAML
    from ruamel.yaml.error import YAMLError

    try:
        data = YAML(typ="safe").load(text)
    except YAMLError:
        return None
    return data if isinstance(data, dict) else None


# --- The notes-only GitHub Release (#485) --------------------------------
#
# The verb is neutral: publish a tag's CHANGELOG.md section as a Release
# body, carrying NO artifact — no file, tarball, or wheel, and no
# `--generate-notes`. "Publish notes, attach nothing" is definitional to
# publishing *notes*, not a project-specific gesture; the repo is derived
# from the ambient `gh` context (no hardcoded owner/repo), like the #475
# release-merge wrappers.
#
# The no-artifact *posture* is project-kit's own distribution choice
# (PRJ-004: install stays the git tag, an artifact channel is rejected) and
# carries no force in an adopter's repo — an adopter is free to attach
# artifacts. For project-kit the Release stays a notes overlay on the tag,
# which PRJ-004 explicitly foresaw ("release notes can land later as a
# GitHub Releases overlay without changing the install path").

# The most characters GitHub keeps in a Release's body: its API refuses a
# longer one with "body is too long (maximum is 125000 characters)". GitHub's
# REST reference states no figure; this is the one that refusal names, as the
# release tools that met it report it (#2384). A pull request's body has a
# lower limit of its own (65,536), which this is not.
RELEASE_BODY_LIMIT = 125_000


def extract_changelog_section(text: str, version: str) -> str:
    """Extract one version's section from `CHANGELOG.md` text.

    Returns the lines from that version's `## <version> …` / `## [<version>] …`
    release heading up to (not including) the next release-section (`## `)
    heading — which naturally includes the section's trailing `[#N]:`
    reference-link block, so the notes' links resolve standalone. Reuses
    `_CHANGELOG_VERSION_HEADING_RE` to recognise a well-formed version heading.
    Raises `click.ClickException` when no section matches `version`.
    """
    lines = text.splitlines()
    start, end = _changelog_section_bounds(lines, version)
    return "\n".join(lines[start:end]).rstrip() + "\n"


def _changelog_section_bounds(lines: Sequence[str], version: str) -> tuple[int, int]:
    """The index of `version`'s release heading in the changelog's `lines`, and
    of the next release heading after it (or the end); raises
    `click.ClickException` when no section matches `version`."""
    start = next(
        (i for i, raw in enumerate(lines) if _heading_version(raw.rstrip()) == version),
        None,
    )
    if start is None:
        raise click.ClickException(
            f"{CHANGELOG_NAME} has no section for version {version!r} — expected a "
            f"`## {version}` (or `## [{version}]`) heading. Run `pkit release apply` "
            "first, or check the version."
        )
    end = next(
        (j for j in range(start + 1, len(lines)) if lines[j].rstrip().startswith("## ")),
        len(lines),
    )
    return start, end


def changelog_section_releases(text: str, version: str) -> list[tuple[str, str | None, str]]:
    """Each component the changelog's section for `version` records a release
    of, as `(name, previous, new)`: the backbone at `version` first, then each
    component an entry's `**<component> X.Y.Z**` tag names
    (`render_changelog_entry`), in name order. `previous` is the version the
    nearest older section records for it — a version heading for the backbone,
    a tag for a component — or None where no older section records one. A
    component whose release wrote no entry (a `none` changeset) is not listed.
    Raises `click.ClickException` when no section matches `version`."""
    lines = text.splitlines()
    start, end = _changelog_section_bounds(lines, version)
    released: dict[str, str] = {}
    for line in lines[start + 1 : end]:
        match = _CHANGELOG_COMPONENT_TAG_RE.match(line)
        if match is not None:
            released.setdefault(match.group(1), match.group(2))
    previous: dict[str, str] = {}
    for line in lines[end:]:
        heading = _CHANGELOG_VERSION_HEADING_RE.match(line.rstrip())
        if heading is not None:
            previous.setdefault(BACKBONE, heading.group(1))
        match = _CHANGELOG_COMPONENT_TAG_RE.match(line)
        if match is not None:
            previous.setdefault(match.group(1), match.group(2))
    return [(BACKBONE, previous.get(BACKBONE), version)] + [
        (name, previous.get(name), released[name]) for name in sorted(released)
    ]


def short_release_notes(text: str, version: str, *, changelog_url: str | None) -> str:
    """Notes for `version` that fit where its whole changelog section does not.

    They hold the section's heading, where the whole section is, and the
    version each component moved to, from the one the changelog last recorded
    for it where it records one (`changelog_section_releases`). `changelog_url`
    is the address of `CHANGELOG.md` at the revision that holds the section —
    the release's tag for a Release — and the notes link to the section's
    heading there; without it they name the file and the section. Written for
    any page that shows a release's notes and keeps fewer characters than its
    section holds. Raises `click.ClickException` when no section matches
    `version`.
    """
    lines = text.splitlines()
    start, _ = _changelog_section_bounds(lines, version)
    heading = lines[start].rstrip()
    where = f"the {version} section of `{CHANGELOG_NAME}`"
    if changelog_url:
        where = f"[{where}]({changelog_url}#{_heading_anchor(heading)})"
    out = [
        heading,
        "",
        f"The notes of this release are too long to show here. They are in {where}.",
        "",
        "### Versions",
    ]
    for name, before, after in changelog_section_releases(text, version):
        out.append(f"- {name} {before} → {after}" if before else f"- {name} {after}")
    return "\n".join(out) + "\n"


def _heading_anchor(heading: str) -> str:
    """The anchor GitHub gives a Markdown heading when it renders the file:
    the heading's text in lower case, with every character but a letter, a
    digit, `_`, `-` or a space removed and each space made a `-` — so
    `## 2.0.0 — 2026-10-30` is `200--2026-10-30`."""
    text = heading.lstrip("#").strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def _heading_version(line: str) -> str | None:
    """The version token of a well-formed `## <version> …` heading, else None.

    A date-only section (`## <date>`) has no version and yields None — it never
    matches a requested version. Brackets are stripped so the canonical KaC
    `## [<version>]` idiom matches the same version as the generator's plain form.
    """
    if not _CHANGELOG_VERSION_HEADING_RE.match(line):
        return None
    return line[3:].lstrip().split()[0].strip("[]")


def publish_release_notes(
    repo_root: Path,
    version: str,
    *,
    clearance: session_guard.Clearance,
    dry_run: bool = False,
) -> str:
    """Publish (or update) a notes-only GitHub Release for tag `v<version>`.

    Extracts the version's `CHANGELOG.md` section as the Release body and
    creates the Release for tag `v<version>` — or updates its notes when the
    Release already exists (idempotent: re-running edits rather than errors).
    The Release carries **no artifact** (no file / tarball / wheel and no
    `--generate-notes`): it is a notes overlay on the git-tag install path
    (PRJ-004), never an artifact channel. Repo is derived from the ambient
    `gh` context (no hardcoded owner/repo). `--dry-run` returns the notes it
    would publish, and which form they take, without calling `gh`. Raises
    `click.ClickException` when the version has no changelog section or (via
    `--verify-tag`) the tag is missing.

    A section longer than a Release keeps (`RELEASE_BODY_LIMIT`) is replaced by
    `short_release_notes`: each component's bump, and a link to the section in
    `CHANGELOG.md` at the tag, on the GitHub repository `origin` names
    (`origin_repository_url`, as the changelog's own links are made). The
    notes reach `gh` on its standard input, never as an argument, whose
    length the system caps.

    A candidate's notes, for a version `X.Y.ZrcN`, are read from `CHANGELOG.md` at
    its tag, since only the tag holds the commit that records them, and its Release
    is marked a pre-release, so GitHub never shows a candidate as its latest
    release (ADR-089 point 9). They end with the way into the candidate,
    `pkit pin <candidate>` beside the first hop (`candidates.way_in_notes`;
    ADR-092 point 4), after the section or its short notes alike.

    `clearance` is the cross-repository guard's for `repo_root`, cleared at the
    entry (`session_guard.clear`), before `gh` is asked anything (ADR-061
    point 6).
    """
    session_guard.require(clearance, repo_root)
    tag = f"v{version}"
    candidate = versioning.is_candidate_version(version)
    text = _changelog_at_tag(repo_root, tag) if candidate else _changelog_here(repo_root)
    notes = extract_changelog_section(text, version)
    way_in = f"\n{candidates.way_in_notes(version)}" if candidate else ""
    form = "its whole changelog section"
    if len(notes) + len(way_in) > RELEASE_BODY_LIMIT:
        size = f"{len(notes):,} characters"
        if way_in:
            size += f", {len(notes) + len(way_in):,} with how to try the candidate"
        form = (
            f"short notes, as its changelog section is {size}, past the "
            f"{RELEASE_BODY_LIMIT:,} a GitHub Release keeps"
        )
        repository_url = origin_repository_url(repo_root)
        changelog_url = f"{repository_url}/blob/{tag}/{CHANGELOG_NAME}" if repository_url else None
        notes = short_release_notes(text, version, changelog_url=changelog_url)
    if candidate:
        form += ", then how to try the candidate"
    notes += way_in

    kind = "notes-only GitHub pre-release" if candidate else "notes-only GitHub Release"
    if dry_run:
        return f"[dry-run] would publish {kind} {tag} (no artifact) with {form}:\n\n{notes}"

    if _gh_release_exists(tag, repo_root):
        _gh_release_edit_notes(tag, notes, repo_root, pre_release=candidate)
        return f"Updated {kind} {tag} with {form} (no artifact)."
    _gh_release_create_notes(tag, notes, repo_root, pre_release=candidate)
    return f"Published {kind} {tag} with {form} (no artifact)."


def _changelog_here(repo_root: Path) -> str:
    """The text of the working tree's `CHANGELOG.md`, where a final release's notes
    are read."""
    changelog = repo_root / CHANGELOG_NAME
    if not changelog.is_file():
        raise click.ClickException(
            f"no {CHANGELOG_NAME} at {changelog} — run `pkit release apply` first."
        )
    return changelog.read_text(encoding="utf-8")


def _changelog_at_tag(repo_root: Path, tag: str) -> str:
    """The text of `CHANGELOG.md` at the commit `tag` names, where a candidate's
    notes are read: only its tag holds that commit (ADR-089 point 1)."""
    try:
        result = subprocess.run(
            ["git", "show", f"refs/tags/{tag}:{CHANGELOG_NAME}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=repo_root,
            check=False,
        )
    except OSError as exc:
        raise click.ClickException(f"`git` could not be run ({exc}).") from exc
    if result.returncode != 0:
        said = result.stderr.strip() or f"exit status {result.returncode}"
        raise click.ClickException(
            f"{CHANGELOG_NAME} cannot be read at the tag {tag} (git says: {said}). A "
            "candidate's notes are read at its tag, since no branch holds its commit: fetch "
            f"the tag (`git fetch {default_branch.REMOTE} tag {tag}`), and run again."
        )
    return result.stdout


def _gh_release_exists(tag: str, repo_root: Path) -> bool:
    """True when a GitHub Release for `tag` already exists (drives idempotency).

    A non-zero `gh release view` is read as "no such Release" so the caller
    falls to the create path; a genuinely broken `gh` (missing binary) is a
    clear error rather than a silent "does not exist".
    """
    try:
        result = subprocess.run(
            ["gh", "release", "view", tag],
            capture_output=True,
            text=True,
            cwd=repo_root,
            check=False,
        )
    except FileNotFoundError as exc:
        raise click.ClickException(
            "`gh` is not on PATH — install the GitHub CLI to publish release notes."
        ) from exc
    return result.returncode == 0


def _gh_release_create_notes(
    tag: str, notes: str, repo_root: Path, *, pre_release: bool = False
) -> None:
    """Create a notes-only Release for `tag` — notes body, NO artifact.

    `--verify-tag` makes `gh` refuse when the git tag does not exist (the clear
    missing-tag error). Deliberately no positional file argument and no
    `--generate-notes`: the Release is a pure notes overlay on the tag install
    path (PRJ-004), never an artifact channel. Title is the tag. The notes go
    on standard input (`--notes-file -`), so no length of theirs meets the
    cap the system puts on one argument. A `pre_release`, a candidate's, is
    marked so (`--prerelease`), which GitHub never shows as the latest release.
    """
    command = ["gh", "release", "create", tag, "--title", tag, "--notes-file", "-", "--verify-tag"]
    if pre_release:
        command.append("--prerelease")
    try:
        result = subprocess.run(
            command,
            input=notes,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=repo_root,
            check=False,
        )
    except FileNotFoundError as exc:
        raise click.ClickException(
            "`gh` is not on PATH — install the GitHub CLI to publish release notes."
        ) from exc
    if result.returncode != 0:
        raise click.ClickException(f"`gh release create {tag}` failed: {result.stderr.strip()}")


def _gh_release_edit_notes(
    tag: str, notes: str, repo_root: Path, *, pre_release: bool = False
) -> None:
    """Update an existing Release's notes for `tag` — notes only, NO artifact.

    Edits only the notes body (the idempotent re-run path); title and the
    no-artifact posture are unchanged. The notes go on standard input, as for
    `_gh_release_create_notes`. A `pre_release`, a candidate's, is kept marked so.
    """
    command = ["gh", "release", "edit", tag, "--notes-file", "-"]
    if pre_release:
        command.append("--prerelease")
    try:
        result = subprocess.run(
            command,
            input=notes,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=repo_root,
            check=False,
        )
    except FileNotFoundError as exc:
        raise click.ClickException(
            "`gh` is not on PATH — install the GitHub CLI to publish release notes."
        ) from exc
    if result.returncode != 0:
        raise click.ClickException(f"`gh release edit {tag}` failed: {result.stderr.strip()}")
