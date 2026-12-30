"""Agent overlay diagnostics + reconcile + adopt (per COR-013).

The `pkit agents` surface: a read-only diagnostic of which kit-shipped agents
will deploy vs. be skipped. An agent is skipped only when it references an
overlay *category* the adopter's `.pkit/agents/project/overlay.yaml` does not
define through a *hard* channel (any list key or `reads.paths` /
`reads.records`); a category referenced *only* via `reads.patterns` is an
**optional read** (ADR-052) whose absence never skips — the agent deploys
without it and the undefined optional categories surface in their own
`Optional` footer state, in the line `pkit status` says of them too
(:func:`optional_reads_line`). Plus an explicit `reconcile` that surfaces the
missing categories into the overlay as
commented stubs or (when the conventional default directory exists) as
uncommented, deploy-ready entries, and an explicit `adopt` that creates the
conventional directories, wires the overlay uncommented, and deploys the agent
in one step.

This is a *backbone* read of *backbone-defined* artifacts: the agent
frontmatter format and the `<category>` placeholder convention are fixed by
COR-013 and shared across adapters. Only the *substitution + write* of a
resolved agent into a harness location is adapter-specific (the claude-code
adapter's `deploy-agents.sh` / `_resolve_agent.py`). Which definition of a name
is the agent, it asks the picker the deploy asks (`agent_definitions`, ADR-087).
Which fields of a definition name a category, through which channel, and what
the overlay gives each one, it asks the agents area's reader of overlay values,
`.pkit/agents/overlay_values.py`, the deploy's own reader, loaded through
`agent_overlay_values` (ADR-110 point 1). It keeps no reading of its own. It
never writes a resolved agent; deployment stays the adapter's job.

:func:`load_overlay_values` and :func:`expand_placeholders` are the backbone's
way to that reader's answer, so every backbone consumer (the reference-graph's
exactly-one-owner check, per COR-013 rule 5) resolves placeholders as the deploy
does. Where the overlay does not read, :func:`load_overlay_values` raises
`agent_overlay_values.OverlayUnread`, and each caller says it cannot tell.

The overlay's per-agent block carries one more thing than categories: the
agent's model and effort (#1047). :func:`load_overlay_values` sets those keys
apart, and ``pkit agents`` reports each agent's effective setting, resolved by
:mod:`project_kit.agent_policy`.

``pkit agents`` and ``pkit status`` also name each deployed copy out of date with
the overlay, and each overlay path an agent reads that matches no file, both from
one call, :func:`agent_findings` (COR-075 point 7, ADR-110 point 5).

The deploy ignores an override for an agent no source ships, and one naming a
category the agent's definition does not reference. :func:`unknown_overrides`
finds each from the same resolution, and ``pkit agents`` and the reference
graph's validation warn of it (#2468), as of a dotted category no installed
capability declares (:func:`undeclared_capability_categories`).

A capability's write categories (COR-073, ADR-088) are filled here too: the fill
commands, `reconcile --write` and `adopt`, write the default a capability's
query answers where the project set no value, and `reconcile` alone moves a
value still as written to a newer answer. :func:`plan_defaults` decides each
category's outcome for every writer, the capability's install among them, and
the status report shows a written value its query now answers otherwise
(:func:`written_defaults_drift`). The written line and the query live in
:mod:`project_kit.write_categories`.
"""

from __future__ import annotations

import io
import re
import shlex
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import click
from ruamel.yaml import YAML

from project_kit import (
    agent_definitions,
    agent_overlay_values,
    agent_policy,
    agents_pkit,
    cli_render,
    docs_roots,
    lifecycle_ownership,
    project_config,
)
from project_kit import agents as agent_files
from project_kit import write_categories as wcat

# Conventional default paths for well-known overlay categories, relative to
# the project root, **under the default documentation root** — the fallback
# literals (`docs/architecture`, `docs/architecture/decisions`). Per COR-049
# point 4 a category that locates a folder of documents derives from the
# project's *internal root* plus its conventional sub-path; the sub-paths are
# the one list the backbone owns, `docs_roots.CONVENTIONAL_SUBPATHS`. Register
# a new category's default there. reconcile / adopt resolve the defaults at
# run time through :func:`conventional_category_defaults`, so a project that
# declared another internal root gets its own locations; with the default root
# they equal this map exactly, so nothing changes for existing adopters.
#
# A category with no sub-path has no conventional default → always a commented
# stub.
CONVENTIONAL_CATEGORY_DEFAULTS: dict[str, str] = docs_roots.default_conventional_locations()


def conventional_category_defaults(target_root: Path) -> dict[str, str]:
    """The conventional default directory per category, derived from the
    project's internal documentation root (COR-049 point 4)."""
    return docs_roots.conventional_locations(target_root)


def write_carrying_categories(target_root: Path) -> frozenset[str]:
    """Overlay categories that carry write authority and ship as `[]` (ADR-051).

    Read from the tree's `.pkit/lifecycle/ownership.py`, through the backbone's
    one loader of it (`lifecycle_ownership`), so the set is declared once. An
    unreachable module — a tree that has not synced since the lifecycle area
    started carrying it — yields the empty set, which makes every category take
    the conventional-default path, the behaviour that predates the category.
    The deploy resolver, whose check is the load-bearing one, fails loudly
    instead.
    """
    mod = lifecycle_ownership.load_ownership(target_root)
    if mod is None:
        return frozenset()
    return frozenset(mod.WRITE_CARRYING_CATEGORIES)


_FRONTMATTER_RE = re.compile(r"^---\n(.*?\n)---\n", re.DOTALL)
_yaml = YAML(typ="safe")


@dataclass(frozen=True)
class AgentOverlayStatus:
    """Resolution readiness of one kit-shipped agent against the overlay."""

    name: str
    namespace: str  # "core" | "project" | "capability:<cap>"
    source: Path
    referenced: tuple[str, ...]  # overlay categories the agent references
    missing: tuple[str, ...]  # referenced but undefined (overrides considered)
    optional: tuple[str, ...]  # of `referenced`, those this agent reads optionally
    # Effective model and effort, in `agent_policy.POLICY_KEYS` order (#1047).
    policy: tuple[agent_policy.Setting, ...] = ()

    @property
    def deployable(self) -> bool:
        # An undefined *optional* read (a patterns-only category, ADR-052) does
        # not block: it drops at deploy and the agent ships as a generalist.
        # Only an undefined *hard* category skips the agent.
        return not (set(self.missing) - set(self.optional))


# --- discovery (the picker's answer, ADR-087) ----------------------------------


def discover_kit_agents(
    target_root: Path, *, release: Path | None = None
) -> dict[str, tuple[str, Path]]:
    """Return ``{name: (place, file)}`` for each name whose agent has one text.

    Which definition of a name is the agent is the picker's to say
    (`agent_definitions`, ADR-087): the place is ``project``, ``core`` or
    ``capability:<name>``, as the picker writes it. A name whose agent is
    refused for holding both layouts, one with no agent, and one the picker
    cannot tell are left out, and the validator reports each. *release* is the
    `.pkit/` tree of the release a command that changes which capabilities are
    installed brings, which the picker is loaded from (ADR-087 point 2). Raises
    `agent_definitions.Unreachable` where the picker cannot be reached.
    """
    return agent_definitions.agents(agent_definitions.answer(target_root, release=release))


# --- reference-detection (the reader of overlay values' answer) ---------------


def placeholder_category(target_root: Path, item: object) -> str | None:
    """The category name of a `<category>` list item, or None for a literal entry,
    as the reader of overlay values tests it."""
    category: Any = agent_overlay_values.load(target_root).placeholder(item)
    return cast("str | None", category)


def agent_front_matter(source: Path) -> dict[str, Any]:
    """An agent file's parsed front matter; empty when it has none or it is not a mapping."""
    m = _FRONTMATTER_RE.match(source.read_text(encoding="utf-8"))
    if not m:
        return {}
    fm = _yaml.load(io.StringIO(m.group(1))) or {}
    return fm if isinstance(fm, dict) else {}


def agent_referenced_categories(target_root: Path, source: Path) -> set[str]:
    """Categories an agent references, as the reader of overlay values names them."""
    hard, optional = agent_category_roles(target_root, source)
    return hard | optional


def agent_category_roles(target_root: Path, source: Path) -> tuple[set[str], set[str]]:
    """Split an agent's referenced categories into ``(hard, optional)``, by the
    channel the reader of overlay values gives each (ADR-052, ADR-110 point 1): a
    category any required field names is *hard*, one only ``reads.patterns`` names
    is *optional*.

    ``hard`` and ``optional`` are disjoint and together equal
    :func:`agent_referenced_categories`.
    """
    reader = agent_overlay_values.load(target_root)
    named: Any = reader.named_categories(agent_front_matter(source))
    hard = {str(n.category) for n in named if n.channel == reader.REQUIRED}
    optional = {str(n.category) for n in named if n.channel == reader.OPTIONAL}
    return hard, optional


# --- overlay ----------------------------------------------------------------

# The adopter overlay, relative to the project root.
OVERLAY_PATH = Path(".pkit") / "agents" / "project" / "overlay.yaml"


# What a command that needs a missing overlay names: the one command that creates it
# outside the lifecycle (ADR-065 point 11). `pkit init` refuses a project that has one.
_OVERLAY_REPAIR = "run `pkit agents reconcile --write`, which creates it from the seed."


def _overlay_path(target_root: Path) -> Path:
    return target_root / OVERLAY_PATH


@dataclass(frozen=True)
class OverlayValues:
    """The overlay's category *values*, as the reader of overlay values reads them.

    ``overlay`` is the reader's answer, and ``reader`` the reader itself.
    ``defaults`` holds each top-level key but the reserved ``overrides``, and
    ``overrides`` each agent's override, each key with its value: a tuple of
    strings, or None for a key given with no value. The policy keys of an override
    block (``model``, ``effort`` — #1047) are not categories, so the reader gives
    none: they sit apart in ``policy``, keyed by agent the same way.
    """

    overlay: Any
    reader: Any
    policy: dict[str, dict[str, Any]] = field(default_factory=lambda: {})

    @property
    def defaults(self) -> dict[str, tuple[str, ...] | None]:
        """Each top-level category key, with its value."""
        top: Mapping[str, Any] = self.overlay.top
        return {str(key): given.values for key, given in top.items()}

    @property
    def overrides(self) -> dict[str, dict[str, tuple[str, ...] | None]]:
        """Each agent's override, each category key with its value."""
        blocks: Mapping[str, Mapping[str, Any]] = self.overlay.overrides
        return {
            str(agent): {str(key): given.values for key, given in block.items()}
            for agent, block in blocks.items()
        }

    def resolve(self, agent_name: str, category: str) -> tuple[str, ...] | None:
        """The value a category resolves to for one agent, or None if undefined,
        as the reader of overlay values answers it: the agent's own override
        wins, then the top-level value. ``None`` covers both an absent key and a
        key given with no value."""
        values: Any = self.overlay.given(agent_name, category).values
        return cast("tuple[str, ...] | None", values)


