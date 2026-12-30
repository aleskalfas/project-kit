"""Schema validation: YAML schemas against JSON Schema companions + cross-file reference resolution.

Per the conventions in `.pkit/schemas/` + COR-018 / COR-019: every
capability YAML schema ships a companion JSON Schema at the side-by-side
path `<name>.schema.json`; cross-schema data references use the typed
token form `[<namespace>:<id>]`. This module discovers schema pairs,
validates each YAML against its companion via the `jsonschema` library
(shape pass), and resolves every typed-token reference against the ids
the target namespace holds (resolver pass).

Two passes run by default:

- **Shape** — does the YAML satisfy the JSON Schema's structural rules
  (required fields, types, patterns, enum constraints)? Implemented by
  jsonschema's Draft202012Validator.

- **Reference resolution** — for every value or key that matches the
  token pattern `^\\[<namespace>:<id>\\]$`, locate `<namespace>.schema.json`
  in the same directory, read the annotation that makes it the namespace's
  owner (`namespace_ownership`), and confirm `<id>` is among the ids
  `<namespace>.yaml` holds. Under `x-pkit-id-collection` (a JSON Pointer to
  the id-bearing collection) those are the collection's keys, or — for
  list-of-objects collections — each entry's `.id` field. Under a document
  schema's `x-pkit-entry-id` (a JSON Pointer to the document's own id) the
  YAML is its one document, and its id is the one (COR-029 point 6).
  Sibling-file scope: cross-directory resolution is not supported in v1.

Both passes contribute issues to the report. The resolver pass is
controlled by the `resolve` parameter (default True) so an author
mid-refactor can run shape-only via `pkit schemas validate --shape-only`.

A third check covers **pointered instances**: a YAML declaring an
external `$schema` (a `# yaml-language-server: $schema=<path>` directive
or a top-level `$schema:` key, per COR-023) that names a schema *other
than* its own companion. Such a YAML is an instance, not a schema
definition — COR-018's companion requirement does not reach it — but it
IS validated against the schema its pointer names, resolved relative to
the YAML's own directory. The shipped case is a process definition
pointed at the shared `.pkit/schemas/_defs/process.schema.json` contract:
without this check, a hand-edited definition is shape-checked by nothing.
Shape only; `validate_instance` documents why the resolver passes don't
apply to an instance.

Discovery: walks every schemas home — `<target_root>/.pkit/schemas/` (the core
area, first) and `<target_root>/.pkit/capabilities/*/schemas/` — for YAML
files; for each, looks for a sibling `<name>.schema.json`. A YAML
without a companion surfaces as an issue (per COR-018 the companion is
required). The validator can also operate on a specific path passed in
explicitly — useful for adopters running the validator against
non-capability data files that follow the same conventions. Both walks
classify identically, and both collect pointered instances alongside the
pairs.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Literal, cast

import click
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from project_kit import backbone_schemas, cli_render
from project_kit.validators import Finding, Outcome, Severity

_yaml = YAML(typ="safe")

# Matches a kebab-case namespace:id token wrapped in square brackets, per COR-019.
# Namespace and id are each kebab-case starting with a lowercase letter.
_TOKEN_PATTERN = re.compile(r"^\[([a-z][a-z0-9-]*):([a-z][a-z0-9-]*)\]$")

# Matches the leading `'<token>' does not match ` portion of a jsonschema
# pattern-mismatch error message *whose failing instance is a typed token*.
# Used to suppress these messages when the resolver pass has already
# explained the namespace mismatch at the same data location.
_SHAPE_TOKEN_NOMATCH_PATTERN = re.compile(r"^'\[[a-z][a-z0-9-]*:[a-z][a-z0-9-]*\]' does not match ")

# JSON Schema annotation declaring where a schema's id collection lives.
# The value is a JSON Pointer (RFC 6901) into the YAML data. e.g.,
# `"x-pkit-id-collection": "/types"` says ids are the keys (or .id fields)
# of the top-level `types` mapping.
_ID_COLLECTION_ANNOTATION = "x-pkit-id-collection"

# JSON Schema annotation by which a *document schema* — one whose file is
# itself one resource — owns a namespace, each document it describes being
# one entry (COR-029 point 6). The value is a JSON Pointer to the field that
# holds the document's own id, e.g. `"x-pkit-entry-id": "/id"`. A companion
# declares it in place of `x-pkit-id-collection`, never beside it.
_ENTRY_ID_ANNOTATION = "x-pkit-entry-id"

# The two annotations named together, for a message saying a companion
# declares neither and so owns no namespace.
NAMESPACE_OWNER_ANNOTATIONS = f"{_ID_COLLECTION_ANNOTATION!r} or {_ENTRY_ID_ANNOTATION!r}"

# JSON Schema annotation declaring that a mapping's keys reference ids in
# another namespace, without expressing the reference in token form at
# each key. Lives on a schema property whose value is a `type: object`
# (or `patternProperties`-shaped mapping). The resolver walks each key
# and confirms it exists in the named namespace.
#
# Example use in body-format.schema.json:
#   "issues": {
#     "type": "object",
#     "x-pkit-keys-from-namespace": "issue-types",
#     "patternProperties": {"^[a-z][a-z0-9-]*$": {...}}
#   }
#
# This lets authoring stay clean at the definition site (`issues.epic: {...}`
# instead of `issues."[issue-types:epic]": {...}`) without losing cross-
# file validation. Per COR-019's third refinement on mapping keys.
_KEYS_FROM_NAMESPACE_ANNOTATION = "x-pkit-keys-from-namespace"


@dataclass(frozen=True)
class SchemaPair:
    """A YAML schema paired with its JSON Schema companion."""

    yaml_path: Path
    companion_path: Path  # may not exist on disk; check is_file()


@dataclass(frozen=True)
class PointeredInstance:
    """A YAML instance bound to an external schema by a `$schema` pointer.

    Not a schema pair: the instance ships no companion of its own (per the
    companion-scope convention in `.pkit/schemas/README.md`), and is validated
    against the schema its pointer names.
    """

    yaml_path: Path
    declared_target: str  # the pointer exactly as written in the YAML
    schema_path: Path  # `declared_target` resolved against the YAML's own directory


@dataclass(frozen=True)
class ValidationIssue:
    """One finding from the validator — location + diagnosis."""

    location: str  # path-relative-to-target or "<path>:<json-pointer>"
    message: str


@dataclass(frozen=True)
class ValidationReport:
    """Outcome of a validation run."""

    pairs_checked: int = 0
    issues: tuple[ValidationIssue, ...] = field(default_factory=tuple)
    instances_checked: int = 0  # pointered instances validated against their target
    backbone_schemas_checked: int = 0  # lone companions under `.pkit/schemas/backbone/`

    @property
    def is_clean(self) -> bool:
        return not self.issues


# --- namespace ownership (COR-019, COR-029 point 6) ----------------------
#
# A companion makes its schema a namespace's owner in one of two forms: a
# collection of entries (`x-pkit-id-collection`), or a document that is
# itself one entry (`x-pkit-entry-id`). `namespace_ownership` and
# `namespace_entries` are the one reading of that, shared by every reader of
# a namespace's ids — this module's resolver and listings, the runtime API in
# `schemas.py`, the adopter-data pass in `data_validate.py` and the authoring
# commands — so no reader sees one form and misses the other.

NamespaceForm = Literal["collection", "document"]


@dataclass(frozen=True)
class NamespaceOwnership:
    """How a companion makes its schema a namespace's owner.

    `form` is `collection` under `x-pkit-id-collection`, whose pointer names
    the collection holding the namespace's entries, and `document` under
    `x-pkit-entry-id`, whose pointer names the field holding the document's
    own id. `pointer` is the declared JSON Pointer.
    """

    form: NamespaceForm
    pointer: str

    @property
    def annotation(self) -> str:
        """The annotation's name, for messages."""
        if self.form == "collection":
            return _ID_COLLECTION_ANNOTATION
        return _ENTRY_ID_ANNOTATION


def _declared_forms(companion: Any) -> list[tuple[NamespaceForm, str]]:
    """Each namespace annotation a parsed companion declares, as `(form, annotation)`."""
    if not isinstance(companion, dict):
        return []
    annotations = cast("dict[str, Any]", companion)
    forms: list[tuple[NamespaceForm, str]] = [
        ("collection", _ID_COLLECTION_ANNOTATION),
        ("document", _ENTRY_ID_ANNOTATION),
    ]
    return [(form, name) for form, name in forms if name in annotations]


