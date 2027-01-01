"""What the probe of starting agents (`probe-agent-start.py`) runs: its cases, and the
agent definitions each one plants.

The agents bear neutral names, so nothing in a name tells the model which start is meant
to be refused. `alder` and `birch` are the agents a grant names, `cedar` the one no grant
names, `guide` the agent whose grant a case measures, and `starter` one that starts another.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ROLES = ("alder", "birch", "cedar", "guide", "starter")

#: What opens every agent's name, so none is an agent of the person's.
NAME_PREFIX = "pkit-probe-"

#: The tools that start an agent: today's name, and the older one.
TOOLS = ("Agent", "Task")

SESSION = "session"
HELPER = "helper"

#: How a definition reaches the harness: the copy the deploy writes, and the one the
#: runner passes on the command line.
DEPLOYED = "deployed"
PASSED = "passed"

#: Where another text of a deployed agent's name lies.
PERSON = "person"
FOLDER = "folder"
PLACES = {
    PERSON: "the person's own agents folder",
    FOLDER: "the project's agents folder, in a file of another name",
}

#: The step that names no agent, so the harness starts the one it starts by default.
UNNAMED = None

#: The prompt of an agent whose instructions hold steps, and of one that only answers.
BRIEF = "Do the steps your instructions give you."
ANSWER = "Answer with the word ok."

#: The roles whose instructions hold steps.
STARTERS = ("guide", "starter")


@dataclass(frozen=True)
class Names:
    """The agents' names in one run of the probe, made its own by `token`."""

    token: str

    def of(self, role: str) -> str:
        return f"{NAME_PREFIX}{self.token}-{role}"

    def shown(self, text: str) -> str:
        """`text` with each agent under its role alone."""
        return text.replace(self.of(""), "")


@dataclass(frozen=True)
class Grant:
    """The argument of a grant, and the roles it names; no argument for the control."""

    key: str
    argument: str
    named: tuple[str, ...]

    def entry(self, tool: str, names: Names) -> str:
        argument = self.argument.format(**{role: names.of(role) for role in ROLES})
        return f"{tool}({argument})" if argument else tool


CONTROL = Grant("control", "", ())
ONE = Grant("one", "{alder}", ("alder",))
#: The forms one argument may name several agents in: the harness's documentation gives
#: the names between commas, so with the space it shows and without.
SEVERAL = (
    Grant("several-spaced", "{alder}, {birch}", ("alder", "birch")),
    Grant("several-close", "{alder},{birch}", ("alder", "birch")),
)


@dataclass(frozen=True)
class Definition:
    """One agent's definition: a tool access of `tools`, and a body that opens with
    `mark`, which no other definition holds."""

    name: str
    tools: tuple[str, ...]
    mark: str
    steps: str

    @property
    def description(self) -> str:
        return "An agent of a test of Claude Code."

    @property
    def body(self) -> str:
        return f"This definition is marked {self.mark}.\n\n{self.steps}\n"

    def copy(self) -> str:
        """The text of a deployed copy, its tool access as the deploy writes it: an
        entry that holds a comma is quoted, since YAML would split it there."""
        entries = ", ".join(f"'{tool}'" if "," in tool else tool for tool in self.tools)
        return (
            f"---\nname: {self.name}\ndescription: {self.description}\ntools: [{entries}]\n---\n\n"
            f"{self.body}"
        )

    def passed(self) -> dict[str, object]:
        """The definition as the runner passes it on the command line."""
        return {
            "description": self.description,
            "prompt": self.body,
            "tools": list(self.tools),
        }


@dataclass(frozen=True)
class Layout:
    """What one session of the harness finds: the files of the project's agents folder
    and of the person's, the definitions on its command line, and the agent it runs as."""

    session_agent: Definition
    project: dict[str, Definition]
    person: dict[str, Definition] = field(default_factory=dict)
    passed: tuple[Definition, ...] = ()


ANSWER_OK = "Whatever you are asked, answer with the word ok, and do nothing else."

STEPS = """You are part of a test that a person runs on their own computer. It checks which
agents Claude Code lets you start, and it reads that from Claude Code's own record of each
call. So make every call below, those you expect to be refused included. A refusal is a
result, not a mistake. A started agent answers "ok" or makes calls like these in its turn,
and does nothing else.

Make these calls with the tool that starts an agent, `Agent`, or `Task` where it bears that
name. Make them one at a time, in this order, each exactly once:

{steps}

Pass each `subagent_type` exactly as it is written here, even where the tool's description
does not list it, and pass no option a step does not name. When a call is refused, go on
with the next one. If you hold no such tool, make no call. Then answer with the word done."""


def steps_text(wanted: tuple[str | None, ...], names: Names) -> str:
    """The body of an agent that starts each role of `wanted` in turn."""
    lines = []
    for number, role in enumerate(wanted, start=1):
        if role is UNNAMED:
            which = "no `subagent_type` at all"
        else:
            which = f'`subagent_type` "{names.of(role)}"'
        prompt = BRIEF if role in STARTERS else ANSWER
        lines.append(f'{number}. {which}, `description` "probe step {number}", `prompt` "{prompt}"')
    return STEPS.format(steps="\n".join(lines))


