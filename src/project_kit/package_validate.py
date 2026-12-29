"""Package metadata validation — one `package.yaml` against the package schema,
plus the repository checks the schema cannot express.

Every installed component's `package.yaml` validates against one shared
backbone file schema, `.pkit/schemas/backbone/package.schema.json` (ADR-056):
the fields the shipped package files use today plus the blocks the newer
records add — `connections` (COR-053 point 3), `docs.locations` (COR-049 point
4), `friction.places` / `friction.held` / `friction.surface` (COR-050 points 1
and 8). Three passes, in order, each producing findings located by JSON
Pointer:

1. **Shape** — the JSON Schema pass. Known keys are strictly typed, and the
   schema closes every object it declares (`additionalProperties: false`),
   so an unknown key is refused here too: `backbone_schemas.expand_schema_error`
   turns the refusal into one ERROR per key, located at the key and carrying
   the nearest known key, through the one renderer of the class
   (`render_unknown_key`, ADR-056 point 4). Every violation is an ERROR.
2. **Unknown keys under an open schema** — a tree whose package schema
   predates the strict flip leaves `additionalProperties` open, and its schema
   is the one applied (ADR-056 point 1). This pass walks the instance
   alongside the schema and reports each key that no `properties` entry names
   where the schema leaves the object open, as a WARNING through the same
   renderer; under the strict schema it finds nothing. The decision is the
   lifecycle README's ("Validation: the package schema").
3. **Repository checks** — what needs the tree, not just the file: the
   component's name matches its directory, versions and ranges parse, every
   command script exists, a declared point sits under a provided role, an
   accepted data point's companion schema exists under `schemas/`, every
   filler / emitter / subscriber command exists in `commands:`, every filler
   command, every validator's command and every anchor kind's resolver
   (`friction.kinds`, COR-050 point 2) exists there and declares the query
   contract (`query-contract: true`; COR-052 point 6, ADR-057 point 3 and
   ADR-058), an anchor kind the backbone resolves itself is refused, as is
   one an adapter registers — the registry reads capabilities alone — a
   command that declares what it reads beyond the working tree (`reads`, the
   same point) declares the query contract too — its values are the schema's
   to check — a write category a capability declares is named
   `<capability>.<word>`, its owner is an agent the capability ships whose
   `owns` names it and no other agent of the capability's does, and its default
   query declares the query contract and no `reads`, while an adapter declares
   none (ADR-088 point 1) — an agent point says what COR-079 point 1 has one say,
   and its default is a candidate (`agent_points.package_problems`) — a
   contribution names `command` or `value` but not both, documentation locations are
   relative sub-paths, friction places lie inside a declared location or the
   project and held folders inside a declared location, the target of each
   derived link a place declares compiles as a regular expression (COR-050
   point 5), an offered process
   point names a definition of the component whose
   `interface.version`, where it declares one, equals the point's
   `schema_version` (COR-053 point 5), and the generated `depends-on` list says
   what the component's process definitions generate
   (`process_dependencies.staleness`, COR-053 point 4) — a stale copy names
   `pkit capabilities refresh <name>` as the fix. All ERRORs but one WARNING:
   a `runtime_ignore` entry that declares the process journals, whose ignore
   line the backbone owns (`process_journal.claims_journals`) — the mark of a
   component older than the backbone it runs on — while the project commits
   its journals, when the `.pkit/.gitignore` render drops the entry
   (`JournalSettings.drops_claim`). Its fix follows where the package comes
   from (`Provenance`): the project drops the entry from its own file, upgrades
   a synced copy's component together with the backbone, and moves an
   externally sourced one's pin.

Four checks across packages are this pass's, over the installed components
only. An `aliases` entry another name shadows — a backbone command, another
capability's name, or the same alias a capability earlier in the manifest
declares — is a WARNING at the entry, read from the table the dispatcher binds
(`dispatcher.installed_alias_table`), so the finding and `pkit <alias>` never
disagree. The alias is a shorthand; the capability's own name still reaches it.
A capability that surfaces a namespace under a name a backbone command holds
is an ERROR at its `component.name`, read from the capabilities the dispatcher
builds groups for (`dispatcher.shadowed_capability_names`) against its own
commands, read when asked: `pkit <capability> …` never reaches it, and the
backbone's commands grow with its releases, so an upgrade can take a name that
was free — which is why `pkit new capability` refuses such a name and install
and register do not. One that declares no `commands:` block surfaces no
namespace and is not reported. And a folder of held documents that oversteps
its bounds (COR-050 point 1) — equal to or enclosing a documentation root or
any declaration's place, its own component's included, sharing files with
another component's held folder or a rule-set folder, or equal to, enclosing
or within another of its own held folders — is an ERROR at its `friction.held`
entry, read from friction discovery's one judgment of it
(`friction_discovery.held_folders`), which also leaves it holding nothing:
every held file has one holder, and no declaration empties another's. And an
anchor kind two or more installed capabilities register (COR-050 point 2) is
an ERROR at each one's `friction.kinds` entry, read from the one anchor-kind
registry (`friction_discovery.registered_anchor_kinds`), which refuses the
kind for every registrant: no registration wins.

Two checks of the registry are this pass's too. A component registered under a
name the lifecycle reserves for its kind is an ERROR at its `component.name`,
giving the refusal's reason and the rename that lasts — one registered before
its name was reserved stays registered until it is renamed. A capability's
reserved names (`capabilities.RESERVED_CAPABILITY_NAMES`) are the ones
`pkit new capability`, `capabilities install` and `capabilities register`
refuse, and the rename follows where the package comes from; an adapter's
(`scaffolds.RESERVED_ADAPTER_NAMES`) are the ones `pkit new adapter` and
`pkit init` refuse. And an adapter and a capability registered under one name
are an ERROR at each one's `component.name`, giving the reason those verbs
refuse the second of the two with (`capabilities.SHARED_NAME_REASON`) and the
rename of the one it is at — renaming either clears both; a pair registered
before the refusal stays registered until one is renamed.

The other checks across packages — roles and their providers, counterparts
against point versions, mandatory marks and cycles, fingerprints, the version
relations — are the wiring resolver's (`connections`, COR-053 point 7).
`check_wiring` hands the pass the resolved `Wiring`, whose errors join the
issue list and which `pkit validate` shows under its "connections" and
"versions" headings; `resolve_active_roles` answers which qualified roles have
an active provider.

Two callers: `pkit validate` runs `validate_installed_packages` over every
component the backbone manifest registers (the "packages" pass), and the
install-time self-consistency check of an incubated capability
(`capabilities.validate_capability_self_consistency`) runs `validate_package`
on the one capability it is about to activate. Same code, same messages.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, Any, cast

from jsonschema import Draft202012Validator
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from ruamel.yaml import YAML

from project_kit import (
    agent_overlay_values,
    agent_points,
    lifecycle_ownership,
    process_dependencies,
    process_journal,
    validators,
    write_categories,
)
from project_kit.backbone_schemas import (
    BackboneSchemaMissing,
    expand_schema_error,
    load_backbone_schema,
    render_unknown_key,
)
from project_kit.capabilities import RESERVED_CAPABILITY_NAMES, SHARED_NAME_REASON
from project_kit.command_runner import command_leaves, resolve_command
from project_kit.dispatcher import (
    ALIASES_KEY,
    ShadowedAlias,
    ShadowKind,
    installed_alias_table,
    shadowed_capability_names,
    static_command_names,
)
from project_kit.manifest import (
    ORIGIN_EXTERNALLY_SOURCED,
    ORIGIN_KIT_SHIPPED,
    ComponentRegistryEntry,
    read_backbone_manifest,
)
from project_kit.scaffolds import RESERVED_ADAPTER_NAMES
from project_kit.validators import (
    COMMAND_KEY,
    NETWORKED_DECLARED,
    QUERY_CONTRACT_KEY,
    QUERY_CONTRACT_NETWORKED,
    READS_KEY,
    VALIDATORS_KEY,
    Contract,
    query_contract,
)

if TYPE_CHECKING:
    from types import ModuleType

    from project_kit.connections import Wiring

# The kind under which the schema is read from the tree (`load_backbone_schema`).
SCHEMA_KIND = "package"

# Where a component of each kind lives in a project tree, relative to `.pkit/`.
_COMPONENT_DIRS = {"capability": "capabilities", "adapter": "adapters"}

# The separator of a qualified role, and of the point inside an address
# `<publisher>::<role>:<point>` (COR-053 points 1 and 2).
ROLE_QUALIFIER = "::"
POINT_SEPARATOR = ":"

# The key by which an accepted data point whose entries name commands accepts
# commands that read over the network, and the one inside it that says whether
# the point's answer backs a gate a person's decision passes (ADR-122 point 2).
NETWORKED_KEY = "networked"
PERSON_DECISION_KEY = "person-decision"

_yaml = YAML(typ="safe")

# The journal settings a package is judged under when the caller has no project's
# in hand: the defaults, under which the render drops no entry, so none is warned.
_DEFAULT_JOURNAL = process_journal.JournalSettings()


class Severity(Enum):
    """Whether a finding fails the check. Warnings never do; their three sources
    are an unknown key under a schema that leaves its object open (pass 2), a
    `runtime_ignore` entry declaring the process journals the project commits
    (pass 3), and an installed capability's alias another name shadows
    (`shadowed_alias_message`). Reports never do either: they are the type
    findings on a capability's places that artefact discovery names this pass
    to report (`_type_findings`)."""

    ERROR = "error"
    WARNING = "warning"
    REPORT = "report"


class Provenance(Enum):
    """Where a package file in the tree comes from, which decides how a finding in
    it is fixed: the project edits its own file, but an edit to a copy is undone
    by the next sync, so a copy is fixed at its source (`package_provenance`)."""

    OWN = "own"  # the project's: an incubated capability, or the methodology's source
    SYNCED = "synced"  # a copy a sync makes from the methodology's source (kit-shipped)
    PINNED = "pinned"  # restored to its pin on every sync (externally sourced, COR-041)


@dataclass(frozen=True)
class PackageFinding:
    """One finding on a package file, located by JSON Pointer from the document root."""

    path: str  # e.g. "/component/version", "/commands/validate/script"; "" for the root
    severity: Severity
    message: str


@dataclass(frozen=True)
class PackageReport:
    """Outcome of validating one package file."""

    file: Path
    findings: tuple[PackageFinding, ...]

    @property
    def errors(self) -> tuple[PackageFinding, ...]:
        return tuple(f for f in self.findings if f.severity is Severity.ERROR)

    @property
    def warnings(self) -> tuple[PackageFinding, ...]:
        return tuple(f for f in self.findings if f.severity is Severity.WARNING)

    @property
    def is_clean(self) -> bool:
        """No errors. Warnings do not make a package unclean."""
        return not self.errors


# --- the wiring resolver (COR-053 point 7) -------------------------------


def resolve_active_roles(target_root: Path) -> frozenset[str]:
    """The qualified roles with one active provider in this project: one installed
    provider, or the one the provider-selection key names (COR-053 point 1)."""
    from project_kit import connections  # the resolver imports this module's types

    return connections.resolve_wiring(target_root).active_roles()


def check_wiring(target_root: Path) -> Wiring:
    """The cross-package checks, as the resolved wiring: role conflicts, counterpart
    version compatibility, unmet mandatory marks and cycles, fingerprint
    disagreements, version relations (COR-053 points 1, 5 and 6; COR-030). Its
    findings are located in the package files (or the configuration file, when
    the fix is a selection entry)."""
    from project_kit import connections

    return connections.resolve_wiring(target_root)


# --- one package file --------------------------------------------------


def validate_package_file(
    path: Path,
    schema: Mapping[str, Any] | None,
    *,
    component_dir: Path | None = None,
    expected_name: str | None = None,
    provenance: Provenance = Provenance.OWN,
    journal: process_journal.JournalSettings = _DEFAULT_JOURNAL,
) -> PackageReport:
    """Read and validate one package file. See `validate_package` for the passes.

    A file that does not parse as a YAML mapping is one error at the root.
    """
    try:
        raw = _yaml.load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # ruamel raises its own hierarchy; the message is what matters
        return PackageReport(
            file=path,
            findings=(PackageFinding("", Severity.ERROR, f"not valid YAML: {exc}"),),
        )
    if not isinstance(raw, Mapping):
        return PackageReport(
            file=path,
            findings=(
                PackageFinding(
                    "", Severity.ERROR, f"expected a mapping at the top level, got {_kind(raw)}."
                ),
            ),
        )
    findings = validate_package(
        raw,
        schema,
        component_dir=component_dir if component_dir is not None else path.parent,
        expected_name=expected_name,
        provenance=provenance,
        journal=journal,
    )
    return PackageReport(file=path, findings=tuple(findings))


def validate_package(
    raw: Mapping[Any, Any],
    schema: Mapping[str, Any] | None,
    *,
    component_dir: Path,
    expected_name: str | None = None,
    provenance: Provenance = Provenance.OWN,
    journal: process_journal.JournalSettings = _DEFAULT_JOURNAL,
) -> list[PackageFinding]:
    """Validate a parsed package mapping: shape (unknown keys included), unknown
    keys under an open schema, repository checks.

    `schema` is the loaded package schema (`load_backbone_schema(root,
    "package")`), or None when the tree ships none — then only the repository
    checks run, which cover every check the install-time check ran before the
    schema existed, and more (ADR-056 point 1: never validate against a shape
    the tree never shipped). `component_dir` is the component's root, where
    `scripts` and `schemas/` are resolved; `expected_name` is the directory
    name the component must match, when the caller knows it; `provenance` is
    where the file comes from (`package_provenance`), which decides the fix a
    finding names — the project's own file unless the caller knows otherwise;
    `journal` is the project's journal settings, which decide whether an entry
    declaring the process journals is warned — the defaults, never, unless the
    caller has the project's (`validate_installed_packages`).

    One location is reported by one pass: a later pass never adds a finding
    where an earlier one already stands (a key whose type the shape pass
    rejected is not also warned about or re-checked). Within a pass every
    finding is kept — two missing required keys are two errors at one location.
    """
    findings: list[PackageFinding] = []
    if schema is not None:
        schema_id = schema.get("$id", "package.schema.json")
        registry = Registry().with_resource(
            uri=schema_id,
            resource=Resource.from_contents(schema, default_specification=DRAFT202012),
        )
        validator = Draft202012Validator(schema, registry=registry)
        _add_pass(
            findings,
            (
                PackageFinding(_pointer(path), Severity.ERROR, message)
                for path, message in sorted(
                    (
                        expanded
                        for error in validator.iter_errors(raw)
                        for expanded in expand_schema_error(error)
                    ),
                    key=lambda expanded: _sort_key(expanded[0]),
                )
            ),
        )
        walker = _UnknownKeyWalker(validator)
        _add_pass(findings, walker.walk(raw, schema, registry.resolver(base_uri=schema_id), ""))
    _add_pass(
        findings, _repository_findings(raw, component_dir, expected_name, provenance, journal)
    )
    return findings


def _add_pass(findings: list[PackageFinding], new: Iterable[PackageFinding]) -> None:
    """Append one pass's findings, skipping every location an earlier pass reported."""
    located = {f.path for f in findings}
    findings.extend(f for f in new if f.path not in located)


