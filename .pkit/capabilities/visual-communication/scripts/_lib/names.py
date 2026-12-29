"""The shapes of names, ids, token paths and language tags, and the reserved words
(DEC-002 point 4, DEC-004 points 4 and 7).

- **One name shape for every name** a person gives: a library, a component, a field, an
  option and its words, a state, a concept, a layout, a slot, an exposed part or point, an
  axis, a mode, a role's segment, a piece, a series, a produced output, a declaration.
  Lower-case words of letters and digits joined by single hyphens, starting with a letter,
  and the whole name none of the words YAML reads as another value than text
  (`YAML_WORDS`); a word inside a longer name, as in `turn-on`, is no such value (DEC-085
  point 3). So a name holds no `.`, `/` or `#`, and YAML never reads one as a number, a
  yes-or-no or nothing.
- **A token path's segments** take the same words, and may start with a digit, as in
  `space.3`. The segments are joined by `.`.
- **An id** starts with a letter and holds letters, digits, `-` and `_`. It is none of the
  words of `YAML_WORDS`, in any case.
- **A language** is a lower-case tag: two or three letters, then subtags of two to eight
  letters or digits.

Standard library only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

NAME = r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$"
SEGMENT = r"^[a-z0-9]+(-[a-z0-9]+)*$"
ID = r"^[A-Za-z][A-Za-z0-9_-]*$"
LANGUAGE = r"^[a-z]{2,3}(-[a-z0-9]{2,8})*$"

#: The words YAML reads as another value than text where they stand alone: a yes-or-no in
#: YAML 1.1 (`y`, `n`, `yes`, `no`, `on`, `off`) or in YAML 1.2 too (`true`, `false`), and
#: nothing (`null`), each with the value it is read as. No name is one, and no id is one in
#: any case (DEC-002 point 4).
YAML_WORDS: Mapping[str, str] = {
    "y": "true",
    "n": "false",
    "yes": "true",
    "no": "false",
    "on": "true",
    "off": "false",
    "true": "true",
    "false": "false",
    "null": "null",
}

#: The keys every mapping that places a component reserves (DEC-002 point 4), the
#: methodology's container among them.
RESERVED_PLACING_KEYS = ("id", "use", "concept", "state", "override", "pkit")

#: The methodology's container key (COR-053 point 10), which the capability never reads.
CONTAINER = "pkit"

#: The fields that bind a file of the capability's format, which its top reserves too.
BINDING_KEYS = ("pkit_schema", "schema_version")

#: What `use` names for a component of the piece itself.
PIECE = "piece"

#: The group of component tokens (DEC-004 point 7).
COMPONENT = "component"

#: The key under which the foundations declare an order's roles, a name no colour family
#: takes, so nothing that names a family may name it (DEC-032 points 1 and 6).
ORDER = "order"

#: The group the private tokens a code writer carries out lie under, which no library and
#: no top group of the shared roles takes (DEC-004 point 7, DEC-091 point 2).
PRIVATE = "private"

#: The first word of the name of each axis a brand adds of its own, with one word or more
#: after it, as in `own-season`. No shared axis's name starts with it, and no marked name of
#: the engine does, so none of them meets a brand's own axis (DEC-057 points 1 and 2).
OWN = "own"

#: Names no library takes: the piece's own word for `use`, the component tokens' group, and
#: the group of private tokens carried out. The top groups of the shared roles are reserved
#: too, read from the foundations.
RESERVED_LIBRARY_NAMES = (PIECE, COMPONENT, PRIVATE)

_NAME = re.compile(NAME)
_SEGMENT = re.compile(SEGMENT)
_ID = re.compile(ID)
_LANGUAGE = re.compile(LANGUAGE)


def is_name(s: object) -> bool:
    """Whether `s` takes the one name shape, and is, taken whole, no word YAML reads as
    another value."""
    return isinstance(s, str) and _NAME.match(s) is not None and s not in YAML_WORDS


def takes_own_prefix(name: str) -> bool:
    """Whether `name`, a name, takes the prefix of a brand's own axes: `own-` and a word or
    more after it (DEC-057 point 1)."""
    return name.startswith(f"{OWN}-")


def starts_with_own(name: str) -> bool:
    """Whether the first word of `name`, a name, is `own`: it takes the prefix of a brand's
    own axes, or is `own` alone (DEC-057 point 2)."""
    return name == OWN or takes_own_prefix(name)


def yaml_value(name: object) -> str | None:
    """The value YAML reads `name` as where it is no text, as YAML writes it: `true`, `false`
    or `null`. `name` is a word of `YAML_WORDS` in any case, or what a file's reading already
    made of one. None where YAML reads it as text, or it is neither."""
    if name is None:
        return "null"
    if isinstance(name, bool):
        return "true" if name else "false"
    return YAML_WORDS.get(name.lower()) if isinstance(name, str) else None


def quoted(name: object) -> str:
    """`name` as a refusal shows it, with the value YAML reads it as where that is no text."""
    value = yaml_value(name)
    if value is None:
        return f"`{name}`"
    return f"`{name if isinstance(name, str) else value}` (YAML reads it as {value})"


def name_problem(name: object, of: str) -> str | None:
    """Why `name` cannot be `of`'s name, such as a piece's, naming the part of the one name
    shape it breaks (DEC-002 point 4), or None where it takes the shape. A value read from a
    file that is not text, such as a number, is shown as it prints."""
    if is_name(name):
        return None
    shown = str(name)
    if not shown[:1].isalpha():
        return f"{of} name begins with a letter, and `{shown}` does not"
    if shown in YAML_WORDS:
        return (
            f"{of} name, taken whole, is not one YAML reads as another value than text, and "
            f"`{shown}` is one"
        )
    return (
        f"{of} name is lower-case words of letters and digits joined by single hyphens, and "
        f"`{shown}` is not"
    )


def is_segment(s: object) -> bool:
    """Whether `s` takes the shape of one segment of a token path."""
    return isinstance(s, str) and _SEGMENT.match(s) is not None


def is_token_path(s: object) -> bool:
    """Whether `s` is a token path: segments joined by `.`."""
    return isinstance(s, str) and all(is_segment(part) for part in s.split("."))


def is_id(s: object) -> bool:
    """Whether `s` takes the id shape and is no word YAML reads as another value, in any
    case."""
    return isinstance(s, str) and _ID.match(s) is not None and s.lower() not in YAML_WORDS


def is_language(s: object) -> bool:
    """Whether `s` is a language tag of the shape the capability takes."""
    return isinstance(s, str) and _LANGUAGE.match(s) is not None


def split_use(use: str) -> tuple[str, str]:
    """A `use`'s library and component: `<library>/<component>`, or `piece/<component>`
    for a component of the piece. Raises ValueError for another shape."""
    library, slash, component = use.partition("/")
    if not slash or not is_name(library) or not is_name(component):
        raise ValueError(
            f"`use: {use}` is not `<library>/<component>`, each a name of lower-case words"
        )
    return library, component


def library_name_problem(name: str, shared_top_groups: tuple[str, ...] = ()) -> str | None:
    """Why `name` cannot name a library, or None: it takes the name shape, and is neither a
    reserved word nor the name of a top group of the shared roles (DEC-004 point 7)."""
    if not is_name(name):
        return f"`{name}` is not a name of lower-case words of letters and digits joined by hyphens"
    if name in RESERVED_LIBRARY_NAMES:
        return f"`{name}` is reserved: no library takes it"
    if name in shared_top_groups:
        return f"`{name}` is a top group of the shared roles, so no library takes it"
    return None