@dataclass(frozen=True)
class ResolvedEntry:
    """One resolved item of a placeholder-bearing frontmatter list.

    ``category`` records the overlay category the value came from, so a
    consumer can report *why* a path is in the list; None for a literal entry
    that needed no resolution.
    """

    value: str
    category: str | None


def load_overlay_values(target_root: Path, text: str | None = None) -> OverlayValues:
    """The overlay's category values, read by the reader of overlay values: *text*
    where given, such as a document a writer holds, else the project's file.
    Raises `agent_overlay_values.OverlayUnread` where the overlay does not read."""
    reader = agent_overlay_values.load(target_root)
    overlay = agent_overlay_values.read(target_root, text)
    if text is None:
        path = _overlay_path(target_root)
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return OverlayValues(overlay=overlay, reader=reader, policy=_policy_of(text))


def _policy_of(text: str) -> dict[str, dict[str, Any]]:
    """Each agent's policy keys (#1047), from an overlay the reader of overlay values
    has read: no category, so the reader gives none."""
    loader: Any = YAML(typ="rt")
    try:
        data: Any = loader.load(text) if text.strip() else None
    except Exception:  # ruamel's own hierarchy, for a tag a policy key never carries
        data = None
    overrides: Any = (
        cast("dict[str, Any]", data).get("overrides") if isinstance(data, dict) else None
    )
    policy: dict[str, dict[str, Any]] = {}
    if isinstance(overrides, dict):
        for agent, block in cast("dict[Any, Any]", overrides).items():
            if isinstance(block, dict):
                policy[str(agent)] = {
                    str(k): v
                    for k, v in cast("dict[Any, Any]", block).items()
                    if k in agent_policy.POLICY_KEYS
                }
    return policy


def expand_placeholders(
    items: Iterable[object],
    *,
    agent_name: str,
    overlay: OverlayValues,
) -> tuple[list[ResolvedEntry], list[str]]:
    """Substitute `<category>` items from the overlay; pass literals through.

    Each value is the reader of overlay values' answer, the deploy's own: its
    entries extend the output, a literal (non-placeholder) item is kept as-is.
    Where the adapter *exits* on an undefined category
    referenced through a *hard* channel (which makes the deploy skip the agent,
    loudly — a patterns-only optional read is dropped instead, per ADR-052), this
    returns the undefined category names alongside the entries it could resolve —
    the caller decides what an unresolvable category means for it.

    Returns ``(entries, undefined_categories)``.
    """
    entries: list[ResolvedEntry] = []
    undefined: list[str] = []
    for item in items:
        found: Any = overlay.reader.placeholder(item)
        if found is None:
            entries.append(ResolvedEntry(value=str(item), category=None))
            continue
        category = str(found)
        resolved = overlay.resolve(agent_name, category)
        if resolved is None:
            undefined.append(category)
            continue
        entries += [ResolvedEntry(value=value, category=category) for value in resolved]
    return entries, undefined


# --- status + reconcile ------------------------------------------------------


def agent_overlay_statuses(target_root: Path) -> list[AgentOverlayStatus]:
    values = load_overlay_values(target_root)
    out: list[AgentOverlayStatus] = []
    for name, (ns, src) in sorted(discover_kit_agents(target_root).items()):
        hard, optional = agent_category_roles(target_root, src)
        referenced = hard | optional
        # Undefined as the deploy reads it (`OverlayValues.resolve`): a bare key
        # carries no value, so it leaves its category as undefined as an absent one.
        missing = {cat for cat in referenced if values.resolve(name, cat) is None}
        out.append(
            AgentOverlayStatus(
                name=name,
                namespace=ns,
                source=src,
                referenced=tuple(sorted(referenced)),
                missing=tuple(sorted(missing)),
                optional=tuple(sorted(optional)),
                policy=agent_policy.effective_policy(
                    agent_front_matter(src), values.policy.get(name, {})
                ),
            )
        )
    return out


@dataclass(frozen=True)
class UnknownOverride:
    """An entry under the overlay's ``overrides:`` that the deploy ignores (#2468).

    Either the block names an agent no source ships (``category`` is None), or it
    names a category the agent's definition does not reference, ``source`` being
    the definition that deploys under that name.
    """

    agent: str
    category: str | None = None
    source: str | None = None  # the deploying definition, relative to the project root

    @property
    def key(self) -> str:
        """The overlay key, ``overrides.<agent>`` or ``overrides.<agent>.<category>``."""
        if self.category is None:
            return f"overrides.{self.agent}"
        return f"overrides.{self.agent}.{self.category}"

    @property
    def reason(self) -> str:
        """Why the deploy ignores it."""
        if self.category is None:
            return f"no source ships an agent named {self.agent}"
        return f"{self.agent}'s definition, {self.source}, names no category <{self.category}>"


def unknown_overrides(target_root: Path) -> list[UnknownOverride]:
    """Each entry under ``overrides:`` that resolves nothing, sorted by key (#2468).

    Read from the same resolution the deploy applies: the overlay as
    :func:`load_overlay_values` reads it, and the picker's answer of which
    definition is the agent of each name (ADR-087). A block for an agent no source
    ships is one finding, whatever keys it holds, ``model`` and ``effort`` among
    them. In the block of an agent with one text, each category key its definition
    does not reference is one. The policy keys are no categories, so they are never
    one of those. A name some place ships whose agent has no one text is left to
    the validator's own finding.
    """
    values = load_overlay_values(target_root)
    picked = agent_definitions.answer(target_root)
    agents = agent_definitions.agents(picked)
    found: list[UnknownOverride] = []
    for agent in sorted(set(values.overrides) | set(values.policy)):
        if agent not in picked.picks:
            found.append(UnknownOverride(agent=agent))
            continue
        if agent not in agents:
            continue
        _ns, src = agents[agent]
        unnamed = set(values.overrides.get(agent, {})) - agent_referenced_categories(
            target_root, src
        )
        if unnamed:
            # Imported here: the grants read the wiring, whose modules read this one.
            from project_kit import agent_grants

            try:
                unnamed -= agent_grants.categories_in_grant(target_root, src)
            except agent_grants.Untold:  # whether its grant names a capability's category
                unnamed = {category for category in unnamed if wcat.SEPARATOR not in category}
        source = src.relative_to(target_root).as_posix()
        for category in sorted(unnamed):
            found.append(UnknownOverride(agent=agent, category=category, source=source))
    return found


@dataclass(frozen=True)
class UndeclaredCategory:
    """A dotted category of the overlay that no installed capability declares
    (ADR-088 point 1), such as one an uninstall left behind."""

    key: str  # the overlay key: `<category>` or `overrides.<agent>.<category>`
    category: str


def undeclared_capability_categories(target_root: Path) -> list[UndeclaredCategory]:
    """Each dotted category of the overlay, at the top level or in an override,
    that no installed capability declares. A dotted name is a capability's alone
    (COR-073 point 1), so nothing deploys from it until a capability declares it
    again. Warned of where an unknown override is, failing nothing."""
    declared = {category.name for category in wcat.installed(target_root)}
    values = load_overlay_values(target_root)
    if any(
        wcat.SEPARATOR in category
        for block in (values.defaults, *values.overrides.values())
        for category in block
    ):
        from project_kit import agent_candidates

        declared |= set(agent_candidates.declared_categories(target_root))
    found = [
        UndeclaredCategory(key=category, category=category)
        for category in sorted(values.defaults)
        if wcat.SEPARATOR in category and category not in declared
    ]
    for agent in sorted(values.overrides):
        found += [
            UndeclaredCategory(key=f"overrides.{agent}.{category}", category=category)
            for category in sorted(values.overrides[agent])
            if wcat.SEPARATOR in category and category not in declared
        ]
    return found


# --- copies out of date, and paths that match no file (COR-075 point 7) -------
#
# Two findings `pkit agents` and `pkit status` both report, from one function,
# `agent_findings`, which reads the definitions, the overlay and the deployed
# copies as they stand. It asks no capability's query and starts no process, so
# `pkit status` can call it as it is. Neither finding fails a command.

#: Where the copies lie, relative to the root.
DEPLOYED_AGENTS = agent_files.DEPLOYED_AGENTS

#: The fields through which an agent reads paths: a category named in another
#: field holds record ids (`reads.records`) or hook names (`needs`, `answers`).
_PATH_READS = ("reads.paths", "reads.patterns")

#: The field of a write grant. A category any agent names there is one an agent
#: writes, whose folder may not be written yet, so no path it gives is checked.
_WRITE_GRANT = "owns"

#: The characters that make an overlay entry a glob, as the lifecycle area's
#: ownership module reads a glob.
_GLOB_CHARACTERS = "*?["

#: Why a copy is out of date, where it records no mapping the report can hold
#: against the overlay.
BEFORE_STATEMENT = "deployed before the statement of its overlay values"
UNREADABLE_RECORD = "its record of the overlay's values does not read"

#: Why a path matches no file.
NO_FILE = "no file or folder"
DANGLING_LINK = "a link that leads to no file"
NO_GLOB_MATCH = "a glob no file matches"
OUTSIDE = "outside the repository"

#: What a person does about each finding.
STALE_REMEDY = "`pkit sync` writes each again"
UNMATCHED_REMEDY = f"set each in {OVERLAY_PATH.as_posix()}, or create the file or folder it names"


@dataclass(frozen=True)
class StaleCopy:
    """A deployed copy out of date with the overlay (COR-075 point 7).

    ``differing`` names each category whose value the overlay now gives
    otherwise; it is empty where the copy records no mapping that reads, and
    ``why`` then says so.
    """

    agent: str
    differing: tuple[str, ...] = ()
    why: str = ""

    @property
    def reason(self) -> str:
        """Why the copy is out of date, in the words both reports use."""
        if self.why:
            return self.why
        named = ", ".join(f"<{category}>" for category in self.differing)
        return f"the overlay now gives {named} otherwise than the copy states"


