"""A brand that stays where it lies while a change to the library folder, such as a start or a
move, gives it another base by the folders, and a brand the change moves (visual-communication
DEC-084 point 6, refined by project-kit#3784). Which base the folders give a brand is
`places.folder_bases`'; this module works out what the change writes so each brand keeps to it.

- **Which brands stay** (`rebase`): each brand the location holds, at the same place before and
  after the change, whose bases the folders give name other brands before and after it, such as
  `boardgame/chess/brand` once `boardgame/brand` is started above it.
- **Its versions not released** each name the new base, by its name and the major it fits,
  rewritten in their `library.yaml` in the change's diff, which the person reviews. A version
  that names one of the bases the folders give it already is left as it is.
- **A brand with a released version is refused,** naming the choice to switch on purpose
  (`SWITCH`), since a released brand keeps the base it was released with. Given that choice
  for the brand, the change starts the brand's next major version on the new base, not
  released, as a copy of its newest version, and leaves every released version as it was.
  Where its newest version is not released and of a major above every released one, that
  version, rewritten, is the next major already, and no other is started.
- **A brand the change moves** keeps the base its released versions name: the change is
  refused where the folders give it, at its new place, a base other than the one a released
  version of it names, and no switch is for it. Its versions not released are rewritten to
  name the base the folders give it there, as a brand's that stays are.
- **Each version started** is listed not released, which the caller writes into the list
  (`with_listed`).

Nothing here writes: the caller adds what `Rebased` holds to its change. A version of a brand
the change moves is rewritten at the path it lies at before the change.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from _lib import places, records
from _lib.libraries import BuildsOn, Held, Library, LibraryError, Version, readable
from _lib.library_folder import LIBRARY_FILE
from _lib.places import BRAND, Place

#: The choice to switch a released brand's base on purpose, which a command takes once for each
#: such brand, by its name or its place.
SWITCH = "--switch"


class RebaseRefused(Exception):
    """A change that would give a brand that stays a base it cannot take: the message says
    which brand, and how to go on."""


@dataclass(frozen=True)
class Base:
    """A brand as another names it as its base: its name, the major it fits and its place."""

    name: str
    major: int
    place: Place

    def said(self) -> str:
        return f"{places.said(self.name, self.place)}, major {self.major}"


@dataclass(frozen=True)
class Rebased:
    """What a change writes for the brands that stay: each `library.yaml` rewritten, by its
    path; each version started, by its folder, with its files by their paths within it, a copy
    of the file a path names or the bytes given; each version started, with its place, to list
    not released; and what it says of each, a line each."""

    rewritten: Mapping[Path, bytes]
    started: Mapping[Path, Mapping[str, Path | bytes]]
    listed: tuple[tuple[str, Version, Place], ...]
    said: tuple[str, ...]


def rebase(
    held: Held,
    after: Collection[Place],
    named: Mapping[Place, Base],
    switched: Collection[str],
    why: str,
    moved: Mapping[Place, Place] | None = None,
) -> Rebased:
    """What a change writes for each brand that stays where it lies, and each it moves, `held`
    reading the location before the change and `after` giving the places that hold a brand once
    it is made. `named` gives the brand at each place the change brings, which `held` does not
    hold yet; `moved` gives the place each brand the change moves goes to; `switched` names, by
    name, each brand that stays the person switches on purpose; `why` says what the change does,
    in a refusal and in what it says. Raises RebaseRefused, naming every released brand the
    change would give another base, and a brand switched that it would not, or that it moves."""
    moved = moved or {}
    before = sorted(place for place in held.places.values() if place.word == BRAND)
    run = _Run(held, named, {new: old for old, new in moved.items()}, why)
    refused: list[str] = []
    rebased: set[str] = set()
    for place in before:
        name = _name_at(held, place)
        if place in moved:
            refusal = run.carry(name, moved[place], places.folder_bases(moved[place], after))
            if refusal is not None:
                refused.append(refusal)
            continue
        if place not in after:
            continue
        given = places.folder_bases(place, after)
        if run.names(places.folder_bases(place, before)) == run.names(given):
            continue
        rebased.add(name)
        released = [each for each in held.versions(name) if held.released(name, each)]
        if released and name not in switched:
            refused.append(_refusal(held, name, place, run.base(given[0]), why))
            continue
        run.rewrite(name, place, given)
        if released:
            run.next_major(name, place, released, run.base(given[0]))
    if refused:
        raise RebaseRefused("; ".join(refused))
    carried = sorted(set(switched) & {_name_at(held, place) for place in moved})
    if carried:
        shown = ", ".join(held.said(each) for each in carried)
        raise RebaseRefused(
            f"{SWITCH} names {shown}, which moves once {why}: a switch is for a brand that stays "
            f"where it lies, and a brand that moves keeps the base its released versions name"
        )
    unasked = sorted(set(switched) - rebased)
    if unasked:
        shown = ", ".join(held.said(each) for each in unasked)
        raise RebaseRefused(
            f"{SWITCH} names {shown}, whose base the folders give does not change once {why}: "
            f"name only a brand the change would give another base"
        )
    return Rebased(run.rewritten, run.started, tuple(run.listed), tuple(run.lines))


def base_of(held: Held, place: Place) -> Base:
    """The brand at `place` as a brand names it as its base: its name, and the major of its
    newest version the installed capability reads. Raises RebaseRefused where the location
    holds none there, or none it reads."""
    try:
        name = held.name_of(places.Reference(str(place), place=place))
    except places.Unresolved as exc:
        if place == places.STANDARD_BRAND:
            raise RebaseRefused(
                f"the location holds no brand at `{place}`: bring it with `pkit visual add {place}`"
            ) from exc
        raise RebaseRefused(f"{exc}: {exc.fix}") from exc
    found, unread = readable(held, name)
    if not found:
        why = f": {'; '.join(unread)}" if unread else ""
        raise RebaseRefused(
            f"the location holds no version of {held.said(name)} the installed capability "
            f"reads{why}"
        )
    return Base(name, found[0].version.major, place)


def switched_brand(held: Held, text: str) -> str:
    """The brand a person switches on purpose, named by its name or its place, by its name.
    Raises RebaseRefused where it names no brand the location holds."""
    try:
        return held.name_of(places.library_reference(text, (BRAND,)))
    except places.Unresolved as exc:
        raise RebaseRefused(f"{SWITCH} {exc}: {exc.fix}") from exc


def builds_on(library: Sequence[BuildsOn], base: Base | None) -> list[dict[str, object]]:
    """`builds-on` naming `base` as the brand's base, or no base where it is None: each library
    of `library` that is no base and not `base` itself, kept, then `base`."""
    kept: list[dict[str, object]] = [
        {"name": each.name, "major": each.major}
        for each in library
        if not each.base and (base is None or each.name != base.name)
    ]
    if base is not None:
        kept.append({"name": base.name, "major": base.major, "base": True})
    return kept


class _Run:
    """What a rebase writes and says, gathered brand by brand. `arrived` gives, for each place a
    brand the change moves goes to, the place it lies at before the change."""

    def __init__(
        self, held: Held, named: Mapping[Place, Base], arrived: Mapping[Place, Place], why: str
    ) -> None:
        self.held = held
        self.named = named
        self.arrived = arrived
        self.why = why
        self.rewritten: dict[Path, bytes] = {}
        self.started: dict[Path, Mapping[str, Path | bytes]] = {}
        self.listed: list[tuple[str, Version, Place]] = []
        self.lines: list[str] = []

    def base(self, place: Place | None) -> Base | None:
        """The brand at `place` as a base, or None for no base."""
        if place is None:
            return None
        if place in self.named:
            return self.named[place]
        if place in self.arrived:
            return replace(base_of(self.held, self.arrived[place]), place=place)
        return base_of(self.held, place)

    def names(self, given: Sequence[Place | None]) -> tuple[str | None, ...]:
        """The names of the brands at the places `given`, None for no base, or no brand there."""
        return tuple(self._name(each) for each in given)

    def carry(self, name: str, place: Place, given: tuple[Place | None, ...]) -> str | None:
        """The brand `name`, which the change moves to `place`, where the folders give it the
        bases `given`: the refusal where a released version of it names none of them; else each
        version not released rewritten to name the first, and None."""
        names = self.names(given)
        for version in self.held.versions(name):
            if not self.held.released(name, version):
                continue
            library = _library(self.held, name, version)
            base = library.base.name if library.base else None
            if base not in names:
                there = " or ".join(
                    "no base" if at is None else places.said(each, at) if each else f"`{at}`"
                    for at, each in zip(given, names, strict=True)
                )
                was = self.held.said(base) if base is not None else "no base"
                return (
                    f"{places.said(f'{name}@{version}', self.held.place(name))} is released on "
                    f"{was}, and at `{place}` the folders give it {there} as its base, once "
                    f"{self.why}, while a released brand keeps the base it was released with: "
                    f"move it where the folders give it that base"
                )
        self.rewrite(name, place, given)
        return None

    def rewrite(self, name: str, place: Place, given: tuple[Place | None, ...]) -> None:
        """Each version of `name`, which lies at `place` once the change is made, not released
        and naming none of the bases `given`, rewritten to name the first."""
        names = set(self.names(given))
        for version in self.held.versions(name):
            if self.held.released(name, version):
                continue
            library = _library(self.held, name, version)
            if (library.base.name if library.base else None) in names:
                continue
            base = self.base(given[0])
            path = self.held.folders[name][version] / LIBRARY_FILE
            said = places.said(f"{name}@{version}", place)
            self.rewritten[path] = _with(path, said, builds_on(library.builds_on, base))
            self.lines.append(
                f"rewrote the base of {said} to {_shown(base)}, as the folders give it once "
                f"{self.why}"
            )

    def next_major(
        self, name: str, place: Place, released: Sequence[Version], base: Base | None
    ) -> None:
        """The next major version of `name`, on `base`, a copy of its newest version; none
        where that version is not released and of a major above every released one, which
        `rewrite` gave the new base."""
        newest = self.held.versions(name)[0]
        if not self.held.released(name, newest) and newest.major > max(v.major for v in released):
            return
        version = Version(newest.major + 1, 0, 0)
        source = self.held.folders[name][newest]
        library = _library(self.held, name, newest)
        said = self.held.said(name, newest)
        files: dict[str, Path | bytes] = {
            path.relative_to(source).as_posix(): path for path in self.held.files(name, newest)
        }
        files[LIBRARY_FILE] = _with(
            source / LIBRARY_FILE, said, builds_on(library.builds_on, base), version
        )
        self.started[source.parent / str(version)] = files
        self.listed.append((name, version, place))
        self.lines.append(
            f"started {places.said(f'{name}@{version}', place)}, not released, on "
            f"{_shown(base)}, a copy of {said}; its released versions keep the base they were "
            f"released with"
        )

    def _name(self, place: Place | None) -> str | None:
        """The name of the brand at `place`, or None for no base, or no brand there."""
        if place is None:
            return None
        if place in self.named:
            return self.named[place].name
        held = self.arrived.get(place, place)
        try:
            return self.held.name_of(places.Reference(str(held), place=held))
        except places.Unresolved:
            return None


def with_listed(text: str, shown: str, listed: Sequence[tuple[str, Version, Place]]) -> str:
    """`text`, the list's, with each version `listed` entered not released, every other byte
    kept; `shown` names the list in a refusal. Raises RebaseRefused where it cannot take one
    as text."""
    for library, version, _ in listed:
        path = ["libraries", library, "versions"]
        try:
            text = records.with_entry(text, path, str(version), {"released": False}, each="version")
        except records.RecordError as exc:
            raise RebaseRefused(f"{shown} cannot take `{version}` as text: {exc}") from exc
    return text


def _name_at(held: Held, place: Place) -> str:
    return next(name for name, at in held.places.items() if at == place)


def _shown(base: Base | None) -> str:
    return base.said() if base is not None else "no base"


def _refusal(held: Held, name: str, place: Place, base: Base | None, why: str) -> str:
    return (
        f"{held.said(name)} has a released version, and once {why} the folders give it "
        f"{_shown(base)}, as its base, while a released brand keeps the base it was released "
        f"with: to switch it on purpose, give `{SWITCH} {place}`, which starts its next major "
        f"version on the new base, not released, and leaves its released versions as they were"
    )


def _library(held: Held, name: str, version: Version) -> Library:
    try:
        return held.library(name, version)
    except LibraryError as exc:
        raise RebaseRefused(f"{held.said(name, version)} cannot be read: {exc}") from exc


def _with(
    path: Path, said: str, entries: list[dict[str, object]], version: Version | None = None
) -> bytes:
    """The text of the `library.yaml` at `path` naming `entries` as what it builds on, and
    `version` where one is given, every other byte kept. Raises RebaseRefused where it cannot
    be read or take them as text."""
    try:
        text = path.read_bytes().decode("utf-8")
        if version is not None:
            text = records.with_value(text, [], "version", str(version), each="field")
        text = records.with_value(text, [], "builds-on", entries, each="field")
    except (OSError, UnicodeDecodeError, records.RecordError) as exc:
        raise RebaseRefused(f"{said} cannot take its new base: {exc}") from exc
    return text.encode("utf-8")