# --- pass 2: unknown keys under an open schema ------------------------


class _UnknownKeyWalker:
    """Walk an instance alongside its schema; warn on each key no `properties` entry
    names where the schema leaves the object open.

    Only the keywords the package schema uses are followed: `$ref`, `allOf`,
    `if`/`then`/`else`, `properties`, `additionalProperties`, `items`. An
    object whose schema declares no `properties` (a map keyed by point
    address, say) has no known set to judge against and yields nothing; an
    object whose `additionalProperties` is itself a schema has its extra keys
    validated by that schema, not judged here; `additionalProperties: false`
    — every object of the strict schema — is the shape pass's business, so
    under that schema the walk yields nothing. The shape pass's validator is
    kept so an `if` condition is evaluated through it, against the resolver in
    hand — a `$ref` inside an `if` resolves from the same base as everywhere
    else, not from the condition treated as a root.
    """

    def __init__(self, validator: Draft202012Validator) -> None:
        self.validator = validator

    def walk(self, instance: Any, schema: Any, resolver: Any, pointer: str) -> list[PackageFinding]:
        if not isinstance(schema, Mapping):
            return []
        findings: list[PackageFinding] = []

        if "$ref" in schema:
            resolved = resolver.lookup(schema["$ref"])
            findings.extend(self.walk(instance, resolved.contents, resolved.resolver, pointer))
        for sub in schema.get("allOf", ()):
            findings.extend(self.walk(instance, sub, resolver, pointer))
        if "if" in schema:
            holds = not any(self.validator.descend(instance, schema["if"], resolver=resolver))
            branch = "then" if holds else "else"
            if branch in schema:
                findings.extend(self.walk(instance, schema[branch], resolver, pointer))

        if isinstance(instance, Mapping):
            properties = schema.get("properties")
            additional = schema.get("additionalProperties", True)
            for key, value in instance.items():
                child = f"{pointer}/{_token(key)}"
                if properties is not None and key in properties:
                    findings.extend(self.walk(value, properties[key], resolver, child))
                elif isinstance(additional, Mapping):
                    findings.extend(self.walk(value, additional, resolver, child))
                elif additional is True and properties:
                    findings.append(
                        PackageFinding(
                            child,
                            Severity.WARNING,
                            render_unknown_key(str(key), (str(k) for k in properties)),
                        )
                    )
        elif isinstance(instance, list) and isinstance(schema.get("items"), Mapping):
            for index, item in enumerate(instance):
                findings.extend(self.walk(item, schema["items"], resolver, f"{pointer}/{index}"))
        return findings