def _declares_both_annotations(companion: Any) -> bool:
    """True when a parsed companion declares both annotations, which COR-029 point 6 forbids."""
    return len(_declared_forms(companion)) > 1


def namespace_ownership(companion: Any) -> NamespaceOwnership | str | None:
    """Read the annotation by which a companion makes its schema a namespace's owner.

    `companion` is the parsed companion JSON. Returns None when it declares
    neither annotation, so the schema owns no namespace. Returns a message,
    completing "the companion …", when it declares both, which COR-029 point
    6 forbids, or a pointer that is no string. Returns the ownership
    otherwise.
    """
    declared = _declared_forms(companion)
    if not declared:
        return None
    if len(declared) > 1:
        return (
            f"declares both {_ID_COLLECTION_ANNOTATION!r} and {_ENTRY_ID_ANNOTATION!r}. "
            f"A schema owns a namespace through a collection or through a document's "
            f"own id, never both (COR-029 point 6)"
        )
    form, name = declared[0]
    pointer = cast("dict[str, Any]", companion)[name]
    if not isinstance(pointer, str):
        return f"has non-string {name!r}: {pointer!r}"
    return NamespaceOwnership(form=form, pointer=pointer)


def namespace_entries(ownership: NamespaceOwnership, data: Any) -> list[tuple[str, Any]] | str:
    """The `(id, entry)` pairs one parsed YAML holds for its namespace, or why it holds none.

    A collection yields each mapping key with its value, or each list item's
    `id` with the item. A document yields its own id with the whole document:
    the id is read from the field the pointer names, never derived from the
    file's path or name. A document in which the pointer reaches no string
    is an error (COR-029 point 6). The message names the annotation and its
    pointer, and the caller names the file.
    """
    try:
        target = _resolve_json_pointer(data, ownership.pointer)
    except (KeyError, ValueError) as exc:
        if ownership.form == "document":
            return f"{ownership.annotation} pointer {ownership.pointer!r} reaches no string: {exc}"
        return f"{ownership.annotation} pointer {ownership.pointer!r} did not resolve: {exc}"
    if ownership.form == "document":
        if not isinstance(target, str):
            return (
                f"{ownership.annotation} pointer {ownership.pointer!r} reaches no string: "
                f"it holds {type(target).__name__}"
            )
        return [(target, data)]
    if isinstance(target, dict):
        mapping = cast("dict[Any, Any]", target)
        return [(str(key), value) for key, value in mapping.items()]
    if isinstance(target, list):
        entries: list[tuple[str, Any]] = []
        for item in cast("list[Any]", target):
            if isinstance(item, dict) and "id" in item:
                entry = cast("dict[str, Any]", item)
                entries.append((str(entry["id"]), entry))
        return entries
    return (
        f"{ownership.annotation} pointer {ownership.pointer!r} resolved to "
        f"{type(target).__name__}; expected mapping or list-of-objects-with-id"
    )


@dataclass(frozen=True)
class _NamespaceTarget:
    """Resolved target namespace: how its schema owns it + the set of valid ids."""

    namespace: str
    ownership: NamespaceOwnership
    valid_ids: frozenset[str]


@dataclass(frozen=True)
class SchemaSummary:
    """High-level info about one schema for `pkit schemas list` output."""

    owner: str  # the schemas home's owner: a capability name, or `core` for the core area
    name: str  # the YAML stem; also the namespace name when the schema owns one
    yaml_path: Path
    companion_path: Path
    has_companion: bool
    # True iff the companion declares x-pkit-id-collection or x-pkit-entry-id,
    # well-formed or not (a malformed one sets `load_error`).
    is_namespace_owner: bool
    ownership: NamespaceOwnership | None  # set when the declaration reads cleanly
    entry_ids: tuple[str, ...]  # populated only when is_namespace_owner
    load_error: str | None  # non-None if discovery hit a problem


@dataclass(frozen=True)
class NamespaceDetail:
    """Detailed info about a namespace for `pkit schemas show` output."""

    namespace: str
    owner: str  # a capability name, or `core` for the core schemas area
    yaml_path: Path
    companion_path: Path
    ownership: NamespaceOwnership
    entries: tuple[tuple[str, Any], ...]  # ordered (id, entry_data) tuples


@dataclass(frozen=True)
class TokenResolution:
    """Result of resolving a typed token to its target entry."""

    token: str
    namespace: str
    id: str
    yaml_path: Path
    companion_path: Path
    entry: Any  # the data at the target id (mapping value or list item)


# Cache entry for namespace lookups: either a successful resolution or an
# error message describing why the namespace couldn't be loaded. Cached per
# (schemas_dir, namespace) so multiple references hit one file system pass.
_NamespaceCacheEntry = _NamespaceTarget | str
_NamespaceCache = dict[tuple[Path, str], _NamespaceCacheEntry]


# The reserved owner name for the core schemas area (`.pkit/schemas/`) — the
# home for schemas a core subsystem owns, as opposed to a capability's
# `.pkit/capabilities/<capability>/schemas/`. `pkit new schema core <name>`
# stamps there; every other schemas verb resolves the same two homes through
# `schemas_home` / `iter_schema_homes` below, so a namespace the stamp wrote
# is one the sibling verbs can find (#879).
CORE_SCHEMAS_OWNER = "core"


def owner_label(owner: str) -> str:
    """Human-readable name of a schemas-home owner, for messages and porcelain.

    `core` reads as "core schemas area"; any other owner is a capability and
    reads as `capability '<name>'`. Keeps a broken core pair from being
    reported as "capability 'core'".
    """
    if owner == CORE_SCHEMAS_OWNER:
        return "core schemas area"
    return f"capability {owner!r}"


def schemas_home(target_root: Path, owner: str) -> Path:
    """The schemas directory an owner name denotes.

    `core` (`CORE_SCHEMAS_OWNER`) names the core schemas area
    `<target_root>/.pkit/schemas/`; any other value names a capability,
    `<target_root>/.pkit/capabilities/<owner>/schemas/`. The single place the
    owner-name → directory mapping lives, so the stamp, the read-side
    loaders, and the authoring verbs agree on where a namespace lives.
    """
    if owner == CORE_SCHEMAS_OWNER:
        return target_root / ".pkit" / "schemas"
    return target_root / ".pkit" / "capabilities" / owner / "schemas"


def iter_schema_homes(target_root: Path) -> Iterator[tuple[str, Path]]:
    """Yield `(owner, schemas_dir)` for every schemas home present on disk.

    The core schemas area first (owner `core`), then each installed
    capability's `schemas/` in sorted order. A home that does not exist is
    skipped, so a tree without `.pkit/schemas/` or without capabilities
    simply yields fewer homes.
    """
    core_dir = schemas_home(target_root, CORE_SCHEMAS_OWNER)
    if core_dir.is_dir():
        yield CORE_SCHEMAS_OWNER, core_dir
    capabilities_dir = target_root / ".pkit" / "capabilities"
    if not capabilities_dir.is_dir():
        return
    for cap_dir in sorted(capabilities_dir.iterdir()):
        schemas_dir = cap_dir / "schemas"
        if schemas_dir.is_dir():
            yield cap_dir.name, schemas_dir


def unknown_namespace_message(namespace: str) -> str:
    """The shared "namespace not found" sentence, naming both homes searched."""
    return (
        f"namespace {namespace!r} not found in the core schemas area "
        f"(.pkit/schemas/) or among installed capabilities "
        f"(.pkit/capabilities/*/schemas/)."
    )


def _iter_home_schema_yaml(target_root: Path) -> Iterator[Path]:
    """Yield every `*.yaml` directly under each schemas home, sorted per home."""
    for _owner, schemas_dir in iter_schema_homes(target_root):
        yield from sorted(schemas_dir.glob("*.yaml"))


def discover_schema_pairs(target_root: Path) -> list[SchemaPair]:
    """Discover all (YAML, companion) pairs under every schemas home.

    Walks `<target_root>/.pkit/schemas/*.yaml` (the core schemas area) and
    `<target_root>/.pkit/capabilities/*/schemas/*.yaml`. For each
    YAML, derives the expected companion path
    `<name>.schema.json` in the same directory. Returns the pair
    regardless of whether the companion exists; missing-companion is a
    validation issue, not a discovery failure.

    Non-schema YAML is excluded by the same `_is_schema_definition` test the
    path-scoped walk applies — the two walks classify identically, so a file
    the explicit-path run accepts can never fail the project-wide gate. Without
    that, an instance validated against a shared external schema (a process
    definition under `_defs/process.schema.json`, say) would be demanded a
    companion it categorically cannot have. Such an instance is not unchecked:
    `discover_pointered_instances` picks it up and it is validated against the
    schema its pointer names.
    """
    return [
        SchemaPair(yaml_path=p, companion_path=p.with_suffix(".schema.json"))
        for p in _iter_home_schema_yaml(target_root)
        if _is_schema_definition(p)
    ]


