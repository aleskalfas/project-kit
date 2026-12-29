"""Whether a slot entry's command may run, and its run (COR-052 point 8; ADR-111;
ADR-057 point 2).

A slot's entry may name a command for the slot's consumer to run: one its
capability registers, or, in an entry from the project's filler file where the
slot admits one, a file of the project's own. Three parts of that have one home
here.

**The marks** (`read_marks`). The slot's companion schema marks, in the schema
of an entry, the field that names a registered command, the one that names a
project's file, the one that carries the declaration and the one that declares
the bound, and says whether a project's entries may name a file: one annotation,
`x-pkit-entry-command`. The backbone takes the marks only where the schema also
requires the fields in one fixed form, which it checks by the schema's shape and
never by reasoning over what an arbitrary schema admits (`_form_problem`). A
schema that marks the fields in any other way cannot be applied, so its point
does not resolve (`data_points`).

**The judgement** (`judge`). What the schema cannot tell, on each entry it
admits: a registered command its capability does not register or that lacks the
declaration in its capability's command registry; a project's file that breaks
COR-052 point 8's conditions — missing, untracked, not executable, without an
interpreter line, outside the repository once links are followed, owned by the
core or a capability — or that lacks the declaration, or is named where the slot
admits none; a command field that does not fit where the entry comes from; a
command, registered or a project's file, that carries the declaration's
networked value on a point that accepts no command that reads over the network
(ADR-122 point 3); and, where the schema marks a prefix for a project's ids, an
id on the wrong side of it. Data-point resolution calls it on every entry of a
marked point, so the status report, `pkit connections resolve`, validation's
`connections` member and the means read one answer: a capability's entry it
refuses makes its filler inert, a project's is set aside alone. A project's
entry is validated against the slot's schema with the offline literal in its
declaration field, and judged by the value it gives
(`with_offline_declaration`), so a schema that types the field as a boolean
keeps no networked entry from the judgement.

**The means** (`run_entry`). The one way a consumer runs an entry's command,
reached by components only through `pkit connections run`. Asked by the
point's address and the entry's id, never by a command, it resolves the point,
takes the entry, refuses what the judgement refuses, and runs the command
through the shared runner (`command_runner`) under the query policy's arguments
and environment, with the consumer's input as one document on standard input,
under the longer of the entry's bound and the one the consumer passes. A
command that carries the networked value, on a point that accepts it, starts
without the part of the offline marker a command reads; where the call is held
offline — that part set in this process's environment, or a caller in this
process saying so — it starts nothing and ends *not started* (ADR-122 point 5).
It answers one envelope (`envelope`) that says how the run ended and, only where
the command answered, carries what it printed, as text. The consumer parses
and validates that against the slot's schema itself.

What it does not do: decide who calls (the consumer's role, judged in review),
prepare a project's file's dependencies, or confine it — a project's file runs
with the backbone's permissions, as an incubated capability's code does
(ADR-057 point 4).
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, TypeGuard, cast

from project_kit import connections as cx
from project_kit import validators
from project_kit.command_runner import (
    COMMANDS_KEY,
    CommandRun,
    Ending,
    RegisteredCommand,
    commands_of,
    resolve_command,
    run_command,
)
from project_kit.lifecycle_ownership import load_ownership

# The annotation by which a slot's companion schema marks the fields of a
# command its entries name, and the keys inside it (the lifecycle reference's
# manifest schema, "A command a slot's entry names").
MARKS_KEY = "x-pkit-entry-command"
COMMAND_MARK = "command"
FILE_MARK = "file"
DECLARATION_MARK = "declaration"
BOUND_MARK = "bound"
PROJECT_FILES_MARK = "project-files"
PROJECT_PREFIX_MARK = "project-id-prefix"
_FIELD_MARKS = (COMMAND_MARK, FILE_MARK, DECLARATION_MARK, BOUND_MARK)
_ALL_MARKS = (*_FIELD_MARKS, PROJECT_FILES_MARK, PROJECT_PREFIX_MARK)

# How an entry's schema is reached from its point's: the array's `items`,
# written inline or as a reference into the schema's own definitions.
_DEFS_REF = "#/$defs/"

# The line that names a file's interpreter starts with these bytes.
_INTERPRETER_LINE = b"#!"

# Where the core and the capabilities keep what they ship, under the root.
_METHODOLOGY_TREE = ".pkit/"

# The networked value as a message names it.
_NETWORKED_LITERAL = f"`{validators.QUERY_CONTRACT_KEY}: {validators.QUERY_CONTRACT_NETWORKED}`"


# --- the marks ----------------------------------------------------------------


@dataclass(frozen=True)
class Marks:
    """The fields a slot's schema marks on its entries, by name, and what it says
    of a project's entries."""

    command: str  # names a command the entry's capability registers
    file: str  # names a file of the project's own
    declaration: str  # carries a project's file's declaration of the query contract
    bound: str  # declares the command's time bound, in seconds
    project_files: bool  # whether a project's entries may name a file
    project_prefix: str | None = None  # the prefix every project entry's id, and no other, has