# --- pass 3: repository checks ----------------------------------------


def _repository_findings(
    raw: Mapping[Any, Any],
    component_dir: Path,
    expected_name: str | None,
    provenance: Provenance,
    journal: process_journal.JournalSettings,
) -> list[PackageFinding]:
    """The checks that need the tree or a parser the schema lacks.

    Each check reads its own slice defensively — a slice the shape pass
    already rejected is skipped (and `validate_package` drops what a later pass
    reports at a location an earlier one did). Without a schema this pass is
    the whole check, so it also refuses what the schema would have: a missing
    or empty `component.version`.
    """
    findings: list[PackageFinding] = []
    _error = _error_appender(findings)

    component = raw.get("component")
    if isinstance(component, Mapping):
        name = component.get("name")
        if expected_name is not None and isinstance(name, str) and name != expected_name:
            _error(
                "/component/name",
                f"package.yaml component.name {name!r} does not match the "
                f"capability directory name {expected_name!r}.",
            )
        version = component.get("version")
        if version is None or version == "":
            # An absent key is located at its parent — the pointer that exists,
            # and where the shape pass locates a `required` failure.
            _error(
                "/component" if version is None else "/component/version",
                "package.yaml is missing component.version.",
            )
        elif isinstance(version, str):
            try:
                Version(version)
            except InvalidVersion:
                _error(
                    "/component/version",
                    f"package.yaml component.version {version!r} is not a "
                    "valid version (it gates dependency edges).",
                )

    requires_backbone = raw.get("requires_backbone")
    if isinstance(requires_backbone, str) and requires_backbone:
        try:
            SpecifierSet(requires_backbone)
        except InvalidSpecifier:
            _error(
                "/requires_backbone",
                f"requires_backbone {requires_backbone!r} is not a valid version specifier.",
            )

    dependencies = raw.get("requires_capabilities")
    if isinstance(dependencies, list):
        for index, dep in enumerate(dependencies):
            if not isinstance(dep, Mapping):
                continue
            dep_range = dep.get("version")
            if isinstance(dep_range, str) and dep_range:
                try:
                    SpecifierSet(dep_range)
                except InvalidSpecifier:
                    _error(
                        f"/requires_capabilities/{index}/version",
                        f"requires_capabilities entry for {dep.get('name')!r} has an invalid "
                        f"version range {dep_range!r}.",
                    )

    for key in ("footprint", "runtime_ignore"):
        values = raw.get(key)
        if isinstance(values, list):
            for index, value in enumerate(values):
                where = f"/{key}/{index}"
                if key == "runtime_ignore" and isinstance(value, Mapping):
                    value, where = (
                        cast("Mapping[str, Any]", value).get("pattern"),
                        where + "/pattern",
                    )
                _check_relative(findings, where, value, "a repository-relative path")

    # The host that reaches the capabilities' rules index lies inside the project's root
    # (ADR-076 point 4).
    loaded_rules: Any = raw.get("loaded_rules")
    if isinstance(loaded_rules, Mapping):
        host: Any = cast("Mapping[str, Any]", loaded_rules).get("host")
        if host is not None:
            _check_relative(findings, "/loaded_rules/host", host, "a repository-relative path")

    for index, entry in enumerate(_items(raw.get("runtime_ignore"))):
        pattern = (
            cast("Mapping[str, Any]", entry).get("pattern") if isinstance(entry, Mapping) else entry
        )
        if isinstance(pattern, str) and journal.drops_claim(pattern):
            findings.append(
                PackageFinding(
                    f"/runtime_ignore/{index}",
                    Severity.WARNING,
                    journal_claim_message(pattern, provenance),
                )
            )

    commands = raw.get("commands")
    leaves: Mapping[tuple[str, ...], Mapping[Any, Any]] = (
        command_leaves(commands) if isinstance(commands, Mapping) else {}
    )
    for tokens, leaf in leaves.items():
        script = leaf.get("script")
        path = "/commands/" + "/".join(_token(t) for t in tokens) + "/script"
        relative = _check_relative(findings, path, script, "a path relative to the component root")
        if relative and not (component_dir / str(script)).is_file():
            _error(
                path,
                f"command {' '.join(tokens)!r} names script {script!r}, which does not "
                f"exist under {component_dir.name}/.",
            )
        if READS_KEY in leaf and query_contract(leaf) is Contract.NETWORKED:
            _error(
                path.removesuffix("/script") + f"/{READS_KEY}",
                f"command {' '.join(tokens)!r} declares `{READS_KEY}` beside the declaration's "
                f"networked value (`{QUERY_CONTRACT_KEY}: {QUERY_CONTRACT_NETWORKED}`): "
                f"`{READS_KEY}` says what a data point's command filler reads beyond the "
                f"working tree, and a filler carries the offline value (ADR-122 point 1).",
            )
        elif READS_KEY in leaf and leaf.get(QUERY_CONTRACT_KEY) is not True:
            _error(
                path.removesuffix("/script") + f"/{READS_KEY}",
                f"command {' '.join(tokens)!r} declares `{READS_KEY}` without the query "
                f"contract (`{QUERY_CONTRACT_KEY}: true`): `{READS_KEY}` says what a data "
                f"point's command filler reads beyond the working tree, and a filler is a "
                f"query (COR-052 point 6).",
            )

    registered = raw.get(VALIDATORS_KEY)
    if isinstance(registered, Mapping):
        for name, spec in registered.items():
            if not isinstance(spec, Mapping):
                continue
            reference = spec.get(COMMAND_KEY)
            if not isinstance(reference, str):
                continue  # the shape pass reports the type
            path = f"/{VALIDATORS_KEY}/{_token(name)}/{COMMAND_KEY}"
            leaf = resolve_command(leaves, reference)
            if leaf is None:
                _error(path, f"validator {name!r}: {undeclared_command(reference, leaves)}")
            elif query_contract(leaf) is Contract.NETWORKED:
                _error(
                    path,
                    f"validator {name!r} names command {reference!r}, which {NETWORKED_DECLARED}: "
                    f"validation's answer never depends on the network (ADR-122 point 1).",
                )
            elif leaf.get(QUERY_CONTRACT_KEY) is not True:
                _error(
                    path,
                    f"validator {name!r} names command {reference!r}, which does not declare "
                    f"the query contract (`{QUERY_CONTRACT_KEY}: true` on its `commands:` entry).",
                )

    connections = raw.get("connections")
    if isinstance(connections, Mapping):
        findings.extend(_connection_findings(connections, component_dir, leaves))
        owner = _component_name(raw, expected_name, component_dir)
        for pointer, message in agent_points.package_problems(raw, owner, component_dir):
            _error(pointer, message)

    # The generated `depends-on` list against the process definitions it is
    # generated from (COR-053 point 4): whether or not the package declares a
    # `connections` block, since a definition's `depends_on` needs one.
    stale = process_dependencies.staleness(raw, component_dir)
    if stale is not None:
        _error(stale.pointer, stale.message(_component_name(raw, expected_name, component_dir)))

    location_names: set[str] = set()
    docs = raw.get("docs")
    if isinstance(docs, Mapping) and isinstance(docs.get("locations"), Mapping):
        for name, location in docs["locations"].items():
            location_names.add(str(name))
            if isinstance(location, Mapping):
                _check_relative(
                    findings,
                    f"/docs/locations/{_token(name)}/path",
                    location.get("path"),
                    "a sub-path relative to a documentation root",
                )

    friction = raw.get("friction")
    if isinstance(friction, Mapping):
        # A held folder is written as a place is (COR-050 point 1), so both lists
        # are held to the same two checks; a held folder also names the location
        # it lies within, and is a folder there, or a glob of folders at one
        # depth, never `**` and never a glob in its last segment — which the
        # schema says too, and this pass repeats for a tree without one.
        for key, noun in (("places", "place"), ("held", "held folder")):
            for index, entry in enumerate(_items(friction.get(key))):
                if not isinstance(entry, Mapping):
                    continue
                place = cast("Mapping[str, Any]", entry)
                path = place.get("path")
                relative = _check_relative(
                    findings,
                    f"/friction/{key}/{index}/path",
                    path,
                    "a path relative to its location or the project",
                )
                if key == "held" and "location" not in place:
                    _error(
                        f"/friction/{key}/{index}",
                        "held folder names no `location`: a held folder lies within one of the "
                        "component's `docs.locations` (COR-050 point 1).",
                    )
                if key == "held" and relative and "**" in str(path):
                    _error(
                        f"/friction/{key}/{index}/path",
                        f"held folder {path!r} spans folders with `**`: a held folder is a "
                        f"folder, or a glob of folders at one depth (COR-050 point 1).",
                    )
                elif (
                    key == "held" and relative and _GLOB.intersection(PurePosixPath(str(path)).name)
                ):
                    _error(
                        f"/friction/{key}/{index}/path",
                        f"held folder {path!r} ends in a glob: only the segments before the "
                        f"folder's own name may be globs (COR-050 point 1).",
                    )
                if key == "places":
                    _derived_link_findings(_error, index, place.get("derived-links"))
                location = place.get("location")
                if isinstance(location, str) and location not in location_names:
                    declared = f" (declared: {sorted(location_names)})." if location_names else "."
                    _error(
                        f"/friction/{key}/{index}/location",
                        f"{noun} names location {location!r}, which `docs.locations` does not "
                        f"declare{declared}",
                    )
        surface = friction.get("surface")
        if isinstance(surface, list):
            for index, value in enumerate(surface):
                _check_relative(
                    findings, f"/friction/surface/{index}", value, "a repository-relative path"
                )
        component_kind: Any = (
            cast("Mapping[Any, Any]", component).get("kind")
            if isinstance(component, Mapping)
            else None
        )
        findings.extend(
            _anchor_kind_findings(
                cast("Mapping[Any, Any]", friction), leaves, component_kind != "adapter"
            )
        )

    declared_set = raw.get(PROJECT_RULE_SET_KEY)
    if isinstance(declared_set, Mapping):
        findings.extend(
            _project_rule_set_findings(
                raw,
                cast("Mapping[Any, Any]", declared_set),
                component_dir,
                _component_name(raw, expected_name, component_dir),
            )
        )

    declared_writes = raw.get(write_categories.WRITE_CATEGORIES_KEY)
    if isinstance(declared_writes, Mapping):
        findings.extend(
            _write_category_findings(
                raw,
                cast("Mapping[Any, Any]", declared_writes),
                component_dir,
                _component_name(raw, expected_name, component_dir),
                leaves,
            )
        )

    return findings