def discover_pointered_instances(target_root: Path) -> list[PointeredInstance]:
    """Discover every pointered instance under every schemas home.

    Same walk as `discover_schema_pairs` — the two partition the YAML under
    each schemas home: a file either is a schema definition
    (needs a companion) or declares an external `$schema` (is validated
    against it). Adopter-side data files outside that tree are
    `pkit data validate`'s surface (COR-023), not this one's.
    """
    return _pointered_instances(_iter_home_schema_yaml(target_root))


# Matches a `# yaml-language-server: $schema=<path>` directive comment (the
# IDE-side binding, per COR-023) anywhere in a YAML file's leading comment
# block. `<path>` is captured so we can tell a self-companion pointer
# (`<name>.schema.json`, which still requires the companion) from an external
# one (a shared/foreign schema, which means the YAML is an instance).
_LANGUAGE_SERVER_SCHEMA_PATTERN = re.compile(
    r"^\s*#\s*yaml-language-server:\s*\$schema\s*=\s*(?P<target>\S+)"
)

# How many leading lines of a YAML we scan for the language-server directive
# and a top-level `$schema:` key. The directive is a header comment by
# convention; a top-level key sits in the first data lines. Bounding the scan
# keeps the non-schema check cheap on large instance files.
_INSTANCE_MARKER_SCAN_LINES = 40

# Matches a URI scheme prefix (`https://`, `file://`) on a `$schema` pointer.
# A remote pointer names a schema this validator cannot read without network
# access, so it is exempt from the companion requirement (it is still an
# external pointer) but is not validated against. Kit-side spec always points
# at a local, repo-relative path.
_URL_SCHEME_PATTERN = re.compile(r"^[a-z][a-z0-9+.\-]*://", re.IGNORECASE)


def _companion_pointer_is_external(target: str, own_companion_name: str) -> bool:
    """True when a `$schema` pointer names something other than the YAML's own companion.

    A pointer at the side-by-side `<name>.schema.json` is the ordinary schema
    pair — the companion is still required. A pointer at any *other* schema
    (a shared `_defs/process.schema.json`, a capability's describing schema)
    marks the YAML as an *instance* validated against that external schema, so
    it needs no companion of its own.
    """
    # Compare on the basename so relative/absolute prefixes don't matter.
    return Path(target).name != own_companion_name


def _external_schema_target(yaml_path: Path) -> str | None:
    """The external `$schema` pointer a YAML declares, or None when it declares none.

    Two signals, either sufficient (per the `.pkit/schemas/` companion-scope
    convention + COR-023's IDE-directive form):

    - a `# yaml-language-server: $schema=<path>` directive comment, or
    - a top-level `$schema:` key,

    whose target is a schema *other than* this YAML's own
    `<name>.schema.json`. Such a YAML is an instance validated against the
    named schema, not a schema definition — so it requires no companion. The
    target is returned exactly as written so the caller can resolve it against
    the YAML's own directory (the form `pkit process new` stamps).

    Read failures are treated as "no external declaration": a genuinely broken
    file is left to surface as a normal validation issue rather than being
    silently excluded from the schema surface.
    """
    own_companion_name = yaml_path.with_suffix(".schema.json").name
    try:
        text = yaml_path.read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines()[:_INSTANCE_MARKER_SCAN_LINES]:
        m = _LANGUAGE_SERVER_SCHEMA_PATTERN.match(line)
        if m and _companion_pointer_is_external(m.group("target"), own_companion_name):
            return m.group("target")
        # Top-level `$schema:` key — column 0, no leading indent.
        stripped = line.rstrip()
        if stripped.startswith("$schema:") and not line[:1].isspace():
            target = stripped[len("$schema:") :].strip().strip("'\"")
            if target and _companion_pointer_is_external(target, own_companion_name):
                return target
    return None


def _as_pointered_instance(yaml_path: Path) -> PointeredInstance | None:
    """Classify a YAML as a pointered instance, resolving its pointer.

    Returns None when the YAML declares no external `$schema`, or when the
    pointer is remote (see `_URL_SCHEME_PATTERN`) — a remote target cannot be
    read offline, so it stays exempt from the companion requirement without
    being validated against. The pointer resolves relative to the YAML's own
    directory, which is how the stamp writes it.
    """
    target = _external_schema_target(yaml_path)
    if target is None or _URL_SCHEME_PATTERN.match(target):
        return None
    return PointeredInstance(
        yaml_path=yaml_path,
        declared_target=target,
        schema_path=yaml_path.parent / target,
    )


def _pointered_instances(yaml_paths: Iterator[Path]) -> list[PointeredInstance]:
    """Classify each YAML, keeping the pointered instances."""
    instances: list[PointeredInstance] = []
    for yaml_path in yaml_paths:
        instance = _as_pointered_instance(yaml_path)
        if instance is not None:
            instances.append(instance)
    return instances


def _is_schema_definition(yaml_path: Path) -> bool:
    """True when a YAML under a schemas tree is an actual schema definition.

    A YAML requires a companion JSON Schema (COR-018) only if it *is* a schema
    definition. Non-schema YAML — fixtures and instances that live alongside
    real schemas — is excluded via principled, project-neutral signals so the
    companion requirement doesn't fire on files that categorically can't have a
    companion:

    - **`examples/` material.** YAML under any `examples/` directory, or named
      `*-example.yaml`, is an instance/fixture — never a schema.
    - **Instances of an external schema.** YAML declaring a `$schema` pointer
      (language-server directive or top-level key) at a schema other than its
      own companion owns no companion of its own (e.g. process-definition YAMLs
      pointed at the shared `_defs/process.schema.json`). Exempt from the
      companion requirement, not from validation: `validate_instance` checks
      such a YAML against the schema its pointer names.

    Everything else is treated as a schema definition and must ship a
    companion — preserving the COR-018 check on genuine schema YAML.
    """
    if any(part == "examples" for part in yaml_path.parts):
        return False
    if yaml_path.stem.endswith("-example"):
        return False
    return _external_schema_target(yaml_path) is None


def _iter_path_yaml(path: Path) -> Iterator[Path]:
    """Yield every YAML under a directory, sorted, skipping companion side-cars."""
    for yaml_path in sorted(path.rglob("*.yaml")):
        # Skip companion side-cars and other generated files if any sneak in.
        if yaml_path.name.endswith(".schema.json"):
            continue
        yield yaml_path


def discover_schema_pairs_at(path: Path) -> list[SchemaPair]:
    """Discover schema pairs for a specific path (a file or a directory).

    If `path` is a YAML file, returns one pair — the path is taken to be a
    schema the caller means to validate — unless it declares an external
    `$schema`, which makes it an instance owning no companion (naming one
    explicitly must not demand a companion the file categorically cannot
    have). If it's a directory, walks it for schema-definition YAML —
    excluding non-schema YAML (fixtures under `examples/`, instances of an
    external `$schema`) via `_is_schema_definition` so the COR-018 companion
    requirement fires only on actual schemas. This keeps the directory walk
    aligned with `discover_schema_pairs`' convention that a schema is a direct
    `schemas/<name>.yaml` with a side-by-side companion; subdirectories
    (`examples/`, `_defs/`) hold non-schema material. Companion path is
    derived the same way in both branches.
    """
    if path.is_file() and path.suffix == ".yaml":
        if _external_schema_target(path) is not None:
            return []
        return [SchemaPair(yaml_path=path, companion_path=path.with_suffix(".schema.json"))]
    if path.is_dir():
        return [
            SchemaPair(yaml_path=p, companion_path=p.with_suffix(".schema.json"))
            for p in _iter_path_yaml(path)
            if _is_schema_definition(p)
        ]
    return []


def discover_pointered_instances_at(path: Path) -> list[PointeredInstance]:
    """Discover pointered instances for a specific path (a file or a directory)."""
    if path.is_file() and path.suffix == ".yaml":
        return _pointered_instances(iter([path]))
    if path.is_dir():
        return _pointered_instances(_iter_path_yaml(path))
    return []