def read_marks(schema: Any) -> tuple[Marks | None, str | None]:
    """The marks a point's schema document carries, or None with no problem when
    it carries none, or None with the problem when it marks the fields without
    requiring them in the fixed form (`_form_problem`): such a schema cannot be
    applied (ADR-111 point 1). The marks are looked for anywhere in the document,
    so one written in the wrong place is a problem rather than unseen."""
    places = sorted(_mark_places(schema, ""))
    if not places:
        return None, None
    entry, where = _entry_schema(schema)
    if entry is None:
        return None, (
            f"`{MARKS_KEY}` marks a point whose entries name commands, so the point's schema "
            f"is an array whose `items` is the schema of an entry, written there or as a "
            f"`$ref` to `{_DEFS_REF}<name>`"
        )
    if places != [where]:
        found = ", ".join(p or "the schema's root" for p in places)
        return None, f"`{MARKS_KEY}` sits at {found}; it belongs in the schema of an entry, {where}"
    marks, problem = _marks_of(entry[MARKS_KEY])
    if marks is None:
        return None, problem
    problem = _form_problem(entry, marks)
    if problem is not None:
        return None, problem
    return marks, None


def _mark_places(node: Any, pointer: str) -> Iterator[str]:
    if isinstance(node, Mapping):
        mapping = cast("Mapping[str, Any]", node)
        if MARKS_KEY in mapping:
            yield pointer
        for key, value in mapping.items():
            yield from _mark_places(value, f"{pointer}/{_escaped(str(key))}")
    elif isinstance(node, list):
        for index, value in enumerate(cast("list[Any]", node)):
            yield from _mark_places(value, f"{pointer}/{index}")


def _entry_schema(schema: Any) -> tuple[Mapping[str, Any] | None, str]:
    """The schema of an entry and its pointer: the root's `items` when the root is
    an array, followed once through a `$ref` to the root's own `$defs`."""
    if not isinstance(schema, Mapping):
        return None, ""
    root = cast("Mapping[str, Any]", schema)
    items = root.get("items")
    if root.get("type") != "array" or not isinstance(items, Mapping):
        return None, ""
    entry = cast("Mapping[str, Any]", items)
    reference = entry.get("$ref")
    if not isinstance(reference, str):
        return entry, "/items"
    name = reference.removeprefix(_DEFS_REF)
    definitions = root.get("$defs")
    if (
        name == reference
        or "/" in name
        or set(entry) != {"$ref"}
        or not isinstance(definitions, Mapping)
    ):
        return None, ""
    target = cast("Mapping[str, Any]", definitions).get(name)
    if not isinstance(target, Mapping):
        return None, ""
    return cast("Mapping[str, Any]", target), f"/$defs/{_escaped(name)}"


