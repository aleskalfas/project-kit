"""Documentation roots: resolution, derivation, and record-on-first-use (COR-049).

A project declares two documentation roots in its backbone configuration —
`docs.user` and `docs.internal`, both defaulting to `docs/` (COR-049 point 1).
Whatever in the methodology has to *choose* a documentation location derives
it from the right root plus a conventional sub-path, unless an explicit value
already exists (points 3 and 4):

    explicit  >  derived from the root  >  conventional default

The backbone owns one list of conventional sub-paths for the overlay's
folder-locating categories (`CONVENTIONAL_SUBPATHS`); a capability declares
the sub-paths of its own documents in its package metadata (`docs.locations`),
each an object `{path, root?}` naming the root it lies under. A location that
was derived is **recorded as an explicit value the first time it is used**
(point 5) — into the overlay for a backbone category, into the capability's
project namespace for a capability's document — so a later root change moves
nothing already chosen (point 6). Recording happens only where a location is
chosen, never on read.

A capability's locations are read one way, by `read_capability_locations`:
each name it declares lies at its recorded location when one exists, else at
its declared sub-path under the root it names. That function is pure — it takes
the parsed files — so this module's disk readers and friction discovery, which
also reads other states of the repository, call the same reading.

Reading is forgiving throughout (COR-048 point 4): an unreadable configuration
yields the defaults; `pkit validate` reports the file separately.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError

from project_kit import agent_overlay_values, lifecycle_ownership
from project_kit.project_config import read_config

#: Both roots' default, relative to the repository root (COR-049 point 1).
DEFAULT_ROOT = "docs"

#: The configuration key the roots live under, and its two audiences.
DOCS_KEY = "docs"
USER_KEY = "user"
INTERNAL_KEY = "internal"

#: The component name under which the backbone's own locations are recorded.
BACKBONE = "backbone"

#: The one list the backbone owns of conventional sub-paths, relative to the
#: internal root, for the overlay categories that locate a *folder* of
#: documents (COR-049 point 4). Categories listing individual files (the
#: project-root documents) do not derive and are not here.
CONVENTIONAL_SUBPATHS: dict[str, str] = {
    "architecture-docs": "architecture",
    "adr-records": "architecture/decisions",
}

#: Where a capability declares the sub-paths of its own documents, in its
#: package metadata: `docs: {locations: {<name>: {path, root?}}}` — the package
#: schema's `doc-location`, `root` naming one of the two roots and internal
#: when absent.
PACKAGE_DOCS_KEY = "docs"
PACKAGE_LOCATIONS_KEY = "locations"
LOCATION_PATH_KEY = "path"
LOCATION_ROOT_KEY = "root"

#: The two audiences a root serves, and so the values a location's `root` takes.
AUDIENCES: tuple[str, ...] = (INTERNAL_KEY, USER_KEY)

#: Where a capability's chosen locations are recorded (COR-049 point 5): a
#: backbone-owned file in the capability's project namespace, kept apart from
#: the capability's own `config.yaml` so a strict capability schema is never
#: broken by a key it did not declare.
CAPABILITY_LOCATIONS_FILENAME = "docs-locations.yaml"
CAPABILITY_LOCATIONS_KEY = "locations"

_OVERLAY_RELPATH = Path(".pkit") / "agents" / "project" / "overlay.yaml"
_CAPABILITIES_RELPATH = PurePosixPath(".pkit") / "capabilities"


class Source(StrEnum):
    """Where a resolved root or location came from."""

    EXPLICIT = "explicit"
    DERIVED = "derived"
    DEFAULT = "default"


@dataclass(frozen=True)
class Roots:
    """The two resolved documentation roots, each with its source."""

    user: Path
    internal: Path
    user_source: Source
    internal_source: Source

    def for_audience(self, audience: str) -> tuple[Path, Source]:
        if audience == USER_KEY:
            return self.user, self.user_source
        if audience == INTERNAL_KEY:
            return self.internal, self.internal_source
        raise ValueError(f"unknown documentation audience {audience!r}")


@dataclass(frozen=True)
class Location:
    """A resolved documentation location (relative to the repository root) and its source."""

    path: Path
    source: Source


@dataclass(frozen=True)
class DeclaredLocation:
    """One `docs.locations` entry in the package schema's shape `{path, root?}`."""

    path: str  # the sub-path as written, relative to the root
    root: str  # the audience whose root it lies under: `internal` or `user`