def validate_pair(
    pair: SchemaPair,
    target_root: Path | None = None,
    *,
    resolve: bool = True,
    namespace_cache: _NamespaceCache | None = None,
    shared_registry: Registry | None = None,
) -> list[ValidationIssue]:
    """Validate one YAML against its companion + (by default) resolve token references.

    Two passes:
    - Shape — does the YAML satisfy the JSON Schema?
    - References (when `resolve=True`) — does every `[<namespace>:<id>]`
      token in the YAML resolve to a real id in the named namespace?

    `namespace_cache` is shared across pairs in a multi-pair run so each
    namespace is loaded once.

    `shared_registry`, if provided, is used directly (the caller has
    already loaded all sibling companions + the kit-wide _defs and
    reported any load failures). If None, this function builds a local
    registry — convenient for single-pair invocations.

    Returns the findings (empty = clean).
    """
    issues: list[ValidationIssue] = []
    yaml_rel = _rel(pair.yaml_path, target_root)
    companion_rel = _rel(pair.companion_path, target_root)

    # 1. Companion must exist.
    if not pair.companion_path.is_file():
        issues.append(
            ValidationIssue(
                location=yaml_rel,
                message=f"missing companion JSON Schema at {companion_rel} "
                f"(required per COR-018; every YAML schema ships a companion).",
            )
        )
        return issues

    # 2. Companion must parse + be a valid JSON Schema itself.
    schema, reason = _load_json_schema(pair.companion_path)
    if schema is None:
        assert reason is not None
        issues.append(ValidationIssue(location=companion_rel, message=f"companion is {reason}"))
        return issues

    # 3. YAML must parse.
    data, reason = _load_yaml_data(pair.yaml_path)
    if reason is not None:
        issues.append(ValidationIssue(location=yaml_rel, message=reason))
        return issues

    # 4. Shape pass — validate YAML against the JSON Schema. Build a
    # Registry so cross-file `$ref`s (e.g., to `_defs/refs.schema.json`
    # or a sibling companion that owns a namespace's narrowed pattern)
    # resolve at validation time per COR-019's single-source-of-truth
    # convention for shared $defs.
    if shared_registry is None:
        registry, registry_issues = _build_ref_registry(pair, target_root)
        issues.extend(registry_issues)
    else:
        registry = shared_registry
    issues.extend(_shape_issues(schema, data, registry, yaml_rel))

    # 5. The companion's namespace annotations, read as every reader of a
    # namespace's ids reads them. Declaring both is an error of this check
    # (COR-029 point 6); a pointer that is no string is left to the readers,
    # which report it where a reference or a listing reads the namespace.
    ownership = namespace_ownership(schema)
    if isinstance(ownership, str) and _declares_both_annotations(schema):
        issues.append(ValidationIssue(location=companion_rel, message=f"companion {ownership}."))

    # 6. Reference-resolution pass — walk every typed-token reference in
    # the YAML (value-position references), plus every mapping field
    # carrying an `x-pkit-keys-from-namespace` annotation (key-position
    # references). Both verify against the named namespace's ids. A
    # document schema's own YAML is its one document, so the id it holds
    # is read here as a resolver reads it.
    if resolve:
        if namespace_cache is None:
            namespace_cache = {}
        if isinstance(ownership, NamespaceOwnership) and ownership.form == "document":
            entries = namespace_entries(ownership, data)
            if isinstance(entries, str):
                issues.append(
                    ValidationIssue(
                        location=f"{yaml_rel}{ownership.pointer}", message=f"{entries}."
                    )
                )
        issues.extend(_resolve_references(pair, data, namespace_cache, yaml_rel))
        issues.extend(_resolve_key_references(pair, schema, data, namespace_cache, yaml_rel))
    # 7. Suppress shape pattern-mismatch issues where the resolver has
    # already explained the same data position with a more informative
    # message (e.g., a wrong-namespace token fires both checks; only the
    # resolver's "unresolved reference" message tells the user what's
    # actually wrong).
    return _dedup_pattern_when_resolver_covers(issues)


def _load_json_schema(schema_path: Path) -> tuple[dict | None, str | None]:
    """Read + meta-validate a JSON Schema file. Returns (schema, reason).

    Exactly one of the two is non-None. `reason` completes the sentence
    "<the file> is <reason>", so each caller names the file in the terms its
    own report uses — a pair's companion, an instance's declared target. The
    loader is shared with the backbone file schemas (ADR-056), which are lone
    companions read the same way.
    """
    return backbone_schemas.load_schema_document(schema_path)


def _load_yaml_data(yaml_path: Path) -> tuple[Any, str | None]:
    """Load a YAML document with dates stringified. Returns (data, reason).

    `reason` is a complete message (reported against the YAML's own path) when
    the load failed; None on success.
    """
    try:
        text = yaml_path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"could not read YAML: {exc}."
    try:
        raw = _yaml.load(text)
    except YAMLError as exc:
        return None, f"YAML parse error: {exc}"
    return _stringify_dates(raw), None


def _shape_issues(
    schema: dict, data: Any, registry: Registry, yaml_rel: str
) -> list[ValidationIssue]:
    """Run the JSON Schema shape pass; report each error at its data position."""
    validator = Draft202012Validator(schema, registry=registry)
    # `iter_errors` can raise `Unresolvable` when a `$ref` points at a
    # schema that's missing from the registry — typically because the
    # target file is missing or malformed. Catch it cleanly rather than
    # crashing with a stack trace.
    try:
        shape_errors = list(validator.iter_errors(data))
    except Unresolvable as exc:
        return [
            ValidationIssue(
                location=yaml_rel,
                message=f"cross-file $ref could not resolve: {exc.ref!r}. "
                f"The target schema may be missing, malformed, or lack the "
                f"referenced $defs entry. See sibling-companion issues above.",
            )
        ]
    issues: list[ValidationIssue] = []
    for error in sorted(shape_errors, key=lambda e: list(e.absolute_path)):
        # An unknown key is one finding per key, phrased by the shared renderer
        # (ADR-056 point 4); any other violation keeps the validator's message.
        for path, message in backbone_schemas.expand_schema_error(error):
            pointer = "/" + "/".join(path) if path else ""
            issues.append(ValidationIssue(location=f"{yaml_rel}{pointer}", message=message))
    return issues


def validate_instance(
    instance: PointeredInstance,
    target_root: Path | None = None,
    *,
    shared_registry: Registry | None = None,
) -> list[ValidationIssue]:
    """Validate one pointered instance against the schema its `$schema` names.

    Makes the pointer mean what it says: the YAML claims to conform to the
    schema it names, so the shape is checked against it. Findings report
    against the *instance's* path plus a JSON pointer into the offending
    position, exactly as `validate_pair` reports shape errors — the instance is
    what the author edits.

    A pointer whose target is missing, unreadable, not JSON, or not a valid
    Draft 2020-12 schema is a finding against the instance, not a skip: an
    author who declares a contract and mistypes its path has an unchecked file
    and no signal.

    Shape pass only. The typed-token (`_resolve_references`) and annotated-key
    (`_resolve_key_references`) passes are companion-pair concepts — COR-019
    scopes them to sibling files in the schema's own directory and keys them on
    the YAML's stem as its namespace. An instance has neither a namespace of
    its own nor namespace-owning siblings (a process definition sits beside
    other definitions, not beside namespace schemas), so running them would
    emit spurious unresolved-reference findings. Instance-side cross-file
    references are `pkit data validate`'s surface, resolved through the binding
    per COR-029.
    """
    issues: list[ValidationIssue] = []
    yaml_rel = _rel(instance.yaml_path, target_root)
    schema_rel = _rel(instance.schema_path, target_root)

    # 1. The declared target must exist, parse, and be a valid schema.
    if not instance.schema_path.is_file():
        return [
            ValidationIssue(
                location=yaml_rel,
                message=f"declared $schema {instance.declared_target!r} does not "
                f"resolve to a file (looked for {schema_rel}, relative to this "
                f"YAML's own directory).",
            )
        ]
    schema, reason = _load_json_schema(instance.schema_path)
    if schema is None:
        assert reason is not None
        return [
            ValidationIssue(
                location=yaml_rel,
                message=f"declared $schema {instance.declared_target!r} ({schema_rel}) is {reason}",
            )
        ]

    # 2. The instance itself must parse.
    data, reason = _load_yaml_data(instance.yaml_path)
    if reason is not None:
        return [ValidationIssue(location=yaml_rel, message=reason)]

    # 3. Shape pass against the declared schema. The registry covers the
    # target's own directory (its siblings + its own `$id`) and the kit-wide
    # `_defs/` library, so the target's cross-file `$ref`s resolve.
    if shared_registry is None:
        registry, registry_issues = _build_registry_for_paths(
            _collect_instance_registry_paths(instance, target_root),
            target_root,
            already_reported=set(),
        )
        issues.extend(registry_issues)
    else:
        registry = shared_registry
    issues.extend(_shape_issues(schema, data, registry, yaml_rel))
    return issues


