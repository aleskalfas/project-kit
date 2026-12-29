"""Authoring scaffolds for `pkit new adapter / migration / area / capability`.

Each function stamps the contract its owning record fixes (COR-005 for
adapters, COR-010 for migrations, COR-011 for areas, COR-017 for
capabilities) and wires the result into the manifest layer where
applicable. The conversational layer — slug choice, body drafting,
discipline self-checks — is each paired skill's job (per COR-005's
"Skill / command pairing"); these functions are the deterministic
stamp underneath.

Design parallels `project_kit.decisions.stamp_decision`: each helper
returns the stamped path (or directory) and raises `click.ClickException`
for any user-facing precondition failure (invalid slug, missing
prerequisite, name collision). All writes are synchronous; no dry-run
mode (one-shot scaffolds are not destructive — a stray run leaves a
fresh directory the author can `rm -rf` if they didn't mean to).

A migration of the backbone, or of a capability, is refused where its folder
arrives in the project as a synced copy (`_refuse_synced_migrations`). The
area, adapter and capability scaffolds make a tree no sync writes, so they ask
nothing.
"""

from __future__ import annotations

import re
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import click

from project_kit import default_branch, lifecycle_ownership
from project_kit.capabilities import (
    refuse_name_held_by_other_kind,
    refuse_reserved_capability_name,
)
from project_kit.changesets import BACKBONE
from project_kit.dispatcher import static_command_names
from project_kit.friction_git import SHORT, CommitTree, run_git
from project_kit.manifest import (
    ComponentRegistryEntry,
    read_backbone_manifest,
    read_kit_version,
    write_backbone_manifest,
)
from project_kit.migrations import (
    MigrationTarget,
    migration_target,
    minor_of,
    recorded_version,
    tier_subject,
    version_cell,
    version_folders,
)

_SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_AREA_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.0$")

AreaVariant = Literal["universal", "adapter-umbrella", "specialized"]
MigrationTier = Literal["backbone", "adapter", "capability"]
MigrationScope = Literal["manifest-schema", "structural", "resource"]

# Names an adapter may not take because the backbone reads an adapter's name
# where it reads its own, each mapped to the reason shown in the refusal.
# `backbone` is the name the backbone carries where a component's carry the
# component's, and two of those places read adapters as well as capabilities:
# the component of its changesets (`changesets.BACKBONE`, the constant read
# here; every `package.yaml` under `.pkit/` is a component there,
# `changesets.discover_components`) and the owner of its validators
# (`validators.BACKBONE_OWNER`; every registered component's validators are
# owned by its name, `validators.capability_validators`), so an adapter named
# `backbone` would have its changesets and validators read as the backbone's.
# The capability table's other names (`capabilities.RESERVED_CAPABILITY_NAMES`:
# `core`, `project`, `adr`) collide only where a capability's name is read —
# the namespaces of decision records, agents and schemas, and an evidence
# point's checks — none of which an adapter has, so an adapter may take them.
RESERVED_ADAPTER_NAMES: dict[str, str] = {
    BACKBONE: (
        "it is the name the backbone carries where a component's carry the component's "
        "name, and two of those places read adapters: the component of the backbone's "
        "changesets and the owner of its validators, so an adapter named `backbone` would "
        "have its changesets and validators read as the backbone's"
    ),
}


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------


_PACKAGE_YAML_TEMPLATE = """\
schema_version: 1
component:
  kind: {kind}
  name: {name}
  version: 0.1.0
description: <one-line summary of the harness this adapter translates the methodology for>
requires_backbone: "{requires_backbone}"
"""


_CAPABILITY_PACKAGE_YAML_TEMPLATE = """\
schema_version: 1
component:
  kind: capability
  name: {name}
  version: 0.1.0
description: <one-line summary of what discipline this capability formalises>
requires_backbone: "{requires_backbone}"
"""