@dataclass(frozen=True)
class UnmatchedPath:
    """An overlay path an agent reads that matches no file: its category, the
    path as the overlay writes it, why it matches none, and the agents it
    reaches, sorted by name."""

    category: str
    path: str
    why: str
    agents: tuple[str, ...]

    @property
    def phrase(self) -> str:
        """The path as both reports name it."""
        return f"{self.path} (<{self.category}>, {self.why}; read by {', '.join(self.agents)})"


@dataclass(frozen=True)
class AgentFindings:
    """What `pkit agents` and `pkit status` report of the copies and the paths.

    ``unread`` says why the overlay does not read, where it does not; neither
    finding can then be told, and both lists are empty.
    """

    stale: tuple[StaleCopy, ...] = ()
    unmatched: tuple[UnmatchedPath, ...] = ()
    unread: str | None = None


def agent_findings(target_root: Path) -> AgentFindings:
    """Each deployed copy out of date with the overlay, and each overlay path an
    agent reads that matches no file, read from the definitions, the overlay and
    the copies as they stand.

    Raises `agent_definitions.Unreachable`, `agent_overlay_values.Unreachable` and
    `lifecycle_ownership.Unreachable` where the picker, the reader of overlay
    values or the rule for comparing a repository path cannot be reached.
    """
    reader: Any = agent_overlay_values.load(target_root)
    try:
        overlay: Any = agent_overlay_values.read(target_root)
    except agent_overlay_values.OverlayUnread as exc:
        return AgentFindings(unread=exc.message)
    agents = discover_kit_agents(target_root)
    front_matters = {name: agent_front_matter(src) for name, (_ns, src) in agents.items()}
    return AgentFindings(
        stale=tuple(_stale_copies(target_root, reader, overlay, front_matters)),
        unmatched=tuple(_unmatched_paths(target_root, reader, overlay, front_matters)),
    )


def _stale_copies(
    target_root: Path, reader: Any, overlay: Any, front_matters: Mapping[str, Any]
) -> list[StaleCopy]:
    """Each marked copy of an agent some place ships that is out of date with the
    overlay, by the reader of overlay values' one test of it, sorted by name. A
    copy of a name nothing ships is `pkit status`' own finding."""
    found: list[StaleCopy] = []
    for name in sorted(front_matters):
        head = agent_files.deploy_mark_head(target_root / DEPLOYED_AGENTS / f"{name}.md")
        if head is None:
            continue
        payload = agent_files.recorded_overlay_payload(head)
        recorded: Any = reader.recorded_mapping(payload) if payload is not None else None
        if not reader.out_of_date(recorded, front_matters[name], overlay, name):
            continue
        if payload is None:
            found.append(StaleCopy(name, why=BEFORE_STATEMENT))
        elif recorded is None:
            found.append(StaleCopy(name, why=UNREADABLE_RECORD))
        else:
            changed: Any = reader.differing(recorded, overlay, name)
            found.append(StaleCopy(name, differing=tuple(str(c) for c in changed)))
    return found


def _unmatched_paths(
    target_root: Path, reader: Any, overlay: Any, front_matters: Mapping[str, Any]
) -> list[UnmatchedPath]:
    """Each path the overlay gives a category an agent reads through `reads.paths`
    or `reads.patterns`, that matches no file, with the agents it reaches. A
    category any agent writes through `owns` is left out, sorted by category and
    path. The rule for comparing a repository path is asked for only where there
    is a path to compare, so a tree without it reports where no agent reads one."""
    named = {name: reader.named_categories(fm) for name, fm in front_matters.items()}
    written = {
        str(n.category)
        for categories in named.values()
        for n in categories
        if _WRITE_GRANT in n.fields
    }
    read: list[tuple[str, tuple[str, str]]] = []
    for name in sorted(named):
        for n in named[name]:
            category = str(n.category)
            if category in written or not set(_PATH_READS) & set(n.fields):
                continue
            for value in overlay.given(name, category).values or ():
                read.append((name, (category, str(value))))
    if not read:
        return []
    ownership = lifecycle_ownership.require_ownership(target_root)
    reached: dict[tuple[str, str], list[str]] = {}
    why: dict[tuple[str, str], str] = {}
    for name, key in read:
        if key not in why:
            why[key] = _matches_no_file(target_root, ownership, key[1]) or ""
        if why[key]:
            reached.setdefault(key, []).append(name)
    return [
        UnmatchedPath(category, path, why[(category, path)], tuple(agents))
        for (category, path), agents in sorted(reached.items())
    ]


def _matches_no_file(target_root: Path, ownership: Any, text: str) -> str | None:
    """Why the overlay path *text* matches no file in the working tree, or None
    where it matches one: a file or a folder, an empty one included, a link to
    either, or, for a glob, any file or folder it matches, a link among them
    only where what it leads to is there. The path is read by the rule for
    comparing a repository path, so a trailing slash goes and a path outside
    the repository matches none."""
    relative: Any = ownership.repository_path(target_root, text)
    if relative is None:
        return OUTSIDE
    relative = str(relative)
    try:
        if any(char in relative for char in _GLOB_CHARACTERS):
            # A pattern this Python's glob refuses, such as `**` within a name in
            # some versions, matches no file either. `glob` yields a link that
            # leads to nothing, which matches no file, so each match must exist.
            try:
                matched = any(match.exists() for match in target_root.glob(relative))
                return None if matched else NO_GLOB_MATCH
            except ValueError:
                return NO_GLOB_MATCH
        path = target_root / relative
        if path.exists():
            return None
        return DANGLING_LINK if path.is_symlink() else NO_FILE
    except OSError:  # a folder the report may not read: nothing it can tell, so no finding
        return None


def unmatched_paths_line(unmatched: Sequence[UnmatchedPath]) -> str:
    """What `pkit agents` and `pkit status` both say of overlay paths an agent
    reads that match no file: each with its category, why and the agents that
    read it, then what to do."""
    named = "; ".join(u.phrase for u in unmatched)
    return f"Overlay path(s) an agent reads that match no file: {named}; {UNMATCHED_REMEDY}."


# --- a capability's defaults (COR-073, ADR-088 points 3 to 6) ----------------
#
# A writer of a default plans each write category against the overlay as it
# stands, with the writes it planned before (`plan_defaults`), then makes the
# writes and moves it chose (`apply_defaults`). Install, `reconcile`, `adopt` and
# the status report share the plan; each decides which of its writes to make.

#: A category the writer may write, and its answer, which passes.
WRITE = "write"
#: A line still as written, whose query now answers otherwise, and passes.
MOVE = "move"
#: A line still as written, whose query answers its value.
CURRENT = "current"
#: A line still as written, which this writer does not move.
WRITTEN = "written"
#: A value the project set, which no writer writes.
KEPT = "kept"
#: An answer one of whose paths the writer's check refuses.
REFUSED = "refused"
#: A query that gave no answer.
NO_ANSWER = "no-answer"


@dataclass(frozen=True)
class DefaultOutcome:
    """What a writer found for one write category."""

    category: wcat.WriteCategory
    kind: str
    paths: tuple[str, ...] = ()  # the answer, for a write, move, current or refused answer
    written: tuple[str, ...] = ()  # the value still as written, where there is one
    reason: str = ""  # why the answer was refused, or the query gave none
    note: str = ""  # the note the query gave
    over_content: tuple[str, ...] = ()  # the paths of a write or move that hold content

    @property
    def changes(self) -> bool:
        """Whether the outcome writes a line: a write or a move."""
        return self.kind in (WRITE, MOVE)


def plan_defaults(
    target_root: Path,
    categories: Iterable[wcat.WriteCategory],
    document: wcat.OverlayDocument,
    *,
    moves: bool,
    release: Path | None = None,
) -> list[DefaultOutcome]:
    """Each category's outcome, in order, against *document* and the writes planned
    before it. *moves* asks the query of a line still as written too, as only
    `reconcile` and the status report do (ADR-088 point 6). *document* is left as
    it was. *release* is the `.pkit/` tree install loads the picker from, which
    names the other agents whose grants a default may not overlap (ADR-087 point
    2). Raises `wcat.OverlayDoesNotRead` where the overlay does not parse, and
    `agent_definitions.Unreachable` where the picker cannot be reached."""
    ownership = lifecycle_ownership.load_ownership(target_root)
    scratch = wcat.OverlayDocument(document.text, document.reader)
    scratch.overlay()
    outcomes: list[DefaultOutcome] = []
    for category in categories:
        found = scratch.still_as_written(category.name)
        written = tuple(found) if found is not None else ()
        if found is None and scratch.gives_value(category.name, category.owner):
            outcomes.append(DefaultOutcome(category, KEPT))
            continue
        if found is not None and not moves:
            outcomes.append(DefaultOutcome(category, WRITTEN, written=written))
            continue
        answer = wcat.ask(target_root, category)
        if isinstance(answer, wcat.NoAnswer):
            outcomes.append(
                DefaultOutcome(category, NO_ANSWER, written=written, reason=answer.reason)
            )
            continue
        if found is not None and list(answer.paths) == found:
            outcomes.append(
                DefaultOutcome(category, CURRENT, answer.paths, written, note=answer.note)
            )
            continue
        others = _other_grants(target_root, scratch, category, release=release)
        reason = wcat.refusal(target_root, category, answer.paths, others, ownership)
        if reason is None:
            try:
                if found is None:
                    scratch.write(category.name, answer.paths)
                else:
                    scratch.move(category.name, answer.paths)
            except wcat.OverlayDoesNotRead as exc:
                reason = str(exc)
        if reason is not None:
            outcomes.append(
                DefaultOutcome(category, REFUSED, answer.paths, written, reason, answer.note)
            )
            continue
        outcomes.append(
            DefaultOutcome(
                category,
                WRITE if found is None else MOVE,
                answer.paths,
                written,
                note=answer.note,
                over_content=tuple(p for p in answer.paths if wcat.holds_content(target_root, p)),
            )
        )
    return outcomes


def apply_defaults(document: wcat.OverlayDocument, outcomes: Iterable[DefaultOutcome]) -> None:
    """Make the write or move of each outcome in *document*, in order."""
    for outcome in outcomes:
        if outcome.kind == WRITE:
            document.write(outcome.category.name, outcome.paths)
        elif outcome.kind == MOVE:
            document.move(outcome.category.name, outcome.paths)


