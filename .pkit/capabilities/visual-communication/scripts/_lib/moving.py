"""Moving a library, or an owner with all it holds, to another place in the library folder
(visual-communication DEC-084 points 1, 3, 4 and 6). The layout, its places, its reserved words
and the base the folders give a brand, is `places`'; what the move writes for the brands is
`rebasing`'s, and for the pieces `repointing`'s. This module plans the move and writes it.

- **What moves** (`plan`): a library, named by its place, such as `acme/parts`, to another place
  under the same kind word; or an owner, named by its owners, such as `boardgame/chess`, to
  other owners, with every library and owner it holds. Its folder moves whole, every file a
  copy of its bytes, whatever git sees.
- **What stays:** each library's name, and so every lock, every library version, the list and
  every declaration of written code. The pieces' places of the moved libraries are rewritten,
  and their references by name stay (`repointing`).
- **The brands** (`rebasing.rebase`): a brand moved keeps the base its released versions name,
  and its versions not released are rewritten to the base the folders give it at its new
  place; a brand that stays, whose base the folders give changes, is rewritten where it has no
  released version, refused where it has one, and switched on purpose by name.
- **An owner folder the move empties** is removed: the nearest folder above the moved one that
  holds nothing else, and each above it that holds nothing but that, up to the library folder.
  One that still holds anything stays.
- **Refused before any write,** with the reason: a source that holds no library, or lies under
  `standard`, whose libraries the capability ships; a target with a reserved word, under
  `standard`, of another kind word, or that holds anything already; an owner moved into one of
  its own owners; a folder that holds a link; a move of a library a final piece names by its
  place, naming those pieces, since a final piece's files do not change (DEC-017 point 3); and
  a brand whose base the move would change, as `rebasing` refuses.
- **Written as one change** (`write`), whose diff the person reviews (DEC-003 point 2): the
  run shows each file it rewrites as a diff first (`diff`), and a dry run shows it and writes
  nothing.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import places, rebasing, repointing
from _lib.files import Change, FileError, refuse_links
from _lib.libraries import Held, Version
from _lib.location import walked
from _lib.places import BRAND, FOLDER, KIND_WORDS, STANDARD, Place


class MoveRefused(Exception):
    """A move that cannot be made: the message says why, and how to go on."""


@dataclass(frozen=True)
class Asked:
    """What a person asks of a move: what moves, a library's place or an owner's owners, as
    typed; where it goes, the same way; and each brand that stays, by its name or its place,
    whose base they switch on purpose."""

    source: str
    target: str
    switched: tuple[str, ...] = ()


@dataclass(frozen=True)
class Planned:
    """A move checked and not yet written: the folder that moves and its new folder, each
    relative to the project root, with the files it lands with, by their paths within it; the
    folder the move empties, the moved one or one above it; each library moved, by its name,
    with its place before and after; what it writes for the brands; each `library.yaml` of a
    brand moved that it rewrites, by its path before the move and within the folder, with its
    new text; the pieces' files it rewrites; and the list's path and new text, where a switch
    lists a version."""

    root: Path
    source: str
    target: str
    files: Mapping[str, Path | bytes]
    emptied: str
    moved: tuple[tuple[str, Place, Place], ...]
    rebased: rebasing.Rebased
    rewritten: tuple[tuple[str, str, bytes], ...]
    pieces: tuple[repointing.Rewritten, ...]
    list_path: str
    list_text: str | None


def plan(root: Path, location: str, asked: Asked) -> Planned:
    """The move `asked` in `location`, every file it writes checked. Raises MoveRefused, naming
    what stops it, so `write` refuses nothing."""
    held = Held(root, location)
    owners, word = _source(held, location, asked.source)
    target_owners = _target(owners, word, asked.source, asked.target)
    source = _folder(location, owners, word)
    target = _folder(location, target_owners, word)
    _refuse_taken(held, root, target, asked.target)
    moved = _moved(held, owners, word, target_owners)
    try:
        repointed = repointing.repoint(root, location, {old: new for _, old, new in moved})
    except repointing.RepointRefused as exc:
        raise MoveRefused(str(exc)) from exc
    if repointed.finals:
        shown = "; ".join(f"`{name}` ({why})" for name, why in repointed.finals)
        raise MoveRefused(
            f"a final piece names a library `{asked.source}` holds by its place, and no command "
            f"changes a final piece's files, so it would name a place that holds no library: "
            f"{shown}. Leave the library where it lies"
        )
    why = f"`{asked.source}` moves to `{asked.target}`"
    brands = {old: new for _, old, new in moved if old.word == BRAND}
    after = [brands.get(each, each) for each in held.places.values() if each.word == BRAND]
    try:
        switched = tuple(rebasing.switched_brand(held, each) for each in asked.switched)
        rebased = rebasing.rebase(held, after, {}, switched, why, brands)
    except rebasing.RebaseRefused as exc:
        raise MoveRefused(str(exc)) from exc
    files, rewritten = _files(root, source, rebased.rewritten)
    for path in (root / target, *rebased.rewritten, *rebased.started):
        try:
            refuse_links(root, path)
        except FileError as exc:
            raise MoveRefused(str(exc)) from exc
    emptied = _emptied(root, f"{location}/{FOLDER}", source, target)
    return Planned(
        root,
        source,
        target,
        files,
        emptied,
        moved,
        rebased,
        rewritten,
        repointed.files,
        held.list_path,
        _list_text(root, held.list_path, rebased.listed),
    )


def write(planned: Planned, change: Change) -> None:
    """Write a planned move as the next steps of `change`, and take them: each brand that stays
    rewritten or started, the moved folder at its new place, the folder it empties removed,
    the pieces' files, then the list. Raises WriteFailed where a write fails, every file then
    as it was before the run, or named."""
    root = planned.root
    for path, text in planned.rebased.rewritten.items():
        if not _within(path, root / planned.source):
            change.write(path, text)
    for folder, files in planned.rebased.started.items():
        change.add_folder(folder, files)
    change.add_folder(root / planned.target, planned.files)
    change.remove_folder(root / planned.emptied)
    for each in planned.pieces:
        change.write(root / each.rel, each.after.encode("utf-8"))
    if planned.list_text is not None:
        change.write(root / planned.list_path, planned.list_text.encode("utf-8"))
    change.commit()


def diff(planned: Planned) -> list[str]:
    """Each file the move rewrites as a unified diff, a line each: the pieces' files, and each
    brand's `library.yaml` it rewrites, at the path it lies at after the move."""
    root = planned.root
    lines: list[str] = []
    for each in planned.pieces:
        lines.extend(_unified(each.rel, each.rel, each.before, each.after))
    for path, text in sorted(planned.rebased.rewritten.items()):
        rel = path.relative_to(root).as_posix()
        if not _within(path, root / planned.source):
            lines.extend(_unified(rel, rel, _text(path), text.decode("utf-8")))
    for before, inside, text in planned.rewritten:
        after = f"{planned.target}/{inside}"
        lines.extend(_unified(before, after, _text(root / before), text.decode("utf-8")))
    return lines