def _marks_of(value: Any) -> tuple[Marks | None, str | None]:
    """The annotation's value read as marks, or the problem with it."""
    if not isinstance(value, Mapping):
        return None, f"`{MARKS_KEY}` is a mapping of the marked fields' names"
    block = cast("Mapping[str, Any]", value)
    unknown = sorted(str(k) for k in block if k not in _ALL_MARKS)
    if unknown:
        return None, f"`{MARKS_KEY}` holds {', '.join(map(repr, unknown))}, which it does not know"
    names: list[str] = []
    for mark in _FIELD_MARKS:
        name = block.get(mark)
        if not isinstance(name, str) or not name:
            return None, f"`{MARKS_KEY}` names no field for `{mark}`"
        names.append(name)
    if len(set(names)) != len(names):
        return None, f"`{MARKS_KEY}` names one field for two marks"
    admits = block.get(PROJECT_FILES_MARK)
    if not isinstance(admits, bool):
        return None, (
            f"`{MARKS_KEY}` says by `{PROJECT_FILES_MARK}: true` or `false` whether a "
            f"project's entries may name a file"
        )
    prefix = block.get(PROJECT_PREFIX_MARK)
    if prefix is not None and (not isinstance(prefix, str) or not prefix):
        return None, f"`{MARKS_KEY}`'s `{PROJECT_PREFIX_MARK}` is a prefix, a non-empty string"
    command, file, declaration, bound = names
    return Marks(command, file, declaration, bound, admits, prefix), None


def _form_problem(entry: Mapping[str, Any], marks: Marks) -> str | None:
    """Where the schema of an entry departs from the one form that requires the
    marked fields (ADR-111 point 1), or None: an object; the bound listed in
    `required` and typed `number`, with `exclusiveMinimum: 0` and a finite
    positive `maximum`; and a `oneOf` of a branch requiring the registered
    command's field alone, then, where the slot admits a project's file, one
    requiring the file's field and the declaration's, each branch `required`
    alone."""
    if entry.get("type") != "object":
        return "the schema of an entry is `type: object`"
    required = entry.get("required")
    if not isinstance(required, list) or marks.bound not in cast("list[Any]", required):
        return f"the schema of an entry lists the bound's field {marks.bound!r} in `required`"
    properties = entry.get("properties")
    bound = (
        cast("Mapping[str, Any]", properties).get(marks.bound)
        if isinstance(properties, Mapping)
        else None
    )
    if not isinstance(bound, Mapping) or not _bound_typed(cast("Mapping[str, Any]", bound)):
        return (
            f"the bound's field {marks.bound!r} is typed `type: number` with "
            f"`exclusiveMinimum: 0` and a `maximum`"
        )
    branches = entry.get("oneOf")
    expected = [{marks.command}]
    if marks.project_files:
        expected.append({marks.file, marks.declaration})
    if (
        not isinstance(branches, list)
        or [_required_alone(b) for b in cast("list[Any]", branches)] != expected
    ):
        shape = " and one requiring the file's field and the declaration's" * marks.project_files
        return (
            f"the command fields sit in a `oneOf` of one branch requiring {marks.command!r} "
            f"alone{shape}, in that order, each branch `required` alone"
        )
    return None


def _bound_typed(bound: Mapping[str, Any]) -> bool:
    minimum = bound.get("exclusiveMinimum")
    maximum = bound.get("maximum")
    return (
        bound.get("type") == "number"
        and _is_number(minimum)
        and minimum == 0
        and _is_number(maximum)
        and math.isfinite(maximum)
        and maximum > 0
    )


def _required_alone(branch: Any) -> set[str] | None:
    """The fields a `oneOf` branch requires, when `required` is all it says."""
    if not isinstance(branch, Mapping) or set(cast("Mapping[str, Any]", branch)) != {"required"}:
        return None
    required = cast("Mapping[str, Any]", branch)["required"]
    if not isinstance(required, list):
        return None
    names = cast("list[Any]", required)
    if not all(isinstance(name, str) for name in names):
        return None
    return set(names) if len(set(names)) == len(names) else None


