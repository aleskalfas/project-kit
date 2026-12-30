"""The signs in the agents' definitions: a tool gained, more to write, and another agent
chosen where a grant leaves the choice to the project (ADR-126 point 5).

What a definition grants is the tree's reader's answer (ADR-086), which definition is the
agent the picker's (ADR-087), and what a category holds the overlay reader's (ADR-110).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, cast

from project_kit import agent_definitions, agent_overlay_values, agent_tool_access
from project_kit.decisions_landing import NoAnswer
from project_kit.delegation.compared import Compared, Look, State, Unread, listed
from project_kit.delegation.other_names import altered_at, unread_at
from project_kit.delegation.reading import STAND_IN_FILES, stand_in_root
from project_kit.document_parts import parse_front_matter

_OVERLAY = agent_overlay_values.OVERLAY.as_posix()

#: Where the methodology and its components keep definitions, and what they rest on.
_FOLDER = ".pkit"


@dataclass(frozen=True)
class Definition:
    """One place's definition of an agent."""

    name: str
    place: str  # as the picker writes it
    path: str
    text: str
    is_agent: bool  # it is the one the picker names as the agent


#: A name with its place: which definition is which across the two states.
_Key = tuple[str, str]


def _definitions(state: State) -> Mapping[_Key, Definition]:
    """Each definition a place ships, save one its place holds two texts of, which no
    deploy writes."""
    found: dict[_Key, Definition] = {}
    try:
        with stand_in_root(state.tree) as stand_in:
            picks = agent_definitions.answer(stand_in, release=state.root / _FOLDER).picks
            for name, pick in picks.items():
                if pick.untold is not None:
                    raise Unread(f"which definition is the agent {name}, {pick.untold}")
                for each in pick.definitions:
                    if each.both_layouts:
                        continue
                    path = Path(each.files[0]).relative_to(stand_in).as_posix()
                    text = state.text(path) or ""
                    is_agent = pick.agent is not None and pick.agent.place == each.place
                    found[name, each.place] = Definition(name, each.place, path, text, is_agent)
    except NoAnswer as exc:
        raise Unread(exc.problem) from exc
    except agent_definitions.Unreachable as exc:
        raise Unread(exc.message) from exc
    return found


@dataclass(frozen=True)
class _Pair:
    """A definition at the landing state, with the one it is compared with: none where it
    is new, or where the change makes it the agent, so all it has is gained."""

    now: Definition
    was: Definition | None
    said: str


def _pairs(change: Compared) -> Iterator[_Pair]:
    before, after = change.tip.once(_definitions), change.landing.once(_definitions)
    for key, now in after.items():
        was = before.get(key)
        if was is None:
            yield _Pair(now, None, f"the new definition of {now.name}, {now.path},")
        elif now.is_agent and not was.is_agent:
            yield _Pair(now, None, f"{now.path}, which becomes the agent {now.name},")
        else:
            yield _Pair(now, was, f"the agent {now.name}")


# --- the tools -------------------------------------------------------------------------


def tools_gained(change: Compared, look: Look) -> None:
    unread_at(change, look, *STAND_IN_FILES)
    with look.part():
        for pair in _pairs(change):
            if pair.was is not None and pair.was.text == pair.now.text:
                continue
            with look.part():
                gained = _gained(_reader(change.root), pair)
                if gained:
                    look.found.append(f"{pair.said} gets {gained}")


def _reader(root: Path) -> ModuleType:
    try:
        return agent_tool_access.load_reader(root, ("tool_access", "gives_nothing_more"))
    except agent_tool_access.Unreachable as exc:
        raise Unread(str(exc)) from exc


