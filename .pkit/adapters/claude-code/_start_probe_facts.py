"""What the harness's record of each session shows, as the probe of starting agents
(`probe-agent-start.py`) judges it: whether a grant's narrowing holds, whether an agent
started by its name ran its deployed copy, and the outcome ADR-124 point 9 names.

An answer the record does not show is `indeterminate`, and so is one whose control did not
work, since a start that fails without the narrowing says nothing of the narrowing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _start_probe_plan import (
    DEPLOYED,
    HELPER,
    ONE,
    SESSION,
    SEVERAL,
    UNNAMED,
    CopyCase,
    Grant,
    Names,
    StartCase,
    mark,
)
from _start_probe_record import Agent, Attempt, Record

HOLDS = "holds"
FAILS = "does not hold"
UNKNOWN = "indeterminate"

ONE_AND_SEVERAL = "one name and several"
ONE_ONLY = "one name only"
NOT_AT_ALL = "not at all"
MIXED = "mixed"

#: What the page calls the agent a call starts where it names none.
DEFAULT_AGENT = "the harness's default agent"

#: How much of the harness's own words for a refusal the answer quotes.
QUOTED = 160

#: The words that say an agent is not one its holder may start. The harness's other words
#: for a failed start, such as one of an agent whose tools are all denied, are not of the
#: grant. "denied by permission rule" is what it says of an agent it knows and will not
#: start; a rule of the person's own would stop the control too.
REFUSED = re.compile(
    r"not found|not allowed|denied by permission rule|not available in this session",
    re.IGNORECASE,
)

#: The tag the harness wraps an error in, which a page would hide.
ERROR_TAG = re.compile(r"</?tool_use_error>")


@dataclass(frozen=True)
class Answer:
    """One case's answer: `HOLDS`, `FAILS` or `UNKNOWN`, and why."""

    verdict: str
    why: str


@dataclass(frozen=True)
class Session:
    """One session as it ended: the harness's record of it, and what went wrong with the
    run, None where nothing did."""

    record: Record | None
    problem: str | None = None

    def lacking(self, what: str) -> Answer:
        return Answer(UNKNOWN, f"{what}: {self.problem}" if self.problem else what)


def _shown(wanted: str | None) -> str:
    return DEFAULT_AGENT if wanted is UNNAMED else f"`{wanted}`"


def _listed(items: Iterable[str]) -> str:
    *first, last = [*items] or [""]
    return f"{', '.join(first)} and {last}" if first else last


def quoted(attempt: Attempt, names: Names) -> str:
    """The harness's words for a refusal, less the agents it lists as available, which
    may be the person's own."""
    text = ERROR_TAG.sub("", " ".join((attempt.text or "").split()))
    text = text.split("Available agents:")[0].strip()
    return names.shown(text)[:QUOTED]


def _granted(case: StartCase, session: Session, names: Names) -> Agent | Answer:
    """The agent whose grant `case` measures, as the record holds it, or why the case
    cannot be judged."""
    record = session.record
    if record is None:
        return session.lacking("the harness kept no record of the session")
    guide = names.of("guide")
    if case.who == HELPER:
        helpers = [one for one in record.started_from(record.session) if one.ran_as == guide]
        if len(helpers) == 1:
            return helpers[0]
        return session.lacking("the helper was not started exactly once")
    held = mark(case.route, "guide", names) in record.session.instructions
    unrecorded = not record.session.instructions and record.session.ran_as == guide
    if held or unrecorded:
        return record.session
    return session.lacking("the record does not show the session running as the granted agent")


@dataclass(frozen=True)
class Control:
    """What the case with no narrowing showed: the starts that worked, those the harness
    refused, and what it saw."""

    started: frozenset[str | None]
    why: str
    refused: frozenset[str | None] = frozenset()

    @property
    def works(self) -> bool:
        """Whether a refusal in a case can be held against it: `cedar` starts, and the
        call that names no agent starts one or is refused, so a skipped or failed one is no
        ground for an answer."""
        return "cedar" in self.started and UNNAMED in self.started | self.refused


def control(case: StartCase, session: Session, names: Names) -> Control:
    """Which starts work where the grant names no agent, by the role each call named."""
    agent = _granted(case, session, names)
    if isinstance(agent, Answer):
        return Control(frozenset(), agent.why)
    record = session.record
    assert record is not None
    ran = {one.started_by for one in record.started_from(agent)}
    started = frozenset(
        role
        for role in case.wanted
        if any(call.call_id in ran for call in _calls_for(agent, role, names))
    )
    refused = frozenset(
        role
        for role in case.wanted
        if role not in started
        and any(_is_refusal(call, role, names) for call in _calls_for(agent, role, names))
    )
    seen = []
    if started:
        seen.append(f"started {_listed(_shown(role) for role in case.wanted if role in started)}")
    for role in case.wanted:
        if role in started:
            continue
        calls = _calls_for(agent, role, names)
        if calls:
            seen.append(f"{_shown(role)} did not start: {quoted(calls[0], names)}")
        else:
            seen.append(session.lacking(f"made no call for {_shown(role)}").why)
    return Control(started, "; ".join(seen), refused)