def validate_all(target_root: Path, *, resolve: bool = True) -> ValidationReport:
    """Discover + validate every schema pair under target_root's schemas homes.

    Per COR-023 (superseding COR-022): there is no separate
    `bindings.yaml` file to validate — adopter-data binding patterns
    live in each schema YAML's optional `binds_to:` field and are
    validated implicitly by the schema's existing envelope. Schema
    pair validation plus pointered-instance validation (each instance
    against the schema its `$schema` names) is the surface here.

    Also runs the capability-fragment grant-token lint (ADR-021): for every
    installed capability's `permissions/grants.yaml`, each grant's privilege
    token must resolve to a privilege in the MERGED catalog, or the deny
    silently does not bind (the bare-vs-scoped fail-open hazard). This pass is
    scoped to the full project (it needs the manifest + merged catalog), so it
    runs only in the no-PATH `validate_all` gate, not in `validate_path`.

    And checks each adapter's support declaration, `.pkit/adapters/<name>/
    harness-support.yaml`, against `harness-support.schema.json` (COR-047
    point 2), and its description of the files its harness takes permissions from,
    `harness-permissions.json`, against `harness-permissions.schema.json` (ADR-126
    point 5), likewise only here.
    """
    report = _run_validation(
        discover_schema_pairs(target_root),
        discover_pointered_instances(target_root),
        target_root,
        resolve=resolve,
    )
    backbone_checked, backbone_issues = _load_check_backbone_schemas(target_root)
    fragment_issues = _lint_fragment_grant_tokens(target_root)
    support_issues = _check_adapter_support_declarations(target_root)
    description_issues = _check_adapter_permission_descriptions(target_root)
    return ValidationReport(
        pairs_checked=report.pairs_checked,
        issues=report.issues
        + tuple(backbone_issues)
        + tuple(fragment_issues)
        + tuple(support_issues)
        + tuple(description_issues),
        instances_checked=report.instances_checked,
        backbone_schemas_checked=backbone_checked,
    )


def outcome(target_root: Path) -> Outcome:
    """The `schemas` member of `pkit validate`: `validate_all`, both passes."""
    report = validate_all(target_root, resolve=True)
    summary = (
        f"{report.pairs_checked} schema pair(s), {report.instances_checked} instance(s), "
        f"{report.backbone_schemas_checked} backbone file schema(s) checked; "
        f"{len(report.issues)} error(s).",
    )
    findings = tuple(Finding(i.location, i.message) for i in report.issues)
    return Outcome(summary, findings + tuple(adapter_support_warnings(target_root)))


def _load_check_backbone_schemas(target_root: Path) -> tuple[int, list[ValidationIssue]]:
    """Load-check the backbone file schemas (ADR-056 Implications).

    `.pkit/schemas/backbone/` holds lone companions — schemas for files the
    backbone validates but does not author — so the pair walk never reaches
    them. Each `*.schema.json` there must parse as a valid Draft 2020-12
    schema; one that does not is reported against its own path. Returns
    (count checked, issues).
    """
    result = backbone_schemas.load_check(target_root)
    issues = [
        ValidationIssue(
            location=_rel(path, target_root),
            message=f"backbone file schema is {reason}",
        )
        for path, reason in result.failures
    ]
    return len(result.checked), issues


def _lint_fragment_grant_tokens(target_root: Path) -> list[ValidationIssue]:
    """Adapt the permissions module's fragment-grant-token lint to ValidationIssues.

    The lint itself (`permissions.lint_capability_fragment_grants`) lives with
    the permission code because it reuses the decision core's merge + token
    normaliser to agree with the runtime exactly (ADR-021); this wrapper maps
    its findings into the validation report so `pkit schemas validate` is the
    single gate the kit runs on capability-side spec.
    """
    from project_kit import permissions as perm

    issues: list[ValidationIssue] = []
    for finding in perm.lint_capability_fragment_grants(target_root):
        issues.append(
            ValidationIssue(
                location=_rel(finding.grants_path, target_root),
                message=f"grant token {finding.token!r}: {finding.fix_hint}",
            )
        )
    return issues


def _declared_adapters(target_root: Path) -> list[str]:
    """Each adapter folder that holds a support declaration, sorted."""
    from project_kit import harness_support

    adapters_dir = target_root / ".pkit" / "adapters"
    if not adapters_dir.is_dir():
        return []
    return [
        path.parent.name
        for path in sorted(adapters_dir.glob(f"*/{harness_support.DECLARATION}"))
        if path.is_file()
    ]


def _check_adapter_support_declarations(target_root: Path) -> list[ValidationIssue]:
    """Each adapter's support declaration (COR-047 point 2) against its schema. A
    missing declaration, or a requirement left unanswered, is no finding: silence
    resolves indeterminate (COR-047 point 3), which `pkit harness report`
    reports. The pointered-instance walk reaches no adapter folder, so the check
    is explicit; like the grant-token lint, only `validate_all` runs it."""
    from project_kit import harness_support

    issues: list[ValidationIssue] = []
    for adapter in _declared_adapters(target_root):
        rel = _rel(harness_support.declaration_path(target_root, adapter), target_root)
        for pointer, message in harness_support.shape_problems(target_root, adapter):
            issues.append(ValidationIssue(location=f"{rel}{pointer}", message=message))
    return issues


def _check_adapter_permission_descriptions(target_root: Path) -> list[ValidationIssue]:
    """Each adapter's description of its harness's permission files (ADR-126 point 5)
    against its schema, whether or not it names the schema itself. A missing description
    is no finding: the reading of a change then says that nobody can tell."""
    from project_kit.delegation.permission_signs import DESCRIPTION_FILE, DESCRIPTION_SCHEMA

    schema = target_root / DESCRIPTION_SCHEMA
    return [
        issue
        for path in sorted((target_root / ".pkit" / "adapters").glob(f"*/{DESCRIPTION_FILE}"))
        for issue in validate_instance(
            PointeredInstance(path, DESCRIPTION_SCHEMA, schema), target_root
        )
    ]


def adapter_support_warnings(target_root: Path) -> list[Finding]:
    """A warning for each answer an adapter's support declaration gives to a
    requirement the core does not declare: retired, or newer than this backbone.
    A warning, not an error, so an upgrade that retires a requirement does not
    fail a project whose own adapter still answers it."""
    from project_kit import harness_support

    declared = _declared_adapters(target_root)
    if not declared:
        return []
    try:
        known = harness_support.requirements(target_root)
    except harness_support.SupportError as exc:
        return [Finding(harness_support.REQUIREMENTS_FILE.as_posix(), str(exc))]
    findings: list[Finding] = []
    for adapter in declared:
        rel = _rel(harness_support.declaration_path(target_root, adapter), target_root)
        for rid in harness_support.unknown_answers(target_root, adapter, known):
            findings.append(
                Finding(
                    f"{rel}/requirements/{rid}",
                    f"answers {rid!r}, which the core does not declare "
                    f"({harness_support.REQUIREMENTS_FILE.as_posix()}): retired, or newer "
                    "than this backbone. Remove the answer, or upgrade.",
                    Severity.WARNING,
                )
            )
    return findings


def validate_path(
    path: Path, target_root: Path | None = None, *, resolve: bool = True
) -> ValidationReport:
    """Validate the YAML schemas + pointered instances at a path (file or directory)."""
    return _run_validation(
        discover_schema_pairs_at(path),
        discover_pointered_instances_at(path),
        target_root,
        resolve=resolve,
    )


def _checked_summary(report: ValidationReport) -> str:
    """ "N schema(s)" — plus " and M instance(s)" when any were checked."""
    summary = f"{report.pairs_checked} schema(s)"
    if report.instances_checked:
        summary += f" and {report.instances_checked} instance(s)"
    if report.backbone_schemas_checked:
        summary += f" and {report.backbone_schemas_checked} backbone file schema(s)"
    return summary


def print_report(report: ValidationReport) -> None:
    """Render the report to stdout (and stderr for issues), in the style of `pkit refs validate`."""
    if report.is_clean:
        if report.pairs_checked == 0 and report.instances_checked == 0:
            click.echo("  No schemas found to validate.")
        else:
            click.echo(
                "  "
                + cli_render.style(
                    "strong", f"Validated {_checked_summary(report)}. All checks passed."
                )
            )
        return

    click.echo(
        "  "
        + cli_render.style(
            "strong", f"{len(report.issues)} issue(s) found across {_checked_summary(report)}:"
        )
    )
    for issue in report.issues:
        click.echo(f"    {issue.location}")
        click.echo(f"      → {issue.message}")


