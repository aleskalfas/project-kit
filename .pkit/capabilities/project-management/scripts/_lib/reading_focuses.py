"""What each reading of a reviewer looks for first
([project-management:DEC-107-focus-of-each-reading] points 1 and 2,
[project-management:DEC-108-project-sets-the-focuses] points 1 and 5).

A rule of a capability's reviewer contribution may name a focus for each of its
readings, beside their number, and a project's pm config may list the focuses it
wants for a reviewer (`_lib.project_readings`):

    focuses:
      - name: wrong numbers
        text: Check units, rounding and missing data.
      - what the task says      # in a project's list alone: a shipped focus, by its name

The name is what people see, and the text is what the reading's brief carries. A
list that cannot be read is a problem to report, never read as no focus.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: The key of a contribution's rule, and of the project's lists under `review.agents`.
FOCUSES_KEY = "focuses"

#: The keys a focus has.
FOCUS_KEYS = ("name", "text")


@dataclass(frozen=True)
class Focus:
    """The focus of one reading: its name, on one line, and the text for its brief."""

    name: str
    text: str


#: How one item of a list is read: from its number and the item, the focus, or None,
#: and the problems with it.
_ReadItem = Callable[[int, Any], tuple[Focus | None, list[str]]]


def parse(raw: Any, readings: int | None) -> tuple[tuple[Focus, ...], list[str]]:
    """The focuses in `raw`, a rule's list for its `readings`, None where that number
    itself cannot be read; or the problems with it, and then no focus."""
    if not isinstance(raw, list):
        return (), [f"must be a list of a `name` and a `text` for each reading, got {raw!r}"]
    focuses, problems = _each(raw, _own)
    if readings is not None and len(raw) != readings:
        problems.append(f"must hold one for each reading: {len(raw)} named, {readings} to take")
    return ((), problems) if problems else (focuses, [])


def parse_project(
    raw: Any, shipped: Mapping[str, Collection[str]] | None
) -> tuple[tuple[Focus, ...], list[str]]:
    """The focuses in `raw`, a project's list for one reviewer, whose capabilities ship
    the focuses `shipped`, each name with its texts; or the problems with it, and then
    no focus. With `shipped` None no plain name is looked up, and its focus is left
    out."""
    if not isinstance(raw, list) or not raw:
        return (), [
            "must be a list of one focus or more, each a shipped focus's name or a `name` "
            f"and a `text`, got {raw!r}"
        ]

    def read(number: int, item: Any) -> tuple[Focus | None, list[str]]:
        return _shipped(number, item, shipped) if isinstance(item, str) else _own(number, item)

    focuses, problems = _each(raw, read)
    return ((), problems) if problems else (focuses, [])


def texts_by_name(lists: Iterable[Sequence[Focus]]) -> dict[str, set[str]]:
    """Each name the focuses of `lists` have, with every text it has there."""
    found: dict[str, set[str]] = {}
    for focuses in lists:
        for focus in focuses:
            found.setdefault(focus.name, set()).add(focus.text)
    return found


def _each(raw: Sequence[Any], read: _ReadItem) -> tuple[tuple[Focus, ...], list[str]]:
    """Each item of `raw` as `read` reads it, no two with one name."""
    focuses: list[Focus] = []
    problems: list[str] = []
    for number, item in enumerate(raw, 1):
        focus, said = read(number, item)
        problems += said
        if focus is None:
            continue
        if any(focus.name == other.name for other in focuses):
            problems.append(f"gives focus {number} the name of another, `{focus.name}`")
        focuses.append(focus)
    return tuple(focuses), problems


def _own(number: int, item: Any) -> tuple[Focus | None, list[str]]:
    """A focus given by its name and its text."""
    name, text = (_text(item, key) for key in FOCUS_KEYS)
    problems = _name_problems(number, item.get("name") if isinstance(item, dict) else None)
    if not text:
        problems.append(f"must give focus {number} a `text`")
    if isinstance(item, dict):
        problems += [
            f"gives focus {number} a key no focus has, `{key}`: it has `name` and `text`"
            for key in item
            if key not in FOCUS_KEYS
        ]
    return (None if problems else Focus(name, text)), problems


def _shipped(
    number: int, item: str, shipped: Mapping[str, Collection[str]] | None
) -> tuple[Focus | None, list[str]]:
    """The shipped focus `item` names."""
    name = item.strip()
    if problems := _name_problems(number, item):
        return None, problems
    if shipped is None:
        return None, []
    texts = shipped.get(name, ())
    if len(texts) == 1:
        return Focus(name, *texts), []
    if texts:
        return None, [
            f"names focus {number}, `{name}`, which installed capabilities ship for this "
            "reviewer with different texts: give it a `text` of your own"
        ]
    known = ", ".join(f"`{one}`" for one in shipped) or "none"
    return None, [
        f"names focus {number}, `{name}`, which no installed capability ships for this "
        f"reviewer (shipped: {known}): correct the name, or give it a `text` of your own"
    ]


def _name_problems(number: int, given: Any) -> list[str]:
    """Why `given` is no name for focus `number`, if it is none."""
    if isinstance(given, str) and not given.strip():
        return [f"gives focus {number} an empty name"]
    if not isinstance(given, str) or len(given.strip().splitlines()) != 1:
        return [f"must give focus {number} a name on one line"]
    return []


def _text(item: Any, key: str) -> str:
    """The text under `key` of `item`, or "" where there is none."""
    value = item.get(key) if isinstance(item, dict) else None
    return value.strip() if isinstance(value, str) else ""


def for_each_reading(focuses: Sequence[Focus], readings: int) -> tuple[Focus | None, ...]:
    """The focus of each of a reviewer's `readings`, in order, among the `focuses` of its
    capability's rule. A reviewer that reads once takes none, nor does one that takes
    fewer readings than there are focuses, since the number does not say which to keep.
    Readings past the list take none."""
    if readings == 1 or readings < len(focuses):
        return (None,) * readings
    return (*focuses, *(None,) * (readings - len(focuses)))
