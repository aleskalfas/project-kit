"""Starting a library of a project's own: its first version, not released, at a place of an
owner, the owners that are new made with it (visual-communication DEC-084 points 1, 3, 4 and
6). The layout, its places, its reserved words and the base the folders give a brand, is
`places`'; this module reads it and writes what a start makes.

- **The place** is a project's own (`places.own_place`): no owner a reserved word, nothing
  under `standard`, and no `foundations`. It holds no library yet, since an owner holds one
  library of each kind.
- **The name** is the one proposed from the place (`places.name_from`), such as
  `boardgame-chess-brand`, or another the person gives. No library of the location, the list
  or the capability takes it already.
- **The first version, `1.0.0`, not released** (`_files`): its `library.yaml`, building on
  the foundations, by the major of the newest version the location holds; a brand's on the
  major its base builds on, where its base names one. It needs the installed capability's
  release. A brand adds an empty Resolver document, so it draws as its base until it gives
  values of its own; a notation an empty `notation.yaml`; a component library nothing more.
- **A brand's base** is the one the folders give it, by its name and the major of its newest
  version the location holds: the nearest brand above it, or, for the topmost brand of a
  chain, at any depth, `standard/brand`, or none where the person asks for none.
- **A brand that stays** where it lies and takes the new brand as its base by the folders is
  `rebasing`'s: its versions not released are rewritten in the start's diff, and a released
  one is refused unless the person switches it on purpose.
- **The list** takes the library from the source `project`, its version not released, and
  each version a switch starts, every other byte kept; where the location holds no list, it
  is written whole.
- **Refused before any write** (`plan`), and written as one change (`write`).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import places, rebasing, records
from _lib.files import (
    FORMAT,
    SCHEMA_FIELD,
    VERSION_FIELD,
    Change,
    FileError,
    refuse_links,
    schema_of,
)
from _lib.libraries import (
    LIST_HEADER,
    PROJECT_SOURCE,
    Held,
    Library,
    LibraryError,
    Version,
    readable,
    shipped_names,
)
from _lib.library_folder import LIBRARY_FILE
from _lib.names import is_name
from _lib.notations import FILE as NOTATION_FILE
from _lib.places import BRAND, NOTATION, STANDARD_FOUNDATIONS, Place
from _lib.tokens import DTCG_VERSIONS

#: The first version a start makes, not released.
FIRST = Version(1, 0, 0)

#: What a person writes next into a library of each kind word a project starts.
_NEXT = {
    BRAND: "its token files, and the sets and modifiers of its Resolver document",
    places.PARTS: "its components, under `components/`",
    NOTATION: f"its concepts, in `{NOTATION_FILE}`",
}


class StartRefused(Exception):
    """A start that cannot be made: the message says why, and how to go on."""


@dataclass(frozen=True)
class Asked:
    """What a person asks of a start: the place, as typed; another name than the one proposed,
    where given; whether a brand that may build on `standard/brand` builds on none; and each
    brand that stays, by its name or its place, whose base they switch on purpose."""

    place: str
    name: str | None = None
    no_base: bool = False
    switched: tuple[str, ...] = ()


@dataclass(frozen=True)
class Planned:
    """A start checked and not yet written: the library, its place, its kind word and its
    base; its version's folder and files; what it writes for the brands that stay; and the
    list's path and text."""

    root: Path
    location: str
    name: str
    place: Place
    base: rebasing.Base | None
    topmost: bool
    files: Mapping[str, bytes]
    rebased: rebasing.Rebased
    list_path: str
    list_text: str

    @property
    def rel(self) -> str:
        """The first version's folder, relative to the project root."""
        return places.version_path(self.location, self.place, FIRST)


def plan(root: Path, location: str, asked: Asked) -> Planned:
    """The start `asked` in `location`, every file it writes checked. Raises StartRefused,
    naming what stops it, so `write` refuses nothing."""
    try:
        place = places.own_place(asked.place)
    except places.Unresolved as exc:
        raise StartRefused(f"{exc}: {exc.fix}") from exc
    held = Held(root, location)
    _refuse_taken(held, place)
    name = asked.name if asked.name is not None else places.name_from(place)
    _refuse_name(held, name)
    if place.word != BRAND and (asked.no_base or asked.switched):
        flag = "--no-base" if asked.no_base else rebasing.SWITCH
        raise StartRefused(f"`{flag}` is for a brand, and `{place}` holds a {place.kind} library")
    brands = sorted(each for each in held.places.values() if each.word == BRAND)
    try:
        base, topmost = _base(held, place, brands, asked.no_base)
        foundations = _foundations(held, base)
        switched = tuple(_named(held, each) for each in asked.switched)
        rebased = (
            rebasing.rebase(
                held,
                [*brands, place],
                {place: rebasing.Base(name, FIRST.major, place)},
                switched,
                f"`{place}` is started",
            )
            if place.word == BRAND
            else rebasing.Rebased({}, {}, (), ())
        )
    except rebasing.RebaseRefused as exc:
        raise StartRefused(str(exc)) from exc
    files = _files(name, place, foundations, base, held.release)
    folder = root / places.version_path(location, place, FIRST)
    for written in (*(folder / each for each in files), *rebased.rewritten, *rebased.started):
        try:
            refuse_links(root, written)
        except FileError as exc:
            raise StartRefused(str(exc)) from exc
    list_text = _list_text(held, name, rebased.listed)
    return Planned(
        root, location, name, place, base, topmost, files, rebased, held.list_path, list_text
    )