@dataclass(frozen=True)
class UnreadableLocation:
    """A declared location the reading cannot place, and why: a clause a finding
    quotes after "whose `docs.locations` entry"."""

    reason: str


@dataclass(frozen=True)
class RecordedLocation:
    """A location a component has recorded as explicit."""

    component: str  # `backbone` or a capability name
    name: str  # the overlay category, or the capability's document name
    path: Path  # relative to the repository root


# --- roots -------------------------------------------------------------------


def resolve_roots(target_root: Path) -> Roots:
    """Both roots from the configuration, defaults where absent or unusable.

    A value that is not a non-empty relative path string is treated as absent
    (forgiving read); validation reports it.
    """
    return roots_from(read_config(target_root).get(DOCS_KEY))


def roots_from(docs: Any) -> Roots:
    """Both roots from the configuration's parsed `docs` value, however it was
    read — from disk (`resolve_roots`) or from another state of the repository
    (friction discovery). Anything not a mapping reads as absent."""
    if not isinstance(docs, Mapping):
        docs = {}
    user, user_source = _root_from(docs.get(USER_KEY))
    internal, internal_source = _root_from(docs.get(INTERNAL_KEY))
    return Roots(
        user=user, internal=internal, user_source=user_source, internal_source=internal_source
    )


def _root_from(value: Any) -> tuple[Path, Source]:
    if isinstance(value, str) and value.strip() and not PurePosixPath(value).is_absolute():
        return normalise(value), Source.EXPLICIT
    return Path(DEFAULT_ROOT), Source.DEFAULT


def normalise(path: str | Path) -> Path:
    """A repository-relative path without trailing slashes or `.` segments."""
    text = str(path).strip().replace("\\", "/").strip("/")
    parts = [p for p in text.split("/") if p and p != "."]
    return Path(*parts) if parts else Path(".")


def is_within(path: str | Path, root: str | Path) -> bool:
    """Whether `path` is `root` or lies under it (both repository-relative)."""
    p, r = normalise(path), normalise(root)
    if r == Path("."):
        return not (p.parts and p.parts[0] == "..")
    return p == r or r in p.parents


# --- derivation --------------------------------------------------------------


def derive_location(
    root: Path | str | None,
    kind: str,
    *,
    explicit: str | Path | None = None,
    subpaths: Mapping[str, str] | None = None,
) -> Location | None:
    """One location by precedence: explicit > derived from `root` > conventional default.

    `kind` is an overlay category or a capability's document name; `subpaths`
    maps kinds to their conventional sub-path (the backbone's own list when
    omitted). Returns None when `kind` has no sub-path and nothing explicit —
    a location that cannot be chosen here.
    """
    if explicit is not None and str(explicit).strip():
        return Location(normalise(explicit), Source.EXPLICIT)
    table = CONVENTIONAL_SUBPATHS if subpaths is None else subpaths
    sub = table.get(kind)
    if not isinstance(sub, str) or not sub.strip():
        return None
    if root is not None:
        return Location(normalise(root) / normalise(sub), Source.DERIVED)
    return Location(Path(DEFAULT_ROOT) / normalise(sub), Source.DEFAULT)


def conventional_locations(target_root: Path) -> dict[str, str]:
    """Every backbone conventional category → its location derived from the
    project's internal root, as repository-relative text. With the default root
    these are exactly the historical literals (`docs/architecture`, ...)."""
    internal = resolve_roots(target_root).internal
    return {kind: _text(derive_location(internal, kind)) for kind in CONVENTIONAL_SUBPATHS}


def default_conventional_locations() -> dict[str, str]:
    """The conventional locations under the default root — the fallback literals."""
    return {kind: _text(derive_location(None, kind)) for kind in CONVENTIONAL_SUBPATHS}


def _text(location: Location | None) -> str:
    assert location is not None  # every kind in CONVENTIONAL_SUBPATHS derives
    return location.path.as_posix()


# --- record on first use -----------------------------------------------------


