"""The drawings a component shows, as its file names them (visual-communication DEC-097 points 1,
2 and 4).

An image part names a drawing by its file name, `image: {file: cover.svg}`, in the component's
own `parts` or in those of one of its layouts. This module reads that from a component's data:

- **Each drawing it shows** (`shown_by`), with the part and the layout that show it.
- **The output its picture is kept as** (`output_of`), named by library, component and part, as
  `games.cover.scene`, or `piece.cover.scene` for a piece's own component, and by the layout too
  where the component has several, as `games.cover.wide.scene`. A piece's own outputs are single
  names, so none is ever taken for one of these.
- **The colours its drawings name** (`colours`), each a component token of the component that
  shows it, whose value is the file's. Drawings of one component that name one colour share its
  token, so two values fail, as does a name the component's `tokens` declares too.

A drawing that cannot be read gives no colour: the image that shows it says why.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import svg_drawings
from _lib.findings import FAILS, Finding
from _lib.names import PIECE, is_language, is_name
from _lib.pictures import FOLDER
from _lib.reading import ReadError, read_yaml

#: The folder of a library's version that holds its components, one file each, and the key of
#: a component's file that declares its component tokens.
_COMPONENTS = "components"
_TOKENS = "tokens"

#: What parts a picture's language from the rest of its output's name, where each language has a
#: picture of its own (`made_scenes`).
IN_LANGUAGE = "@"


@dataclass(frozen=True)
class Shown:
    """A drawing a component's image part names: the part, the layout whose part it is, None for
    the component's own, the file's name, and the key path that names it."""

    part: str
    layout: str | None
    file: str
    where: str


@dataclass(frozen=True)
class Colour:
    """A colour a component's drawings name: the component, the name, its value as a colour
    token's, and the component's file and the key path of the image that shows the drawing."""

    component: str
    name: str
    value: Mapping[str, Any]
    file: str
    where: str


def names_drawing(file: object) -> bool:
    """Whether an image part's `file` names a drawing, by its extension, in capitals or not: a name
    of another shape is refused where the drawing is read."""
    return isinstance(file, str) and file.lower().endswith(f".{svg_drawings.EXTENSION}")


def shown_by(data: Mapping[str, Any]) -> Iterator[Shown]:
    """Each drawing the component of the data `data` shows, in the order of its file."""
    yield from _in_parts(data.get("parts"), None, "parts")
    layouts = data.get("layouts")
    for name, layout in (layouts if isinstance(layouts, Mapping) else {}).items():
        if isinstance(layout, Mapping):
            yield from _in_parts(layout.get("parts"), str(name), f"layouts.{name}.parts")


def _in_parts(parts: Any, layout: str | None, at: str) -> Iterator[Shown]:
    for name, part in (parts if isinstance(parts, Mapping) else {}).items():
        image = part.get("image") if isinstance(part, Mapping) else None
        file = image.get("file") if isinstance(image, Mapping) else None
        if isinstance(file, str) and names_drawing(file):
            yield Shown(str(name), layout, file, f"{at}.{name}.image.file")


def output_of(use: str, part: str, layout: str | None = None) -> str:
    """The output the picture of the drawing that `part` of the component `use` shows is kept
    as; `layout` is given where the component has several, and the part lies in one."""
    return ".".join([*use.split("/"), *([layout] if layout is not None else []), part])


def is_output(name: object) -> bool:
    """Whether `name` is of the shape of such an output's name, or of a 3D scene's picture, which
    may end in its language (`made_scenes.output_of`)."""
    if not isinstance(name, str):
        return False
    named, parted, language = name.partition(IN_LANGUAGE)
    segments = named.split(".")
    return (
        len(segments) in (3, 4)
        and all(is_name(segment) for segment in segments)
        and (not parted or is_language(language))
    )


def token_path(library: str, component: str, name: str) -> str:
    """The component token of the colour `name` of a drawing `component` shows."""
    return f"component.{library}.{component}.{name}"


def colours(
    folder: Path, *, name: str, library: str = "", root: Path | None = None
) -> tuple[list[Colour], list[Finding]]:
    """The colours the drawings of each component of the version of the library `name` at
    `folder` name, each once for each component, with what is wrong in them. `library` is
    `<name>@<version>`, and findings name files relative to `root` when given."""
    found: list[Colour] = []
    problems: list[Finding] = []
    for path in sorted((folder / _COMPONENTS).glob("*.yaml")):
        data = _naming_a_drawing(path)
        if data is None:
            continue
        file = path.relative_to(root).as_posix() if root is not None else path.as_posix()
        declared = data.get(_TOKENS)
        held: dict[str, tuple[str, str]] = {}

        def fails(message: str, where: str, fix: str, file: str = file) -> None:
            problems.append(
                Finding(
                    svg_drawings.COLOUR, FAILS, message, file=file, where=where, fix=fix,
                    library=library,
                )
            )  # fmt: skip

        for shown in shown_by(data):
            drawing = _drawing(folder / FOLDER / shown.file)
            for colour, value in (drawing.colours if drawing is not None else {}).items():
                said = f"`{name}/{path.stem}`: `{shown.file}` names the colour `{colour}`"
                if isinstance(declared, Mapping) and colour in declared:
                    fails(
                        f"{said}, which the component declares under `{_TOKENS}` too: a name is "
                        "a drawing's colour or the component's own token, never both",
                        shown.where,
                        "rename the colour in the drawing, or the token",
                    )
                elif colour not in held:
                    held[colour] = (value, shown.file)
                    token = svg_drawings.token_value(value)
                    found.append(Colour(path.stem, colour, token, file, shown.where))
                elif held[colour][0] != value:
                    was, other = held[colour]
                    fails(
                        f"{said} as `{value}`, and `{other}` as `{was}`: the drawings of one "
                        "component share a name's token, so they give it one value",
                        shown.where,
                        "give the two one value, or rename one",
                    )
    return found, problems


def _naming_a_drawing(path: Path) -> Mapping[str, Any] | None:
    """The data of the component's file at `path`, or None where it names no drawing or cannot
    be read. A file whose text holds no drawing's extension is not read as YAML."""
    try:
        if f".{svg_drawings.EXTENSION}" not in path.read_text(encoding="utf-8"):
            return None
        data = read_yaml(path)
    except (OSError, UnicodeDecodeError, ReadError):
        return None
    return data if is_name(path.stem) and isinstance(data, Mapping) else None


def _drawing(path: Path) -> svg_drawings.Drawing | None:
    if not svg_drawings.is_bare_name(path.name) or path.is_symlink():
        return None
    try:
        return svg_drawings.read(path.read_bytes())
    except (OSError, svg_drawings.Unreadable):
        return None


def holder_of(output: str) -> str:
    """The holder of the drawing whose picture is `output`: `piece`, or its library's name."""
    return output.partition(".")[0]


def is_pieces(output: str) -> bool:
    """Whether `output` is of a piece's own drawing, which no brand reaches (DEC-035 point 5)."""
    return holder_of(output) == PIECE