def _other_grants(
    target_root: Path,
    document: wcat.OverlayDocument,
    category: wcat.WriteCategory,
    *,
    release: Path | None = None,
) -> list[tuple[str, str]]:
    """Each `(agent, normalised path)` an agent other than *category*'s owner owns,
    resolved from *document*: the overlay as it stands, with the writes made
    earlier in the run. The category's own value leaves the comparison, since
    the write replaces it. The agents are the picker's, loaded from *release*
    where given (ADR-087 point 2)."""
    document.overlay()
    values = load_overlay_values(target_root, document.text)
    ownership = lifecycle_ownership.require_ownership(target_root)
    found: list[tuple[str, str]] = []
    for name, (_ns, source) in sorted(discover_kit_agents(target_root, release=release).items()):
        if name == category.owner:
            continue
        owns = agent_front_matter(source).get("owns")
        if not isinstance(owns, list):
            continue
        entries, _undefined = expand_placeholders(
            cast("list[object]", owns), agent_name=name, overlay=values
        )
        for entry in entries:
            path: Any = ownership.repository_path(target_root, entry.value)
            if entry.category != category.name and path is not None:
                found.append((name, str(path)))
    return found


def listed(paths: Iterable[str]) -> str:
    """Paths as a line shows them: `a/, b/`, or `[]` for none."""
    shown = ", ".join(paths)
    return shown or "[]"


def default_lines(outcome: DefaultOutcome, reaching: Iterable[str] = ()) -> list[str]:
    """The lines a writer shows for one outcome, indented under its heading."""
    name = outcome.category.name
    if outcome.kind == WRITE:
        lines = [category_location_line(name, listed(outcome.paths), reaching)]
    elif outcome.kind == MOVE:
        lines = [f"  {name}: {listed(outcome.written)} → {listed(outcome.paths)}"]
    else:
        lines = [f"  {name}: {outcome.reason}"]
    if outcome.note:
        lines.append(f"    ({outcome.note})")
    if outcome.over_content:
        lines.append(f"    holds content already: {listed(outcome.over_content)}")
    return lines


def written_defaults_drift(target_root: Path) -> list[DefaultOutcome]:
    """Each line still as written whose query now answers otherwise, or gives no
    answer: the status report's view (ADR-088 point 6). Writes nothing."""
    path = _overlay_path(target_root)
    if not path.is_file():
        return []
    document = wcat.OverlayDocument(
        path.read_text(encoding="utf-8"), agent_overlay_values.load(target_root)
    )
    found: list[DefaultOutcome] = []
    for category in wcat.installed(target_root):
        written = document.still_as_written(category.name)
        if written is None:
            continue
        answer = wcat.ask(target_root, category)
        if isinstance(answer, wcat.NoAnswer):
            found.append(
                DefaultOutcome(category, NO_ANSWER, written=tuple(written), reason=answer.reason)
            )
        elif list(answer.paths) != written:
            found.append(
                DefaultOutcome(category, MOVE, answer.paths, tuple(written), note=answer.note)
            )
    return found


def _policy_cell(setting: agent_policy.Setting) -> str:
    """One `pkit agents` cell: ``model inherit``, ``effort high (overlay)``, or
    the refused value when the deploy drops it."""
    cell = f"{setting.key} {setting.value}"
    if setting.problem is not None:
        return f"{cell} ({setting.source} value {setting.written!r} refused)"
    if setting.source == agent_policy.SOURCE_OVERLAY:
        return f"{cell} (overlay)"
    return cell


def missing_categories(target_root: Path) -> list[str]:
    """Categories referenced by some agent but undefined in the overlay defaults."""
    missing: set[str] = set()
    for st in agent_overlay_statuses(target_root):
        missing.update(st.missing)
    return sorted(missing)


def agents_reaching(target_root: Path) -> dict[str, list[str]]:
    """Each undefined category → the agents that reach it once it is recorded: every
    agent referencing it with no override of its own. Sorted by agent name."""
    overrides = load_overlay_values(target_root).overrides
    reaching: dict[str, list[str]] = {}
    for st in agent_overlay_statuses(target_root):
        # A bare key in the agent's own override leaves the category undefined for
        # it, and still wins over a value recorded at the top level.
        own = overrides.get(st.name, {})
        for cat in st.missing:
            if cat not in own:
                reaching.setdefault(cat, []).append(st.name)
    return reaching


def bare_overrides(target_root: Path) -> dict[str, list[str]]:
    """Each category an agent's own override gives no value → those agents, both
    sorted by name. The override wins over the top level (`OverlayValues.resolve`), so
    no value recorded at the top level reaches them while the key stands: they are the
    agents :func:`agents_reaching` leaves out."""
    overrides = load_overlay_values(target_root).overrides
    bare: dict[str, list[str]] = {}
    for st in agent_overlay_statuses(target_root):
        own = overrides.get(st.name, {})
        for cat in st.missing:
            if cat in own:
                bare.setdefault(cat, []).append(st.name)
    return dict(sorted(bare.items()))


def override_keys(bare: Mapping[str, Sequence[str]]) -> list[str]:
    """The overlay keys of :func:`bare_overrides`' answer, ``overrides.<agent>.<category>``."""
    return [f"overrides.{agent}.{cat}" for cat, agents in bare.items() for agent in agents]


def category_location_line(category: str, path: str, agents: Iterable[str]) -> str:
    """One overlay category a command would record, as `reconcile`'s preview and
    `adopt`'s question both show it: ``  category = path  (reached by a, b)``."""
    names = ", ".join(agents)
    reach = f"  (reached by {names})" if names else ""
    return f"  {category} = {path}{reach}"


def optional_categories(target_root: Path) -> set[str]:
    """Categories every referencing agent reads *optionally* — none reads hard.

    A category is optional project-wide (ADR-052) iff at least one agent
    references it and *every* agent that references it does so through the
    optional read channel (`reads.patterns`, not also hard). Such a category
    never blocks a deploy: `reconcile` surfaces it as an enrichment, not a gap.
    A category any agent references hard is excluded, even if another agent
    reads it optionally.
    """
    optional: set[str] = set()
    hard: set[str] = set()
    for name, (_ns, src) in discover_kit_agents(target_root).items():  # noqa: B007
        h, o = agent_category_roles(target_root, src)
        hard |= h
        optional |= o
    return optional - hard


def undefined_optional_reads(target_root: Path) -> dict[str, list[str]]:
    """Each optional category the overlay leaves undefined → the agents that deploy
    without it, both sorted by name (ADR-052).

    The categories are the project-wide optional ones (:func:`optional_categories`).
    An agent is listed where the category is undefined for it
    (:func:`agent_overlay_statuses`), so a category defined only in one agent's
    override lists the other agents that read it. A category defined for every
    agent that reads it is left out, whatever its paths hold, an explicit empty
    list among them.
    """
    optional = optional_categories(target_root)
    undefined: dict[str, list[str]] = {}
    for st in agent_overlay_statuses(target_root):
        for cat in st.missing:
            if cat in optional:
                undefined.setdefault(cat, []).append(st.name)
    return dict(sorted(undefined.items()))


def optional_reads_line(undefined: Mapping[str, Sequence[str]]) -> str:
    """What `pkit agents` and `pkit status` both say of *undefined*, the answer of
    :func:`undefined_optional_reads`: each category with the agents that deploy
    without it, framed as an enrichment and never a gap (ADR-052 point 5)."""
    named = ", ".join(f"{cat} ({', '.join(agents)})" for cat, agents in undefined.items())
    return (
        "Optional categor(ies) undefined, each with the agents that deploy without it: "
        f"{named}; `pkit agents reconcile` to define and enrich."
    )