def record_location(
    target_root: Path, component: str, name: str, path: str | Path, *, by: str = "pkit"
) -> Path | None:
    """Record a chosen location as an explicit value in the owning component's
    project configuration (COR-049 point 5).

    For the backbone, `name` is an overlay category and the value is appended
    to `.pkit/agents/project/overlay.yaml` uncommented; for a capability, it is
    written under `locations` in the capability's `project/docs-locations.yaml`.
    An already-recorded (explicit) value is never overwritten. Returns the file
    written, or None when nothing was written.

    Call this only where a location is *chosen* — a first stamp or placement —
    never on a read. The consent the recording takes is the caller's to obtain
    first, by what the recording changes (COR-049 point 5): running the command
    is the consent for a capability's own location, and for an overlay category
    over a folder that is absent or holds nothing; an overlay category over a
    folder that already holds documents takes the backbone configuration's
    consent forms. `by` names that command in the file; `recording_notice` is
    what the command says once it has recorded.
    """
    rel = normalise(path).as_posix()
    if component == BACKBONE:
        return _record_overlay_category(target_root, name, rel, by=by)
    return _record_capability_location(target_root, component, name, rel)


class TopLevel(StrEnum):
    """What the overlay's top level gives a category, as the deploy reads it."""

    ABSENT = "absent"  # no top-level key
    BARE = "bare"  # a key given with no value, which leaves the category undefined
    VALUE = "value"  # a value, an explicit empty list among them
    UNREAD = "unread"  # the overlay does not read (ADR-109 point 1)


def top_level_value(target_root: Path, text: str, category: str) -> TopLevel:
    """What the overlay text's top level gives *category* (:class:`TopLevel`), as the
    tree's reader of overlay values reads it (ADR-109 point 1)."""
    reader = agent_overlay_values.load(target_root)
    try:
        given: Any = reader.read(text).top_level(category)
    except reader.DoesNotRead:
        return TopLevel.UNREAD
    if given.key is None:
        return TopLevel.ABSENT
    return TopLevel.BARE if given.values is None else TopLevel.VALUE


def fill_bare_overlay_key(
    target_root: Path, text: str, category: str, lines: list[str]
) -> str | None:
    """*text* with the top-level key of *category*, given with no value, replaced by
    *lines*, every other line kept as it was. None where the top level holds no
    such key, or where the text that results does not give the category a value."""
    if top_level_value(target_root, text, category) is not TopLevel.BARE:
        return None
    pattern = re.compile(rf"^{re.escape(category)}[ \t]*:")
    kept = text.splitlines(keepends=True)
    for index, line in enumerate(kept):
        if pattern.match(line):
            ending = line[len(line.rstrip("\r\n")) :] or "\n"
            filled = "".join([*kept[:index], "\n".join(lines) + ending, *kept[index + 1 :]])
            valued = top_level_value(target_root, filled, category) is TopLevel.VALUE
            return filled if valued else None
    return None


def _record_overlay_category(target_root: Path, category: str, rel: str, *, by: str) -> Path | None:
    """Record *category* at the overlay's top level, where the top level gives it no
    value: over a key given with no value, else appended. A per-agent override
    gives no other agent a value, so it leaves the top level to record (#3569)."""
    overlay = target_root / _OVERLAY_RELPATH
    if not overlay.is_file():
        raise FileNotFoundError(f"overlay not found at {overlay}; run `pkit init` first.")
    existing = overlay.read_text(encoding="utf-8")
    comment = (
        f"# --- {category}: recorded by `{by}` from the documentation roots (COR-049 point 5) ---"
    )
    entry = [f"{category}:", f"  - {rel}"]
    match top_level_value(target_root, existing, category):
        case TopLevel.VALUE:
            return None  # explicit already: never overwritten (COR-049 point 3)
        case TopLevel.UNREAD:
            return None  # what the top level gives cannot be told, so nothing is written
        case TopLevel.BARE:
            filled = fill_bare_overlay_key(target_root, existing, category, [comment, *entry])
            if filled is None:
                return None
            overlay.write_text(filled, encoding="utf-8")
        case TopLevel.ABSENT:
            with overlay.open("a", encoding="utf-8") as fh:
                if existing and not existing.endswith("\n"):
                    fh.write("\n")
                fh.write("\n".join(["", comment, *entry]) + "\n")
    return overlay