_CAPABILITY_README_TEMPLATE = """\
# {name} capability

<one-paragraph summary: what discipline this capability formalises, who it's for,
when an adopter would install it (per COR-017)>

## What this capability ships

<list the kit-shipped artifacts an adopter receives when they
`pkit capabilities install {name}`: decisions, skills, agents, scripts, schemas>

- `decisions/DEC-NNN-*.md` — <the principles this capability fixes>
- `skills/<name>.md` — <the operational tasks this capability requires>
- `scripts/<name>.{{py,sh}}` — <runtime tools, if any>

## Adopter setup

Install:

```
pkit capabilities install {name}
```

After install:

<describe any per-project configuration the adopter must fill in, or
files/conventions they need to author themselves>

## Citing this capability's decisions

Inside this capability's own content, cite decisions by their filename
stem: `[{name}:DEC-001-<slug>]`. Other capabilities and adopter content
use the same form.

## Dependencies

<what the adopter needs in place for this capability to work — external
tooling, accounts, conventions, other capabilities>
"""


_ADAPTER_README_TEMPLATE = """\
# {name} adapter

<one-paragraph summary: which harness this adapter translates for, what
kit content it carries across>

## What this adapter ships

```
.pkit/adapters/{name}/
├── README.md                          # this file
├── package.yaml                       # component metadata (per COR-010)
├── migrations/                        # version migrations (per COR-010)
└── (harness-specific content)         # settings, deploy scripts, runtime artifacts
```

## How adopters use this adapter

<deployment steps: how settings get merged, how skills/agents get deployed,
what the adopter has to do once vs. what happens at install/sync>
"""


_MIGRATION_TEMPLATE = """\
#!/usr/bin/env bash
# {scope_comment}
# Idempotent — re-running on already-migrated state is a no-op.{contract_comment}

set -euo pipefail

# ROOT is the adopter's project root, provided by the runtime.
: "${{ROOT:?ROOT must be set by the upgrade runtime}}"

# TODO: implement the migration.
# Detect already-applied state and exit cleanly:
#   if <state is already correct>; then
#       echo "  exists  <description>"
#       exit 0
#   fi
#
# Then apply the change idempotently.

echo "  TODO  {slug} migration not yet implemented"
"""

# The backbone migration contract (COR-010), stamped into a backbone script: a
# version transition may run every backbone migration again over a project whose
# migration history is unknown (COR-059 point 6).
_BACKBONE_MIGRATION_CONTRACT = """
#
# Safe over any state (COR-010): a version transition may run this again over a
# project whose migration history is unknown. Act only on a positive sign that
# the change is needed, and never delete by a path's name or position alone. A
# missing default it adds counts as a sign, so running it again may restore one
# the project removed after it first ran: if it adds one, say so in the
# release's notes."""


_AREA_README_BY_VARIANT: dict[AreaVariant, str] = {
    "universal": """\
---
variant: universal
---

# {title}

<one-paragraph summary: what this area is for, who consumes its content>

## Layout

```
.pkit/{name}/
├── README.md                          # this file
├── core/                              # kit-owned content (propagation)
└── project/                           # adopter-owned content (extension)
```

The `core/` + `project/` split is the universal area pattern (per COR-003).
""",
    "adapter-umbrella": """\
---
variant: adapter-umbrella
---

# {title}

<one-paragraph summary: what kinds of adapters live here>

## Layout

```
.pkit/{name}/
├── README.md                          # this file
└── <adapter-name>/                    # one directory per supported harness/backend
    ├── README.md
    └── (adapter-specific content)
```

The adapter-umbrella variant is per COR-005.
""",
    "specialized": """\
---
variant: specialized
---

# {title}

<one-paragraph summary: what this area is for, what content shape it has>

<describe the area's own internal layout below; specialized areas do not
follow the universal core/project shape>
""",
}


# ---------------------------------------------------------------------------
# Capabilities (per COR-017)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CapabilityScaffoldResult:
    """Paths created by `stamp_capability`."""

    capability_dir: Path
    package_yaml: Path
    readme: Path
    decisions_dir: Path
    skills_dir: Path
    agents_dir: Path
    scripts_dir: Path
    schemas_dir: Path
    migrations_dir: Path