def render_status(target_root: Path) -> str:
    """The `pkit agents` read-view: per-agent deploy readiness + overlay gaps, then
    each copy out of date with the overlay and each path an agent reads that
    matches no file (`agent_findings`).

    Where the overlay does not read, each agent's line says it cannot tell, naming
    why, and the rest of the view, which needs a value, is left out (ADR-110 point 1).
    """
    try:
        statuses = agent_overlay_statuses(target_root)
    except agent_overlay_values.OverlayUnread as exc:
        return _render_unread(target_root, exc.message)
    skipped = [s for s in statuses if not s.deployable]
    rows = [
        {
            "name": s.name,
            "namespace": s.namespace,
            "status": "deployable" if s.deployable else "SKIPPED",
            **{setting.key: _policy_cell(setting) for setting in s.policy},
            "missing": ", ".join(s.missing),
        }
        for s in statuses
    ]
    gloss = "deploy via `pkit sync`; configure paths in .pkit/agents/project/overlay.yaml"
    tables: list[dict[str, Any]] = [
        {
            "rows": rows,
            "columns": ["name", "namespace", "status", *agent_policy.POLICY_KEYS, "missing"],
            "header": "AGENTS",
            "gloss": "kit-shipped; resolved against the project overlay",
            "empty": "(no kit-shipped agents found)",
        }
    ]
    # Each override the deploy ignores (#2468), as a warning: nothing else changes.
    unknown = unknown_overrides(target_root)
    if unknown:
        tables.append(
            {
                "rows": [{"override": f"⚠ {u.key}", "reason": u.reason} for u in unknown],
                "columns": ["override", "reason"],
                "header": "UNKNOWN OVERRIDES",
                "gloss": "ignored by the deploy; correct or remove each in "
                f"{OVERLAY_PATH.as_posix()}",
            }
        )
    # Each dotted category no installed capability declares (ADR-088 point 1): a
    # warning, where the unknown overrides are.
    undeclared = undeclared_capability_categories(target_root)
    if undeclared:
        tables.append(
            {
                "rows": [
                    {"category": f"⚠ {u.key}", "reason": "no installed capability declares it"}
                    for u in undeclared
                ],
                "columns": ["category", "reason"],
                "header": "UNDECLARED CAPABILITY CATEGORIES",
                "gloss": "a dotted category is a capability's alone; remove each from "
                f"{OVERLAY_PATH.as_posix()}, or install the capability that declares it",
            }
        )
    # Each line still as written whose default now answers otherwise, or not at all
    # (ADR-088 point 6). Asked afresh; nothing is written.
    drift = written_defaults_drift(target_root)
    if drift:
        tables.append(
            {
                "rows": [
                    {
                        "category": d.category.name,
                        "written": listed(d.written),
                        "default now": listed(d.paths) if d.kind == MOVE else "(no answer)",
                        "why": d.reason or d.note,
                    }
                    for d in drift
                ],
                "columns": ["category", "written", "default now", "why"],
                "header": "WRITTEN DEFAULTS",
                "gloss": "still as written; `pkit agents reconcile` shows the move, "
                "`--write` makes it",
            }
        )
    # Each copy out of date with the overlay, and each path an agent reads that
    # matches no file (COR-075 point 7): `pkit status` reports both from the same call.
    findings = agent_findings(target_root)
    if findings.stale:
        tables.append(
            {
                "rows": [{"copy": f"⚠ {s.agent}", "why": s.reason} for s in findings.stale],
                "columns": ["copy", "why"],
                "header": "OUT OF DATE WITH THE OVERLAY",
                "gloss": f"deployed copies under {DEPLOYED_AGENTS.as_posix()}/; {STALE_REMEDY}",
            }
        )
    if findings.unmatched:
        tables.append(
            {
                "rows": [
                    {
                        "path": f"⚠ {u.path}",
                        "category": f"<{u.category}>",
                        "why": u.why,
                        "read by": ", ".join(u.agents),
                    }
                    for u in findings.unmatched
                ],
                "columns": ["path", "category", "why", "read by"],
                "header": "PATHS THAT MATCH NO FILE",
                "gloss": UNMATCHED_REMEDY,
            }
        )
    tables += _grant_tables(target_root)
    sections = [cli_render.section(**table) for table in tables]
    # Undefined *optional* categories (ADR-052): patterns-only reads no agent
    # references hard. Their absence never skips an agent — surface them as a
    # non-blocking enrichment, not a gap. `pkit status` says the same line.
    optional_reads = undefined_optional_reads(target_root)
    optional_undefined = list(optional_reads)
    optional_line = optional_reads_line(optional_reads) if optional_reads else None

    status_part = None
    if skipped:
        # Only *hard* missing categories skip an agent; the optional ones are
        # reported separately below and never contribute to a skip.
        missing = sorted(set(missing_categories(target_root)) - set(optional_undefined))
        cats = ", ".join(missing)
        # Each hint names a command that acts where the category is undefined (#3569).
        # The fill commands write at the top level, so they act on a category a value
        # there would reach, and none on one an agent's own override gives no value,
        # since that override wins for its agent.
        values = load_overlay_values(target_root)
        reached = set(agents_reaching(target_root))
        shadowed = {c: a for c, a in bare_overrides(target_root).items() if c in missing}
        # `adopt` serves a skipped agent only when each required category it
        # lacks has a conventional folder to create; for any other it refuses.
        # So the lead line names `adopt` only for the agents it serves (#2469).
        conventional = conventional_category_defaults(target_root)
        write_carrying_set = write_carrying_categories(target_root)
        # `adopt` also writes each capability's default its agent owns (ADR-088 point 6).
        owned_defaults = {(c.owner, c.name) for c in wcat.installed(target_root)}
        adoptable = [
            s.name
            for s in skipped
            if all(
                c not in values.overrides.get(s.name, {})
                and (c in conventional or (s.name, c) in owned_defaults)
                for c in set(s.missing) - set(s.optional)
            )
        ]
        warn_lines: list[str] = []
        if adoptable:
            who = "the skipped agent(s)" if len(adoptable) == len(skipped) else ", ".join(adoptable)
            warn_lines.append(f"Deploy {who}:  pkit agents adopt <agent>")
            # `reconcile --write` stubs only a key that is not there; one given with no
            # value takes its paths as it stands.
            served = {
                c for s in skipped if s.name in adoptable for c in set(s.missing) - set(s.optional)
            }
            layout = (
                "pkit agents reconcile --write → set paths → pkit sync"
                if any(c not in values.defaults for c in served)
                else "set paths in overlay.yaml → pkit sync"
            )
            warn_lines.append(f"Custom doc layout:            {layout}")
        # A capability's category: its default is written by the fill commands.
        defaults = sorted({name for _owner, name in owned_defaults} & set(missing) & reached)
        if defaults:
            warn_lines.append(
                f"A capability's default ({', '.join(defaults)}): `pkit agents reconcile` shows "
                f"it, `--write` or `pkit agents adopt <agent>` writes it, then `pkit sync`."
            )
        # A category with no conventional folder, and not write-carrying, is the
        # project's to locate: `adopt` has no folder to create for it. Where its key
        # is there with no value, `reconcile --write` has no stub to add either.
        no_folder = [
            c
            for c in missing
            if c in reached
            and c not in conventional
            and c not in write_carrying_set
            and c not in defaults
        ]
        absent = [c for c in no_folder if c not in values.defaults]
        if absent:
            warn_lines.append(
                f"No conventional folder ({', '.join(absent)}): set the paths in overlay.yaml, "
                f"or stub them with `pkit agents reconcile --write`, then `pkit sync`."
            )
        bare = [c for c in no_folder if c in values.defaults]
        if bare:
            warn_lines.append(
                f"Given with no value ({', '.join(bare)}): set the paths on each key in "
                f"overlay.yaml, then `pkit sync`."
            )
        # A write-carrying category (ADR-051) names paths only the adopter can
        # enumerate, so `adopt` has nothing to create for it — say so here rather
        # than let the lead line send the adopter to a command that must refuse.
        write_carrying = sorted(set(missing) & write_carrying_set & reached)
        if write_carrying:
            warn_lines.append(
                f"Not adoptable ({', '.join(write_carrying)}): reconcile --write fills "
                f"it with an empty list; the agent then deploys inert."
            )
        if shadowed:
            warn_lines.append(
                f"No value in an agent's own override ({', '.join(override_keys(shadowed))}): "
                f"set the paths there, or remove the key so the top level reaches the agent, "
                f"then `pkit sync`."
            )
        if optional_line:
            warn_lines.append(optional_line)
        status_part = cli_render.status(
            "Skipped",
            f"{len(skipped)} agent(s)",
            gloss=f"undefined overlay categor(ies): {cats}",
            placement="footer",
            warn="\n".join(warn_lines),
        )
    elif optional_line:
        # Nothing skipped, but an optional read is undefined — inform, don't warn.
        status_part = cli_render.status(
            "Optional",
            f"{len(optional_undefined)} categor(ies) undefined",
            gloss="agents deploy without them",
            placement="footer",
            warn=optional_line,
        )
    commands = [
        (
            "pkit agents adopt <agent>",
            "create conventional dirs + wire overlay + deploy in one step",
        ),
        (
            "pkit agents reconcile [--write]",
            "auto-fill or stub missing overlay categories; then `pkit sync`",
        ),
        ("pkit sync", "re-deploy agents after editing the overlay"),
    ]
    return cli_render.view(
        title=cli_render.title("Agents", f"{len(statuses)} kit-shipped", gloss=gloss),
        sections=sections,
        status=status_part,
        commands=commands,
    )


def _grant_tables(target_root: Path) -> list[dict[str, Any]]:
    """What `pkit status` also shows of the agents each grant reaches
    (`agent_grant_report.blocks`), as sections of the read-view."""
    from project_kit import agent_grant_report, agent_grants

    try:
        found = agent_grant_report.blocks(target_root)
    except agent_grants.Untold as exc:
        found = [agent_grant_report.Block("Agents a grant reaches", "cannot tell", (str(exc),))]
    return [
        {
            "rows": [{"line": line} for line in block.lines],
            "columns": ["line"],
            "header": block.heading.upper(),
            "gloss": block.gloss,
        }
        for block in found
    ]


def _render_unread(target_root: Path, why: str) -> str:
    """The `pkit agents` read-view over an overlay that does not read: each agent,
    and that what the overlay gives it cannot be told."""
    agents = discover_kit_agents(target_root)
    rows = [
        {"name": name, "namespace": ns, "status": "cannot tell", "missing": ""}
        for name, (ns, _src) in sorted(agents.items())
    ]
    section = cli_render.section(
        rows=rows,
        columns=["name", "namespace", "status", "missing"],
        header="AGENTS",
        gloss="kit-shipped; resolved against the project overlay",
        empty="(no kit-shipped agents found)",
    )
    status = cli_render.status(
        "Overlay",
        "does not read",
        gloss="no agent's resolution can be told",
        placement="footer",
        warn=f"{why}\nMend {OVERLAY_PATH.as_posix()}, then `pkit sync`; the deploy changes "
        "no copy until it reads.",
    )
    return cli_render.view(
        title=cli_render.title("Agents", f"{len(rows)} kit-shipped", gloss="cannot tell"),
        sections=[section],
        status=status,
        commands=[("pkit sync", "re-deploy agents after mending the overlay")],
    )


