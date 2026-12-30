"""Reference-graph operations across agents, skills, decisions, and hooks (per COR-013).

Walks the corpus, builds an in-memory reference graph, and exposes
queries:

- Bidirectional consistency: every frontmatter declaration must surface
  in the body; every body reference must be declared in frontmatter.
- Hook closure: every `needs:` must be answered by some `answers:`
  (skill) or `provides:` (package.yaml). Same-tier collisions surface.
- Exactly-one-owner: an agent's `owns:` entries are resolved through the
  adopter overlay (per COR-013 rule 5, the check operates on resolved
  paths, not placeholders) and cross-agent path overlaps are flagged.
- Agent policy: every `model:` / `effort:` an agent's front matter declares,
  or the overlay sets for one, is a value the harness accepts (#1047).
- Tool access: every agent's tool access is one the tree's reader,
  `.pkit/agents/tool_access.py`, reads, and one every registered adapter that
  deploys agents takes, by that adapter's declaration of tool access and the tree's
  one test of a deploy's refusal, `.pkit/agents/agent_categories.py`; such an
  adapter with no readable declaration, or admitting a withheld entry its support
  declaration does not answer as achievable, is reported, and so is a reader the
  command cannot reach; a key outside an agent definition's fields is warned of
  (ADR-086).
- Pattern form: every `reads.patterns` entry of an agent is a `<category>`
  placeholder the deploy resolves, or a path; a bare category name is reported
  (#2481).
- Unknown overrides: every entry under the overlay's `overrides:` names an agent
  some source ships, and a category its definition references; one the deploy
  ignores is warned of (#2468).
- Agent definitions: from the picker's answer and the definitions alone, never
  from deployed copies (ADR-087 point 3): a collision between capabilities no
  choice settles, and a choice that decides nothing, are warned of; a name whose
  winning place holds both layouts, a definition whose front matter gives
  another name than its file's, a name the picker cannot tell, and a picker the
  command cannot reach are errors.
- Backbone manifest: one that does not parse is one error at its path, and the
  run goes on without what it registers (`_unparsed_manifest`).
- The ADR folder: where which folder the overlay names for the ADR id-space cannot
  be told, the check, the rot listing and a lookup of an ADR each say so, naming why,
  and none reads it as no folder (`adr_folder_untold`; ADR-110 point 1).
- Read-only lookups: show outgoing refs, reverse lookup, record-ID
  resolution, hook resolution by precedence.

Body parser convention (per COR-013, documented in `.pkit/agents/README.md`):

- Paths inside backticks: `` `.pkit/foo.md` `` — matched when the text
  looks path-like (contains `/` or a recognised extension).
- Markdown link targets: `[text](relative/path.md)` — URLs are skipped.
- Record IDs as bare tokens: `COR-NNN`, `PRJ-NNN`.
- Rule citations (COR-051 point 3): `RS-<SET>-NNN`, `RS-<SET>-NNN#<point>`,
  and in brackets with the owning component in front,
  `[<component>:RS-<SET>-NNN]`. Each must resolve to a rule of an installed
  rule set; unlike records they are not declared in frontmatter.
- Role and point addresses as typed tokens (COR-019, refined per COR-053):
  `[<publisher>::<role>]`, `[<publisher>::<role>:<point>]`. Each must resolve
  to a role or point an installed capability declares, read from the run's
  one wiring (`connections.shared_wiring`); a bracketed token carrying `::`
  that is not an address is reported as malformed. Not declared in
  frontmatter either.
- Hook names: `<topic>.<operation>` or `<topic>.<provider>.<operation>`. A word of
  that form must be declared only where its topic is one of a hook some artifact or
  package declares (`_hook_topics`).
- Skipped regions: fenced code blocks, HTML comments, strikethrough.

A citation of a record's point (COR-058 point 1) — `COR-058 point 3`, `PRJ-002 D1`,
`COR-050#14`, `[project-management:DEC-035-instance-ownership] point 6` — is read by
`point_citations`, and `CitedPoints` holds each to its record as validation reads its
points. The check warns of a point its record neither holds nor retires, in an agent's
or a skill's body here, and in a record in `decisions_validate`: the citations are read
from prose, so the warning never fails a command.
"""

from __future__ import annotations

import fnmatch
import functools
import io
import itertools
import os
import re
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Literal

import click
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from project_kit import (
    agent_categories,
    agent_definitions,
    agent_grant_report,
    agent_grants,
    agent_overlay_values,
    agent_policy,
    agent_start_answers,
    agent_tool_access,
    agents_overlay,
    connections,
    decisions,
    harness_support,
    lifecycle_ownership,
    record_points,
    rule_sets,
    write_categories,
)
from project_kit.backbone_schemas import ADDRESS_WORD_PATTERN
from project_kit.line_breaks import universal_newlines
from project_kit.manifest import read_backbone_manifest
from project_kit.package_validate import POINT_SEPARATOR, ROLE_QUALIFIER
from project_kit.validators import Finding, Outcome, Severity, counts_line, location_of

if TYPE_CHECKING:
    from types import ModuleType

    from project_kit.document_parts import Body

Kind = Literal["agent", "skill"]
Namespace = Literal["core", "project"]


@dataclass(frozen=True)
class Declared:
    """References declared in an artifact's frontmatter."""

    reads_paths: frozenset[str] = field(default_factory=frozenset)
    reads_records: frozenset[str] = field(default_factory=frozenset)
    reads_patterns: frozenset[str] = field(default_factory=frozenset)
    owns: frozenset[str] = field(default_factory=frozenset)
    needs: frozenset[str] = field(default_factory=frozenset)
    answers: frozenset[str] = field(default_factory=frozenset)
    gates: frozenset[str] = field(default_factory=frozenset)
    storyboards: frozenset[str] = field(default_factory=frozenset)
    # `composes` — for composite skills per COR-020. Each entry is a path
    # relative to the skill's folder, naming a part of the composite
    # (sub-procedure markdown, script, template, reference doc).
    # Validated for existence; not bidirectional-checked against body refs.
    composes: frozenset[str] = field(default_factory=frozenset)


#: The fields of an agent's definition (ADR-066 point 3; the agents README,
#: "Frontmatter schema"): those of `Declared`, the shape agents and skills share
#: (COR-013 point 2, COR-016), with `reads` holding its three lists, and an
#: agent's name, description, tool access (COR-013 point 7), model and effort.
#: The validator warns on any other key of an agent's definition (ADR-086 point
#: 2), and the agent runner refuses one; a test holds the runner's set to this.
DEFINITION_FIELDS = frozenset(
    {
        "name",
        "description",
        "tools",
        "withheld",
        "model",
        "effort",
        "reads",
        "owns",
        "needs",
        "answers",
        "gates",
        "storyboards",
        "composes",
    }
)


@dataclass(frozen=True)
class BodyRefs:
    """References extracted from an artifact's body prose."""

    paths: frozenset[str] = field(default_factory=frozenset)
    records: frozenset[str] = field(default_factory=frozenset)
    hooks: frozenset[str] = field(default_factory=frozenset)
    # Capability decision citations: (capability-name, decision-filename-stem)
    # extracted from `[<capability>:<filename-stem>]` body tokens per COR-017.
    capability_citations: frozenset[tuple[str, str]] = field(default_factory=frozenset)
    # Rule citations per COR-051 point 3, as written without brackets:
    # `RS-CMN-001`, `RS-CMN-001#point`, `living-docs:RS-LDOC-001`.
    rule_citations: frozenset[str] = field(default_factory=frozenset)
    # Role and point address tokens (COR-019, COR-053), as written inside the
    # brackets: `pkit::documentation`, `pkit::documentation:readers` — and a
    # malformed one carrying `::`, which validation reports as such.
    addresses: frozenset[str] = field(default_factory=frozenset)
    # The Markdown link targets among `paths`, which `find_rot` reads from the
    # folder of the file that holds the link (#2465). An empty frozenset is
    # immutable, so it serves as the default itself, typed by the annotation.
    links: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Artifact:
    """A file-bearing artifact (agent or skill) with its parsed references."""

    kind: Kind
    name: str
    namespace: Namespace
    path: Path  # absolute or target-root-relative
    declared: Declared
    body_refs: BodyRefs
    # When the artifact lives under `.pkit/capabilities/<cap>/`, the
    # owning capability name; None for area-shipped artifacts. The
    # `namespace` field is set to "core" for capability artifacts (they
    # are kit-shipped, not adopter-authored) but `capability` is the
    # authoritative discriminator for capability-owned content.
    capability: str | None = None
    # The execution-policy keys the front matter sets (`model`, `effort` —
    # #1047), as written. Not references: carried for the value check only.
    policy: dict[str, Any] = field(default_factory=dict)
    # Every top-level key of the front matter, as written: an agent's key outside
    # `DEFINITION_FIELDS` is reported (ADR-086 point 2).
    fields: tuple[str, ...] = ()
    # The name the front matter gives, as written, or None where it gives none: an
    # agent's that is not its file's name is reported (COR-013 point 8).
    named: str | None = None


@dataclass(frozen=True)
class Provider:
    """A hook-provider entry: skill that answers, or a package.yaml that provides."""

    hook: str
    tier: Literal["project", "capability", "adapter", "core"]
    source: str  # human-readable origin: skill name, capability name, adapter name
    implementation: str  # `/skill-name` or shell command (for package.yaml providers)


# The kinds of finding `validate_corpus` tags, so `pkit validate` can tell
# hygiene from breakage (`outcome`): `drift` is the bidirectional rule —
# the front matter and the body disagree about a reference; the rest name
# something that does not resolve or is claimed twice.
DRIFT = "drift"
OWNERSHIP = "ownership"
HOOK_CLOSURE = "hook-closure"
COLLISION = "collision"
STORYBOARD = "storyboard"
CITATION = "citation"
COMPOSES = "composes"
AGENT_POLICY = "agent-policy"
# An agent's `reads.patterns` entry that is neither a `<category>` placeholder nor a
# path: the deploy resolves only a placeholder, so a bare name never reaches its paths
# (#2481).
READS_PATTERN = "reads-pattern"
# A citation of a point its record does not hold (COR-058 point 1): read from prose, so
# reported and never failed, by the member and by `pkit refs validate` alike.
POINT_CITATION = "point-citation"
# A citation of an operational rule that is missing or retired (COR-068 point 6; ADR-075
# point 8): read from prose too, so a warning.
OPERATIONAL_CITATION = "operational-rule-citation"

# An entry under the overlay's `overrides:` that the deploy ignores: a block for an
# agent no source ships, or a category the agent's definition does not reference
# (#2468). The agent deploys as if it were absent, so a warning.
UNKNOWN_OVERRIDE = "unknown-override"

# A dotted category of the overlay, at the top level or in an override, that no
# installed capability declares (ADR-088 point 1), such as one an uninstall left.
# Nothing deploys from it, so a warning, beside the unknown overrides.
UNDECLARED_CATEGORY = "undeclared-category"

# A grant that names an agent category it may not name, or an overlay's choice of agent
# that is not one agent's name or that no filler gives (COR-079 point 9): the deploy
# writes no agent into the grant, so an error.
AGENT_CATEGORY = "agent-category"

# Anything else that leaves such a grant reaching no agent, a deployed copy out of date
# with what it reaches, or a grant that rests on a narrowing no adapter says was measured
# (COR-079 points 6 and 9): the agent deploys, so a warning.
AGENT_REACH = "agent-reach"

# An agent's tool access the tree's reader refuses, or an adapter that deploys
# agents refuses; such an adapter with no declaration of tool access the reader
# reads, or one admitting a withheld entry its support declaration does not answer
# as achievable; or a reader the command cannot reach where it has a definition to
# read (ADR-086 points 2, 5 and 6): the deploy and the runner refuse the agent, or
# would, so an error.
TOOL_ACCESS = "tool-access"

# A key of an agent's definition that is none of a definition's fields
# (`DEFINITION_FIELDS`), such as a harness's own key. The deploy copies it through
# and the agent deploys, so a warning (ADR-086 point 2).
UNKNOWN_FIELD = "unknown-field"

# A collision between capabilities over an agent's name that no choice of the
# project's settles, or a choice that decides nothing (ADR-087 point 3): the first
# capability by name wins, or the choice is idle, and an agent deploys, so a warning.
AGENT_CHOICE = "agent-choice"

# A name whose winning place holds both layouts, a definition whose front matter
# gives another name than its file's, a name the picker cannot tell, or a picker the
# command cannot reach (ADR-087 point 3): the deploy refuses the agent or changes
# nothing for it, so an error.
AGENT_DEFINITION = "agent-definition"

# A backbone manifest that does not parse: nothing it registers can be read, so the
# checks that read it go without, and an error (`_unparsed_manifest`).
UNPARSED_MANIFEST = "unparsed-manifest"

# An agents overlay that does not read, or a reader of overlay values the command
# cannot reach (ADR-110 point 1): what the overlay gives no category can be told,
# and the deploy changes no copy, so the checks that rest on a value go without,
# and an error (`_overlay_reading`).
OVERLAY_VALUES = "overlay-values"

# A tree where which folder the overlay names for the ADR id-space cannot be told
# (ADR-110 point 1): no ADR is found, so no citation of one is checked, and an error
# rather than a pass (`adr_folder_untold`).
ADR_FOLDER = "adr-folder"

#: The backbone manifest, from the root, where a finding about it is reported.
MANIFEST = (Path(".pkit") / "manifest.yaml").as_posix()

#: The kinds of finding that warn and never fail `pkit refs validate`.
WARNING_KINDS = frozenset(
    {
        POINT_CITATION,
        OPERATIONAL_CITATION,
        UNKNOWN_OVERRIDE,
        UNDECLARED_CATEGORY,
        UNKNOWN_FIELD,
        AGENT_CHOICE,
        AGENT_REACH,
    }
)


@dataclass(frozen=True)
class Issue:
    """A validation finding. Mirrors `validate.Issue`, plus the kind of check that raised it."""

    location: str
    diagnosis: str
    kind: str = "reference"


# ---------------------------------------------------------------- public API


def load_artifacts(target_root: Path) -> list[Artifact]:
    """Walk agents and skills areas + installed capabilities; parse each.

    Walks two roots:
    - Area subtrees: `.pkit/{agents,skills}/{core,project}/`.
    - Capability subtrees (per COR-017): `.pkit/capabilities/<cap>/{agents,skills}/`.
      Capability artifacts are tagged with `capability=<cap-name>` and
      reported with `namespace="core"` (they ship via the methodology
      core, not adopter authorship).
    """
    artifacts: list[Artifact] = []
    for kind, area in (("agent", "agents"), ("skill", "skills")):
        for ns in ("core", "project"):
            ns_dir = target_root / ".pkit" / area / ns
            if not ns_dir.is_dir():
                continue
            for entry in sorted(ns_dir.iterdir()):
                file_path = _resolve_artifact_file(entry)
                if file_path is None:
                    continue
                artifacts.append(_load_one(kind, ns, file_path))

    caps_dir = target_root / ".pkit" / "capabilities"
    if caps_dir.is_dir():
        for cap_dir in sorted(caps_dir.iterdir()):
            if not cap_dir.is_dir():
                continue
            cap_name = cap_dir.name
            for kind, sub in (("agent", "agents"), ("skill", "skills")):
                sub_dir = cap_dir / sub
                if not sub_dir.is_dir():
                    continue
                for entry in sorted(sub_dir.iterdir()):
                    file_path = _resolve_artifact_file(entry)
                    if file_path is None:
                        continue
                    artifacts.append(_load_one(kind, "core", file_path, capability=cap_name))

    return artifacts


def load_hook_providers(target_root: Path) -> list[Provider]:
    """Walk skills (`answers:`) and capability/adapter `package.yaml` (`provides:`)."""
    providers: list[Provider] = []

    # Skills: an `answers:` entry per hook name. Tier is "project" if from
    # the project namespace, "core" otherwise.
    for artifact in load_artifacts(target_root):
        if artifact.kind != "skill":
            continue
        tier: Literal["project", "core"] = "project" if artifact.namespace == "project" else "core"
        for hook in artifact.declared.answers:
            providers.append(
                Provider(
                    hook=hook, tier=tier, source=artifact.name, implementation=f"/{artifact.name}"
                )
            )

    # Capabilities and adapters: package.yaml may declare `provides: {hook: impl}`.
    for kind, glob in (("capability", "*/package.yaml"), ("adapter", "*/package.yaml")):
        base = target_root / ".pkit" / ("adapters" if kind == "adapter" else "capabilities")
        if not base.is_dir():
            continue
        for pkg in sorted(base.glob(glob)):
            data = _read_yaml(pkg)
            if not isinstance(data, dict):
                continue
            provides = data.get("provides") or {}
            if not isinstance(provides, dict):
                continue
            component = data.get("component") or {}
            name = (
                component.get("name", pkg.parent.name)
                if isinstance(component, dict)
                else pkg.parent.name
            )
            tier: Literal["capability", "adapter"] = (
                "capability" if kind == "capability" else "adapter"
            )
            for hook, impl in provides.items():
                if isinstance(hook, str) and isinstance(impl, str):
                    providers.append(
                        Provider(hook=hook, tier=tier, source=name, implementation=impl)
                    )

    return providers


def validate_corpus(target_root: Path) -> list[Issue]:
    """Run bidirectional consistency + hook closure + same-tier collision + exactly-one-owner +
    tool-access + agents' reach + definition-field + storyboard + capability-, rule-, address- and
    point-citation + composes + agent-policy + `reads.patterns` form + unknown-override +
    undeclared-category checks."""
    artifacts = load_artifacts(target_root)
    providers = load_hook_providers(target_root)
    return check_corpus(artifacts, providers, target_root)


