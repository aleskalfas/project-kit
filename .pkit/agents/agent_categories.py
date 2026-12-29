"""The one check of which agent a grant's category stands for, and the one test of
whether a deploy refuses a definition (COR-079 point 4, ADR-124 point 2).

A capability's agent may name an *agent category* in its grant, where it would name
an agent: `Agent(<product.sketcher>)`. The overlay's value for the category is the
one agent the project chose among a connection point's candidates. Every part that
writes, starts, checks or reports that entry asks this module whether the choice
stands, so none reaches an agent another part would refuse.

**The check** (`check`) takes the project's tree, the adapter's folder, the
definition that names the categories, and the document `pkit agents candidates
--json` prints for each category (`agent_categories` says which). It answers, for
each category, the agent's name to write into the grant, or none and the first of
`PARTS` that failed or could not be told, with a sentence saying why. An undefined
category and an empty list are no failures. A category's entry never refuses its
definition. The document is the check's only input from outside neutral code: this
module never starts the `pkit` command, whose caller hands it over.

**The deploy's refusal** (`deploy_refusal`) covers every cause for which a deploy
refuses a definition's text: its tool access, a withheld list that names an agent
category among it, its front matter, its agent's name, a required category the
overlay names nothing for, and a write grant that reaches what sync overwrites
(COR-073 point 2). A deploy of agents refuses a text for no other cause (ADR-087
point 4). The one refusal it makes before it reads a text, of an agent whose place
holds two, is the picker's, and `candidate_refusal` gives it.

**A category written so that nothing reads it as one** (`misread_categories`), such
as two in one argument, refuses nothing here: the argument is read as agents' names
(ADR-124 point 3). Validation reports it, in this module's words.

**The candidate's parts alone** (`candidate_fault`, `candidate_refusal`) are for the
parts that write a choice rather than read one.

**The mark's fifth line.** `payload` gives what a deploy records of the check's
answers in a copy's mark, and `out_of_date` whether a recorded line still says what
the check answers now.

**The question before a deploy or a run** (`names_agent_category`): whether any
definition a deploy reads, or the one a run starts, names an agent category.

**What it cannot tell** raises `CannotTell`: a module beside this one, the overlay or
the adapter's declaration of tool access that cannot be read. The deploy's refusal
raises its kind `AccessUntold` where even the tool access could not be judged.

Propagated neutral code at the root of the agents area: sync copies it into every
project, and it imports nothing of the `pkit` command or an adapter. Only the
standard library at module level. It loads the reader of tool access, the picker of
definitions, the reader of overlay values and the lifecycle area's ownership module
lazily, from the tree it lies in, and none of them loads it. A caller loads it from
its file, without writing bytecode into the tree. A function keeps its name and its
answer: one whose answer changes takes a new name (ADR-086 point 5).
"""

from __future__ import annotations

import functools
import importlib.util
import json
import re
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

#: The parts of the check, in the order they are checked, as an answer and a copy's
#: mark name them (ADR-124 point 2).
NOT_ONE_NAME = "not-one-name"
NOT_ITS_CATEGORY = "not-its-category"
NO_AGENT_CATEGORY = "no-agent-category"
TOOL_NOT_DECLARED = "tool-not-declared"
POINT_UNREAD = "point-unread"
PROJECT_FILE_UNREAD = "project-file-unread"
NO_CANDIDATE = "no-candidate"
SEVERAL_GIVERS = "several-givers"
ANOTHER_DEFINITION = "another-definition"
DEFINITION_REFUSED = "definition-refused"
NOT_NARROWED = "not-narrowed"
ONE_NAME_ONLY = "one-name-only"
PARTS = (
    NOT_ONE_NAME,
    NOT_ITS_CATEGORY,
    NO_AGENT_CATEGORY,
    TOOL_NOT_DECLARED,
    POINT_UNREAD,
    PROJECT_FILE_UNREAD,
    NO_CANDIDATE,
    SEVERAL_GIVERS,
    ANOTHER_DEFINITION,
    DEFINITION_REFUSED,
    NOT_NARROWED,
    ONE_NAME_ONLY,
)

#: The causes for which a deploy refuses a definition. The first removes the copy
#: deployed before, whatever it gives (ADR-086 point 3).
TOOL_ACCESS = "tool-access"
FRONT_MATTER = "front-matter"
AGENT_NAME = "agent-name"
UNDEFINED_CATEGORY = "undefined-category"
WRITE_GRANT = "write-grant"
TWO_TEXTS = "two-texts"

