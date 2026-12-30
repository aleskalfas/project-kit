"""Agent points: a data point whose entries are candidate agents (COR-079 point 1).

A capability makes a data point it defines an agent point by naming, on the
point, the overlay category that holds the one candidate the project chose
(`agent-category`, COR-079 point 2). Each entry then names an agent (`id`), the
place whose definition of that name it vouches for (`place`), the version of the
point it was written for (`schema_version`) and its filler's declaration that
the agent keeps the point's promise (`promise`).

This module holds the rules an agent point adds to a data point's, over plain
values: what its declaration must say, which entries of a filler are candidates
and why each other is none, and who gives each name. `data_points` resolves the
point with them, so the slot rules stay in that one computation, and carries the
facts here in the point's document; `agent_candidates` answers a category from
them.

**What an agent point adds** (COR-079 point 1; ADR-124 point 1):

- An entry is judged alone. One in error, or written for another version, is no
  candidate, and its filler's other entries stand.
- A name its project suppresses is no candidate, whoever gives it and whatever
  version the project's file targets.
- The names an inert filler gives are read, since the name is the one field
  every version keeps.
- A project's file whose suppressions cannot be read blocks every candidate.
- Each name has its givers: the capability fillers that name it, inert ones
  counted, and the default, which counts as its definer.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, cast

from project_kit import agent_definitions, write_categories

#: The key of a data point's declaration that makes it an agent point: the
#: overlay category that holds the candidate the project chose.
CATEGORY_KEY = "agent-category"

#: The keys of an entry, which every agent point's schema gives.
NAME_KEY = "id"
PLACE_KEY = "place"
VERSION_KEY = "schema_version"
PROMISE_KEY = "promise"

#: The project's place, as the picker of an agent's definition names it.
PROJECT_PLACE = "project"

# What an agent point's declaration must say (COR-079 point 1): the one
# combination, inert policy and participation it takes.
_COMBINATION = ("combination", "union")
_INERT = ("inert", "fallback")
_PARTICIPATION = ("participation", "always")
_DEFAULT_KEY = "default"
_VALUE_KEY = "value"


class NoCandidate(Enum):
    """Why a name some filler gives is no candidate there: one value of a set a
    reader dispatches on, beside the sentence for people."""

    SUPPRESSED = "suppressed"  # the project's file suppresses the name
    VERSION = "version"  # the entry, or the project's file, targets another version
    MALFORMED = "malformed"  # the entry lacks a field, or the point's schema refuses it
    PLACE = "place"  # it vouches for a place its filler may not vouch for
    NO_PROMISE = "no-promise"  # its filler does not declare that the agent keeps the promise
    NO_DEFINITION = "no-definition"  # the place ships no agent of the name
    INERT_FILLER = "inert-filler"  # its filler is inert
    PROJECT_FILE = "project-file"  # the project's file cannot be read, which blocks every one
    COLLISION = "collision"  # two capabilities give the name, and the project has not settled it
    UNRESOLVED = "point-unresolved"  # the point does not resolve, over another name


# --- the declaration ------------------------------------------------------------


def declared_category(point: Mapping[str, Any]) -> str | None:
    """The agent category a data point's declaration names; None on any other
    point. The one reader of the key, for the wiring and for validation."""
    category = point.get(CATEGORY_KEY)
    return category if isinstance(category, str) and category else None


def category_capability(category: str) -> str | None:
    """The capability whose name *category* carries, `<capability>.<word>`; None
    where it is not in that form."""
    capability, separator, word = category.partition(write_categories.SEPARATOR)
    if not separator or not capability or not write_categories.WORD.match(word):
        return None
    return capability


def point_defect(point: Mapping[str, Any], provider: str) -> tuple[str, str] | None:
    """Why an agent point's declaration cannot be applied, as the key at fault and
    a sentence's end, or None. An agent point is `union`, inert `fallback`, with
    a default of one candidate, always included (COR-079 point 1)."""
    category = declared_category(point) or ""
    if category_capability(category) != provider:
        return CATEGORY_KEY, (
            f"its agent category {category!r} is not named `{provider}.<word>`: a category a "
            f"capability declares carries the capability's name (COR-079 point 2)"
        )
    key, wanted = _COMBINATION
    if point.get(key) != wanted:
        return key, f"an agent point's `{key}` is `{wanted}`, so its fillers' candidates merge"
    key, wanted = _INERT
    if point.get(key, wanted) != wanted:
        return key, f"an agent point's `{key}` is `{wanted}`, so a filler out of step drops alone"
    if _DEFAULT_KEY not in point:
        return None
    default = point[_DEFAULT_KEY]
    block: Mapping[str, Any] = (
        cast("Mapping[str, Any]", default) if isinstance(default, Mapping) else {}
    )
    key, wanted = _PARTICIPATION
    if block.get(key) != wanted:
        return (
            f"{_DEFAULT_KEY}/{key}",
            f"an agent point's default takes part `{wanted}`, so another candidate never "
            f"takes it out",
        )
    value = block.get(_VALUE_KEY)
    if not isinstance(value, list) or len(cast("list[Any]", value)) != 1:
        return (
            f"{_DEFAULT_KEY}/{_VALUE_KEY}",
            "an agent point's default is a list of one candidate, the one that stands until "
            "the project chooses another; give any other through `extensions.contributes`",
        )
    return None


def package_problems(
    package: Mapping[Any, Any], name: str, component_dir: Path
) -> list[tuple[str, str]]:
    """`(pointer, message)` for each fault of the agent points the package of
    capability *name* declares: a declaration that cannot be applied, one
    category naming two things, and a default that is no candidate."""
    declared = declared_points(package)
    if not declared:
        return []
    component: Any = package.get("component")
    kind = (
        cast("Mapping[Any, Any]", component).get("kind") if isinstance(component, Mapping) else None
    )
    writes: Any = package.get(write_categories.WRITE_CATEGORIES_KEY)
    problems: list[tuple[str, str]] = []
    holders: dict[str, str] = {}
    shipped = write_categories.capability_agents(component_dir)
    for address, pointer, point in declared:
        category = declared_category(point) or ""
        if kind == "adapter":
            problems.append(
                (
                    f"{pointer}/{CATEGORY_KEY}",
                    f"point {address!r} names an agent category, and only a capability defines "
                    f"an agent point (COR-079 point 1).",
                )
            )
            continue
        defect = point_defect(point, name)
        if defect is not None:
            key, why = defect
            where = f"{pointer}/{key}" if _holds(point, key) else pointer
            problems.append((where, f"point {address!r} cannot be an agent point: {why}."))
            continue
        other = holders.setdefault(category, address)
        if other != address:
            problems.append(
                (
                    f"{pointer}/{CATEGORY_KEY}",
                    f"points {other!r} and {address!r} both name agent category {category!r}: a "
                    f"category holds the choice for one point (COR-079 point 2).",
                )
            )
        if isinstance(writes, Mapping) and category in writes:
            problems.append(
                (
                    f"{pointer}/{CATEGORY_KEY}",
                    f"{category!r} is a write category too "
                    f"(`{write_categories.WRITE_CATEGORIES_KEY}`): one holds paths, the other an "
                    f"agent's name, so each takes a name of its own (COR-079 point 2).",
                )
            )
        fault = _default_fault(point, name, shipped)
        if fault is not None:
            problems.append(
                (
                    f"{pointer}/{_DEFAULT_KEY}/{_VALUE_KEY}/0",
                    f"the default of agent point {address!r} is no candidate: {fault}.",
                )
            )
    return problems


def declared_points(
    package: Mapping[Any, Any],
) -> list[tuple[str, str, Mapping[str, Any]]]:
    """Each agent point a package declares, as `(address, pointer, declaration)`."""
    node: Any = package
    for key in ("connections", "extension-points", "accepts"):
        node = cast("Mapping[Any, Any]", node).get(key) if isinstance(node, Mapping) else None
    if not isinstance(node, Mapping):
        return []
    return [
        (
            str(address),
            f"/connections/extension-points/accepts/{_token(str(address))}",
            cast("Mapping[str, Any]", point),
        )
        for address, point in cast("Mapping[Any, Any]", node).items()
        if isinstance(point, Mapping)
        and declared_category(cast("Mapping[str, Any]", point)) is not None
    ]


def default_agent(point: Mapping[str, Any]) -> str | None:
    """The agent a declaration's default names; None where it has no default that names
    one."""
    block = point.get(_DEFAULT_KEY)
    value = cast("Mapping[str, Any]", block).get(_VALUE_KEY) if isinstance(block, Mapping) else None
    entry: Any = cast("list[Any]", value)[0] if isinstance(value, list) and value else None
    agent = cast("Mapping[str, Any]", entry).get(NAME_KEY) if isinstance(entry, Mapping) else None
    return agent if isinstance(agent, str) and agent else None


def _default_fault(point: Mapping[str, Any], name: str, shipped: Iterable[str]) -> str | None:
    if _DEFAULT_KEY not in point:
        return None
    entry = point[_DEFAULT_KEY][_VALUE_KEY][0]
    agent = default_agent(point)
    if agent is None:
        return f"it carries no `{NAME_KEY}`, the agent's name"
    agents = set(shipped)
    place = capability_place(name)
    fault = _entry_fault(
        entry,
        agent,
        version=point.get(VERSION_KEY),
        place=place,
        ships=lambda _place, wanted: None if wanted in agents else _not_shipped(place, wanted),
    )
    return fault[1] if fault is not None else None


def _holds(point: Mapping[str, Any], key: str) -> bool:
    """Whether the declaration holds the key at the path *key*, so a finding can
    point at it."""
    node: Any = point
    for part in key.split("/"):
        if not isinstance(node, Mapping) or part not in node:
            return False
        node = cast("Mapping[str, Any]", node)[part]
    return True


# --- judging a filler's entries -----------------------------------------------------


@dataclass(frozen=True)
class Given:
    """What one filler wrote for an agent point, before its entries are judged.

    `filler` is the capability, or the project's label. `place` is the one place
    its entries may vouch for, a capability's own; None for the project, whose
    entries name theirs. `withheld` says why none of its entries counts, where
    the filler as a whole does not: it is inert, or the project's file targets
    another version."""

    filler: str
    value: Any
    place: str | None
    withheld: tuple[NoCandidate, str] | None = None

    @property
    def project(self) -> bool:
        return self.place is None


@dataclass(frozen=True)
class Rules:
    """What every entry of one agent point is judged by: the point's version, the
    names the project suppresses, how an entry's name is read, how the point's
    schema judges a list of entries, and whether a place ships an agent."""

    version: int
    suppressed: frozenset[str]
    name_of: Callable[[Any], str | None]
    schema_problems: Callable[[list[Any]], list[tuple[tuple[str, ...], str]] | str]
    ships: Callable[[str, str], str | None]  # why the place ships no agent of the name, or None


@dataclass(frozen=True)
class Refused:
    """An entry that is no candidate, and why. `name` is None where it carries none."""

    name: str | None
    filler: str
    reason: NoCandidate
    why: str
    index: int | None = None  # its place in the filler's value, for a finding's location


@dataclass(frozen=True)
class Judged:
    """One filler judged. `names` are the names it gives, its refused entries'
    among them; `names_read` is False where not every one could be read.
    `inert` says why the filler as a whole is no answer, empty where it is one."""

    given: Given
    candidates: tuple[tuple[int, str, Mapping[str, Any]], ...] = ()  # (index, name, entry)
    refused: tuple[Refused, ...] = ()
    names: tuple[str, ...] = ()
    names_read: bool = True
    inert: str = ""


def judge(given: Given, rules: Rules) -> Judged:
    """Which entries of one filler are candidates, and why each other is none.

    An entry is judged alone. A value that is no list, or one the point's schema
    refuses as a whole, is the filler's, so the filler is no answer."""
    value = given.value
    if not isinstance(value, list):
        why = given.withheld[1] if given.withheld is not None else "its value is no list of entries"
        return Judged(given, names_read=False, inert=why)
    entries = cast("list[Any]", value)
    named = [rules.name_of(entry) for entry in entries]
    names = tuple(dict.fromkeys(name for name in named if name is not None))
    names_read = None not in named

    def refuse_all(reason: NoCandidate, why: str) -> Judged:
        refused = tuple(
            _refused(given, index, name, rules, (reason, why)) for index, name in enumerate(named)
        )
        return Judged(given, (), refused, names, names_read, inert=why)

    if given.withheld is not None:
        return refuse_all(*given.withheld)

    times = Counter(named)
    faults: dict[int, tuple[NoCandidate, str]] = {}
    for index, (name, entry) in enumerate(zip(named, entries, strict=True)):
        fault = _fault(given, name, times[name] > 1, entry, rules)
        if fault is not None:
            faults[index] = fault
    # An entry already refused is not shown to the schema: one written for an
    # older version of the point owes nothing to the current one's.
    kept = [index for index in range(len(entries)) if index not in faults]
    found = rules.schema_problems([entries[index] for index in kept])
    if isinstance(found, str):
        return refuse_all(NoCandidate.MALFORMED, found)
    for path, message in found:
        if not path or not path[0].isdigit():
            return refuse_all(NoCandidate.MALFORMED, f"its value does not fit the point: {message}")
        where = "".join(f"/{_token(part)}" for part in path[1:])
        faults.setdefault(
            kept[int(path[0])],
            (NoCandidate.MALFORMED, f"{where}: {message}" if where else message),
        )
    return Judged(
        given,
        candidates=tuple(
            (index, cast(str, named[index]), cast("Mapping[str, Any]", entries[index]))
            for index in kept
            if index not in faults
        ),
        refused=tuple(
            _refused(given, index, named[index], rules, faults[index]) for index in sorted(faults)
        ),
        names=names,
        names_read=names_read,
    )