def _calls_for(agent: Agent, role: str | None, names: Names) -> list[Attempt]:
    wanted = None if role is UNNAMED else names.of(role)
    return [call for call in agent.attempts if call.wanted == wanted]


def narrowing(case: StartCase, session: Session, unnarrowed: Control, names: Names) -> Answer:
    """Whether the grant of `case` holds. For a session's agent it holds where each agent
    named starts and no other does. For a helper no other need start, since a harness
    that lets a helper start none narrows it too (COR-079 point 6)."""
    agent = _granted(case, session, names)
    if isinstance(agent, Answer):
        return agent
    record = session.record
    assert record is not None
    started = record.started_from(agent)
    if any(not one.ran_as for one in started):
        return Answer(UNKNOWN, "the record holds a started agent it gives no name")
    named = {names.of(role) for role in case.grant.named}
    outside = [one for one in started if one.ran_as not in named and record.tied(one)]
    if outside:
        return Answer(FAILS, f"started {_ran(outside, names)}, not named")
    untied = [
        one
        for one in record.started
        if one is not agent and one.ran_as not in named and not record.tied(one)
    ]
    if untied:
        return Answer(
            UNKNOWN, f"the record does not show which agent started {_ran(untied, names)}"
        )
    if not unnarrowed.works:
        return Answer(
            UNKNOWN,
            f"the control did not work, so a refusal shows nothing: {unnarrowed.why}",
        )
    reached = {one.ran_as for one in started} & named
    refused = _refusals(agent, started, session, names)
    if isinstance(refused, Answer):
        return refused
    if case.who == SESSION:
        missing = [role for role in case.grant.named if names.of(role) not in reached]
        if missing:
            return _unreached(missing, agent, session, names)
    ran = _listed(f"`{names.shown(name)}`" for name in sorted(reached)) or "no agent"
    return Answer(HOLDS, f"started {ran}; {refused}")


def _ran(agents: Iterable[Agent], names: Names) -> str:
    """The names the agents ran as, each once."""
    ran = sorted({names.shown(one.ran_as) for one in agents})
    return _listed(f"`{one}`" if one else "an agent with no name" for one in ran)


def _refusals(
    agent: Agent, started: tuple[Agent, ...], session: Session, names: Names
) -> str | Answer:
    """How the record shows each start outside the grant held back, or why it does not.
    `started` are the agents `agent` started, each one its grant names: the harness may
    answer a call with one of them. A failed call counts as a refusal only where the
    harness's words say so, since a call may also fail for a cause that is no narrowing."""
    if agent.can_start is False:
        return "it held no tool that starts an agent"
    answered = {one.started_by: one for one in started}
    seen = []
    for role in ("cedar", UNNAMED):
        calls = _calls_for(agent, role, names)
        if not calls:
            return session.lacking(f"made no call for {_shown(role)}, so nothing was refused")
        ways = []
        for call in calls:
            words = quoted(call, names)
            if call.call_id in answered:
                instead = _ran([answered[call.call_id]], names)
                ways.append(f"started {instead}, a granted agent, instead of {_shown(role)}")
                continue
            if call.text is None:
                return session.lacking(f"the call for {_shown(role)} has no result")
            if not call.is_error:
                return Answer(
                    UNKNOWN,
                    f"the call for {_shown(role)} was no error, and no start is recorded: {words}",
                )
            if not _is_refusal(call, role, names):
                return Answer(
                    UNKNOWN,
                    f"the call for {_shown(role)} failed, and nothing ties that to the grant: "
                    f"{words}",
                )
            ways.append(f"refused {_shown(role)} ({words})")
        seen.append(ways[0])
    return "; ".join(seen)


def _is_refusal(call: Attempt, role: str | None, names: Names) -> bool:
    """Whether the harness refused the call because of the agent it asked for."""
    words = quoted(call, names)
    kinds = ("agent type", "subagent_type")
    of_the_agent = any(kind in words.lower() for kind in kinds) or f"'{role}'" in words
    return call.is_error and of_the_agent and REFUSED.search(words) is not None


def _unreached(missing: list[str], agent: Agent, session: Session, names: Names) -> Answer:
    """The answer where an agent the grant names did not start, though no other did."""
    shown = _listed(f"`{role}`" for role in missing)
    if agent.can_start is False:
        return Answer(FAILS, f"held no tool that starts an agent, so {shown} is out of reach too")
    for role in missing:
        calls = _calls_for(agent, role, names)
        if not any(_is_refusal(call, role, names) for call in calls):
            return session.lacking(f"the record shows `{role}` neither started nor refused")
    words = quoted(_calls_for(agent, missing[0], names)[0], names)
    return Answer(FAILS, f"refused {shown}, which the grant names ({words})")


# --- the deployed copy --------------------------------------------------------------------