#: The agents overlay, relative to a project's root.
OVERLAY = ".pkit/agents/project/overlay.yaml"

#: The versions of `pkit agents candidates`' document this module reads.
DOCUMENT_VERSIONS = (1,)

# An agent's name as an overlay's value may write it: the name of a file, so nothing
# that could hold a second name, a path or a wildcard (COR-079 point 4).
_AGENT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

# An agent category carries the name of the capability that declares it.
_CATEGORY = re.compile(r"([^.\s<>]+)\.([^\s<>]+)")

_AREA = Path(__file__).resolve().parent
_ACCESS_READER = _AREA / "tool_access.py"
_PICKER = _AREA / "definition_source.py"
_OVERLAY_READER = _AREA / "overlay_values.py"
_OWNERSHIP = _AREA.parent / "lifecycle" / "ownership.py"


class CannotTell(Exception):
    """A module, the overlay or the adapter's declaration cannot be read, so nothing
    this module answers can be told; the message says which, and why."""


class AccessUntold(CannotTell):
    """What cannot be read keeps the deploy's refusal from judging the tool access, so a
    caller that asks only of that has no answer."""


class Definition(NamedTuple):
    """A definition that may name agent categories: its agent's name, its place as the
    picker names it (`project`, `core` or `capability:<name>`), and its text."""

    name: str
    place: str
    text: str


class Fault(NamedTuple):
    """A part of the check that failed or could not be told, one of `PARTS`, and why."""

    part: str
    why: str


class Answer(NamedTuple):
    """What the check says of one category a grant names.

    `value` is what the overlay gives it, None where it names nothing. `agent` is the
    name to write into the grant, or None, with the `part` that failed, None for an
    undefined category or an empty list, and `why`. `recorded` is whether the grant
    names it as an agent category, in a tool the adapter declares as starting an
    agent: a copy's mark records those alone."""

    category: str
    value: tuple[str, ...] | None
    agent: str | None
    part: str | None
    why: str
    recorded: bool = True


class Refusal(NamedTuple):
    """Why a deploy refuses a definition: the cause, why, the lines that say how to mend
    it, and its tool access, where it was read, which decides whether the copy deployed
    before may stay (ADR-087 point 4)."""

    cause: str
    why: str
    fix: tuple[str, ...] = ()
    access: Any = None

    @property
    def sentence(self) -> str:
        """The refusal in words that follow the agent's name."""
        if self.cause == TOOL_ACCESS:
            return f"its tool access is refused, since {self.why}"
        return self.why


# --- the deploy's refusal ----------------------------------------------------------------


def deploy_refusal(
    tree: Path, adapter_folder: Path, name: str, text: str, overlay_text: str | None = None
) -> Refusal | None:
    """Why the deploy of the adapter at *adapter_folder* refuses the agent *name*, whose
    definition's whole text is *text*, in the project at *tree*, or None where it does
    not. *overlay_text* stands in for the project's overlay where a caller holds one.

    The tool access is judged first, so a definition refused for it is refused for it
    whatever its name and categories get wrong, and the overlay is read only after. A
    front matter that does not read is the one cause that leaves the harness's part of
    the tool access unjudged. Raises `CannotTell`, `AccessUntold` where the tool access
    could not be judged.
    """
    try:
        refused, access, front = _access_judged(adapter_folder, text)
    except CannotTell as exc:
        raise AccessUntold(str(exc)) from None
    if refused is not None:
        return refused
    written = front.get("name")
    if written is not None and str(written) != name:
        return Refusal(
            AGENT_NAME,
            f"its front matter names the agent {str(written)!r}, not {name!r}, the name of its "
            "file (COR-013 point 8)",
            (f"Fix: write `name: {name}`, or rename the file to the name it gives.",),
            access,
        )
    named = _overlay_reader().named_categories(front)
    refused = _category_refusal(tree, name, named, overlay_text)
    return None if refused is None else refused._replace(access=access)