def recording_notice(target_root: Path, component: str, name: str, path: str | Path) -> str:
    """What a command says when it has recorded a location (COR-049 point 5): what
    it recorded and in which file, then which root the value was derived from and
    where to change it — two lines, no trailing newline.

    The first line is `recorded <what> = <path>  (<file>)`, `<what>` being the
    overlay category, or the capability and its location's name. A capability's
    stamp passes the notice on when it starts `recorded `, so that line keeps its
    shape and the rest goes on the second."""
    rel = normalise(path).as_posix()
    roots = resolve_roots(target_root)
    if component == BACKBONE:
        root, source = roots.internal, roots.internal_source
        return (
            f"recorded {name} = {rel}  ({_OVERLAY_RELPATH.as_posix()})\n"
            f"  derived from the {INTERNAL_KEY} root, {root.as_posix()} ({source.value}). "
            f"Agents that reference {name} now reach this folder. "
            f"To change it: edit that entry, then pkit sync."
        )
    audience = declared_location_roots(_load_package(target_root, component)).get(
        name, INTERNAL_KEY
    )
    root, source = roots.for_audience(audience)
    return (
        f"recorded {component} {name} = {rel}  "
        f"({capability_locations_relpath(component).as_posix()})\n"
        f"  derived from the {audience} root, {root.as_posix()} ({source.value}); "
        f"it stays here if the root changes. "
        f"To move it: edit that line and move the documents."
    )


def capability_locations_relpath(capability: str) -> PurePosixPath:
    """Where a capability's recorded locations live, relative to the repository root."""
    return _CAPABILITIES_RELPATH / capability / "project" / CAPABILITY_LOCATIONS_FILENAME


def capability_locations_path(target_root: Path, capability: str) -> Path:
    return target_root / capability_locations_relpath(capability)


def _record_capability_location(
    target_root: Path, capability: str, name: str, rel: str
) -> Path | None:
    path = capability_locations_path(target_root, capability)
    yaml = YAML()
    data: CommentedMap = CommentedMap()
    if path.is_file():
        loaded = yaml.load(path.read_text(encoding="utf-8"))
        if isinstance(loaded, CommentedMap):
            data = loaded
    locations = data.get(CAPABILITY_LOCATIONS_KEY)
    if not isinstance(locations, Mapping):
        locations = CommentedMap()
        data[CAPABILITY_LOCATIONS_KEY] = locations
    if isinstance(locations.get(name), str) and locations[name].strip():
        return None
    locations[name] = rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        stream.write(
            f"# Documentation locations {capability} has chosen (COR-049 point 5).\n"
            f"# Recorded the first time each was used; a later change of the\n"
            f"# documentation roots leaves these untouched. Project-owned.\n"
        )
        yaml.dump(data, stream)
    return path


# --- a capability's locations: the one reading -------------------------------


def read_capability_locations(
    package: Any, recorded: Any, roots: Roots
) -> dict[str, Location | UnreadableLocation]:
    """Where each documentation location a capability declares lies (COR-049
    points 3 to 5) — the one reading every reader of a capability's locations
    calls, so they cannot disagree.

    `package` is the capability's parsed package metadata, `recorded` its parsed
    `docs-locations.yaml`, and `roots` the project's roots. The result has one
    entry per name `docs.locations` declares, in declaration order:

    - a location **recorded** for the name wins, as an explicit value — a
      location chosen once stays where it was chosen (point 5);
    - otherwise the declaration, read in the package schema's shape
      `{path, root?}`, lies at `path` under the root `root` names, the internal
      root when absent — derived (point 4);
    - otherwise the declaration is in another shape, and the entry says why;
      the packages pass reports the declaration, and a place naming it is a
      finding of the friction pass (COR-050 point 7).

    A recorded name the capability does not declare is not one of its
    locations. Only shape is judged here: whether a location stays inside the
    repository is for the reader that walks it. Pure, so a reader of another
    state of the repository — friction discovery reading a base commit — passes
    that state's files.
    """
    chosen = _recorded_entries(recorded)
    resolved: dict[str, Location | UnreadableLocation] = {}
    for name, declaration in _declared_locations(package).items():
        if name in chosen:
            resolved[name] = Location(normalise(chosen[name]), Source.EXPLICIT)
        elif isinstance(declaration, UnreadableLocation):
            resolved[name] = declaration
        else:
            root, _source = roots.for_audience(declaration.root)
            resolved[name] = Location(root / declaration.path, Source.DERIVED)
    return resolved


def declared_location_roots(package: Any) -> dict[str, str]:
    """The root each location a parsed package metadata declares names, by location
    name — `internal` or `user` — for the declarations in the package schema's shape.
    A recorded location keeps its declaration's root here: the root says where the
    location was declared, not where it lies."""
    return {
        name: declaration.root
        for name, declaration in _declared_locations(package).items()
        if isinstance(declaration, DeclaredLocation)
    }