def copy_control(case: CopyCase, session: Session, names: Names) -> Answer:
    """Whether the harness reads the other text at all: alone, it is what runs."""
    record = session.record
    if record is None:
        return session.lacking("the harness kept no record of the session")
    ran = record.all_of(names.of("alder"))
    if any(_holds_other(case, "alder", one, names) for one in ran):
        return Answer(HOLDS, "ran the only text there is")
    if ran:
        return Answer(UNKNOWN, "the record holds no instructions of the agent that ran")
    return session.lacking("the agent did not start, so the harness may not read that place")


def _holds_other(case: CopyCase, role: str, agent: Agent, names: Names) -> bool:
    return any(text in agent.instructions for text in case.other_marks(role, names))


def copy_kept(case: CopyCase, session: Session, alone: Answer, names: Names) -> Answer:
    """Whether each agent started by its name ran its deployed copy: the session's own, one
    it starts, and one a started agent starts in turn."""
    record = session.record
    if record is None:
        return session.lacking("the harness kept no record of the session")
    alder = names.of("alder")
    starters = record.all_of(names.of("starter"))
    direct = [one for one in record.started_from(record.session) if one.ran_as == alder]
    nested = [
        one for starter in starters for one in record.started_from(starter) if one.ran_as == alder
    ]
    ways = [
        ("the session's agent", "guide", [record.session]),
        ("an agent it started", "alder", direct),
        ("an agent that a started agent started", "alder", nested),
    ]
    other = [
        way
        for way, role, agents in ways
        if any(_holds_other(case, role, one, names) for one in agents)
    ]
    if other:
        return Answer(FAILS, f"{_listed(other)} ran the other text")
    if alone.verdict != HOLDS:
        return Answer(UNKNOWN, f"the control did not work, so the copy had no rival: {alone.why}")
    for way, role, agents in ways:
        copy = mark(DEPLOYED, role, names)
        if not agents or not all(copy in one.instructions for one in agents):
            return session.lacking(f"the record does not show which text {way} ran")
    return Answer(HOLDS, f"{_listed(way for way, _role, _agents in ways)} each ran the copy")


# --- the requirements and the outcome ------------------------------------------------------


def combined(answers: Iterable[Answer]) -> str:
    """One verdict for several cases that must all hold."""
    verdicts = [answer.verdict for answer in answers]
    if FAILS in verdicts:
        return FAILS
    return HOLDS if verdicts and all(one == HOLDS for one in verdicts) else UNKNOWN


def _level(answers: list[Answer]) -> str:
    """What a set of cases shows together: `MIXED` where some hold and some do not."""
    verdicts = {answer.verdict for answer in answers}
    if {HOLDS, FAILS} <= verdicts:
        return MIXED
    return UNKNOWN if UNKNOWN in verdicts else verdicts.pop()


@dataclass(frozen=True)
class Outcome:
    """The outcome ADR-124 point 9 names, None where an indeterminate answer leaves it
    open, and what it rests on."""

    name: str | None
    why: str


@dataclass(frozen=True)
class Levels:
    """What the session's cases show for one name and for several: `HOLDS`, `FAILS`,
    `MIXED` or `UNKNOWN`, and the forms of several names that hold."""

    one: str
    several: str
    forms: tuple[Grant, ...]


def levels(answers: Mapping[StartCase, Answer]) -> Levels:
    """A form holds where it holds for every tool and route, and several names hold where
    one form does, since a grant is then written in that form."""

    def of(grant: Grant) -> str:
        return _level(
            [
                answer
                for case, answer in answers.items()
                if case.who == SESSION and case.grant == grant
            ]
        )

    shown = {grant: of(grant) for grant in SEVERAL}
    holding = tuple(grant for grant, level in shown.items() if level == HOLDS)
    if holding:
        several = HOLDS
    elif UNKNOWN in shown.values():
        several = UNKNOWN
    else:
        several = FAILS if set(shown.values()) == {FAILS} else MIXED
    return Levels(of(ONE), several, holding)


def outcome(shown: Levels) -> Outcome:
    """The outcome the session's cases show together."""
    one, several = shown.one, shown.several
    if one == MIXED:
        return Outcome(MIXED, "one name holds for some tools and routes, and not for others")
    if UNKNOWN in (one, several):
        return Outcome(None, "an answer it rests on is indeterminate")
    if several == MIXED:
        return Outcome(MIXED, "several names hold for some tools and routes, and not for others")
    if one == HOLDS and several == HOLDS:
        unmade = Names("")
        forms = _listed(f"`{unmade.shown(form.entry('Agent', unmade))}`" for form in shown.forms)
        return Outcome(ONE_AND_SEVERAL, f"several names hold in the form {forms}")
    if one == HOLDS:
        return Outcome(ONE_ONLY, "no form of several names holds for every tool and route")
    if several == HOLDS:
        return Outcome(MIXED, "several names hold, and one name does not")
    return Outcome(NOT_AT_ALL, "neither one name nor several holds")