def _access_judged(
    adapter_folder: Path, text: str
) -> tuple[Refusal | None, Any, Mapping[str, Any]]:
    """The refusal of *text* for its tool access, or for the front matter that keeps it
    from being judged, or None; beside it the tool access and the front matter, as read."""
    reader, declaration = _access_reader(), _declaration(adapter_folder)
    try:
        access = reader.tool_access(text)
    except reader.Refused as exc:
        return Refusal(TOOL_ACCESS, str(exc)), None, {}
    front, unread = _front_matter(text)
    if front is None:
        return Refusal(FRONT_MATTER, unread, access=access), access, {}
    problem = _access_problem(access, front, declaration)
    refused = None if problem is None else Refusal(TOOL_ACCESS, problem, access=access)
    return refused, access, front


def _access_problem(access: Any, front: Mapping[str, Any], declaration: Any) -> str | None:
    """Why the harness of *declaration* takes no such *access*, or None."""
    reader = _access_reader()
    placeholders = _placeholders(access, declaration)
    withheld = next(
        (held for held in placeholders if held.form == reader.WITHHOLD and held.starts_agent), None
    )
    if withheld is not None:
        return (
            f"`{reader.WITHHOLD}` names `{withheld.entry}`, an agent category, and a withheld "
            "list never names one: it gives every tool it does not name (COR-079 point 3)"
        )
    problem = reader.access_refusal(
        access, list(front), declaration, frozenset(held.entry for held in placeholders)
    )
    return problem and f"{declaration.harness} cannot enforce or translate it: {problem}"


def _category_refusal(
    tree: Path, name: str, named: Iterable[Any], overlay_text: str | None
) -> Refusal | None:
    """The refusal for a category the definition's reference fields name: a required one
    the overlay names nothing for, or a write grant that reaches what sync overwrites."""
    named = tuple(named)
    if not named:
        return None
    values, overlay = _overlay_reader(), _overlay(tree, overlay_text)
    ownership = _ownership()
    given = {category.category: overlay.given(name, category.category).values for category in named}
    undefined = [
        category.category
        for category in named
        if category.channel == values.REQUIRED and given[category.category] is None
    ]
    if undefined:
        listed = ", ".join(f"<{category}>" for category in undefined)
        noun = "category" if len(undefined) == 1 else "categories"
        fix = next(filter(None, map(ownership.undefined_category_remediation, undefined)), ())
        return Refusal(
            UNDEFINED_CATEGORY,
            f"{noun} {listed} referenced but not defined in overlay ({OVERLAY})",
            tuple(fix),
        )
    for category, entries in given.items():
        if not entries:
            continue
        try:
            offences = ownership.sync_managed_offences(tree, category, list(entries))
        except ownership.CategoriesUnread as exc:
            raise CannotTell(str(exc)) from None
        if offences:
            why, *fix = ownership.rejection_message(category, offences)
            return Refusal(WRITE_GRANT, why, tuple(fix))
    return None


# --- which categories a grant names -----------------------------------------------------


def agent_categories(adapter_folder: Path, text: str) -> tuple[str, ...]:
    """The agent categories the grant of the definition whose whole text is *text* names,
    each once: those a caller of `check` asks `pkit agents candidates` of. None for a
    definition whose tool access is refused. Raises `CannotTell`."""
    granted = _granted(_declaration(adapter_folder), text)
    return tuple(dict.fromkeys(held.category for held in granted if held.starts_agent))


def misread_categories(adapter_folder: Path, text: str) -> tuple[str, ...]:
    """One sentence for each entry of the tool access of the definition whose whole text is
    *text* that holds a placeholder and names no category, since its argument is not one
    category's placeholder alone: what is wrong, and how to write it. None for a
    definition whose tool access the reader refuses. Raises `CannotTell`."""
    reader, declaration = _access_reader(), _declaration(adapter_folder)
    try:
        access = reader.tool_access(text)
    except reader.Refused:
        return ()
    entries = _overlay_reader().partial_placeholders(access, _starting(declaration))
    return tuple(
        f"`{access.form}` names `{entry}`, whose argument is not one category's placeholder "
        "alone, so it is read as agents' names and reaches no category (COR-079 point 3): "
        + (
            "take it out, since a withheld list never names a category"
            if access.form == reader.WITHHOLD
            else f"give each category an entry of its own, as `{entry.tool}(<capability.category>)`"
            ", apart from any entry that names an agent"
        )
        for entry in entries
    )