def _declared_locations(package: Any) -> dict[str, DeclaredLocation | UnreadableLocation]:
    """Every entry of a parsed package metadata's `docs.locations`, read in the
    package schema's shape `{path, root?}`; an entry in another shape says why.
    A `docs.locations` that is not a mapping declares nothing."""
    docs = package.get(PACKAGE_DOCS_KEY) if isinstance(package, Mapping) else None
    locations = docs.get(PACKAGE_LOCATIONS_KEY) if isinstance(docs, Mapping) else None
    if not isinstance(locations, Mapping):
        return {}
    return {str(name): _declared_location(value) for name, value in locations.items()}


def _declared_location(value: Any) -> DeclaredLocation | UnreadableLocation:
    if not isinstance(value, Mapping):
        return UnreadableLocation("is not an object `{path, root?}`")
    path = value.get(LOCATION_PATH_KEY)
    if not isinstance(path, str) or not path.strip():
        return UnreadableLocation("has no `path` naming a sub-path of its root")
    root = value.get(LOCATION_ROOT_KEY, INTERNAL_KEY)
    if root not in AUDIENCES:
        return UnreadableLocation(f"names `root` {root!r}, not one of {sorted(AUDIENCES)}")
    return DeclaredLocation(path=path.strip(), root=root)


def _recorded_entries(recorded: Any) -> dict[str, str]:
    """The locations a parsed `docs-locations.yaml` records, name to text; an
    entry that is not a non-empty text is not a recorded location."""
    locations = recorded.get(CAPABILITY_LOCATIONS_KEY) if isinstance(recorded, Mapping) else None
    if not isinstance(locations, Mapping):
        return {}
    return {str(k): v for k, v in locations.items() if isinstance(v, str) and v.strip()}


def capability_subpaths(target_root: Path, capability: str) -> dict[str, DeclaredLocation]:
    """The locations a capability declares in its package metadata that are in
    the package schema's shape: each its sub-path and the root it lies under.
    Where a location lies — its recorded value winning — is `capability_location`."""
    return {
        name: declaration
        for name, declaration in _declared_locations(_load_package(target_root, capability)).items()
        if isinstance(declaration, DeclaredLocation)
    }


def recorded_capability_locations(target_root: Path, capability: str) -> dict[str, str]:
    """A capability's recorded locations, forgivingly read."""
    return _recorded_entries(_load_yaml(capability_locations_path(target_root, capability)))


def capability_location(
    target_root: Path, capability: str, name: str, *, roots: Roots | None = None
) -> Location | None:
    """Where a capability's document location lies, by the one reading
    (`read_capability_locations`): recorded (explicit) > derived from its
    declaration. `None` when the capability does not declare `name`, or
    declares it in another shape with nothing recorded."""
    roots = roots if roots is not None else resolve_roots(target_root)
    resolved = read_capability_locations(
        _load_package(target_root, capability),
        _load_yaml(capability_locations_path(target_root, capability)),
        roots,
    ).get(name)
    return resolved if isinstance(resolved, Location) else None


def _load_package(target_root: Path, capability: str) -> Any:
    return _load_yaml(target_root / _CAPABILITIES_RELPATH / capability / "package.yaml")


# --- what is recorded (for the status report) -------------------------------


def recorded_locations(target_root: Path) -> list[RecordedLocation]:
    """Every explicitly recorded documentation location: the overlay's values
    for the backbone's conventional categories, and each installed capability's
    recorded locations. Sorted by component, name, path — deterministic.

    The overlay's values are what the reader of overlay values gives each category's
    top level, each as the one rule for comparing a repository path normalises it, or
    as written where it names no path in the repository (ADR-109 point 1). Raises
    `agent_overlay_values.OverlayUnread` where the overlay does not read, and the
    loaders' `Unreachable` where the tree holds no reader or rule."""
    found: list[RecordedLocation] = []
    overlay = agent_overlay_values.read(target_root)
    rule = None
    for category in CONVENTIONAL_SUBPATHS:
        for entry in overlay.top_level(category).values or ():
            if not str(entry).strip():
                continue
            if rule is None:
                rule = lifecycle_ownership.require_ownership(target_root).repository_path
            compared: str | None = rule(target_root, entry)
            path = Path(compared) if compared is not None else Path(str(entry).strip())
            found.append(RecordedLocation(BACKBONE, category, path))
    for capability in _installed_capabilities(target_root):
        for name, rel in recorded_capability_locations(target_root, capability).items():
            found.append(RecordedLocation(capability, name, normalise(rel)))
    return sorted(
        found, key=lambda r: (r.component != BACKBONE, r.component, r.name, r.path.as_posix())
    )