def stamp_capability(target_root: Path, name: str) -> CapabilityScaffoldResult:
    """Scaffold a new capability at `.pkit/capabilities/<name>/` (per COR-017).

    Creates:
    - `package.yaml` with `component.kind: capability`, `version: 0.1.0`,
      and a `requires_backbone:` pinned to the project's current backbone.
    - `README.md` adopter-facing template explaining the discipline.
    - Empty `decisions/`, `skills/`, `agents/`, `scripts/`, `schemas/`,
      and `migrations/` subdirectories with `.gitkeep` (per COR-017's
      subdir taxonomy plus the COR-010 migration directory for version
      bumps).

    Refuses if `name` is not kebab-case, is reserved
    (`capabilities.RESERVED_CAPABILITY_NAMES`), is a backbone command's
    (`_refuse_backbone_command_name`), is an adapter's
    (`capabilities.refuse_name_held_by_other_kind`), or a capability with that
    name already exists.
    """
    _validate_kebab_case(name, "capability name")
    refuse_reserved_capability_name(name)
    _refuse_backbone_command_name(name)

    pkit_dir = _require_pkit_dir(target_root)
    refuse_name_held_by_other_kind(target_root, "capability", name)
    caps_dir = pkit_dir / "capabilities"
    caps_dir.mkdir(parents=True, exist_ok=True)

    capability_dir = caps_dir / name
    if capability_dir.exists():
        raise click.ClickException(
            f"capability '{name}' already exists at {capability_dir.relative_to(target_root)}."
        )

    capability_dir.mkdir(parents=True, exist_ok=False)

    package_yaml = capability_dir / "package.yaml"
    requires_backbone = _default_requires_backbone(target_root)
    package_yaml.write_text(
        _CAPABILITY_PACKAGE_YAML_TEMPLATE.format(name=name, requires_backbone=requires_backbone),
        encoding="utf-8",
    )

    readme = capability_dir / "README.md"
    readme.write_text(_CAPABILITY_README_TEMPLATE.format(name=name), encoding="utf-8")

    # Empty subtrees with `.gitkeep` so git tracks the skeleton even
    # before the first decision / skill / agent / script / schema /
    # migration lands.
    decisions_dir = capability_dir / "decisions"
    skills_dir = capability_dir / "skills"
    agents_dir = capability_dir / "agents"
    scripts_dir = capability_dir / "scripts"
    schemas_dir = capability_dir / "schemas"
    migrations_dir = capability_dir / "migrations"
    for sub in (decisions_dir, skills_dir, agents_dir, scripts_dir, schemas_dir, migrations_dir):
        sub.mkdir(parents=True, exist_ok=False)
        (sub / ".gitkeep").touch()

    return CapabilityScaffoldResult(
        capability_dir=capability_dir,
        package_yaml=package_yaml,
        readme=readme,
        decisions_dir=decisions_dir,
        skills_dir=skills_dir,
        agents_dir=agents_dir,
        scripts_dir=scripts_dir,
        schemas_dir=schemas_dir,
        migrations_dir=migrations_dir,
    )


def _refuse_backbone_command_name(name: str) -> None:
    """Refuse a capability name a backbone command holds.

    The dispatcher gives a top-level name to a backbone command before any
    capability (`dispatcher.CapabilityDispatchGroup`), so a capability of that
    name could never surface its commands as `pkit <name> …`. The commands are
    the dispatcher's own (`dispatcher.static_command_names`), read when asked:
    they grow with the backbone's releases. Only the stamp refuses the name —
    installing or registering a capability does not, since an upgrade can take
    a name that was free when the capability shipped; `pkit validate` reports
    an installed one whose namespace a backbone command holds (the packages
    member).
    """
    if name in static_command_names():
        raise click.ClickException(
            f"capability name {name!r} is the backbone command `pkit {name}`, which every "
            f"capability name and alias yields to, so a capability named {name!r} could never "
            f"surface its commands as `pkit {name} …`. Choose another name."
        )


