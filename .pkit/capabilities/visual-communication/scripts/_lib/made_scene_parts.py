"""The parts of a component that show a 3D scene: the image that names its file, and the title its
picture draws (visual-communication DEC-099 points 1, 3 and 4).

`layout` reads a component and lays it out, and asks here what these parts may give:

- **What is wrong in them** (`read_image`, `read_title`), as a component is read.
- **Which title a picture draws** (`drawn_by`), and **the output it is kept as** (`output`).
- **The names an image lists** (`listed`): the roles and the models the 3D scene reads.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Protocol

from _lib import made_scenes, names


class PartLike(Protocol):
    """What is read of a part: `layout.Part` is one."""

    @property
    def name(self) -> str: ...

    @property
    def kind(self) -> str: ...

    @property
    def spec(self) -> Mapping[str, Any]: ...

    @property
    def props(self) -> Mapping[str, Any]: ...


class ComponentLike(Protocol):
    """What is read of a component: `layout.Component` is one."""

    @property
    def use(self) -> str: ...

    @property
    def parts(self) -> Mapping[str, PartLike]: ...


#: Records what is wrong at a key path of the component's file, or reads the value there.
Fault = Callable[[str, str], None]
Reader = Callable[[str, Any], None]


def read_image(part: PartLike, use: str, *, fault: Fault, role: Reader, length: Reader) -> None:
    """Reads what the image `part` of the component `use` gives beside a 3D scene's file (DEC-099
    points 1 and 4): the brand's colour roles and the models the 3D scene reads, and its overhang.
    Only such an image gives them, and only a piece's own component shows one. It gives its height,
    since a 3D scene has no proportions of its own."""
    where, props = f"parts.{part.name}.image", part.props
    given = [key for key in made_scenes.KEYS if key in props]
    if not made_scenes.names_scene(props.get("file")):
        for key in given:
            fault(
                f"{where}.{key}",
                f"the image `{part.name}` gives `{key}` and shows no 3D scene, whose file "
                f"ends in `.{made_scenes.EXTENSION}`",
            )
        return
    file = props["file"]
    if not _of_the_piece(use):
        fault(
            f"{where}.file",
            f"the image `{part.name}` shows the 3D scene `{file}`, which only a component of "
            "the piece's own may: it is made for one page",
        )
    if not made_scenes.is_bare_name(file):
        fault(
            f"{where}.file",
            f"`{file}` is no 3D scene's bare name: lower-case letters, digits and hyphens, "
            f"from a letter, then `.{made_scenes.EXTENSION}`",
        )
    if "height" not in part.spec:
        fault(
            f"parts.{part.name}",
            f"the image `{part.name}` needs `height`: a 3D scene has no proportions of its own",
        )
    for key in (made_scenes.ROLES, made_scenes.MODELS):
        if key in props and not _is_list_of_names(props[key]):
            fault(f"{where}.{key}", f"`{key}` is a list of names")
        elif key == made_scenes.ROLES:
            for place, named in enumerate(listed(part, key)):
                role(f"{where}.{key}.{place}", named)
    if made_scenes.OVERHANG in props:
        length(f"{where}.{made_scenes.OVERHANG}", props[made_scenes.OVERHANG])


def read_title(
    parts: Mapping[str, PartLike], part: PartLike, value: object, *, fault: Fault
) -> None:
    """Reads the picture `value` that the title `part` says draws it (DEC-099 point 3): an image
    part of the same component that shows a 3D scene, which draws one title, a text of the
    content."""
    at = f"parts.{part.name}.text.{made_scenes.DRAWN_BY}"
    image = parts.get(value) if isinstance(value, str) else None
    if image is None or not made_scenes.names_scene(image.props.get("file")):
        fault(at, f"the text `{part.name}` names `{value}`, no image of a 3D scene")
    elif "content" not in part.props:
        fault(at, f"the text `{part.name}` shows a fact, which no 3D scene draws")
    elif {"sign", "ground"} & set(part.props):
        fault(
            at,
            f"the text `{part.name}` gives a run a sign or a ground, and a 3D scene draws "
            "letters alone",
        )
    elif drawn_by(parts, image.name) != part.name:
        fault(at, f"the 3D scene `{value}` draws another text already, and draws one")


def drawn_by(parts: Mapping[str, PartLike], image: str) -> str | None:
    """The text part of `parts` that the 3D scene the image part `image` shows draws, the first
    that names it; None where none does (DEC-099 point 3)."""
    return next(
        (
            part.name
            for part in parts.values()
            if part.kind == "text" and part.props.get(made_scenes.DRAWN_BY) == image
        ),
        None,
    )


def output(
    component: ComponentLike, image: PartLike, file: str, layout: str | None, language: str
) -> str:
    """The output the picture of the 3D scene `file` is kept as, one for each language where it
    draws a title (DEC-099 points 1 and 3); none, as `""`, where the component may not show it."""
    if not _of_the_piece(component.use) or not made_scenes.is_bare_name(file):
        return ""
    titled = drawn_by(component.parts, image.name) is not None
    return made_scenes.output_of(component.use, image.name, layout, language if titled else None)


def listed(image: PartLike, key: str) -> tuple[str, ...]:
    """The names the image lists under `key`, its roles or its models; none where it gives no list
    of names, which is recorded when the component is read."""
    held = image.props.get(key)
    return tuple(held) if _is_list_of_names(held) else ()


def _is_list_of_names(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(each, str) for each in value)


def _of_the_piece(use: str) -> bool:
    return use.partition("/")[0] == names.PIECE
