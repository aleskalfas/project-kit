"""The checks at the landing: the point, their runs and the warning
([project-management:DEC-089-landing-checks-slot]).

`pkit::work-tracking:landing-checks` is the data point this capability defines under
the work-tracking role it provides: the checks a capability, or the project, asks the
landing command to run on the change it lands. This module is the landing command's
side of it, in four parts:

- **The point** (`read_point`), read through `pkit connections resolve --json`, by its
  keys (ADR-097 point 3). A point nothing fills holds no check. One that does not
  resolve names the fillers that could not answer (point 8).
- **A check's run** (`run_check`), only through the backbone's means, `pkit connections
  run <point> <id>`, with the input on standard input: the base's tip as the run read
  it and the pinned head (point 2). The means' standard error is let through, so a
  person watching sees each check run (ADR-111 point 6). The envelope is read by its
  keys; the entry it shows is compared with this reading of the point; and what the
  command printed is validated against the point's schema here (ADR-111 point 5). Every
  other ending is no answer, never an empty list of findings (point 8).
- **The digest** (`digest`): a short code of fixed length, from what the warning holds
  that fails, sorted, so a run authorised up front names the warning it was given after
  (point 7).
- **The warning** (`Landing`): the tree the checks were read from, every failing
  finding whole, the held and reported ones counted, each check with no answer, a point
  that does not resolve, the line on what a finding may come from, and the sentence that
  says it only slows the merge (points 4 and 5). Nothing here reads the host's branch
  protection (point 6).
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import backbone
from _lib import document_keys as keys
from _lib.friction_answers import shown

POINT = "pkit::work-tracking:landing-checks"
#: How the step's line begins.
NAME = "landing checks"

#: Where this capability's project configuration may lengthen a check's bound.
SETTINGS_KEY = "landing_checks"
BOUNDS_KEY = "bounds"
CONFIG_FILE = ".pkit/capabilities/project-management/project/config.yaml"

#: The versions of the backbone's documents this reading understands.
RESOLVE_VERSION = 1
ENVELOPE_VERSION = 1

#: The point's companion schema, whose `answer` a check's output is validated against.
SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "landing-checks.schema.json"

#: How the means says a run answered; every other ending is no answer (ADR-111 point 5).
ANSWERED = "answered"
OVERRAN = "overran"
REFUSED = "refused"
#: The endings this reading gives a check that has no envelope ending of its own.
NOT_RUN = "not-run"
NO_ENVELOPE = "no-envelope"
ANOTHER_ENTRY = "another-entry"
NOT_ADMITTED = "not-admitted"

NEW, HELD, REPORTED = "new", "held", "reported"
#: The keys of a finding on a limit.
_LIMIT = ("measure", "limit", "value", "item")
#: How long the digest is, in hexadecimal digits.
DIGEST_LENGTH = 12

#: The sentence every warning says: it only slows the merge, and the project's own gate
#: is the boundary (DEC-089 point 5; ADR-019 point 3).
GAP = (
    "This warning only slows this merge, made through this command: whatever the "
    "project's own gate requires, such as the checks its branch protection requires, is "
    "what holds a merge, and where the gate does not require these checks, nothing does."
)

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


# --- the point ---------------------------------------------------------------------


@dataclass(frozen=True)
class Check:
    """One entry of the point: its id, where it came from, and its value."""

    id: str
    origin: str
    value: Mapping[str, Any]

    @property
    def name(self) -> str:
        """The check in words a person reads, as its entry names it."""
        named = self.value.get("name")
        return str(named) if isinstance(named, str) and named else self.id

    @property
    def said(self) -> str:
        """`the floor of checks (software-engineering.floor)`, escaped."""
        return f"{shown(self.name)} ({shown(self.id)})"


@dataclass(frozen=True)
class Point:
    """The point as it resolved: its checks, the project's removals, each project entry
    resolution set aside, and, where it did not resolve, why and the fillers that could
    not answer."""

    resolved: bool
    checks: tuple[Check, ...] = ()
    removals: tuple[Mapping[str, Any], ...] = ()
    set_aside: tuple[Mapping[str, Any], ...] = ()
    why: str = ""
    failed: tuple[str, ...] = ()
    #: The capabilities whose contribution fills the point, whose package metadata the
    #: point is resolved from.
    fillers: tuple[str, ...] = ()

    @property
    def holds_a_check(self) -> bool:
        """Whether the step would run a check, or report one set aside or unresolved."""
        return bool(self.checks or self.set_aside or not self.resolved)


def read_point(run: Runner = backbone.run) -> Point:
    """The point, through `pkit connections resolve --json`. A point nothing fills holds
    no check; one that does not resolve, or whose document cannot be read, is a point
    that did not resolve, with why: never fewer checks than it holds (point 8)."""
    argv = ["pkit", "connections", "resolve", POINT, "--json"]
    command = f"`{' '.join(argv)}`"
    try:
        proc = run(argv, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return Point(resolved=False, why="`pkit` is not on PATH")
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    if not isinstance(document, Mapping):
        detail = (proc.stderr or "").strip().splitlines()
        return Point(
            resolved=False,
            why=f"{command} exited {proc.returncode} without its document"
            + (f": {detail[-1]}" if detail else ""),
        )
    try:
        return _point(document)
    except keys.Untold as exc:
        return Point(resolved=False, why=f"{command} answered a document pm cannot read: {exc}")


def _point(document: Mapping[str, Any]) -> Point:
    version = keys.value(document, "schema_version", "")
    if type(version) is not int or version != RESOLVE_VERSION:
        raise keys.Untold(f"schema_version {version!r}, where pm reads {RESOLVE_VERSION}")
    if not keys.flag(document, "defined", ""):
        return Point(resolved=False, why=f"it is not defined: {keys.text(document, 'why', '')}")
    fillers = [filler for _, filler in keys.objects(document, "fillers", "")]
    contributors = tuple(
        str(f.get("name")) for f in fillers if f.get("source") == "contribution" and f.get("name")
    )
    set_aside = tuple(entry for _, entry in keys.objects(document, "set_aside", ""))
    if not keys.flag(document, "resolved", ""):
        if keys.text(document, "outcome", "") == "unfilled":
            return Point(resolved=True, set_aside=set_aside)
        failed = tuple(
            keys.text(filler, "name", where)
            for where, filler in keys.objects(document, "fillers", "")
            if filler.get("state") == "inert"
        )
        return Point(
            resolved=False,
            why=keys.text(document, "why", ""),
            failed=failed,
            fillers=contributors,
        )
    checks: list[Check] = []
    for where, entry in keys.objects(document, "entries", ""):
        value = keys.value(entry, "value", where)
        if not isinstance(value, Mapping):
            raise keys.Untold(f"`{where}.value` is not a check, an object")
        checks.append(
            Check(keys.text(entry, "id", where), keys.text(entry, "origin", where), value)
        )
    removals = tuple(
        removal
        for _, removal in keys.objects(document, "removals", "")
        if removal.get("removed_from")
    )
    return Point(
        resolved=True,
        checks=tuple(checks),
        removals=removals,
        set_aside=set_aside,
        fillers=contributors,
    )


def bounds(config: Mapping[str, Any]) -> dict[str, float]:
    """Each check's longer bound, as this capability's project configuration sets it
    (`landing_checks.bounds`); a value that is not a positive number is left out, which
    `pkit data validate` refuses."""
    block = config.get(SETTINGS_KEY) if isinstance(config, Mapping) else None
    found = block.get(BOUNDS_KEY) if isinstance(block, Mapping) else None
    if not isinstance(found, Mapping):
        return {}
    return {
        str(check): float(seconds)
        for check, seconds in found.items()
        if isinstance(seconds, (int, float))
        and not isinstance(seconds, bool)
        and math.isfinite(seconds)
        and seconds > 0
    }


# --- a check's run -------------------------------------------------------------------


@dataclass(frozen=True)
class Result:
    """How one check's run ended: its findings where it answered, else how its run ended
    and why, with the bound the means applied where it said."""

    check: Check
    ending: str = ANSWERED
    findings: tuple[Mapping[str, Any], ...] = ()
    why: str = ""
    bound: Mapping[str, Any] | None = None

    @property
    def answered(self) -> bool:
        return self.ending == ANSWERED

    def standing(self, standing: str) -> list[Mapping[str, Any]]:
        return [f for f in self.findings if f.get("standing") == standing]


def not_run(check: Check, why: str) -> Result:
    """A check this run did not run, as on a head from elsewhere nobody named: no answer."""
    return Result(check, ending=NOT_RUN, why=why)


def set_aside_results(point: Point) -> list[Result]:
    """Each project entry resolution set aside, as a check with no answer: the means
    refuses a call on it (ADR-111 point 1), and it is never dropped in silence."""
    results: list[Result] = []
    for entry in point.set_aside:
        entry_id = entry.get("id")
        check = Check(str(entry_id) if entry_id is not None else "(no id)", "project filler", {})
        why = f"resolution set it aside: {entry.get('reason') or 'no reason given'}"
        results.append(Result(check, ending=REFUSED, why=why))
    return results


def run_check(
    check: Check,
    base: str,
    head: str,
    *,
    bound: float | None = None,
    run: Runner = backbone.run,
) -> Result:
    """One check's run through the backbone's means, with the two commits as its input:
    its findings where it answered with output the point's schema admits, else how it
    ended (point 8). The means' standard error is let through to this process's."""
    argv = ["pkit", "connections", "run", POINT, check.id]
    if bound is not None:
        argv += ["--bound", f"{bound:g}"]
    data = json.dumps({"base": base, "head": head})
    try:
        proc = run(argv, input=data, stdout=subprocess.PIPE, text=True, check=False)
    except FileNotFoundError:
        return Result(check, ending=NO_ENVELOPE, why="`pkit` is not on PATH")
    try:
        envelope = json.loads(proc.stdout or "")
    except ValueError:
        envelope = None
    if not isinstance(envelope, Mapping) or envelope.get("schema_version") != ENVELOPE_VERSION:
        version = envelope.get("schema_version") if isinstance(envelope, Mapping) else None
        why = (
            f"`{' '.join(argv)}` exited {proc.returncode} without its envelope"
            if version is None
            else f"the means answered envelope version {version!r}, where pm reads "
            f"{ENVELOPE_VERSION}"
        )
        return Result(check, ending=NO_ENVELOPE, why=why)
    return read_envelope(check, envelope)


def read_envelope(check: Check, envelope: Mapping[str, Any]) -> Result:
    """The result an envelope gives (ADR-111 point 5), read by its keys."""
    bound = envelope.get("bound") if isinstance(envelope.get("bound"), Mapping) else None
    ending = envelope.get("ending")
    if not isinstance(ending, str) or not ending:
        return Result(check, ending=NO_ENVELOPE, why="the envelope says no ending", bound=bound)
    why = str(envelope.get("why") or "")
    if ending != ANSWERED:
        tail = str(envelope.get("stderr_tail") or "").strip().splitlines()
        said = f" (it said: {tail[-1]})" if tail else ""
        return Result(check, ending=ending, why=f"{why or 'it gave no answer'}{said}", bound=bound)
    other = _another_entry(check, envelope.get("read"))
    if other:
        return Result(check, ending=ANOTHER_ENTRY, why=other, bound=bound)
    findings = admitted(envelope.get("output"))
    if isinstance(findings, str):
        return Result(check, ending=NOT_ADMITTED, why=findings, bound=bound)
    return Result(check, findings=tuple(findings), bound=bound)


def _another_entry(check: Check, read: Any) -> str:
    """Why the entry the envelope shows is not the one this reading of the point holds,
    or "" where it is (ADR-111 point 2)."""
    if not isinstance(read, Mapping):
        return "the envelope shows no entry"
    value = check.value
    differs: list[str] = []
    if _number(read.get("bound")) != _number(value.get("bound")):
        differs.append(f"its bound, {read.get('bound')!r} where pm read {value.get('bound')!r}")
    command = read.get("command")
    named = command.get("reference") if isinstance(command, Mapping) else None
    if named != value.get("command"):
        differs.append(f"its command, {named!r} where pm read {value.get('command')!r}")
    elif isinstance(command, Mapping) and command.get("capability") != check.origin:
        differs.append(
            f"its capability, {command.get('capability')!r} where pm read {check.origin!r}"
        )
    if read.get("file") != value.get("file"):
        differs.append(f"its file, {read.get('file')!r} where pm read {value.get('file')!r}")
    if not differs:
        return ""
    return f"the means ran another entry than pm read: {'; '.join(differs)}"


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def admitted(output: Any) -> list[Mapping[str, Any]] | str:
    """The findings in what a check's command printed, where the point's schema admits it
    as an answer, else why not."""
    if not isinstance(output, str):
        return "the envelope carries no output"
    try:
        document = json.loads(output)
    except ValueError:
        return "it printed something other than one JSON document"
    errors = _schema_errors(document)
    if errors:
        return f"its answer is not one the point's schema admits: {errors}"
    return list(document["findings"])


def _schema_errors(document: Any) -> str:
    """The first errors of `document` against the schema's `answer`, or "" where it
    passes. A schema or validator that cannot be loaded is an error too."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:  # pragma: no cover — the script's own dependency
        return "jsonschema is not installed, so the answer cannot be checked"
    try:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return f"{SCHEMA.name} cannot be read ({exc})"
    answer = {"$schema": schema.get("$schema"), "$defs": schema["$defs"], "$ref": "#/$defs/answer"}
    found = sorted(Draft202012Validator(answer).iter_errors(document), key=lambda e: list(e.path))
    return "; ".join(
        f"{'/'.join(str(p) for p in error.path) or 'the answer'}: {error.message}"
        for error in found[:3]
    )


