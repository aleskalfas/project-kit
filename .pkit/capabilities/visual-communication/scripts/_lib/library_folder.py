"""What in a location's library folder does not fit the layout by owner and kind, which the
check refuses (visual-communication DEC-084 points 1 to 4 and 6), and what a run of the
migration left there for a person (point 7). The layout itself, its kind words, its reserved
words and the base the folders give a brand, is `places`'; this module judges the folder
against it, from the files the location lists (`Held`).

- **An owner** is a folder that holds a kind word's folder or an owner, a version folder
  aside. A top folder that holds version folders, `<name>/<version>/`, is the migration's: it
  places them, or leaves them for a person, and the check names each as `library-unplaced`
  or `library-both` (`Held.unplaced_findings`), never as a fault of the layout.

**Each of these fails where the project corrects it** (DEC-002 point 7):

- `library-stray`: in the library folder or an owner's, a folder that is neither a kind
  word's nor an owner.
- `owner-name`: an owner named with a reserved word (a kind word, `piece`, or `standard`
  below the top) or with no name. What it holds is not judged, since no command reads it.
- `library-second`: a second library of one kind in an owner: the versions at one place
  name more than one library.
- `library-foundations`: `foundations` under an owner other than `standard`.
- `library-standard`: under `standard`, anything but a library the capability ships, at
  the place its record names.
- `library-loose`: a file, or a folder, that lies in no version's folder: in the library
  folder (its list aside), an owner's folder or a library's. A folder that holds a
  `library.yaml` and is not named `X.Y.Z` is `library-folder`'s (`Held.findings`). A
  brand's house style is none: `house_style` judges where a file of its name lies (DEC-096
  point 1).
- `library-kind`: a version whose file declares another kind than its kind word.
- `component-kind-word`: a component of a version named with a kind word (point 4).
- `base-place`: a version of a brand, not released, whose file names another base than
  the one the folders give it (`places.folder_bases`). A released version is held to the
  base it was released with, so only the brand's newer versions are held to the folders'
  (point 6).

The last three lie in a version and name it, so in a released version, which only its
releaser corrects, or in a copy of a library the capability ships, each asks for attention
instead and never fails (`findings.as_read`). A version the list does not name is
`version-unlisted` (`Held.findings`).

**Asks the project for attention:** `library-emptied`, a top folder of the library folder that
holds no file the location lists, as a run of the migration that moved all its versions away
leaves one (point 7). It is read from the folders as they lie, since git lists no empty
folder.

Each finding names a library by its place and its name (point 4).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from _lib import house_style, places, shipped
from _lib.findings import ATTENTION, FAILS, PROJECT, Finding
from _lib.libraries import FOLDER, PLACE_COMMAND, Held, LibraryError, Version
from _lib.names import is_name
from _lib.places import BRAND, FOUNDATIONS, KIND_WORDS, RESERVED, STANDARD, STANDARD_BRAND, Place
from _lib.root import SHIPPED

#: Each version folder's own file, which names its library and makes it a version's.
LIBRARY_FILE = "library.yaml"

#: The list's own file, the one file the library folder holds outside its owners.
LIST_FILE = places.LIST.removeprefix(f"{FOLDER}/")

#: What a library's folder holds, said in a finding that names something else in it.
_VERSIONS_ONLY = (
    f"a library's folder holds only its versions, each a folder `X.Y.Z` with its `{LIBRARY_FILE}`"
)


@dataclass
class _Folder:
    """A folder the location lists files under: its folders, by name, and its files' names."""

    folders: dict[str, _Folder] = field(default_factory=dict)
    files: list[str] = field(default_factory=list)

    def is_version(self) -> bool:
        """Whether it holds a version's `library.yaml`; its own name says whether it is one."""
        return LIBRARY_FILE in self.files

    def is_owner(self) -> bool:
        """Whether it holds a kind word's folder or an owner, a version folder aside."""
        return any(
            name in KIND_WORDS or (not _version_folder(name, sub) and sub.is_owner())
            for name, sub in self.folders.items()
        )