def _write_category_findings(
    raw: Mapping[Any, Any],
    declared: Mapping[Any, Any],
    component_dir: Path,
    name: str,
    leaves: Mapping[tuple[str, ...], Mapping[Any, Any]],
) -> list[PackageFinding]:
    """The write categories a capability declares (ADR-088 point 1), against what it ships.

    Each key is the category's whole name: the capability's name, a dot, a word.
    Its `owner` is an agent the capability ships whose `owns` names the category,
    and no other agent of the capability names it there: one path has one owning
    agent (COR-073 point 1). Its `default-query` names a leaf of `commands:` that
    declares the query contract and no `reads`, since install asks it while the
    settled state may not be readable. Only a capability holds the block."""
    findings: list[PackageFinding] = []
    _error = _error_appender(findings)
    key = write_categories.WRITE_CATEGORIES_KEY
    component: Any = raw.get("component")
    kind: Any = (
        cast("Mapping[Any, Any]", component).get("kind") if isinstance(component, Mapping) else None
    )
    if kind == "adapter":
        _error(
            f"/{key}",
            f"an adapter declares `{key}`: only a capability ships agents whose writes "
            "it declares (ADR-088 point 1) — declare it in a capability's package metadata.",
        )
        return findings
    agents = write_categories.capability_agents(component_dir)
    try:
        reader = _overlay_reader(component_dir)
    except agent_overlay_values.Unreachable as exc:
        _error(f"/{key}", f"the owners of the write categories cannot be told: {exc.message}")
        return findings
    owners = {
        agent: write_categories.owned_placeholders(reader, source)
        for agent, source in agents.items()
    }
    for category, entry in declared.items():
        path = f"/{key}/{_token(category)}"
        prefix, dot, word = str(category).partition(write_categories.SEPARATOR)
        if not dot or prefix != name or not write_categories.WORD.match(word):
            _error(
                path,
                f"write category {str(category)!r} is not named `{name}.<word>`: a category a "
                "capability declares is its name, a dot, then a word of its own (COR-073 "
                "point 1).",
            )
            continue
        if not isinstance(entry, Mapping):
            continue  # the shape pass reports the type
        fields = cast("Mapping[str, Any]", entry)
        owner = fields.get(write_categories.OWNER_KEY)
        if isinstance(owner, str):
            if owner not in agents:
                shipped = f" (it ships: {sorted(agents)})." if agents else " (it ships none)."
                _error(
                    f"{path}/{write_categories.OWNER_KEY}",
                    f"write category {category!r} names owner {owner!r}, which is no agent the "
                    f"capability ships under agents/{shipped}",
                )
            elif str(category) not in owners[owner]:
                _error(
                    f"{path}/{write_categories.OWNER_KEY}",
                    f"write category {category!r} names owner {owner!r}, whose `owns` does not "
                    f"name <{category}>: the declaration and the definition must agree on who "
                    "writes (ADR-088 point 1).",
                )
        elif owner is None:
            _error(path, f"write category {category!r} names no `{write_categories.OWNER_KEY}`.")
        for other in sorted(agent for agent, owned in owners.items() if str(category) in owned):
            if other != owner:
                _error(
                    path,
                    f"agent {other!r} names <{category}> in its `owns`, but the category's owner "
                    f"is {owner!r}: a declared category has one owning agent (COR-073 point 1).",
                )
        query = fields.get(write_categories.DEFAULT_QUERY_KEY)
        if isinstance(query, str):
            query_path = f"{path}/{write_categories.DEFAULT_QUERY_KEY}"
            leaf = resolve_command(leaves, query)
            if leaf is None:
                _error(
                    query_path, f"write category {category!r}: {undeclared_command(query, leaves)}"
                )
            elif query_contract(leaf) is Contract.NETWORKED:
                _error(
                    query_path,
                    f"write category {category!r} names default query {query!r}, which "
                    f"{NETWORKED_DECLARED}: what an install writes never depends on the network "
                    "(ADR-088 point 1, ADR-122 point 1).",
                )
            elif leaf.get(QUERY_CONTRACT_KEY) is not True:
                _error(
                    query_path,
                    f"write category {category!r} names default query {query!r}, which does not "
                    f"declare the query contract (`{QUERY_CONTRACT_KEY}: true` on its `commands:` "
                    "entry).",
                )
            elif READS_KEY in leaf:
                _error(
                    query_path,
                    f"write category {category!r} names default query {query!r}, which declares "
                    f"`{READS_KEY}`: install asks the query while the settled state may not be "
                    "readable, so it answers from the working tree alone (ADR-088 point 1).",
                )
    return findings


def _overlay_reader(component_dir: Path) -> ModuleType:
    """The reader of overlay values that tells which categories a definition's `owns`
    names (ADR-110 point 1): the copy in the `.pkit/` tree the component lies in, a
    project's or a release's, else the running pkit's own. Raises
    `agent_overlay_values.Unreachable`."""
    tree = component_dir.parent.parent
    if not (tree / agent_overlay_values.READER).is_file():
        from project_kit.install import find_source_kit

        tree = find_source_kit()
    return agent_overlay_values.load(tree.parent, release=tree)


#: The key a capability declares its one project rule set under (COR-017), which
#: `declared_rule_sets` reads.
PROJECT_RULE_SET_KEY = "project_rule_set"


def _project_rule_set_findings(
    raw: Mapping[Any, Any], declared: Mapping[Any, Any], component_dir: Path, name: str
) -> list[PackageFinding]:
    """The project rule set a capability declares (COR-017), against what it ships.

    Its install creates the set inheriting one of the capability's own method sets at
    that set's major, so the set it names must be one the capability ships, with a
    version that reads. The created set's name must be none of the capability's own
    sets' names, or install would always find it taken (COR-051 point 3). Its scope
    selects by the capability's own types, so each is one the capability declares
    (COR-056 point 2). An adapter's declaration creates nothing: install is a
    capability's."""
    from project_kit import rule_sets  # the rule-set reader reads package metadata too

    findings: list[PackageFinding] = []
    _error = _error_appender(findings)
    path = f"/{PROJECT_RULE_SET_KEY}"
    component: Any = raw.get("component")
    kind: Any = (
        cast("Mapping[Any, Any]", component).get("kind") if isinstance(component, Mapping) else None
    )
    if kind == "adapter":
        _error(
            path,
            "an adapter declares a project rule set: only a capability's install creates "
            "one (COR-017), so this declaration creates nothing — declare it in a "
            "capability's package metadata.",
        )
        return findings
    shipped = {
        rule_set.name: rule_set
        for rule_set in rule_sets.component_rule_sets(name, component_dir).rule_sets
        if rule_set.name is not None
    }
    inherits = declared.get("inherits")
    if isinstance(inherits, str):
        method = shipped.get(inherits)
        if method is None:
            listed = f" (it ships: {sorted(shipped)})." if shipped else " (it ships none)."
            _error(
                f"{path}/inherits",
                f"the declared project rule set inherits {inherits!r}, which is no method rule "
                f"set the capability ships under rule-sets/{listed}",
            )
        elif method.major is None:
            _error(
                f"{path}/inherits",
                f"the declared project rule set inherits {inherits!r}, whose version in "
                f"{method.path} does not read, so install cannot pin its major (COR-051 "
                f"point 7).",
            )
    set_name = declared.get("name")
    if isinstance(set_name, str) and set_name in shipped:
        _error(
            f"{path}/name",
            f"the declared project rule set is named {set_name!r}, as one of the capability's "
            f"own method sets is: rule-set names are unique (COR-051 point 3), so install "
            f"would always find the name taken.",
        )
    friction = raw.get("friction")
    registry: Any = (
        cast("Mapping[Any, Any]", friction).get("types") if isinstance(friction, Mapping) else None
    )
    own: set[str] = (
        {f"{name}:{t}" for t in cast("Mapping[Any, Any]", registry)}
        if isinstance(registry, Mapping)
        else set()
    )
    scope = declared.get("scope")
    types: Any = (
        cast("Mapping[Any, Any]", scope).get("types") if isinstance(scope, Mapping) else None
    )
    for index, type_name in enumerate(_items(types)):
        if isinstance(type_name, str) and type_name not in own:
            _error(
                f"{path}/scope/types/{index}",
                f"the declared project rule set selects type {type_name!r}, which is not one "
                f"the capability declares under friction.types: a capability cannot know a "
                f"project's paths or its other types, so the set's scope names its own types "
                f"(COR-056 point 2).",
            )
    return findings