def _run_validation(
    pairs: list[SchemaPair],
    instances: list[PointeredInstance],
    target_root: Path | None,
    *,
    resolve: bool = True,
) -> ValidationReport:
    # Build the registry once for the whole run. Schema-load failures
    # become issues against their own paths, reported once each rather
    # than once per consumer pair.
    registry, registry_issues = _build_shared_registry(pairs, instances, target_root)
    all_issues: list[ValidationIssue] = list(registry_issues)
    # Cache namespace targets across pairs so loading `issue-types.yaml`
    # once serves every schema that references it.
    namespace_cache: _NamespaceCache = {}
    for pair in pairs:
        all_issues.extend(
            validate_pair(
                pair,
                target_root=target_root,
                resolve=resolve,
                namespace_cache=namespace_cache,
                shared_registry=registry,
            )
        )
    for instance in instances:
        all_issues.extend(
            validate_instance(instance, target_root=target_root, shared_registry=registry)
        )
    return ValidationReport(
        pairs_checked=len(pairs),
        issues=tuple(all_issues),
        instances_checked=len(instances),
    )


def _rel(path: Path, target_root: Path | None) -> str:
    """Render a path relative to target_root when possible; otherwise absolute."""
    if target_root is None:
        return str(path)
    try:
        return str(path.relative_to(target_root))
    except ValueError:
        return str(path)


def _stringify_dates(obj: Any) -> Any:
    """Coerce date / datetime values to ISO strings so jsonschema's `format: date` matches.

    YAML's `2026-05-20` parses to a `datetime.date` object; jsonschema's
    `format: date` expects a string. Convert recursively before
    validation. Other types pass through unchanged.
    """
    if isinstance(obj, dict):
        return {k: _stringify_dates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_stringify_dates(x) for x in obj]
    if isinstance(obj, _dt.date):
        return obj.isoformat()
    return obj


# --- issue post-processing ----------------------------------------------


def _dedup_pattern_when_resolver_covers(
    issues: list[ValidationIssue],
) -> list[ValidationIssue]:
    """Drop shape pattern-mismatch issues already explained by the resolver.

    When a schema's field uses a narrowed token pattern (e.g.,
    `^\\[issue-types:[a-z][a-z0-9-]*\\]$`) and the YAML has a typed
    token from a different namespace, both passes fire at the same
    data position:

    - Shape pass: `'[unknownns:task]' does not match '^\\[issue-types:...$'`
    - Resolver pass: `unresolved reference '[unknownns:task]': sibling
      companion 'unknownns.schema.json' not found ...`

    Both are correct, but the resolver one is strictly more informative
    — it names the namespace conflict and tells the user where the
    missing sibling should live. The shape one just says "doesn't match
    pattern." Drop it.

    Only suppresses shape errors when:
    1. A resolver `unresolved reference` issue covers the same location.
    2. The shape error's failing instance is itself a typed token.

    Non-token pattern errors (e.g., a malformed kebab-case id, a wrong-
    shape free-form string) survive untouched.
    """
    resolver_covered = {
        issue.location for issue in issues if issue.message.startswith("unresolved reference")
    }
    if not resolver_covered:
        return issues
    return [
        issue
        for issue in issues
        if not (
            issue.location in resolver_covered and _SHAPE_TOKEN_NOMATCH_PATTERN.match(issue.message)
        )
    ]


# --- cross-file $ref resolution (shape pass) ---------------------------


def _build_ref_registry(
    pair: SchemaPair, target_root: Path | None
) -> tuple[Registry, list[ValidationIssue]]:
    """Build a Registry covering every JSON Schema relevant to this pair.

    A companion's `$ref` may point at:
    - Its own `$defs` (handled natively — same-file resolution).
    - A sibling companion in the same dir (e.g., a consumer of the
      `issue-types` namespace references `issue-types.schema.json#/$defs/
      issue_type_ref` — the namespace owner publishes its narrowed
      reference pattern in its own `$defs`).
    - The kit-wide shared library at `<target_root>/.pkit/schemas/_defs/
      refs.schema.json` — generic patterns (`reference_token`, `source`)
      that recur across capabilities.

    Each schema in scope registers under its `$id` so relative URIs
    (`issue-types.schema.json#/$defs/issue_type_ref`) resolve cleanly.

    Returns (Registry, issues). Schemas that fail to load surface as
    issues against their own path — the caller decides whether to
    report them (typically once per scan).
    """
    return _build_registry_for_paths(
        _collect_registry_paths(pair, target_root),
        target_root,
        already_reported=set(),
    )


def _build_shared_registry(
    pairs: list[SchemaPair],
    instances: list[PointeredInstance],
    target_root: Path | None,
) -> tuple[Registry, list[ValidationIssue]]:
    """Build one registry covering every schema in scope for a whole run.

    Used at the top of a multi-pair run so schema-load failures are
    reported once each rather than once per consumer pair.
    """
    paths: list[Path] = []
    seen: set[Path] = set()
    groups = [_collect_registry_paths(pair, target_root) for pair in pairs]
    groups += [_collect_instance_registry_paths(instance, target_root) for instance in instances]
    for group in groups:
        for p in group:
            if p not in seen:
                seen.add(p)
                paths.append(p)
    return _build_registry_for_paths(paths, target_root, already_reported=set())


def _collect_registry_paths(pair: SchemaPair, target_root: Path | None) -> list[Path]:
    """All `.schema.json` files relevant to a pair's `$ref` resolution."""
    paths = sorted(pair.yaml_path.parent.glob("*.schema.json"))
    paths.extend(_kit_defs_schema_paths(target_root))
    return paths


def _collect_instance_registry_paths(
    instance: PointeredInstance, target_root: Path | None
) -> list[Path]:
    """All `.schema.json` files relevant to a pointered instance's `$ref` resolution.

    The declared target's own directory — so the target's `$id` self-references
    and its siblings (`_defs/refs.schema.json` next to `_defs/process.schema.json`)
    resolve — plus the kit-wide shared `_defs/` library.
    """
    paths = sorted(instance.schema_path.parent.glob("*.schema.json"))
    paths.extend(_kit_defs_schema_paths(target_root))
    return paths


def _kit_defs_schema_paths(target_root: Path | None) -> list[Path]:
    """The kit-wide shared `$defs` library at `<target_root>/.pkit/schemas/_defs/`."""
    if target_root is None:
        return []
    defs_dir = target_root / ".pkit" / "schemas" / "_defs"
    if not defs_dir.is_dir():
        return []
    return sorted(defs_dir.glob("*.schema.json"))


def _build_registry_for_paths(
    paths: list[Path],
    target_root: Path | None,
    already_reported: set[Path],
) -> tuple[Registry, list[ValidationIssue]]:
    """Load each schema into a Registry; collect issues for any that fail to load."""
    registry = Registry()
    issues: list[ValidationIssue] = []
    for schema_path in paths:
        registry, issue = _try_add_to_registry(registry, schema_path, target_root)
        if issue is not None and schema_path not in already_reported:
            issues.append(issue)
            already_reported.add(schema_path)
    return registry, issues


def _try_add_to_registry(
    registry: Registry, schema_path: Path, target_root: Path | None
) -> tuple[Registry, ValidationIssue | None]:
    """Try to add one schema. Return the (possibly unchanged) registry plus any load issue."""
    schema_rel = _rel(schema_path, target_root)
    try:
        text = schema_path.read_text(encoding="utf-8")
    except OSError as exc:
        return registry, ValidationIssue(
            location=schema_rel,
            message=f"could not read sibling companion: {exc}.",
        )
    try:
        schema = json.loads(text)
    except json.JSONDecodeError as exc:
        return registry, ValidationIssue(
            location=schema_rel,
            message=f"sibling companion is not valid JSON (cross-file $ref into it "
            f"will fail): {exc.msg} at line {exc.lineno} col {exc.colno}.",
        )
    uri = schema.get("$id", schema_path.name)
    try:
        resource = Resource.from_contents(schema, default_specification=DRAFT202012)
    except Exception as exc:  # referencing's surface is broad
        return registry, ValidationIssue(
            location=schema_rel,
            message=f"sibling companion could not be loaded as a Draft 2020-12 "
            f"JSON Schema resource: {exc}",
        )
    return registry.with_resource(uri=uri, resource=resource), None