# ---------------------------------------------------------------------------
# Adapters
# ---------------------------------------------------------------------------


def refuse_reserved_adapter_name(name: str) -> None:
    """Refuse an adapter name in `RESERVED_ADAPTER_NAMES`.

    Called where an adapter is named into a project — `pkit new adapter`, by
    both its stamp and its registration — before any file is written or any
    registry entry is made. `pkit init`, which installs and registers every
    adapter its source ships, refuses a source shipping one under a reserved
    name with the same reason.
    """
    reason = RESERVED_ADAPTER_NAMES.get(name)
    if reason is not None:
        raise click.ClickException(
            f"adapter name {name!r} is reserved: {reason}. Choose another name."
        )


@dataclass(frozen=True)
class AdapterScaffoldResult:
    """Paths created by `stamp_adapter`."""

    adapter_dir: Path
    package_yaml: Path
    readme: Path
    migrations_dir: Path


def stamp_adapter(target_root: Path, name: str) -> AdapterScaffoldResult:
    """Scaffold a new adapter at `.pkit/adapters/<name>/`.

    Refuses if `name` is not kebab-case, is reserved (`RESERVED_ADAPTER_NAMES`),
    is a capability's (`capabilities.refuse_name_held_by_other_kind`), or an
    adapter with the same name already exists.
    """
    _validate_kebab_case(name, "adapter name")
    refuse_reserved_adapter_name(name)

    pkit_dir = _require_pkit_dir(target_root)
    refuse_name_held_by_other_kind(target_root, "adapter", name)
    adapters_dir = pkit_dir / "adapters"
    if not adapters_dir.is_dir():
        raise click.ClickException(
            f"{adapters_dir.relative_to(target_root)} does not exist. "
            f"Run 'pkit init' from this project's root first."
        )

    adapter_dir = adapters_dir / name
    if adapter_dir.exists():
        raise click.ClickException(
            f"adapter '{name}' already exists at {adapter_dir.relative_to(target_root)}."
        )

    adapter_dir.mkdir(parents=True, exist_ok=False)
    package_yaml = adapter_dir / "package.yaml"
    package_yaml.write_text(
        _package_yaml_for("adapter", name, target_root),
        encoding="utf-8",
    )
    readme = adapter_dir / "README.md"
    readme.write_text(_ADAPTER_README_TEMPLATE.format(name=name), encoding="utf-8")
    migrations_dir = adapter_dir / "migrations"
    migrations_dir.mkdir(parents=True, exist_ok=False)
    (migrations_dir / ".gitkeep").touch()

    return AdapterScaffoldResult(
        adapter_dir=adapter_dir,
        package_yaml=package_yaml,
        readme=readme,
        migrations_dir=migrations_dir,
    )


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MigrationScaffoldResult:
    """Path of the stamped migration script, and, when no version was given, the version
    the stamp chose and why."""

    script: Path
    target: MigrationTarget | None = None


def _warn(message: str) -> None:
    """What the stamp says of the default branch, on standard error."""
    click.echo(f"warning: {message}", err=True)