def check_corpus(
    artifacts: list[Artifact], providers: list[Provider], target_root: Path
) -> list[Issue]:
    """Every check over an already-loaded corpus, each finding tagged with its kind.

    Where the backbone manifest does not parse, that is one finding at its path, and
    the checks that read what it registers go without it: each agent's tool access is
    read with no adapter's declaration, and the citations of rules and addresses, the
    citations of operational rules and the overlay's categories are not checked.
    Where which folder the overlay names for the ADR id-space cannot be told, that is
    one finding at what could not be read (`adr_folder_untold`), since no citation of
    an ADR is then checked.
    """
    unparsed = _unparsed_manifest(target_root)
    manifest_parses = not unparsed
    picked, unreachable = _picked(artifacts, target_root)
    agents = agent_definitions.agents(picked) if picked is not None else {}
    placeholder, overlay, overlay_issues = _overlay_reading(artifacts, target_root)
    issues: list[Issue] = _kind(unparsed, UNPARSED_MANIFEST)
    issues.extend(_kind(overlay_issues, OVERLAY_VALUES))
    untold = adr_folder_untold(target_root)
    if untold is not None:
        issues.append(untold)
    if placeholder is not None:
        topics = _hook_topics(artifacts, providers)
        issues.extend(
            _kind(_validate_bidirectional(artifacts, target_root, placeholder, topics), DRIFT)
        )
    issues.extend(_kind(unreachable, AGENT_DEFINITION))
    if picked is not None:
        issues.extend(_kind(_validate_agent_definitions(picked, target_root), AGENT_DEFINITION))
        issues.extend(_kind(_validate_agent_choices(picked), AGENT_CHOICE))
    issues.extend(_kind(_validate_agent_names(artifacts, target_root), AGENT_DEFINITION))
    if overlay is not None:
        issues.extend(
            _kind(_validate_ownership(artifacts, target_root, agents, overlay), OWNERSHIP)
        )
    issues.extend(_kind(_validate_hook_closure(artifacts, providers), HOOK_CLOSURE))
    issues.extend(_kind(_validate_same_tier_collisions(providers), COLLISION))
    holds, access_issues = _tool_accesses(artifacts, target_root, manifest_parses=manifest_parses)
    issues.extend(_kind(access_issues, TOOL_ACCESS))
    issues.extend(_kind(_validate_definition_fields(artifacts, target_root), UNKNOWN_FIELD))
    issues.extend(_kind(_validate_storyboards(artifacts, target_root, holds, agents), STORYBOARD))
    issues.extend(_kind(_validate_capability_citations(artifacts, target_root), CITATION))
    if manifest_parses:
        issues.extend(_kind(_validate_rule_citations(artifacts, target_root), CITATION))
        issues.extend(_kind(_validate_address_citations(artifacts, target_root), CITATION))
    issues.extend(_kind(_validate_point_citations(artifacts, target_root), POINT_CITATION))
    if manifest_parses:
        issues.extend(_kind(_validate_operational_citations(target_root), OPERATIONAL_CITATION))
    issues.extend(_kind(_validate_composes(artifacts, target_root), COMPOSES))
    issues.extend(_kind(_validate_agent_policy(artifacts, target_root, overlay), AGENT_POLICY))
    if placeholder is not None:
        issues.extend(
            _kind(_validate_reads_patterns(artifacts, target_root, placeholder), READS_PATTERN)
        )
    if picked is not None and overlay is not None:
        issues.extend(_kind(_validate_unknown_overrides(target_root), UNKNOWN_OVERRIDE))
    if manifest_parses and overlay is not None:
        issues.extend(_kind(_validate_undeclared_categories(target_root), UNDECLARED_CATEGORY))
    if manifest_parses and picked is not None and overlay is not None:
        issues.extend(_validate_agent_reach(target_root, {i.location for i in access_issues}))
    return issues


def _overlay_reading(
    artifacts: list[Artifact], target_root: Path
) -> tuple[Callable[[object], str | None] | None, agents_overlay.OverlayValues | None, list[Issue]]:
    """The reader of overlay values' test of a placeholder, the overlay as it reads
    it, and the error findings where either cannot be had (ADR-110 point 1).

    The reader is loaded only where some definition could name a category. Where it
    cannot be reached, the error is at its path and the checks that test a
    placeholder go without it. Where the overlay does not read, the error is at the
    overlay's path, and no check passes a judgement that rests on a value.
    """
    if not any(art.kind in ("agent", "skill") for art in artifacts):
        return None, None, []
    try:
        reader = agent_overlay_values.load(target_root)
    except agent_overlay_values.Unreachable as exc:
        location = (Path(".pkit") / agent_overlay_values.READER).as_posix()
        return None, None, [Issue(location=location, diagnosis=exc.message)]

    def placeholder(entry: object) -> str | None:
        found: Any = reader.placeholder(entry)
        return None if found is None else str(found)

    try:
        overlay = agents_overlay.load_overlay_values(target_root)
    except agent_overlay_values.OverlayUnread as exc:
        unread = Issue(location=str(agents_overlay.OVERLAY_PATH), diagnosis=exc.message)
        return placeholder, None, [unread]
    return placeholder, overlay, []


def _unparsed_manifest(target_root: Path) -> list[Issue]:
    """One finding at the backbone manifest where it does not parse, else none.

    What it registers, the adapters and the capabilities installed, is read by the
    checks of tool access, of the citations of rules, addresses and operational rules,
    and of the overlay's categories, each through its own reader, which lets the
    parser's error escape. So the run reads the manifest once first, and those checks
    go without it (`check_corpus`) rather than end the run.
    """
    try:
        read_backbone_manifest(target_root)
    except YAMLError as exc:
        cause = " ".join(str(exc).split())
        return [
            Issue(
                location=MANIFEST,
                diagnosis=f"{MANIFEST} does not parse ({cause}), so nothing it registers is "
                "read: no agent is checked against what an adapter that deploys agents "
                "refuses, and no citation of a rule, an address or an operational rule, nor "
                "a category of the overlay, is checked.",
            )
        ]
    return []


def _kind(issues: list[Issue], kind: str) -> list[Issue]:
    return [replace(issue, kind=kind) for issue in issues]


def outcome(target_root: Path) -> Outcome:
    """The `refs` member of `pkit validate`.

    Drift between an artifact's front matter and its body — a declared
    reference the body never cites, a body citation the front matter does not
    declare — is a **warning**: the artifact deploys and resolves regardless,
    and the body parser is a heuristic (a dotted configuration key reads as a
    hook where its first word is a known hook's topic). Every other finding — a
    path owned twice or by nobody, a hook no
    provider answers, two providers at a hook's winning tier, an agent's tool access
    the reader or an adapter that deploys agents refuses, such an adapter with no
    readable declaration of tool access or one admitting a withheld entry it was not
    measured to withhold, a reader the command cannot reach, a missing storyboard, a
    citation that does not resolve, a sub-procedure that does not exist, a
    model or effort the harness does not accept, an agent's `reads.patterns`
    entry that is neither a placeholder nor a path, a name whose winning place
    holds both layouts, a definition whose front matter gives another name than
    its file's, a name the picker cannot tell, a picker the command cannot reach, a
    backbone manifest that does not parse, a folder of the ADR records that cannot be
    told, a grant naming an agent category it may not name, an agent category that holds
    anything but one agent's name or an agent no filler gives, an adapter whose two
    declarations disagree on how far a tool that starts an agent is held — is an
    **error**. A citation of a point its record does not hold is a
    **warning** too, read from prose as drift is, and
    so are an override the deploy ignores, a key outside an agent definition's
    fields, a collision between capabilities no choice settles, a choice that
    decides nothing, and whatever else leaves a grant reaching no agent the project
    chose, or resting on a narrowing no adapter says was measured, since the agent
    deploys regardless. `pkit refs validate`,
    the focused surface, keeps its stricter exit: it fails on any finding but those
    warnings.
    """
    artifacts = load_artifacts(target_root)
    providers = load_hook_providers(target_root)
    findings = tuple(
        Finding(
            issue.location,
            issue.diagnosis,
            Severity.WARNING if issue.kind in (DRIFT, *WARNING_KINDS) else Severity.ERROR,
        )
        for issue in check_corpus(artifacts, providers, target_root)
    )
    summary = (
        f"{len(artifacts)} artifact(s), {len(providers)} hook provider(s) checked; "
        f"{counts_line(findings, Severity.ERROR, Severity.WARNING)}.",
    )
    return Outcome(summary, findings)


def resolve_rule_citation(target_root: Path, citation: str) -> rule_sets.CitationResolution:
    """Resolve a rule citation (`RS-CMN-001`, `RS-CMN-001#point`, `[cap:RS-CMN-001]`)."""
    return rule_sets.resolve_citation(rule_sets.discover_rule_sets(target_root), citation)


@dataclass(frozen=True)
class Address:
    """A role or point address, parsed (COR-053 points 1 and 2)."""

    publisher: str
    role_word: str
    point: str | None = None  # None: the address names the role itself

    @property
    def role(self) -> str:
        """The qualified role, `<publisher>::<role>`."""
        return f"{self.publisher}{ROLE_QUALIFIER}{self.role_word}"

    def __str__(self) -> str:
        return self.role if self.point is None else f"{self.role}{POINT_SEPARATOR}{self.point}"


@dataclass(frozen=True)
class AddressResolution:
    """What a role or point address resolves to, or why it does not.

    A text that is not an address has no `address` (`malformed`): a grammar
    error, told apart from a well-formed address naming nothing declared. A role
    resolves to the capability providing it — the active one, or every installed
    provider while none is active (a conflict, or a selection naming a
    non-provider, is the `connections` pass's finding, not the citation's). A
    point resolves to its declaration by the active provider of its role, or else
    by every installed provider of the role declaring it.
    """

    citation: str
    address: Address | None
    providers: tuple[str, ...] = ()
    points: tuple[connections.Point, ...] = ()
    locations: tuple[str, ...] = ()  # `<package file>:<JSON Pointer>`, one per declaration
    problem: str | None = None

    @property
    def resolved(self) -> bool:
        return self.problem is None

    @property
    def malformed(self) -> bool:
        return self.address is None


def parse_address(text: str) -> Address | None:
    """`<publisher>::<role>` or `<publisher>::<role>:<point>`, bracketed or not; None
    when `text` is not one — a single colon, a part missing, a part that is not a
    lowercase word."""
    inner = _unbracket(text)
    if not ADDRESS_RE.fullmatch(inner):
        return None
    publisher, _, rest = inner.partition(ROLE_QUALIFIER)
    role, _, point = rest.partition(POINT_SEPARATOR)
    return Address(publisher, role, point or None)


def is_address_citation(text: str) -> bool:
    """Whether `text`, bracketed or not, is written in the address form — it
    carries the role qualifier `::` — well formed or not."""
    return ROLE_QUALIFIER in _unbracket(text)


def resolve_address(target_root: Path, citation: str) -> AddressResolution:
    """Resolve a role or point address (`[pkit::documentation]`,
    `pkit::documentation:readers`) against what installed capabilities declare,
    read from the wiring `pkit validate` resolves once per run (ADR-057 point 2).
    A malformed address is refused on its grammar alone, before the wiring is read."""
    if parse_address(citation) is None:
        return AddressResolution(citation, None, problem=NOT_AN_ADDRESS)
    return _resolve_address(connections.shared_wiring(target_root), citation, target_root)


def _resolve_address(
    wiring: connections.Wiring, citation: str, target_root: Path
) -> AddressResolution:
    address = parse_address(citation)
    if address is None:
        return AddressResolution(citation, None, problem=NOT_AN_ADDRESS)
    declarations = wiring.declarations
    role = address.role
    providers = declarations.providers_of(role)
    if not providers:
        return AddressResolution(
            citation, address, problem=f"no installed capability provides role {role!r}"
        )
    binding = wiring.role(role)
    active = binding.active if binding is not None else None
    files = {i.name: i.file for i in declarations.installed}

    def declared_at(name: str, pointer: str | None) -> str:
        return location_of(files[name], target_root, pointer or "")

    if address.point is None:
        named = (active,) if active is not None else providers
        return AddressResolution(
            citation,
            address,
            providers=named,
            locations=tuple(declared_at(n, declarations.role_pointer(n, role)) for n in named),
        )
    of_role = tuple(p for p in declarations.points if p.role == role and p.provider in providers)
    declared = tuple(p for p in of_role if p.address == str(address))
    if not declared:
        known = sorted({p.address for p in of_role})
        return AddressResolution(
            citation,
            address,
            providers=providers,
            problem=f"no installed provider of role {role!r} declares point {address.point!r}"
            + (f" (declared: {', '.join(repr(k) for k in known)})" if known else ""),
        )
    chosen = tuple(p for p in declared if p.provider == active) or declared
    return AddressResolution(
        citation,
        address,
        providers=tuple(p.provider for p in chosen),
        points=chosen,
        locations=tuple(declared_at(p.provider, p.pointer) for p in chosen),
    )


def _unbracket(text: str) -> str:
    text = text.strip()
    return text[1:-1] if text.startswith("[") and text.endswith("]") else text


def resolve_record(
    target_root: Path,
    record_id: str,
    *,
    files: Collection[str] | None = None,
    adr_folder: Callable[[], Path | None] | None = None,
) -> Path | None:
    """Resolve `COR-005` / `PRJ-NNN` / `ADR-NNN`, or a capability's decision
    `<capability>:DEC-NNN` with its slug or without, to the matching record file,
    or None.

    With `files` — repository-relative POSIX paths, a listing of the tree at
    some state — the record is looked for in that listing instead of on disk,
    by the same rule; the ADR directory is still the overlay's, read from disk.
    `adr_folder`, where given, reads that directory in place of the overlay
    (`adr_folder_once`).
    """
    decision = CAPABILITY_RECORD_RE.match(record_id)
    if decision is not None:
        return _capability_decision(target_root, decision, files)
    if not RECORD_RE.match(record_id):
        return None
    if record_id.startswith("COR-"):
        decisions_dir = target_root / ".pkit" / "decisions" / "core"
    elif record_id.startswith("PRJ-"):
        decisions_dir = target_root / ".pkit" / "decisions" / "project"
    else:  # ADR — resolved via overlay; gracefully degrade if unconfigured
        decisions_dir = (
            _adr_records_dir_or_none(target_root) if adr_folder is None else adr_folder()
        )
        if decisions_dir is None:
            return None
    pattern = f"{record_id}-*.md"
    if files is not None:
        try:  # the overlay's ADR directory comes back resolved; compare like with like
            directory = decisions_dir.resolve().relative_to(target_root.resolve()).as_posix()
        except (OSError, ValueError):
            return None
        # A name the pattern matches holds `<id>-`, and a path holds its name, so a
        # path without it is passed over unparsed: the same files, found in a listing
        # of thousands at the cost of a substring test each.
        named = f"{record_id}-"
        listed = sorted(
            rel
            for rel in files
            if named in rel
            and PurePosixPath(rel).parent.as_posix() == directory
            and fnmatch.fnmatchcase(PurePosixPath(rel).name, pattern)
        )
        return target_root / listed[0] if listed else None
    if not decisions_dir.is_dir():
        return None
    matches = sorted(decisions_dir.glob(pattern))
    if matches:
        return matches[0]
    return None


def _capability_decision(
    target_root: Path, decision: re.Match[str], files: Collection[str] | None
) -> Path | None:
    """The file of a capability's decision, in its capability's `decisions` folder:
    named by the number and the slug the id writes, or, where it writes no slug, by
    the number alone or with any slug, the first in name order."""
    directory = f".pkit/capabilities/{decision['capability']}/decisions"
    number, slug = decision["number"], decision["slug"]

    def named(name: str) -> bool:
        if slug:
            return name == f"{number}{slug}.md"
        return name == f"{number}.md" or fnmatch.fnmatchcase(name, f"{number}-*.md")

    if files is not None:
        listed = sorted(
            rel
            for rel in files
            if number in rel  # a name of either form holds the number; skip the parse
            and PurePosixPath(rel).parent.as_posix() == directory
            and named(PurePosixPath(rel).name)
        )
        return target_root / listed[0] if listed else None
    folder = target_root / directory
    if not folder.is_dir():
        return None
    matches = sorted(p for p in folder.glob(f"{number}*.md") if p.is_file() and named(p.name))
    return matches[0] if matches else None


def _adr_records_dir_or_none(target_root: Path) -> Path | None:
    """The ADR-records directory, or None where the project has none to read, for
    `resolve_record` and the status-indexer, so reference validation doesn't
    hard-fail on adopters who haven't opted into ADRs yet.

    A folder that cannot be told is None here too, and never read as no folder: each
    part that answers from it says so, naming why (`adr_folder_untold`; ADR-110
    point 1).
    """
    try:
        return decisions.adr_records_dir_or_none(target_root)
    except decisions.AdrFolderUntold:
        return None


def adr_folder_once(target_root: Path) -> Callable[[], Path | None]:
    """The ADR-records directory `resolve_record` reads for `target_root`, read on the
    first call and kept: for a reader of one state that resolves many records, so the
    overlay and the repository's top are read once for them all, never once for each
    ADR (project-kit#4000)."""
    return functools.cache(functools.partial(_adr_records_dir_or_none, target_root))


def adr_folder_untold(target_root: Path) -> Issue | None:
    """Why which records the ADR id-space holds cannot be told, as an error at what
    could not be read, or `None` where it can (ADR-110 point 1): no ADR is then found,
    so none is checked."""
    untold = decisions.adr_folder_untold(target_root)
    if untold is None:
        return None
    return Issue(
        location=untold.location,
        diagnosis=(
            "cannot tell which records the ADR id-space holds, so no citation of an ADR "
            f"is checked: {untold.why}"
        ),
        kind=ADR_FOLDER,
    )


#: Each provider tier's rank in the precedence a hook binds by, the highest first
#: (COR-013 point 4, "Provider precedence").
TIER_RANK = {"project": 0, "capability": 1, "adapter": 2, "core": 3}


def by_precedence(providers: list[Provider]) -> list[Provider]:
    """The providers in precedence order, the highest tier first, then by source."""
    return sorted(providers, key=lambda p: (TIER_RANK.get(p.tier, 99), p.source))


def winning_providers(providers: list[Provider], hook: str) -> list[Provider]:
    """The providers of `hook` at its winning tier, the highest by precedence that holds
    one, sorted by source. Empty where no provider declares the hook.

    One binds the hook. Two or more are a same-tier collision, which binds none of them:
    COR-013 point 4 refuses it rather than pick. A provider at a higher tier binds the
    hook, so it settles a collision at a tier below it.
    """
    candidates = by_precedence([p for p in providers if p.hook == hook])
    if not candidates:
        return []
    return [p for p in candidates if p.tier == candidates[0].tier]


def resolve_hook(providers: list[Provider], hook: str) -> Provider | None:
    """The provider a hook binds to: the one at its winning tier (`winning_providers`).
    None where no provider declares the hook, or where two collide at that tier."""
    winners = winning_providers(providers, hook)
    return winners[0] if len(winners) == 1 else None


def collision_diagnosis(winners: list[Provider]) -> str:
    """Why a hook whose winning tier holds two or more providers binds none, and how the
    project settles it (COR-013 point 4)."""
    tier = winners[0].tier
    sources = ", ".join(p.source for p in winners)
    remedy = (
        "Keep the hook in the `answers:` of one of the project's skills"
        if tier == "project"
        else "Uninstall all but one, or add a provider of the project's"
    )
    return (
        f"same-tier collision at tier '{tier}': multiple providers ({sources}), "
        f"so none binds. {remedy} (COR-013 point 4)."
    )


@dataclass(frozen=True)
class UnsatisfiedNeed:
    """A `needs:` entry whose hook binds no provider (COR-013 point 4, "Unsatisfied
    needs"): no skill answers the hook and no package provides it, or the providers at
    its winning tier collide."""

    artifact: Artifact
    hook: str
    #: The providers at the hook's winning tier where two or more collide; empty where no
    #: provider declares the hook.
    colliding: tuple[Provider, ...] = ()

    def describe(self, target_root: Path) -> str:
        """The need as a deploy warns of it: the agent or skill, its file, the hook, and
        why the hook binds no provider."""
        path = self.artifact.path
        where = path.relative_to(target_root) if target_root in path.parents else path
        need = f"{self.artifact.kind} {self.artifact.name!r} ({where}) needs hook {self.hook!r}"
        if self.colliding:
            return f"{need}, which binds no provider: {collision_diagnosis(list(self.colliding))}"
        return f"{need}, which no skill answers and no package provides (COR-013 point 4)."


