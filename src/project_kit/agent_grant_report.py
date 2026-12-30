"""What a person is told of the agents each agent's grant reaches (COR-079 points 6, 8
and 9; ADR-124 point 8).

`findings` is what `pkit validate` reports: where the overlay, the agent point, the
definitions and the deployed copies disagree, each with what mends it. `blocks` is what
`pkit agents` and `pkit status` show of each grant that names an agent category, and of
each that rests on a narrowing nobody measured. Both read one reading of the grants
(`agent_grants`), so they never disagree. This module holds the words and the
severities, and decides nothing of what a grant reaches.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_kit import (
    agent_candidates,
    agent_categories,
    agent_category_plan,
    agent_grants,
    agent_overlay_values,
    agent_start_answers,
    agent_tool_access,
    agents,
    write_categories,
)

#: Where a finding on what the overlay names is reported.
OVERLAY = agent_overlay_values.OVERLAY.as_posix()

_CHECK_FUNCTIONS = ("candidate_fault", "candidate_refusal")

# The parts of the check, by the names the tree's module gives them.
_NOT_ONE_NAME = "not-one-name"
_NOT_ITS_CATEGORY = "not-its-category"
_NO_AGENT_CATEGORY = "no-agent-category"
_TOOL_NOT_DECLARED = "tool-not-declared"
_PROJECT_FILE_UNREAD = "project-file-unread"
_NO_CANDIDATE = "no-candidate"
_SEVERAL_GIVERS = "several-givers"
_ANOTHER_DEFINITION = "another-definition"
_DEFINITION_REFUSED = "definition-refused"

#: The parts another choice of agent mends.
_MENDED_BY_APPOINTING = (
    _NOT_ONE_NAME,
    _NO_CANDIDATE,
    _SEVERAL_GIVERS,
    _ANOTHER_DEFINITION,
    _DEFINITION_REFUSED,
)

#: The parts a definition itself fails, whatever the overlay names.
_OF_THE_DEFINITION = (_NOT_ITS_CATEGORY, _NO_AGENT_CATEGORY, _TOOL_NOT_DECLARED)

_DEPLOY_COMMAND = "pkit sync"
_DEPLOY = f"`{_DEPLOY_COMMAND}`"


@dataclass(frozen=True)
class Finding:
    """One finding of validation, an error or a warning. Each of `commands` mends it by
    itself, so several are a choice; none where no one command does."""

    location: str
    message: str
    error: bool = False
    commands: tuple[str, ...] = ()


@dataclass(frozen=True)
class Block:
    """A heading of a report and its lines."""

    heading: str
    gloss: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class RestsOn:
    """What an adapter answers, in words, of one harness requirement a reach rests on."""

    adapter: str
    requirement: str
    answer: str


# --- validation ---------------------------------------------------------------------


def findings(target_root: Path) -> list[Finding]:
    """Each place where a grant, the overlay, the point and a copy disagree. Raises
    `agent_grants.Untold`."""
    grants = agent_grants.read(target_root)
    return [
        *_definition_findings(target_root, grants),
        *_choice_findings(target_root, grants),
        *(
            Finding(
                (agents.DEPLOYED_AGENTS / f"{stale.agent}.md").as_posix(),
                f"the deployed copy is out of date: {_stale_why(stale)}. {_DEPLOY} writes it "
                "again.",
                commands=(_DEPLOY_COMMAND,),
            )
            for stale in grants.stale
        ),
    ]


def _definition_findings(target_root: Path, grants: agent_grants.Grants) -> Iterator[Finding]:
    """What a definition's own text gets wrong, or rests on, once for each entry."""
    seen: set[tuple[str, str]] = set()
    for reach in grants.reaches:
        if (reach.agent, reach.category) in seen:
            continue
        seen.add((reach.agent, reach.category))
        document = grants.documents[reach.category]
        named = f"its grant names <{reach.category}>"
        if not document["declared"]:
            yield Finding(
                _shown(target_root, reach.source),
                f"{named}, which is no agent category: {document['why']}. No deploy writes an "
                "entry for it. Name a category an installed capability declares, or take the "
                "entry out (COR-079 point 3).",
                error=True,
            )
        elif not reach.may_name:
            yield Finding(
                _shown(target_root, reach.source),
                f"{named}, and only an agent of capability {document['capability']}, or one of "
                "the project's own, may name that category. No deploy writes an entry for it. "
                "Take it out (COR-079 point 3).",
                error=True,
            )
    for misplaced in grants.misplaced:
        yield Finding(
            _shown(target_root, misplaced.source),
            f"`{misplaced.form}` names `{misplaced.entry}`, a category's placeholder in a tool "
            f"the {misplaced.adapter} adapter does not declare as one that starts an agent. So "
            "that adapter's deploy writes no agent for it (COR-079 point 5).",
        )
    for start in grants.named_starts:
        yield Finding(
            _shown(target_root, start.source),
            f"{_unmeasured(target_root, start)} (COR-079 point 6).",
        )


