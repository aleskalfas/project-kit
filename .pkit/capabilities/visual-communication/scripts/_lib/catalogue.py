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
- **The mark** (point 1, `marked_list`, `mark_problems`). A top marks one list field of its
  own `x-pkit-catalogue: true` as its catalogue's list, and the engine reads the list it
  marks so; a mark anywhere else is refused where the component is read.
- **Where `:cases` is read** (point 5, `repeat_issue`, `drawn_through_cases`). Only a top
  that marks its catalogue's list, or a drawing of one of its layouts, repeats over
  `:cases`, and no part repeats over the marked list itself.
- **What a top reads as `:cases`** (point 5, `entries`, `Given`): an entry for each item of
  the list the top marks as its catalogue's, `{id?, component, cases}`, and in each a case
  for each case, `{id, label, case}`, `case` the item's component drawn in that case. Each
  carries the key path in the content file of the fields it hands on, and the source of
  each key the engine sets.

Standard library only: the engine hands in what it reads of a component and the services
of an instance, so this module imports none of it.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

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

#: The source of a key of an entry that no key of the content file gives.
ENGINE = "engine"

#: The findings on a catalogue's cases (DEC-092 point 5): `:cases` read by a component that
#: marks no list as its catalogue's and draws no layout of a top that does; and a part that
#: repeats over the marked list itself, which is drawn only through `:cases`.
CASES_READ = "cases-read"
CASES_LIST = "cases-list"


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


# -- the list a top marks as its catalogue's


def marked_list(fields: Mapping[str, Any], lists: Collection[str]) -> str | None:
    """The list field `fields` marks as its catalogue's (DEC-092 point 1), where it marks one
    field alone, `x-pkit-catalogue: true`, and that field is one of its list fields, `lists`;
    else None."""
    marked = [
        name
        for name, schema in fields.items()
        if isinstance(schema, Mapping) and schema.get(MARK) is True
    ]
    return marked[0] if len(marked) == 1 and marked[0] in lists else None


def mark_problems(
    fields: Mapping[str, Any],
    declared: Any,
    lists: Collection[str],
    pages: Collection[str],
    *,
    top: bool,
    marks_below: Callable[[Any, str], list[str]],
) -> list[tuple[str, str]]:
    """Where a component marks its catalogue's list as no component may, and why, as `(key
    path, message)` (DEC-092 point 1). Only a top's own list field, one at most, that holds
    no pages, takes the mark, directly on it, never below a field nor on the schema of all its
    fields. `fields` are its fields, `declared` the schema of all of them, `lists` its list
    fields, `pages` those that hold a top's pages, and `top` whether it is a top;
    `marks_below` gives the key path of each mark below a field's schema."""
    problems: list[tuple[str, str]] = []
    marked: list[str] = []
    for name, schema in fields.items():
        problems.extend(
            (
                below,
                f"marks a schema below the field `{name}` as its catalogue's list: only a "
                "top's own list field takes the mark",
            )
            for below in marks_below(schema, f"fields.properties.{name}")
        )
        if isinstance(schema, Mapping) and MARK in schema:
            marked.append(str(name))
    if isinstance(declared, Mapping) and MARK in declared:
        problems.append((f"fields.{MARK}", "marks the schema of all its fields"))
    if marked and not top:
        problems.append(("fields", f"marks a field `{MARK}`, and is no top component"))
    elif len(marked) > 1:
        named = ", ".join(f"`{name}`" for name in marked)
        problems.append(
            ("fields", f"marks {named} `{MARK}: true`: a top marks one list as its catalogue's")
        )
    for name in marked:
        where = f"fields.properties.{name}"
        if name not in lists:
            problems.append(
                (where, f"the field `{name}` is its catalogue's list, and no list field")
            )
        elif name in pages:
            problems.append((where, f"the field `{name}` holds its pages and its catalogue's list"))
    return problems


def repeat_issue(part: str, listed: Any, marked: str | None) -> tuple[str, str] | None:
    """The finding, as `(code, message)`, on the part `part` that repeats over `listed`, in a
    component that marks `marked` as its catalogue's list, or a drawing of a layout of a top
    that does (DEC-092 point 5): `:cases` where it marks none (`CASES_READ`), and the marked
    list itself, which is drawn only through `:cases` (`CASES_LIST`); None where neither."""
    if listed == CASES:
        if marked is not None:
            return None
        return (
            CASES_READ,
            f"the list `{part}` repeats over `{CASES}`, which only a top that marks a list "
            f"field `{MARK}: true`, or a drawing of one of its layouts, reads",
        )
    if marked is None or listed != marked:
        return None
    return (
        CASES_LIST,
        f"the list `{part}` repeats over `{listed}`, the list it marks as its catalogue's, "
        f"which is drawn only through `{CASES}`",
    )


def drawn_through_cases(listed: str, marked: str | None, repeats: Iterable[Any]) -> bool:
    """Whether `listed` is the list marked as the catalogue's, `marked`, and one of `repeats`,
    what each part that repeats repeats over, is `:cases`, which draws it (DEC-092 point 5)."""
    return marked is not None and listed == marked and CASES in repeats


# -- what `:cases` holds