def _derived_link_findings(error: Callable[[str, str], None], index: int, forms: Any) -> None:
    """Each derived link of the place at `index` whose `target` does not compile as a
    regular expression (COR-050 point 5): it sets nothing aside, so the links it means
    would count as content. The schema judges the shape."""
    from project_kit import friction_discovery as fd  # discovery reads package metadata too

    for number, form in enumerate(_items(forms)):
        fields: Mapping[str, Any] = (
            cast("Mapping[str, Any]", form) if isinstance(form, Mapping) else {}
        )
        target = fields.get("target")
        if not isinstance(target, str) or not target:
            continue
        reason = fd.compiles(target)
        if reason is not None:
            error(
                f"/friction/places/{index}/derived-links/{number}/target",
                f"derived link target {target!r} is no regular expression ({reason}), so it "
                f"sets nothing aside: write a pattern that compiles (COR-050 point 5).",
            )


def _anchor_kind_findings(
    friction: Mapping[Any, Any],
    command_leaves: Mapping[tuple[str, ...], Mapping[Any, Any]],
    is_capability: bool,
) -> list[PackageFinding]:
    """The anchor kinds a package registers under `friction.kinds` (COR-050 point 2): a
    kind the backbone resolves itself is refused, and each entry names a `commands:`
    leaf that declares the query contract, as a validator's and a filler's do
    (ADR-057 point 3). A kind another installed capability registers too is a check
    across packages (`_shared_anchor_kind_findings`).

    The registry reads installed capabilities alone (`registered_anchor_kinds`), so an
    adapter's entry registers nothing: refused at the entry, where a registration
    nothing reads would otherwise look like one that stands."""
    from project_kit import friction_discovery as fd  # discovery reads package metadata too

    findings: list[PackageFinding] = []
    _error = _error_appender(findings)
    kinds = friction.get(fd.KINDS_KEY)
    if not isinstance(kinds, Mapping):
        return findings  # absent, or the shape pass reports the type
    for kind, entry in cast("Mapping[Any, Any]", kinds).items():
        path = f"/friction/{fd.KINDS_KEY}/{_token(kind)}"
        if not is_capability:
            _error(
                path,
                f"anchor kind {kind!r} is registered by an adapter: anchor kinds are read for "
                f"installed capabilities only (COR-050 point 2), so this entry registers "
                f"nothing — register the kind in a capability's package metadata.",
            )
            continue
        if kind in fd.CORE_ANCHOR_KINDS:
            _error(
                path,
                f"anchor kind {kind!r} is one the backbone resolves itself "
                f"({', '.join(fd.CORE_ANCHOR_KINDS)}), so its registration is refused: register "
                f"the kind under a name of its own (COR-050 point 2).",
            )
            continue
        reference: Any = (
            cast("Mapping[Any, Any]", entry).get(fd.KIND_COMMAND_KEY)
            if isinstance(entry, Mapping)
            else None
        )
        if not isinstance(reference, str):
            continue  # the shape pass reports the type
        leaf = resolve_command(command_leaves, reference)
        if leaf is None:
            _error(
                f"{path}/command",
                f"anchor kind {kind!r}: {undeclared_command(reference, command_leaves)}",
            )
        elif query_contract(leaf) is Contract.NETWORKED:
            _error(
                f"{path}/command",
                f"anchor kind {kind!r} names command {reference!r} as its resolver, which "
                f"{NETWORKED_DECLARED}: a resolver's answer never depends on the network "
                f"(ADR-122 point 1).",
            )
        elif leaf.get(QUERY_CONTRACT_KEY) is not True:
            _error(
                f"{path}/command",
                f"anchor kind {kind!r} names command {reference!r} as its resolver, which does "
                f"not declare the query contract (`{QUERY_CONTRACT_KEY}: true` on its "
                f"`commands:` entry); a resolver runs only when it declares it (COR-050 point 2).",
            )
    return findings


def _connection_findings(
    connections: Mapping[Any, Any],
    component_dir: Path,
    command_leaves: Mapping[tuple[str, ...], Mapping[Any, Any]],
) -> list[PackageFinding]:
    """The `connections` block against the roles it provides, its `schemas/` (the
    companion schemas and the process definitions it offers) and `commands:`."""
    findings: list[PackageFinding] = []
    _error = _error_appender(findings)

    roles_raw = connections.get("roles")
    roles = {r for r in roles_raw if isinstance(r, str)} if isinstance(roles_raw, list) else set()

    def check_companion(path: str, schema_ref: Any) -> None:
        relative = _check_relative(findings, path, schema_ref, "a path relative to schemas/")
        if relative and not (component_dir / "schemas" / str(schema_ref)).is_file():
            _error(
                path,
                f"companion schema {schema_ref!r} does not exist under "
                f"{component_dir.name}/schemas/.",
            )

    def check_command(path: str, reference: Any) -> None:
        if not isinstance(reference, str):
            return
        problem = undeclared_command(reference, command_leaves)
        if problem is not None:
            _error(path, problem)

    points = connections.get("extension-points")
    if isinstance(points, Mapping):
        for group in ("accepts", "offers"):
            declared = points.get(group)
            if not isinstance(declared, Mapping):
                continue
            for address, point in declared.items():
                path = f"/connections/extension-points/{group}/{_token(address)}"
                named = str(address)
                role = role_of(named)
                if role is not None and role not in roles:
                    provided = (
                        f" (connections.roles: {sorted(roles)})."
                        if roles
                        else " (connections.roles is empty)."
                    )
                    _error(
                        path,
                        f"point {address!r} is declared under role {role!r}, which this package "
                        f"does not provide{provided}",
                    )
                if not isinstance(point, Mapping):
                    continue
                if group == "accepts":
                    check_companion(f"{path}/schema", point.get("schema"))
                    question: object = cast("Mapping[str, Any]", point).get("question")
                    check_command(f"{path}/question", question)
                    leaf = (
                        resolve_command(command_leaves, question)
                        if isinstance(question, str)
                        else None
                    )
                    declared = query_contract(leaf) if leaf is not None else None
                    if declared is not None:
                        value = "true" if declared is Contract.OFFLINE else QUERY_CONTRACT_NETWORKED
                        _error(
                            f"{path}/question",
                            f"point {address!r} names command {question!r} as its question, "
                            f"which declares the query contract (`{QUERY_CONTRACT_KEY}: {value}`): "
                            "a question records the person's answers, so it writes and is no "
                            "query of either contract (COR-061 point 1, ADR-122 point 1). Drop "
                            "the declaration, or name another command.",
                        )
                    findings.extend(
                        _networked_findings(
                            path, named, cast("Mapping[Any, Any]", point), component_dir
                        )
                    )
                elif point.get("kind") == "event":
                    check_companion(f"{path}/schema", point.get("schema"))
                    check_command(f"{path}/command", point.get("command"))
                elif point.get("kind") == "process":
                    findings.extend(_offered_process_findings(path, named, point, component_dir))

    extensions = connections.get("extensions")
    if isinstance(extensions, Mapping):
        for group in ("contributes", "subscribes"):
            entries = extensions.get(group)
            if not isinstance(entries, list):
                continue
            for index, entry in enumerate(entries):
                if not isinstance(entry, Mapping):
                    continue
                path = f"/connections/extensions/{group}/{index}"
                if "command" in entry:
                    check_command(f"{path}/command", entry["command"])
                    filler = entry["command"] if group == "contributes" else None
                    leaf = (
                        resolve_command(command_leaves, filler) if isinstance(filler, str) else None
                    )
                    target = repr(entry.get("point"))
                    if leaf is not None and query_contract(leaf) is Contract.NETWORKED:
                        _error(
                            f"{path}/command",
                            f"the contribution to {target} names command "
                            f"{filler!r} as its filler, which {NETWORKED_DECLARED}: a slot's "
                            f"value never depends on the network (ADR-122 point 1).",
                        )
                    elif leaf is not None and leaf.get(QUERY_CONTRACT_KEY) is not True:
                        _error(
                            f"{path}/command",
                            f"the contribution to {target} names command "
                            f"{filler!r} as its filler, which does not declare the query "
                            f"contract (`{QUERY_CONTRACT_KEY}: true` on its `commands:` entry); "
                            f"a command filler runs only when it declares it (COR-052 point 6).",
                        )
                if group == "contributes" and "command" in entry and "value" in entry:
                    _error(
                        f"{path}/value",
                        "a contribution supplies its data through `command` or `value`, not "
                        "both (COR-052 point 2).",
                    )

    return findings