def stamp_migration(
    target_root: Path,
    tier: MigrationTier,
    version: str | None,
    slug: str | None,
    component: str | None = None,
    scope: MigrationScope = "resource",
    *,
    warn: Callable[[str], None] = _warn,
) -> MigrationScaffoldResult:
    """Drop a numbered migration script in the right `<major>.<minor>.0/` directory.

    Tier-specific layout (per COR-010 + `.pkit/lifecycle/README.md`):
    - `backbone` → `.pkit/migrations/backbone/<X.Y.0>/<NNN>-<slug>.sh`
    - `adapter` → `.pkit/adapters/<component>/migrations/<X.Y.0>/<NNN>-<slug>.sh`
    - `capability` → `.pkit/capabilities/<component>/migrations/<X.Y.0>/<NNN>-<slug>.sh`

    The component name is required for `adapter` / `capability` tiers. The
    script is stamped with the COR-010 contract boilerplate (`set -euo
    pipefail`, `ROOT` consumption, idempotence-pattern comment, and for the
    backbone tier the contract that it be safe over any state) and made
    executable.

    The version is the one the migration carries a project to, never one already
    released: the runner runs a folder only past the version a project records.
    The released version is the one the default branch records for the tier
    (`.pkit/VERSION`, or the component's `package.yaml`), read from git objects,
    as a command that allocates from settled state reads it (COR-054 point 3), or
    the working tree's where the default branch holds none. Without `version`, the
    stamp takes `migrations.migration_target` past it, and the result says which
    and why. A given `version` at or below the default branch's refuses, naming
    the version to give. The script's number is one past the highest in its
    folder, in the working tree or on the default branch.

    Where the default branch cannot be read, the stamp says so through `warn`,
    and judges against the working tree alone (point 4). A default branch read
    from the local branch, and a declaration read as the default, are said there
    too (`DefaultBranch.warnings`).

    A backbone or capability migrations folder that arrives in the project as a
    synced copy is refused before anything is read or written
    (`_refuse_synced_migrations`).
    """
    pkit_dir = _require_pkit_dir(target_root)

    if tier == "backbone":
        if component is not None:
            raise click.ClickException("--component is not allowed for tier 'backbone'.")
        migrations_root = pkit_dir / "migrations" / "backbone"
    else:
        if not component:
            raise click.ClickException(f"--component <name> is required for tier '{tier}'.")
        _validate_kebab_case(component, "component name")
        component_dir = _resolve_component_dir(pkit_dir, tier, component)
        if not component_dir.is_dir():
            raise click.ClickException(f"{tier} '{component}' not found in this project tree.")
        migrations_root = component_dir / "migrations"
    _refuse_synced_migrations(target_root, tier, component, migrations_root)

    if version is not None:
        _validate_minor_version(version)

    if not slug:
        raise click.ClickException("--name <slug> is required.")
    _validate_kebab_case(slug, "migration slug")

    subject = tier_subject(tier, component)
    root_rel = migrations_root.relative_to(target_root).as_posix()
    own = _working_tree_version(target_root, tier, component)
    settled = _settled_tier(target_root, tier, component, root_rel, warn)
    released, where = (
        (settled.version, settled.where)
        if settled.version is not None
        else (own, "the working tree")
    )
    upcoming: MigrationTarget | None = None
    if released is not None:
        held = (
            p.relative_to(target_root).as_posix()
            for p in migrations_root.glob("*/*")
            if p.is_file()
        )
        folders = version_folders(held, root_rel) | version_folders(settled.files, root_rel)
        upcoming = migration_target(subject, released, where, own=own, folders=folders)

    if version is None:
        if upcoming is None:
            raise click.ClickException(
                f"can't resolve a {subject} version: neither the working tree nor the default "
                f"branch holds {version_cell(tier, component)}. Pass --version <X.Y.0> explicitly."
            )
        resolved_version = upcoming.version
    else:
        if (
            settled.version is not None
            and upcoming is not None
            and minor_of(version) <= minor_of(settled.version)
        ):
            raise click.ClickException(
                f"--version {version} is already released: {settled.where} records {subject} "
                f"{settled.version}, so a project at {settled.version} never runs a migration "
                f"in {version}/. Give --version {upcoming.version}, the version the stamp "
                f"picks without --version, or a later one."
            )
        resolved_version = version

    version_dir = migrations_root / resolved_version
    version_dir.mkdir(parents=True, exist_ok=True)

    taken = [p.name for p in version_dir.glob("[0-9][0-9][0-9]-*.sh") if p.is_file()]
    folder_prefix = f"{root_rel}/{resolved_version}/"
    taken += [
        rel[len(folder_prefix) :]
        for rel in settled.files
        if rel.startswith(folder_prefix) and "/" not in rel[len(folder_prefix) :]
    ]
    nnn = f"{_highest_migration_number(taken) + 1:03d}"
    script_path = version_dir / f"{nnn}-{slug}.sh"

    scope_comment = _migration_scope_comment(tier, component, resolved_version, scope, slug)
    script_path.write_text(
        _MIGRATION_TEMPLATE.format(
            scope_comment=scope_comment,
            contract_comment=_BACKBONE_MIGRATION_CONTRACT if tier == "backbone" else "",
            slug=slug,
        ),
        encoding="utf-8",
    )
    _make_executable(script_path)

    return MigrationScaffoldResult(script=script_path, target=upcoming if version is None else None)