def reconcile_overlay(
    target_root: Path, *, write: bool, opening: Sequence[str] = ()
) -> tuple[list[str], str]:
    """Surface referenced-but-undefined categories into the overlay.

    *opening* is what the command found of the agent categories (`agent_appointments`),
    which are no reference of a definition: the report opens with it, and does not call
    the overlay complete.

    A write category an installed capability declares comes first (ADR-088 point
    6): each one no value is set for, or whose line is still as written, is
    asked of its query, and the preview shows each write, each move, each refused
    answer and each query with no answer; ``write`` makes the writes and moves
    (`_reconcile_defaults`). Such a category takes none of the states below.

    "Undefined" is the deploy's reading (`OverlayValues.resolve`, #3569). A
    category is *missing* where a value recorded at the top level would reach an
    agent that leaves it undefined: its top-level key is absent, or given with no
    value, and a category defined only in another agent's override is missing
    for the rest. The states per other referenced category:

    - **missing + write-carrying** (ADR-051): the category grants write
      authority over paths only the adopter can enumerate, so it has no
      conventional default and ships as an explicit empty list → write
      ``cat: []`` **uncommented**, which restores fresh-install parity: the
      agent deploys *inert* (owning nothing) rather than being skipped, and the
      adopter nominates paths when they are ready. A key given with no value
      takes the empty list on its own line.
    - **missing + conventional dir exists** (detect-then-fill): the conventional
      default directory for the category exists under the project root → write
      the category **uncommented** with that path, ready for ``pkit sync`` to
      deploy the agent with no manual editing; over a key given with no value,
      on that key.
    - **key given with no value**, and neither fill above → report "set real
      paths on the key" guidance; nothing is written, since a stub beside the
      key adds nothing.
    - **missing + optional** (ADR-052): the key is absent, there is no
      conventional dir to auto-fill, and every agent reads it only through
      ``reads.patterns`` → add a commented stub framed as an enrichment; the
      agent already deploys without it.
    - **missing + conventional dir absent**: the key is absent AND there is
      no conventional default to auto-fill → add a commented stub; the adopter
      fills in real paths before ``pkit sync``.
    - **commented-stub**: the key is absent and a ``# cat:`` line exists → report
      "uncomment + set real paths" guidance; do NOT duplicate the stub.
    - **no value in an agent's own override** (:func:`bare_overrides`): the
      override wins over the top level for its agent → report its key; nothing
      is written into an override.
    - **defined** for every agent that references it, with paths or ``[]`` →
      nothing to do; an adopter-set value is never overwritten.

    Dry-run unless ``write``. An auto-fill over a folder that already holds
    documents is recorded with no prompt: ``write``, given to a command that
    otherwise only shows what it would record, is the explicit confirmation
    (COR-049 point 5). Returns (categories_added, report).
    ``categories_added`` covers **both** auto-filled (uncommented) and stubbed
    (commented) categories written to the file in this run.

    **A missing overlay** is repaired here, the command that needs it: with
    ``write`` it is created from the seed first install writes, and nothing
    else is written in that run. The next dry run reads the states above
    against it, so ``write`` records no category the person has not been shown
    (COR-049 point 5). It is the one writer outside the lifecycle that creates
    a seed path (ADR-065 point 11): sync creates none, and a version transition
    creates it only where it is missing. The dry run says it would.
    """
    path = _overlay_path(target_root)
    if not path.is_file():
        if not write:
            return [], (
                f"the agents overlay is missing ({OVERLAY_PATH.as_posix()}). Re-run with "
                "`--write` to create it from the seed first install writes. Then run "
                "`pkit agents reconcile` again to see each category the seed does not define.\n"
            )
        from project_kit.install import AGENTS_OVERLAY_SEED

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(AGENTS_OVERLAY_SEED, encoding="utf-8")
        return [], (
            f"created {OVERLAY_PATH.as_posix()} from the seed (it was missing). Run "
            "`pkit agents reconcile` to see each category the seed does not define, then "
            "`--write` to record them.\n"
        )
    # A write category comes first among the states (ADR-088 point 6): each one
    # point 4 lets a writer write, or still as written, is asked of its query.
    categories = wcat.installed(target_root)
    lines: list[str] = list(opening)
    to_add: list[str] = []
    if categories:
        defaults, of_defaults = _reconcile_defaults(target_root, path, categories, write=write)
        to_add += defaults
        lines += ["", *of_defaults] if lines and of_defaults else of_defaults
    declared = {category.name for category in categories}

    # Undefined as the deploy reads it (#3569). Each category a value recorded at the
    # top level would reach is the top level's to fill, whether its key is not there
    # or given with no value, one defined only in another agent's override among
    # them. One an agent's own override gives no value is reported, and not written.
    values = load_overlay_values(target_root)
    reaching = agents_reaching(target_root)
    top = [c for c in sorted(reaching) if c not in declared]
    shadowed = bare_overrides(target_root)
    existing = path.read_text(encoding="utf-8")

    def _is_bare(cat: str) -> bool:
        """A top-level key given with no value: there, yet the category is undefined."""
        return cat in values.defaults

    def _is_commented_stub(cat: str) -> bool:
        """A ``# cat:`` stub exists but is not yet uncommented/filled."""
        return bool(re.search(rf"(?m)^\s*#\s*{re.escape(cat)}\s*:", existing))

    conventional = conventional_category_defaults(target_root)

    def _conventional_dir_exists(cat: str) -> str | None:
        """Return the conventional default path (derived from the internal
        root) if its directory exists, else None."""
        default = conventional.get(cat)
        if default and (target_root / default).is_dir():
            return default
        return None

    # Categories that are stubbed-but-commented: not yet keys, need the adopter
    # to uncomment + fill paths before sync will deploy the agent.
    commented_stubs = [c for c in top if not _is_bare(c) and _is_commented_stub(c)]

    # Partition the rest, in precedence order: empty-fill (write-carrying,
    # ADR-051), auto-fill (conventional dir exists), then, for a key given with
    # no value, guidance alone, since a stub beside it adds nothing; else an
    # optional-stub (a patterns-only read, ADR-052 — the agent already deploys),
    # or a plain (hard) stub.
    write_carrying = write_carrying_categories(target_root)
    optional = optional_categories(target_root)
    empty_fill: list[str] = []
    auto_fill: list[tuple[str, str]] = []  # (category, path)
    bare_unfilled: list[str] = []
    optional_stub: list[str] = []
    to_stub: list[str] = []
    for cat in top:
        if cat in commented_stubs:
            continue
        if cat in write_carrying:
            empty_fill.append(cat)
            continue
        conv = _conventional_dir_exists(cat)
        if conv is not None:
            auto_fill.append((cat, conv))
        elif _is_bare(cat):
            bare_unfilled.append(cat)
        elif cat in optional:
            optional_stub.append(cat)
        else:
            to_stub.append(cat)

    if empty_fill:
        if lines:
            lines.append("")
        to_add += empty_fill
        verb = "would fill" if not write else "filled"
        lines.append(
            cli_render.style(
                "strong",
                f"{verb} {len(empty_fill)} write-carrying categor(ies) with an empty list "
                f"— the agent deploys inert until you nominate paths:",
            )
        )
        for cat in empty_fill:
            on_key = "  (on its key, given with no value)" if _is_bare(cat) else ""
            lines.append(f"  {cat}: []{on_key}")
        if write:
            if not path.is_file():
                raise FileNotFoundError(f"overlay not found at {path}; {_OVERLAY_REPAIR}")
            # A key given with no value takes the empty list on its own line.
            for cat in (c for c in empty_fill if _is_bare(c)):
                filled = docs_roots.fill_bare_overlay_key(
                    target_root, path.read_text(encoding="utf-8"), cat, [f"{cat}: []"]
                )
                if filled is None:
                    raise click.ClickException(
                        f"the key {cat} in {OVERLAY_PATH.as_posix()} could not be written "
                        "over; set it to `[]` by hand."
                    )
                path.write_text(filled, encoding="utf-8")
            appended = [c for c in empty_fill if not _is_bare(c)]
            if appended:
                block_lines = [
                    "",
                    "# --- added by `pkit agents reconcile` (write-carrying; ships empty) ---",
                    "# These categories grant an agent WRITE authority over paths only you can",
                    "# enumerate, so they ship as an explicit empty list: the agent deploys",
                    "# owning nothing. Add your own paths when ready — an entry that resolves",
                    "# into sync-managed content is refused at deploy time.",
                ]
                for cat in appended:
                    block_lines.append(f"{cat}: []")
                with path.open("a", encoding="utf-8") as fh:
                    fh.write("\n".join(block_lines) + "\n")
            lines.append("")
            lines.append("empty list written — run `pkit sync` to deploy the agent(s) inert.")
        else:
            lines.append("")
            lines.append("(dry-run — re-run with `--write` to write these entries.)")

    if auto_fill:
        to_add += [cat for cat, _ in auto_fill]
        if lines:
            lines.append("")
        verb = "would auto-fill" if not write else "auto-filled"
        lines.append(
            cli_render.style(
                "strong",
                f"{verb} {len(auto_fill)} categor(ies) — conventional default directory exists:",
            )
        )
        for cat, conv_path in auto_fill:
            lines.append(category_location_line(cat, conv_path, reaching.get(cat, ())))
        if write:
            if not path.is_file():
                raise FileNotFoundError(f"overlay not found at {path}; {_OVERLAY_REPAIR}")
            # Choosing the location is what records it (COR-049 point 5); `--write`,
            # given after the dry run showed these entries, is the confirmation.
            lines.append("")
            for cat, conv_path in auto_fill:
                if docs_roots.record_location(
                    target_root, docs_roots.BACKBONE, cat, conv_path, by="pkit agents reconcile"
                ):
                    lines.append(
                        docs_roots.recording_notice(
                            target_root, docs_roots.BACKBONE, cat, conv_path
                        )
                    )
            lines.append("")
            lines.append("conventional paths written — run `pkit sync` to deploy the agent(s).")
        else:
            lines.append("")
            lines.append("(dry-run — re-run with `--write` to write these entries.)")

    if to_stub:
        to_add += to_stub
        if lines:
            lines.append("")
        verb = "would add" if not write else "added"
        lines.append(
            cli_render.style(
                "strong", f"{verb} {len(to_stub)} commented categor(ies) to the overlay:"
            )
        )
        lines += [f"  # {c}" for c in to_stub]
        if write:
            if not path.is_file():
                raise FileNotFoundError(f"overlay not found at {path}; {_OVERLAY_REPAIR}")
            block_lines = [
                "",
                "# --- added by `pkit agents reconcile` — uncomment and set real paths ---",
            ]
            for cat in to_stub:
                block_lines += [f"# {cat}:", "#   - <path/relative/to/project/root>"]
            with path.open("a", encoding="utf-8") as fh:
                fh.write("\n".join(block_lines) + "\n")
            lines.append("")
            lines.append(
                "Deploy the skipped agent(s):  pkit agents adopt <agent>\n"
                "Custom doc layout:            uncomment + set real paths in overlay.yaml, then "
                "`pkit sync`."
            )
        else:
            lines.append("")
            lines.append("(dry-run — re-run with `--write` to append these stubs.)")

    if optional_stub:
        to_add += optional_stub
        if lines:
            lines.append("")
        verb = "would add" if not write else "added"
        lines.append(
            cli_render.style(
                "strong",
                f"{verb} {len(optional_stub)} optional categor(ies) to the overlay "
                f"(the agent already deploys without them):",
            )
        )
        lines += [f"  # {c}" for c in optional_stub]
        if write:
            if not path.is_file():
                raise FileNotFoundError(f"overlay not found at {path}; {_OVERLAY_REPAIR}")
            block_lines = [
                "",
                "# --- added by `pkit agents reconcile` (optional read; the agent already deploys) "
                "---",
                "# These categories are OPTIONAL corpus reads: the agent deploys and works",
                "# without them (as a generalist). Uncomment and set paths to give it your",
                "# corpus — an enrichment, never a prerequisite.",
            ]
            for cat in optional_stub:
                block_lines += [f"# {cat}:", "#   - <path/relative/to/project/root>"]
            with path.open("a", encoding="utf-8") as fh:
                fh.write("\n".join(block_lines) + "\n")
            lines.append("")
            lines.append(
                "Optional — the agent already deploys. To give it your corpus: "
                "uncomment + set real paths in overlay.yaml, then `pkit sync`."
            )
        else:
            lines.append("")
            lines.append("(dry-run — re-run with `--write` to append these stubs.)")

    if commented_stubs:
        if lines:
            lines.append("")
        commented_optional = [c for c in commented_stubs if c in optional]
        commented_hard = [c for c in commented_stubs if c not in optional]
        if commented_hard:
            lines.append(
                cli_render.style(
                    "strong",
                    f"{len(commented_hard)} categor(ies) already stubbed but still commented — "
                    "action needed:",
                )
            )
            for cat in commented_hard:
                lines.append(f"  # {cat}")
            lines.append("")
            lines.append(
                "Deploy the skipped agent(s):  pkit agents adopt <agent>\n"
                "Custom doc layout:            uncomment + set real paths in overlay.yaml, then "
                "`pkit sync`."
            )
        if commented_optional:
            if commented_hard:
                lines.append("")
            lines.append(
                cli_render.style(
                    "strong",
                    f"{len(commented_optional)} optional categor(ies) already stubbed "
                    f"(the agent already deploys without them):",
                )
            )
            for cat in commented_optional:
                lines.append(f"  # {cat}")
            lines.append("")
            lines.append(
                "Optional — the agent already deploys. To give it your corpus: "
                "uncomment + set real paths in overlay.yaml, then `pkit sync`."
            )

    if bare_unfilled:
        if lines:
            lines.append("")
        lines.append(
            cli_render.style(
                "strong",
                f"{len(bare_unfilled)} categor(ies) given as a key with no value, which leaves "
                "each undefined; with no folder to fill them, nothing is written:",
            )
        )
        for cat in bare_unfilled:
            optional_note = "  (optional: the agent already deploys without it)"
            lines.append(f"  {cat}:" + (optional_note if cat in optional else ""))
        lines.append("")
        guidance = "Set real paths on each key in overlay.yaml, then `pkit sync`."
        if any(c in conventional for c in bare_unfilled):
            guidance += (
                "\nOr create a category's conventional folder and record it there:  "
                "pkit agents adopt <agent>"
            )
        lines.append(guidance)

    if shadowed:
        if lines:
            lines.append("")
        keys = override_keys(shadowed)
        lines.append(
            cli_render.style(
                "strong",
                f"{len(keys)} agent override(s) give a category no value, which wins over the "
                "top level for that agent — nothing is written into an override:",
            )
        )
        lines += [f"  {key}:" for key in keys]
        lines.append("")
        lines.append(
            "Set real paths on each key, or remove it so the top level reaches the agent, "
            "in overlay.yaml, then `pkit sync`."
        )

    if not lines:
        # Every referenced category is fully defined — nothing left to do.
        return [], cli_render.style(
            "strong", "overlay is complete — every referenced category is defined."
        )

    return to_add, "\n".join(lines) + "\n"