def _refused(
    given: Given, index: int, name: str | None, rules: Rules, fault: tuple[NoCandidate, str]
) -> Refused:
    """The refusal of one entry: that the project suppresses its name, whatever
    else is wrong with it, else *fault*."""
    if name is not None and name in rules.suppressed:
        fault = (NoCandidate.SUPPRESSED, "the project's file suppresses it")
    reason, why = fault
    return Refused(name, given.filler, reason, why, index)


def _fault(
    given: Given, name: str | None, repeated: bool, entry: Any, rules: Rules
) -> tuple[NoCandidate, str] | None:
    if name is None:
        return NoCandidate.MALFORMED, f"it carries no `{NAME_KEY}`, the agent's name"
    if name in rules.suppressed:
        return NoCandidate.SUPPRESSED, "the project's file suppresses it"
    if repeated:
        return NoCandidate.MALFORMED, "its filler names it twice"
    return _entry_fault(entry, name, version=rules.version, place=given.place, ships=rules.ships)


def _entry_fault(
    entry: Any,
    name: str,
    *,
    version: Any,
    place: str | None,
    ships: Callable[[str, str], str | None],
) -> tuple[NoCandidate, str] | None:
    """Why the entry of the agent *name* is no candidate by the fields every agent
    point reads, or None. *place* is the one place it may vouch for, None where
    it names its own."""
    if not isinstance(entry, Mapping):
        return NoCandidate.MALFORMED, (
            f"it is a bare name, and an entry gives `{PLACE_KEY}`, `{VERSION_KEY}` and "
            f"`{PROMISE_KEY}` beside `{NAME_KEY}`"
        )
    fields = cast("Mapping[str, Any]", entry)
    targets = fields.get(VERSION_KEY)
    if not isinstance(targets, int) or isinstance(targets, bool):
        return NoCandidate.MALFORMED, (
            f"it carries no `{VERSION_KEY}`, the version of the point it targets"
        )
    if targets != version:
        return NoCandidate.VERSION, f"it targets version {targets}; the point is at {version}"
    vouched = fields.get(PLACE_KEY)
    if not isinstance(vouched, str) or not vouched:
        return NoCandidate.MALFORMED, (
            f"it carries no `{PLACE_KEY}`, the place whose definition it vouches for"
        )
    if place is not None and vouched != place:
        return NoCandidate.PLACE, (
            f"it vouches for {vouched!r}, and a capability vouches only for its own definition "
            f"(`{place}`)"
        )
    if vouched != PROJECT_PLACE and place_capability(vouched) is None:
        return NoCandidate.PLACE, (
            f"it vouches for {vouched!r}, and a place is `{PROJECT_PLACE}` or "
            f"`{capability_place('<name>')}`"
        )
    if not fields.get(PROMISE_KEY):
        return NoCandidate.NO_PROMISE, (
            f"its filler does not declare, in `{PROMISE_KEY}`, that the agent keeps the point's "
            f"promise"
        )
    missing = ships(vouched, name)
    return (NoCandidate.NO_DEFINITION, missing) if missing is not None else None


