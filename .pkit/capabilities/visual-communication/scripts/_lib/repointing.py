"""The places a location's pieces give libraries, rewritten for a move of those libraries
(visual-communication DEC-084 points 4 and 6, DEC-003 point 2, DEC-017 point 3). Which library
a reference names, by its name or its place, is `places`'; this module finds each reference a
piece writes by a place that moves, and writes the new place in its stead.

- **What it reads:** in each piece's `piece.yaml`, its `top`, its `brand` and each of its
  `notations`; in each content file of a language the piece lists, each `use`, at any depth,
  as the pipeline reads them (`pipeline.read_piece`). A language that is no language tag names
  no content file, as the pipeline refuses it.
- **What it rewrites:** each of those that names, by its place, a library the move moves, which
  takes the library's new place, a component's own name kept after it. A reference by name, and
  one by a place no moved library lies at, stays as written.
- **As text** (`_respelt`): each value is written again in its place, in the quotes it was
  written in, every other byte kept: comments, order, line endings and a byte-order mark. The
  text must read back as it was with those values, or the move is refused, naming the file.
- **A final piece** is changed by no command (DEC-017 point 3): each final piece that names a
  moved library by its place is named (`Repointed.finals`), for the move to refuse.
- **A file it cannot read** refuses the move, naming the file, since the move cannot tell
  whether it names a library that moves.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError
from ruamel.yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

from _lib import copies, places
from _lib import pipeline as pl
from _lib.names import is_language
from _lib.places import Place
from _lib.reading import ReadError, load_yaml

#: What a value names: a component, as a `use` does, or a library alone, as a brand does.
USE = "use"
LIBRARY = "library"

#: A path of keys, and of indexes in lists, from a file's top to a value.
_Path = tuple[object, ...]


class RepointRefused(Exception):
    """A piece's file a move cannot rewrite, or read: the message names it, and how to go on."""


@dataclass(frozen=True)
class Rewritten:
    """A piece's file the move rewrites: its path, relative to the project root, and its text
    before and after."""

    rel: str
    before: str
    after: str


@dataclass(frozen=True)
class Repointed:
    """What a move rewrites in the location's pieces, file by file, and each final piece that
    names a moved library by its place, by its name, with why it is final."""

    files: tuple[Rewritten, ...]
    finals: tuple[tuple[str, str], ...]


def repoint(root: Path, location: str, moved: Mapping[Place, Place]) -> Repointed:
    """The rewrite of every place the pieces of `location` give a library that `moved` moves,
    from its place to its new one. Raises RepointRefused where a piece's file cannot be read,
    or cannot take its new places as text."""
    files: list[Rewritten] = []
    finals: list[tuple[str, str]] = []
    for name in pl.piece_names(root, location):
        folder = f"{location}/{pl.PIECES}/{name}"
        rel = f"{folder}/{pl.PIECE_FILE}"
        if not (root / rel).is_file():
            continue
        text, data = _read(root, rel)
        found = _rewritten(rel, text, _in_piece, moved)
        languages = data.get("languages") if isinstance(data, Mapping) else None
        for language in languages if isinstance(languages, list) else []:
            if not is_language(language):
                continue
            content = f"{folder}/{pl.content_file(language)}"
            if (root / content).is_file():
                found.extend(_rewritten(content, _read(root, content)[0], _in_content, moved))
        if not found:
            continue
        why = copies.why_final(data, root / folder)
        if why:
            finals.append((name, why))
        else:
            files.extend(found)
    return Repointed(tuple(files), tuple(finals))


def _in_piece(path: _Path) -> str | None:
    """What the value at `path` of a `piece.yaml` names, or None where it names no library."""
    if path == ("top",):
        return USE
    if path == ("brand",) or (len(path) == 2 and path[0] == "notations"):
        return LIBRARY
    return None


def _in_content(path: _Path) -> str | None:
    """What the value at `path` of a content file names: a component, at a key `use`."""
    return USE if path and path[-1] == "use" else None