# --- the digest ---------------------------------------------------------------------


def digest(results: Sequence[Result], point: Point) -> str:
    """The warning's digest, or "" where nothing in it fails: for each failing finding,
    its check's id and its key; for each check with no answer, its id and how its run
    ended; for a point that does not resolve, each filler that failed. Sorted, so their
    order does not change it, and without messages, timings, held and reported findings
    or the checks that passed (point 7)."""
    parts: list[str] = []
    for result in results:
        if not result.answered:
            parts.append(json.dumps(["no-answer", result.check.id, result.ending]))
            continue
        for finding in result.standing(NEW):
            parts.append(json.dumps(["finding", result.check.id, *_key(finding)]))
    if not point.resolved:
        parts.extend(json.dumps(["unresolved", name]) for name in point.failed or ("",))
    if not parts:
        return ""
    return hashlib.sha256("\n".join(sorted(parts)).encode("utf-8")).hexdigest()[:DIGEST_LENGTH]


def _key(finding: Mapping[str, Any]) -> list[Any]:
    """A finding's key: its part, tool and rule, its file and line, and on a limit its
    measure, its item and the measured value."""
    return [
        finding.get(name)
        for name in ("part", "tool", "rule", "file", "line", "measure", "item", "value")
    ]


# --- the warning ----------------------------------------------------------------------