def report(planned: Planned) -> list[str]:
    """What a move says, a line each: each library moved, what it wrote for the brands, each
    piece's file it rewrote, the owner folders it removed, and the list."""
    lines = [
        f"moved {places.said(name, old)} to `{new}`, its name kept"
        for name, old, new in planned.moved
    ]
    lines.extend(planned.rebased.said)
    lines.extend(f"rewrote the places in {each.rel}" for each in planned.pieces)
    if planned.emptied != planned.source:
        lines.append(f"removed {planned.emptied}/, which the move left empty")
    for name, version, place in planned.rebased.listed:
        said = places.said(f"{name}@{version}", place)
        lines.append(f"listed {said} in {planned.list_path}, not released")
    return lines


def _source(held: Held, location: str, text: str) -> tuple[tuple[str, ...], str | None]:
    """The owners and the kind word `text` names as what moves: a library's place, or an
    owner's owners and no kind word. Raises MoveRefused where it names no library the move
    may take, nor an owner that holds one."""
    parts = text.split("/")
    if parts[0] == STANDARD:
        raise MoveRefused(
            f"`{text}` lies under `{STANDARD}`, whose libraries the capability ships, each at the "
            f"place its record of releases names: no move takes them"
        )
    if parts[-1] in KIND_WORDS:
        place = Place.parse(text)
        if place is None:
            raise MoveRefused(
                f"`{text}` is no library's place: a place is its owners, then a kind word, such "
                f"as `acme/parts` or `boardgame/chess/brand`"
            )
        try:
            held.name_of(places.Reference(text, place=place))
        except places.Unresolved as exc:
            raise MoveRefused(f"{exc}: {exc.fix}") from exc
        return place.owners, place.word
    try:
        owners = places.own_owners(text)
    except places.Unresolved as exc:
        raise MoveRefused(f"{exc}: {exc.fix}") from exc
    if not any(_under(place.owners, owners) for place in held.places.values()):
        raise MoveRefused(
            f"`{location}/{FOLDER}/{text}` holds no library: name an owner that holds one, or a "
            f"library's place, its owners then its kind word"
        )
    return owners, None