def unsatisfied_needs(
    artifacts: list[Artifact], providers: list[Provider]
) -> list[UnsatisfiedNeed]:
    """Each `needs:` entry of the artefacts whose hook binds no provider (`resolve_hook`),
    in the artefacts' order and each one's hooks sorted.

    One check for two readers: `pkit validate` and `pkit refs validate` fail the needs no
    provider declares (`_validate_hook_closure`), and every deploy warns of them all
    (`install.report_unsatisfied_needs`).
    """
    needs: list[UnsatisfiedNeed] = []
    for art in artifacts:
        for hook in sorted(art.declared.needs):
            if resolve_hook(providers, hook) is None:
                needs.append(UnsatisfiedNeed(art, hook, tuple(winning_providers(providers, hook))))
    return needs


#: The version of the document `pkit refs lookup --json` prints.
LOOKUP_VERSION = 1


@dataclass(frozen=True)
class Lookup:
    """What `pkit refs lookup` answers for one id or citation.

    - `paths`: what the command prints for it, one line each, repository-relative: a
      record's file, a point's file and its heading's anchor, a rule's place in its rule
      set, or where an installed capability declares a role or a point.
    - `problem`: why it does not resolve, as the command says it, or `None`. A point
      its record does not hold has its record's `path`, and a problem.
    - `path`: the file of a record, or of a rule's set, relative to the root; `None`
      for an address, and where no file is found.
    - `anchor`: the anchor a repository host gives the heading of a cited point or rule
      (`document_parts.host_anchors`); `None` for a record cited whole, an address, a
      point with no heading, such as one of a record whose points are a list, and a
      retired point whose record keeps no stub.
    - `received`: whether `path` arrives in the repository as a synced copy, which the
      project receives and does not write, as validation tells one
      (`decisions_validate.synced_record_test`, COR-055 point 1).
    - `partial_supersession`: with a point that resolves, its record's top line where
      it reads *Partially superseded by …* (`partial_supersession`), else `None`. A
      point another record overturns stays as it stood, and only that line says so
      (COR-058 point 5), so a reader sent to the point would read past it. The line
      names the overturning record, not whether this point is among what it overturns.
    """

    id: str
    paths: tuple[str, ...] = ()
    problem: str | None = None
    path: str | None = None
    anchor: str | None = None
    received: bool = False
    partial_supersession: str | None = None

    @property
    def resolved(self) -> bool:
        return self.problem is None

    def as_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "resolved": self.resolved,
            "paths": list(self.paths),
            "problem": self.problem,
            "path": self.path,
            "anchor": self.anchor,
            "received": self.received,
            "partial_supersession": self.partial_supersession,
        }


#: How a partly superseded record's top line opens, its emphasis aside (the decisions
#: README, "To supersede").
_PARTIAL_SUPERSESSION = re.compile(r"^[*_]*Partially superseded by\b")


def partial_supersession(body: Body) -> str | None:
    """A record's top line where it reads *Partially superseded by …*, else `None`.

    The top line is the first paragraph of the record's body before its first section
    (`Body.lead`), after a first-level heading that titles the body: a quote's marks
    dropped, and a paragraph wrapped over several lines joined into one line. It is
    given as the record writes it, emphasis and links kept.
    """
    lead = body.lead()
    start = lead.start
    if body.headings and body.headings[0].level == 1 and body.headings[0].start == start:
        start = body.text.find("\n", start) + 1 or lead.end
    paragraph: list[str] = []
    for line in body.text[start : max(start, lead.end)].split("\n"):
        text = line.strip()
        if text.startswith(">"):
            text = text[1:].strip()
        if text:
            paragraph.append(text)
        elif paragraph:
            break
    line = " ".join(paragraph)
    return line if _PARTIAL_SUPERSESSION.match(line) else None


def lookup(target_root: Path, record_id: str) -> Lookup:
    """Resolve one id or citation, as `pkit refs lookup` does (`lookup_citations`)."""
    return lookup_citations(target_root, [record_id])[0]


def lookup_document(target_root: Path, record_ids: Collection[str]) -> dict[str, Any]:
    """The document `pkit refs lookup --json` prints: each id's answer, in the order the
    ids are given, so a script reads every record it needs from one run."""
    return {
        "schema_version": LOOKUP_VERSION,
        "lookups": [found.as_json() for found in lookup_citations(target_root, record_ids)],
    }


def lookup_citations(target_root: Path, citations: Collection[str]) -> list[Lookup]:
    """Resolve each of `citations`, in order: a record's id (`COR-005`, `PRJ-002`,
    `ADR-012`, and whatever `resolve_record` resolves) to its file, a point of one
    (`COR-050#14`, `PRJ-002#D1`) to its file and its heading's anchor, a rule
    (`RS-CMN-001`, `[living-docs:RS-LDOC-001]`) to its place and its heading's anchor,
    and a role or point address to where an installed capability declares it.

    A record's points are read as validation reads them (`record_points`, COR-058
    point 7): a live point gives its heading's anchor, the first where two share its
    id; a retired id gives its stub's; a record whose points are a list gives none;
    and an id the record neither holds nor retires is a problem. A point that resolves
    comes with its record's partial-supersession line, where the record has one
    (`Lookup.partial_supersession`). The rule sets are
    discovered once, the ADR folder found once, and each record read once, however many
    citations name it. Each file found says whether it arrives as a synced copy
    (`Lookup.received`).
    """
    from project_kit import document_parts, record_points
    from project_kit.decisions_validate import synced_record_test

    discovery: rule_sets.RuleSetDiscovery | None = None
    adr_folder = adr_folder_once(target_root)
    texts: dict[Path, str | None] = {}

    def read(path: Path) -> str | None:
        if path not in texts:
            try:
                texts[path] = universal_newlines(path.read_bytes().decode("utf-8"))
            except (OSError, UnicodeDecodeError):
                texts[path] = None
        return texts[path]

    def anchor_of(start: int, body: document_parts.Body) -> str | None:
        for heading, anchor in zip(
            body.headings, document_parts.host_anchors(body.headings), strict=True
        ):
            if heading.start == start:
                return anchor
        return None

    def relative(path: Path) -> str:
        try:
            return path.resolve().relative_to(target_root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()

    found: list[Lookup] = []
    for citation in citations:
        if is_address_citation(citation):
            address = resolve_address(target_root, citation)
            if address.malformed:
                found.append(Lookup(citation, problem=f"{citation!r} is {address.problem}"))
            elif not address.resolved:
                found.append(
                    Lookup(citation, problem=f"{citation!r} does not resolve: {address.problem}")
                )
            else:
                found.append(Lookup(citation, tuple(address.locations)))
            continue
        if rule_sets.is_rule_citation(citation):
            if discovery is None:
                discovery = rule_sets.discover_rule_sets(target_root)
            resolution = rule_sets.resolve_citation(discovery, citation)
            if not resolution.resolved or resolution.rule is None:
                found.append(
                    Lookup(citation, problem=f"{citation!r} does not resolve: {resolution.problem}")
                )
                continue
            rule = resolution.rule
            anchor = None
            text = read(target_root / rule.path)
            if text is not None:
                _front, body_text = document_parts.split_front_matter(text)
                body = document_parts.Body.read(body_text)
                section = body.section_by_id(rule.id)
                if section is not None and section.heading is not None:
                    anchor = anchor_of(section.heading.start, body)
            found.append(Lookup(citation, (rule.location,), path=rule.path, anchor=anchor))
            continue
        record, point = record_points.split_anchor(citation)
        path = resolve_record(target_root, record, adr_folder=adr_folder)
        adr = path is None and record.startswith("ADR-") and RECORD_RE.match(record)
        untold = decisions.adr_folder_untold(target_root) if adr else None
        if untold is not None:
            found.append(Lookup(citation, problem=f"{record!r} cannot be looked up: {untold}"))
            continue
        if path is None:
            found.append(Lookup(citation, problem=f"no record matches {record!r}"))
            continue
        rel = relative(path)
        if point is None:
            found.append(Lookup(citation, (rel,), path=rel))
            continue
        text = read(path)
        if text is None:
            found.append(Lookup(citation, path=rel, problem=f"{rel} could not be read"))
            continue
        points = record_points.read_points(text)
        anchored = points.anchored(point)
        state = anchored.state
        if state is record_points.PointState.MISSING:
            found.append(Lookup(citation, path=rel, problem=f"{record} holds no point {point}"))
            continue
        heading = None
        if state in (record_points.PointState.LIVE, record_points.PointState.AMBIGUOUS):
            live = points.point(point)
            heading = live.extent.heading if live is not None else None
        elif state is record_points.PointState.RETIRED:
            stub = points.stub(point)
            heading = stub.extent.heading if stub is not None else None
        anchor = anchor_of(heading.start, points.body) if heading is not None else None
        located = f"{rel}#{anchor}" if anchor else rel
        found.append(
            Lookup(
                citation,
                (located,),
                path=rel,
                anchor=anchor,
                partial_supersession=partial_supersession(points.body),
            )
        )
    is_synced = synced_record_test(target_root)
    return [replace(f, received=is_synced(f.path)) if f.path else f for f in found]


# ---------------------------------------------------------------- point citations

# A citation of a record's point in prose (COR-058 point 1; the decisions README,
# "Citing"): the record, then its point. The record bare, `COR-058`; as a link's text,
# `[COR-058](core/COR-058-record-points.md)`; or in brackets with its component in front,
# `[project-management:DEC-035-instance-ownership]`, `[pkit:COR-010]`. A possessive's
# `'s` may follow it. Then the point: an anchor's mark, `COR-050#14`; `point 6` or
# `points 3, 4 and 16`; or a label alone, `PRJ-002 D1`. White space between the two may
# break a line, a block quote's included, but never a paragraph.
_RECORD_ID = r"(?:COR|PRJ|ADR|DEC)-\d+"
_POINT_ID = r"(?:\d+|[A-Z]+\d+)"
_GAP = r"(?:[ \t]+(?:\n[ \t]*(?:>[ \t]*)*)?|\n[ \t]*(?:>[ \t]*)*)"
_JOIN = rf"(?:,{_GAP}|,?{_GAP}(?:and|or|to){_GAP})"
_POSSESSIVE = "(?:['" + chr(0x2019) + "]s)?"  # an apostrophe of either kind
POINT_CITATION_RE = re.compile(
    rf"(?:\[(?P<component>[a-z][a-z0-9-]*[a-z0-9]):(?P<qualified>{_RECORD_ID})(?:-[a-z0-9-]+)?\]"
    rf"|\[(?P<linked>{_RECORD_ID})\]\((?P<target>[^)\s]*)\)"
    rf"|(?<![\w/#:-])(?P<bare>{_RECORD_ID})(?![\w-]))"
    rf"{_POSSESSIVE}"
    rf"(?:#(?P<anchor>{_POINT_ID})(?![\w-])"
    rf"|{_GAP}points?{_GAP}(?P<listed>{_POINT_ID}(?:{_JOIN}{_POINT_ID})*)(?![\w-])"
    rf"|{_GAP}(?P<label>[A-Z]+\d+)(?![\w-]))"
)
_LISTED_ID = re.compile(rf"(?<![\w-]){_POINT_ID}(?![\w-])")
_CAPABILITY_DECISION = re.compile(r"capabilities/([a-z][a-z0-9-]*[a-z0-9])/decisions/(DEC-\d+)")
_QUALIFIED_DECISION = re.compile(r"\[([a-z][a-z0-9-]*[a-z0-9]):(DEC-\d+)")
_FENCE = re.compile(r"^\s*(?:>\s*)*(`{3,}|~{3,})")
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")

#: The component that cites a core record, a project record or an ADR in brackets.
BACKBONE_COMPONENT = "pkit"


@dataclass(frozen=True)
class PointCitation:
    """A citation of one or more points of a record, as `point_citations` finds it.

    - `line`: the line of the text it starts on, counted from 1.
    - `text`: the citation as written, its white space folded.
    - `record`: the record it names, as `resolve_record` takes it: `COR-058`, or a
      capability's decision, `project-management:DEC-035`.
    - `points`: the ids of the points it names, in written order.
    """

    line: int
    text: str
    record: str
    points: tuple[str, ...]


@dataclass(frozen=True)
class UnheldPoint:
    """A point a citation names that its record neither holds nor retires.

    `path` is the record's file, relative to the root. A record whose points are a list
    holds the numbers its list shows (COR-058 point 2), so a citation of another is one.
    """

    citation: PointCitation
    point: str
    path: str

    @property
    def message(self) -> str:
        return (
            f"{self.citation.text!r} names point {self.point}, which {self.citation.record} "
            "does not hold: a point is cited by the id its heading carries, as "
            "`pkit refs lookup` resolves it (COR-058 point 1)."
        )


def point_citations(text: str, *, capability: str | None = None) -> list[PointCitation]:
    """Every citation of a record's point in `text`, in order (`POINT_CITATION_RE`).

    Front matter, fenced code, inline code, HTML comments and strikethrough are quoted,
    data or withdrawn, not prose, and hold none. A capability's decision cited bare,
    `DEC-035`, or as a link's text is `capability`'s, the component whose text it is;
    else, a link into a
    capability's `decisions` folder names its capability. Outside a capability, a bare
    `DEC-NNN` is the decision of the one capability the text cites it of in full, in
    brackets or by a link, and a citation of one cited of none or of several is left
    out, since the text does not say whose it is.
    """
    prose = _prose(text)
    cited: dict[str, set[str]] = {}
    for match in (*_QUALIFIED_DECISION.finditer(prose), *_CAPABILITY_DECISION.finditer(prose)):
        cited.setdefault(match.group(2), set()).add(match.group(1))
    found: list[PointCitation] = []
    for match in POINT_CITATION_RE.finditer(prose):
        record = _cited_record(match, capability, cited)
        if record is None:
            continue
        if match["anchor"]:
            points: tuple[str, ...] = (match["anchor"],)
        elif match["label"]:
            points = (match["label"],)
        else:
            points = tuple(_LISTED_ID.findall(match["listed"]))
        found.append(
            PointCitation(
                line=prose.count("\n", 0, match.start()) + 1,
                text=" ".join(match.group(0).replace(">", " ").split()),
                record=record,
                points=points,
            )
        )
    return found


def _cited_record(
    match: re.Match[str], capability: str | None, cited: Mapping[str, set[str]]
) -> str | None:
    """The record a citation names, as `resolve_record` takes it, or `None` when the
    text does not say whose decision a `DEC-NNN` is."""
    record = match["qualified"] or match["linked"] or match["bare"]
    if not record.startswith("DEC-"):
        return record
    if match["component"] and match["component"] != BACKBONE_COMPONENT:
        return f"{match['component']}:{record}"
    if match["component"]:
        return None
    linked = _CAPABILITY_DECISION.search(match["target"] or "")
    if linked is not None:
        return f"{linked.group(1)}:{record}"
    if capability is not None:
        return f"{capability}:{record}"
    owners = cited.get(record, set())
    return f"{next(iter(owners))}:{record}" if len(owners) == 1 else None


def _prose(text: str) -> str:
    """`text` with what holds no prose blanked, every line kept where it was: front
    matter, fenced code, inline code, HTML comments and strikethrough."""
    text = HTML_COMMENT_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if closing is not None:
            lines[: closing + 1] = [""] * (closing + 1)
    fence: str | None = None
    for index, line in enumerate(lines):
        opened = _FENCE.match(line)
        if opened is not None:
            marker = opened.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            lines[index] = ""
        elif fence is not None:
            lines[index] = ""
        else:
            blank = _CODE_SPAN.sub(lambda code: " " * len(code.group(0)), line)
            lines[index] = STRIKETHROUGH_RE.sub(lambda struck: " " * len(struck.group(0)), blank)
    return "\n".join(lines)


class CitedPoints:
    """The points of the records citations name, each record read once (`record_points`,
    as validation reads them), for `unheld` to hold each citation to its record."""

    def __init__(self, target_root: Path) -> None:
        self._root = target_root
        self._read: dict[str, tuple[str, record_points.RecordPoints] | None] = {}

    def unheld(self, citations: Iterable[PointCitation]) -> list[UnheldPoint]:
        """Each point a citation names that its record neither holds nor retires, in
        order. A citation of a record not found is left to what resolves records."""
        found: list[UnheldPoint] = []
        for citation in citations:
            read = self._points(citation.record)
            if read is None:
                continue
            rel, points = read
            for point in citation.points:
                if _unheld(points, point):
                    found.append(UnheldPoint(citation, point, rel))
        return found

    def _points(self, record: str) -> tuple[str, record_points.RecordPoints] | None:
        if record not in self._read:
            path = resolve_record(self._root, record)
            read: tuple[str, record_points.RecordPoints] | None = None
            if path is not None:
                try:
                    text = universal_newlines(path.read_bytes().decode("utf-8"))
                except (OSError, UnicodeDecodeError):
                    text = None
                if text is not None:
                    read = (_relative_to(path, self._root), record_points.read_points(text))
            self._read[record] = read
        return self._read[record]


def _unheld(points: record_points.RecordPoints, point: str) -> bool:
    """Whether a record's points leave `point` unheld: no point has the id and none is
    retired under it, or, in a record whose points are a list, its list shows no such
    number."""
    state = points.anchored(point).state
    if state is record_points.PointState.MISSING:
        return True
    if state is record_points.PointState.LIST_FORM:
        return point not in {listed.id for listed in points.list_points}
    return False


def _relative_to(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def who_references(artifacts: list[Artifact], target: str) -> list[Artifact]:
    """Reverse lookup: which artifacts reference `target`?

    `target` may be a path string, a record ID, a hook name, a pattern name,
    a storyboard path, or a capability citation in `<cap>:<stem>` form.
    Match against both declared and body refs.
    """
    matches: list[Artifact] = []
    for art in artifacts:
        cap_citations_flat = frozenset(
            f"{cap}:{stem}" for cap, stem in art.body_refs.capability_citations
        )
        all_refs = (
            art.declared.reads_paths
            | art.declared.reads_records
            | art.declared.reads_patterns
            | art.declared.owns
            | art.declared.needs
            | art.declared.answers
            | art.declared.gates
            | art.declared.storyboards
            | art.body_refs.paths
            | art.body_refs.records
            | art.body_refs.hooks
            | cap_citations_flat
            | art.body_refs.rule_citations
            | art.body_refs.addresses
        )
        if target in all_refs:
            matches.append(art)
    return matches


def find_rot(target_root: Path, artifacts: list[Artifact]) -> list[Issue]:
    """List references to superseded records, dropped scratchpads, or missing files,
    and accepted records that cite proposed ones.

    Four categories:
    - **Superseded records** — an artifact still cites a record whose
      `status:` is `superseded`, a capability's decision among them. The
      methodology requires moving to the superseding record.
    - **Dropped scratchpads** — an artifact cites a scratchpad note that
      retired to `dropped/` (per COR-012). The thinking was abandoned;
      the reference shouldn't persist.
    - **Missing local paths** — an artifact cites a relative or
      project-rooted path that no longer resolves on disk, read where
      `_rot_candidates` says, without its `#` fragment.
    - **Proposed grounds** — an accepted record's body cites a record that
      is still `proposed` (`find_proposed_grounds`), against the acceptance
      gate of `.pkit/decisions/README.md`.

    External URLs and template placeholders are not checked here. Where which folder
    the overlay names for the ADR id-space cannot be told, the first issue says so,
    of kind `ADR_FOLDER` (`adr_folder_untold`): no ADR's status is then read, so a
    citation of a superseded or proposed ADR is not found.
    """
    untold = adr_folder_untold(target_root)
    issues: list[Issue] = [untold] if untold is not None else []
    record_status_index = _index_decision_statuses(target_root)
    dropped_slugs = _index_dropped_scratchpad_slugs(target_root)

    for art in artifacts:
        loc = (
            str(art.path.relative_to(target_root))
            if target_root in art.path.parents
            else str(art.path)
        )
        all_records = (
            art.declared.reads_records
            | art.declared.gates
            | art.body_refs.records
            | {_capability_key(cap, stem) for cap, stem in art.body_refs.capability_citations}
        )
        other_paths = (
            art.declared.reads_paths
            | art.declared.owns
            | (art.body_refs.paths - art.body_refs.links)
        )
        cited = sorted(
            {(path, True) for path in art.body_refs.links} | {(path, False) for path in other_paths}
        )

        for rec in sorted(all_records):
            status = record_status_index.get(rec)
            if status == "superseded":
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"references superseded record {rec!r}.",
                    )
                )

        reported: set[str] = set()
        for path, link in cited:
            # Skip pattern placeholders and anchors.
            if path.startswith(("<", "#", "http://", "https://")):
                continue
            candidates = _rot_candidates(path.split("#", 1)[0], art, target_root, link=link)
            # Scratchpad dropped check runs first: even if the file
            # exists at the cited path (it does, in dropped/), the
            # reference is still rotten — the thinking was abandoned.
            slugs = (_slug_from_scratchpad_path(_relative_to(c, target_root)) for c in candidates)
            if any(slug is not None and slug in dropped_slugs for slug in slugs):
                diagnosis = f"references dropped scratchpad note {path!r}."
            elif any(candidate.exists() for candidate in candidates):
                continue
            else:
                diagnosis = f"references missing path {path!r} (file does not exist)."
            # A path declared and linked alike is read both ways; it is listed once.
            if diagnosis not in reported:
                reported.add(diagnosis)
                issues.append(Issue(location=loc, diagnosis=diagnosis))

    issues.extend(find_proposed_grounds(target_root, record_status_index))
    return issues