def write(planned: Planned, change: Change) -> None:
    """Write a planned start as the next steps of `change`, and take them: the first version's
    folder, whole, each brand that stays rewritten or started, then the list. Raises
    WriteFailed where a write fails, every file then as it was before the run, or named."""
    change.add_folder(planned.root / planned.rel, planned.files)
    for path, text in planned.rebased.rewritten.items():
        change.write(path, text)
    for folder, files in planned.rebased.started.items():
        change.add_folder(folder, files)
    change.write(planned.root / planned.list_path, planned.list_text.encode("utf-8"))
    change.commit()


def report(planned: Planned) -> list[str]:
    """What a start says, a line each: the version it started, its base, what it wrote for the
    brands that stay, the list, and what comes next."""
    label = places.said(f"{planned.name}@{FIRST}", planned.place)
    written = ", ".join(planned.files)
    lines = [f"started {label}, not released, in {planned.rel}: {written}"]
    if planned.place.word == BRAND:
        lines.append(_base_said(planned))
    lines.extend(planned.rebased.said)
    lines.append(
        f"listed {label} in {planned.list_path}, from the source `{PROJECT_SOURCE}`, not released"
    )
    for name, version, place in planned.rebased.listed:
        said = places.said(f"{name}@{version}", place)
        lines.append(f"listed {said} in {planned.list_path}, not released")
    lines.append(
        f"write {_NEXT[planned.place.word]}, then release it with "
        f"`pkit visual release {planned.place}`"
    )
    return lines


def _base_said(planned: Planned) -> str:
    if planned.base is None:
        return (
            "it builds on no brand, as asked: give every shared role but a picture role a value "
            "in its token files, which `pkit visual check` asks of a brand with no base"
        )
    where = "since no brand lies above it" if planned.topmost else "the nearest brand above it"
    return (
        f"it builds on {planned.base.said()}, {where}, and draws as that brand until it gives "
        f"values of its own"
    )


def _refuse_taken(held: Held, place: Place) -> None:
    """Refuse a place that holds a library, or anything, already."""
    folder = f"{places.library_path(held.location, place)}/"
    if place in held.named_at or any(rel.startswith(folder) for rel in held.every_file):
        holding = held.named_at.get(place) or []
        shown = " and ".join(places.said(each, place) for each in holding) or f"`{folder}`"
        raise StartRefused(
            f"`{place}` holds {shown} already, and an owner holds one library of each kind: "
            f"start it under an owner of its own, such as "
            f"`{Place((*place.owners, '<owner>'), place.word)}`"
        )


def _refuse_name(held: Held, name: str) -> None:
    """Refuse a name that is no library's, or that a library of the location, the list or the
    capability takes."""
    if not is_name(name):
        raise StartRefused(
            f"`{name}` is no library's name: lower-case words of letters and digits joined by "
            f"hyphens"
        )
    try:
        listed = set(held.listed or {})
    except LibraryError as exc:
        raise StartRefused(f"the list of libraries cannot be read: {exc}") from exc
    unplaced = {label[0] for label in held.unplaced.values() if label}
    if name in {*held.names(), *listed, *unplaced, *shipped_names()}:
        raise StartRefused(
            f"the name `{name}` is taken by a library of the location, its list or the "
            f"capability, and a name names one library: give another with `--name <name>`"
        )


def _base(
    held: Held, place: Place, brands: Sequence[Place], no_base: bool
) -> tuple[rebasing.Base | None, bool]:
    """The base a brand at `place` names, and whether it is the topmost brand of its chain; no
    base for another kind. Raises RebaseRefused where the location holds no brand it reads at
    the base's place, and StartRefused where none is asked of a brand with a brand above it."""
    if place.word != BRAND:
        return None, False
    given = places.folder_bases(place, brands)
    first = given[0]
    topmost = None in given
    if no_base and not topmost:
        raise StartRefused(
            f"`{place}` lies below the brand at `{first}`, which the folders give it as its "
            f"base: only the topmost brand of a chain builds on none"
        )
    if first is None or (no_base and topmost):
        return None, topmost
    return rebasing.base_of(held, first), topmost