class _Worded(Protocol):
    @property
    def words(self) -> Sequence[str]: ...


class Drawing(Protocol):
    """What the cases read of the component that draws an item: the `<library>/<component>`
    it is, whether it takes ends, its states, and its options, each with its words, in the
    order it declares them."""

    @property
    def use(self) -> str: ...

    @property
    def takes_ends(self) -> bool: ...

    @property
    def states(self) -> Mapping[str, Any]: ...

    @property
    def options(self) -> Mapping[str, _Worded]: ...


def entries(
    listed: Sequence[Any],
    *,
    name: str,
    trace: str,
    path: str | None,
    by_field: tuple[Drawing | None, Mapping[str, Any], str] | None,
    drawing_of: Callable[[Any, str], Drawing | None],
    note: Callable[[str, str], None],
    settings: Settings,
    content: str,
) -> list[Given]:
    """What `:cases` holds (DEC-092 point 5): an entry for each item of `listed`, the list
    `name` a top marks as its catalogue's, at the key path `path` in the content file and the
    trace `trace`, in the content's order, each with a case for each case `settings` spread
    (`_entry`). An item is drawn by the component its own `use` names, by `drawing_of`, else
    by the one its list's component field names, `by_field`: that component, the keys the
    field gives each item that names none, and the field's source. An item that is no
    mapping, repeats an id or names no component is left out, and reported to `note`, with
    its trace; so is one whose component takes ends, which the check of the content reports,
    since a tie is drawn only between its ends (point 1). An entry's step is its item's id,
    else its item's place in the list, so an item left out shifts no other's. `content` is
    the start of the source of a value the content gave."""
    found: list[Given] = []
    seen: set[str] = set()
    for index, item in enumerate(listed, start=1):
        key = item.get("id") if isinstance(item, Mapping) else None
        step = f"[{key}]" if key is not None else f"#{index}"
        at = f"{trace}{step}"
        if not isinstance(item, Mapping) or key in seen:
            note(at, f"{at}: an item of `{name}` is no mapping, or repeats its id")
            continue
        if key is not None:
            seen.add(key)
        given: dict[str, Any] = dict(item)
        sources: dict[str, str] = {}
        if "use" in item:
            component = drawing_of(item["use"], at)
        elif by_field is not None:
            component, from_field, field_source = by_field
            taken = {k: v for k, v in from_field.items() if k not in item}
            use = component.use if component is not None else None
            given = {**taken, **item, "use": use}
            sources = {k: f"{field_source}.{k}" for k in (*taken, "use")}
        else:
            note(
                at,
                f"{at}: an item of `{name}` names no component, by `use` or its list's "
                "component field",
            )
            continue
        if component is None or component.takes_ends:
            continue
        # The cases choose the state, so an item's own, or its list's, is not read.
        given.pop(STATE, None)
        sources.pop(STATE, None)
        item_path = None if path is None else f"{path}{step}"
        found.append(_entry(component, given, sources, item_path, step, settings, content))
    return found


def _entry(
    component: Drawing,
    given: Mapping[str, Any],
    sources: Mapping[str, str],
    item_path: str | None,
    step: str,
    settings: Settings,
    content: str,
) -> Given:
    """The entry of `:cases` for an item drawn by `component`, given `given`, whose keys
    come from `sources` where the list's component field gave them, else from the item
    at `item_path` in the content file (DEC-092 point 5): its id, where the item has one;
    its component, `<library>/<component>`; and a case for each case `settings` spread, from
    the states and options of words the component declares, each holding its id, its label
    and the item drawn in that case. A key the case sets, its state or an option's word that
    differs from the normal case's, names the case as its source; each other keeps the
    item's, so a field's source names the item."""
    options = {name: option.words for name, option in component.options.items() if option.words}
    normal = {
        name: given[name] if given.get(name) in words else words[0]
        for name, words in options.items()
    }
    held = {"case": item_path} if item_path is not None else {}
    cases: list[Given] = []
    for case in cases_of(tuple(component.states), options, normal, settings):
        source = f"{SOURCE}{case.id}"
        drawn, drawn_sources = dict(given), dict(sources)
        if case.state is not None:
            drawn[STATE], drawn_sources[STATE] = case.state, source
        for name, word in case.words.items():
            if word != normal[name]:
                drawn[name], drawn_sources[name] = word, source
        placed = Given(drawn, sources=drawn_sources, one_item=True)
        values = {"id": case.id, "label": case.label, "case": placed}
        named = {"id": source, "label": source}
        cases.append(Given(values, paths=held, sources=named))
    entry: dict[str, Any] = {"component": component.use, "cases": cases}
    entry_sources = {"component": sources.get("use", _item_source(content, item_path, "use"))}
    if "id" in given:
        entry["id"] = given["id"]
        entry_sources["id"] = _item_source(content, item_path, "id")
    return Given(entry, sources=entry_sources, step=step)


def _item_source(content: str, item_path: str | None, key: str) -> str:
    """The source of the key `key` of the item at `item_path` in the content file, whose
    sources start `content`, or the engine's where no key of the file gives it."""
    return f"{content}{item_path}.{key}" if item_path is not None else ENGINE
