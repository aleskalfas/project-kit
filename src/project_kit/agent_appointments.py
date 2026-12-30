"""The writers of an agent category: which agent fills an agent point in this project
(COR-079 point 8; ADR-124 point 7).

An agent category is the overlay category that holds the one agent a project chose among
an agent point's candidates. Three writers write it, each only on a person's yes to that
one write, and all through here:

- **A capability's install** (`fill_at_install`) and **the fill command**
  (`fill_missing`, for `pkit agents reconcile`) write one the project has given no value:
  the agent `agent_category_plan` answers, with the written mark of a capability's default.
  They never move a value.
- **`pkit agents appoint`** (`appoint`) writes the candidate a person names, or none,
  whatever the category holds, as the project's own value. It then deploys.

The yes is asked at a terminal or given by an option of its own. An agent passes that
option only on the person's word, given for this write in the agent's own conversation
with them (the agents README, "Appointing an agent"). No other flag carries it.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import click
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from project_kit import (
    agent_candidates,
    agent_categories,
    agent_category_plan,
    agent_grant_report,
    agent_grants,
    agent_overlay_values,
    agent_tool_access,
    agents_overlay,
    project_config,
    upgrade,
)
from project_kit import write_categories as wcat

_yaml: Any = YAML(typ="safe")

#: The option by which a person consents to the install's and the fill command's write.
FILL_OPTION = "--agent-categories"

#: The comment above a line these writers write as a default. It does not open with the
#: category's name, so no reader takes it for a commented stub.
WRITTEN_COMMENT = (
    "# Written as the first choice of agent for the category below. No command moves it: "
    "`pkit agents appoint` changes the choice."
)

_OVERLAY = agents_overlay.OVERLAY_PATH.as_posix()

#: Asks a question of the person at a terminal; False where nobody is there to answer.
Ask = Callable[[str], bool]


def _ask_at_a_terminal(question: str) -> bool:
    return upgrade.at_a_terminal() and click.confirm(question, default=False)


# --- a category the project has given no value ------------------------------------------


@dataclass(frozen=True)
class Missing:
    """An agent category the project has given no value, with what a writer would give."""

    plan: agent_category_plan.Plan
    reached_by: tuple[str, ...]

    @property
    def category(self) -> str:
        return self.plan.category


def missing(target_root: Path, capability: str | None = None) -> list[Missing]:
    """Each agent category an installed capability declares, or *capability* alone, that
    has no value for some agent a top-level value would reach. Raises
    `agent_grants.Untold`."""
    found: list[Missing] = []
    declared = agent_candidates.declared_categories(target_root, capability)
    if not declared:
        return []
    grants = agent_grants.read(target_root)
    try:
        overlay = agent_overlay_values.read(target_root)
    except (agent_overlay_values.OverlayUnread, agent_overlay_values.Unreachable) as exc:
        raise agent_grants.Untold(exc.message) from None
    for category in declared:
        if overlay.top_level(category).values is not None:
            continue
        naming = grants.naming(category)
        reached = tuple(a for a in naming if category not in overlay.overrides.get(a, {}))
        if naming and not reached:
            continue  # each agent's own override decides for it
        found.append(Missing(agent_category_plan.plan(target_root, category), reached))
    return found


def fill_missing(
    target_root: Path, *, write: bool, consented: bool, ask: Ask = _ask_at_a_terminal
) -> list[str]:
    """`pkit agents reconcile`'s part: the lines on each agent category with no value, each
    written where *write* is given and the person agrees to that write."""
    if not (target_root / agents_overlay.OVERLAY_PATH).is_file():
        return []
    try:
        found = missing(target_root)
    except agent_grants.Untold as exc:
        return [f"the agent categories cannot be told: {exc}"]
    lines: list[str] = []
    for each in found:
        if each.plan.agent is None:
            lines.append(_left(each, each.plan.why))
        elif not write:
            lines.append(
                f"  {each.category} = {each.plan.agent}{_reach(each)}  (`--write` asks for your "
                f"yes at a terminal, or takes `{FILL_OPTION}`)"
            )
        else:
            lines.append(_fill(target_root, each, consented=consented, ask=ask))
    return ["agent categories with no agent chosen:", *lines] if lines else []


def fill_at_install(
    target_root: Path,
    capability: str,
    *,
    consented: bool,
    ask: Ask = _ask_at_a_terminal,
) -> list[str]:
    """What installing *capability*, now in place, says of each agent category it declares
    that has no value, each written where the person agrees to that write. It never fails:
    what cannot be told is said."""
    if not (target_root / agents_overlay.OVERLAY_PATH).is_file():
        return [
            f"  {category}: the agents overlay ({_OVERLAY}) is missing. Run `pkit agents "
            "reconcile --write` to create it, then again to name an agent."
            for category in agent_candidates.declared_categories(target_root, capability)
        ]
    try:
        found = missing(target_root, capability)
    except agent_grants.Untold as exc:
        return [f"  the agent categories, left as they are: {exc}"]
    lines: list[str] = []
    for each in found:
        if each.plan.agent is None:
            lines.append(_left(each, each.plan.why))
            continue
        try:
            lines.append(_fill(target_root, each, consented=consented, ask=ask))
        except click.ClickException as exc:
            lines.append(f"  {each.category}, left as it is: {exc.message}")
    return lines


def at_a_dry_run(target_root: Path, component_dir: Path) -> list[str]:
    """What an install's dry run says of each agent category the capability at
    *component_dir* declares: nothing is in place to plan from."""
    try:
        text = (component_dir / "package.yaml").read_text(encoding="utf-8")
        read: Any = _yaml.load(text)
    except (OSError, UnicodeDecodeError, YAMLError):
        return []  # package validation's finding, and the install's own gate
    package: Mapping[str, Any] = (
        cast("Mapping[str, Any]", read) if isinstance(read, Mapping) else {}
    )
    return [
        f"  {each.category}: {each.in_words}"
        for each in agent_category_plan.foreseen(target_root, package)
    ]


def _fill(target_root: Path, each: Missing, *, consented: bool, ask: Ask) -> str:
    """Write the planned agent where the person agrees, and say what was done."""
    agent = str(each.plan.agent)
    path = target_root / agents_overlay.OVERLAY_PATH
    before = path.read_text(encoding="utf-8")
    question = (
        f"{'; '.join(_facts(agent, each.plan.document))}.\n"
        f"Let {_who(each.reached_by)} start {agent}, by {each.category} in {_OVERLAY}?"
    )
    if not (consented or ask(question)):
        return _left(each, "nobody agreed to this write")
    document = _document(target_root, before)
    try:
        document.write(each.category, [agent], WRITTEN_COMMENT)
    except wcat.OverlayDoesNotRead as exc:
        return _left(each, f"it could not be written: {exc}")
    _replace(path, before, document.text)
    return f"  wrote {each.category} = {agent}{_reach(each)} in {_OVERLAY}"


def _left(each: Missing, why: str) -> str:
    named = agent_category_plan.can_be_appointed(each.plan.document)
    who = f" ({', '.join(named)})" if named else ""
    return (
        f"  {each.category}: left with no agent, since {why}. Choose one with "
        f"`pkit agents appoint {each.category} <agent>`{who}"
    )


def _reach(each: Missing) -> str:
    return f"  (reached by {', '.join(each.reached_by)})" if each.reached_by else ""


# --- a person's choice ----------------------------------------------------------------------


@dataclass(frozen=True)
class Appointment:
    """A choice checked and not yet written: the category, the agent or None for none, the
    overlay's text before and after, and the grants as they would then be."""

    category: str
    agent: str | None
    before: str
    after: str
    was: tuple[str, ...] | None
    document: Mapping[str, Any]
    grants: agent_grants.Grants

    @property
    def changes(self) -> bool:
        return self.before != self.after

    @property
    def reaches(self) -> tuple[agent_grants.Reach, ...]:
        """What each grant that names the category would then come to."""
        return tuple(r for r in self.grants.reaches if r.category == self.category)