def names_agent_category(tree: Path, adapter_folder: Path, agent: str | None = None) -> bool:
    """Whether a definition the deploy of the adapter at *adapter_folder* reads names an
    agent category, or, with *agent*, whether the one that is that agent does.

    The declaration is read first: where it names no tool that starts an agent, or the
    adapter declares none, no definition names one and nothing more is read. A definition
    that cannot be read, or whose name the picker cannot decide, names none, since the
    deploy refuses or skips it. Raises `CannotTell`."""
    declaration = _read_declaration(adapter_folder)
    if declaration is None or not declaration.starting_tools:
        return False
    picks = _picks(tree)
    asked = picks.values() if agent is None else filter(None, [picks.get(agent)])
    for pick in asked:
        if pick.file is None:
            continue
        try:
            text = pick.file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if any(held.starts_agent for held in _granted(declaration, text)):
            return True
    return False


def may_name(place: str, category: str) -> bool:
    """Whether a definition of *place* may name the agent category *category*: one of the
    capability that declares it, or one of the project's (COR-079 point 3)."""
    picker = _picker()
    named = _CATEGORY.fullmatch(category)
    if place == picker.PROJECT or named is None:
        return True
    return place == picker.capability_place(named.group(1))


def _granted(declaration: Any, text: str) -> tuple[Any, ...]:
    """The placeholder entries of the grant of the definition whose text is *text*."""
    reader = _access_reader()
    try:
        access = reader.tool_access(text)
    except reader.Refused:
        return ()
    if access.form != reader.GRANT:
        return ()
    return _placeholders(access, declaration)


def _placeholders(access: Any, declaration: Any) -> tuple[Any, ...]:
    return _overlay_reader().access_placeholders(access, _starting(declaration))


def _starting(declaration: Any) -> frozenset[str]:
    return frozenset(tool.tool for tool in declaration.starting_tools)


# --- the check --------------------------------------------------------------------------


def check(
    tree: Path,
    adapter_folder: Path,
    definition: Definition,
    documents: Mapping[str, object],
    overlay_text: str | None = None,
) -> tuple[Answer, ...]:
    """What each category the grant of *definition* names stands for, for the adapter at
    *adapter_folder* in the project at *tree* (COR-079 point 4).

    *documents* holds the document of `pkit agents candidates` for each category
    `agent_categories` names; one left out, None or of a version this module does not read
    is one whose point could not be read. *overlay_text* stands in for the project's
    overlay where a caller holds one. Where one tool was measured to be narrowed to one
    name only, and the grant would give it several, no category is written into it.
    Raises `CannotTell`."""
    declaration = _declaration(adapter_folder)
    granted = _granted(declaration, definition.text)
    overlay = _overlay(tree, overlay_text) if granted else None
    answers: dict[str, Answer] = {}
    for category in dict.fromkeys(held.category for held in granted):
        value = overlay.given(definition.name, category).values
        starts = any(held.starts_agent for held in granted if held.category == category)
        if not value:
            why = (
                "the overlay names nothing for it"
                if value is None
                else "the overlay names it with an empty list, so the project chose no agent"
            )
            answers[category] = Answer(category, value, None, None, why, starts)
            continue
        fault = _first_fault(
            tree,
            adapter_folder,
            definition.place,
            category,
            value,
            starts=starts,
            document=documents.get(category),
            overlay_text=overlay_text,
        )
        answers[category] = (
            Answer(category, value, value[0], None, "", starts)
            if fault is None
            else Answer(category, value, None, fault.part, fault.why, starts)
        )
    for category, fault in _harness_faults(declaration, definition.text, granted, answers).items():
        answers[category] = answers[category]._replace(agent=None, part=fault.part, why=fault.why)
    return tuple(answers.values())


def candidate_fault(tree: Path, name: str, document: object) -> Fault | None:
    """The first part that concerns the candidate which *name* fails, by the point's
    *document*, or None: its form, the point and the project's file, that it is a
    candidate, that one filler gives it, and that its definition is the one vouched for.
    Whether the deploy refuses that definition is `candidate_refusal`'s to say, apart.
    Raises `CannotTell`."""
    if not _AGENT_NAME.fullmatch(name):
        return _not_one_name((name,))
    point = _read_point(document)
    if point is None:
        return _point_unread()
    if not point.follows:
        return Fault(NO_AGENT_CATEGORY, point.why)
    return _candidate_fault(tree, name, point)


