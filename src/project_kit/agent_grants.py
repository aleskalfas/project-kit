"""What each agent's grant says of the agents it may start, and what comes of it now
(COR-079 points 3 to 6; ADR-124 points 2, 6 and 8).

For every definition that is an agent and every adapter that deploys agents, `read` gives:

- each agent category the grant names, with the overlay's value and the answer of the
  tree's check: the agent the deploy writes, or none, which part failed and why;
- each placeholder written where it names no category, since the adapter does not declare
  its tool as one that starts an agent, or since it stands in such a tool's withheld list;
- each entry that narrows a tool to agents by name, where the adapter does not declare
  that tool, so nothing says that its harness holds the narrowing;
- each deployed copy whose mark records otherwise than the check answers now.

It decides nothing of its own: the check, the readers and the picker are the tree's
(`agent_categories`, `agent_tool_access`, `agent_overlay_values`, `agent_definitions`),
and the candidates are the one builder's (`agent_candidates`). It writes nothing. The
words a person is told are `agent_grant_report`'s.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from project_kit import (
    agent_candidates,
    agent_categories,
    agent_definitions,
    agent_overlay_values,
    agent_tool_access,
    agents,
    validators,
)

_CHECK_FUNCTIONS = (
    "check",
    "may_name",
    "out_of_date",
    "outcomes",
    "recorded_outcomes",
    "Definition",
)
_READER_FUNCTIONS = ("tool_access", "Refused", "adapter_declaration", "BadDeclaration")

# What stands between two agents' names in an argument, whichever harness reads it.
_BETWEEN_NAMES = re.compile(r"\s*,\s*")


class Untold(Exception):
    """What the grants come to cannot be told; the message says why."""


class OverlayUntold(Untold):
    """The agents overlay does not read, which a report may have said already."""


@dataclass(frozen=True)
class Reach:
    """What one agent category in one agent's grant comes to, for one adapter.

    `value` is what the overlay gives the category for the agent, None where nothing,
    and `key` the overlay's key that holds it, None where no key does.
    `writes` is the agent the deploy writes into the grant, or None, with the `part` of
    the check that failed, None for an undefined category and an empty list, and `why`.
    `declared` is whether the adapter declares the entry's tool as one that starts an
    agent, and `may_name` whether the definition may name the category at all."""

    agent: str
    source: Path
    adapter: str
    category: str
    value: tuple[str, ...] | None
    key: str | None
    writes: str | None
    part: str | None
    why: str
    declared: bool
    may_name: bool


@dataclass(frozen=True)
class Misplaced:
    """An entry holding a placeholder that names no category, since the adapter does not
    declare the entry's tool as one that starts an agent. `form` is the key it stands
    under."""

    agent: str
    source: Path
    adapter: str
    form: str
    entry: str
    tool: str


@dataclass(frozen=True)
class NamedStart:
    """A granted entry that narrows a tool to agents by name, where the adapter does not
    declare that tool as one that starts an agent."""

    agent: str
    source: Path
    adapter: str
    entry: str
    tool: str


@dataclass(frozen=True)
class StaleReach:
    """A deployed copy whose mark records, for `category`, another agent than the check
    gives now, or records nothing of it: `recorded` and `now` are the agent of each, None
    for none, and `known` is whether the copy records the category at all. An empty
    `category` is a record that does not read."""

    agent: str
    category: str
    recorded: str | None
    now: str | None
    known: bool


@dataclass(frozen=True)
class Grants:
    """Every grant as read. `documents` holds the answer on each category some grant
    names, as `pkit agents candidates --json` prints it."""

    reaches: tuple[Reach, ...] = ()
    misplaced: tuple[Misplaced, ...] = ()
    named_starts: tuple[NamedStart, ...] = ()
    stale: tuple[StaleReach, ...] = ()
    documents: Mapping[str, Mapping[str, Any]] = field(default_factory=dict[str, Mapping[str, Any]])

    def naming(self, category: str) -> tuple[str, ...]:
        """The agents whose grants name *category*, sorted."""
        return tuple(sorted({r.agent for r in self.reaches if r.category == category}))


def read(target_root: Path, overlay_text: str | None = None) -> Grants:
    """Every grant of the project at *target_root*, read once for the run in progress;
    none where no adapter deploys agents.
    *overlay_text* stands in for the overlay's text, such as one a writer has yet to
    write. Raises `Untold`."""

    def compute() -> Grants:
        adapters = agent_tool_access.agent_adapters(target_root)
        if not adapters:
            return Grants()
        return validators.as_one_run(lambda: _Reading(target_root, overlay_text).grants(adapters))

    if overlay_text is not None:
        return compute()
    return validators.once_per_run(("agent-grants", target_root.resolve()), compute)


def categories_in_grant(target_root: Path, source: Path) -> frozenset[str]:
    """The categories the grant of the definition at *source* names, each as an entry's
    whole argument, whichever tool the entry gives; none where its tool access does not
    read. Raises `Untold`."""
    try:
        reader: Any = agent_tool_access.load_reader(target_root, _READER_FUNCTIONS)
        overlay_reader = _overlay_reader(target_root)
    except agent_tool_access.Unreachable as exc:
        raise Untold(str(exc)) from None
    try:
        access = reader.tool_access(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, reader.Refused):
        return frozenset()
    if access.form != reader.GRANT:
        return frozenset()
    held: Any = overlay_reader.access_placeholders(access, frozenset[str]())
    return frozenset(str(each.category) for each in held)


def _overlay_reader(target_root: Path) -> Any:
    """The reader of overlay values, holding what says where a tool access names a
    category. Raises `agent_tool_access.Unreachable`."""
    return agent_tool_access.load_module(
        target_root,
        Path(".pkit") / agent_overlay_values.READER,
        "the reader of overlay values",
        ("access_placeholders", "partial_placeholders"),
    )


class _Documents(Mapping[str, object]):
    """The answer on each category the check asks of, built when it asks."""

    def __init__(self, target_root: Path) -> None:
        self.target_root = target_root
        self.asked: dict[str, Mapping[str, Any]] = {}

    def __getitem__(self, category: str) -> Mapping[str, Any]:
        if category not in self.asked:
            self.asked[category] = agent_candidates.candidates_document(self.target_root, category)
        return self.asked[category]

    def __iter__(self) -> Iterator[str]:
        return iter(self.asked)

    def __len__(self) -> int:
        return len(self.asked)


@dataclass(frozen=True)
class _Agent:
    """A definition that is the agent of its name, with its tool access as read."""

    name: str
    place: str
    source: Path
    text: str
    access: Any


class _Reading:
    """One reading of every grant. Each module it asks is loaded once."""

    def __init__(self, target_root: Path, overlay_text: str | None) -> None:
        self.root = target_root
        self.overlay_text = overlay_text
        self.documents = _Documents(target_root)
        try:
            self.check: Any = agent_categories.load(target_root, _CHECK_FUNCTIONS)
            self.reader: Any = agent_tool_access.load_reader(target_root, _READER_FUNCTIONS)
            self.overlay_reader = _overlay_reader(target_root)
            self.picks: Mapping[str, Any] = agent_definitions.answer(target_root).picks
            self.overlay: Any = agent_overlay_values.read(target_root, overlay_text)
        except agent_tool_access.Unreachable as exc:
            raise Untold(str(exc)) from None
        except (agent_definitions.Unreachable, agent_overlay_values.Unreachable) as exc:
            raise Untold(exc.message) from None
        except agent_overlay_values.OverlayUnread as exc:
            raise OverlayUntold(exc.message) from None

    def grants(self, adapters: Sequence[str]) -> Grants:
        agents_read = self._agents()
        reaches: list[Reach] = []
        misplaced: list[Misplaced] = []
        named: list[NamedStart] = []
        stale: list[StaleReach] = []
        for adapter in adapters:
            folder = self.root / ".pkit" / "adapters" / adapter
            declaration = self._declaration(folder)
            if declaration is None:
                continue
            starting = frozenset(str(tool.tool) for tool in declaration.starting_tools)
            for agent in agents_read:
                answers = self._answers(folder, agent)
                reaches += [self._reach(adapter, agent, answer) for answer in answers]
                misplaced += self._misplaced(adapter, agent, starting)
                named += self._named_starts(adapter, agent, starting)
                if adapter == agents.COPIES_ADAPTER:
                    stale += self._stale(agent, answers)
        return Grants(
            tuple(reaches), tuple(misplaced), tuple(named), tuple(stale), dict(self.documents.asked)
        )

    def _agents(self) -> list[_Agent]:
        """Each agent with one text whose tool access reads. The deploy refuses any other,
        and the checks of definitions report it."""
        found: list[_Agent] = []
        for name, pick in sorted(self.picks.items()):
            if pick.file is None:
                continue
            try:
                text = pick.file.read_text(encoding="utf-8")
                access = self.reader.tool_access(text)
            except (OSError, UnicodeDecodeError, self.reader.Refused):
                continue
            found.append(_Agent(name, str(pick.agent.place), pick.file, text, access))
        return found

    def _declaration(self, folder: Path) -> Any:
        """The adapter's declaration of tool access, or None where there is none that
        reads, which the check of the adapters reports."""
        try:
            return self.reader.adapter_declaration(folder)
        except self.reader.BadDeclaration:
            return None

    def _answers(self, folder: Path, agent: _Agent) -> tuple[Any, ...]:
        if not self._names_category(agent):
            return ()
        definition = self.check.Definition(agent.name, agent.place, agent.text)
        try:
            return tuple(
                self.check.check(self.root, folder, definition, self.documents, self.overlay_text)
            )
        except self.check.CannotTell as exc:
            raise Untold(str(exc)) from None

    def _names_category(self, agent: _Agent) -> bool:
        """Whether an entry of the grant holds a category's placeholder whole."""
        held: Any = self.overlay_reader.access_placeholders(agent.access, frozenset[str]())
        return agent.access.form == self.reader.GRANT and bool(held)

    def _reach(self, adapter: str, agent: _Agent, answer: Any) -> Reach:
        category = str(answer.category)
        # Asked of each category a grant names, so a report has its point and candidates.
        _ = self.documents[category]
        return Reach(
            agent=agent.name,
            source=agent.source,
            adapter=adapter,
            category=category,
            value=answer.value,
            key=self.overlay.given(agent.name, category).key,
            writes=answer.agent,
            part=answer.part,
            why=answer.why,
            declared=bool(answer.recorded),
            may_name=bool(self.check.may_name(agent.place, category)),
        )

    def _misplaced(
        self, adapter: str, agent: _Agent, starting: frozenset[str]
    ) -> Iterator[Misplaced]:
        others = {str(entry.tool) for entry in agent.access.entries} - starting
        whole: Any = self.overlay_reader.access_placeholders(agent.access, starting)
        partial: Any = self.overlay_reader.partial_placeholders(agent.access, others)
        for entry in (*(held.entry for held in whole if not held.starts_agent), *partial):
            yield Misplaced(
                agent.name,
                agent.source,
                adapter,
                str(agent.access.form),
                str(entry),
                str(entry.tool),
            )

    def _named_starts(
        self, adapter: str, agent: _Agent, starting: frozenset[str]
    ) -> Iterator[NamedStart]:
        """An undeclared tool is told to start agents by its argument, which names an
        agent some place ships: the backbone knows no harness's tools."""
        if agent.access.form != self.reader.GRANT:
            return
        for entry in agent.access.entries:
            if entry.argument is None or entry.tool in starting:
                continue
            if any(name in self.picks for name in _BETWEEN_NAMES.split(entry.argument.strip())):
                yield NamedStart(agent.name, agent.source, adapter, str(entry), str(entry.tool))

    def _stale(self, agent: _Agent, answers: tuple[Any, ...]) -> Iterator[StaleReach]:
        head = agents.deploy_mark_head(self.root / agents.DEPLOYED_AGENTS / f"{agent.name}.md")
        if head is None:
            return
        payload = agents.recorded_categories_payload(head)
        if not self.check.out_of_date(payload, answers):
            return
        read_back: Any = self.check.recorded_outcomes(payload) if payload is not None else None
        if payload is not None and read_back is None:
            yield StaleReach(agent.name, "", None, None, False)
            return
        recorded: dict[str, Any] = dict(read_back or {})
        now: dict[str, Any] = dict(self.check.outcomes(answers))
        for category in sorted({*recorded, *now}):
            if recorded.get(category) == now.get(category):
                continue
            yield StaleReach(
                agent.name,
                category,
                _agent_of(recorded.get(category)),
                _agent_of(now.get(category)),
                category in recorded,
            )


def _agent_of(outcome: object) -> str | None:
    """The agent a recorded outcome names, or None."""
    if not isinstance(outcome, Mapping):
        return None
    agent = cast("Mapping[str, object]", outcome).get("agent")
    return agent if isinstance(agent, str) else None