def _rot_candidates(path: str, art: Artifact, target_root: Path, *, link: bool) -> list[Path]:
    """The places `find_rot` reads a path an artifact cites; the path resolves where
    any of them holds a file.

    A Markdown link's target is read from the folder of the file that holds the link,
    as a reader following the link reads it. A composite skill's sub-procedures share
    the artifact's folder, so that is the artifact's own. Any other path is read as the
    reference graph reads it (the agents README, "The reference graph"):

    - one that opens with `./` or `../` from the artifact's folder
    - one that opens with `.pkit/` from the project root only, as
      `_is_intra_capability_path` reads it
    - any other from the project root and, in a capability's artifact, from the
      artifact's folder and the capability's root too, where the capability's own
      files sit
    """
    if Path(path).is_absolute():
        return [Path(path)]
    here = (target_root / art.path).parent
    if link or path.startswith(("./", "../")):
        bases = [here]
    elif art.capability is None or path == ".pkit" or path.startswith(".pkit/"):
        bases = [target_root]
    else:
        bases = [target_root, here, target_root / ".pkit" / "capabilities" / art.capability]
    return [Path(os.path.normpath(base / path)) for base in bases]


# The ids of a project's own records, PRJ and ADR: each project numbers its own, so
# such an id in a record another repository authors names one of that repository's.
_PROJECT_RECORD_PREFIXES = ("PRJ-", "ADR-")