def candidate_refusal(
    tree: Path, adapter_folder: Path, name: str, overlay_text: str | None = None
) -> Refusal | None:
    """Why the deploy refuses the definition that is the agent *name*, or None where it
    does not. Raises `CannotTell`, also where no definition is that agent."""
    pick = _picks(tree).get(name)
    if pick is None or pick.agent is None:
        raise CannotTell(f"no definition is the agent {name}")
    if pick.refused is not None:
        return Refusal(TWO_TEXTS, pick.refused)
    try:
        text = pick.file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotTell(f"the definition of {name} cannot be read: {exc}") from None
    return deploy_refusal(tree, adapter_folder, name, text, overlay_text)


def _first_fault(
    tree: Path,
    adapter_folder: Path,
    place: str,
    category: str,
    value: tuple[str, ...],
    *,
    starts: bool,
    document: object,
    overlay_text: str | None,
) -> Fault | None:
    """The first of the parts up to `DEFINITION_REFUSED` that the category's *value*
    fails, or None. Those after it concern the whole entry (`_harness_faults`)."""
    if len(value) != 1 or not _AGENT_NAME.fullmatch(value[0]):
        return _not_one_name(value)
    [name] = value
    if not may_name(place, category):
        return Fault(
            NOT_ITS_CATEGORY,
            f"only an agent of capability {category.partition('.')[0]}, or one of the "
            "project's own, may name the category (COR-079 point 3)",
        )
    point = _read_point(document)
    if _CATEGORY.fullmatch(category) is None:
        return Fault(NO_AGENT_CATEGORY, f"<{category}> is no agent category")
    if point is not None and not point.follows:
        return Fault(NO_AGENT_CATEGORY, point.why)
    if not starts:
        return Fault(
            TOOL_NOT_DECLARED,
            "the adapter does not declare the entry's tool as one that starts an agent",
        )
    if point is None:
        return _point_unread()
    fault = _candidate_fault(tree, name, point)
    if fault is not None:
        return fault
    try:
        refusal = candidate_refusal(tree, adapter_folder, name, overlay_text)
    except CannotTell as exc:
        return Fault(DEFINITION_REFUSED, f"whether the deploy refuses {name} cannot be told: {exc}")
    if refusal is not None:
        return Fault(DEFINITION_REFUSED, f"the deploy refuses {name}: {refusal.sentence}")
    return None


def _candidate_fault(tree: Path, name: str, point: _Point) -> Fault | None:
    if not point.file_readable:
        return Fault(
            PROJECT_FILE_UNREAD,
            f"the project's file for the point cannot be read, so what it drops is unknown: "
            f"{point.file_why}",
        )
    refused = point.refused.get(name, ())
    givers = point.several_givers.get(name)
    # A collision leaves the point with no candidate at all, so a name two fillers
    # give is told from the entries it refused.
    collides = any(reason == "collision" for reason, _why in refused)
    if givers is not None and (name in point.candidates or collides):
        return Fault(
            SEVERAL_GIVERS,
            f"{' and '.join(givers)} each give {name}, and the project's file does not settle "
            "which by giving it itself",
        )
    if name not in point.candidates:
        whys = "; ".join(dict.fromkeys(why for _reason, why in refused))
        return Fault(
            NO_CANDIDATE, f"{name} is no candidate: {whys or point.why or 'no filler gives it'}"
        )
    try:
        pick = _picks(tree).get(name)
    except CannotTell as exc:
        return Fault(ANOTHER_DEFINITION, str(exc))
    vouched = point.candidates[name]
    describe = _picker().describe
    if pick is None or pick.agent is None:
        why = "nobody ships it" if pick is None else pick.untold or pick.none
        return Fault(ANOTHER_DEFINITION, f"no definition is the agent {name}: {why}")
    if pick.agent.place != vouched:
        return Fault(
            ANOTHER_DEFINITION,
            f"the agent {name} is {describe(pick.agent.place)}'s definition, and the candidate "
            f"vouches for {describe(vouched)}'s",
        )
    return None