@dataclass(frozen=True)
class Tree:
    """The working tree the checks were read from: its root, the commit it is at, and
    the changes it holds not committed to a file the point is resolved from or one of
    its checks names."""

    path: str
    commit: str
    uncommitted: tuple[str, ...] = ()


def read_tree(point: Point, git: Callable[..., subprocess.CompletedProcess[str]]) -> Tree:
    """The tree the landing command runs in, read through `git`, which runs git from it."""
    root = git("rev-parse", "--show-toplevel").stdout.strip()
    commit = git("rev-parse", "HEAD").stdout.strip()
    status = git("status", "--porcelain=v1", "-z", "--untracked-files=all").stdout
    changed = _status_paths(status)
    watched = {f".pkit/capabilities/{name}/package.yaml" for name in point.fillers}
    watched |= {
        str(check.value["file"])
        for check in point.checks
        if isinstance(check.value.get("file"), str)
    }
    filler_file = "pkit/fillers/" + POINT.replace("::", "/").replace(":", "/") + ".yaml"
    uncommitted = tuple(
        sorted(path for path in changed if path in watched or path.endswith(filler_file))
    )
    return Tree(root, commit, uncommitted)


def _status_paths(status: str) -> set[str]:
    """The paths `git status --porcelain=v1 -z` names, a rename's both."""
    words = [word for word in status.split("\0")]
    paths: set[str] = set()
    index = 0
    while index < len(words):
        word = words[index]
        if len(word) < 4:
            index += 1
            continue
        paths.add(word[3:])
        if word[0] in "RC":
            index += 1
            if index < len(words) and words[index]:
                paths.add(words[index])
        index += 1
    return paths