def _reconcile_defaults(
    target_root: Path, path: Path, categories: list[wcat.WriteCategory], *, write: bool
) -> tuple[list[str], list[str]]:
    """`reconcile`'s writes and moves of a capability's defaults (ADR-088 point 6).

    Shows each write as `category = paths` with the agents that reach it, each
    move from the value written to the new answer, and each refused answer and
    each query with no answer, with why. With *write*, makes each write and move
    it shows: `--write` is the consent, over content too (COR-049 point 5).
    Provisions nothing. Returns the categories it wrote or moved, and its lines.
    """
    document = wcat.OverlayDocument(
        path.read_text(encoding="utf-8"), agent_overlay_values.load(target_root)
    )
    try:
        outcomes = plan_defaults(target_root, categories, document, moves=True)
    except wcat.OverlayDoesNotRead as exc:
        return [], [f"the overlay does not read, so no default is written: {exc}"]
    reaching = agents_reaching(target_root)
    groups = (
        (WRITE, "would write", "wrote", "capability default(s) into the overlay:"),
        (MOVE, "would move", "moved", "written default(s) to its query's newer answer:"),
        (REFUSED, "refused", "refused", "answer(s), writing nothing for each:"),
        (NO_ANSWER, "no answer from", "no answer from", "default query(ies):"),
    )
    lines: list[str] = []
    for kind, dry, done, what in groups:
        shown = [o for o in outcomes if o.kind == kind]
        if not shown:
            continue
        if lines:
            lines.append("")
        lines.append(cli_render.style("strong", f"{done if write else dry} {len(shown)} {what}"))
        for outcome in shown:
            lines += default_lines(outcome, reaching.get(outcome.category.name, ()))
    changed = [o for o in outcomes if o.changes]
    if changed:
        lines.append("")
        if write:
            apply_defaults(document, changed)
            path.write_text(document.text, encoding="utf-8")
            lines.append(
                f"written in {OVERLAY_PATH.as_posix()}; edit a value and it is the project's. "
                "Run `pkit sync` to deploy the agent(s)."
            )
        else:
            lines.append("(dry-run — re-run with `--write` to write these entries.)")
    return [o.category.name for o in changed], lines


# Seed README content written into a newly-created conventional dir by `adopt`.
# Explains the directory's purpose so the adopter knows why it was created.
_SEED_README_CONTENT: dict[str, str] = {
    "architecture-docs": """\
# Architecture documentation

This directory holds architecture documentation for the project.
It was created by `pkit agents adopt` as the conventional location for the
`architecture-docs` overlay category used by the `architect` agent (per COR-024).

Place architecture documents here — ADRs, system overviews, design notes — that
the architect agent should read when performing its review duties.
""",
    "adr-records": """\
# Architecture Decision Records (ADRs)

This directory holds Architecture Decision Records for the project.
It was created by `pkit agents adopt` as the conventional location for the
`adr-records` overlay category used by the `architect` agent (per COR-024 + COR-025).

Author new ADRs here using `pkit new decision adr <slug>`.
""",
}

_SEED_README_DEFAULT = """\
# {category}

This directory was created by `pkit agents adopt` as the conventional location
for the `{category}` overlay category (see `.pkit/agents/project/overlay.yaml`).

Populate it with the files the agent expects to find here.
"""


@dataclass(frozen=True)
class AdoptResult:
    """Outcome of `adopt_agent` for one agent."""

    agent: str
    dirs_created: tuple[str, ...]  # relative paths of directories created
    categories_wired: tuple[str, ...]  # categories written to overlay (uncommented)
    categories_already_set: tuple[str, ...]  # categories that were already defined
    deployed: bool  # whether the deploy step ran
    # Optional reads (ADR-052) left undefined because they have no conventional
    # default: the agent deploys without them, so adopt neither refuses nor wires.
    categories_optional_unset: tuple[str, ...] = ()
    # Conventional dirs that existed but held nothing: given the seed README, as a
    # created dir is (COR-049 point 5).
    dirs_seeded: tuple[str, ...] = ()
    # What the command says of each category it recorded (`docs_roots.recording_notice`).
    notices: tuple[str, ...] = ()


def holds_entries(folder: Path) -> bool:
    """Whether `folder` is a directory holding any entry at all — a document, a
    sub-folder, a hidden file. One that is absent or empty holds nothing: recording
    an overlay category over it hands no document over (COR-049 point 5)."""
    return folder.is_dir() and any(folder.iterdir())


def recording_consent(
    target_root: Path,
    held: list[tuple[str, str]],
    rest: list[tuple[str, str]],
    *,
    yes: bool,
    rerun: str,
    preview: str | None = None,
) -> project_config.Consent:
    """The consent a command asks for one run that records overlay categories over
    folders holding documents (COR-049 point 5): what each recording puts within an
    agent's reach, and the rest of the run, which waits on the same answer. `rerun`
    is the command with `--yes` a refusal names; `preview`, one that shows the change
    without writing it."""
    reaching = agents_reaching(target_root)

    def listing(pairs: list[tuple[str, str]]) -> str:
        return "".join(
            category_location_line(cat, path, reaching.get(cat, ())) + "\n" for cat, path in pairs
        )

    detail = (
        "These folders already hold documents; recording each category puts them within "
        "reach of the agents named:\n" + listing(held)
    )
    if rest:
        detail += (
            "The run also records these, over folders it creates or that hold nothing:\n"
            + listing(rest)
        )
    return project_config.Consent(
        yes=yes,
        rerun=rerun,
        target=OVERLAY_PATH.as_posix(),
        rule="COR-049 point 5",
        preview=preview,
        detail=detail,
    )