def find_proposed_grounds(target_root: Path, statuses: dict[str, str] | None = None) -> list[Issue]:
    """Each accepted record whose body cites a record that is still proposed.

    The acceptance gate lets a record rest on accepted records only
    (`.pkit/decisions/README.md`), and a record rests on what its body cites.
    Every id-space is read: COR, PRJ and ADR records by their bare ids, and a
    capability's decisions by `[<capability>:DEC-NNN]` from any record, or by a
    bare `DEC-NNN` inside a capability's own records, which names a decision of
    that capability unless another capability's name stands just before it.
    Fenced code blocks, HTML comments and strikethrough are not read. One
    finding for each record and each proposed record it cites, with the lines.

    A record the project receives as a synced copy (`synced_record_test`), such
    as a core record in an adopter's project, is authored in another repository.
    A `PRJ-` or `ADR-` id it cites names a record of that repository, never one
    of this project, so such a citation is not read. In the methodology's source
    no record is a synced copy, and every citation is read.
    """
    from project_kit.decisions_validate import discover_decision_records, synced_record_test

    if statuses is None:
        statuses = _index_decision_statuses(target_root)
    capabilities = frozenset(key.split(":", 1)[0] for key in statuses if ":" in key)
    received = synced_record_test(target_root)
    issues: list[Issue] = []
    for record in discover_decision_records(target_root):
        try:
            text = universal_newlines(record.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        front, body = _split_frontmatter(text)
        if front.get("status") != "accepted":
            continue
        own = record.id_space.partition("capability:")[2] or None
        first_line = text[: len(text) - len(body)].count("\n") + 1
        cited = record_citations(body, own, capabilities)
        rel = (
            record.path.relative_to(target_root).as_posix()
            if target_root in record.path.parents
            else str(record.path)
        )
        foreign = _PROJECT_RECORD_PREFIXES if received(rel) else ()
        for key in sorted(cited):
            if statuses.get(key) != "proposed" or key.startswith(foreign):
                continue
            lines = [first_line + line - 1 for line in cited[key]]
            where = f"line {lines[0]}" if len(lines) == 1 else f"lines {', '.join(map(str, lines))}"
            issues.append(
                Issue(
                    location=rel,
                    diagnosis=(
                        f"accepted record cites proposed record {key!r} ({where}); "
                        "an accepted record rests on accepted records only."
                    ),
                )
            )
    return issues


# A bare capability decision id, and the capability name that may stand before it
# in prose (`software-analysis DEC-001 point 1`).
_BARE_DECISION_RE = re.compile(r"(?:\b([a-z][a-z0-9-]*[a-z0-9]) )?\b(DEC-\d+)\b")


def record_citations(
    body: str, capability: str | None, capabilities: Collection[str] = ()
) -> dict[str, list[int]]:
    """The records a record's body cites, each with the lines it is cited on,
    counted from the body's first line.

    Keys are `COR-NNN`, `PRJ-NNN` and `ADR-NNN`, and `<capability>:DEC-NNN` for
    a capability's decision (`find_proposed_grounds` says how each is read).
    `capability` is the citing record's own capability, `None` outside one, and
    `capabilities` the installed capabilities' names.
    """
    text = _blank_skip_regions(body)
    cited: dict[str, set[int]] = {}

    def add(key: str, offset: int) -> None:
        cited.setdefault(key, set()).add(text.count("\n", 0, offset) + 1)

    for match in CAP_CITATION_RE.finditer(text):
        add(_capability_key(match.group(1), match.group(2)), match.start())
    rest = CAP_CITATION_RE.sub(lambda m: " " * len(m.group(0)), text)
    for match in RECORD_TOKEN_RE.finditer(rest):
        add(match.group(0), match.start())
    for match in _BARE_DECISION_RE.finditer(rest):
        named = match.group(1)
        owner = named if named in capabilities else capability
        if owner is not None:
            add(f"{owner}:{match.group(2)}", match.start(2))
    return {key: sorted(lines) for key, lines in cited.items()}


def _capability_key(capability: str, stem: str) -> str:
    """`<capability>:DEC-NNN` for a citation of a capability's decision, its slug left out."""
    return f"{capability}:{'-'.join(stem.split('-')[:2])}"


def _blank_skip_regions(body: str) -> str:
    """`_strip_skip_regions`, with each region's line breaks kept, so lines still count."""
    for pattern in (FENCED_BLOCK_RE, HTML_COMMENT_RE, STRIKETHROUGH_RE):
        body = pattern.sub(lambda m: "\n" * m.group(0).count("\n"), body)
    return body


def _index_decision_statuses(target_root: Path) -> dict[str, str]:
    """Map every decision ID to its current status: `COR-NNN`, `PRJ-NNN` and
    `ADR-NNN` as they are, and a capability's decision as `<capability>:DEC-NNN`."""
    index: dict[str, str] = {}
    dirs: list[tuple[Path, str]] = [
        (target_root / ".pkit" / "decisions" / "core", ""),
        (target_root / ".pkit" / "decisions" / "project", ""),
    ]
    adr_dir = _adr_records_dir_or_none(target_root)
    if adr_dir is not None:
        dirs.append((adr_dir, ""))
    caps_dir = target_root / ".pkit" / "capabilities"
    if caps_dir.is_dir():
        dirs.extend((cap / "decisions", f"{cap.name}:") for cap in sorted(caps_dir.iterdir()))
    for decisions_dir, prefix in dirs:
        if not decisions_dir.is_dir():
            continue
        for record in sorted(decisions_dir.glob("*.md")):
            text = record.read_text(encoding="utf-8")
            fm, _ = _split_frontmatter(text)
            rid = fm.get("id")
            status = fm.get("status")
            if isinstance(rid, str) and isinstance(status, str):
                index[f"{prefix}{rid}"] = status
    return index


def _index_dropped_scratchpad_slugs(target_root: Path) -> set[str]:
    dropped_dir = target_root / ".pkit" / "scratchpad" / "dropped"
    if not dropped_dir.is_dir():
        return set()
    return {p.stem.split("-", 3)[-1] for p in dropped_dir.glob("*.md") if "-" in p.stem}


def _slug_from_scratchpad_path(path: str) -> str | None:
    """If path looks like a scratchpad note path, return its slug."""
    parts = path.strip("/").split("/")
    if len(parts) < 3 or parts[0] != ".pkit" or parts[1] != "scratchpad":
        return None
    name = parts[-1]
    if not name.endswith(".md"):
        return None
    stem = name[: -len(".md")]
    if "-" not in stem:
        return None
    return stem.split("-", 3)[-1]


def rename_reference(
    target_root: Path,
    old: str,
    new: str,
    *,
    dry_run: bool = False,
) -> list[Path]:
    """Bulk rewrite a reference value across every artifact.

    Touches frontmatter list entries (`reads.{paths,records,patterns}`,
    `owns`, `needs`, `answers`, `gates`) and body references (backticked
    paths, markdown link targets, bare record IDs, hook tokens). Uses
    ruamel.yaml round-trip mode for the frontmatter so comments and
    formatting survive.

    Returns the list of files modified (empty in dry-run mode).
    """
    if not old or not new:
        raise click.ClickException("rename: both old and new values must be non-empty.")
    if old == new:
        return []

    rewriter = _Rewriter(old=old, new=new)
    modified: list[Path] = []
    artifacts = load_artifacts(target_root)
    for art in artifacts:
        text = art.path.read_text(encoding="utf-8")
        # Quick check: does the old token literally appear anywhere in
        # the file? If not, the rewriter won't change anything, and we
        # avoid round-tripping the YAML (which can mutate whitespace).
        if old not in text:
            continue
        new_text = rewriter.rewrite(text)
        if new_text != text:
            modified.append(art.path)
            if not dry_run:
                art.path.write_text(new_text, encoding="utf-8")
    return modified


class _Rewriter:
    """Rewrites occurrences of `old` to `new` in frontmatter + body.

    The split is mechanical: we slice on the `---` delimiters, run
    ruamel.yaml round-trip on the frontmatter (preserves comments,
    quoting, ordering), and run a contextual string replace on the body.
    Body replace uses simple substring substitution but bounded:
    - Backticked tokens (``...``): exact match between the backticks.
    - Link targets `[text](target)`: exact match for `target`.
    - Bare record IDs / hook tokens: word-boundary match.
    """

    def __init__(self, old: str, new: str) -> None:
        self.old = old
        self.new = new
        self._kind = self._classify(old)

    @staticmethod
    def _classify(token: str) -> str:
        if RECORD_RE.match(token):
            return "record"
        if HOOK_TOKEN_RE.fullmatch(token) and token not in _YAML_FIELD_PATHS:
            return "hook"
        return "path"

    def rewrite(self, text: str) -> str:
        if not text.startswith("---"):
            # No frontmatter — body-only.
            return self._rewrite_body(text)
        after = text[len("---") :].lstrip("\n")
        end = re.search(r"^---\s*$", after, re.MULTILINE)
        if not end:
            return self._rewrite_body(text)
        fm_yaml = after[: end.start()]
        body = after[end.end() :].lstrip("\n")
        new_fm = self._rewrite_frontmatter(fm_yaml)
        new_body = self._rewrite_body(body)
        return f"---\n{new_fm}---\n\n{new_body}"

    def _rewrite_frontmatter(self, fm_yaml: str) -> str:
        yaml = YAML()
        yaml.preserve_quotes = True
        yaml.indent(mapping=2, sequence=4, offset=2)
        data = yaml.load(io.StringIO(fm_yaml))
        if data is None:
            return fm_yaml
        self._walk_yaml(data)
        out = io.StringIO()
        yaml.dump(data, out)
        return out.getvalue()

    def _walk_yaml(self, node: Any) -> None:
        if isinstance(node, list):
            for i, item in enumerate(node):
                if isinstance(item, str) and item == self.old:
                    node[i] = self.new
                else:
                    self._walk_yaml(item)
        elif isinstance(node, dict):
            for k, v in list(node.items()):
                if isinstance(v, str) and v == self.old:
                    node[k] = self.new
                else:
                    self._walk_yaml(v)

    def _rewrite_body(self, body: str) -> str:
        old, new = self.old, self.new
        if self._kind == "record":
            # Bare record tokens — word boundaries.
            return re.sub(rf"\b{re.escape(old)}\b", new, body)
        if self._kind == "hook":
            # Word boundaries again — hook tokens are surrounded by
            # whitespace or punctuation but not other alnum.
            return re.sub(rf"\b{re.escape(old)}\b", new, body)
        # Path — replace in backticks and in link targets, leave free
        # prose alone (path strings rarely appear unwrapped).
        backtick = re.compile(rf"`{re.escape(old)}`")
        body = backtick.sub(f"`{new}`", body)
        link = re.compile(rf"(\]\(){re.escape(old)}(\))")
        body = link.sub(rf"\1{new}\2", body)
        return body


def emit_graph_dot(artifacts: list[Artifact]) -> str:
    """Emit the reference graph as a Graphviz DOT document.

    Nodes are artifacts (agents + skills). Edges are references; edge
    labels indicate the bucket (reads.paths, gates, needs, etc.).
    Only declared (frontmatter) refs become edges — body refs are noise
    for visualisation and would clutter the graph.
    """
    lines: list[str] = [
        "digraph refs {",
        '  rankdir="LR";',
        '  node [shape=box, fontname="monospace"];',
    ]
    for art in artifacts:
        label = f"{art.kind}\\n{art.name}"
        shape = "oval" if art.kind == "skill" else "box"
        lines.append(f'  "{art.kind}/{art.name}" [label="{label}", shape={shape}];')

    for art in artifacts:
        src = f"{art.kind}/{art.name}"
        for ref in art.declared.reads_paths:
            lines.append(f'  "{src}" -> "{ref}" [label="reads.paths"];')
        for ref in art.declared.reads_records:
            lines.append(f'  "{src}" -> "{ref}" [label="reads.records"];')
        for ref in art.declared.owns:
            lines.append(f'  "{src}" -> "{ref}" [label="owns"];')
        for ref in art.declared.gates:
            lines.append(f'  "{src}" -> "{ref}" [label="gates"];')
        for ref in art.declared.needs:
            lines.append(f'  "{src}" -> "{ref}" [label="needs", style=dashed];')
        for ref in art.declared.answers:
            lines.append(f'  "{src}" -> "{ref}" [label="answers", style=dashed];')
        for ref in art.declared.storyboards:
            # Storyboards are runtime-readable load-bearing refs; bold to
            # set them apart visually from the other reference buckets.
            lines.append(f'  "{src}" -> "{ref}" [label="storyboards", style=bold];')
    lines.append("}")
    return "\n".join(lines)


def emit_graph_text(artifacts: list[Artifact]) -> str:
    """Emit the reference graph as a human-readable text outline."""
    lines: list[str] = []
    for art in sorted(artifacts, key=lambda a: (a.kind, a.namespace, a.name)):
        lines.append(f"{art.kind} {art.namespace}/{art.name}")
        for bucket, items in outgoing_refs(art).items():
            if not items:
                continue
            lines.append(f"  {bucket}:")
            for item in items:
                lines.append(f"    {item}")
    return "\n".join(lines)


def emit_graph_ascii(artifacts: list[Artifact]) -> str:
    """Emit the reference graph as a tree-style ASCII diagram.

    Each artifact becomes its own subtree with one branch per non-empty
    outgoing-refs bucket. Uses Unicode box-drawing characters (├── └── │)
    so the structure is visible at a glance in any terminal; same shape
    as `tree` command output. Empty buckets are omitted.
    """
    sorted_arts = sorted(artifacts, key=lambda a: (a.kind, a.namespace, a.name))
    lines: list[str] = []
    for index, art in enumerate(sorted_arts):
        if index > 0:
            lines.append("")
        lines.append(f"{art.kind} {art.namespace}/{art.name}")
        buckets = [(k, v) for k, v in outgoing_refs(art).items() if v]
        for bucket_idx, (bucket, items) in enumerate(buckets):
            is_last_bucket = bucket_idx == len(buckets) - 1
            bucket_prefix = "└──" if is_last_bucket else "├──"
            child_indent = "    " if is_last_bucket else "│   "
            lines.append(f"{bucket_prefix} {bucket}")
            for item_idx, item in enumerate(items):
                is_last_item = item_idx == len(items) - 1
                item_prefix = "└──" if is_last_item else "├──"
                lines.append(f"{child_indent}{item_prefix} {item}")
    return "\n".join(lines)


def outgoing_refs(artifact: Artifact) -> dict[str, list[str]]:
    """A flat per-bucket dump of the artifact's outgoing references."""
    return {
        "reads.paths": sorted(artifact.declared.reads_paths),
        "reads.records": sorted(artifact.declared.reads_records),
        "reads.patterns": sorted(artifact.declared.reads_patterns),
        "owns": sorted(artifact.declared.owns),
        "needs": sorted(artifact.declared.needs),
        "answers": sorted(artifact.declared.answers),
        "gates": sorted(artifact.declared.gates),
        "storyboards": sorted(artifact.declared.storyboards),
        "body.paths": sorted(artifact.body_refs.paths),
        "body.records": sorted(artifact.body_refs.records),
        "body.hooks": sorted(artifact.body_refs.hooks),
        "body.capability-citations": sorted(
            f"{cap}:{stem}" for cap, stem in artifact.body_refs.capability_citations
        ),
        "body.rule-citations": sorted(artifact.body_refs.rule_citations),
        "body.address-citations": sorted(artifact.body_refs.addresses),
    }


# ---------------------------------------------------------------- parsing


RECORD_RE = re.compile(r"^(COR|PRJ|ADR)-\d+$")
#: A capability's decision by its id, `<capability>:DEC-NNN`, with its slug after the
#: number or without (COR-017; COR-050 point 2).
CAPABILITY_RECORD_RE = re.compile(
    r"^(?P<capability>[a-z][a-z0-9-]*[a-z0-9]):(?P<number>DEC-\d+)(?P<slug>(?:-[a-z0-9]+)*)$"
)
RECORD_TOKEN_RE = re.compile(r"\b(?:COR|PRJ|ADR)-\d+\b")
HOOK_TOKEN_RE = re.compile(r"\b[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*){1,2}\b")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCED_BLOCK_RE = re.compile(r"^(```|~~~).*?\n.*?^\1", re.MULTILINE | re.DOTALL)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
STRIKETHROUGH_RE = re.compile(r"~~[^~\n]+~~")

# Capability decision citation per COR-017: `[<capability>:<decision-stem>]`.
# Capability name: kebab-case, 2+ chars, no trailing dash.
# Decision stem: `DEC-NNN` optionally followed by `-<slug>` segments.
CAP_CITATION_RE = re.compile(r"\[([a-z][a-z0-9-]*[a-z0-9]):(DEC-\d+(?:-[a-z0-9-]+)*)\]")

# Rule citations per COR-051 point 3, built from the RS family's grammar in
# `rule_sets`: a bare `RS-<SET>-NNN` or `RS-<SET>-NNN#<point>` anywhere, and the
# component-qualified form in brackets like a capability decision citation.
_RULE_CITATION = rf"{rule_sets.RULE_ID_PATTERN}(?:#{rule_sets.POINT_NAME_PATTERN})?"
RULE_CITATION_RE = re.compile(rf"\b{_RULE_CITATION}(?![A-Za-z0-9-])")
QUALIFIED_RULE_CITATION_RE = re.compile(rf"\[({rule_sets.COMPONENT_PATTERN}):({_RULE_CITATION})\]")

# Role and point addresses as typed tokens (COR-019, refined per COR-053):
# `[<publisher>::<role>]` and `[<publisher>::<role>:<point>]`, every part a word
# — `ADDRESS_WORD_PATTERN`, defined once in `backbone_schemas` and re-exported
# here. `ADDRESS_PATTERN` is the text inside the brackets, and
# `refs.schema.json#/$defs/address_token` its bracketed form in data.
ADDRESS_PATTERN = (
    f"{ADDRESS_WORD_PATTERN}{ROLE_QUALIFIER}{ADDRESS_WORD_PATTERN}"
    f"(?:{POINT_SEPARATOR}{ADDRESS_WORD_PATTERN})?"
)
ADDRESS_RE = re.compile(ADDRESS_PATTERN)
# A bracketed run carrying the role qualifier is an address token, well formed
# or not; a bracketed token without it belongs to another family (COR-017,
# COR-019's schema tokens, COR-051), so a single colon never reads as one.
ADDRESS_TOKEN_RE = re.compile(rf"\[([^\[\]\s]*{ROLE_QUALIFIER}[^\[\]\s]*)\]")
NOT_AN_ADDRESS = (
    "not a role or point address: a role is cited `[<publisher>::<role>]` and a point "
    "`[<publisher>::<role>:<point>]`, every part lowercase letters, digits and hyphens, "
    "starting with a letter"
)

# Backtick text that *looks like* a path. Heuristic: contains a `/` OR
# ends with a recognised extension. Avoids matching command examples
# like `pkit init`.
_PATH_EXT_RE = re.compile(r"\.(md|sh|py|ya?ml|json|toml|txt|js|ts|rs|go|sql|html|css)$")

# A literal path must not contain template placeholders or ellipses.
# These shapes are illustrative (`.pkit/agents/<name>.md`, `.pkit/skills/...`)
# and the validator should ignore them rather than demand they be declared.
_TEMPLATE_MARKER_RE = re.compile(r"[<>]|\.{3}|\{|\}|\*")

# Names of YAML schema fields that are dotted (look hook-shaped) but
# refer to frontmatter structure, not hook names. The body often cites
# these when describing the schema (`the \`reads.records\` field`).
# Without this skip, `refs show` would list them as hooks, and each would be
# flagged as undeclared where a hook's topic is its first word.
_YAML_FIELD_PATHS = frozenset(
    {
        "reads.paths",
        "reads.records",
        "reads.patterns",
        "metadata.wraps_command",
        "metadata.wraps_commands",
        "metadata.depends_on",
        "component.kind",
        "component.name",
        "component.version",
        # Schema mechanism YAML field paths (per COR-018's source block).
        "source.upstream",
        "source.commit",
        "source.decisions",
        "source.captured_at",
    }
)

# Common English abbreviations that match the hook-token regex
# superficially (`e.g`, `i.e`, etc.). Treating them as hooks would
# pollute the body-refs extraction.
_HOOK_FALSE_POSITIVES = frozenset(
    {
        "e.g",
        "i.e",
        "vs",
        "etc",
        "et.al",
    }
)


def _is_path_like(text: str) -> bool:
    """A backticked or linked token is path-like if it's specific enough.

    Heuristic: must contain a `/` separator and must not end in `/`
    (directory shorthand). Bare filenames like `README.md` or
    `package.yaml` are too generic to be tracked as references — they
    usually refer to "any README/package", not a specific file.
    """
    if _TEMPLATE_MARKER_RE.search(text):
        return False
    if "/" not in text:
        return False
    if text.endswith("/"):
        return False
    return True


_FILE_EXT_TAIL_RE = re.compile(r"\.(md|sh|py|ya?ml|json|toml|txt|js|ts|rs|go|sql|html|css)$")


def _is_hook_like(text: str) -> bool:
    """A token must match the hook regex AND not be a YAML-field path, file path, or abbreviation.

    File extensions (`core.md`, `overlay.yaml`, `package.yaml`) match the
    bare hook pattern superficially but are clearly paths; reject them.
    Common English abbreviations (`e.g`, `i.e`, etc.) also match the
    regex but are noise; reject them via the explicit blocklist.
    """
    if text in _YAML_FIELD_PATHS:
        return False
    if text in _HOOK_FALSE_POSITIVES:
        return False
    if _FILE_EXT_TAIL_RE.search(text):
        return False
    return bool(HOOK_TOKEN_RE.fullmatch(text))


def _is_url(text: str) -> bool:
    return text.startswith(("http://", "https://", "mailto:", "ftp://", "#"))


def extract_body_refs(body: str) -> BodyRefs:
    """Apply the COR-013 parser convention to extract path / record / hook / capability / rule /
    address refs."""
    stripped = _strip_skip_regions(body)
    paths: set[str] = set()
    records: set[str] = set()
    hooks: set[str] = set()
    capability_citations: set[tuple[str, str]] = set()

    # Capability citations first — `[cap:DEC-NNN-slug]` per COR-017.
    # Run before the link extractor so the `[...]` shape isn't confused
    # with a markdown link (which requires `(target)`); it wouldn't
    # match anyway, but running first keeps the contract clear.
    for match in CAP_CITATION_RE.finditer(stripped):
        capability_citations.add((match.group(1), match.group(2)))

    # Rule citations: the bracketed, component-qualified form first, then bare
    # ids in what is left, so a qualified citation is not also counted bare.
    rule_citations: set[str] = set()
    for match in QUALIFIED_RULE_CITATION_RE.finditer(stripped):
        rule_citations.add(f"{match.group(1)}:{match.group(2)}")
    for match in RULE_CITATION_RE.finditer(QUALIFIED_RULE_CITATION_RE.sub(" ", stripped)):
        rule_citations.add(match.group(0))

    # Role and point address tokens, malformed ones included: validation tells
    # the two apart.
    addresses = {match.group(1) for match in ADDRESS_TOKEN_RE.finditer(stripped)}

    for match in BACKTICK_RE.finditer(stripped):
        inner = match.group(1).strip()
        if _is_path_like(inner):
            paths.add(inner)
            continue
        # Backticked tokens may also surface record IDs or hook names.
        if RECORD_TOKEN_RE.fullmatch(inner):
            records.add(inner)
            continue
        if _is_hook_like(inner):
            hooks.add(inner)

    links: set[str] = set()
    for match in LINK_RE.finditer(stripped):
        target = match.group(1)
        if _is_url(target):
            continue
        if _TEMPLATE_MARKER_RE.search(target):
            continue
        paths.add(target)
        links.add(target)

    # Bare record IDs always count — the format `(COR|PRJ)-NNN` is too
    # specific to appear by accident.
    for match in RECORD_TOKEN_RE.finditer(stripped):
        records.add(match.group(0))

    # Bare hook tokens (outside backticks): match only when surrounded
    # by whitespace or sentence punctuation, NOT when embedded inside a
    # backticked region (already handled above). This keeps prose like
    # "the project-management.create-issue hook" working while not flagging
    # things like inline package-version strings, YAML field paths, or
    # file extensions embedded in larger paths.
    for match in HOOK_TOKEN_RE.finditer(stripped):
        token = match.group(0)
        if not _is_hook_like(token):
            continue
        # If the preceding character is `/`, this is a file path
        # fragment (e.g. `.pkit/rules/core.md`), not a standalone hook.
        # If preceded by `$`, the token is part of a JSON Schema
        # construct like `$defs.entry.properties` — also not a hook.
        start = match.start()
        if start > 0 and stripped[start - 1] in ("/", ".", "$"):
            continue
        # A capability's category is named with a dot (COR-073 point 1), so its
        # placeholder, `<visual-communication.work>`, holds a hook-shaped name.
        # It names an overlay category, not a hook.
        if stripped[start - 1 : start] == "<" and stripped[match.end() : match.end() + 1] == ">":
            continue
        hooks.add(token)

    return BodyRefs(
        paths=frozenset(paths),
        records=frozenset(records),
        hooks=frozenset(hooks),
        capability_citations=frozenset(capability_citations),
        rule_citations=frozenset(rule_citations),
        addresses=frozenset(addresses),
        links=frozenset(links),
    )


def _strip_skip_regions(body: str) -> str:
    """Remove fenced code blocks, HTML comments, and strikethrough spans."""
    body = FENCED_BLOCK_RE.sub("", body)
    body = HTML_COMMENT_RE.sub("", body)
    body = STRIKETHROUGH_RE.sub("", body)
    return body


def extract_declared(frontmatter: dict[str, Any]) -> Declared:
    """Pull the typed reference buckets out of a frontmatter mapping.

    Tolerant: missing keys become empty sets; non-list values are coerced
    to single-element sets where sensible (a malformed value surfaces in
    the schema check elsewhere, not here).
    """
    reads = frontmatter.get("reads") or {}
    if not isinstance(reads, dict):
        reads = {}

    declared = Declared(
        reads_paths=frozenset(_as_strlist(reads.get("paths"))),
        reads_records=frozenset(_as_strlist(reads.get("records"))),
        reads_patterns=frozenset(_as_strlist(reads.get("patterns"))),
        owns=frozenset(_as_strlist(frontmatter.get("owns"))),
        needs=frozenset(_as_strlist(frontmatter.get("needs"))),
        answers=frozenset(_as_strlist(frontmatter.get("answers"))),
        gates=frozenset(_as_strlist(frontmatter.get("gates"))),
        storyboards=frozenset(_as_strlist(frontmatter.get("storyboards"))),
        composes=frozenset(_as_strlist(frontmatter.get("composes"))),
    )
    return declared


def _as_strlist(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    return []


# ---------------------------------------------------------------- internals


def _resolve_artifact_file(entry: Path) -> Path | None:
    """Return the canonical `.md` for a flat or folder-form artifact."""
    name = entry.name
    if entry.is_file() and name.endswith(".md") and not name.startswith("."):
        return entry
    if entry.is_dir():
        inner = entry / f"{entry.name}.md"
        if inner.is_file():
            return inner
    return None


def _load_one(
    kind: Kind,
    namespace: Namespace,
    path: Path,
    *,
    capability: str | None = None,
) -> Artifact:
    text = path.read_text(encoding="utf-8")
    fm, body = _split_frontmatter(text)
    declared = extract_declared(fm)
    body_refs = extract_body_refs(body)

    # Citations in a composite skill's siblings belong to the same skill
    # — union them into body_refs so the bidirectional rule (COR-013)
    # reconciles them against the dispatcher's frontmatter declarations.
    for sibling_body in _sibling_bodies(path):
        sibling_refs = extract_body_refs(sibling_body)
        body_refs = BodyRefs(
            paths=body_refs.paths | sibling_refs.paths,
            records=body_refs.records | sibling_refs.records,
            hooks=body_refs.hooks | sibling_refs.hooks,
            capability_citations=(
                body_refs.capability_citations | sibling_refs.capability_citations
            ),
            rule_citations=body_refs.rule_citations | sibling_refs.rule_citations,
            addresses=body_refs.addresses | sibling_refs.addresses,
            # The siblings share the dispatcher's folder, so a link in one is
            # read from the artifact's own folder.
            links=body_refs.links | sibling_refs.links,
        )

    # Name: the file stem (matches both flat and folder layouts).
    name = path.stem
    return Artifact(
        kind=kind,
        name=name,
        namespace=namespace,
        path=path,
        declared=declared,
        body_refs=body_refs,
        capability=capability,
        policy={key: fm[key] for key in agent_policy.POLICY_KEYS if fm.get(key) is not None},
        fields=tuple(str(key) for key in fm),
        named=str(fm["name"]) if fm.get("name") is not None else None,
    )


def _sibling_bodies(path: Path) -> list[str]:
    """The bodies of a composite skill's other Markdown files, which count as its body.

    A composite skill takes the folder form (COR-015), its dispatcher named as its
    folder, and its per-operation procedures and reference files sit beside the
    dispatcher (COR-020). Any other artifact has none. A sibling that cannot be read
    is left out.
    """
    if path.parent.name != path.stem:
        return []
    bodies: list[str] = []
    for sibling in sorted(path.parent.glob("*.md")):
        if sibling == path:
            continue
        try:
            sibling_text = sibling.read_text(encoding="utf-8")
        except OSError:
            continue
        # Sub-procedure files carry no frontmatter per COR-020, but
        # _split_frontmatter is safe either way (returns the full
        # text as body when no `---` block is present).
        bodies.append(_split_frontmatter(sibling_text)[1])
    return bodies


def _body_text(art: Artifact) -> str:
    """An artifact's whole body as text, its front matter left out: the file's own,
    and, for a composite skill, its siblings' (`_sibling_bodies`)."""
    _, body = _split_frontmatter(art.path.read_text(encoding="utf-8"))
    return "\n".join([body, *_sibling_bodies(art.path)])


def _split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---"):
        return {}, text
    after = text[len("---") :].lstrip("\n")
    end_match = re.search(r"^---\s*$", after, re.MULTILINE)
    if not end_match:
        return {}, text
    fm_yaml = after[: end_match.start()]
    body = after[end_match.end() :].lstrip("\n")
    fm = _read_yaml_str(fm_yaml)
    if not isinstance(fm, dict):
        fm = {}
    return fm, body


def _read_yaml(path: Path) -> Any:
    return _read_yaml_str(path.read_text(encoding="utf-8"))


def _read_yaml_str(text: str) -> Any:
    yaml = YAML(typ="safe")
    return yaml.load(io.StringIO(text))


# ---------------------------------------------------------------- checks


def _validate_bidirectional(
    artifacts: list[Artifact],
    target_root: Path,
    placeholder: Callable[[object], str | None],
    hook_topics: frozenset[str],
) -> list[Issue]:
    """Forward (frontmatter → body) + backward (body → frontmatter) coverage. A
    `<category>` entry is told by *placeholder*, the reader of overlay values' test, and
    a hook in the body by its topic, one of *hook_topics*."""
    issues: list[Issue] = []
    for art in artifacts:
        loc = (
            str(art.path.relative_to(target_root))
            if target_root in art.path.parents
            else str(art.path)
        )

        # A path written under `reads.patterns` is a declared path like any other,
        # never a category the pattern block below looks for.
        pattern_paths = frozenset(
            p for p in art.declared.reads_patterns if _is_pattern_path(p, placeholder)
        )
        declared_paths_all = (
            art.declared.reads_paths | art.declared.owns | art.declared.storyboards | pattern_paths
        )
        # Pattern tokens (`<category-name>`) often appear as `owns:` entries
        # and as backticked references in body. The body parser skips
        # template-marker tokens, so backward checks would otherwise demand
        # pattern declarations the parser never extracted. Drop pattern-shaped
        # entries from the literal-path set; they're checked via the pattern
        # block below.
        declared_paths_all = frozenset(p for p in declared_paths_all if placeholder(p) is None)
        declared_records_all = art.declared.reads_records | art.declared.gates
        declared_hooks_all = art.declared.needs | art.declared.answers

        # Forward: every declared ref appears in the body. Falls back to
        # literal text search for paths whose shape the parser doesn't
        # extract (bare filenames like `CONTRIBUTING.md` — too generic
        # for backward-direction tracking, but legitimate forward
        # references when explicitly declared). The search reads the body
        # alone: the front matter holds the declaration itself, so the
        # whole file would find every declared path (#2471).
        body_text_lazy: str | None = None
        cited_files_lazy: frozenset[Path] | None = None

        def _in_body_text(art: Artifact = art) -> str:
            nonlocal body_text_lazy
            if body_text_lazy is None:
                body_text_lazy = _body_text(art)
            return body_text_lazy

        def _cited_files(art: Artifact = art) -> frozenset[Path]:
            nonlocal cited_files_lazy
            if cited_files_lazy is None:
                cited_files_lazy = frozenset(
                    file
                    for cited in art.body_refs.paths
                    for file in _rot_candidates(
                        cited.split("#", 1)[0], art, target_root, link=cited in art.body_refs.links
                    )
                )
            return cited_files_lazy

        cited_records = art.body_refs.records | {
            _capability_key(cap, stem) for cap, stem in art.body_refs.capability_citations
        }
        for path in declared_paths_all:
            if path in art.body_refs.paths:
                continue
            # A body path written another way, such as a relative link, cites
            # the declared path where both read to the same file.
            declared_files = _rot_candidates(path.split("#", 1)[0], art, target_root, link=False)
            if not _cited_files().isdisjoint(declared_files):
                continue
            # A decision record's file is cited by the record's id, as the
            # backward check reads a link to one (`_is_decision_link`).
            if any(_record_of_file(file) in cited_records for file in declared_files):
                continue
            if path in _in_body_text():
                continue
            issues.append(
                Issue(
                    location=loc,
                    diagnosis=f"frontmatter declares path {path!r} but body does not cite it.",
                )
            )
        for rec in declared_records_all:
            if rec not in art.body_refs.records:
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"frontmatter declares record {rec!r} but body does not cite it.",
                    )
                )
        for hk in declared_hooks_all:
            if hk not in art.body_refs.hooks:
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"frontmatter declares hook {hk!r} but body does not mention it.",
                    )
                )
        # Pattern tokens may live in `reads.patterns` or as `<...>` entries
        # in `owns:` and other path-buckets. Walk the union.
        # `reads.patterns` names a category either bare (`code-paths`) or as
        # the placeholder the deploy reads (`<project-conventions>`, the reader
        # of overlay values' `placeholder`); the placeholder must appear
        # in the file — a bare name in the body, a bracketed declaration
        # already does, like an `owns:` placeholder. A bare name in an agent's
        # `reads.patterns` is `_validate_reads_patterns`'s finding as well.
        pattern_names: set[str] = {
            p.strip("<>")
            for p in art.declared.reads_patterns
            if not _is_pattern_path(p, placeholder)
        }
        for p in art.declared.reads_paths | art.declared.owns:
            category = placeholder(p)
            if category is not None:
                pattern_names.add(category)
        file_text = art.path.read_text(encoding="utf-8")
        for pat in pattern_names:
            if f"<{pat}>" not in file_text:
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"frontmatter declares pattern {pat!r} but it is not referenced "
                        "anywhere.",
                    )
                )

        # Backward: every body ref is declared in frontmatter — except
        # references that are not overlay-resolved external reads: anchor /
        # same-file doc links, decision-record links (the record is the real
        # reference), and a capability artifact's pointers into its own tree
        # (scripts, sub-procedures, project config). Those would otherwise be
        # permanent, un-actionable noise on kit-owned content (#584).
        for path in art.body_refs.paths:
            if path in declared_paths_all:
                continue
            if (
                _is_doc_link(path)
                or _is_decision_link(path)
                or _is_intra_capability_path(path, art, target_root)
            ):
                continue
            issues.append(
                Issue(
                    location=loc,
                    diagnosis=f"body cites path {path!r} but it is not declared in frontmatter "
                    "`reads.paths` or `owns`.",
                )
            )
        for rec in art.body_refs.records:
            if rec not in declared_records_all:
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"body cites record {rec!r} but it is not declared in "
                        "frontmatter `reads.records` or `gates`.",
                    )
                )
        for hk in art.body_refs.hooks:
            if hk not in declared_hooks_all and _hook_topic(hk) in hook_topics:
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"body mentions hook {hk!r} but it is not declared in "
                        "frontmatter `needs` or `answers`.",
                    )
                )

    return issues