def moved_to(value: str, kind: str, moved: Mapping[Place, Place]) -> str:
    """`value`, a reference of `kind`, with the place it names given its new one where `moved`
    moves it; as written where it names a library by its name, or by a place that stays."""
    if kind == USE:
        try:
            reference, component = places.component_reference(value)
        except places.Unresolved:
            return value
        if reference.place in moved:
            return f"{moved[reference.place]}/{component}"
        return value
    place = Place.parse(value) if "/" in value else None
    return str(moved[place]) if place in moved else value


def _read(root: Path, rel: str) -> tuple[str, Any]:
    """The text of the YAML file `rel`, and its value. Raises RepointRefused."""
    try:
        text = (root / rel).read_bytes().decode("utf-8")
        return text, load_yaml(text, rel)
    except (OSError, UnicodeDecodeError, ReadError) as exc:
        raise RepointRefused(
            f"{rel} cannot be read, so the move cannot tell whether it names a library it "
            f"moves: {exc}: mend it, then move again"
        ) from exc


def _rewritten(
    rel: str, text: str, picks: Callable[[_Path], str | None], moved: Mapping[Place, Place]
) -> list[Rewritten]:
    """The file `rel` rewritten, where a value `picks` names a library `moved` moves; none
    where none does."""
    after = _respelt(rel, text, picks, moved)
    return [Rewritten(rel, text, after)] if after != text else []


def _respelt(
    rel: str, text: str, picks: Callable[[_Path], str | None], moved: Mapping[Place, Place]
) -> str:
    """`text` with each value `picks` names written again with its new place, in its place and
    in its quotes, every other byte kept. Raises RepointRefused where the text would not read
    back as it was with the new values."""
    try:
        top = YAML(typ="safe", pure=True).compose(text)
    except YAMLError as exc:
        raise RepointRefused(f"{rel} cannot be read: {exc}") from exc
    spans: list[tuple[int, int, str]] = []
    for node, kind in _scalars(top, (), picks, set()):
        value = moved_to(str(node.value), kind, moved)
        if value != node.value:
            quote = node.style if node.style in ("'", '"') else ""
            spans.append((node.start_mark.index, node.end_mark.index, f"{quote}{value}{quote}"))
    if not spans:
        return text
    written = text
    for start, end, value in sorted(spans, reverse=True):
        written = written[:start] + value + written[end:]
    wanted = _moved_data(load_yaml(text, rel), (), picks, moved)
    try:
        same = load_yaml(written, rel) == wanted
    except ReadError:
        same = False
    if not same:
        raise RepointRefused(
            f"{rel} cannot take the new places in place, as text: write each `use`, `top`, "
            f"`brand` and notation that names a library the move moves as a value on its own, "
            f"plain or in quotes, then move again"
        )
    return written


def _scalars(
    node: Node | None, path: _Path, picks: Callable[[_Path], str | None], seen: set[int]
) -> Iterator[tuple[ScalarNode, str]]:
    """Each value of the document under `node` that `picks` names, with what it names, each
    node once."""
    if node is None or id(node) in seen:
        return
    seen.add(id(node))
    if isinstance(node, MappingNode):
        for key, value in node.value:
            name = key.value if isinstance(key, ScalarNode) else None
            yield from _scalars(value, (*path, name), picks, seen)
    elif isinstance(node, SequenceNode):
        for index, item in enumerate(node.value):
            yield from _scalars(item, (*path, index), picks, seen)
    elif isinstance(node, ScalarNode):
        kind = picks(path)
        if kind is not None and node.style not in ("|", ">"):
            yield node, kind


def _moved_data(
    value: Any, path: _Path, picks: Callable[[_Path], str | None], moved: Mapping[Place, Place]
) -> Any:
    """`value`, read from a file, as it reads once each value `picks` names takes its new
    place."""
    if isinstance(value, Mapping):
        return {key: _moved_data(item, (*path, key), picks, moved) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str):
        return [_moved_data(item, (*path, at), picks, moved) for at, item in enumerate(value)]
    kind = picks(path) if isinstance(value, str) else None
    return moved_to(value, kind, moved) if kind is not None else value