# --- the places -----------------------------------------------------------------------


def capability_place(capability: str) -> str:
    """The place of a capability's definitions, as the picker names it."""
    return f"{agent_definitions.CAPABILITY_PLACE}{capability}"


def place_capability(place: str) -> str | None:
    """The capability whose place *place* is, or None."""
    prefix = capability_place("")
    return place.removeprefix(prefix) or None if place.startswith(prefix) else None


def definitions_shipped(target_root: Path) -> Callable[[str, str], str | None]:
    """Asks, of a place and an agent's name, why the place ships no definition of
    it, None where it ships one: read from the picker of an agent's definition
    (ADR-087). Where the picker cannot be reached, every answer says so."""
    try:
        picks = agent_definitions.answer(target_root).picks
    except agent_definitions.Unreachable as exc:
        untold = f"which agents its place ships cannot be told: {exc.message}"
        return lambda _place, _name: untold

    def why_not(place: str, name: str) -> str | None:
        pick = picks.get(name)
        if pick is not None and any(d.place == place for d in pick.definitions):
            return None
        return _not_shipped(place, name)

    return why_not


def _not_shipped(place: str, name: str) -> str:
    capability = place_capability(place)
    who = f"capability {capability}" if capability is not None else "the project"
    return f"{who} ships no agent named {name!r}"