def findings(held: Held, ships: Mapping[str, Place] | None = None) -> list[Finding]:
    """What in the library folder `held` reads does not fit the layout, and the top folders
    a run of the migration left empty. `ships` gives the place of each library the capability
    ships, by name, read from its record unless given (`shipped_places`)."""
    judge = _Judge(held, shipped_places() if ships is None else ships)
    laid = [rel for rel in held.every_file if not house_style.is_named(rel)]
    judge.folders(_tree(laid, f"{held.location}/{FOLDER}/"))
    judge.versions()
    return [*judge.found, *emptied(held)]


def shipped_places(folder: Path = SHIPPED) -> dict[str, Place]:
    """The place of each library the capability whose folder is `folder` ships, the installed
    one unless given, by name, as its record names it; a library whose place cannot be read is
    left out, the capability's own fault."""
    found = {}
    for library in shipped.read(folder):
        try:
            found[library.name] = library.project_place()
        except (shipped.ShippedError, LibraryError):
            continue
    return found


def emptied(held: Held) -> list[Finding]:
    """Each top folder of the library folder that holds no file the location lists, which asks
    the project for attention (DEC-084 point 7)."""
    top = held.root / held.location / FOLDER
    if not top.is_dir() or top.is_symlink():
        return []
    prefix = f"{held.location}/{FOLDER}/"
    holding = {
        rel[len(prefix) :].split("/")[0] for rel in held.every_file if rel.startswith(prefix)
    }
    return [
        Finding(
            "library-emptied",
            ATTENTION,
            f"`{prefix}{path.name}` holds no file, as a run of `{PLACE_COMMAND}` leaves a top "
            f"folder whose versions it moved to their places",
            file=f"{prefix}{path.name}",
            fix="take the empty folder out",
            who=PROJECT,
        )
        for path in sorted(top.iterdir())
        if path.is_dir() and not path.is_symlink() and path.name not in holding
    ]