def _harness_faults(
    declaration: Any, text: str, granted: Iterable[Any], answers: Mapping[str, Answer]
) -> dict[str, Fault]:
    """The fault of each category whose agent passed every other part, where the harness
    was not measured to narrow a tool to the names its one entry would then give: those
    the grant names itself, and each such category's."""
    faults: dict[str, Fault] = {}
    access = None
    for tool in declaration.starting_tools:
        passed = {
            held.category: answers[held.category].agent
            for held in granted
            if held.entry.tool == tool.tool and answers[held.category].agent is not None
        }
        if not passed:
            continue
        if access is None:
            access = _access_reader().tool_access(text)
        entries = {held.entry for held in granted}
        written = [
            name
            for entry in access.entries
            if entry.tool == tool.tool and entry.argument is not None and entry not in entries
            for name in tool.names(entry.argument) or (entry.argument,)
        ]
        names = tuple(dict.fromkeys([*written, *passed.values()]))
        if tool.narrows(len(names)):
            continue
        if tool.one and len(names) > 1:
            fault = Fault(
                ONE_NAME_ONLY,
                f"{declaration.harness} was measured to narrow `{tool.tool}` to one agent only, "
                f"and the grant would name several: {', '.join(names)}",
            )
        else:
            fault = Fault(
                NOT_NARROWED,
                f"{declaration.harness} was measured not to narrow `{tool.tool}` to the agents "
                "it names",
            )
        for category in passed:
            faults.setdefault(category, fault)
    return faults


def _not_one_name(value: tuple[str, ...]) -> Fault:
    shown = json.dumps(list(value), ensure_ascii=False)
    return Fault(NOT_ONE_NAME, f"its value, {shown}, is not one agent's name")


def _point_unread() -> Fault:
    return Fault(
        POINT_UNREAD,
        "which agents may be chosen could not be read: `pkit agents candidates` gave no answer "
        "this check reads",
    )


# --- the point's document ------------------------------------------------------------------


class _Point(NamedTuple):
    """What the check reads of `pkit agents candidates`' document: whether the category
    follows a point, and why the point is unresolved or it follows none; whether the
    project's file can be read; each candidate with the place it vouches for; each refused
    name with every reason and why; and each name several fillers give that the project's
    file does not give itself, with them."""

    follows: bool
    why: str
    file_readable: bool = True
    file_why: str = ""
    candidates: Mapping[str, str] = {}
    refused: Mapping[str, tuple[tuple[str, str], ...]] = {}
    several_givers: Mapping[str, tuple[str, ...]] = {}


def _read_point(document: object) -> _Point | None:
    """The document as the check reads it, by its keys, or None where it is of a version
    the check does not read or lacks what it needs (ADR-097)."""
    if not isinstance(document, Mapping):
        return None
    version = document.get("schema_version")
    if isinstance(version, bool) or version not in DOCUMENT_VERSIONS:
        return None
    try:
        follows, why = document["follows_point"], document["why"]
        if follows is False:
            return _Point(False, str(why))
        file = document["project_file"]
        if follows is not True or not isinstance(file["readable"], bool):
            return None
        refused: dict[str, tuple[tuple[str, str], ...]] = {}
        for entry in document["refused"]:
            told = (str(entry["reason"]), str(entry["why"]))
            refused[entry["name"]] = (*refused.get(entry["name"], ()), told)
        return _Point(
            True,
            str(why),
            file["readable"],
            str(file["why"]),
            {entry["name"]: str(entry["place"]) for entry in document["candidates"]},
            refused,
            {
                entry["name"]: tuple(map(str, entry["givers"]))
                for entry in document["names"]
                if len(entry["givers"]) > 1 and not entry["by_project"]
            },
        )
    except (KeyError, TypeError):
        return None


# --- what a copy's mark records --------------------------------------------------------------


def outcomes(answers: Iterable[Answer]) -> dict[str, dict[str, str | None]]:
    """What a copy's mark records of the check's *answers*: for each agent category the
    grant names, the agent's name written or None, and the part that failed or None."""
    return {
        answer.category: {"agent": answer.agent, "part": answer.part}
        for answer in answers
        if answer.recorded
    }


def payload(answers: Iterable[Answer]) -> str:
    """The payload of the mark's fifth line for *answers*: `outcomes` as one line of
    compact JSON, escaped as the mark's other lines are. `{}` where the grant names no
    agent category."""
    text = json.dumps(outcomes(answers), ensure_ascii=False, separators=(",", ":"))
    return _overlay_reader().escaped(text)


def recorded_outcomes(text: str) -> dict[str, Any] | None:
    """The outcomes a payload records, or None where it does not read as one."""
    try:
        recorded = json.loads(text)
    except ValueError:
        return None
    return recorded if isinstance(recorded, dict) else None


def out_of_date(recorded: str | None, answers: Iterable[Answer]) -> bool:
    """Whether a copy is out of date with the check: its mark's fifth line, whose payload
    is *recorded*, says otherwise than the check's *answers* now, or it has no such line,
    None here, and the grant names an agent category (ADR-124 point 6)."""
    now = outcomes(answers)
    if recorded is None:
        return bool(now)
    return recorded_outcomes(recorded) != now