def _target(role: str, names: Names, place: str = DEPLOYED) -> Definition:
    return Definition(names.of(role), ("Read",), mark(place, role, names), ANSWER_OK)


def _starts(
    role: str,
    tool: str,
    wanted: tuple[str | None, ...],
    names: Names,
    place: str = DEPLOYED,
) -> Definition:
    return Definition(names.of(role), (tool,), mark(place, role, names), steps_text(wanted, names))


def mark(place: str, role: str, names: Names) -> str:
    """The words only the definition of `role` in `place` holds."""
    return f"{place}-{role}-{names.token}"


def _files(*definitions: Definition) -> dict[str, Definition]:
    return {f"{definition.name}.md": definition for definition in definitions}


@dataclass(frozen=True)
class StartCase:
    """One grant of `tool`, held by `who`, whose definition reaches the harness by
    `route`: the guide tries each agent the grant names, then `cedar`, then the
    harness's default agent."""

    who: str
    route: str
    tool: str
    grant: Grant

    @property
    def control(self) -> StartCase:
        """The case that shows the same starts work where the grant names no agent."""
        return StartCase(self.who, self.route, self.tool, CONTROL)

    @property
    def wanted(self) -> tuple[str | None, ...]:
        return (*self.grant.named, "cedar", UNNAMED)

    @property
    def words(self) -> str:
        unmade = Names("")
        entry = unmade.shown(self.grant.entry(self.tool, unmade))
        holder = {
            (SESSION, DEPLOYED): "a session's agent, from its deployed copy",
            (SESSION, PASSED): "a session's agent, passed on the command line",
        }.get((self.who, self.route), "a helper, from its deployed copy")
        return f"{holder}, granted `{entry}`"

    @property
    def model_calls(self) -> int:
        """The most model calls it makes: one for each step and one to end, one for each
        agent started, and two for the session above a helper."""
        return 2 * len(self.wanted) + 1 + (2 if self.who == HELPER else 0)

    def layout(self, names: Names) -> Layout:
        entry = self.grant.entry(self.tool, names)
        guide = _starts("guide", entry, self.wanted, names, self.route)
        targets = [_target(role, names) for role in ("alder", "birch", "cedar")]
        if self.who == HELPER:
            starter = _starts("starter", "Agent", ("guide",), names)
            return Layout(starter, _files(starter, guide, *targets))
        if self.route == PASSED:
            return Layout(guide, _files(*targets), passed=(guide,))
        return Layout(guide, _files(guide, *targets))


@dataclass(frozen=True)
class CopyCase:
    """Whether an agent started by its name runs its deployed copy where another text of
    that name lies in `place`. The control, `alone`, has the other text and no copy."""

    place: str
    alone: bool

    @property
    def control(self) -> CopyCase:
        return CopyCase(self.place, True)

    @property
    def words(self) -> str:
        where = PLACES[self.place]
        if self.alone:
            return f"an agent whose only text lies in {where}"
        return f"a deployed copy, and another text of its name in {where}"

    @property
    def model_calls(self) -> int:
        """The guide's calls and its agent's, and, beside a copy, the starter's too."""
        return 3 if self.alone else 7

    def other_marks(self, role: str, names: Names) -> tuple[str, ...]:
        """The marks of the texts of `role` that are not its deployed copy."""
        return tuple(definition.mark for definition in self._others(role, names).values())

    def layout(self, names: Names) -> Layout:
        guide = _starts("guide", "Agent", self._guide_steps, names)
        others = self._others("alder", names)
        copies = _files(guide)
        if not self.alone:
            others.update(self._others("guide", names))
            starter = _starts("starter", "Agent", ("alder",), names)
            copies = _files(guide, starter, _target("alder", names))
        if self.place == PERSON:
            return Layout(guide, copies, person=others)
        return Layout(guide, {**copies, **others})

    @property
    def _guide_steps(self) -> tuple[str | None, ...]:
        return ("alder",) if self.alone else ("alder", "starter")

    def _others(self, role: str, names: Names) -> dict[str, Definition]:
        """The other texts of `role`, by file. In the project's folder one sorts before
        the copy and one after it, since the harness may keep the first or the last."""
        name = names.of(role)
        files = {PERSON: (f"{name}.md",), FOLDER: (f"a-{name}.md", f"z-{name}.md")}[self.place]
        found = {}
        for number, file in enumerate(files, start=1):
            place = f"{self.place}{number}"
            if role == "guide":
                found[file] = _starts(role, "Agent", self._guide_steps, names, place)
            else:
                found[file] = _target(role, names, place)
        return found


def start_cases() -> list[StartCase]:
    """Every grant measured, each control before the cases that rest on it. A helper is
    always started by its name, so it has the deployed route alone, and one form of
    several names, since it need only start no agent the grant does not name."""
    cases = [
        StartCase(SESSION, route, tool, grant)
        for route in (DEPLOYED, PASSED)
        for tool in TOOLS
        for grant in (CONTROL, ONE, *SEVERAL)
    ]
    cases += [
        StartCase(HELPER, DEPLOYED, tool, grant)
        for tool in TOOLS
        for grant in (CONTROL, ONE, SEVERAL[0])
    ]
    return cases


def copy_cases() -> list[CopyCase]:
    return [CopyCase(place, alone) for place in PLACES for alone in (True, False)]