def _gained(reader: Any, pair: _Pair) -> str | None:
    """The tools a definition gains, in words, or `None` where it gains none."""
    try:
        now = reader.tool_access(pair.now.text)
    except reader.Refused as exc:
        raise Unread(f"{pair.now.path} does not say which tools it grants: {exc}") from exc
    was = reader.Access(reader.GRANT)  # what is refused, or not there, gives no tool
    if pair.was is not None:
        with suppress(reader.Refused):
            was = reader.tool_access(pair.was.text)
    if reader.gives_nothing_more(now, was):
        return None
    if now.form == reader.GRANT:
        entries = [
            entry
            for entry in now.entries
            if not reader.gives_nothing_more(reader.Access(reader.GRANT, (entry,)), was)
        ]
        return listed([str(entry) for entry in entries])
    if was.form == reader.WITHHOLD:
        given_back = [str(entry) for entry in was.entries if entry not in now.entries]
        return f"what it was withheld: {listed(given_back)}"
    held_back = listed([str(entry) for entry in now.entries])
    return f"every tool but {held_back}" if held_back else "every tool"


# --- what it may write -----------------------------------------------------------------


def writes_gained(change: Compared, look: Look) -> None:
    unread_at(change, look, *STAND_IN_FILES, _OVERLAY)
    with look.part():
        same_overlay = _OVERLAY not in change.altered
        for pair in _pairs(change):
            if same_overlay and pair.was is not None and pair.was.text == pair.now.text:
                continue
            with look.part():
                now = _owned(change.landing, pair.now)
                was = [] if pair.was is None else _owned(change.tip, pair.was)
                more = [entry for entry in now if entry not in was]
                if more:
                    look.found.append(f"{pair.said} may write {listed(more)}")


def _owned(state: State, definition: Definition) -> list[str]:
    """What a definition owns, each category filled as the state's overlay fills it."""
    front_matter, _body, unread = parse_front_matter(definition.text)
    if unread is not None:
        raise Unread(f"{definition.path} does not parse, at {state.name}: {unread}")
    owns: Any = (front_matter or {}).get("owns") or []
    entries: list[Any] = cast(list[Any], owns) if isinstance(owns, list) else [owns]
    found: list[str] = []
    for entry in entries:
        category = _overlay_reader(state.root).placeholder(entry)
        if category is None:
            found.append(str(entry))
        else:
            given = state.once(_overlay).given(definition.name, category).values
            found += given or ()
    return found


def _overlay_reader(root: Path) -> ModuleType:
    try:
        return agent_overlay_values.load(root)
    except agent_overlay_values.Unreachable as exc:
        raise Unread(exc.message) from exc


def _overlay(state: State) -> Any:
    text = state.text(_OVERLAY)
    try:
        return agent_overlay_values.read(state.root, text or "")
    except (agent_overlay_values.OverlayUnread, agent_overlay_values.Unreachable) as exc:
        raise Unread(f"{exc.message}, at {state.name}") from exc


# --- the agent a project chose ---------------------------------------------------------


def chosen_agents(change: Compared, look: Look) -> None:
    """Each overlay category that holds an agent the project chose, whose value differs. A
    category is one where a definition's grant leaves the choice to it, as the whole
    argument of a tool (COR-079 point 3)."""
    if not altered_at(change, look, _OVERLAY):
        return
    with look.part():
        categories: set[str] = set()
        for state in change.states:
            categories |= state.once(_agent_categories)
        before, after = change.tip.once(_overlay), change.landing.once(_overlay)
        for category in sorted(categories):
            was, now = _given(before, category), _given(after, category)
            look.found += [
                f"the agent chosen as `{at}`"
                for at in sorted(was.keys() | now.keys())
                if was.get(at) != now.get(at)
            ]


def _given(overlay: Any, category: str) -> dict[str, tuple[str, ...] | None]:
    """What the overlay gives a category, for every agent and for one alone."""
    given = {
        f"overrides.{agent}.{category}": own.get(category)
        for agent, own in overlay.overrides.items()
    }
    given[category] = overlay.top.get(category)
    return {at: each.values for at, each in given.items() if each is not None}


def _agent_categories(state: State) -> set[str]:
    reader: Any = _reader(state.root)
    overlay_reader = _overlay_reader(state.root)
    found: set[str] = set()
    for definition in state.once(_definitions).values():
        try:
            entries = reader.tool_access(definition.text).entries
        except reader.Refused:
            continue
        named = (overlay_reader.placeholder(entry.argument) for entry in entries)
        found |= {category for category in named if category is not None}
    return found