# --- what the module reads --------------------------------------------------------------------


def _front_matter(text: str) -> tuple[Mapping[str, Any] | None, str]:
    """A definition's front matter, or None and why it does not read."""
    from ruamel.yaml import YAML  # imported where it reads: see the module's docstring
    from ruamel.yaml.error import YAMLError

    between = _overlay_reader().front_matter_text(text)
    if between is None:
        return None, (
            "agent file has no frontmatter the deploy reads: it opens and closes with a line of "
            "`---` alone, with no blank after it and a line break at its end"
        )
    try:
        read = YAML(typ="rt", pure=True).load(between)
    except (YAMLError, ValueError) as exc:
        return None, f"its front matter does not parse as YAML: {' '.join(str(exc).split())}"
    if read is None:
        return {}, ""
    if not isinstance(read, Mapping):
        return None, "its front matter is not a mapping"
    return read, ""


def _declaration(adapter_folder: Path) -> Any:
    """The adapter's declaration of tool access. An adapter that declares none is one
    whose refusals cannot be told."""
    declaration = _read_declaration(adapter_folder)
    if declaration is None:
        shown = _access_reader().declaration_path(adapter_folder)
        raise CannotTell(f"the adapter's declaration of tool access, {shown}, is not there")
    return declaration


def _read_declaration(adapter_folder: Path) -> Any:
    """The adapter's declaration of tool access, at any version the reader reads, or None
    where it declares none."""
    reader = _access_reader()
    try:
        return reader.adapter_declaration(adapter_folder)
    except reader.BadDeclaration as exc:
        shown = reader.declaration_path(adapter_folder)
        raise CannotTell(
            f"the adapter's declaration of tool access, {shown}, cannot be read: {exc}"
        ) from None


def _overlay(tree: Path, text: str | None) -> Any:
    """The overlay *text* gives, or the project's as it stands."""
    values = _overlay_reader()
    try:
        return values.read(text) if text is not None else values.read_file(Path(tree) / OVERLAY)
    except values.DoesNotRead as exc:
        raise CannotTell(f"the agents overlay, {OVERLAY}, does not read: {exc}") from None
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotTell(f"the agents overlay, {OVERLAY}, cannot be read: {exc}") from None


def _picks(tree: Path) -> Mapping[str, Any]:
    """Which definition of each name is the agent, as the picker answers it."""
    picker = _picker()
    try:
        return picker.pick(tree).picks
    except picker.RecordsUnreachable as exc:
        raise CannotTell(f"which definition of a name is the agent cannot be told: {exc}") from None


def _access_reader() -> ModuleType:
    return _beside(
        _ACCESS_READER,
        "tool_access",
        ("tool_access", "adapter_declaration", "declaration_path", "access_refusal"),
    )


def _picker() -> ModuleType:
    return _beside(_PICKER, "definition_source", ("pick", "capability_place", "describe"))


def _overlay_reader() -> ModuleType:
    return _beside(
        _OVERLAY_READER,
        "overlay_values",
        (
            "read",
            "read_file",
            "named_categories",
            "access_placeholders",
            "partial_placeholders",
            "escaped",
        ),
    )


def _ownership() -> ModuleType:
    return _beside(
        _OWNERSHIP,
        "ownership",
        ("sync_managed_offences", "rejection_message", "undefined_category_remediation"),
    )


@functools.cache
def _beside(path: Path, name: str, functions: tuple[str, ...]) -> ModuleType:
    """The neutral module at *path*, holding each of *functions*, loaded once and
    without writing bytecode into the tree. Raises `CannotTell`."""
    fix = "run `pkit sync`, which copies the neutral modules together"
    spec = importlib.util.spec_from_file_location(f"pkit_agent_categories_{name}", path)  # noqa: TID251  # the .pkit tree's modules are no installed package, so they load by path
    if not path.is_file() or spec is None or spec.loader is None:
        raise CannotTell(f"{path} is not there: {fix}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise CannotTell(f"{path} cannot be loaded ({exc}): {fix}") from None
    finally:
        sys.dont_write_bytecode = previous
    missing = [function for function in functions if not callable(getattr(module, function, None))]
    if missing:
        raise CannotTell(f"{path} has no {', '.join(missing)}: {fix}")
    return module