@dataclass(frozen=True)
class _SettledTier:
    """What the default branch holds of a tier: the version it records (`None` where it
    holds none or was not read), how a message names the branch, and the paths of the
    files under the tier's migrations folder, each from the project root."""

    version: str | None = None
    where: str = "the default branch"
    files: tuple[str, ...] = ()


def _settled_tier(
    target_root: Path,
    tier: MigrationTier,
    component: str | None,
    root_rel: str,
    warn: Callable[[str], None],
) -> _SettledTier:
    """Read the tier from the default branch, at the commit the backbone resolves it to,
    from git objects (COR-054 points 2 and 3). It is read as a standing value reads it:
    no base reaches it, `$PKIT_CHECK_BASE` included. Where it cannot be read, `warn`
    says why, and nothing is returned (point 4). A branch with no commit yet holds
    nothing, which is no failure to read it."""
    branch = default_branch.resolve(target_root, standing=True)
    for said in branch.warnings:
        warn(said)
    if branch.unborn:
        return _SettledTier()
    alone = (
        "The migration's version is judged against the working tree alone, so it may name "
        "a version the default branch has released (COR-054 point 4)."
    )
    if branch.commit is None:
        problem = branch.problem or f"the default branch {branch.name!r} resolves to no commit."
        warn(f"{problem} {alone}")
        return _SettledTier()
    where = f"the default branch {branch.name!r}"
    try:
        top = Path(
            run_git(target_root, "rev-parse", "--show-toplevel")
            .stdout.decode("utf-8", "surrogateescape")
            .strip()
        ).resolve()
        prefix = target_root.resolve().relative_to(top).as_posix()
        tree = CommitTree(top, branch.commit)
    except (click.ClickException, ValueError) as exc:
        said = exc.message if isinstance(exc, click.ClickException) else str(exc)
        warn(f"{where} ({branch.ref} at {branch.commit[:SHORT]}) could not be read: {said} {alone}")
        return _SettledTier()
    lead = "" if prefix == "." else f"{prefix}/"

    def read(rel: str) -> bytes | None:
        return tree.read_bytes([f"{lead}{rel}"])[f"{lead}{rel}"]

    with tree:
        version = recorded_version(tier, component, read)
    under = f"{lead}{root_rel}/"
    files = tuple(rel[len(lead) :] for rel in tree.files() if rel.startswith(under))
    return _SettledTier(version=version, where=where, files=files)


def _working_tree_version(
    target_root: Path, tier: MigrationTier, component: str | None
) -> str | None:
    """The version the working tree records for the tier, or `None` where it holds none.
    For the backbone, a tree without `.pkit/VERSION` falls back to the backbone version
    its manifest records."""

    def read(rel: str) -> bytes | None:
        path = target_root / rel
        return path.read_bytes() if path.is_file() else None

    version = recorded_version(tier, component, read)
    if version is None and tier == "backbone":
        backbone = read_backbone_manifest(target_root)
        if backbone is not None and backbone.backbone_version:
            version = backbone.backbone_version
    return version


def _migration_scope_comment(
    tier: MigrationTier,
    component: str | None,
    version: str,
    scope: MigrationScope,
    slug: str,
) -> str:
    """Build the leading comment that names the migration's tier/scope/version."""
    subject = f"Backbone migration {version}" if tier == "backbone" else f"{component} {version}"
    return f"{subject} — {scope}: {slug}."