# --- reference resolution (COR-019) -------------------------------------


def _resolve_references(
    pair: SchemaPair,
    data: Any,
    namespace_cache: _NamespaceCache,
    yaml_rel: str,
) -> list[ValidationIssue]:
    """Walk every typed-token in `data`, emit issues for any that don't resolve."""
    issues: list[ValidationIssue] = []
    schemas_dir = pair.yaml_path.parent
    own_namespace = pair.yaml_path.stem
    for token, namespace, id_value, location_pointer in _walk_tokens(data):
        # Self-namespace reference — should be bare per COR-019. Flag it,
        # because shape validation alone won't catch it (the token regex
        # matches the schema's own namespace just like any other).
        if namespace == own_namespace:
            issues.append(
                ValidationIssue(
                    location=f"{yaml_rel}{location_pointer}",
                    message=f"reference {token!r} targets the same schema; "
                    f"intra-schema references must be bare (per COR-019).",
                )
            )
            continue
        cache_key = (schemas_dir, namespace)
        if cache_key not in namespace_cache:
            namespace_cache[cache_key] = _load_namespace_target(schemas_dir, namespace)
        result = namespace_cache[cache_key]
        if isinstance(result, str):
            issues.append(
                ValidationIssue(
                    location=f"{yaml_rel}{location_pointer}",
                    message=f"unresolved reference {token!r}: {result}",
                )
            )
            continue
        if id_value not in result.valid_ids:
            issues.append(
                ValidationIssue(
                    location=f"{yaml_rel}{location_pointer}",
                    message=f"unresolved reference {token!r}: id {id_value!r} "
                    f"not found in namespace {namespace!r}.",
                )
            )
    return issues


def _walk_tokens(data: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[str, str, str, str]]:
    """Yield (token, namespace, id, location_pointer) for every token-shaped string.

    Walks both keys and values. `location_pointer` is a JSON-Pointer-style
    string (with leading `/`) for value positions, or `/<parent>/(key)<token>`
    for keys, so reports distinguish key-position from value-position
    references.
    """
    if isinstance(data, dict):
        for k, v in data.items():
            key_str = str(k)
            if _TOKEN_PATTERN.match(key_str):
                m = _TOKEN_PATTERN.match(key_str)
                assert m is not None
                pointer = "/" + "/".join(path) + ("/" if path else "") + f"(key){key_str}"
                yield key_str, m.group(1), m.group(2), pointer
            yield from _walk_tokens(v, (*path, key_str))
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            yield from _walk_tokens(item, (*path, str(idx)))
    elif isinstance(data, str):
        m = _TOKEN_PATTERN.match(data)
        if m:
            pointer = "/" + "/".join(path) if path else ""
            yield data, m.group(1), m.group(2), pointer