def appointment(target_root: Path, category: str, agent: str | None) -> Appointment:
    """The choice of *agent* for *category*, or of none where None, checked. Refuses a
    category no installed capability declares, and a name that fails a part of the check
    that concerns the candidate."""
    path = target_root / agents_overlay.OVERLAY_PATH
    if not path.is_file():
        raise click.ClickException(
            f"the agents overlay, {_OVERLAY}, is missing: run `pkit agents reconcile --write`, "
            "which creates it. Nothing was written."
        )
    document = agent_candidates.candidates_document(target_root, category)
    if not document["declared"]:
        raise click.ClickException(
            f"{category} cannot be set: {document['why']}. Nothing was written."
        )
    if agent is not None:
        _refuse_no_candidate(target_root, category, agent, document)
    before = path.read_text(encoding="utf-8")
    held = _document(target_root, before)
    values = [] if agent is None else [agent]
    try:
        was: tuple[str, ...] | None = held.overlay().top_level(category).values
        if was != tuple(values) or held.still_as_written(category) is not None:
            held.set_by_project(category, values, WRITTEN_COMMENT)
        grants = agent_grants.read(target_root, held.text)
    except wcat.OverlayDoesNotRead as exc:
        raise click.ClickException(
            f"{_OVERLAY} could not be written: {exc}. Nothing was written; set "
            f"`{category}: {wcat.flow(values)}` there by hand."
        ) from None
    except agent_grants.Untold as exc:
        raise click.ClickException(f"{exc}. Nothing was written.") from None
    return Appointment(category, agent, before, held.text, was, document, grants)