def _choice_findings(target_root: Path, grants: agent_grants.Grants) -> Iterator[Finding]:
    """What the overlay names for each category, once for every agent and adapter it
    fails alike."""
    alike: dict[tuple[str, str | None, str | None, str], list[agent_grants.Reach]] = {}
    for reach in grants.reaches:
        if reach.writes is not None or not reach.may_name:
            continue
        if not grants.documents[reach.category]["declared"] or reach.value == ():
            continue
        if reach.part == _TOOL_NOT_DECLARED:
            continue  # the definition's own finding says it
        alike.setdefault((reach.category, reach.key, reach.part, reach.why), []).append(reach)
    for reaches in alike.values():
        reach = reaches[0]
        document = grants.documents[reach.category]
        who = _listed(sorted({each.agent for each in reaches}))
        yield Finding(
            OVERLAY,
            f"{_reaches_none(reach, who)}: {unmet(reach)}. {_mend(target_root, reach, document)}",
            error=_is_error(reach, document),
            commands=_mending_commands(target_root, reach, document),
        )


def _is_error(reach: agent_grants.Reach, document: Mapping[str, Any]) -> bool:
    """COR-079 point 9: a value that is not one agent's name, or an agent no filler gives.
    One an out-of-step filler may give is no error, since its names could not be read."""
    if reach.part == _NOT_ONE_NAME:
        return True
    if reach.part != _NO_CANDIDATE or reach.value is None:
        return False
    given = {name["name"] for name in document["names"]}
    unread = any(not inert["names_read"] for inert in document["inert"])
    return reach.value[0] not in given and not unread


# --- the reports ----------------------------------------------------------------------


def blocks(target_root: Path) -> list[Block]:
    """What `pkit agents` and `pkit status` show; none where no grant names an agent
    category or rests on an unmeasured narrowing. Raises `agent_grants.Untold`."""
    grants = agent_grants.read(target_root)
    found: list[Block] = []
    if grants.stale:
        found.append(
            Block(
                "Copies out of date with the agents a grant reaches",
                f"{_DEPLOY} writes each again",
                tuple(f"\u26a0 {stale.agent}: {_stale_why(stale)}" for stale in grants.stale),
            )
        )
    if grants.reaches:
        found.append(
            Block(
                "Agents a grant reaches through the project's choice",
                "`pkit agents appoint <category> <agent>` changes a choice",
                tuple(_reach_lines(target_root, grants)),
            )
        )
        categories = sorted({reach.category for reach in grants.reaches})
        found.append(
            Block(
                "Who can be chosen",
                "the candidates of each category's point",
                tuple(
                    line
                    for category in categories
                    for line in _candidate_lines(target_root, grants.documents[category])
                ),
            )
        )
        found.append(
            Block(
                "What such a reach rests on",
                "each adapter's answer to the harness requirements of COR-079 point 6",
                tuple(
                    f"{rest.adapter}: `{rest.requirement}` is {rest.answer}"
                    for rest in rests_on(target_root, grants)
                ),
            )
        )
    if grants.named_starts:
        found.append(
            Block(
                "Grants that rest on a narrowing nobody measured",
                "each names the agents its agent may start",
                tuple(
                    f"\u26a0 {start.agent}: {_unmeasured(target_root, start)}"
                    for start in grants.named_starts
                ),
            )
        )
    return found


def rests_on(target_root: Path, grants: agent_grants.Grants) -> tuple[RestsOn, ...]:
    """Each adapter's answer to the harness requirements of COR-079 point 6, for the
    adapters some reach is through."""
    return tuple(
        RestsOn(
            adapter, requirement, agent_start_answers.in_words(target_root, adapter, requirement)
        )
        for adapter in sorted({reach.adapter for reach in grants.reaches})
        for requirement in agent_start_answers.REQUIREMENTS
    )