def _networked_findings(
    path: str, address: str, point: Mapping[Any, Any], component_dir: Path
) -> list[PackageFinding]:
    """An accepted point's `networked` key against the marks its companion schema
    carries (ADR-122 point 2): the key on a point whose entries name no command
    accepts nothing, and a point a person's decision rests on whose marks let the
    project's entries name a file contradicts itself, so it does not resolve.
    Both are the definer's own files' faults, told before anything resolves. A
    schema that is missing, unreadable or marks its fields in another form is
    reported elsewhere."""
    from project_kit import slot_commands  # it reads the wiring, which imports this module

    decides = person_decision(point)
    schema = point.get("schema")
    if decides is None or not isinstance(schema, str) or relative_path_problem(schema):
        return []
    try:
        document = json.loads((component_dir / "schemas" / schema).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    marks, problem = slot_commands.read_marks(document)
    where = f"{path}/{NETWORKED_KEY}"
    if problem is not None:
        return []
    if marks is None:
        return [
            PackageFinding(
                where,
                Severity.ERROR,
                f"point {address!r} accepts commands that read over the network "
                f"(`{NETWORKED_KEY}`), but its schema marks no command its entries name "
                f"(`{slot_commands.MARKS_KEY}`), so the key accepts nothing: drop it, or mark "
                f"the fields of the command its entries name (ADR-122 point 2).",
            )
        ]
    if decides and marks.project_files:
        return [
            PackageFinding(
                where,
                Severity.ERROR,
                f"point {address!r} says a person's decision rests on its answer "
                f"(`{PERSON_DECISION_KEY}: true`), and its schema lets the project's entries "
                f"name a file (`{slot_commands.PROJECT_FILES_MARK}: true`): a slot whose answer "
                f"backs a gate a person's decision passes admits no project's own file, so the "
                f"point does not resolve. Set `{slot_commands.PROJECT_FILES_MARK}: false`, or "
                f"`{PERSON_DECISION_KEY}: false` where no person's decision rests on it "
                f"(ADR-122 point 2).",
            )
        ]
    return []


def _offered_process_findings(
    path: str, address: str, point: Mapping[Any, Any], component_dir: Path
) -> list[PackageFinding]:
    """An offered process point against the definition it offers: the definition
    exists, and the point's `schema_version` is its `interface.version` — the
    integer the definition declares and the offer carries (COR-036 as refined by
    COR-053 point 5), so the two cannot drift apart silently. A definition that
    declares no interface version has none to disagree with."""
    process_id = point.get("process")
    if not isinstance(process_id, str) or not process_id:
        return []  # the shape pass reports it
    component = component_dir.name
    found = process_dependencies.offered_definition(component_dir, process_id)
    if found is None:
        return [
            PackageFinding(
                f"{path}/process",
                Severity.ERROR,
                f"offered process point {address!r} names process {process_id!r}, which no "
                f"definition under {component}/{process_dependencies.SCHEMAS_DIR}/ declares.",
            )
        ]
    definition_file, process = found
    offered = point.get("schema_version")
    declared = process_dependencies.interface_version(process)
    if not isinstance(offered, int) or isinstance(offered, bool):
        return []  # the shape pass reports it
    if declared is None or declared == offered:
        return []
    definition = f"{component}/{definition_file.relative_to(component_dir).as_posix()}"
    return [
        PackageFinding(
            f"{path}/schema_version",
            Severity.ERROR,
            f"offered process point {address!r} is at schema_version {offered} in "
            f"{component}/{process_dependencies.PACKAGE_FILE}, but its definition {definition} "
            f"declares interface.version {declared}: an offered process carries its "
            f"definition's interface version, so the two must be equal (COR-053 point 5).",
        )
    ]


# The way out of a `runtime_ignore` entry declaring process journals, by where the
# package comes from: only the project's own file is edited in place.
_JOURNAL_CLAIM_FIX = {
    Provenance.OWN: "Drop the entry: the backbone declares the pattern for every capability.",
    Provenance.SYNCED: (
        "This package is a synced copy the next sync overwrites, so do not edit it: "
        "upgrade this component together with the backbone, to a version that leaves "
        "the line to the backbone."
    ),
    Provenance.PINNED: (
        "This package is restored to its pinned release on every sync (COR-041), so do "
        "not edit it: move the pin to an author release that drops the entry."
    ),
}


def journal_claim_message(pattern: str, provenance: Provenance = Provenance.OWN) -> str:
    """The warning on a `runtime_ignore` entry that declares the process journals
    a project commits (`process_journal.JournalSettings.drops_claim`): what the
    render does with it, and the way out for a package of that provenance."""
    return (
        f"{pattern!r} declares process journals, whose ignore line the backbone owns: it "
        f"ignores {process_journal.JOURNAL_GLOB!r} unless the project commits its journals, "
        f"and this project does (`process.journal.committed: true`, COR-033 point 7), so "
        f"the `.pkit/.gitignore` render drops the entry and names it in a comment line. "
        f"{_JOURNAL_CLAIM_FIX[provenance]}"
    )


def _component_name(raw: Mapping[Any, Any], expected: str | None, component_dir: Path) -> str:
    """The component's name for a message: as the package declares it, else the
    name its directory gives it."""
    component = raw.get("component")
    name = component.get("name") if isinstance(component, Mapping) else None
    if isinstance(name, str) and name:
        return name
    return expected if expected is not None else component_dir.name


def person_decision(point: Mapping[Any, Any]) -> bool | None:
    """Whether a point declaration that accepts networked commands says a
    person's decision rests on its answer; None where it does not accept them,
    or says so in a shape the shape pass reports. Shared with the wiring
    resolver (`connections`), so one parser reads every declaration."""
    block: object = point.get(NETWORKED_KEY)
    if not isinstance(block, Mapping):
        return None
    value: object = cast("Mapping[Any, Any]", block).get(PERSON_DECISION_KEY)
    return value if isinstance(value, bool) else None


def role_of(address: str) -> str | None:
    """The qualified role of a point address `<publisher>::<role>:<point>`, or None
    when the address is not one (the shape pass reports that). Shared with the
    wiring resolver (`connections`), so one parser reads every address."""
    role, sep, point = address.rpartition(POINT_SEPARATOR)
    if not sep or not point or ROLE_QUALIFIER not in role or role.endswith(POINT_SEPARATOR):
        return None
    return role


def undeclared_command(
    reference: str, command_leaves: Mapping[tuple[str, ...], Mapping[Any, Any]]
) -> str | None:
    """Why `reference` — a path through `commands:`, tokens separated by spaces —
    names no leaf, or None when it does. One check for every command reference:
    an offered event's emitter, a filler, a subscriber, a point's question, a
    validator."""
    if resolve_command(command_leaves, reference) is not None:
        return None
    known = sorted(" ".join(t) for t in command_leaves)
    declared = f" (declared: {known})." if known else " (the package declares no commands)."
    return f"command {reference!r} is not declared in `commands:`{declared}"


def _error_appender(findings: list[PackageFinding]) -> Callable[[str, str], None]:
    """An `error(path, message)` that appends an ERROR finding to `findings`."""

    def error(path: str, message: str) -> None:
        findings.append(PackageFinding(path, Severity.ERROR, message))

    return error


def _check_relative(findings: list[PackageFinding], path: str, value: Any, what: str) -> bool:
    """Append an error unless `value` is a relative path with no `..` segment. True when it is."""
    if not isinstance(value, str) or not value:
        return False  # the shape pass reports the type
    problem = relative_path_problem(value)
    if problem is None:
        return True
    findings.append(PackageFinding(path, Severity.ERROR, f"{value!r} is not {what}: it {problem}."))
    return False


def relative_path_problem(value: str) -> str | None:
    """Why `value` is not a plain relative path (absolute, or climbing with `..`); None when it
    is."""
    if PurePosixPath(value).is_absolute() or PureWindowsPath(value).is_absolute():
        return "is absolute"
    if ".." in PurePosixPath(value).parts:
        return "contains a `..` segment"
    return None


# --- every installed component --------------------------------------


@dataclass(frozen=True)
class PackagesPass:
    """The `packages` member of `pkit validate`: one report per registered component
    whose `package.yaml` is present, and the note when the tree ships no schema.
    The checks *across* packages are the wiring resolver's — the `connections`
    and `versions` members (`connections.connections_outcome`, `versions_outcome`).
    """

    reports: tuple[PackageReport, ...]
    schema_note: str | None = None  # "no schema present, skipped" (ADR-056 point 1)

    @property
    def errors(self) -> int:
        return sum(len(r.errors) for r in self.reports)

    @property
    def warnings(self) -> int:
        return sum(len(r.warnings) for r in self.reports)


def installed_package_files(target_root: Path) -> list[tuple[str, Path, Path]]:
    """`(name, component_dir, package.yaml)` for every registered capability and adapter
    whose package file is present in the tree, in manifest order."""
    return [
        (entry.name, component_dir, package)
        for entry, component_dir, package in _registered_packages(target_root)
    ]


def _registered_packages(target_root: Path) -> list[tuple[ComponentRegistryEntry, Path, Path]]:
    """`installed_package_files`, with each component's registry entry."""
    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return []
    out: list[tuple[ComponentRegistryEntry, Path, Path]] = []
    for entry in backbone.components:
        area = _COMPONENT_DIRS.get(entry.kind)
        if area is None:
            continue
        component_dir = target_root / ".pkit" / area / entry.name
        package = component_dir / "package.yaml"
        if package.is_file():
            out.append((entry, component_dir, package))
    return out


def package_provenance(
    target_root: Path, package: Path, origin: str, ownership: ModuleType | None
) -> Provenance:
    """Where a registered component's package file comes from.

    Its registry `origin` first: an externally sourced component is restored to
    its pin (COR-041). Otherwise the tree's ownership predicate
    (`is_synced_copy`, loaded by the caller through `lifecycle_ownership`)
    tells a copy a sync makes — a kit-shipped component, in a project that is
    not the methodology's own source — from the project's own file: an
    incubated capability, or any package in the source, where the package is
    authored. A tree without the predicate falls back to the origin alone.
    """
    if origin == ORIGIN_EXTERNALLY_SOURCED:
        return Provenance.PINNED
    if ownership is None:
        synced = origin == ORIGIN_KIT_SHIPPED
    else:
        relative = package.relative_to(target_root).as_posix()
        synced = bool(ownership.is_synced_copy(target_root, relative))
    return Provenance.SYNCED if synced else Provenance.OWN


def load_package_schema(target_root: Path) -> tuple[Mapping[str, Any] | None, str | None]:
    """The tree's package schema, or (None, note) when the tree ships none."""
    try:
        return load_backbone_schema(target_root, SCHEMA_KIND), None
    except BackboneSchemaMissing:
        return None, (
            f"no {SCHEMA_KIND} schema present under .pkit/schemas/backbone/ — shape and "
            "unknown-key checks skipped; repository checks ran."
        )


def validate_installed_packages(target_root: Path) -> PackagesPass:
    """Validate every registered component's package file (the `packages` member),
    each with its provenance (`package_provenance`), so a finding names the fix
    that lasts, and under the project's journal settings, so an entry is warned
    on exactly when the `.pkit/.gitignore` render drops it; then add, to each
    capability's report, a name the lifecycle reserves
    (`_reserved_name_findings`), a namespace a backbone command shadows
    (`_shadowed_name_findings`), the aliases of it another name shadows
    (`_shadowed_alias_findings`), the held folders of it that overstep their
    bounds (`_held_folder_findings`) and the anchor kinds it registers that
    another capability registers too (`_shared_anchor_kind_findings`), and to
    each adapter's, a name the
    lifecycle reserves for adapters (`_reserved_adapter_name_findings`); and to
    both reports of an adapter and a capability registered under one name, that
    name (`_shared_name_findings`)."""
    schema, note = load_package_schema(target_root)
    ownership = lifecycle_ownership.load_ownership(target_root)
    journal = process_journal.read_settings(target_root)
    static = static_command_names()
    shadowed = _shadowed_alias_findings(target_root, static)
    unreachable = set(shadowed_capability_names(target_root, static))
    unbounded = _held_folder_findings(target_root)
    kinds_shared = _shared_anchor_kind_findings(target_root)
    typed = _type_findings(target_root)
    shared = _shared_component_names(target_root)
    reports: list[PackageReport] = []
    for entry, component_dir, package in _registered_packages(target_root):
        provenance = package_provenance(target_root, package, entry.origin, ownership)
        report = validate_package_file(
            package,
            schema,
            component_dir=component_dir,
            expected_name=entry.name,
            provenance=provenance,
            journal=journal,
        )
        if entry.kind == "capability":
            report = _with_pass(
                report,
                [
                    *_reserved_name_findings(entry.name, provenance),
                    *_shared_name_findings(entry, provenance, shared),
                    *_shadowed_name_findings(entry.name, provenance, unreachable),
                    *shadowed.get(entry.name, []),
                    *unbounded.get(entry.name, []),
                    *kinds_shared.get(entry.name, []),
                    *typed.get(entry.name, []),
                ],
            )
        elif entry.kind == "adapter":
            report = _with_pass(
                report,
                [
                    *_reserved_adapter_name_findings(entry.name),
                    *_shared_name_findings(entry, provenance, shared),
                ],
            )
        reports.append(report)
    return PackagesPass(reports=tuple(reports), schema_note=note)


def _with_pass(report: PackageReport, new: list[PackageFinding]) -> PackageReport:
    """`report` with one more pass's findings, by the rule of `_add_pass`."""
    if not new:
        return report
    findings = list(report.findings)
    _add_pass(findings, new)
    return replace(report, findings=tuple(findings))


def _reserved_name_findings(name: str, provenance: Provenance) -> list[PackageFinding]:
    """A capability registered under a name the lifecycle reserves, as an error at
    its `component.name`: the reason `pkit new capability`, `capabilities install`
    and `capabilities register` refuse the name with, and the rename that lasts —
    the project renames its own capability; a package a sync restores is its
    author's to rename."""
    reason = RESERVED_CAPABILITY_NAMES.get(name)
    if reason is None:
        return []
    return [
        PackageFinding(
            "/component/name",
            Severity.ERROR,
            f"capability name {name!r} is reserved: {reason}. {_rename_fix(name, provenance)}",
        )
    ]


def _shadowed_name_findings(
    name: str, provenance: Provenance, unreachable: Collection[str]
) -> list[PackageFinding]:
    """A capability that surfaces a namespace under a name a backbone command holds
    (one of `unreachable`, `dispatcher.shadowed_capability_names`), as an error at
    its `component.name`: what `pkit <name>` runs instead, and the rename that
    lasts, as for a reserved name."""
    if name not in unreachable:
        return []
    return [
        PackageFinding(
            "/component/name",
            Severity.ERROR,
            f"capability {name!r} is shadowed by the backbone command `pkit {name}`, which every "
            f"capability name and alias yields to: `pkit {name}` runs that command, never {name}, "
            f"so the commands its `commands:` block declares have no `pkit {name} …` namespace. "
            f"The backbone's commands grow with its releases, so an upgrade can take a name that "
            f"was free. {_rename_fix(name, provenance)}",
        )
    ]


def _rename_fix(name: str, provenance: Provenance) -> str:
    """The rename of a capability that lasts for where its package comes from: the
    project renames its own capability; a package a sync restores is its author's
    to rename."""
    if provenance is Provenance.OWN:
        return (
            f"Rename it: unregister it with `pkit capabilities uninstall {name}`, which keeps "
            f"the files of a capability the project authors, rename `.pkit/capabilities/{name}/` "
            f"and its `component.name`, and register it under the new name with "
            f"`pkit capabilities register <new-name>`."
        )
    return (
        f"A sync restores this package, so the rename is its author's: uninstall it with "
        f"`pkit capabilities uninstall {name}` until it ships under another name."
    )


def _reserved_adapter_name_findings(name: str) -> list[PackageFinding]:
    """An adapter registered under a name the lifecycle reserves for adapters, as an
    error at its `component.name`: the reason `pkit new adapter` and `pkit init`
    refuse the name with, and the rename. No verb registers an adapter but those
    two, so the rename is by hand where the adapter is authored; one a sync
    restores is the methodology source's to rename."""
    reason = RESERVED_ADAPTER_NAMES.get(name)
    if reason is None:
        return []
    return [
        PackageFinding(
            "/component/name",
            Severity.ERROR,
            f"adapter name {name!r} is reserved: {reason}. {_adapter_rename_fix(name)}",
        )
    ]


def _adapter_rename_fix(name: str) -> str:
    """The rename of an adapter: no verb unregisters one, so it is renamed by hand
    where it is authored; one a sync restores is the methodology source's to
    rename."""
    return (
        f"Rename it where it is authored: its directory `.pkit/adapters/{name}/`, its "
        f"`component.name`, and its entry in the `components` of `.pkit/manifest.yaml`; an "
        f"adapter a sync restores is renamed by the methodology source that ships it."
    )


def _shared_component_names(target_root: Path) -> frozenset[str]:
    """The names the backbone manifest registers both an adapter and a capability
    under."""
    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return frozenset()
    adapters = {c.name for c in backbone.components if c.kind == "adapter"}
    capabilities = {c.name for c in backbone.components if c.kind == "capability"}
    return frozenset(adapters & capabilities)


def _shared_name_findings(
    entry: ComponentRegistryEntry, provenance: Provenance, shared: Collection[str]
) -> list[PackageFinding]:
    """A component registered under a name a component of the other kind is
    registered under too (one of `shared`), as an error at its `component.name`:
    the reason `pkit new adapter`, `pkit new capability`, `capabilities install`
    and `capabilities register` refuse the second of the two with
    (`capabilities.SHARED_NAME_REASON`), and the rename of this one — a capability's
    as for a reserved name (`_rename_fix`), an adapter's by hand
    (`_adapter_rename_fix`). Both of the two carry it, and renaming either clears
    both."""
    if entry.name not in shared:
        return []
    if entry.kind == "capability":
        other, fix = "adapter", _rename_fix(entry.name, provenance)
    else:
        other, fix = "capability", _adapter_rename_fix(entry.name)
    return [
        PackageFinding(
            "/component/name",
            Severity.ERROR,
            f"{entry.kind} {entry.name!r} shares its name with the {other} {entry.name!r}: "
            f"{SHARED_NAME_REASON}. The {other} carries this error too, and renaming either "
            f"clears both. {fix}",
        )
    ]


def _shadowed_alias_findings(
    target_root: Path, static: frozenset[str]
) -> dict[str, list[PackageFinding]]:
    """Each installed capability's aliases another name shadows, as warnings
    located at the entry, keyed by the capability. Read from the table the
    dispatcher binds (`dispatcher.installed_alias_table`, one precedence walk),
    so what is reported is exactly what `pkit <alias>` does not reach."""
    table = installed_alias_table(target_root, static)
    out: dict[str, list[PackageFinding]] = {}
    for shadow in table.shadowed:
        out.setdefault(shadow.alias.capability, []).append(
            PackageFinding(
                f"/{ALIASES_KEY}/{shadow.alias.index}",
                Severity.WARNING,
                shadowed_alias_message(shadow),
            )
        )
    return out


#: The characters that make a path a glob, as friction discovery reads one.
_GLOB = frozenset("*?[")


def _held_folder_findings(target_root: Path) -> dict[str, list[PackageFinding]]:
    """Each installed capability's held folders that overstep their bounds, as errors
    located at the entry, keyed by the capability (COR-050 point 1).

    Read from friction discovery's one judgment (`held_folders`, over the same
    settings discovery reads), so what is reported is exactly what discovery
    leaves holding nothing. A held folder discovery cannot read, or one leaving
    the repository, is the friction pass's finding.
    """
    from project_kit import friction_discovery as fd  # discovery reads package metadata too

    settings = fd.read_friction_settings(target_root)
    out: dict[str, list[PackageFinding]] = {}
    for folder in fd.held_folders(target_root, settings):
        if folder.skipped is None or folder.skipped.reason != fd.SKIP_OVERLAP:
            continue
        declared = folder.declaration
        out.setdefault(folder.component, []).append(
            PackageFinding(
                declared.pointer,
                Severity.ERROR,
                f"held folder {declared.value!r} (at {declared.resolved!r}) "
                f"{folder.skipped.detail}, so it holds nothing and the places matching its files "
                f"read them as artefacts: a held folder never equals or encloses a documentation "
                f"root or any declaration's place, its own component's included, shares no file "
                f"with another component's held folder or a rule-set folder, and is not nested "
                f"with another of its own held folders (COR-050 point 1).",
            )
        )
    return out


def _shared_anchor_kind_findings(target_root: Path) -> dict[str, list[PackageFinding]]:
    """Each anchor kind two or more installed capabilities register, as an error at
    every one of their `friction.kinds` entries, keyed by the capability
    (COR-050 point 2). Read from the one registry the engines read
    (`registered_anchor_kinds`), so what is reported is exactly what an anchor
    of the kind finds refused: no registration wins."""
    from project_kit import friction_discovery as fd  # discovery reads package metadata too

    out: dict[str, list[PackageFinding]] = {}
    for kind, resolver in fd.registered_anchor_kinds(target_root).items():
        if not resolver.shared_with:
            continue
        for capability in resolver.registrants:
            others = ", ".join(c for c in resolver.registrants if c != capability)
            out.setdefault(capability, []).append(
                PackageFinding(
                    f"/friction/{fd.KINDS_KEY}/{_token(kind)}",
                    Severity.ERROR,
                    f"anchor kind {kind!r} is registered by {others} too, and a kind registered "
                    f"more than once is refused for every registrant: an anchor of it is "
                    f"unresolved until one registration remains (COR-050 point 2).",
                )
            )
    return out


def _type_findings(target_root: Path) -> dict[str, list[PackageFinding]]:
    """The type findings artefact discovery names this pass to report (COR-056
    point 3; ADR-057 point 2), keyed by the capability whose place each is about,
    each at the severity discovery's one table gives it
    (`friction_discovery.TYPE_FINDINGS`): a place naming a type its own registry
    does not declare, a tie only components' places make, and one capability's
    typed place typing another's file. All are reports: the project cannot mend
    a component's package metadata."""
    from project_kit import friction_discovery as fd  # discovery reads package metadata too

    out: dict[str, list[PackageFinding]] = {}
    for finding in fd.shared_types(target_root).reported_by(fd.PACKAGES_MEMBER):
        out.setdefault(fd.capability_name(finding.source), []).append(
            PackageFinding(finding.pointer, Severity(finding.severity.value), finding.message)
        )
    return out


def shadowed_alias_message(shadow: ShadowedAlias) -> str:
    """The warning on an alias another name shadows: the alias, its capability,
    what holds the name — which capability, for another's name or alias — and
    the canonical form that still reaches the capability."""
    alias, capability, holder = shadow.alias.name, shadow.alias.capability, shadow.holder
    if shadow.by is ShadowKind.STATIC:
        held_by = (
            f"the backbone command `pkit {alias}`, which every capability name and alias yields to"
        )
        reached = "runs that command"
    elif shadow.by is ShadowKind.CAPABILITY:
        held_by = f"the name of capability {holder!r}, which every alias yields to"
        reached = f"reaches {holder}"
    else:
        held_by = (
            f"the same alias of capability {holder!r}, registered first (it comes earlier "
            f"in the backbone manifest)"
        )
        reached = f"reaches {holder}"
    return (
        f"alias {alias!r} of capability {capability!r} is shadowed by {held_by}: "
        f"`pkit {alias}` {reached}, never {capability}. An alias is only a shorthand, so "
        f"this is a warning: `pkit {capability} …` still reaches it."
    )


UMBRELLA_SEVERITY = {
    Severity.ERROR: validators.Severity.ERROR,
    Severity.WARNING: validators.Severity.WARNING,
    Severity.REPORT: validators.Severity.REPORT,
}


def outcome(target_root: Path) -> validators.Outcome:
    """The `packages` member of `pkit validate`: a count line, the note, every finding."""
    result = validate_installed_packages(target_root)
    summary = [
        f"{len(result.reports)} package file(s) checked; "
        f"{result.errors} error(s), {result.warnings} warning(s)."
    ]
    if result.schema_note:
        summary.append(result.schema_note)
    findings = tuple(
        validators.Finding(
            _locate(target_root, report.file, finding),
            finding.message,
            UMBRELLA_SEVERITY[finding.severity],
        )
        for report in result.reports
        for finding in report.findings
    )
    return validators.Outcome(tuple(summary), findings)


# --- rendering helpers ------------------------------------------------


def _locate(target_root: Path, file: Path, finding: PackageFinding) -> str:
    try:
        rel = file.relative_to(target_root)
    except ValueError:
        rel = file
    return f"{rel}:{finding.path}" if finding.path else str(rel)


def _kind(value: Any) -> str:
    return "null" if value is None else type(value).__name__


def _items(value: object) -> list[object]:
    """`value`'s items when it is a list, else none (the shape pass reports the type)."""
    return cast("list[object]", value) if isinstance(value, list) else []


def _token(segment: Any) -> str:
    """One JSON Pointer reference token (RFC 6901 escaping)."""
    return str(segment).replace("~", "~0").replace("/", "~1")


def _pointer(path: Iterable[Any]) -> str:
    return "".join(f"/{_token(p)}" for p in path)


def _sort_key(path: Iterable[Any]) -> list[str]:
    return [str(p) for p in path]