@dataclass(frozen=True)
class Landing:
    """How the step ended: its line, the warning's lines for what the person who
    authorises the merge is told, and the warning's digest, "" where nothing warns."""

    line: str
    warning: tuple[str, ...] = ()
    digest: str = ""

    def phrase(self) -> str:
        """What the `ready:` line says of the warning: `, a warning of the checks at the
        landing above (abcdef012345)`, or ""."""
        if not self.digest:
            return ""
        return f", a warning of the checks at the landing above ({self.digest})"


def no_check(point: Point) -> Landing:
    """The step's one line where the point holds no check: it runs nothing."""
    if point.removals:
        removed = "; ".join(
            f"{shown(str(r.get('id')))} ({shown(str(r.get('reason') or ''))})"
            for r in point.removals
        )
        return Landing(f"{NAME}: none to run — the project removed {removed}")
    return Landing(f"{NAME}: none to run — no capability or project file asks for one")


def would_run(point: Point) -> Landing:
    """The step's line in a dry run, which runs no check and names each it would."""
    if not point.resolved:
        return Landing(
            f"{NAME}: (dry-run) would run none — the point does not resolve: "
            f"{shown(point.why)}; it would warn"
        )
    named = [check.said for check in point.checks] + [
        shown(str(entry.get("id"))) for entry in point.set_aside
    ]
    return Landing(f"{NAME}: (dry-run) would run {', '.join(named)}")