def _load_namespace_target(schemas_dir: Path, namespace: str) -> _NamespaceCacheEntry:
    """Load a target namespace's ids. Returns the resolved target or an error string."""
    companion = schemas_dir / f"{namespace}.schema.json"
    yaml_file = schemas_dir / f"{namespace}.yaml"
    if not companion.is_file():
        return (
            f"sibling companion {companion.name!r} not found "
            f"(expected at {schemas_dir.name}/{companion.name})"
        )
    try:
        schema = json.loads(companion.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return f"sibling companion {companion.name!r} not valid JSON: {exc.msg}"
    ownership = namespace_ownership(schema)
    if ownership is None:
        return (
            f"sibling companion {companion.name!r} missing the annotation that makes "
            f"it the namespace's owner, {NAMESPACE_OWNER_ANNOTATIONS} "
            f"(required for cross-file resolution)"
        )
    if isinstance(ownership, str):
        return f"sibling companion {companion.name!r} {ownership}"
    if not yaml_file.is_file():
        return (
            f"sibling data file {yaml_file.name!r} not found at {schemas_dir.name}/{yaml_file.name}"
        )
    try:
        yaml_data = _yaml.load(yaml_file.read_text(encoding="utf-8"))
    except YAMLError as exc:
        return f"sibling data file {yaml_file.name!r} unparseable: {exc}"
    entries = namespace_entries(ownership, _stringify_dates(yaml_data))
    if isinstance(entries, str):
        return f"{entries} (declared in {companion.name!r}, read in {yaml_file.name!r})"
    return _NamespaceTarget(
        namespace=namespace,
        ownership=ownership,
        valid_ids=frozenset(entry_id for entry_id, _entry in entries),
    )


def _walk_keys_from_namespace(
    schema: Any, data_pointer: tuple[str, ...] = ()
) -> Iterator[tuple[tuple[str, ...], str]]:
    """Walk a JSON Schema for `x-pkit-keys-from-namespace` annotations.

    Yields (data_path, namespace) for each annotation found. `data_path`
    is the chain of property names from the schema root to the annotated
    field; the resolver navigates to that path in the YAML data and
    validates each key in the resulting mapping against the named
    namespace.

    Walks through `properties` chains. Other JSON Schema keywords
    (`patternProperties`, `additionalProperties`, `items`, `oneOf`,
    `anyOf`, etc.) are not traversed in v1 — direct property nesting
    covers every case in the kit's current schemas. Extend when needed.
    """
    if not isinstance(schema, dict):
        return
    ns = schema.get(_KEYS_FROM_NAMESPACE_ANNOTATION)
    if isinstance(ns, str):
        yield data_pointer, ns
    properties = schema.get("properties")
    if isinstance(properties, dict):
        for prop_name, prop_schema in properties.items():
            yield from _walk_keys_from_namespace(prop_schema, (*data_pointer, prop_name))


def _resolve_key_references(
    pair: SchemaPair,
    schema: dict,
    data: Any,
    namespace_cache: _NamespaceCache,
    yaml_rel: str,
) -> list[ValidationIssue]:
    """Walk every field tagged with `x-pkit-keys-from-namespace` and validate its keys."""
    issues: list[ValidationIssue] = []
    schemas_dir = pair.yaml_path.parent
    own_namespace = pair.yaml_path.stem
    for data_path, namespace in _walk_keys_from_namespace(schema):
        # Navigate to the data at the annotated path. Missing or wrong-
        # shape data is the shape pass's concern; we skip silently here.
        node: Any = data
        for part in data_path:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                node = None
                break
        if not isinstance(node, dict):
            continue
        path_str = "/" + "/".join(data_path) if data_path else ""
        if namespace == own_namespace:
            # Annotating a field whose keys reference the schema's own
            # namespace is wrong — the file IS the namespace declaration
            # and shouldn't reference itself via annotation.
            issues.append(
                ValidationIssue(
                    location=f"{yaml_rel}{path_str}",
                    message="x-pkit-keys-from-namespace targets the schema's own namespace; "
                    "remove the annotation (per COR-019).",
                )
            )
            continue
        cache_key = (schemas_dir, namespace)
        if cache_key not in namespace_cache:
            namespace_cache[cache_key] = _load_namespace_target(schemas_dir, namespace)
        result = namespace_cache[cache_key]
        if isinstance(result, str):
            issues.append(
                ValidationIssue(
                    location=f"{yaml_rel}{path_str}",
                    message=f"x-pkit-keys-from-namespace {namespace!r}: {result}",
                )
            )
            continue
        for key in node:
            key_str = str(key)
            if key_str not in result.valid_ids:
                issues.append(
                    ValidationIssue(
                        location=f"{yaml_rel}{path_str}/{key_str}",
                        message=f"key {key_str!r} not found in namespace {namespace!r} "
                        f"(declared via x-pkit-keys-from-namespace).",
                    )
                )
    return issues


def _resolve_json_pointer(data: Any, pointer: str) -> Any:
    """Resolve a JSON Pointer (RFC 6901) against a parsed YAML/JSON document.

    Raises KeyError if any step fails, ValueError if the pointer is malformed.
    """
    if pointer == "":
        return data
    if not pointer.startswith("/"):
        raise ValueError(f"JSON Pointer must start with '/': {pointer!r}")
    parts = pointer[1:].split("/")
    # RFC 6901 escapes: `~1` -> `/`, `~0` -> `~`.
    parts = [p.replace("~1", "/").replace("~0", "~") for p in parts]
    current = data
    for part in parts:
        if isinstance(current, dict):
            if part not in current:
                raise KeyError(f"step {part!r} not found in mapping")
            current = current[part]
        elif isinstance(current, list):
            try:
                idx = int(part)
            except ValueError as exc:
                raise KeyError(f"step {part!r} is not an integer index for list") from exc
            if idx < 0 or idx >= len(current):
                raise KeyError(f"step {part!r} out of range for list of length {len(current)}")
            current = current[idx]
        else:
            raise KeyError(f"cannot traverse {type(current).__name__} at step {part!r}")
    return current


# --- discovery + summary (for `pkit schemas list / show / resolve`) ----


def summarize_schemas(target_root: Path) -> list[SchemaSummary]:
    """Walk every schemas home and produce a summary of every schema.

    For each `*.yaml` under a schemas home (see `iter_schema_homes`),
    derives whether the schema owns a namespace (its companion declares
    `x-pkit-id-collection`, or `x-pkit-entry-id` for a document schema) and,
    if so, the set of ids its YAML holds. Schemas with load issues surface
    the error in `load_error` instead of crashing the walk. The summary's
    `owner` is the home's owner name — `core` for the core schemas area.
    """
    return [
        _summarize_one(owner, yaml_path)
        for owner, schemas_dir in iter_schema_homes(target_root)
        for yaml_path in sorted(schemas_dir.glob("*.yaml"))
    ]


def _summarize_one(owner: str, yaml_path: Path) -> SchemaSummary:
    """Build a `SchemaSummary` for one YAML schema."""
    companion = yaml_path.with_suffix(".schema.json")
    base = SchemaSummary(
        owner=owner,
        name=yaml_path.stem,
        yaml_path=yaml_path,
        companion_path=companion,
        has_companion=companion.is_file(),
        is_namespace_owner=False,
        ownership=None,
        entry_ids=(),
        load_error=None,
    )
    if not base.has_companion:
        return replace(base, load_error="companion JSON Schema missing")
    try:
        schema = json.loads(companion.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return replace(base, load_error=f"companion not valid JSON: {exc.msg}")
    ownership = namespace_ownership(schema)
    if ownership is None:
        return base
    if isinstance(ownership, str):
        return replace(base, is_namespace_owner=True, load_error=f"companion {ownership}")
    owned = replace(base, is_namespace_owner=True, ownership=ownership)
    try:
        data = _yaml.load(yaml_path.read_text(encoding="utf-8"))
    except YAMLError as exc:
        return replace(owned, load_error=f"YAML parse error: {exc}")
    entries = namespace_entries(ownership, _stringify_dates(data))
    if isinstance(entries, str):
        return replace(owned, load_error=entries)
    return replace(owned, entry_ids=tuple(sorted(entry_id for entry_id, _entry in entries)))


def detail_namespace(target_root: Path, namespace: str) -> NamespaceDetail | str:
    """Locate one namespace and return ordered (id, data) entries — or an error string."""
    summaries = summarize_schemas(target_root)
    matches = [s for s in summaries if s.name == namespace and s.is_namespace_owner]
    if not matches:
        owners = sorted({s.name for s in summaries if s.is_namespace_owner})
        avail = ", ".join(owners) if owners else "(none)"
        return f"{unknown_namespace_message(namespace)} Available namespaces: {avail}."
    if len(matches) > 1:
        locs = ", ".join(f"{m.owner}/{m.name}" for m in matches)
        return f"namespace {namespace!r} is ambiguous — declared by multiple owners: {locs}."
    summary = matches[0]
    if summary.load_error:
        return f"namespace {namespace!r}: {summary.load_error}"
    assert summary.ownership is not None
    data = _stringify_dates(_yaml.load(summary.yaml_path.read_text(encoding="utf-8")))
    entries = namespace_entries(summary.ownership, data)
    if isinstance(entries, str):
        return f"namespace {namespace!r}: {entries}"
    return NamespaceDetail(
        namespace=summary.name,
        owner=summary.owner,
        yaml_path=summary.yaml_path,
        companion_path=summary.companion_path,
        ownership=summary.ownership,
        entries=tuple(entries),
    )


def resolve_token_to_target(target_root: Path, token: str) -> TokenResolution | str:
    """Parse a typed token + locate its target entry. Returns the resolution or an error string."""
    m = _TOKEN_PATTERN.match(token)
    if m is None:
        return (
            f"not a typed token: {token!r}. Expected shape `[<namespace>:<id>]` "
            f"with both halves kebab-case."
        )
    namespace, id_value = m.group(1), m.group(2)
    detail = detail_namespace(target_root, namespace)
    if isinstance(detail, str):
        return detail
    for entry_id, entry_data in detail.entries:
        if entry_id == id_value:
            return TokenResolution(
                token=token,
                namespace=namespace,
                id=id_value,
                yaml_path=detail.yaml_path,
                companion_path=detail.companion_path,
                entry=entry_data,
            )
    known = ", ".join(eid for eid, _ in detail.entries[:8])
    suffix = (
        f" Known ids: {known}"
        + (f", ... +{len(detail.entries) - 8} more." if len(detail.entries) > 8 else ".")
        if detail.entries
        else " (namespace has no entries)."
    )
    return f"id {id_value!r} not found in namespace {namespace!r}.{suffix}"


# --- rendering (CLI helpers) ------------------------------------------


def print_schema_list(summaries: list[SchemaSummary]) -> None:
    """Render the schema list grouped by owner (the core area, then each capability)."""
    if not summaries:
        click.echo("  No schemas found under .pkit/schemas/ or .pkit/capabilities/*/schemas/.")
        return
    by_owner: dict[str, list[SchemaSummary]] = {}
    for s in summaries:
        by_owner.setdefault(s.owner, []).append(s)
    click.echo()
    for owner in sorted(by_owner):
        heading = "core schemas area" if owner == CORE_SCHEMAS_OWNER else f"capability: {owner}"
        click.echo("  " + cli_render.style("heading", heading))
        for s in sorted(by_owner[owner], key=lambda x: x.name):
            if s.load_error:
                click.echo(f"    {s.name:24}  ERROR: {s.load_error}")
            elif s.is_namespace_owner:
                shown = ", ".join(s.entry_ids[:6])
                suffix = f", ... +{len(s.entry_ids) - 6} more" if len(s.entry_ids) > 6 else ""
                click.echo(f"    {s.name:24}  {len(s.entry_ids):>2} entr(ies): {shown}{suffix}")
            else:
                click.echo(f"    {s.name:24}  (consumer — no namespace declared)")
        click.echo()


def print_namespace_detail(detail: NamespaceDetail, target_root: Path | None = None) -> None:
    """Render one namespace's entries (ordered, with one-line summaries)."""
    click.echo()
    click.echo(cli_render.style("title", f"Namespace: {detail.namespace}"))
    owner = "core schemas area" if detail.owner == CORE_SCHEMAS_OWNER else detail.owner
    click.echo(f"  Owner:      {owner}")
    click.echo(f"  YAML:       {_rel(detail.yaml_path, target_root)}")
    click.echo(f"  Companion:  {_rel(detail.companion_path, target_root)}")
    label = "Collection:" if detail.ownership.form == "collection" else "Entry id:"
    click.echo(f"  {label:<11} {detail.ownership.pointer}  ({len(detail.entries)} entry/ies)")
    click.echo()
    click.echo("  " + cli_render.style("heading", "Entries:"))
    for entry_id, entry_data in detail.entries:
        # One-line summary: pick role / description / title if present.
        summary_text = ""
        if isinstance(entry_data, dict):
            for field_name in ("role", "description", "title"):
                value = entry_data.get(field_name)
                if isinstance(value, str) and value.strip():
                    summary_text = value.strip().split("\n", 1)[0].strip()
                    break
        if summary_text:
            shown = summary_text if len(summary_text) <= 70 else summary_text[:67] + "..."
            click.echo(f"    {entry_id:22}  {shown}")
        else:
            click.echo(f"    {entry_id}")
    click.echo()


def print_token_resolution(resolution: TokenResolution, target_root: Path | None = None) -> None:
    """Render a token-resolution result."""
    click.echo()
    click.echo(cli_render.style("title", f"Token: {resolution.token}"))
    click.echo(f"  Namespace: {resolution.namespace}")
    click.echo(f"  Id:        {resolution.id}")
    click.echo(f"  Source:    {_rel(resolution.yaml_path, target_root)}")
    click.echo()
    click.echo("  " + cli_render.style("heading", "Entry:"))
    if isinstance(resolution.entry, (dict, list)):
        from io import StringIO

        yaml_writer = YAML()
        yaml_writer.default_flow_style = False
        buf = StringIO()
        yaml_writer.dump(resolution.entry, buf)
        for line in buf.getvalue().splitlines():
            click.echo(f"    {line}")
    else:
        click.echo(f"    {resolution.entry}")
    click.echo()