def adopt_agent(
    target_root: Path,
    agent_name: str,
    *,
    yes: bool = False,
    deploy_fn: Callable[[Path, str], bool] | None = None,
) -> AdoptResult:
    """Stand up an agent's overlay prerequisites in one step.

    For the named agent, for each overlay category it references that is not yet
    defined in ``.pkit/agents/project/overlay.yaml``, as the deploy reads it
    (`OverlayValues.resolve`, #3569) — a key given with no value is undefined, and
    is filled on its own line:

    1. Ensure the conventional default dir exists — create it (with a seed README)
       if absent, and give the seed README to one that exists but holds nothing.
       The path is the conventional default derived from the project's internal
       documentation root (:func:`conventional_category_defaults`). Categories
       without a conventional default raise :class:`click.ClickException` because
       there is no canonical path to create — unless the agent reads the category
       only optionally (ADR-052): then it is left undefined, reported in
       *categories_optional_unset*, and the agent deploys without it.
    2. Write the category into the overlay **uncommented** with the conventional
       path.  An adopter-set value (already uncommented) is never overwritten.

    Recording a category over a dir that already holds documents puts them within
    reach of every agent referencing it, so it takes consent (COR-049 point 5):
    ``yes``, else one question for the run at a terminal, else a refusal
    (:class:`project_config.ConsentRefused`). Which dirs hold documents is read for
    every category before anything is written — ``adr-records`` lies inside
    ``architecture-docs``, so a dir this run creates must not make its parent look
    occupied — and a "no" or a refusal leaves everything as it was: no dir, no
    overlay line, no deploy. A dir the run creates, or one holding nothing, is
    recorded without asking.

    After wiring the overlay, invokes *deploy_fn* (a callable taking
    ``(target_root, agent_name)`` and returning ``True`` on success) to deploy the
    agent.  When *deploy_fn* is ``None``, falls back to invoking
    ``deploy-agents.sh`` directly (the claude-code adapter).

    Idempotent: re-running on an already-adopted agent makes no changes to the
    overlay or filesystem, asks nothing, deploys again (the deploy step itself is
    idempotent), and returns a result with empty *dirs_created* and
    *categories_wired*.

    A write category a capability declares with the agent as its owner (ADR-088
    point 6) takes no folder: where no value is set, the query's answer is
    written, or the empty list for a category with no default, and over a path
    that holds content the same consent is taken. A value already set, or still
    as written, is left as it is. An answer refused, or a query with no answer,
    refuses the run before anything is written.

    Raises :class:`click.ClickException` when the agent is unknown, when its own
    override gives a category it requires no value (that override wins over any
    value recorded at the top level), or when a
    category it still needs has no conventional default (so no canonical dir can
    be created — the adopter must set the path via ``reconcile``). For a
    *write-carrying* category (ADR-051) that refusal is structural rather than
    incidental, and says so: core cannot enumerate the adopter's paths, so
    ``reconcile``'s empty-list fill is the only honest path.
    """
    # --- Validate the agent exists and references categories ---
    kit_agents = discover_kit_agents(target_root)
    if agent_name not in kit_agents:
        known = sorted(kit_agents.keys())
        hint = f"  known: {', '.join(known)}" if known else "  (no kit-shipped agents found)"
        raise click.ClickException(f"unknown agent {agent_name!r}.\n{hint}")

    _ns, src = kit_agents[agent_name]
    referenced = agent_referenced_categories(target_root, src)
    if not referenced:
        raise click.ClickException(
            f"agent {agent_name!r} references no overlay categories — nothing to adopt."
        )

    # --- Load overlay ---
    path = _overlay_path(target_root)
    if not path.is_file():
        raise click.ClickException(
            f"overlay not found at {path}; {_OVERLAY_REPAIR} Then adopt again."
        )
    existing = path.read_text(encoding="utf-8")
    # Undefined as the deploy reads it (#3569): a key given with no value defines
    # nothing, and another agent's override defines nothing for this one.
    values = load_overlay_values(target_root)
    own = values.overrides.get(agent_name, {})

    def _is_defined(cat: str) -> bool:
        return values.resolve(agent_name, cat) is not None

    # A category the agent's own override gives no value stays undefined whatever
    # the top level records, since the override wins for it.
    _hard, optional = agent_category_roles(target_root, src)
    shadowed = sorted(c for c in referenced if c in own and not _is_defined(c))
    shadowed_hard = {c: [agent_name] for c in shadowed if c not in optional}
    if shadowed_hard:
        raise click.ClickException(
            f"agent {agent_name!r}: its own override gives "
            f"{', '.join(override_keys(shadowed_hard))} no value, and wins over any value "
            "`adopt` records at the top level.\n"
            "Set real paths on each key, or remove it so the top level reaches the agent, in "
            "overlay.yaml, then adopt again. Nothing was written."
        )

    # The write categories the agent owns (ADR-088 point 6): each one point 4 lets
    # a writer write gets its query's answer, or `[]`; none is moved, and no folder
    # is created for one. Whether one has a value is read from the parsed overlay.
    document = wcat.OverlayDocument(existing, values.reader)
    owned = [c for c in wcat.installed(target_root) if c.owner == agent_name]
    try:
        defaults = plan_defaults(target_root, owned, document, moves=False)
    except wcat.OverlayDoesNotRead as exc:
        raise click.ClickException(f"the overlay at {path} does not read: {exc}") from exc
    unanswered = [o for o in defaults if o.kind in (REFUSED, NO_ANSWER)]
    if unanswered:
        raise click.ClickException(
            f"agent {agent_name!r}: no default can be written for "
            + "; ".join(f"{o.category.name} ({o.reason})" for o in unanswered)
            + ". Nothing was written. Set the paths in the overlay yourself, or fix the "
            "capability's query and adopt again."
        )
    owned_names = {c.name for c in owned}

    # Determine which categories need action. An optional read (ADR-052) with no
    # conventional default is not a prerequisite — the agent deploys without it —
    # so it is set aside rather than refused; one *with* a default is wired as usual,
    # save where the agent's own override gives it no value, which no wiring reaches.
    conventional = conventional_category_defaults(target_root)
    others = sorted(referenced - owned_names)
    optional_unset = [
        c
        for c in sorted(optional - owned_names)
        if not _is_defined(c) and (c not in conventional or c in shadowed)
    ]
    undefined = [c for c in others if not _is_defined(c) and c not in optional_unset]
    already_set = [c for c in others if _is_defined(c)] + [
        o.category.name for o in defaults if not o.changes
    ]

    # --- Check the categories still needing action for a conventional default ---
    # Judged over `undefined`, not everything referenced: an agent whose
    # write-carrying category is already set has nothing for adopt to create and
    # should just deploy, not error.
    no_default = [c for c in undefined if c not in conventional]
    if no_default:
        write_carrying = write_carrying_categories(target_root)
        if set(no_default) <= write_carrying:
            # ADR-051: `adopt` structurally cannot serve a write-carrying
            # category — there is no conventional path to create for paths only
            # the adopter can enumerate. Point at the command that can.
            raise click.ClickException(
                f"agent {agent_name!r} references write-carrying categor(ies) "
                f"`adopt` cannot serve: {', '.join(no_default)}.\n"
                f"These grant write authority over paths only you can enumerate, so "
                f"there is no conventional default to create.\n"
                f"Run `pkit agents reconcile --write` — it fills them with an empty "
                f"list, and the agent deploys owning nothing until you nominate paths."
            )
        # `reconcile --write` stubs only a key that is not there; one given with no
        # value takes its paths as it stands.
        absent_keys = [c for c in no_default if c not in values.defaults]
        bare_keys = [c for c in no_default if c in values.defaults]
        steps: list[str] = []
        if absent_keys:
            steps.append(
                f"Use `pkit agents reconcile --write` to add a commented stub for "
                f"{', '.join(absent_keys)}, then set real paths manually."
            )
        if bare_keys:
            steps.append(
                f"Set real paths on the key of {', '.join(bare_keys)}, given with no value "
                "in overlay.yaml."
            )
        raise click.ClickException(
            f"agent {agent_name!r} references categor(ies) with no conventional default: "
            f"{', '.join(no_default)}.\n" + "\n".join(steps) + "\nThen run `pkit sync`."
        )

    # --- Consent, decided before anything is written (COR-049 point 5) ---
    # Each dir's state is read for every category first: `adr-records` lies inside
    # `architecture-docs`, so once this run created the one, the other would look
    # occupied. A dir that exists but holds nothing is treated as absent.
    overlay_additions = [(cat, conventional[cat]) for cat in undefined]  # guarded above
    absent = {cat for cat, conv_path in overlay_additions if not (target_root / conv_path).is_dir()}
    held = [(c, p) for c, p in overlay_additions if holds_entries(target_root / p)]
    writes = [o for o in defaults if o.changes]
    held_writes = [(o.category.name, listed(o.paths)) for o in writes if o.over_content]
    if held or held_writes:
        rest = [pair for pair in overlay_additions if pair not in held] + [
            (o.category.name, listed(o.paths)) for o in writes if not o.over_content
        ]
        held = held + held_writes
        recording_consent(
            target_root,
            held,
            rest,
            yes=yes,
            rerun=f"pkit agents adopt {shlex.quote(agent_name)} --yes",
            preview="pkit agents reconcile",
        ).confirm("Record them")

    dirs_created: list[str] = []
    dirs_seeded: list[str] = []
    for cat, conv_path in overlay_additions:
        if (cat, conv_path) in held:
            continue
        # 1. Ensure the conventional dir exists, with a seed README explaining its purpose.
        abs_dir = target_root / conv_path
        abs_dir.mkdir(parents=True, exist_ok=True)
        readme = abs_dir / "README.md"
        if not readme.exists():
            readme_content = _SEED_README_CONTENT.get(
                cat, _SEED_README_DEFAULT.format(category=cat)
            )
            readme.write_text(readme_content, encoding="utf-8")
        (dirs_created if cat in absent else dirs_seeded).append(conv_path)

    # 2. Write each default the agent owns, then record each chosen location in the
    #    overlay (COR-049 point 5), with consent given above where a path already
    #    held content; the rest takes none beyond running the command.
    notices: list[str] = []
    if writes:
        apply_defaults(document, writes)
        path.write_text(document.text, encoding="utf-8")
        notices += [
            f"wrote {o.category.name} = {listed(o.paths)} in {OVERLAY_PATH.as_posix()}, the "
            "capability's default; edit it and the value is the project's."
            for o in writes
        ]
    for cat, conv_path in overlay_additions:
        if docs_roots.record_location(
            target_root, docs_roots.BACKBONE, cat, conv_path, by="pkit agents adopt"
        ):
            notices.append(
                docs_roots.recording_notice(target_root, docs_roots.BACKBONE, cat, conv_path)
            )

    # 3. Deploy the agent.
    deployed = _deploy_agent(target_root, agent_name, deploy_fn=deploy_fn)

    return AdoptResult(
        agent=agent_name,
        dirs_created=tuple(dirs_created),
        categories_wired=tuple(cat for cat, _path in overlay_additions)
        + tuple(o.category.name for o in writes),
        categories_already_set=tuple(already_set),
        deployed=deployed,
        categories_optional_unset=tuple(optional_unset),
        dirs_seeded=tuple(dirs_seeded),
        notices=tuple(notices),
    )


def _deploy_agent(
    target_root: Path,
    agent_name: str,
    *,
    deploy_fn: Callable[[Path, str], bool] | None,
) -> bool:
    """Run the deploy step for a single agent.

    Falls back to invoking ``deploy-agents.sh`` from the claude-code adapter.
    Returns True on success; raises ClickException on failure.
    """
    if deploy_fn is not None:
        return deploy_fn(target_root, agent_name)
    deploy_agents(target_root)
    return True


def deploy_agents(target_root: Path) -> None:
    """Run the Claude Code adapter's deploy of the project's agents, for a command that
    changed what the overlay gives them. Raises ClickException on failure."""
    adapters_root = target_root / ".pkit" / "adapters"
    deploy_script = adapters_root / "claude-code" / "deploy-agents.sh"
    if not deploy_script.is_file():
        # No claude-code adapter present — cannot deploy.
        raise click.ClickException(
            f"deploy-agents.sh not found at {deploy_script.relative_to(target_root)}. "
            f"Run `pkit init` first, or run `pkit sync` manually to deploy the agent."
        )

    with agents_pkit.deploy_environment(target_root, deploy_script.parent.name) as env:
        result = subprocess.run(
            [str(deploy_script)],
            cwd=target_root,
            capture_output=False,
            env=env,
        )
    if result.returncode != 0:
        raise click.ClickException(
            f"deploy-agents.sh exited with status {result.returncode}. "
            f"See output above for details."
        )