# ---------------------------------------------------------------------------
# Areas
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AreaScaffoldResult:
    """Paths created by `stamp_area`."""

    area_dir: Path
    readme: Path


def stamp_area(
    target_root: Path,
    name: str,
    variant: AreaVariant = "specialized",
) -> AreaScaffoldResult:
    """Scaffold a new area at `.pkit/<name>/` with the variant's expected layout.

    Refuses if `name` is not kebab-case or an area with the same name
    already exists (kit-shipped or otherwise — the no-shared-files
    invariant prevents collision).
    """
    _validate_kebab_case(name, "area name")
    if not _AREA_NAME_RE.match(name):
        raise click.ClickException("area name must be kebab-case.")

    pkit_dir = _require_pkit_dir(target_root)
    area_dir = pkit_dir / name
    if area_dir.exists():
        raise click.ClickException(
            f"area '{name}' already exists at {area_dir.relative_to(target_root)}."
        )

    area_dir.mkdir(parents=True, exist_ok=False)

    readme_template = _AREA_README_BY_VARIANT[variant]
    title = _title_case(name)
    readme = area_dir / "README.md"
    readme.write_text(readme_template.format(name=name, title=title), encoding="utf-8")

    # Stamp the variant's expected sub-directory layout so the area is
    # immediately usable.
    if variant == "universal":
        (area_dir / "core").mkdir(parents=True, exist_ok=False)
        (area_dir / "core" / ".gitkeep").touch()
        (area_dir / "project").mkdir(parents=True, exist_ok=False)
        (area_dir / "project" / ".gitkeep").touch()
    # adapter-umbrella and specialized: README + leave sub-layout to the author.

    return AreaScaffoldResult(area_dir=area_dir, readme=readme)


# ---------------------------------------------------------------------------
# Manifest registration (for components)
# ---------------------------------------------------------------------------


def register_kit_shipped_component(
    target_root: Path,
    kind: Literal["adapter"],
    name: str,
    manifest_path: str,
) -> None:
    """Append (or refresh) a kit-shipped component entry in the backbone manifest.

    Used by the adapter scaffold command to honour the "Scaffold output is
    wired" implication: a freshly-stamped component is immediately
    discoverable via the backbone manifest's `components` registry, no
    manual edit needed.

    No-op if the backbone manifest doesn't exist (e.g. before `pkit init`).
    Refuses a reserved name (`refuse_reserved_adapter_name`) and a name a
    capability holds (`capabilities.refuse_name_held_by_other_kind`).
    """
    refuse_reserved_adapter_name(name)
    refuse_name_held_by_other_kind(target_root, kind, name)
    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return

    entry = ComponentRegistryEntry(kind=kind, name=name, manifest=manifest_path)
    # De-duplicate (in case of stale state).
    backbone.components = [
        c for c in backbone.components if not (c.kind == kind and c.name == name)
    ]
    backbone.components.append(entry)
    write_backbone_manifest(target_root, backbone)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _validate_kebab_case(value: str, label: str) -> None:
    if not _SLUG_RE.match(value):
        raise click.ClickException(
            f"{label} {value!r} must be kebab-case (lowercase letters, digits, single hyphens)."
        )


def _validate_minor_version(value: str) -> None:
    if not _VERSION_RE.match(value):
        raise click.ClickException(
            f"version {value!r} must be X.Y.0 (patch segment must be 0 per COR-010 — "
            f"patches have no migrations)."
        )


def _require_pkit_dir(target_root: Path) -> Path:
    pkit_dir = target_root / ".pkit"
    if not pkit_dir.is_dir():
        raise click.ClickException(
            f"{target_root}/.pkit/ does not exist. Run 'pkit init' from this project's root first."
        )
    return pkit_dir


_AREA_VARIANT_RE = re.compile(r"^variant:\s*([A-Za-z0-9-]+)\s*$", re.MULTILINE)