# --- the facts of a resolved agent point ----------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """An agent the project may choose: its name, who gives it, the place whose
    definition is vouched for, the version its entry targets, and its filler's
    declaration of the promise, in the form the point's schema gives."""

    name: str
    filler: str
    place: str
    version: int
    promise: Any


@dataclass(frozen=True)
class GivenName:
    """Who gives one name: the capability fillers that name it, inert ones
    counted, the default counted as its definer, and whether the project's own
    file does, which settles a name several give (COR-079 point 4)."""

    name: str
    givers: tuple[str, ...]
    by_project: bool


@dataclass(frozen=True)
class InertFiller:
    """A capability filler that gives no candidate as a whole, why, and whether
    every name it gives could be read."""

    filler: str
    why: str
    names_read: bool


@dataclass(frozen=True)
class ProjectFile:
    """The project's own file for the point. `readable` is False where its
    suppressions cannot be read, which blocks every candidate, and `why` says
    why; it says too where the file targets another version. A project with no
    file has one that is readable, and `present` is False."""

    path: str
    present: bool = False
    readable: bool = True
    version: int | None = None
    why: str = ""


@dataclass(frozen=True)
class AgentPoint:
    """What a resolved agent point says beside its value (ADR-124 point 1).

    Every name some filler gives is among the candidates or among the refused,
    or both, where two fillers give it and one entry of it is refused. `default` is
    the definer's default candidate, whatever became of it, and `only_candidate`
    the point's one candidate, None where it has none or several, or where a
    filler that gave no answer leaves what it would have offered unknown."""

    category: str
    project_file: ProjectFile
    candidates: tuple[Candidate, ...] = ()
    refused: tuple[Refused, ...] = ()
    suppressed: tuple[tuple[str, str], ...] = ()  # (name, reason)
    names: tuple[GivenName, ...] = ()
    inert: tuple[InertFiller, ...] = ()
    default: str | None = None
    only_candidate: str | None = None