def _hook_topic(hook: str) -> str:
    """A hook's topic, the first segment of its name (COR-013 point 4, "Hook naming")."""
    return hook.split(".", 1)[0]


def _hook_topics(artifacts: list[Artifact], providers: list[Provider]) -> frozenset[str]:
    """The topic of every hook the project knows: one an agent or a skill needs or
    answers, or a package provides.

    A dotted word in prose, such as a brand role's name or a tool's setting, has a hook
    name's form and is none. It is read by its topic and not its whole name, so that a
    known topic's hook written with a mistyped operation is still reported.
    """
    declared = (art.declared.needs | art.declared.answers for art in artifacts)
    known = {provider.hook for provider in providers}.union(*declared)
    return frozenset(_hook_topic(hook) for hook in known)


def _is_doc_link(path: str) -> bool:
    """Discriminator for paths the validator should *not* require to be declared.

    Some paths are illustrative (URL fragments, anchor links) or sibling
    documentation references that the bidirectional rule should allow
    without declaration. Conservative for now — only skips anchor-only
    refs (`#section`) and same-file refs (`./local.md`).
    """
    return path.startswith(("#", "./"))


_DECISION_LINK_RE = re.compile(r"(?:^|/)(?:COR|PRJ|DEC|ADR)-\d+[A-Za-z0-9-]*\.md$")


def _is_decision_link(path: str) -> bool:
    """A body path citation whose target is a decision record (COR/PRJ/DEC/ADR
    file) or a file under a `decisions/` directory.

    A `[COR-026](.../COR-026-...md)` citation names a record; the record is the
    load-bearing reference and is checked via `reads.records` / the
    capability-citation graph. Requiring the redundant `.md` link *also* be
    declared in `reads.paths` is noise (COR-013 backward check), so exempt it.
    Existence of the linked file is still checked separately by `find_rot`.
    """
    return "/decisions/" in path or bool(_DECISION_LINK_RE.search(path))


_CAPABILITY_DECISION_FILE_RE = re.compile(
    r"(?:^|/)\.pkit/capabilities/([^/]+)/decisions/(DEC-\d+)(?:-[^/]*)?\.md$"
)
_RECORD_FILE_RE = re.compile(r"(?:^|/)((?:COR|PRJ|ADR)-\d+)(?:-[^/]*)?\.md$")


def _record_of_file(file: Path) -> str | None:
    """The record a decision record's file holds, keyed as a body's citation of it
    is: `COR-NNN`, `PRJ-NNN` or `ADR-NNN` by the file's name, and
    `<capability>:DEC-NNN` for a file under a capability's `decisions/` folder.
    None for any other file. `file` is read from the project root, as
    `_rot_candidates` gives it.
    """
    text = file.as_posix()
    match = _CAPABILITY_DECISION_FILE_RE.search(text)
    if match:
        return f"{match.group(1)}:{match.group(2)}"
    match = _RECORD_FILE_RE.search(text)
    return match.group(1) if match else None


def _is_intra_capability_path(path: str, art: Artifact, target_root: Path) -> bool:
    """A relative path, cited by a capability-owned artifact, that resolves
    inside that capability's own tree.

    Such a path is an *implementation pointer* — a sibling sub-procedure
    (`create-issue.md`), a script (`scripts/move-issue.py`), a `project/` config
    (`project/config.yaml`) — not an overlay-resolved external dependency, so it
    should not require a `reads.paths` declaration. Resolved lexically (no
    filesystem access) against both the artifact's own directory and the
    capability root, so sibling refs and capability-root refs both count.
    Absolute paths and non-capability (area) artifacts are never intra-capability.
    """
    if art.capability is None or Path(path).is_absolute():
        return False
    cap_dir = target_root / ".pkit" / "capabilities" / art.capability
    cap_root = os.path.normpath(cap_dir)
    # A path that is *target-root-relative* (starts with `.pkit/`) resolves only
    # from the target root — joining it under the artifact dir would falsely land
    # a cross-tier reference (`.pkit/agents/project/overlay.yaml`, another
    # capability's file) inside this capability. A genuinely artifact-relative
    # path resolves from the artifact's own dir or the capability root.
    if path == ".pkit" or path.startswith(".pkit" + os.sep):
        candidates = [os.path.normpath(os.path.join(str(target_root), path))]
    else:
        candidates = [
            os.path.normpath(os.path.join(str(art.path.parent), path)),
            os.path.normpath(os.path.join(str(cap_dir), path)),
        ]
    for resolved in candidates:
        if resolved == cap_root or resolved.startswith(cap_root + os.sep):
            return True
    return False


def resolved_owns(
    art: Artifact,
    overlay: agents_overlay.OverlayValues,
    target_root: Path,
    ownership: ModuleType,
) -> dict[str, str | None]:
    """One agent's `owns:` set as *resolved* paths → the category each came from.

    `owns:` entries are either literal paths or `<category>` placeholders the
    adopter's overlay populates. Resolution is delegated to the backbone's
    single overlay helper, so it applies exactly the rules the deploy primitive
    applies (a per-agent `overrides:` entry replaces the top-level default).

    Paths are normalised for comparison by the one rule for comparing a repository
    path (`ownership.repository_path`, ADR-110 point 1); an entry that names no path
    in the repository is left out. The mapped value is the overlay category the path
    came from, or None when the entry was already a literal path. Categories the overlay does not
    define contribute nothing — see :func:`_validate_ownership` for why that is
    clean rather than an error.
    """
    entries, _undefined = agents_overlay.expand_placeholders(
        sorted(art.declared.owns), agent_name=art.name, overlay=overlay
    )
    owned: dict[str, str | None] = {}
    for entry in entries:
        path: Any = ownership.repository_path(target_root, entry.value)
        if path is None:
            continue
        owned.setdefault(str(path), entry.category)
    return owned


def _validate_ownership(
    artifacts: list[Artifact],
    target_root: Path,
    agents: Mapping[str, tuple[str, Path]],
    overlay: agents_overlay.OverlayValues,
) -> list[Issue]:
    """Exactly-one-owner over agents' *resolved* `owns:` paths (per COR-013 rule 5).

    COR-013's overlay rule fixes that the consistency check operates on resolved
    paths, not placeholders: an agent whose write authority is expressed as an
    overlay category must be checked against the paths that category resolves
    to. The semantics are otherwise:

    - **Overlap is path-prefix containment across two distinct agents** (equal
      paths included). Nesting *within one agent's own* set is benign — an agent
      legitimately owns a directory and specific files inside it.
    - **Flagged, never arbitrated.** The finding names both agents and both
      paths; no precedence rule picks a winner, because there is no ordering in
      which two owners of one path is correct.
    - **An entry resolving to zero paths is clean.** An adopter who has not
      populated a category yet must not fail validation.
    - **An entry whose category the overlay does not define is clean too.** The
      deploy primitive already surfaces that loudly by skipping the agent
      (`pkit agents` reports it); failing here as well would punish an
      upgraded-not-yet-remediated install twice for one gap.
    - **Only the agent counts as an owner.** At most one definition of a name is
      the agent, the one the picker names in *agents* (ADR-087), so a shadowed
      same-name definition, one that does not count and a refused one are never
      deployed, and none is a second owner of its paths.
    """
    owners = [
        art
        for art in artifacts
        if art.kind == "agent"
        and art.declared.owns
        and (winner := agents.get(art.name)) is not None
        and winner[1].resolve() == art.path.resolve()  # else not the agent: never deployed
    ]
    if not owners:
        return []
    try:
        ownership = lifecycle_ownership.require_ownership(target_root)
    except lifecycle_ownership.Unreachable as exc:
        location = lifecycle_ownership.OWNERSHIP_MODULE.as_posix()
        return [Issue(location=location, diagnosis=exc.message)]
    owned_by_agent: dict[str, dict[str, str | None]] = {}
    locations: dict[str, str] = {}
    for art in owners:
        owned = resolved_owns(art, overlay, target_root, ownership)
        if not owned:
            continue
        owned_by_agent.setdefault(art.name, {}).update(owned)
        locations.setdefault(art.name, _location(art, target_root))

    issues: list[Issue] = []
    for first, second in itertools.combinations(sorted(owned_by_agent), 2):
        for first_path, first_category in sorted(owned_by_agent[first].items()):
            for second_path, second_category in sorted(owned_by_agent[second].items()):
                if not write_categories.overlap(first_path, second_path):
                    continue
                issues.append(
                    Issue(
                        location=locations[first],
                        diagnosis=(
                            f"ownership conflict: agent {first!r} owns "
                            f"{first_path!r}{_via(first_category)} and agent {second!r} owns "
                            f"{second_path!r}{_via(second_category)} — the paths overlap, so "
                            "they have two owning agents. Every kit-relevant path has exactly "
                            "one owning agent (per COR-013 rule 5); reassign in the agents' "
                            "`owns:` or in `.pkit/agents/project/overlay.yaml`. This check "
                            "reports the conflict and never picks a winner."
                        ),
                    )
                )
    return issues


def _via(category: str | None) -> str:
    """Provenance suffix naming the overlay category a resolved path came from."""
    return f" (via overlay category <{category}>)" if category else ""


def _validate_hook_closure(artifacts: list[Artifact], providers: list[Provider]) -> list[Issue]:
    """Every `needs:` hook must be answerable by at least one provider (`unsatisfied_needs`).
    A need whose hook has providers that collide is left to the collision's own finding
    (`_validate_same_tier_collisions`)."""
    issues: list[Issue] = []
    for need in unsatisfied_needs(artifacts, providers):
        if need.colliding:
            continue
        art = need.artifact
        # Use path-based location so capability artifacts surface
        # under `.pkit/capabilities/<cap>/...`, not under the
        # synthetic area path.
        target_root = _infer_target_root(art.path)
        loc = (
            str(art.path.relative_to(target_root))
            if target_root is not None and target_root in art.path.parents
            else str(art.path)
        )
        issues.append(
            Issue(
                location=loc,
                diagnosis=f"declares need for hook {need.hook!r} but no provider exists "
                f"(skill `answers:` or package.yaml `provides:`).",
            )
        )
    return issues


def _infer_target_root(path: Path) -> Path | None:
    """Walk up from `path` looking for a `.pkit` directory; return its parent.

    The artifact's path is absolute under the target root; the target
    root is the parent of `.pkit`. Used by location reporting when the
    validator doesn't have target_root in scope.
    """
    for ancestor in path.parents:
        if (ancestor / ".pkit").is_dir():
            return ancestor
    return None


#: What `_tool_accesses` calls of the tree's `agent_categories.py`.
_CATEGORY_CHECK = ("deploy_refusal", "misread_categories", "AccessUntold")


def _tool_accesses(
    artifacts: list[Artifact], target_root: Path, *, manifest_parses: bool
) -> tuple[dict[Path, Callable[[str], bool]], list[Issue]]:
    """Whether each agent holds a tool, by its file, as the tree's reader answers it.

    The reader, `.pkit/agents/tool_access.py`, reads each definition's tool access
    from its text (ADR-086 point 2). Its findings come back beside: a definition it
    refuses; what an adapter which deploys agents finds of its tool access
    (`_adapter_access_findings`); and such an adapter's own findings
    (`_adapter_declarations`, point 6).
    Where there is an agent to read and the command cannot reach the reader or that
    test, they are one finding at its path (point 5). The adapters are read only where there
    is an agent to read, since it is the reader that reads their declarations, and
    only where *manifest_parses*, since the backbone manifest registers them. An
    agent whose access could not be read is left out of the answer, so no check
    reads it.
    """
    agents = [art for art in artifacts if art.kind == "agent"]
    if not agents:
        return {}, []
    adapters = agent_tool_access.agent_adapters(target_root) if manifest_parses else []
    functions = ("tool_access", "holds", "Refused")
    if adapters:
        functions += ("adapter_declaration", "declaration_path", "BadDeclaration")
    location = agent_tool_access.READER
    try:
        reader = agent_tool_access.load_reader(target_root, functions)
        location = agent_categories.MODULE
        check = agent_categories.load(target_root, _CATEGORY_CHECK) if adapters else None
    except agent_tool_access.Unreachable as exc:
        return {}, [Issue(location=location.as_posix(), diagnosis=f"{exc}.")]
    declared, issues = _adapter_declarations(reader, adapters, target_root)
    holds: dict[Path, Callable[[str], bool]] = {}
    for art in agents:
        text = art.path.read_text(encoding="utf-8")
        try:
            access = reader.tool_access(text)
        except reader.Refused as exc:
            issues.append(
                Issue(
                    location=_location(art, target_root),
                    diagnosis=f"its tool access is refused: {exc}. The deploy and the agent "
                    "runner refuse the agent until it is mended (COR-013 point 7).",
                )
            )
            continue
        holds[art.path] = functools.partial(reader.holds, access)
        if check is None:
            continue
        for adapter in declared:
            found = _adapter_access_findings(check, target_root, adapter, art, text)
            # What keeps every agent from being judged is one finding, not one for each.
            issues.extend(issue for issue in found if issue not in issues)
    return holds, issues


def _adapter_access_findings(
    check: ModuleType, target_root: Path, adapter: str, art: Artifact, text: str
) -> list[Issue]:
    """What *adapter* finds of the tool access of the agent *art*, whose text is *text*, as
    the tree's one test of a deploy's refusal answers it (ADR-124 point 2): that its
    deploy refuses the tool access; that the front matter does not read, or a module of
    the tree is missing, so the tool access is not judged; and each entry written so that
    its category is not read as one (point 3). The test judges the tool access before the
    name and the overlay, so any other cause, and what it cannot tell past it, such as an
    overlay that does not read, are for the checks that report them."""
    folder = target_root / ".pkit" / "adapters" / adapter
    location = _location(art, target_root)
    try:
        refusal = check.deploy_refusal(target_root, folder, art.path.stem, text)
    except check.AccessUntold as exc:
        why = f"no agent's tool access is judged as its deploy judges it: {exc}."
        return [Issue(location=agent_categories.MODULE.as_posix(), diagnosis=why)]
    except check.CannotTell:
        refusal = None
    said = [f"{misread}." for misread in check.misread_categories(folder, text)]
    verbs = {check.TOOL_ACCESS: "refuses", check.FRONT_MATTER: "cannot judge"}
    if refusal is not None and refusal.cause in verbs:
        said.append(
            f"the {adapter} adapter {verbs[refusal.cause]} its tool access, since {refusal.why}. "
            "Its deploy and agent runner refuse the agent until it is mended (ADR-086 point 6)."
        )
    return [Issue(location=location, diagnosis=diagnosis) for diagnosis in said]


def _adapter_declarations(
    reader: ModuleType, adapters: list[str], target_root: Path
) -> tuple[list[str], list[Issue]]:
    """Each adapter in *adapters*, which deploy agents, whose declaration of tool access
    the reader reads, at any version it knows, beside a finding for each that
    declares none, whose declaration cannot be read, that admits a withheld entry
    while its support declaration does not answer a session's agent withheld tools
    as achievable for some version (ADR-085 point 3, ADR-086 point 6), or that says
    otherwise than its support declaration how far a tool that starts an agent is held
    to the agents named (ADR-124 point 4)."""
    declared: list[str] = []
    issues: list[Issue] = []
    for adapter in adapters:
        folder = target_root / ".pkit" / "adapters" / adapter
        location = Path(reader.declaration_path(folder)).relative_to(target_root).as_posix()
        try:
            declaration = reader.adapter_declaration(folder)
        except reader.BadDeclaration as exc:
            issues.append(
                Issue(
                    location=location,
                    diagnosis=f"the {adapter} adapter deploys agents, and its declaration of tool "
                    f"access cannot be read: {exc}. So no agent is checked against what its "
                    "deploy and agent runner refuse (ADR-086 point 6).",
                )
            )
            continue
        if declaration is None:
            issues.append(
                Issue(
                    location=location,
                    diagnosis=f"the {adapter} adapter deploys agents and declares no tool access, "
                    "so no agent is checked against what its deploy and agent runner refuse "
                    "(ADR-086 point 6). An adapter the methodology ships gets its declaration "
                    "from `pkit sync`. An adapter of the project's own declares its harness's "
                    'terms here (the adapters README, "What an adapter declares as data").',
                )
            )
            continue
        declared.append(adapter)
        issues.extend(
            Issue(location=f"{location}/agent_starting_tools", diagnosis=said)
            for said in agent_start_answers.contradictions(target_root, adapter, declaration)
        )
        if declaration.withheld_admits:
            unmeasured = _unmeasured_admission(target_root, adapter)
            if unmeasured is not None:
                issues.append(Issue(location=f"{location}/withheld_admits", diagnosis=unmeasured))
    return declared, issues


def _unmeasured_admission(target_root: Path, adapter: str) -> str | None:
    """Why *adapter* may not admit a withheld entry: its support declaration does not
    answer a session's agent withheld tools as achievable for some version, or
    cannot be read. None where it answers it so."""
    requirement = agent_tool_access.SESSION_AGENT_WITHHELD
    try:
        if harness_support.answers_achievable(target_root, adapter, requirement):
            return None
        why = (
            f"its support declaration does not answer `{requirement}` as achievable for any version"
        )
    except harness_support.SupportError as exc:
        why = f"its support declaration cannot be read ({exc})"
    return (
        f"the {adapter} adapter's declaration of tool access admits a withheld entry, while "
        f"{why}. A withheld entry its harness was not measured to withhold fails open "
        "(ADR-085 point 3, ADR-086 point 6): admit none, or answer the requirement from a "
        "measurement."
    )