def _foundations(held: Held, base: rebasing.Base | None) -> Library:
    """The newest version of the foundations the location holds that the installed capability
    reads, of the major `base` builds on where its newest version names one. Raises
    StartRefused where it holds none."""
    place = STANDARD_FOUNDATIONS
    try:
        name = held.name_of(places.Reference(str(place), place=place))
    except places.Unresolved as exc:
        raise StartRefused(
            f"the location holds no foundations at `{place}`, which every library builds on: "
            f"bring them with `pkit visual add {place}`"
        ) from exc
    major = None
    if base is not None:
        newest = readable(held, base.name)[0][0]
        major = next((each.major for each in newest.builds_on if each.name == name), None)
    versions, unread = readable(held, name, major)
    if not versions:
        of = f"{major} " if major is not None else ""
        why = f": {'; '.join(unread)}" if unread else ""
        raise StartRefused(
            f"the location holds no version {of}of {held.said(name)} the installed capability "
            f"reads{why}"
        )
    return versions[0]


def _named(held: Held, text: str) -> str:
    """The library a brand switched on purpose names, by its name. Raises RebaseRefused."""
    try:
        return held.name_of(places.library_reference(text, (BRAND,)))
    except places.Unresolved as exc:
        raise rebasing.RebaseRefused(f"{rebasing.SWITCH} {exc}: {exc.fix}") from exc


def _files(
    name: str,
    place: Place,
    foundations: Library,
    base: rebasing.Base | None,
    release: tuple[int, int, int],
) -> dict[str, bytes]:
    """The first version's files, by their paths within its folder."""
    entries: list[dict[str, Any]] = [{"name": foundations.name, "major": foundations.version.major}]
    if base is not None:
        entries.append({"name": base.name, "major": base.major, "base": True})
    library: dict[str, Any] = {
        **_binding("library"),
        "name": name,
        "version": str(FIRST),
        "kind": place.kind,
        "needs-release": ".".join(map(str, release)),
        "builds-on": entries,
    }
    resolver = f"{name}.resolver.json"
    if place.word == BRAND:
        library.update({"dtcg": DTCG_VERSIONS[-1], "resolver": resolver, "open": []})
    comment = (
        f"The library at `{place}`, started by `pkit visual start` (DEC-084 point 6).",
        "A released version never changes: a change is a new version (DEC-003 point 6).",
    )
    files = {LIBRARY_FILE: records.text(library, comment).encode("utf-8")}
    if place.word == BRAND:
        files[resolver] = _resolver(name)
    elif place.word == NOTATION:
        notation = {**_binding("notation"), "concepts": {}}
        files[NOTATION_FILE] = records.text(notation, (), apart=False).encode("utf-8")
    return files


def _resolver(name: str) -> bytes:
    """An empty Resolver document: a brand that gives no value of its own yet."""
    sets = '"sets": {}, "modifiers": {}, "resolutionOrder": []'
    return f'{{"version": "{DTCG_VERSIONS[-1]}", "name": "{name}", {sets}}}\n'.encode()


def _binding(kind: str) -> dict[str, Any]:
    return {SCHEMA_FIELD: schema_of(kind), VERSION_FIELD: FORMAT}


def _list_text(held: Held, name: str, started: Collection[tuple[str, Version, Place]]) -> str:
    """The list's text once it takes the library started, and each version a switch starts,
    not released, every other byte kept; written whole where the location holds none. Raises
    StartRefused where it cannot be read, or take them as text."""
    entry = {"source": {"kind": PROJECT_SOURCE}, "versions": {str(FIRST): {"released": False}}}
    path = held.root / held.list_path
    if not path.is_file():
        record = {**_binding("libraries"), "libraries": {name: entry}}
        text = records.text(record, LIST_HEADER)
    else:
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise StartRefused(f"{held.list_path} cannot be read: {exc}") from exc
        text = _entered(text, held.list_path, ["libraries"], name, entry, "library")
    for library, version, _ in started:
        path_of = ["libraries", library, "versions"]
        text = _entered(text, held.list_path, path_of, str(version), {"released": False}, "version")
    return text


def _entered(
    text: str, shown: str, path: Sequence[str], key: str, value: Mapping[str, Any], each: str
) -> str:
    try:
        return records.with_entry(text, path, key, dict(value), each=each)
    except records.RecordError as exc:
        raise StartRefused(f"{shown} cannot take `{key}` as text: {exc}") from exc