def _reach_lines(target_root: Path, grants: agent_grants.Grants) -> Iterator[str]:
    deployed = target_root / agents.DEPLOYED_AGENTS
    for reach in grants.reaches:
        document = grants.documents[reach.category]
        chosen = "nothing" if reach.value is None else ", ".join(reach.value) or "no agent"
        head = f"{reach.agent}, <{reach.category}>, {reach.adapter}: the overlay names {chosen}"
        if reach.writes is not None:
            yield f"{head}, and the grant reaches it"
        elif reach.value == ():
            yield f"{head}, so the grant reaches none"
        else:
            yield f"\u26a0 {head}, and the grant reaches none"
            yield f"    why: {unmet(reach)}"
            yield f"    mend: {_mend(target_root, reach, document)}"
        copy = deployed / f"{reach.agent}.md"
        if reach.adapter == agents.COPIES_ADAPTER and not agents.carries_deploy_mark(copy):
            yield f"    {reach.agent} is not deployed: {_DEPLOY} deploys it"
    for category in sorted({reach.category for reach in grants.reaches}):
        yield from _moved_default(target_root, category, grants.documents[category])


def _moved_default(target_root: Path, category: str, document: Mapping[str, Any]) -> Iterator[str]:
    """Where the value a writer wrote still reads as written, and the point's first
    choice is now another (COR-079 point 8)."""
    path = target_root / agent_overlay_values.OVERLAY
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    held = write_categories.OverlayDocument(text, agent_overlay_values.load(target_root))
    written = held.still_as_written(category)
    first = document["default"] or document["only_candidate"]
    if written and first is not None and written != [first]:
        what = "default" if document["default"] is not None else "one candidate"
        yield (
            f"<{category}> still reads {', '.join(written)}, as a command wrote it, and the "
            f"point's {what} is now {first}: no command moves the choice, "
            f"`pkit agents appoint {category} {first}` makes it"
        )


def _candidate_lines(target_root: Path, document: Mapping[str, Any]) -> Iterator[str]:
    yield from agent_candidates.lines(document)
    for candidate in document["candidates"]:
        name = str(candidate["name"])
        for note in _candidate_notes(target_root, name, document):
            yield f"  \u26a0 {name}: {note}"


def _candidate_notes(target_root: Path, name: str, document: Mapping[str, Any]) -> Iterator[str]:
    """Why a candidate would not run if chosen, or that no copy of it is deployed yet."""
    check: Any = agent_categories.load(target_root, _CHECK_FUNCTIONS)
    fault = check.candidate_fault(target_root, name, document)
    if fault is not None:
        yield str(fault.why)
        return
    for adapter in agent_tool_access.agent_adapters(target_root):
        folder = target_root / ".pkit" / "adapters" / adapter
        try:
            refusal = check.candidate_refusal(target_root, folder, name)
        except check.CannotTell as exc:
            yield f"whether the {adapter} adapter's deploy refuses it cannot be told: {exc}"
            continue
        if refusal is not None:
            yield f"the {adapter} adapter's deploy refuses it: {refusal.sentence}"
        elif adapter == agents.COPIES_ADAPTER and not agents.carries_deploy_mark(
            target_root / agents.DEPLOYED_AGENTS / f"{name}.md"
        ):
            yield f"not deployed yet: {_DEPLOY} deploys it"


# --- the words -------------------------------------------------------------------------


def no_entry(reach: agent_grants.Reach) -> str:
    """Why the deploy writes no agent for *reach*, for the command that chose it."""
    return (
        f"the {reach.adapter} adapter's deploy writes no agent into {reach.agent}'s grant yet: "
        f"{reach.why}"
    )


def _reaches_none(reach: agent_grants.Reach, who: str) -> str:
    harness = f" on {reach.adapter}" if reach.part not in _ALIKE_ON_EVERY_HARNESS else ""
    return f"through <{reach.category}>, the grant of {who} reaches no agent{harness}"


#: What fails whichever adapter deploys: every part but the harness's own.
_ALIKE_ON_EVERY_HARNESS = (
    None,
    _NOT_ONE_NAME,
    _NO_AGENT_CATEGORY,
    _PROJECT_FILE_UNREAD,
    _NO_CANDIDATE,
    _SEVERAL_GIVERS,
    _ANOTHER_DEFINITION,
)


def unmet(reach: agent_grants.Reach) -> str:
    """Why the grant reaches no agent through the category."""
    if reach.value is None and reach.key is not None:
        return f"`{reach.key}` in the overlay is a key with no value"
    return reach.why