def _validate_definition_fields(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Each key of an agent's definition that is none of a definition's fields (ADR-086
    point 2), such as a harness's own key."""
    issues: list[Issue] = []
    for art in artifacts:
        if art.kind != "agent":
            continue
        for key in art.fields:
            if key in DEFINITION_FIELDS:
                continue
            issues.append(
                Issue(
                    location=_location(art, target_root),
                    diagnosis=f"holds `{key}`, which is none of an agent definition's fields "
                    '(the agents README, "Frontmatter schema"). The deploy copies it through '
                    "unread, a confined run refuses it, and no check reads it as the agent's "
                    "tool access.",
                )
            )
    return issues


def _validate_storyboards(
    artifacts: list[Artifact],
    target_root: Path,
    holds: Mapping[Path, Callable[[str], bool]],
    agents: Mapping[str, tuple[str, Path]],
) -> list[Issue]:
    """Validate the storyboard relationship per COR-016 (two-sided).

    Consumer side (today: agents):
    - Each declared storyboard path exists on disk.
    - The consumer body cites the path (load-bearing reference).
    - The agent's tool access gives it `Read`, so the runtime can load the file:
      its grant names `Read`, or it names no grant and does not withhold `Read`
      (ADR-085 point 2). *holds* answers it, from the tree's reader; an agent
      whose access could not be read is reported by the tool-access check.

    Storyboard side (frontmatter `consumers:`), for every storyboard in an
    agent folder — the agents area's or a capability's:
    - Frontmatter must be present and `consumers:` must be a non-empty list.
    - Each consumer entry must name an existing artifact whose `storyboards:`
      includes this storyboard's path (back-reference).
    - Storyboard files present in a consumer's folder must declare that
      consumer (orphan check).

    A declared entry and a storyboard on disk are compared by the file the
    entry resolves to, so the bare sibling form and the project-root-relative
    form name the same storyboard.
    """
    issues: list[Issue] = []
    declared_storyboards: dict[Path, list[Artifact]] = {}

    # Consumer-side checks (existing).
    for art in artifacts:
        if not art.declared.storyboards:
            continue
        loc = _location(art, target_root)
        file_text = art.path.read_text(encoding="utf-8")
        _, body = _split_frontmatter(file_text)
        holds_tool = holds.get(art.path)
        if holds_tool is not None and not holds_tool("Read"):
            issues.append(
                Issue(
                    location=loc,
                    diagnosis="declares storyboards but its tool access does not give it "
                    "`Read`: its grant leaves `Read` out, or its withheld list names it. The "
                    "runtime needs Read to load storyboards at session start.",
                )
            )
        for sb_path in sorted(art.declared.storyboards):
            candidate = _storyboard_file(art, sb_path, target_root)
            declared_storyboards.setdefault(candidate, []).append(art)
            if not candidate.is_file():
                issues.append(
                    Issue(
                        location=loc,
                        diagnosis=f"declares storyboard {sb_path!r} but the file does not exist at "
                        "that path.",
                    )
                )
                continue
            if sb_path in art.body_refs.paths:
                continue
            if sb_path in body:
                continue
            issues.append(
                Issue(
                    location=loc,
                    diagnosis=f"declares storyboard {sb_path!r} but the body does not cite it. "
                    "Load-bearing references must appear in the body so the runtime instruction is "
                    "explicit.",
                )
            )

    # Storyboard-side checks. Walk every storyboard file in an agent folder
    # and verify its `consumers:` frontmatter against the declared
    # back-references collected above.
    for storyboard_path in _walk_storyboard_files(target_root):
        rel = str(storyboard_path.relative_to(target_root))
        try:
            text = storyboard_path.read_text(encoding="utf-8")
        except OSError:
            continue
        fm, _ = _split_frontmatter(text)

        consumers = fm.get("consumers") if isinstance(fm, dict) else None
        if not consumers or not isinstance(consumers, list):
            issues.append(
                Issue(
                    location=rel,
                    diagnosis="storyboard frontmatter is missing a non-empty `consumers:` list "
                    "(per COR-016). Declare which agent(s) drive this storyboard's scenarios.",
                )
            )
            continue

        # Each consumer entry must resolve to an existing consumer artifact,
        # and that consumer must declare this storyboard back.
        consumer_artifacts_found: list[Artifact] = []
        for entry in consumers:
            if not isinstance(entry, dict):
                issues.append(
                    Issue(
                        location=rel,
                        diagnosis="storyboard frontmatter `consumers:` entry is malformed: "
                        f"{entry!r}. "
                        "Each entry must be a mapping with `kind`, `name`, and `namespace`.",
                    )
                )
                continue
            kind = entry.get("kind")
            name = entry.get("name")
            ns = entry.get("namespace")
            if kind != "agent":
                issues.append(
                    Issue(
                        location=rel,
                        diagnosis=f"storyboard declares consumer of kind {kind!r}; "
                        "only `agent` is supported today (per COR-016).",
                    )
                )
                continue
            consumer = _find_agent(artifacts, name, ns, agents)
            if consumer is None:
                issues.append(
                    Issue(
                        location=rel,
                        diagnosis=f"storyboard declares consumer agent {ns}/{name} but no such "
                        "agent exists.",
                    )
                )
                continue
            consumer_artifacts_found.append(consumer)
            if consumer not in declared_storyboards.get(storyboard_path, []):
                issues.append(
                    Issue(
                        location=rel,
                        diagnosis=f"storyboard declares consumer agent {ns}/{name}, "
                        f"but that agent's `storyboards:` does not include this path. "
                        "Mutual declaration is required (per COR-016).",
                    )
                )

        # Orphan check: this storyboard sits in a folder; if no declared
        # consumer's folder matches, surface as a placement mismatch.
        parent = storyboard_path.parent
        # Folder-form agent siblings: parent dir contains <name>.md
        folder_owner_md = parent / f"{parent.name}.md"
        if folder_owner_md.is_file():
            owner_match = any(c.path == folder_owner_md for c in consumer_artifacts_found)
            if not owner_match and consumer_artifacts_found:
                issues.append(
                    Issue(
                        location=rel,
                        diagnosis=f"storyboard sits in {parent.relative_to(target_root)}/ "
                        f"but none of its declared consumers owns that folder. "
                        "Move the storyboard to its primary consumer's folder, or update "
                        "consumers.",
                    )
                )

    # Orphan check from the other angle: storyboards on disk that NO
    # consumer's `storyboards:` declares.
    for storyboard_path in _walk_storyboard_files(target_root):
        rel = str(storyboard_path.relative_to(target_root))
        if storyboard_path not in declared_storyboards:
            issues.append(
                Issue(
                    location=rel,
                    diagnosis="storyboard file exists but no agent declares it in `storyboards:`. "
                    "Either delete the orphan, or add a `storyboards:` entry on the owning agent.",
                )
            )

    return issues


def _location(art: Artifact, target_root: Path) -> str:
    return (
        str(art.path.relative_to(target_root)) if target_root in art.path.parents else str(art.path)
    )


def _storyboard_file(art: Artifact, declared: str, target_root: Path) -> Path:
    """The file a `storyboards:` entry names.

    An entry is either project-root-relative or a bare sibling filename — the
    portable form, resolved against the agent's own directory first (#584);
    the deploy rewrites a sibling entry to the source path in the deployed
    copy. An absolute entry is taken as written.
    """
    if Path(declared).is_absolute():
        return Path(declared)
    sibling = art.path.parent / declared
    return sibling if sibling.is_file() else target_root / declared


def _walk_storyboard_files(target_root: Path) -> list[Path]:
    """All `storyboard.md` and `*.storyboard.md` files in an agent folder.

    The agents area (`.pkit/agents/`) and every capability's agents folder
    (`.pkit/capabilities/<cap>/agents/`, COR-017) — wherever an agent can own
    a storyboard.
    """
    roots = [target_root / ".pkit" / "agents"]
    caps_dir = target_root / ".pkit" / "capabilities"
    if caps_dir.is_dir():
        roots += sorted(cap / "agents" for cap in caps_dir.iterdir() if cap.is_dir())
    found: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*.md"):
            name = path.name
            if name == "storyboard.md" or name.endswith(".storyboard.md"):
                found.append(path)
    return sorted(found)


def _find_agent(
    artifacts: list[Artifact],
    name: str | None,
    namespace: str | None,
    agents: Mapping[str, tuple[str, Path]],
) -> Artifact | None:
    """The agent a storyboard's `consumers:` entry names.

    `namespace` is `core` or `project` for an agent in the agents area, or the
    capability's name for a capability's agent — capability agents load with
    `namespace="core"`, so their capability is what identifies them. An entry
    naming no namespace names the agent of its name, the definition the picker
    names in *agents* (ADR-087).
    """
    if not name:
        return None
    if namespace is None:
        winner = agents.get(name)
        if winner is None:
            return None
        return next(
            (
                art
                for art in artifacts
                if art.kind == "agent" and art.path.resolve() == winner[1].resolve()
            ),
            None,
        )
    for art in artifacts:
        if art.kind != "agent":
            continue
        if art.name != name:
            continue
        where = art.capability if art.capability is not None else art.namespace
        if where != namespace:
            continue
        return art
    return None


def _validate_capability_citations(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Every `[<cap>:<stem>]` body citation must resolve to an installed capability decision.

    Per COR-017: capability decisions live at
    `.pkit/capabilities/<cap>/decisions/<stem>.md`. A citation that
    doesn't resolve means either (a) the capability isn't installed in
    this project, or (b) the decision filename has drifted. Both surface
    here so the author can fix the cite or install the capability.
    """
    issues: list[Issue] = []
    for art in artifacts:
        loc = _location(art, target_root)
        for cap_name, dec_stem in sorted(art.body_refs.capability_citations):
            decision_file = (
                target_root / ".pkit" / "capabilities" / cap_name / "decisions" / f"{dec_stem}.md"
            )
            if decision_file.is_file():
                continue
            issues.append(
                Issue(
                    location=loc,
                    diagnosis=f"cites capability decision [{cap_name}:{dec_stem}] but no file at "
                    f".pkit/capabilities/{cap_name}/decisions/{dec_stem}.md "
                    "(capability not installed, or decision renamed?).",
                )
            )
    return issues


def _validate_rule_citations(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Every rule citation in a body resolves to a rule of an installed rule set (COR-051).

    Bare or component-qualified, a citation must name an existing rule, and a
    written component must be the one that owns the rule's set; `#<point>`
    must be an extension point the rule offers. The rule sets are read only
    when something cites one.
    """
    cited = [
        (art, citation) for art in artifacts for citation in sorted(art.body_refs.rule_citations)
    ]
    if not cited:
        return []
    discovery = rule_sets.discover_rule_sets(target_root)
    issues: list[Issue] = []
    for art, citation in cited:
        resolution = rule_sets.resolve_citation(discovery, citation)
        if resolution.resolved or _cites_loaded_set(discovery, resolution):
            continue
        issues.append(
            Issue(
                location=_location(art, target_root),
                diagnosis=f"cites rule {citation!r}, which does not resolve: {resolution.problem}.",
            )
        )
    return issues


def _cites_loaded_set(
    discovery: rule_sets.RuleSetDiscovery, resolution: rule_sets.CitationResolution
) -> bool:
    """Whether a rule citation names a loaded set's rule: that citation is judged by the
    check of operational-rule citations alone, so none is reported twice (ADR-075 point 8)."""
    reference = resolution.reference
    if reference is None:
        return False
    return any(s.loaded for s in discovery.sets_named(reference.set_name))


def _validate_address_citations(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Every role or point address token in a body is well formed and resolves to a
    role or point an installed capability declares (COR-019, COR-053).

    A malformed token is a grammar finding, worded apart from an address that
    names nothing declared, and judged on its text alone. The wiring is read only
    when a well-formed address is cited, and within one `pkit validate` run it is
    the run's one wiring.
    """
    issues: list[Issue] = []
    wiring: connections.Wiring | None = None
    for art in artifacts:
        for text in sorted(art.body_refs.addresses):
            token = f"[{text}]"
            address = parse_address(text)
            if address is None:
                diagnosis = f"cites {token!r}, which is {NOT_AN_ADDRESS}."
            else:
                if wiring is None:
                    wiring = connections.shared_wiring(target_root)
                resolution = _resolve_address(wiring, text, target_root)
                if resolution.resolved:
                    continue
                what = "role" if address.point is None else "point"
                diagnosis = f"cites {what} {token!r}, which does not resolve: {resolution.problem}."
            issues.append(Issue(location=_location(art, target_root), diagnosis=diagnosis))
    return issues


def _validate_point_citations(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Every citation of a record's point in a body names a point the record holds or
    retires (COR-058 point 1), in each form `point_citations` reads.

    Each finding is at `<file>:<line>`, a composite skill's sibling files read with
    its dispatcher, and each cited record read once.
    """
    reader = CitedPoints(target_root)
    issues: list[Issue] = []
    for art in artifacts:
        files = [art.path]
        if art.path.parent.name == art.path.stem:
            files += [p for p in sorted(art.path.parent.glob("*.md")) if p != art.path]
        for path in files:
            try:
                text = universal_newlines(path.read_bytes().decode("utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
            where = str(path.relative_to(target_root)) if target_root in path.parents else str(path)
            issues.extend(
                Issue(location=f"{where}:{unheld.citation.line}", diagnosis=unheld.message)
                for unheld in reader.unheld(point_citations(text, capability=art.capability))
            )
    return issues


# --- citations of operational rules (COR-068 point 6; ADR-075 point 8) ---------------
#
# An operational rule of a loaded set is cited by its layer and number, `core rule 19`,
# or by its id, `backbone:RS-OPS-019` or `RS-OPS-019`. The forms, with any case of the
# first letter: `core rule N`, `core.md rule N`, `rules/core.md #N` (or `#N` with no
# space), `rules/core.md N` (and `rules/core.md rule N`), a list after the plural
# (`core rules 3, 5 and 13`) and a range (`core rules 14-15`); the same with `project`
# for a project's own loaded set. After the path, the numbers stay on its line. A number
# that opens a line as a list item (`3. `) is read neither after the plural nor in a
# list. A bare `rule N` is never read, since it may name an item of any numbered list, a
# record's points among them.

# White space within a line, and white space that runs onto the next line, past a
# quote's, a comment's or a list's marker there.
_OPS_INLINE = r"[ \t]+"
_OPS_BREAK = r"[ \t]*\n[ \t]*(?:>|#|//|\*)?[ \t]*"
_OPS_GAP = rf"(?:{_OPS_INLINE}(?:\n[ \t]*(?:>|#|//|\*)?[ \t]*)?|{_OPS_BREAK})"
# Before a number of a list: white space within the line, or onto the next line where
# the number does not open that line as a list item (`3. `), which numbers the list's
# own items, not rules.
_OPS_TO_NUMBER = rf"(?:{_OPS_INLINE}|{_OPS_BREAK}(?!\d+\.(?:\s|\Z)))"
_OPS_NUMBER = r"\d+(?![\w])"
_OPS_RANGE = r"[ \t]*(?:-|\u2013|to)[ \t]*"
_OPS_JOIN = rf"(?:,{_OPS_TO_NUMBER}|,?{_OPS_GAP}(?:and|or){_OPS_TO_NUMBER}|{_OPS_RANGE})"
_OPS_LIST = rf"{_OPS_NUMBER}(?:{_OPS_JOIN}{_OPS_NUMBER})*"
# After the path, the number and the list stay on the path's line.
_OPS_INLINE_JOIN = rf"(?:,{_OPS_INLINE}|,?{_OPS_INLINE}(?:and|or){_OPS_INLINE}|{_OPS_RANGE})"
_OPS_INLINE_LIST = rf"{_OPS_NUMBER}(?:{_OPS_INLINE_JOIN}{_OPS_NUMBER})*"
OPERATIONAL_CITATION_RE = re.compile(
    rf"(?<![\w/.-])(?P<layer>[Cc]ore|[Pp]roject)(?:\.md`?)?{_OPS_GAP}"
    rf"(?:rules{_OPS_TO_NUMBER}(?P<listed>{_OPS_LIST})|rule{_OPS_GAP}(?P<one>{_OPS_NUMBER}))"
    rf"|(?<![\w-])rules/(?P<file>core|project)\.md`?"
    rf"(?:{_OPS_INLINE}(?:rules?{_OPS_INLINE})?#?|#)(?P<filed>{_OPS_INLINE_LIST})"
)
_OPS_LISTED = re.compile(r"(?P<number>\d+)(?:[ \t]*(?:-|\u2013|to)[ \t]*(?P<through>\d+))?")
_OPS_RULE_ID = re.compile(
    rf"(?<![\w:-])(?:\[?(?P<component>{rule_sets.COMPONENT_PATTERN}):)?"
    rf"(?P<rule>RS-(?P<set>{rule_sets.SET_NAME_PATTERN})-{rule_sets.RULE_NUMBER_PATTERN})"
    rf"(?![\w-])"
)
_MARKDOWN_SUFFIXES = (".md", ".markdown")
#: A path segment that holds a project's tests, which may cite a missing rule on purpose.
_TESTS_SEGMENTS = frozenset({"tests", "test"})


@dataclass(frozen=True)
class OperationalCitation:
    """A citation of one operational rule, as `operational_rule_citations` finds it.

    - `line`: the line of the text it starts on, counted from 1.
    - `text`: the citation as written, its white space folded.
    - `layer`: `core` or `project`, for a citation by layer and number; `None` for one by
      id.
    - `number`: the rule's number, for a citation by layer and number; for a range, its
      first number.
    - `through`: for a range, its last number, so a range is one citation, however
      many rules it spans; `None` otherwise.
    - `rule`: the rule's id as written, for a citation by id, with `component` written in
      front of it, if any.
    """

    line: int
    text: str
    layer: str | None = None
    number: int | None = None
    through: int | None = None
    rule: str | None = None
    component: str | None = None

    @property
    def numbers(self) -> range:
        """The numbers the citation names: its number, or its range's."""
        if self.number is None:
            return range(0)
        return range(self.number, (self.through or self.number) + 1)


def operational_rule_citations(
    text: str, *, loaded_sets: Collection[str], markdown: bool
) -> list[OperationalCitation]:
    """Every citation of an operational rule in `text`, in order.

    By layer and number, in each form above, a list giving one citation for each number
    or range it names, a range one citation for all its numbers (`through`); and by id,
    for a rule of a set named in `loaded_sets`. In Markdown, fenced code is skipped,
    every line kept where it was. Each number or range of one citation is given once.
    """
    if markdown:
        text = _without_fenced_code(text)
    found: list[tuple[int, OperationalCitation]] = []
    for match in OPERATIONAL_CITATION_RE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        written = " ".join(match.group(0).replace("\n", " ").split())
        layer = (match["layer"] or match["file"]).lower()
        listed = (
            [(int(match["one"]), None)]
            if match["one"] is not None
            else _listed(match["listed"] or match["filed"])
        )
        found.extend(
            (
                match.start(),
                OperationalCitation(line, written, layer=layer, number=number, through=through),
            )
            for number, through in dict.fromkeys(listed)
        )
    if loaded_sets:
        for match in _OPS_RULE_ID.finditer(text):
            if match["set"] not in loaded_sets:
                continue
            line = text.count("\n", 0, match.start()) + 1
            found.append(
                (
                    match.start(),
                    OperationalCitation(
                        line,
                        match.group(0).lstrip("["),
                        rule=match["rule"],
                        component=match["component"],
                    ),
                )
            )
    return [citation for _start, citation in sorted(found, key=lambda pair: pair[0])]


def _listed(listed: str) -> list[tuple[int, int | None]]:
    """What a list names, each a number with no `through`, or a range's first and last
    numbers: `3, 5 and 13`, `14-15`. A range written backwards names its two numbers."""
    named: list[tuple[int, int | None]] = []
    for match in _OPS_LISTED.finditer(listed):
        first = int(match["number"])
        last = int(match["through"]) if match["through"] else first
        if last > first:
            named.append((first, last))
        elif last == first:
            named.append((first, None))
        else:
            named.extend([(first, None), (last, None)])
    return named


def _without_fenced_code(text: str) -> str:
    """`text` with each line of fenced code blanked, every line kept where it was."""
    lines = text.split("\n")
    fence: str | None = None
    for index, line in enumerate(lines):
        opened = _FENCE.match(line)
        if opened is not None:
            marker = opened.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            lines[index] = ""
        elif fence is not None:
            lines[index] = ""
    return "\n".join(lines)


@dataclass(frozen=True)
class UnheldOperationalRule:
    """A citation of an operational rule its loaded set lacks, or holds retired."""

    path: str
    citation: OperationalCitation
    message: str


def unheld_operational_rules(target_root: Path) -> list[UnheldOperationalRule]:
    """Each citation of an operational rule that is missing, superseded or withdrawn.

    The citations are read from the text files of the working tree's one listing, but the
    project's tests (a file beneath a `tests` folder, or a `test_*.py`). Left out (COR-068
    point 6; ADR-075 point 8):

    - a synced copy, by the tree's own predicate (`is_synced_copy`), so where a set
      arrives by sync only the project's own citations of its rules are read
    - a superseded decision record, whose body stays as it was written
    - an answer file (`answer_files.is_answer_file`)
    - what the project leaves out of anchoring (`friction.exclude`, COR-050 point 7)
    - in a loaded set's own file, the ids of its own rules: the file defines them, in
      its front matter and its headings, and cites none of them

    A citation by layer and number names the first loaded set of that layer: the
    backbone's for `core`, the project's for `project`. A layer with none is not judged,
    as a project's plain file of rules is not (COR-068 point 7).
    """
    from project_kit import answer_files, decisions_validate
    from project_kit import friction_discovery as fd
    from project_kit.working_tree import working_tree

    discovery = rule_sets.discover_rule_sets(target_root)
    loaded = {s.name: s for s in discovery.rule_sets if s.loaded and s.name is not None}
    if not loaded:
        return []
    defines = {s.path: s.name for s in loaded.values()}
    by_layer: dict[str, rule_sets.RuleSet] = {}
    for rule_set in discovery.rule_sets:
        if not rule_set.loaded:
            continue
        if rule_set.component == fd.BACKBONE_COMPONENT:
            by_layer.setdefault("core", rule_set)
        elif rule_set.component is None:
            by_layer.setdefault("project", rule_set)
    settings = fd.read_friction_settings(target_root)
    superseded = _superseded_records(target_root, decisions_validate)
    tree = working_tree(target_root)
    ownership = lifecycle_ownership.load_ownership(target_root)
    found: list[UnheldOperationalRule] = []
    for rel in tree.files():
        path = PurePosixPath(rel)
        if _TESTS_SEGMENTS & set(path.parts[:-1]) or (
            path.name.startswith("test_") and path.suffix == ".py"
        ):
            continue
        if rel in superseded or answer_files.is_answer_file(rel) or settings.excluded(rel):
            continue
        try:
            raw = tree.read_file(rel)
        except OSError:
            continue
        if raw is None or b"\0" in raw or (b"rule" not in raw and b"RS-" not in raw):
            continue
        try:
            text = universal_newlines(raw.decode("utf-8"))
        except UnicodeDecodeError:
            continue
        citations = operational_rule_citations(
            text, loaded_sets=loaded.keys(), markdown=path.suffix in _MARKDOWN_SUFFIXES
        )
        if not citations:
            continue
        if ownership is not None and ownership.is_synced_copy(target_root, rel):
            continue
        own = defines.get(rel)
        for citation in citations:
            if own is not None and rule_sets.rule_set_name_of(citation.rule or "") == own:
                continue
            found.extend(
                UnheldOperationalRule(rel, citation, message)
                for message in _unheld_operational(citation, by_layer, discovery)
            )
    return found


def _superseded_records(target_root: Path, decisions_validate: Any) -> frozenset[str]:
    """The paths, relative to the root, of every superseded decision record, its status
    read from its front matter as YAML, so a quoted `"superseded"` counts too."""
    from project_kit import document_parts

    found: set[str] = set()
    for record in decisions_validate.discover_decision_records(target_root):
        try:
            text = record.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        front_matter, _body, _problem = document_parts.parse_front_matter(text)
        if front_matter is not None and front_matter.get("status") == "superseded":
            found.add(_relative_to(record.path, target_root))
    return frozenset(found)


def _unheld_operational(
    citation: OperationalCitation,
    by_layer: Mapping[str, rule_sets.RuleSet],
    discovery: rule_sets.RuleSetDiscovery,
) -> list[str]:
    """Why a citation names no rule in force, one message for each rule it names that is
    missing or retired; none when every one is in force, or it names a layer with no
    loaded set. A range that runs past the set's highest number gives one message for
    the numbers past it, naming the range, rather than one for each."""
    if citation.layer is None:
        reference = rule_sets.RuleReference(rule=citation.rule or "", component=citation.component)
        rule_set, rule, problem = rule_sets.locate_rule(discovery, reference)
        if problem is not None or rule_set is None or rule is None:
            return [
                f"{citation.text!r} cites a rule that does not resolve: {problem} "
                f"(COR-068 point 6)."
            ]
        retired = _retired_operational(citation, citation.text, rule_set, rule)
        return [retired] if retired is not None else []
    rule_set = by_layer.get(citation.layer)
    if rule_set is None or rule_set.name is None or citation.number is None:
        return []
    highest = max((_rule_number(r.id) for r in rule_set.rules), default=0)
    messages: list[str] = []
    past = [number for number in citation.numbers if number > highest]
    for number in citation.numbers:
        if number > highest and citation.through is not None:
            continue
        rule_id = f"RS-{rule_set.name}-{number:03d}"
        cited = f"{citation.layer} rule {number}"
        rule = rule_set.rule(rule_id)
        if rule is None:
            messages.append(
                f"{citation.text!r} cites {cited}, which {rule_set.citation} "
                f"({rule_set.path}) does not hold: a citation by layer and number names the "
                f"rule of that id, {rule_set.cite(rule_id)} (COR-068 point 6)."
            )
            continue
        retired = _retired_operational(citation, cited, rule_set, rule)
        if retired is not None:
            messages.append(retired)
    if past and citation.through is not None:
        messages.append(
            f"{citation.text!r} cites {citation.layer} rules {past[0]} to {past[-1]}, past "
            f"the highest rule {rule_set.citation} ({rule_set.path}) holds, "
            f"{citation.layer} rule {highest}: a citation by layer and number names the "
            f"rule of that id (COR-068 point 6)."
        )
    return messages


def _rule_number(rule_id: str) -> int:
    """A rule's number, without its leading zeros: `RS-OPS-019` is 19."""
    return int(rule_id.rsplit("-", 1)[1])


def _retired_operational(
    citation: OperationalCitation,
    cited: str,
    rule_set: rule_sets.RuleSet,
    rule: rule_sets.Rule,
) -> str | None:
    """Why a cited rule binds nothing, or None when it is in force."""
    if not rule.is_retired:
        return None
    successor = rule.successor
    instead = f"; its successor is {rule_set.cite(successor.rule)}" if successor else ""
    return (
        f"{citation.text!r} cites {cited}, {rule_set.cite(rule.id)}, which is {rule.status}"
        f"{instead}, so it binds nothing (COR-068 point 6)."
    )


def _validate_operational_citations(target_root: Path) -> list[Issue]:
    """Each citation of a missing or retired operational rule, at `<file>:<line>`
    (`unheld_operational_rules`). Read from prose, so a warning (ADR-075 point 8)."""
    return [
        Issue(location=f"{unheld.path}:{unheld.citation.line}", diagnosis=unheld.message)
        for unheld in unheld_operational_rules(target_root)
    ]


def _validate_same_tier_collisions(providers: list[Provider]) -> list[Issue]:
    """Each hook whose winning tier holds two providers, which bind neither rather than
    one picked (COR-013 point 4). A provider at a higher tier binds the hook, so a
    collision below it is settled and no finding (`winning_providers`)."""
    issues: list[Issue] = []
    for hook in sorted({p.hook for p in providers}):
        winners = winning_providers(providers, hook)
        if len(winners) > 1:
            issues.append(Issue(location=f"hooks/{hook}", diagnosis=collision_diagnosis(winners)))
    return issues


def _validate_composes(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Every `composes:` entry in a composite skill's frontmatter must exist on disk.

    Per COR-020, a composite skill declares each of its supporting files
    (sub-procedure markdown, scripts, templates, reference docs) in the
    dispatcher's `composes:` list. The paths are relative to the skill's
    folder. The validator confirms each listed file exists; missing
    entries usually indicate a recent refactor that left a stale entry,
    or a typo introduced at authoring time.

    Composes is structural inventory, not bidirectional-checked: a script
    listed in composes need not be cited in body prose.
    """
    issues: list[Issue] = []
    for art in artifacts:
        if not art.declared.composes:
            continue
        # Composes paths are relative to the skill's folder. The folder
        # is the canonical file's parent; for flat-form artifacts (no
        # folder), composes wouldn't make sense — flag the misuse.
        if art.path.parent.name != art.path.stem:
            issues.append(
                Issue(
                    location=_location(art, target_root),
                    diagnosis=f"declares `composes:` but {art.kind} is flat-form; "
                    f"composes only applies to folder-form composite skills "
                    f"(per COR-020). Migrate to folder layout per COR-015.",
                )
            )
            continue
        folder = art.path.parent
        for rel_path in sorted(art.declared.composes):
            sibling = folder / rel_path
            if sibling.exists():
                continue
            issues.append(
                Issue(
                    location=_location(art, target_root),
                    diagnosis=f"composes entry {rel_path!r} not found at "
                    f"{folder.relative_to(target_root)}/{rel_path}",
                )
            )
    return issues


def _validate_agent_policy(
    artifacts: list[Artifact],
    target_root: Path,
    overlay: agents_overlay.OverlayValues | None,
) -> list[Issue]:
    """Every model and effort an agent's front matter declares, or the overlay
    sets for one, is a value the harness accepts (#1047).

    The deploy never writes a refused value — the agent inherits and the deploy
    warns — so a finding here is the durable report of a setting that has no
    effect. Absent, bare and `inherit` are all fine: they are the default.
    """
    issues: list[Issue] = []
    for art in artifacts:
        if art.kind != "agent":
            continue
        for key, value in art.policy.items():
            problem = agent_policy.value_problem(key, value)
            if problem is not None:
                issues.append(Issue(location=_location(art, target_root), diagnosis=f"{problem}."))
    if overlay is None:
        return issues  # the overlay does not read: its own finding says so
    for agent, block in sorted(overlay.policy.items()):
        for key, value in block.items():
            if value is None:
                continue
            problem = agent_policy.value_problem(key, value)
            if problem is not None:
                issues.append(
                    Issue(
                        location=str(agents_overlay.OVERLAY_PATH),
                        diagnosis=f"`overrides.{agent}.{key}`: {problem}.",
                    )
                )
    return issues


def _picked(artifacts: list[Artifact], target_root: Path) -> tuple[Any | None, list[Issue]]:
    """The picker's answer for the tree, or None and the error that it cannot be
    reached, at the picker's own path (ADR-087 point 5).

    Asked only where some place ships an agent, as the reader of tool access is
    loaded only where it has a definition to read: a tree with none has no name
    to pick, and None stands for its empty answer.
    """
    if not any(art.kind == "agent" for art in artifacts):
        return None, []
    try:
        return agent_definitions.answer(target_root), []
    except agent_definitions.Unreachable as exc:
        location = (Path(".pkit") / agent_definitions.PICKER).as_posix()
        return None, [Issue(location=location, diagnosis=f"{exc.message}.")]


def _validate_agent_definitions(picked: Any, target_root: Path) -> list[Issue]:
    """Each name whose agent has no one text, from the picker's answer alone
    (ADR-087 point 3).

    A name whose winning place holds both layouts is refused by the deploy and
    the runner, and no other definition stands in. A name the picker cannot tell
    is one the deploy changes nothing for, until the record it names is mended.
    Each is reported at the first of the name's definitions.
    """
    issues: list[Issue] = []
    for name, pick in sorted(picked.picks.items()):
        why = pick.refused or pick.untold
        if why is None:
            continue
        first = pick.definitions[0].files[0]
        issues.append(
            Issue(
                location=_relative(first, target_root),
                diagnosis=f"agent {name!r}: {why}.",
            )
        )
    return issues


def _validate_agent_choices(picked: Any) -> list[Issue]:
    """Each collision between capabilities no choice settles, and each choice that
    decides nothing, at the backbone manifest where a choice is recorded
    (ADR-087 point 3, COR-017)."""
    issues: list[Issue] = []
    for collision in picked.collisions:
        others = ", ".join(collision.capabilities)
        issues.append(
            Issue(
                location=MANIFEST,
                diagnosis=(
                    f"agent {collision.name!r} is shipped by capabilities {others}, and no "
                    f"choice of the project's settles which is the agent: capability "
                    f"{collision.winner}'s is, the first by name (COR-017). Record a choice "
                    f"with `pkit agents choose {collision.name} <capability>`."
                ),
            )
        )
    for idle in picked.idle_choices:
        issues.append(
            Issue(
                location=MANIFEST,
                diagnosis=(
                    f"the project's choice of capability {idle.capability} for agent "
                    f"{idle.name!r} decides nothing: {idle.why} (COR-017). Record another "
                    f"with `pkit agents choose`, or remove the entry under `agent_choices`."
                ),
            )
        )
    return issues


def _validate_agent_names(artifacts: list[Artifact], target_root: Path) -> list[Issue]:
    """Each agent's definition whose front matter gives another name than its
    file's: the deploy and the runner refuse it (COR-013 point 8)."""
    return [
        Issue(
            location=_relative(art.path, target_root),
            diagnosis=(
                f"its front matter names the agent {art.named!r}, not {art.name!r}, the name "
                f"of its file (COR-013 point 8): write `name: {art.name}`, or rename the file "
                "to the name it gives."
            ),
        )
        for art in artifacts
        if art.kind == "agent" and art.named is not None and art.named != art.name
    ]


def _relative(path: Path, target_root: Path) -> str:
    """*path* relative to *target_root* where it lies there, else as it is."""
    try:
        return path.relative_to(target_root).as_posix()
    except ValueError:
        return path.as_posix()


def _validate_unknown_overrides(target_root: Path) -> list[Issue]:
    """Each entry under the overlay's `overrides:` that the deploy ignores, at
    `overlay.yaml` and naming its key (#2468).

    A block for an agent no source ships, or a category its definition does not
    reference, changes no deployed agent, so a typo in either would pass with no
    sign (`agents_overlay.unknown_overrides`). The agent deploys as if the entry
    were absent, so a warning.
    """
    return [
        Issue(
            location=str(agents_overlay.OVERLAY_PATH),
            diagnosis=f"`{unknown.key}` is ignored: {unknown.reason}. "
            f"Correct the name, or remove the entry.",
        )
        for unknown in agents_overlay.unknown_overrides(target_root)
    ]


def _validate_undeclared_categories(target_root: Path) -> list[Issue]:
    """Each dotted category of the overlay no installed capability declares, at
    `overlay.yaml` and naming its key (ADR-088 point 1). A dotted name is a
    capability's alone, so nothing deploys from it: a warning."""
    return [
        Issue(
            location=str(agents_overlay.OVERLAY_PATH),
            diagnosis=f"`{found.key}` names <{found.category}>, a capability's category that no "
            "installed capability declares. Remove it, or install the capability that declares "
            "it.",
        )
        for found in agents_overlay.undeclared_capability_categories(target_root)
    ]


def _validate_agent_reach(target_root: Path, reported: Collection[str]) -> list[Issue]:
    """Where a grant that starts agents, the overlay's choice, the agent point and a
    deployed copy disagree (COR-079 point 9), in the words `pkit agents` uses
    (`agent_grant_report`). Where that cannot be told, one finding says so, unless the
    check of tool access did, at a location among *reported*."""
    try:
        found = agent_grant_report.findings(target_root)
    except agent_grants.Untold as exc:
        modules = [agent_categories.MODULE.as_posix(), agent_tool_access.READER.as_posix()]
        if any(module in reported for module in modules):
            return []
        why = f"which agents a grant reaches cannot be told: {exc}."
        return [Issue(modules[0], why, AGENT_REACH)]
    return [
        Issue(each.location, each.message, AGENT_CATEGORY if each.error else AGENT_REACH)
        for each in found
    ]


def _is_pattern_path(entry: str, placeholder: Callable[[object], str | None]) -> bool:
    """Whether a `reads.patterns` entry is a path: no `<category>` placeholder, as
    *placeholder* tests it, and holding a `/` or a `.`, such as `docs/` or
    `CLAUDE.md`.

    The deploy resolves a placeholder through the overlay and writes any other entry
    as it stands, so a path still names something on disk in the deployed copy.
    """
    return placeholder(entry) is None and any(mark in entry for mark in "/.")


def _validate_reads_patterns(
    artifacts: list[Artifact],
    target_root: Path,
    placeholder: Callable[[object], str | None],
) -> list[Issue]:
    """Every `reads.patterns` entry of an agent is a `<category>` placeholder or a
    path (#2481).

    The agents README writes each category there as its placeholder, the form the
    deploy resolves. A bare category name, such as `architecture-docs`, deploys as
    written: the deployed copy carries the name, never the category's paths. A skill
    is left out, since the adapter deploys a skill's text unchanged and its
    `reads.patterns` is not filled (the skills README).
    """
    issues: list[Issue] = []
    for art in artifacts:
        if art.kind != "agent":
            continue
        for entry in sorted(art.declared.reads_patterns):
            if placeholder(entry) is None and not _is_pattern_path(entry, placeholder):
                issues.append(
                    Issue(
                        location=_location(art, target_root),
                        diagnosis=f"`reads.patterns` entry {entry!r} is neither a "
                        f"`<category>` placeholder nor a path, so the deploy does not "
                        f"resolve it. Write it `<{entry.strip('<>')}>`.",
                    )
                )
    return issues