def _refuse_no_candidate(
    target_root: Path, category: str, agent: str, document: Mapping[str, Any]
) -> None:
    try:
        check: Any = agent_categories.load(target_root, ("candidate_fault",))
    except agent_tool_access.Unreachable as exc:
        raise click.ClickException(f"{exc}. Nothing was written.") from None
    try:
        fault = check.candidate_fault(target_root, agent, document)
    except check.CannotTell as exc:
        raise click.ClickException(f"{exc}. Nothing was written.") from None
    if fault is None:
        return
    named = agent_category_plan.can_be_appointed(document)
    others = f"\nIt can be: {', '.join(named)}." if named else ""
    raise click.ClickException(
        f"{agent!r} cannot fill {category} ({fault.part}): {fault.why}. Nothing was written."
        f"{others}\n`pkit agents candidates {category}` shows who can, and why another cannot."
    )


def preview(chosen: Appointment) -> list[str]:
    """What the choice changes, before anybody is asked: the value now and after, whom it
    lets start the agent, who offers that agent, and why a deploy would write no entry."""
    lines = [
        f"{chosen.category}, the agent for {chosen.document['point']}",
        f"  now     {_value(chosen.was)}",
        f"  after   {_value(() if chosen.agent is None else (chosen.agent,))}",
    ]
    naming = chosen.grants.naming(chosen.category)
    if chosen.agent is None:
        lines.append(f"  effect  {_who(naming)} may start no agent through it")
    else:
        lines.append(f"  effect  {_who(naming)} may start {chosen.agent}")
        lines += [f"  offered {fact}" for fact in _facts(chosen.agent, chosen.document)]
    for reach in chosen.reaches:
        if reach.key not in (None, chosen.category):
            lines.append(
                f"  note    {reach.agent} keeps `{reach.key}`, its own choice, which wins over "
                "this one"
            )
        elif reach.part is not None:
            lines.append(f"  note    {agent_grant_report.no_entry(reach)}")
    return list(dict.fromkeys(lines))


def consent(chosen: Appointment, *, yes: bool) -> None:
    """Return once the person agreed to this choice; raise otherwise."""
    if yes:
        return
    name = "--none" if chosen.agent is None else chosen.agent
    refusal = (
        f"nobody agreed to this choice: this is no terminal, and --yes was not given. Nothing "
        f"was written.\nRun `pkit agents appoint {chosen.category} {name}` at a terminal. An "
        "agent adds --yes only where the person said yes to this choice in their conversation "
        "with it, never on a broader instruction (COR-079 point 8)."
    )
    if not project_config.confirm_at_terminal(f"Write it in {_OVERLAY}?", refusal=refusal):
        raise click.ClickException("the choice was not agreed to. Nothing was written.")


def write(target_root: Path, chosen: Appointment) -> None:
    """Write the choice, refusing where the overlay changed since it was checked."""
    _replace(target_root / agents_overlay.OVERLAY_PATH, chosen.before, chosen.after)


# --- shared ----------------------------------------------------------------------------------


def _document(target_root: Path, text: str) -> wcat.OverlayDocument:
    return wcat.OverlayDocument(text, agent_overlay_values.load(target_root))


def _replace(path: Path, before: str, after: str) -> None:
    """Write *after* over the overlay, which held *before* when the person was asked."""
    if path.read_text(encoding="utf-8") != before:
        raise click.ClickException(
            f"{_OVERLAY} changed while the question was open. Nothing was written; run the "
            "command again."
        )
    path.write_text(after, encoding="utf-8")


def _facts(agent: str, document: Mapping[str, Any]) -> list[str]:
    """Who offers *agent*, from which definition, and what they declare of it."""
    return [
        f"by {candidate['filler']}, whose definition is {candidate['place']}'s, declaring: "
        f"{_words(candidate['promise'])}"
        for candidate in document["candidates"]
        if candidate["name"] == agent
    ]


def _words(promise: object) -> str:
    return promise if isinstance(promise, str) else json.dumps(promise, ensure_ascii=False)


def _value(value: Sequence[str] | None) -> str:
    if value is None:
        return "nothing"
    return ", ".join(value) or "no agent (an empty list)"


def _who(agents: Sequence[str]) -> str:
    return ", ".join(agents) or "each agent whose grant names it, none yet,"