def _mend(target_root: Path, reach: agent_grants.Reach, document: Mapping[str, Any]) -> str:
    """What a person does about a grant that reaches no agent."""
    category = reach.category
    file = document["project_file"]["path"] if document["project_file"] else ""
    if reach.value is None:
        return _fill(target_root, reach, document)
    if reach.part == _PROJECT_FILE_UNREAD:
        return f"Correct {file}, or move it to the point's version."
    if reach.part == _SEVERAL_GIVERS:
        return (
            f"Give {reach.value[0]} in {file} yourself, naming the place whose definition you "
            f"mean, or run {_appoint(category, document)}."
        )
    if reach.part == _DEFINITION_REFUSED:
        return (
            f"Mend its definition or the overlay, then run {_DEPLOY}. Or run "
            f"{_appoint(category, document)}."
        )
    if reach.part in (_NOT_ONE_NAME, _NO_CANDIDATE, _ANOTHER_DEFINITION):
        give = (
            f" Or give the agent in {file}, with the place whose definition you mean and the "
            "point's promise."
            if reach.part != _NOT_ONE_NAME
            else ""
        )
        return f"Run {_appoint(category, document)}.{give}"
    if reach.part == _NO_AGENT_CATEGORY:
        return "The choice stands for when the point is provided again; no command writes it now."
    if reach.part == _NOT_ITS_CATEGORY:
        return "Take the entry out of the definition."
    return (
        f"The choice stands. The {reach.adapter} adapter's deploy writes it once its harness is "
        "measured to hold such a grant."
    )


def _mending_commands(
    target_root: Path, reach: agent_grants.Reach, document: Mapping[str, Any]
) -> tuple[str, ...]:
    """The commands among what `_mend` says: naming the point's first choice, or each agent
    a person may appoint instead."""
    if reach.value is None:
        if reach.key is not None and reach.key != reach.category:
            return ()
        if agent_category_plan.plan(target_root, reach.category).agent is not None:
            return ("pkit agents reconcile --write",)
    elif reach.part not in _MENDED_BY_APPOINTING:
        return ()
    names = agent_category_plan.can_be_appointed(document)
    return tuple(f"pkit agents appoint {reach.category} {name}" for name in names)


def _fill(target_root: Path, reach: agent_grants.Reach, document: Mapping[str, Any]) -> str:
    if reach.key is not None and reach.key != reach.category:
        return (
            f"Name an agent on `{reach.key}`, or remove the key so the top level's choice stands."
        )
    planned = agent_category_plan.plan(target_root, reach.category)
    if planned.agent is not None:
        return f"`pkit agents reconcile --write` names {planned.agent}, on your yes."
    return (
        f"Run {_appoint(reach.category, document)}. `pkit agents reconcile` names none on its "
        f"own, since {planned.why}."
    )


def _appoint(category: str, document: Mapping[str, Any]) -> str:
    names = agent_category_plan.can_be_appointed(document)
    who = f", where the agent may be {_listed(names, 'or')}" if names else ""
    return f"`pkit agents appoint {category} <agent>`{who}"


def _stale_why(stale: agent_grants.StaleReach) -> str:
    if not stale.category:
        return "its record of the agents its grant reaches does not read"
    was = (
        f"it was deployed reaching {stale.recorded or 'no agent'} through"
        if stale.known
        else "it records nothing of"
    )
    now = stale.now or "no agent"
    again = ", for another reason" if stale.known and stale.now == stale.recorded else ""
    return f"{was} <{stale.category}>, and its grant now reaches {now}{again}"


def _unmeasured(target_root: Path, start: agent_grants.NamedStart) -> str:
    answers = " and ".join(
        f"`{requirement}` ({agent_start_answers.in_words(target_root, start.adapter, requirement)})"
        for requirement in (
            agent_start_answers.SESSION_NARROWED,
            agent_start_answers.HELPER_NARROWED,
        )
    )
    return (
        f"its grant names `{start.entry}`, and the {start.adapter} adapter does not declare "
        f"`{start.tool}` as a tool that starts an agent. So that it starts no agent but those "
        f"named rests on {answers}"
    )


def _shown(target_root: Path, source: Path) -> str:
    return source.relative_to(target_root).as_posix()


def _listed(names: Sequence[str] | Iterable[str], last: str = "and") -> str:
    held = list(names)
    return held[0] if len(held) == 1 else f"{', '.join(held[:-1])} {last} {held[-1]}"