def outside_root(target_root: Path, roots: Roots | None = None) -> list[RecordedLocation]:
    """The recorded locations lying outside the internal root (COR-049 point 6)."""
    roots = roots if roots is not None else resolve_roots(target_root)
    return [
        r
        for r in recorded_locations(target_root)
        if not _lies_within(target_root, r, roots.internal)
    ]


def inside_root(target_root: Path, roots: Roots | None = None) -> list[RecordedLocation]:
    """The recorded locations lying inside the internal root — the complement of
    `outside_root`, so the two together show every recorded location (COR-049 point 7)."""
    roots = roots if roots is not None else resolve_roots(target_root)
    return [
        r for r in recorded_locations(target_root) if _lies_within(target_root, r, roots.internal)
    ]


def _lies_within(target_root: Path, rec: RecordedLocation, root: Path) -> bool:
    """Whether a recorded location is `root` or lies under it. The overlay's values are
    compared by the one rule for comparing a repository path, on both sides (ADR-109
    point 1); a capability's recorded locations as `is_within` compares them."""
    if rec.component != BACKBONE:
        return is_within(rec.path, root)
    rule = lifecycle_ownership.require_ownership(target_root).repository_path
    path: str | None = rule(target_root, rec.path.as_posix())
    top: str | None = rule(target_root, Path(root).as_posix())
    if path is None or top is None:
        return False
    return top == "." or path == top or path.startswith(f"{top}/")


@dataclass(frozen=True)
class LeftBehind:
    """A recorded location a change of the internal root left behind: it lay under
    the old internal root, lies outside the new one, and stays where it was chosen
    (COR-049 point 6). `home` is where it would derive under the new root, `None`
    where it derives from nothing the reading can place."""

    location: RecordedLocation
    old_root: Path
    home: Path | None

    def notice(self) -> str:
        """What the command that changed the root says of it: what stays, in which
        file it is recorded, and how to move it — two lines, no trailing newline."""
        rec = self.location
        if rec.component == BACKBONE:
            what, file, then = (
                rec.name,
                _OVERLAY_RELPATH.as_posix(),
                "edit that entry, then pkit sync",
            )
        else:
            what = f"{rec.component} {rec.name}"
            file, then = capability_locations_relpath(rec.component).as_posix(), "edit that line"
        to = f" to {self.home.as_posix()}" if self.home is not None else ""
        return (
            f"kept {what} = {rec.path.as_posix()}  ({file})\n"
            f"  recorded under the internal root before this change, {self.old_root.as_posix()}; "
            f"it stays there (COR-049 point 6). To move it: move what it holds{to}, {then}."
        )


def left_behind(
    target_root: Path, old_internal: str | Path, roots: Roots | None = None
) -> list[LeftBehind]:
    """The recorded locations a change of the internal root from `old_internal`
    left behind: each lay in or under the old root, and lies outside the current
    one (COR-049 point 6). Nothing moves; the command that changed the root names
    each, with where it would derive under the new root. Empty when the root did
    not change. Sorted as `recorded_locations` sorts."""
    roots = roots if roots is not None else resolve_roots(target_root)
    old = normalise(old_internal)
    if old == roots.internal:
        return []
    return [
        LeftBehind(rec, old, _home(target_root, rec, roots))
        for rec in recorded_locations(target_root)
        if _lies_within(target_root, rec, old)
        and not _lies_within(target_root, rec, roots.internal)
    ]


def _home(target_root: Path, rec: RecordedLocation, roots: Roots) -> Path | None:
    """Where a recorded location would derive under `roots`: a backbone category
    from the internal root and its conventional sub-path, a capability's from the
    root its declaration names. `None` when nothing declares it."""
    if rec.component == BACKBONE:
        derived = derive_location(roots.internal, rec.name)
        return derived.path if derived is not None else None
    declared = capability_subpaths(target_root, rec.component).get(rec.name)
    if declared is None:
        return None
    root, _source = roots.for_audience(declared.root)
    return root / normalise(declared.path)


def _installed_capabilities(target_root: Path) -> list[str]:
    from project_kit.manifest import read_backbone_manifest

    manifest = read_backbone_manifest(target_root)
    if manifest is None:
        return []
    return sorted(e.name for e in manifest.components if e.kind == "capability")


def _load_yaml(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return _parse_yaml(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return None


def _parse_yaml(text: str) -> Any:
    """*text* parsed as YAML; raises `YAMLError`."""
    return YAML(typ="safe").load(text)