def warned(results: Sequence[Result], point: Point, tree: Tree, *, head: str) -> Landing:
    """The step's end once the checks ran: one line where every check answered with no
    failing finding, else the warning and its digest (points 4, 5 and 8)."""
    code = digest(results, point)
    if not code:
        names = ", ".join(result.check.said for result in results)
        return Landing(f"{NAME}: passed on {head[:7]} — {names}")
    lines: list[str] = [_tree_line(tree)]
    failing = 0
    for result in results:
        lines.extend(_result_lines(result))
        failing += len(result.standing(NEW)) if result.answered else 0
    if not point.resolved:
        lines.append(_unresolved_line(point))
    if failing:
        lines.append(
            f"  The checks ran with what is installed in {shown(tree.path)}, which can differ "
            "from what the head asks for, so a failing finding can come from that difference "
            "rather than from the change."
        )
    lines.append(f"  {GAP}")
    silent = sum(1 for r in results if not r.answered) + (0 if point.resolved else 1)
    parts = []
    if failing:
        parts.append(f"{failing} failing finding{'' if failing == 1 else 's'}")
    if silent:
        parts.append(f"{silent} with no answer")
    return Landing(
        f"{NAME}: a warning, {code} — {' and '.join(parts)}, shown with what you are told "
        "before the merge; it only slows the merge",
        warning=tuple(lines),
        digest=code,
    )


def _tree_line(tree: Tree) -> str:
    line = f"  Checks at the landing, read from {shown(tree.path)} at {tree.commit[:7]}"
    if tree.uncommitted:
        files = ", ".join(shown(path) for path in tree.uncommitted)
        line += (
            f", which holds changes not committed to {files}: they apply though no review read them"
        )
    return line + ":"


def _result_lines(result: Result) -> list[str]:
    check = result.check
    if not result.answered:
        why = f"{shown(result.why)}{_overran(result)}"
        return [f"  {check.said}: gave no answer — {result.ending}: {why}"]
    new = result.standing(NEW)
    held, reported = len(result.standing(HELD)), len(result.standing(REPORTED))
    counted = f"{held} the base already had, {reported} only stated"
    if not new:
        return [f"  {check.said}: no failing finding ({counted})"]
    lines = [f"  {check.said}: {len(new)} failing ({counted}):"]
    lines.extend(f"    {_finding_line(finding)}" for finding in new)
    return lines


def _overran(result: Result) -> str:
    if result.ending != OVERRAN:
        return ""
    bound = result.bound or {}
    seconds = bound.get("seconds")
    applied = f"; it ran under {seconds:g} s, " if isinstance(seconds, (int, float)) else "; "
    source = bound.get("source")
    applied += f"the {source}'s bound" if isinstance(source, str) else "its bound"
    return (
        f"{applied}. A longer one is `{SETTINGS_KEY}.{BOUNDS_KEY}.{shown(result.check.id)}` in "
        f"{CONFIG_FILE}"
    )


def _finding_line(finding: Mapping[str, Any]) -> str:
    """`[python] src/a.py:3  ruff E501  Line too long  (function-lines 120 over 80, f)`."""
    where = str(finding.get("file") or "")
    line = finding.get("line")
    if where and isinstance(line, int):
        where += f":{line}"
    tool, rule = finding.get("tool"), str(finding.get("rule") or "")
    parts = [
        f"[{finding['part']}]" if finding.get("part") else "",
        where,
        f"{tool} {rule}" if tool else rule,
        str(finding.get("message") or ""),
    ]
    if any(key in finding for key in _LIMIT):
        parts.append(
            f"({finding.get('measure')} {finding.get('value')} over {finding.get('limit')}, "
            f"{finding.get('item')})"
        )
    return shown("  ".join(part for part in parts if part))


def _unresolved_line(point: Point) -> str:
    failed = ", ".join(shown(name) for name in point.failed) or "a filler"
    return (
        f"  The checks at the landing do not resolve: {shown(point.why)}. {failed} could not "
        "answer: update it, pin it, or uninstall it"
    )


def results_of(
    point: Point,
    run_one: Callable[[Check], Result],
) -> list[Result]:
    """Each check's result, in the point's order, with each entry set aside after them."""
    return [run_one(check) for check in point.checks] + set_aside_results(point)