def agent_point(
    category: str,
    project_file: ProjectFile,
    judged: Iterable[Judged],
    *,
    merged: Mapping[str, tuple[str, Mapping[str, Any]]],
    suppressed: Iterable[tuple[str, str]],
    blocked: Mapping[str, tuple[NoCandidate, str]] | None = None,
    default: str | None = None,
) -> AgentPoint:
    """The facts of an agent point from its fillers as judged. *merged* is the
    point's value where it resolved, each name with its filler and entry.
    *blocked* gives, where it did not, why each entry that would have counted
    does not."""
    fillers = tuple(judged)
    refused = [r for j in fillers for r in j.refused]
    for name, (reason, why) in sorted((blocked or {}).items()):
        refused.extend(
            Refused(name, j.given.filler, reason, why)
            for j in fillers
            if any(name == given for _index, given, _entry in j.candidates)
        )
    candidates = tuple(
        Candidate(name, filler, entry[PLACE_KEY], entry[VERSION_KEY], entry[PROMISE_KEY])
        for name, (filler, entry) in sorted(merged.items())
    )
    unanswered = not project_file.readable or any(j.inert for j in fillers)
    return AgentPoint(
        category=category,
        project_file=project_file,
        candidates=candidates,
        refused=tuple(refused),
        suppressed=tuple(suppressed),
        names=_given_names(fillers),
        inert=tuple(
            InertFiller(j.given.filler, j.inert, j.names_read)
            for j in fillers
            if j.inert and not j.given.project
        ),
        default=default,
        only_candidate=(candidates[0].name if len(candidates) == 1 and not unanswered else None),
    )