def _is_number(value: Any) -> TypeGuard[int | float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _escaped(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


# --- the judgement --------------------------------------------------------------


@dataclass(frozen=True)
class Runnable:
    """An entry the judgement admits: what it names, and the script that runs."""

    script: Path
    bound: float
    capability: str | None = None  # a registered command's capability
    command: str | None = None  # its reference
    file: str | None = None  # a project's file, as the entry names it
    networked: bool = False  # it carries the declaration's networked value (ADR-122 point 1)


Commands = Mapping[tuple[str, ...], RegisteredCommand]


def judge(
    root: Path,
    marks: Marks,
    entry: Mapping[str, Any],
    *,
    capability: str | None,
    commands: Commands,
    accepts_networked: bool,
) -> Runnable | str:
    """The entry judged: what runs, or why it may not, as a phrase that follows
    "entry '<id>'" in a message. `capability` is the capability the entry comes
    from, whose command registry `commands` is; None for a project's entry.
    `accepts_networked` is whether the point accepts commands that read over
    the network: a command that carries the declaration's networked value on a
    point that does not is refused as one without the declaration is (ADR-122
    point 3)."""
    entry_id = entry.get("id")
    bound = entry.get(marks.bound)
    if not _is_number(bound) or not math.isfinite(bound) or bound <= 0:
        return f"declares no finite bound: its `{marks.bound}` is not a number of seconds above 0"
    prefix = marks.project_prefix
    if capability is None:
        if prefix is not None and not (isinstance(entry_id, str) and entry_id.startswith(prefix)):
            return f"has an id without the prefix {prefix!r} that every project's entry carries"
        if marks.file in entry and not marks.project_files:
            return f"names the file {entry[marks.file]!r}, and the point admits no project's file"
        if marks.command in entry:
            return (
                f"names the registered command {entry[marks.command]!r}; a project's entry "
                f"names a file of the project's own, in `{marks.file}`"
            )
        if marks.file not in entry:
            return f"names no file: it has no `{marks.file}`"
        return _project_file(root, marks, entry, float(bound), accepts_networked)
    if prefix is not None and isinstance(entry_id, str) and entry_id.startswith(prefix):
        return f"has an id with the prefix {prefix!r}, which only a project's entries carry"
    if marks.file in entry:
        return (
            f"names the file {entry[marks.file]!r}, which is no command {capability!r} "
            f"registers; a capability's entry names its command in `{marks.command}`"
        )
    reference = entry.get(marks.command)
    if not isinstance(reference, str) or not reference.strip():
        return f"names no command: its `{marks.command}` is not a command reference"
    command = resolve_command(commands, reference)
    if command is None:
        return f"names the command {reference!r}, which {capability!r} does not register"
    contract = validators.query_contract(command.entry)
    if contract is None:
        return (
            f"names the command {reference!r}, which lacks the declaration "
            f"(`{validators.QUERY_CONTRACT_KEY}: true`) in {capability!r}'s command registry"
        )
    if contract is validators.Contract.NETWORKED and not accepts_networked:
        return (
            f"names the command {reference!r}, which carries the declaration's networked value "
            f"({_NETWORKED_LITERAL}) in {capability!r}'s command registry, on a point that "
            f"accepts no command that reads over the network"
        )
    return Runnable(
        command.script,
        float(bound),
        capability=capability,
        command=reference,
        networked=contract is validators.Contract.NETWORKED,
    )


def _project_file(
    root: Path, marks: Marks, entry: Mapping[str, Any], bound: float, accepts_networked: bool
) -> Runnable | str:
    """A project's entry's file, judged by COR-052 point 8's conditions in turn."""
    named = entry[marks.file]
    if not isinstance(named, str) or not named:
        return f"names no file: its `{marks.file}` is not a path"
    top = root.resolve()
    path = (top / named).resolve()
    if not path.is_relative_to(top):
        return (
            f"names the file {named!r}, which lies outside the repository once links are followed"
        )
    relative = path.relative_to(top).as_posix()
    if not path.is_file():
        return f"names the file {named!r}, which does not exist"
    if _methodology_owned(top, relative):
        return f"names the file {named!r}, which the core or a capability owns, not the project"
    if not _tracked(top, relative):
        return f"names the file {named!r}, which the repository's version control does not track"
    if not os.access(path, os.X_OK):
        return f"names the file {named!r}, which is not executable"
    if not _has_interpreter_line(path):
        return (
            f"names the file {named!r}, which does not start with a `#!` line naming its "
            f"interpreter"
        )
    contract = validators.contract_of(entry.get(marks.declaration))
    if contract is None:
        return (
            f"names the file {named!r} without the declaration: its `{marks.declaration}` is "
            f"not `true`"
        )
    if contract is validators.Contract.NETWORKED and not accepts_networked:
        return (
            f"names the file {named!r}, whose `{marks.declaration}` carries the declaration's "
            f"networked value ({_NETWORKED_LITERAL}), on a point that accepts no command that "
            f"reads over the network"
        )
    return Runnable(path, bound, file=named, networked=contract is validators.Contract.NETWORKED)


def with_offline_declaration(marks: Marks, entry: object) -> object:
    """A project's entry as its slot's schema validates it: a copy whose
    declaration field, where the entry has one, holds the offline literal in
    place of the value it gives. The field's values are the backbone's
    literals, not the definer's, so the judgement reads the value the entry
    gives, and a schema that types the field as a boolean still refuses an
    entry without it (ADR-122 point 3)."""
    if not isinstance(entry, Mapping):
        return entry
    fields = cast("Mapping[str, Any]", entry)
    if marks.declaration not in fields:
        return fields
    return {**fields, marks.declaration: True}


def declares_networked(
    marks: Marks, entry: Mapping[str, Any], *, capability: str | None, commands: Commands
) -> bool:
    """Whether the command an entry names carries the declaration's networked
    value: a project's entry in its declaration field, a capability's on its
    command's entry in its command registry. What the status report and
    `pkit connections resolve` show of each entry (ADR-122 point 6)."""
    if capability is None:
        declared = entry.get(marks.declaration)
    else:
        reference = entry.get(marks.command)
        command = resolve_command(commands, reference) if isinstance(reference, str) else None
        declared = command.entry.get(validators.QUERY_CONTRACT_KEY) if command else None
    return validators.contract_of(declared) is validators.Contract.NETWORKED


def _methodology_owned(root: Path, relative: str) -> bool:
    """Whether a repository path is the core's or a capability's rather than the
    project's: under `.pkit/`, off the project's own tier, by the ownership
    module's rule. Without that module, all of `.pkit/` reads as not the
    project's — the reading that never runs what it cannot tell is the project's."""
    if not relative.startswith(_METHODOLOGY_TREE):
        return False
    ownership = load_ownership(root)
    by_tier = getattr(ownership, "is_adopter_owned_by_tier", None)
    if not callable(by_tier):
        return True
    return not by_tier(relative.removeprefix(_METHODOLOGY_TREE))


def _tracked(root: Path, relative: str) -> bool:
    """Whether git tracks the file at `relative`, read as a literal path."""
    try:
        listed = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", f":(literal){relative}"],
            cwd=root,
            capture_output=True,
            check=False,
        )
    except OSError:
        return False
    return listed.returncode == 0


def _has_interpreter_line(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(len(_INTERPRETER_LINE)) == _INTERPRETER_LINE
    except OSError:
        return False


def capability_commands(declarations: cx.Declarations, capability: str) -> Commands:
    """The commands `capability` registers, as the wiring's declarations read its
    package; none for a capability not installed."""
    component = declarations.by_name(capability)
    if component is None:
        return {}
    return commands_of(component.component_dir, component.package.get(COMMANDS_KEY))


# --- the means ----------------------------------------------------------------


class RunEnding(Enum):
    """How a call of the means ended: one value of a closed set, which a consumer
    dispatches on, never on `why`."""

    ANSWERED = "answered"  # exited 0 within its bound, its output text
    REFUSED = "refused"  # not run: `Refusal` says why
    # could not start, no time was left, not provisioned, or a networked command
    # called while the call is held offline
    NOT_STARTED = "not-started"
    EXITED = "exited"  # exited non-zero
    OVERRAN = "overran"  # ran past its bound; its whole group was stopped
    UNREADABLE = "unreadable"  # exited 0 with output that is not UTF-8


class Refusal(Enum):
    """Why the means ran nothing."""

    POINT_UNDEFINED = "point-undefined"  # no active provider defines the point
    POINT_UNRESOLVED = "point-unresolved"  # the point does not resolve
    NO_COMMAND_FIELDS = "no-command-fields"  # its schema marks no command field
    ENTRY_ABSENT = "entry-absent"  # the point holds no entry with the id
    ENTRY_SET_ASIDE = "entry-set-aside"  # resolution set the project's entry aside
    ENTRY_REFUSED = "entry-refused"  # the judgement refuses the entry


class BoundSource(Enum):
    """Where the bound a run was held to came from."""

    ENTRY = "entry"
    CONSUMER = "consumer"
    CALLER = "caller"  # the time the run it runs inside had left


#: The version of the envelope `pkit connections run` prints, under the rule
#: every reading document follows: it rises only when a key, or a value of one
#: of its sets, goes or comes to mean something else (ADR-097 points 3 to 5).
ENVELOPE_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class EntryRun:
    """One call of the means, and how it ended."""

    address: str
    entry_id: str
    passed_bound: float | None
    ending: RunEnding
    why: str = ""
    refusal: Refusal | None = None
    runnable: Runnable | None = None  # the entry as the means read it
    bound: float | None = None  # the bound applied
    bound_source: BoundSource | None = None
    exit_code: int | None = None
    output: str | None = None  # only where the run answered
    stderr_tail: str = ""

    @property
    def exit_code_of_means(self) -> int:
        """`pkit connections run`'s own exit: 0 where the run answered, else 1."""
        return 0 if self.ending is RunEnding.ANSWERED else 1


def input_problem(data: bytes) -> str | None:
    """Why the consumer's input is not one JSON document, or None."""
    if not data.strip():
        return "the input on standard input is empty: write one JSON document there"
    try:
        json.loads(data)
    except ValueError as exc:
        return f"the input on standard input is not one JSON document: {exc}"
    return None


def bound_problem(seconds: float) -> str | None:
    """Why a bound the consumer passes is not a positive finite number, or None."""
    if not math.isfinite(seconds) or seconds <= 0:
        return f"the bound {seconds!r} is not a positive finite number of seconds"
    return None


def run_entry(
    root: Path,
    address: str,
    entry_id: str,
    data: bytes,
    *,
    held_offline: bool,
    passed_bound: float | None = None,
    say: Callable[[str], None] = lambda _line: None,
) -> EntryRun:
    """Run the command entry `entry_id` of the data point `address` names, with
    `data` on its standard input (the module docstring). `say` is given the line
    that names the run before the command starts, then each line the command
    writes on standard error, as it writes it. The caller has checked `data`
    and `passed_bound` (`input_problem`, `bound_problem`).

    `held_offline` is whether the caller holds the call offline. It has no
    default: an engine sets the offline marker on the processes it starts, not
    on its own, so only a caller in this process can say that its call is held.
    `pkit connections run` passes False, and the environment alone decides
    there (ADR-122 point 5)."""
    return validators.as_one_run(
        lambda: _run_entry(root, address, entry_id, data, passed_bound, say, held_offline)
    )


def _run_entry(
    root: Path,
    address: str,
    entry_id: str,
    data: bytes,
    passed: float | None,
    say: Callable[[str], None],
    held_offline: bool,
) -> EntryRun:
    from project_kit import data_points as dp  # it imports this module for the judgement

    def refused(refusal: Refusal, why: str) -> EntryRun:
        return EntryRun(address, entry_id, passed, RunEnding.REFUSED, why, refusal)

    point = dp.shared_point(root, address)
    if point is None:
        point, undefined = dp.resolve_point(root, address)
        if point is None:
            return refused(Refusal.POINT_UNDEFINED, f"{address} is not defined: {undefined}")
    if not point.resolved:
        return refused(Refusal.POINT_UNRESOLVED, f"{address} does not resolve: {point.why}")
    active = cx.container_wiring(root).points.get(address)
    schema = active.validator.schema if active is not None and active.validator else None
    marks, _defect = read_marks(schema)
    if marks is None:
        return refused(
            Refusal.NO_COMMAND_FIELDS,
            f"{address}'s schema marks no command its entries name (`{MARKS_KEY}`)",
        )
    aside = next((s for s in point.set_aside if s.id == entry_id), None)
    if aside is not None:
        return refused(
            Refusal.ENTRY_SET_ASIDE, f"entry {entry_id!r} of {address} is set aside: {aside.reason}"
        )
    entry = next((e for e in point.entries if e.id == entry_id), None)
    if entry is None or not isinstance(cast(object, entry.value), Mapping):
        return refused(Refusal.ENTRY_ABSENT, f"{address} holds no entry {entry_id!r}")
    capability = None if entry.origin == dp.PROJECT else entry.origin
    if entry.origin == dp.DEFAULT:
        capability = point.provider
    commands: Commands = (
        capability_commands(cx.shared_wiring(root).declarations, capability)
        if capability is not None
        else {}
    )
    value = cast("Mapping[str, Any]", entry.value)
    judged = judge(
        root,
        marks,
        value,
        capability=capability,
        commands=commands,
        accepts_networked=point.networked is not None,
    )
    if isinstance(judged, str):
        return refused(Refusal.ENTRY_REFUSED, f"entry {entry_id!r} of {address} {judged}")
    holding = _holding_offline(held_offline)
    if judged.networked and holding:
        return EntryRun(
            address,
            entry_id,
            passed,
            RunEnding.NOT_STARTED,
            f"{_named(judged)} reads over the network, and the call is held offline "
            f"({holding}), so it was not started",
            runnable=judged,
        )
    return _run(root, address, entry_id, data, passed, judged, say)


def _holding_offline(held_offline: bool) -> str:
    """What holds a call offline, for people, or "" where nothing does: the
    offline marker in this process's environment, or the caller in this process
    that says so (ADR-122 point 5)."""
    signs: list[str] = []
    if validators.held_offline(os.environ):
        signs.append(f"the offline marker {validators.OFFLINE_VARIABLE} is set")
    if held_offline:
        signs.append("its caller holds it offline")
    return " and ".join(signs)


def _run(
    root: Path,
    address: str,
    entry_id: str,
    data: bytes,
    passed: float | None,
    runnable: Runnable,
    say: Callable[[str], None],
) -> EntryRun:
    """Run what the entry names, under the longer of its bound and the one passed."""
    longer = passed is not None and passed > runnable.bound
    own = cast(float, passed) if longer else runnable.bound
    source = BoundSource.CONSUMER if longer else BoundSource.ENTRY

    def applied(bound: float) -> BoundSource:
        return BoundSource.CALLER if bound < own else source

    def announce(bound: float) -> None:
        say(
            f"pkit connections run: {address} entry {entry_id!r} runs {_named(runnable)} "
            f"under {bound:g} s, {_SOURCE_PHRASES[applied(bound)]}"
        )

    # A networked command, which reaches here only outside a call held offline,
    # is told it may reach the network: the part of the marker a command reads
    # is left off, the part that holds its dependencies kept (ADR-122 point 5).
    marker, dropped = (
        (validators.NETWORKED_MARKER, (*validators.QUERY_DROPPED_ENV, validators.OFFLINE_VARIABLE))
        if runnable.networked
        else (validators.OFFLINE_MARKER, validators.QUERY_DROPPED_ENV)
    )
    run = run_command(
        runnable.script,
        [validators.QUERY_FLAG],
        cwd=root,
        extra_env=marker,
        drop_env=dropped,
        bound_seconds=own,
        stdin=data,
        stderr_to=say,
        parse=False,
        on_start=announce,
    )
    ending, why, code = _ending_of(run, _named(runnable))
    return EntryRun(
        address,
        entry_id,
        passed,
        ending,
        why,
        runnable=runnable,
        bound=run.bound_seconds,
        bound_source=applied(run.bound_seconds),
        exit_code=code,
        output=run.stdout if ending is RunEnding.ANSWERED else None,
        stderr_tail=run.stderr_tail,
    )


def _ending_of(run: CommandRun, named: str) -> tuple[RunEnding, str, int | None]:
    """How a run ended, as the envelope says it, with its sentence and exit code."""
    if run.ending is Ending.ANSWERED:
        return RunEnding.ANSWERED, "", 0
    if run.ending is Ending.NOT_STARTED:
        return RunEnding.NOT_STARTED, f"{named} could not start: {run.detail}", None
    if run.ending is Ending.TIMED_OUT:
        return (
            RunEnding.OVERRAN,
            f"{named} did not answer within {run.bound_described} and was stopped, with "
            f"everything it started",
            None,
        )
    if validators.not_provisioned(run):
        return (
            RunEnding.NOT_STARTED,
            f"{named}: {validators.NOT_PROVISIONED} (its dependencies are not in uv's cache, "
            f"and it runs offline)",
            run.returncode,
        )
    if run.returncode not in (0, None):
        return RunEnding.EXITED, f"{named} {run.ending_described}", run.returncode
    return RunEnding.UNREADABLE, f"{named} printed output that is not UTF-8: {run.detail}", 0


def _named(runnable: Runnable) -> str:
    if runnable.file is not None:
        return f"the project's file {runnable.file!r}"
    return f"{runnable.capability!r}'s command {runnable.command!r}"


_SOURCE_PHRASES = {
    BoundSource.ENTRY: "the entry's bound",
    BoundSource.CONSUMER: "the bound its consumer passed",
    BoundSource.CALLER: "the time its caller had left",
}


def envelope(run: EntryRun) -> dict[str, Any]:
    """The envelope `pkit connections run` prints (the CLI README, "connections
    run"): what was asked, the entry as the means read it, the bound applied and
    where it came from, how the run ended, and the output only where it
    answered — as the text the command printed, never parsed."""
    runnable = run.runnable
    read: dict[str, Any] | None = None
    if runnable is not None:
        read = {
            "bound": runnable.bound,
            "networked": runnable.networked,
            "command": (
                {"capability": runnable.capability, "reference": runnable.command}
                if runnable.command is not None
                else None
            ),
            "file": runnable.file,
        }
    return {
        "schema_version": ENVELOPE_SCHEMA_VERSION,
        "point": run.address,
        "entry": run.entry_id,
        "passed_bound": run.passed_bound,
        "read": read,
        "bound": (
            {"seconds": run.bound, "source": run.bound_source.value}
            if run.bound is not None and run.bound_source is not None
            else None
        ),
        "ending": run.ending.value,
        "refusal": run.refusal.value if run.refusal is not None else None,
        "exit_code": run.exit_code,
        "output": run.output if run.ending is RunEnding.ANSWERED else None,
        "stderr_tail": run.stderr_tail,
        "why": run.why,
    }