class _Judge:
    """One reading of the library folder against the layout."""

    def __init__(self, held: Held, ships: Mapping[str, Place]) -> None:
        self.held = held
        self.ships = ships
        self.top = f"{held.location}/{FOLDER}"
        #: The library that lies at each place, where the folders name one.
        self.at_place = {place: name for name, place in held.places.items()}
        self.found: list[Finding] = []

    # -- the folders

    def folders(self, tree: _Folder) -> None:
        """The library folder's own files and its top folders."""
        for name in tree.files:
            if name != LIST_FILE:
                self._loose((name,), "the library folder holds its list and its owners alone")
        for name, folder in sorted(tree.folders.items()):
            if folder.is_owner():
                if name == STANDARD:
                    self._standard(folder)
                elif _owner_named(name):
                    self._owner((name,), folder)
                else:
                    self._owner_name((name,))
            elif not any(_version_folder(each, sub) for each, sub in folder.folders.items()):
                self._stray((name,))

    def _owner(self, owners: tuple[str, ...], folder: _Folder) -> None:
        """An owner's folder: its libraries by kind word, and the owners it holds."""
        for name in folder.files:
            self._loose((*owners, name), "an owner's folder holds its libraries and owners alone")
        for name, sub in sorted(folder.folders.items()):
            path = (*owners, name)
            if name in KIND_WORDS:
                self._library(Place(owners, name), sub)
            elif _version_folder(name, sub) and len(owners) == 1:
                continue  # the migration's: a version of the earlier layout, `library-unplaced`
            elif not sub.is_owner():
                self._stray(path)
            elif _owner_named(name):
                self._owner(path, sub)
            else:
                self._owner_name(path)

    def _standard(self, folder: _Folder) -> None:
        """`standard`, which holds only the libraries the capability ships, each at the place
        its record names (DEC-084 point 2)."""
        for name in folder.files:
            self._loose((STANDARD, name), "`standard` holds the capability's own libraries alone")
        for name, sub in sorted(folder.folders.items()):
            if name in KIND_WORDS:
                place = Place((STANDARD,), name)
                library = self.at_place.get(place)
                if library is not None and self.ships.get(library) != place:
                    self._not_shipped(place, library)
                self._library(place, sub)
            elif _version_folder(name, sub):
                continue  # the migration's: a version of the earlier layout, `library-unplaced`
            else:
                self._not_shipped_folder(name)

    def _library(self, place: Place, folder: _Folder) -> None:
        """A library's folder, which holds its versions alone."""
        name = self.at_place.get(place)
        if place.word == FOUNDATIONS and place.owners != (STANDARD,):
            self._foundations(place, name)
        where = (*place.owners, place.word)
        for each in folder.files:
            self._loose((*where, each), _VERSIONS_ONLY, place, name)
        for each, sub in sorted(folder.folders.items()):
            if sub.is_version():
                continue  # a version, or a folder not named `X.Y.Z`: `library-folder`
            self._loose((*where, each), _VERSIONS_ONLY, place, name)

    # -- the versions

    def versions(self) -> None:
        """Each place's libraries, and each version's kind, components and base."""
        for place, names in sorted(self.held.named_at.items()):
            if len(names) > 1:
                self._second(place, names)
        for name in self.held.names():
            place = self.held.places[name]
            for version in self.held.versions(name):
                if self.held.file_fault(name, version) is not None:
                    continue  # `library-unreadable`
                library = self.held.library(name, version)
                said = self.held.said(name, version)
                label = library.label
                where = self.held.where(name, version)
                if library.kind != place.kind:
                    self.found.append(
                        Finding(
                            "library-kind",
                            FAILS,
                            f"{said} declares the kind `{library.kind}`, and its kind word "
                            f"`{place.word}` holds a library of the kind `{place.kind}`",
                            file=f"{where}/{LIBRARY_FILE}",
                            where="kind",
                            fix=f"move {self.held.said(name)} under the kind word of its kind, "
                            f"`{places.word_of(library.kind, name)}`, or mend its `kind`",
                            library=label,
                        )
                    )
                for word in self._components(name, version):
                    self.found.append(
                        Finding(
                            "component-kind-word",
                            FAILS,
                            f"{said} holds a component named `{word}`, a kind word, which no "
                            f"component takes",
                            file=f"{where}/components/{word}.yaml",
                            fix="rename the component, and each `use` that names it",
                            library=label,
                        )
                    )
                if library.kind == "brand" and not self.held.released(name, version):
                    named = library.base.name if library.base else None
                    self._base(place, said, named, f"{where}/{LIBRARY_FILE}", label)

    def _components(self, name: str, version: Version) -> list[str]:
        """The components of a version named with a kind word."""
        folder = self.held.folders[name][version]
        return sorted(
            path.stem
            for path in self.held.files(name, version)
            if path.parent == folder / "components"
            and path.suffix == ".yaml"
            and path.stem in KIND_WORDS
        )

    def _base(self, place: Place, said: str, named: str | None, file: str, label: str) -> None:
        """A version of a brand, not released, against the base the folders give it."""
        brands = [each for each in self.at_place if each.word == BRAND]
        bases = places.folder_bases(place, brands)
        given: list[str | None] = []
        for base in bases:
            if base is None:
                given.append(None)
                continue
            name = self._name_at(base)
            if name is None:
                return  # the place's library cannot be told, which another finding names
            given.append(name)
        if named in given:
            return
        shown = self.held.said(named) if named is not None else "no base"
        base = places.said(str(given[0]), bases[0])
        if bases[0] is not None and bases[0] != STANDARD_BRAND:
            reason = f"the folders give it {base}, the nearest brand above it"
            fix = f"name {base} as its base in `builds-on`, with `base: true`"
        else:
            reason = f"the folders give it {base} or none, since no brand lies above it"
            fix = f"name {base} as its base in `builds-on`, with `base: true`, or none"
        self.found.append(
            Finding(
                "base-place",
                FAILS,
                f"{said} names {shown} as its base, and {reason}",
                file=file,
                where="builds-on",
                fix=f"{fix}; or move the brand to where the folders give it the base it names",
                library=label,
            )
        )

    def _name_at(self, place: Place) -> str | None:
        """The library at `place`, or for `standard/brand`, which the location may not hold, the
        library the capability ships there."""
        if place in self.at_place:
            return self.at_place[place]
        return next((name for name, at in self.ships.items() if at == place), None)

    # -- the findings

    def _path(self, parts: Iterable[str]) -> str:
        return "/".join((self.top, *parts))

    def _stray(self, parts: tuple[str, ...]) -> None:
        path = self._path(parts)
        self.found.append(
            Finding(
                "library-stray",
                FAILS,
                f"`{path}` is neither a kind word's folder nor an owner: an owner holds libraries "
                f"under the kind words `{'`, `'.join(KIND_WORDS)}`, and owners",
                file=path,
                fix="move what it holds to a library's place, `<owner>/<kind word>/<version>/`, "
                "or take it out",
            )
        )

    def _owner_name(self, parts: tuple[str, ...]) -> None:
        path = self._path(parts)
        word = parts[-1]
        why = (
            f"`{word}` is a reserved word, which no owner takes"
            if word in RESERVED
            else f"`{word}` is no name of lower-case words"
        )
        self.found.append(
            Finding(
                "owner-name",
                FAILS,
                f"the owner `{'/'.join(parts)}` is not read, since {why}: the kind words name "
                f"libraries' folders, `piece` names the piece itself, and `standard` is the "
                f"capability's",
                file=path,
                fix="rename the owner with a name that is no reserved word",
            )
        )

    def _second(self, place: Place, names: list[str]) -> None:
        shown = ", ".join(f"`{name}`" for name in names)
        self.found.append(
            Finding(
                "library-second",
                FAILS,
                f"the versions at `{place}` name {shown}, and an owner holds one library of "
                f"each kind",
                file=places.library_path(self.held.location, place),
                fix="keep one library at the place, and move each other under an owner of its own",
            )
        )

    def _foundations(self, place: Place, name: str | None) -> None:
        shown = places.said(name, place) if name is not None else f"`{place}`"
        parts = Place(place.owners, places.PARTS)
        self.found.append(
            Finding(
                "library-foundations",
                FAILS,
                f"{shown} lies under the kind word `{FOUNDATIONS}`, which only "
                f"`{STANDARD}` holds: the foundations are the capability's own",
                file=places.library_path(self.held.location, place),
                fix=f"move a component library of the project's to `{parts}`",
            )
        )

    def _not_shipped(self, place: Place, name: str) -> None:
        said = places.said(name, place)
        self.found.append(
            Finding(
                "library-standard",
                FAILS,
                f"{said} is no library the capability ships at that place: `{STANDARD}` holds "
                f"the capability's own libraries alone, each at the place its record names",
                file=places.library_path(self.held.location, place),
                fix=f"move {said} under an owner of the project's",
            )
        )

    def _not_shipped_folder(self, name: str) -> None:
        path = self._path((STANDARD, name))
        self.found.append(
            Finding(
                "library-standard",
                FAILS,
                f"`{path}` lies under `{STANDARD}`, which holds the capability's own libraries "
                f"alone, under their kind words",
                file=path,
                fix="move it under an owner of the project's",
            )
        )

    def _loose(
        self, parts: tuple[str, ...], why: str, place: Place | None = None, name: str | None = None
    ) -> None:
        path = self._path(parts)
        held = place is not None and name is not None
        library = f" of {places.said(name, place)}" if held else ""
        self.found.append(
            Finding(
                "library-loose",
                FAILS,
                f"`{path}`{library} lies in no version's folder: {why}",
                file=path,
                fix="move it into a version's folder, or take it out",
            )
        )


def _tree(files: Iterable[str], prefix: str) -> _Folder:
    """The folders the files under `prefix` lie in, by name."""
    top = _Folder()
    for rel in files:
        if not rel.startswith(prefix):
            continue
        *folders, name = rel[len(prefix) :].split("/")
        at = top
        for each in folders:
            at = at.folders.setdefault(each, _Folder())
        at.files.append(name)
    return top


def _version_folder(name: str, folder: _Folder) -> bool:
    """Whether `folder`, named `name`, is a version's: named `X.Y.Z` and holding its
    `library.yaml`."""
    try:
        Version.parse(name)
    except ValueError:
        return False
    return folder.is_version()


def _owner_named(name: str) -> bool:
    """Whether an owner below the top, or a top one other than `standard`, may take `name`."""
    return is_name(name) and name not in RESERVED