def _given_names(fillers: Iterable[Judged]) -> tuple[GivenName, ...]:
    givers: dict[str, set[str]] = {}
    own: set[str] = set()
    for judged in fillers:
        for name in judged.names:
            named = givers.setdefault(name, set())
            if judged.given.project:
                own.add(name)
            else:
                named.add(judged.given.filler)
    return tuple(
        GivenName(name, tuple(sorted(givers[name])), name in own) for name in sorted(givers)
    )


# --- the facts as a document -----------------------------------------------------------


def as_document(point: AgentPoint) -> dict[str, Any]:
    """The facts as the documents that carry them print them (ADR-097): under
    `agent_point` in `pkit connections resolve --json`, and beside the category in
    `pkit agents candidates --json`."""
    return {
        "category": point.category,
        "project_file": {
            "path": point.project_file.path,
            "present": point.project_file.present,
            "readable": point.project_file.readable,
            "version": point.project_file.version,
            "why": point.project_file.why,
        },
        "candidates": [
            {
                "name": c.name,
                "filler": c.filler,
                "place": c.place,
                "version": c.version,
                "promise": c.promise,
            }
            for c in point.candidates
        ],
        "refused": [
            {"name": r.name, "filler": r.filler, "reason": r.reason.value, "why": r.why}
            for r in point.refused
        ],
        "suppressed": [{"name": name, "reason": reason} for name, reason in point.suppressed],
        "names": [
            {"name": n.name, "givers": list(n.givers), "by_project": n.by_project}
            for n in point.names
        ],
        "inert": [
            {"filler": i.filler, "why": i.why, "names_read": i.names_read} for i in point.inert
        ],
        "default": point.default,
        "only_candidate": point.only_candidate,
    }


def from_document(document: Mapping[str, Any]) -> AgentPoint:
    """The inverse of `as_document`. Raises KeyError, TypeError or ValueError on a
    document it did not write."""
    file = document["project_file"]
    return AgentPoint(
        category=document["category"],
        project_file=ProjectFile(
            file["path"], file["present"], file["readable"], file["version"], file["why"]
        ),
        candidates=tuple(
            Candidate(c["name"], c["filler"], c["place"], c["version"], c["promise"])
            for c in document["candidates"]
        ),
        refused=tuple(
            Refused(r["name"], r["filler"], NoCandidate(r["reason"]), r["why"])
            for r in document["refused"]
        ),
        suppressed=tuple((s["name"], s["reason"]) for s in document["suppressed"]),
        names=tuple(
            GivenName(n["name"], tuple(n["givers"]), n["by_project"]) for n in document["names"]
        ),
        inert=tuple(InertFiller(i["filler"], i["why"], i["names_read"]) for i in document["inert"]),
        default=document["default"],
        only_candidate=document["only_candidate"],
    )


def _token(segment: str) -> str:
    """One JSON Pointer reference token (RFC 6901 escaping)."""
    return segment.replace("~", "~0").replace("/", "~1")
