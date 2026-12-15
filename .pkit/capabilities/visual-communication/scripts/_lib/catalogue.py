"""A catalogue's cases (visual-communication DEC-092): the settings a piece names under
`cases`, the cases the engine computes from what a listed component declares, and the
mappings it gives a top in place of content.

- **The settings** (point 2). A piece's `cases` is `full`, or a mapping of three optional
  switches: `states`, `options`, both false where left out, and `cross`, `alone` where left
  out. `full` spreads states and options together (point 4). A piece that names none draws
  each listed component's normal case once (`Settings`).
- **A case** is one component drawn in one state or none, with one word for each of its
  options of words. The *normal case* is in no state, each option at the word its item
  gives, else its first word. To *spread* a thing is to draw a case for each of its values
  (Context).
- **The cases** (point 3, `cases_of`). `alone` draws the normal case, then each other value
  of each thing spread, the rest as in the normal case; `together` draws every combination
  of the values spread. Either starts with the normal case, a state before the options, the
  options in the order the component declares them, and each one's values with its normal
  word first, then its other words in their declared order.
- **A case's id** (point 5) is `normal` for the normal case. Any other's joins with `_`:
  `state` and its state's name where it has one, then each option whose word differs from
  the normal case's and that word, by option name in alphabetical order, as in
  `state_disabled_fill_tint`. No state's name, option's name or word holds `_`, so an id
  splits one way.
- **A case's label** names the case as code does: its state where it has one, then each
  option spread with its word, by option name in alphabetical order, as in `disabled, fill:
  tint`, untranslated. Where that names nothing, as for the normal case of a component
  whose states alone are spread, the label is the case's id, `normal`.
- **What a top reads as `:cases`** (point 5, `Given`): an entry for each item of the list
  the top marks as its catalogue's, `{id?, component, cases}`, and in each a case for each
  case, `{id, label, case}`, `case` the item's component drawn in that case. Each carries the
  key path in the content file of the fields it hands on, and the source of each key the
  engine sets.

Standard library only.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: The marked name by which a top reads its catalogue's cases (DEC-092 point 5).
CASES = ":cases"

#: The mark of the list field a top marks as its catalogue's (DEC-092 point 1).
MARK = "x-pkit-catalogue"

#: The field of a piece's own file that holds its settings, and the one word it takes in
#: place of them (DEC-092 points 2 and 4).
FIELD = "cases"
FULL = "full"

#: The switches of the settings, and how they spread: alone, the default, or together.
STATES = "states"
OPTIONS = "options"
CROSS = "cross"
ALONE = "alone"
TOGETHER = "together"
CROSSES = (ALONE, TOGETHER)
SWITCHES = (STATES, OPTIONS, CROSS)

#: The id of the normal case, and the mark that joins the words of any other's.
NORMAL = "normal"
JOIN = "_"

#: The key under which a case gives its state, which no option takes (DEC-002 point 4).
STATE = "state"

#: The keys of an entry and of a case, which the format fixes (DEC-002 point 4).
ENTRY_KEYS = ("id", "component", "cases")
CASE_KEYS = ("id", "label", "case")

#: The start of the source of a value a case sets (DEC-005 point 5).
SOURCE = "case:"


@dataclass(frozen=True)
class Settings:
    """A piece's settings of its cases (DEC-092 point 2): whether it spreads the states and
    the options, and how. The default draws each listed component's normal case once."""

    states: bool = False
    options: bool = False
    cross: str = ALONE


def settings_problem(value: Any) -> str | None:
    """Why `value`, a piece's `cases`, is no setting of its cases; None where it is one, or
    the piece names none."""
    if value is None or value == FULL:
        return None
    if not isinstance(value, Mapping):
        return f"is neither `{FULL}` nor a mapping of `{STATES}`, `{OPTIONS}` and `{CROSS}`"
    for key, given in value.items():
        if key not in SWITCHES:
            return f"takes no `{key}`: its switches are {', '.join(f'`{s}`' for s in SWITCHES)}"
        if key == CROSS and given not in CROSSES:
            return f"`{CROSS}` takes `{ALONE}` or `{TOGETHER}`, not `{given}`"
        if key != CROSS and not isinstance(given, bool):
            return f"`{key}` takes `true` or `false`, not `{given}`"
    return None


def settings_of(value: Any) -> Settings:
    """The settings `value`, a piece's `cases` that `settings_problem` accepts, gives."""
    if value == FULL:
        return Settings(states=True, options=True, cross=TOGETHER)
    if not isinstance(value, Mapping):
        return Settings()
    return Settings(
        states=value.get(STATES) is True,
        options=value.get(OPTIONS) is True,
        cross=TOGETHER if value.get(CROSS) == TOGETHER else ALONE,
    )


@dataclass(frozen=True)
class Case:
    """One case: its state, or None, the word of each option of words, its id and its
    label."""

    state: str | None
    words: Mapping[str, str]
    id: str
    label: str


def cases_of(
    states: Sequence[str],
    options: Mapping[str, Sequence[str]],
    normal: Mapping[str, str],
    settings: Settings,
) -> list[Case]:
    """Each case of a component that declares `states` and the options of words `options`,
    each with its words, in the order it declares them, whose normal case gives each the
    word of `normal`, as `settings` spreads them."""
    spread: list[tuple[str, tuple[str | None, ...]]] = []
    if settings.states and states:
        spread.append((STATE, (None, *states)))
    if settings.options:
        for name, words in options.items():
            first = normal[name]
            spread.append((name, (first, *(word for word in words if word != first))))
    at_normal = {key: values[0] for key, values in spread}
    if settings.cross == TOGETHER:
        keys = [key for key, _ in spread]
        chosen = [
            dict(zip(keys, picked, strict=True))
            for picked in itertools.product(*(values for _, values in spread))
        ]
    else:
        chosen = [at_normal] + [
            {**at_normal, key: value} for key, values in spread for value in values[1:]
        ]
    named = sorted(key for key, _ in spread if key != STATE)
    return [_case(choice, normal, named) for choice in chosen]


def _case(chosen: Mapping[str, str | None], normal: Mapping[str, str], named: list[str]) -> Case:
    """The case `chosen` picks, each option it leaves out at its normal word; `named`, the
    options spread, which its label names."""
    state = chosen.get(STATE)
    words = {name: str(chosen.get(name, word)) for name, word in normal.items()}
    steps = [STATE, state] if state is not None else []
    for name in sorted(words):
        if words[name] != normal[name]:
            steps += [name, words[name]]
    case_id = JOIN.join(steps) if steps else NORMAL
    said = ([state] if state is not None else []) + [f"{name}: {words[name]}" for name in named]
    return Case(state, words, case_id, ", ".join(said) or case_id)


class Given(dict[str, Any]):
    """A mapping the engine gives a top in place of content: an entry of `:cases`, a case of
    an entry, or the item a case draws (DEC-092 point 5). Beside its keys it carries the key
    path in the content file of each field it hands on (`paths`), the source of each key the
    engine sets (`sources`), the step of its trace where it takes none from an id (`step`),
    and whether what it places is drawn as a list's one item, whose place reads 1
    (`one_item`, DEC-092 point 1)."""

    def __init__(
        self,
        values: Mapping[str, Any],
        *,
        paths: Mapping[str, str] | None = None,
        sources: Mapping[str, str] | None = None,
        step: str | None = None,
        one_item: bool = False,
    ) -> None:
        super().__init__(values)
        self.paths = dict(paths or {})
        self.sources = dict(sources or {})
        self.step = step
        self.one_item = one_item