def _read_area_variant(readme: Path) -> str | None:
    """Read the `variant:` line from an area's README frontmatter.

    Returns None if the README is missing or has no variant declaration.
    """
    if not readme.is_file():
        return None
    text = readme.read_text(encoding="utf-8")
    match = _AREA_VARIANT_RE.search(text)
    return match.group(1) if match else None


def _refuse_synced_migrations(
    target_root: Path, tier: MigrationTier, component: str | None, migrations_root: Path
) -> None:
    """Refuse a backbone or capability migration whose folder is a synced copy.

    The question is the tree's own predicate, asked through
    `lifecycle_ownership.synced_copy_refusal`: the backbone's migrations in a
    project that is not the methodology's source, a kit-shipped capability's
    there too, and an externally-sourced capability's in any project. The next
    sync overwrites what is written there (core rule 1). The adapter tier is not
    asked: a sync copies no adapter's `migrations/` folder, and an adapter a
    project authors is its own (COR-005).
    """
    if tier == "backbone":
        subject = "the backbone's migrations"
        authored = "Backbone migrations are authored in the methodology's source repository."
    elif tier == "capability":
        subject = f"capability {component!r}"
        authored = "A capability's own migrations are authored where the capability is authored."
    else:
        return
    refusal = lifecycle_ownership.synced_copy_refusal(
        target_root,
        migrations_root,
        subject,
        "Stamp a migration of the project's own in a capability the project incubates, "
        "with `pkit new migration --tier capability --component <capability>`. "
        f"{authored}",
    )
    if refusal is not None:
        raise click.ClickException(refusal)


def _resolve_component_dir(pkit_dir: Path, tier: MigrationTier, component: str) -> Path:
    """Resolve a component name to its source directory.

    Adapters live under `adapters/<component>/`; capabilities under
    `capabilities/<component>/` (per COR-017).
    """
    if tier == "adapter":
        return pkit_dir / "adapters" / component
    if tier == "capability":
        return pkit_dir / "capabilities" / component
    raise click.ClickException(f"unknown tier '{tier}'.")


def _highest_migration_number(names: list[str]) -> int:
    """Highest `NNN` among `NNN-*.sh` file names, or 0."""
    highest = 0
    for name in names:
        if not re.fullmatch(r"[0-9]{3}-.*\.sh", name):
            continue
        highest = max(highest, int(name[:3], base=10))
    return highest


def _package_yaml_for(kind: Literal["adapter"], name: str, target_root: Path) -> str:
    """Stamp a fresh `package.yaml` with `requires_backbone` matching the project's backbone."""
    requires_backbone = _default_requires_backbone(target_root)
    return _PACKAGE_YAML_TEMPLATE.format(kind=kind, name=name, requires_backbone=requires_backbone)


def _default_requires_backbone(target_root: Path) -> str:
    """Compute a sensible `requires_backbone` for a freshly scaffolded component.

    Pins the lower bound to the project's current backbone version and
    the upper bound to the next major. This matches the spirit of
    PRJ-002's auto-broadening: components scaffolded today work against
    today's backbone and forward across the same major.
    """
    backbone = read_backbone_manifest(target_root)
    if backbone is not None and backbone.backbone_version:
        version = backbone.backbone_version
    else:
        version_file = target_root / ".pkit" / "VERSION"
        if version_file.is_file():
            version = read_kit_version(target_root / ".pkit")
        else:
            # No version info to anchor against — emit a wildcard so the
            # author can fill it in.
            return "*"
    parts = version.split(".")
    if len(parts) < 3:
        return "*"
    major = int(parts[0])
    minor = int(parts[1])
    return f">={major}.{minor}.0,<{major + 1}.0.0"


def _title_case(name: str) -> str:
    """`my-area` → `My area` (for area README titles)."""
    words = name.split("-")
    if not words:
        return name
    return words[0].capitalize() + (" " + " ".join(words[1:]) if len(words) > 1 else "")


def _make_executable(path: Path) -> None:
    """Set the executable bit on a freshly stamped script."""
    mode = path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
    path.chmod(mode)