def _target(owners: tuple[str, ...], word: str | None, source: str, text: str) -> tuple[str, ...]:
    """The owners `text` names as where the library at `owners` and `word` goes, or the owner
    `owners` itself where `word` is None. Raises MoveRefused where it is no place of the
    project's own, of another kind word, or an owner the moved owner holds."""
    try:
        if word is None:
            target = places.own_owners(text)
        else:
            place = places.own_place(text)
            if place.word != word:
                raise MoveRefused(
                    f"`{source}` lies under the kind word `{word}`, and a library keeps its kind "
                    f"word: name a place under `{word}`, such as `{Place(place.owners, word)}`"
                )
            target = place.owners
    except places.Unresolved as exc:
        raise MoveRefused(f"{exc}: {exc.fix}") from exc
    if word is None and _under(target, owners):
        raise MoveRefused(
            f"`{text}` lies in the owner `{source}` itself, and an owner cannot move into one of "
            f"its own owners: name owners outside it"
        )
    return target


def _refuse_taken(held: Held, root: Path, target: str, text: str) -> None:
    """Refuse a target that holds a library, or anything, already."""
    place = Place.parse(text)
    holding = held.named_at.get(place) if place is not None else None
    if holding:
        shown = " and ".join(places.said(each, place) for each in holding)
        raise MoveRefused(
            f"`{text}` holds {shown} already, and an owner holds one library of each kind: "
            f"move it to a place that holds none"
        )
    if (root / target).exists() or (root / target).is_symlink():
        raise MoveRefused(f"{target}/ exists already: move it to a place that holds nothing yet")


def _moved(
    held: Held, owners: tuple[str, ...], word: str | None, target: tuple[str, ...]
) -> tuple[tuple[str, Place, Place], ...]:
    """Each library the move takes, by its name, with its place before and after it."""
    found = []
    for name, place in sorted(held.places.items(), key=lambda item: item[1]):
        if word is not None and place == Place(owners, word):
            found.append((name, place, Place(target, word)))
        elif word is None and _under(place.owners, owners):
            found.append((name, place, Place((*target, *place.owners[len(owners) :]), place.word)))
    return tuple(found)


def _files(
    root: Path, source: str, rewritten: Mapping[Path, bytes]
) -> tuple[dict[str, Path | bytes], tuple[tuple[str, str, bytes], ...]]:
    """The files the moved folder lands with, by their paths within it: each it holds, as it
    lies, and each `library.yaml` of a brand moved that `rewritten` rewrites, in its new text;
    and those rewrites, each with its path before and its path within the folder. Raises
    MoveRefused where the folder holds a link, which a copy would not keep."""
    folder = root / source
    try:
        refuse_links(root, folder)
    except FileError as exc:
        raise MoveRefused(str(exc)) from exc
    files: dict[str, Path | bytes] = {}
    for rel in walked(root, source, links=True):
        if (root / rel).is_symlink():
            raise MoveRefused(
                f"{rel} is a link, which a move would not keep: put the file itself in its place"
            )
        files[rel[len(source) + 1 :]] = root / rel
    within = []
    for path, text in sorted(rewritten.items()):
        if _within(path, folder):
            inside = path.relative_to(folder).as_posix()
            files[inside] = text
            within.append((path.relative_to(root).as_posix(), inside, text))
    return files, tuple(within)


def _emptied(root: Path, top: str, source: str, target: str) -> str:
    """The folder the move empties, relative to the project root: the moved folder, or the
    farthest folder above it, below `top`, that holds nothing but the moved one and the folders
    above it, and that the target does not lie in."""
    folder = root / source
    while folder.parent != root / top and not _within(root / target, folder.parent):
        if [each.name for each in folder.parent.iterdir()] != [folder.name]:
            break
        folder = folder.parent
    return folder.relative_to(root).as_posix()


def _list_text(
    root: Path, list_path: str, listed: Sequence[tuple[str, Version, Place]]
) -> str | None:
    """The list's text once it takes each version a switch starts, not released; None where a
    switch starts none. Raises MoveRefused where it cannot be read, or take them as text."""
    if not listed:
        return None
    try:
        text = (root / list_path).read_bytes().decode("utf-8")
        return rebasing.with_listed(text, list_path, listed)
    except (OSError, UnicodeDecodeError) as exc:
        raise MoveRefused(f"{list_path} cannot be read: {exc}") from exc
    except rebasing.RebaseRefused as exc:
        raise MoveRefused(str(exc)) from exc


def _folder(location: str, owners: tuple[str, ...], word: str | None) -> str:
    """The folder of the library at `owners` and `word`, or of the owner `owners` where `word`
    is None, relative to the project root."""
    return "/".join((location, FOLDER, *owners, *([word] if word is not None else [])))


def _under(owners: tuple[str, ...], above: tuple[str, ...]) -> bool:
    """Whether the owners `owners` lie in the owner `above`, or are it."""
    return owners[: len(above)] == above


def _within(path: Path, folder: Path) -> bool:
    """Whether `path` is `folder` or lies in it."""
    return path == folder or folder in path.parents


def _text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def _unified(before: str, after: str, old: str, new: str) -> list[str]:
    return [
        line.rstrip("\n")
        for line in difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{before}",
            tofile=f"b/{after}",
        )
    ]
